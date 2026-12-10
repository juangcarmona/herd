using Herd.Contracts;
using System.Text.Json;
using System.Security.Cryptography;
using System.Text;

namespace Herd.Core;

public sealed class StateStore : IDisposable
{
    private readonly string directory;
    private readonly FileStream ownership;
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
    public void Audit(string principal, string execution, string capability, Decision decision, string code, string correlation)
    {
        // Metadata only: no prompts, arguments, credentials or collector payloads.
        var line = JsonSerializer.Serialize(new { timestamp = DateTimeOffset.UtcNow, principal, execution, capability,
            decision = decision.ToString(), code, correlation }, Wire.Json);
        var path = Path.Combine(directory, "audit.jsonl");
        if (File.Exists(path) && new FileInfo(path).Length > 8 * 1024 * 1024) File.Move(path, path + ".1", true);
        File.AppendAllText(path, line + "\n");
        if (OperatingSystem.IsLinux()) File.SetUnixFileMode(path, UnixFileMode.UserRead | UnixFileMode.UserWrite);
    }
    public static string Digest(string value) => Convert.ToHexString(SHA256.HashData(Encoding.UTF8.GetBytes(value)));
    public void Dispose() => ownership.Dispose();
}

public sealed record RunState(string Id, string Principal, string EventHash, DateTimeOffset Started,
    DateTimeOffset Deadline, int Tools = 0, int Iterations = 0, bool Closed = false, long Tokens = 0);
public sealed class ExecutionLedger
{
    private readonly StateStore store;
    private readonly object gate = new();
    private readonly Dictionary<string, RunState> runs;
    public ExecutionLedger(StateStore store)
    {
        this.store = store;
        runs = store.Read("runs.json", new Dictionary<string, RunState>());
        foreach (var k in runs.Keys.ToArray()) runs[k] = runs[k] with { Closed = true };
    }
    public RunTicket Begin(Principal p, AgentDefinition a, string eventId)
    {
        lock (gate)
        {
            if (!Configuration.IsId(eventId)) throw new InvalidDataException("Invalid event ID.");
            var now = DateTimeOffset.UtcNow;
            foreach (var k in runs.Where(k => k.Value.Started < now.AddHours(-24)).Select(k => k.Key).ToArray()) runs.Remove(k);
            if (runs.Values.Any(r => r.Principal == p.Name && r.EventHash == StateStore.Digest(eventId)))
                throw new InvalidOperationException("Duplicate event.");
            var recent = runs.Values.Where(r => r.Principal == p.Name && r.Started > now.AddHours(-1)).ToArray();
            if (recent.Length >= a.Budgets.MaxRunsPerHour || recent.Any(r => !r.Closed && r.Deadline > now) || runs.Count >= 8192)
                throw new InvalidOperationException("Run budget exceeded.");
            var r = new RunState(Guid.NewGuid().ToString("N"), p.Name, StateStore.Digest(eventId), now, now.AddSeconds(a.Budgets.MaxRunSeconds));
            runs.Add(r.Id, r); Save(); return new(r.Id, r.Deadline);
        }
    }
    public bool Charge(string id, Principal p, AgentDefinition a, bool model = false, long tokens = 0)
    {
        lock (gate)
        {
            if (!runs.TryGetValue(id, out var r) || r.Principal != p.Name || r.Closed || r.Deadline <= DateTimeOffset.UtcNow ||
                (model ? r.Iterations >= a.Budgets.MaxIterations : r.Tools >= a.Budgets.MaxToolCalls)) return false;
            runs[id] = model ? r with { Iterations = r.Iterations + 1, Tokens = r.Tokens + tokens } : r with { Tools = r.Tools + 1 };
            Save(); return true;
        }
    }
    public RunState? Get(string id, string principal)
    {
        lock (gate) return runs.TryGetValue(id, out var r) && r.Principal == principal && !r.Closed && r.Deadline > DateTimeOffset.UtcNow ? r : null;
    }
    public void Close(string id, string principal)
    {
        lock (gate) if (runs.TryGetValue(id, out var r) && r.Principal == principal) { runs[id] = r with { Closed = true }; Save(); }
    }
    private void Save() => store.Write("runs.json", runs);
}
