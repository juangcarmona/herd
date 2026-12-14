namespace Herd.Contracts;

public sealed record RecordTaskQuestion(string Question, string? RequestKey = null);
public sealed record RecordTaskResult(string Status, string? Answer = null);
public sealed record TaskActivity(string Agent, string Kind, string Text, DateTimeOffset Timestamp);
public sealed record TaskMeasurements(int? ModelCalls, int? ToolCalls, long? ActualTokens);
public sealed record AgentTask(string Id, string Agent, string Question, string Status, DateTimeOffset Created,
    DateTimeOffset Deadline, string? Answer, DateTimeOffset? Finished, TaskActivity[] Activity, TaskMeasurements Usage, string? RequestKey = null);
public sealed record RequestSummary(string Id, string Kind, string Agent, string Question, string Status, DateTimeOffset Created, string? RequestKey = null);
