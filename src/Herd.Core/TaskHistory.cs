using Herd.Contracts;

namespace Herd.Core;

// Public operator product data, deliberately separate from inference telemetry and audit.
public sealed class TaskHistory
{
    public const int Capacity = 1000;
    private readonly StateStore store;
    private readonly ExecutionLedger ledger;
    private readonly InferenceTelemetry telemetry;
    private readonly object gate = new();
    private AgentTask[] tasks;

    public TaskHistory(StateStore store, ExecutionLedger ledger, InferenceTelemetry telemetry)
    {
        this.store = store; this.ledger = ledger; this.telemetry = telemetry;
        tasks = store.Read("operator-tasks.json", Array.Empty<AgentTask>());
        if (tasks.Any(t => t.Status == "running"))
            Save(tasks.Select(t => t.Status == "running" ? End(Project(t), "uncertain", null) : t).ToArray());
    }

    public AgentTask Begin(string execution, string principal, string question, string? requestKey = null)
    {
        lock (gate)
        {
            if (string.IsNullOrWhiteSpace(question) || question.Length > 4096 || question.Contains('\0'))
                throw new InvalidDataException("Invalid public question.");
            if (requestKey is not null && !Configuration.IsId(requestKey)) throw new InvalidDataException("Invalid request key.");
            var run = ledger.Get(execution, principal) ?? throw new InvalidDataException("Active owned execution required.");
            if (tasks.Any(t => t.Id == execution)) throw new InvalidOperationException("Task already recorded.");
            if (requestKey is not null && tasks.Any(t => t.Agent == principal && t.RequestKey == requestKey))
                throw new InvalidOperationException("Request key already accepted.");
            if (tasks.Length >= Capacity) throw new InvalidOperationException("Operator history is full.");
            var task = new AgentTask(execution, principal, question, "running", run.Started, run.Deadline,
                null, null, [], new(0, 0, null), requestKey);
            Save([..tasks, task]);
            return Project(task);
        }
    }

    public AgentTask Finish(string execution, string principal, RecordTaskResult result)
    {
        lock (gate)
        {
            var task = tasks.SingleOrDefault(t => t.Id == execution && t.Agent == principal)
                ?? throw new InvalidDataException("Owned task required.");
            if (task.Status != "running") throw new InvalidOperationException("Task is already terminal.");
            if (result.Status is not ("returned" or "failed" or "cancelled") ||
                (result.Status == "returned" ? string.IsNullOrWhiteSpace(result.Answer) : result.Answer is not null) ||
                result.Answer is { } answer && (answer.Length > 65536 || answer.Contains('\0')))
                throw new InvalidDataException("Invalid public result.");
            if (result.Status == "returned" && ledger.Get(execution, principal) is null)
                throw new InvalidDataException("Active owned execution required for a response.");
            var terminal = End(Project(task), result.Status, result.Answer);
            Save(tasks.Select(t => t.Id == task.Id ? terminal : t).ToArray());
            return terminal;
        }
    }

    public AgentTask[] List(string? principal = null)
    {
        lock (gate)
        {
            if (tasks.Any(t => t.Status == "running" && ledger.Get(t.Id, t.Agent) is null))
                Save(tasks.Select(t => t.Status == "running" && ledger.Get(t.Id, t.Agent) is null
                    ? End(Project(t), "uncertain", null) : t).ToArray());
            return tasks.Where(t => principal is null || t.Agent == principal)
                .OrderByDescending(t => t.Created).Select(Project).ToArray();
        }
    }

    public AgentTask? Get(string id, string? principal = null) => List(principal).SingleOrDefault(t => t.Id == id);
    public RequestSummary[] Index(string? principal = null) => List(principal).Select(t =>
        new RequestSummary(t.Id, "individual", t.Agent, t.Question[..Math.Min(t.Question.Length, 200)], t.Status, t.Created, t.RequestKey)).ToArray();

    private AgentTask Project(AgentTask task)
    {
        if (task.Status != "running") return task;
        var events = store.AuditTail(task.Agent).Where(e => e.Execution == task.Id)
            .Select(e => new TaskActivity(task.Agent, e.Capability, ActivityText(e), e.Timestamp)).ToArray();
        var run = ledger.Get(task.Id, task.Agent);
        var samples = telemetry.Read(task.Agent).Where(s => s.ExecutionId == task.Id).ToArray();
        var projected = task with
        {
            Activity = events,
            Usage = new(run?.Iterations, run?.Tools,
                samples.Length > 0 && samples.All(s => s.TotalTokens is not null) ? samples.Sum(s => s.TotalTokens!.Value) : null)
        };
        return projected;
    }

    private static AgentTask End(AgentTask task, string status, string? answer) => task with
    {
        Status = status, Answer = answer, Finished = DateTimeOffset.UtcNow,
        Activity = [..task.Activity, new(task.Agent, "result", status switch
        {
            "returned" => "Public response saved.", "failed" => "Query ended without a retained response.",
            "cancelled" => "Query cancelled.", _ => "Work was interrupted or expired; its outcome is uncertain."
        }, DateTimeOffset.UtcNow)]
    };

    private static string ActivityText(AuditEvent activity) => activity.Code switch
    {
        "run-started" => "Execution started.", "run-closed" => "Execution closed.",
        "response-completed" => "Model response received.", "adapter-completed" => "Authorized read completed: " + activity.Capability,
        _ => activity.Capability + " · " + activity.Code + " · " + activity.Decision
    };

    private void Save(AgentTask[] value)
    {
        store.Write("operator-tasks.json", value);
        tasks = value;
    }
}
