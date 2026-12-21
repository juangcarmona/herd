namespace Herd.Core;

public sealed record AuditEvent(DateTimeOffset Timestamp, string Principal, string Execution, string Capability,
    string Decision, string Code, string Correlation, double? DurationMilliseconds = null, string? ErrorType = null);

public sealed record InferenceSample(string Id, string Principal, string ExecutionId, DateTimeOffset Started,
    double QueueMilliseconds, double DurationMilliseconds, long? InputTokens, long? OutputTokens,
    long? TotalTokens, int Attempts, string Status, string? TraceId);

public sealed class InferenceTelemetry(StateStore store)
{
    private readonly object gate = new();
    private readonly List<InferenceSample> samples = store.Read("inference-metrics.json", Array.Empty<InferenceSample>()).ToList();
    public void Record(InferenceSample sample)
    {
        lock (gate)
        {
            samples.Add(sample);
            samples.RemoveAll(s => s.Started < DateTimeOffset.UtcNow.AddHours(-24));
            if (samples.Count > 1024) samples.RemoveRange(0, samples.Count - 1024);
            store.Write("inference-metrics.json", samples);
        }
    }
    public InferenceSample[] Read(string principal)
    {
        lock (gate) return samples.Where(s => s.Principal == principal && s.Started >= DateTimeOffset.UtcNow.AddHours(-24)).TakeLast(120).ToArray();
    }
}
