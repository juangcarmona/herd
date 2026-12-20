using OpenTelemetry;
using OpenTelemetry.Logs;
using Herd.Core;
using Herd.Contracts;

// Match the shared metadata-only contract before the exporter sees any log body.
internal sealed class SafeTelemetryLogProcessor : BaseProcessor<LogRecord>
{
    private static readonly HashSet<string> Fields = ["event.name", "error.type", "herd.execution.id", "herd.task.id", "herd.agent.id", "herd.attempt"];
    private static readonly HashSet<string> Events = ["run-started", "run-closed", "adapter-completed", "worker-interrupted",
        "telemetry-source-unavailable", "telemetry-source-denied", "telemetry-timeout", "cancelled", "cancelled-quarantined"];
    private static readonly HashSet<string> Errors = ["transport", "model-response", "cancelled", "json", "io", "arguments", "operation"];
    internal static KeyValuePair<string, object?>[] OperationalFields(AuditEvent e)
    {
        var outcome = Enum.TryParse<Decision>(e.Decision, out var decision) && Enum.IsDefined(decision)
            ? decision.ToString().ToLowerInvariant() : "unknown";
        return [new("event.name", Events.Contains(e.Code) ? e.Code : "operation-" + outcome),
            new("herd.execution.id", Guid.TryParseExact(e.Execution, "N", out var execution) ? execution.ToString("N") : "invalid"),
            new("herd.agent.id", Configuration.IsId(e.Principal) ? e.Principal : "invalid"),
            new("error.type", e.ErrorType is not null && Errors.Contains(e.ErrorType) ? e.ErrorType :
                decision == Decision.ExecutionFailed ? "operation" : null)];
    }
    public override void OnEnd(LogRecord record)
    {
        record.Body = "metadata-only";
        record.FormattedMessage = "metadata-only";
        record.Exception = null;
        record.Attributes = record.Attributes?.Where(a => Fields.Contains(a.Key)).ToArray();
    }
}
