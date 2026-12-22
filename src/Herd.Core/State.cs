using Herd.Contracts;
using System.Text.Json;
using System.Security.Cryptography;
using System.Text;

namespace Herd.Core;

public sealed class StateStore : IDisposable
{
    private readonly string directory;
    private readonly FileStream ownership;
    private readonly object io = new();
    public Action<AuditEvent>? AuditObserver { get; set; }
    public StateStore(string directory)
    {
        this.directory = directory;
        Directory.CreateDirectory(directory);
        if (OperatingSystem.IsLinux()) File.SetUnixFileMode(directory, UnixFileMode.UserRead | UnixFileMode.UserWrite | UnixFileMode.UserExecute);
        ownership = new FileStream(Path.Combine(directory, "owner.lock"), FileMode.OpenOrCreate, FileAccess.ReadWrite, FileShare.None);
    }
    public T Read<T>(string name, T fallback) => File.Exists(Path.Combine(directory, name))
        ? Wire.Parse<T>(File.ReadAllText(Path.Combine(directory, name))) : fallback;
    public void Write<T>(string name, T value)
    {
        lock (io)
        {
        var path = Path.Combine(directory, name);
        var temp = path + ".tmp";
        using (var stream = new FileStream(temp, FileMode.Create, FileAccess.Write, FileShare.None))
        {
            if (OperatingSystem.IsLinux()) File.SetUnixFileMode(temp, UnixFileMode.UserRead | UnixFileMode.UserWrite);
            JsonSerializer.Serialize(stream, value, Wire.Json);
            stream.Flush(true);
        }
        File.Move(temp, path, true);
        }
    }
    public void Audit(string principal, string execution, string capability, Decision decision, string code, string correlation, double? durationMilliseconds = null, string? errorType = null)
    {
        lock (io)
        {
        // Invalid contract fields are not safe metadata; never persist arbitrary caller text as an identifier.
        principal = Configuration.IsId(principal) ? principal : "invalid";
        execution = Guid.TryParseExact(execution, "N", out _) ? execution : "invalid";
        capability = Configuration.IsId(capability) ? capability : "invalid";
        correlation = Configuration.IsId(correlation) || Guid.TryParseExact(correlation, "N", out _) ? correlation : "invalid";
        // Metadata only: no prompts, arguments, credentials or collector payloads.
        var line = JsonSerializer.Serialize(new { timestamp = DateTimeOffset.UtcNow, principal, execution, capability,
            decision = decision.ToString(), code, correlation, durationMilliseconds, errorType }, Wire.Json);
        var path = Path.Combine(directory, "audit.jsonl");
        if (File.Exists(path) && new FileInfo(path).Length > 8 * 1024 * 1024) File.Move(path, path + ".1", true);
        File.AppendAllText(path, line + "\n");
        if (OperatingSystem.IsLinux()) File.SetUnixFileMode(path, UnixFileMode.UserRead | UnixFileMode.UserWrite);
        // Telemetry is best effort; its failure must never change audit/operation semantics.
        try { AuditObserver?.Invoke(new(DateTimeOffset.UtcNow, principal, execution, capability,
            decision.ToString(), Configuration.IsId(code) ? code : "invalid", correlation, durationMilliseconds,
            Configuration.IsId(errorType) ? errorType : null)); }
        catch (Exception) { }
        }
    }
    public AuditEvent[] AuditTail(string principal)
    {
        lock (io)
        {
            var path = Path.Combine(directory, "audit.jsonl");
            if (!File.Exists(path)) return [];
            AuditEvent? Parse(string line)
            {
                try { return JsonSerializer.Deserialize<AuditEvent>(line, Wire.Json); }
                catch (JsonException) { return null; } // A crash may leave an incomplete final audit line.
            }
            return File.ReadLines(path).TakeLast(2048).Select(Parse).OfType<AuditEvent>()
                .Where(e => e.Principal == principal).TakeLast(80).ToArray();
        }
    }
    public static string Digest(string value) => Convert.ToHexString(SHA256.HashData(Encoding.UTF8.GetBytes(value)));
    public void Dispose() => ownership.Dispose();
}

public sealed record RunState(string Id, string Principal, string EventHash, DateTimeOffset Started,
    DateTimeOffset Deadline, int Tools = 0, int Iterations = 0, bool Closed = false, long Tokens = 0, long ActualTokens = 0);
public sealed class RunBudgetExceededException() : InvalidOperationException("Run budget exceeded.");

public sealed class ExecutionLedger
{
    private readonly StateStore store;
    private readonly object gate = new();
    private readonly Dictionary<string, RunState> runs;
    private readonly Dictionary<string, DateTimeOffset> finishes;
    private readonly Dictionary<string, CancellationTokenSource> cancellation = [];
    private DateTimeOffset drainUntil;
    public bool IsBusy(string principal)
    {
        lock (gate) return runs.Values.Any(r => r.Principal == principal && !r.Closed && r.Deadline > DateTimeOffset.UtcNow);
    }
    public bool TryDrain()
    {
        lock (gate)
        {
            if (drainUntil > DateTimeOffset.UtcNow || runs.Values.Any(r => !r.Closed && r.Deadline > DateTimeOffset.UtcNow)) return false;
            drainUntil = DateTimeOffset.UtcNow.AddMinutes(2); return true;
        }
    }
    public void Resume() { lock (gate) drainUntil = DateTimeOffset.MinValue; }
    public ExecutionLedger(StateStore store)
    {
        this.store = store;
        runs = store.Read("runs.json", new Dictionary<string, RunState>());
        // Separate timing metadata keeps the existing ledger readable by the previous runtime.
        finishes = store.Read("run-finishes.json", new Dictionary<string, DateTimeOffset>());
        foreach (var k in runs.Keys.ToArray()) runs[k] = runs[k] with { Closed = true };
    }
    public RunTicket Begin(Principal p, AgentDefinition a, string eventId, DateTimeOffset? deadlineBound = null)
    {
        lock (gate)
        {
            if (drainUntil > DateTimeOffset.UtcNow) throw new InvalidOperationException("Operator deployment in progress.");
            if (!Configuration.IsId(eventId)) throw new InvalidDataException("Invalid event ID.");
            var now = DateTimeOffset.UtcNow;
            var deadline = now.AddSeconds(a.Budgets.MaxRunSeconds);
            if (deadlineBound is { } bound && bound < deadline) deadline = bound;
            if (deadline <= now) throw new InvalidOperationException("Run deadline exceeded.");
            foreach (var k in cancellation.Where(k => !runs.TryGetValue(k.Key, out var r) || r.Deadline <= now).Select(k => k.Key).ToArray())
            { cancellation[k].Dispose(); cancellation.Remove(k); }
            foreach (var k in runs.Where(k => k.Value.Started < now.AddHours(-24)).Select(k => k.Key).ToArray()) runs.Remove(k);
            foreach (var k in finishes.Keys.Where(k => !runs.ContainsKey(k)).ToArray()) finishes.Remove(k);
            if (runs.Values.Any(r => r.Principal == p.Name && r.EventHash == StateStore.Digest(eventId)))
                throw new InvalidOperationException("Duplicate event.");
            var recent = runs.Values.Where(r => r.Principal == p.Name && r.Started > now.AddHours(-1)).ToArray();
            if (recent.Length >= a.Budgets.MaxRunsPerHour || recent.Any(r => !r.Closed && r.Deadline > now) || runs.Count >= 8192)
                throw new RunBudgetExceededException();
            var r = new RunState(Guid.NewGuid().ToString("N"), p.Name, StateStore.Digest(eventId), now, deadline);
            store.Audit(p.Name, r.Id, "run", Decision.Allowed, "run-started", r.Id);
            runs.Add(r.Id, r); cancellation.Add(r.Id, new CancellationTokenSource(deadline - now));
            Save(); return new(r.Id, r.Deadline);
        }
    }
    public bool Charge(string id, Principal p, AgentDefinition a, bool model = false, long tokens = 0)
    {
        lock (gate)
        {
            if (!runs.TryGetValue(id, out var r) || r.Principal != p.Name || r.Closed || r.Deadline <= DateTimeOffset.UtcNow ||
                (model ? r.Iterations >= a.Budgets.MaxIterations ||
                    a.Budgets.MaxReservedTokensPerRun is { } tokenLimit && r.Tokens + tokens > tokenLimit : r.Tools >= a.Budgets.MaxToolCalls)) return false;
            runs[id] = model ? r with { Iterations = r.Iterations + 1, Tokens = r.Tokens + tokens } : r with { Tools = r.Tools + 1 };
            Save(); return true;
        }
    }
    public CancellationToken Cancellation(string id, string principal)
    {
        lock (gate) return runs.TryGetValue(id, out var r) && r.Principal == principal && !r.Closed && cancellation.TryGetValue(id, out var source)
            ? source.Token : new CancellationToken(true);
    }
    public void RecordUsage(string id, long tokens)
    {
        lock (gate) if (tokens >= 0 && runs.TryGetValue(id, out var r)) { runs[id] = r with { ActualTokens = r.ActualTokens + tokens }; Save(); }
    }
    public RunState? Get(string id, string principal)
    {
        lock (gate) return runs.TryGetValue(id, out var r) && r.Principal == principal && !r.Closed && r.Deadline > DateTimeOffset.UtcNow ? r : null;
    }
    public bool OwnsRetainedExecution(string id, string principal)
    {
        lock (gate) return runs.TryGetValue(id, out var r) && r.Principal == principal && r.Started >= DateTimeOffset.UtcNow.AddHours(-24);
    }
    public void Close(string id, string principal)
    {
        lock (gate) if (runs.TryGetValue(id, out var r) && r.Principal == principal) { if (cancellation.Remove(id, out var source)) { source.Cancel(); source.Dispose(); } runs[id] = r with { Closed = true }; finishes[id] = DateTimeOffset.UtcNow; store.Audit(principal, id, "run", Decision.Executed, "run-closed", id); Admission.RunDuration.Record((DateTimeOffset.UtcNow - r.Started).TotalSeconds); Save(); }
    }
    public object[] Snapshot(string principal)
    {
        lock (gate) return runs.Values.Where(r => r.Principal == principal && r.Started >= DateTimeOffset.UtcNow.AddHours(-24))
            .OrderByDescending(r => r.Started).Take(100).Select(r => (object)new { r.Id, r.Started, finished = finishes.TryGetValue(r.Id, out var end) ? (DateTimeOffset?)end : null,
                r.Deadline, r.Tools, r.Iterations, r.Closed, r.ActualTokens }).ToArray();
    }
    private void Save() { store.Write("runs.json", runs); store.Write("run-finishes.json", finishes); }
}
