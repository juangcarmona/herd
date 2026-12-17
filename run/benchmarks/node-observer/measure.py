#!/usr/bin/env python3
"""Five-run comparison: /proc load+memory and a fixed loopback STATUS response."""
import argparse, http.server, os, queue, statistics, subprocess, threading, time

BODY = b'{"id":"fixed","version":"1.0","status":"UP"}'
WINDOW_SECONDS = 4.0
READINESS_TIMEOUT_SECONDS = 5.0

class Fixture(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path != "/api/system/status": self.send_error(404); return
        self.send_response(200); self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(BODY))); self.end_headers(); self.wfile.write(BODY)
    def log_message(self, *_): pass

parser = argparse.ArgumentParser()
parser.add_argument("--artifact-root", required=True)
root = os.path.abspath(parser.parse_args().artifact_root)
runners = [("Rust", [os.path.join(root, "rust/observer")]),
           (".NET framework-dependent", ["dotnet", os.path.join(root, "dotnet-fdd/Observer.dll")]),
           (".NET self-contained", [os.path.join(root, "dotnet-scd/Observer")])]
server = http.server.ThreadingHTTPServer(("127.0.0.1", 18765), Fixture)
threading.Thread(target=server.serve_forever, daemon=True).start()

def metrics(pid):
    stat = open(f"/proc/{pid}/stat").read().split()
    return int(stat[23]) * os.sysconf("SC_PAGE_SIZE"), int(stat[13]) + int(stat[14])

try:
    for label, command in runners:
        starts, first_cycles, rsses, cpus, throughputs = [], [], [], [], []
        for _ in range(5):
            before = time.monotonic()
            process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, bufsize=1)
            events = queue.Queue()
            def collect_output():
                try:
                    for line in process.stdout:
                        events.put((time.monotonic(), line.strip()))
                finally:
                    events.put((time.monotonic(), None))
            reader = threading.Thread(target=collect_output, daemon=True)
            reader.start()
            try:
                try:
                    ready_time, marker = events.get(timeout=READINESS_TIMEOUT_SECONDS)
                except queue.Empty as error:
                    raise RuntimeError(f"{label} readiness timed out") from error
                if marker != "ready": raise RuntimeError(f"{label} readiness failed")
                ready = ready_time
                starts.append((ready - before) * 1000)
                baseline = metrics(process.pid)[1]
                samples = []
                deadline = ready + WINDOW_SECONDS
                while time.monotonic() < deadline:
                    remaining = deadline - time.monotonic()
                    time.sleep(min(.2, max(0, remaining)))
                    if process.poll() is not None: raise RuntimeError(f"{label} exited")
                    rss, _ = metrics(process.pid)
                    samples.append(rss)
                end_cpu = metrics(process.pid)[1]
                end = time.monotonic()
                elapsed = end - ready
                completed = []
                while True:
                    try: timestamp, line = events.get_nowait()
                    except queue.Empty: break
                    if line and line.startswith("cycle:") and ready <= timestamp <= end:
                        completed.append(timestamp)
                if not completed: raise RuntimeError(f"{label} produced no collections")
                first_cycles.append((completed[0] - ready) * 1000)
                rsses.append(statistics.median(samples) / 1048576)
                cpus.append((end_cpu - baseline) / os.sysconf("SC_CLK_TCK") / elapsed * 100)
                throughputs.append(len(completed) / elapsed)
            finally:
                if process.poll() is None: process.terminate()
                try:
                    process.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait(timeout=3)
                reader.join(timeout=3)
                if reader.is_alive(): raise RuntimeError(f"{label} output reader did not stop")
                if process.stdout: process.stdout.close()
        print(f"{label}: startup_ms={statistics.median(starts):.1f}; first_cycle_ms={statistics.median(first_cycles):.1f}; collection_rss_mib={statistics.median(rsses):.2f}; cpu_pct={statistics.median(cpus):.2f}; cycles_per_second={statistics.median(throughputs):.2f}")
finally:
    server.shutdown()
