using Herd.Contracts;
using Herd.Core;

internal static class TaskHistoryChecks
{
    public static int Run(string root, string temp)
    {
        int passed = 0;
        void Check(bool condition, string message) { if (!condition) throw new Exception(message); passed++; }
        void Reject(Action action)
        {
            try { action(); }
            catch (Exception error) when (error is InvalidDataException or InvalidOperationException or IOException or UnauthorizedAccessException) { passed++; return; }
            throw new Exception("Invalid task history operation accepted.");
        }
        var config = Wire.Parse<RuntimeConfig>(File.ReadAllText(Path.Combine(root, "config/runtime.example.json")));
        var definition = Wire.Parse<AgentDefinition>(File.ReadAllText(Path.Combine(root, "agents/suricata/agent.json")));
        var principal = config.Principals.Single(p => p.Name == "suricata");
        var directory = Path.Combine(temp, "task-history");
        using var store = new StateStore(directory);
        var ledger = new ExecutionLedger(store); var telemetry = new InferenceTelemetry(store);
        var history = new TaskHistory(store, ledger, telemetry);
        var ticket = ledger.Begin(principal, definition, "history-one");
        Reject(() => history.Begin(ticket.ExecutionId, "spider", "private question"));
        Reject(() => history.Begin(ticket.ExecutionId, principal.Name, new string('q', 4097)));
        var task = history.Begin(ticket.ExecutionId, principal.Name, "Public example question", "browser-request");
        Check(task.Question == "Public example question" && task.Usage.ActualTokens is null, "Question or unknown usage lost.");
        Check(history.List("spider").Length == 0 && history.Get(task.Id, "spider") is null, "Peer history leaked.");
        Reject(() => history.Begin(ticket.ExecutionId, principal.Name, "duplicate"));
        Reject(() => history.Finish(task.Id, "spider", new("returned", "forged")));
        Reject(() => history.Finish(task.Id, principal.Name, new("returned", new string('x', 65537))));
        Reject(() => history.Finish(task.Id, principal.Name, new("failed", "untrusted failure body")));
        var answer = "Room | Value\n--- | ---\nExample | Unknown\n<img onerror=alert(1)>";
        var done = history.Finish(task.Id, principal.Name, new("returned", answer));
        ledger.Close(task.Id, principal.Name);
        Check(done.Answer == answer && done.Status == "returned", "Public result was altered or mislabeled as verified success.");
        Check(history.Index()[0].Question == task.Question && history.Index()[0].RequestKey == "browser-request", "History index lost request binding.");
        Check(!File.ReadAllText(Path.Combine(directory, "audit.jsonl")).Contains(task.Question), "Question entered telemetry audit.");
        Reject(() => history.Finish(task.Id, principal.Name, new("returned", "replacement")));
        var next = ledger.Begin(principal, definition, "history-interrupted");
        Reject(() => history.Begin(next.ExecutionId, principal.Name, "Duplicate request key", "browser-request"));
        history.Begin(next.ExecutionId, principal.Name, "Interrupted example");
        var restarted = new TaskHistory(store, new ExecutionLedger(store), telemetry);
        var interrupted = restarted.Get(next.ExecutionId)!;
        Check(interrupted.Status == "uncertain" && interrupted.Answer is null && interrupted.Usage.ModelCalls is null, "Restart fabricated success or measured usage.");
        Check(restarted.Get(task.Id)!.Answer == answer, "Restart lost completed result.");
        if (OperatingSystem.IsLinux()) Check(new FileInfo(Path.Combine(directory, "operator-tasks.json")).UnixFileMode == (UnixFileMode.UserRead | UnixFileMode.UserWrite), "History file permissions.");
        var activeLedger = new ExecutionLedger(store);
        var third = activeLedger.Begin(principal, definition, "history-storage-failure");
        var active = new TaskHistory(store, activeLedger, telemetry);
        Directory.CreateDirectory(Path.Combine(directory, "operator-tasks.json.tmp"));
        Reject(() => active.Begin(third.ExecutionId, principal.Name, "Must not be accepted"));
        Check(active.List().Length == 2, "Failed durable write changed accepted memory state.");
        Directory.Delete(Path.Combine(directory, "operator-tasks.json.tmp"));
        store.Write("operator-tasks.json", Enumerable.Range(0, TaskHistory.Capacity).Select(_ => done with { Id = Guid.NewGuid().ToString("N") }).ToArray());
        var full = new TaskHistory(store, activeLedger, telemetry);
        Reject(() => full.Begin(third.ExecutionId, principal.Name, "History is full"));
        Check(full.List().Length == TaskHistory.Capacity, "History capacity silently evicted accepted data.");
        return passed;
    }
}
