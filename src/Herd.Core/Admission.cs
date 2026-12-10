using System.Diagnostics;
using System.Diagnostics.Metrics;

namespace Herd.Core;

public sealed class Admission : IAsyncDisposable
{
    public static readonly ActivitySource Traces = new("Herd.Platform");
    public static readonly Meter Metrics = new("Herd.Platform");
    public static readonly Counter<long> ModelRequests = Metrics.CreateCounter<long>("herd.model.requests");
    public static readonly Counter<long> Failures = Metrics.CreateCounter<long>("herd.execution.failures");
    public static readonly Histogram<double> RunDuration = Metrics.CreateHistogram<double>("herd.run.duration", "s");
    public static readonly Counter<long> Tokens = Metrics.CreateCounter<long>("herd.model.tokens");
    public static readonly Counter<long> Decisions = Metrics.CreateCounter<long>("herd.capability.decisions");
    public static readonly Histogram<double> Latency = Metrics.CreateHistogram<double>("herd.model.duration", "s");
    private sealed record Work(string Principal, int Priority, DateTimeOffset Enqueued,
        Func<CancellationToken, Task<string>> Execute, CancellationToken Cancellation,
        TaskCompletionSource<string> Completion);
    private readonly List<Work> pending = [];
    private readonly HashSet<string> occupied = [];
    private readonly object gate = new();
    private readonly SemaphoreSlim signal = new(0);
    private readonly CancellationTokenSource stop = new();
    private readonly Task[] workers;
    private readonly int capacity;
    public bool IsIdle { get { lock (gate) return occupied.Count == 0; } }
    public Admission(int concurrency, int capacity)
    {
        this.capacity = capacity;
        Metrics.CreateObservableGauge("herd.inference.queue.depth", () => { lock (gate) return pending.Count; });
        workers = Enumerable.Range(0, concurrency).Select(_ => Task.Run(Worker)).ToArray();
    }
    public Task<string> Enqueue(string principal, int priority, Func<CancellationToken, Task<string>> execute, CancellationToken ct)
    {
        lock (gate)
        {
            ct.ThrowIfCancellationRequested();
            if (pending.Count >= capacity || !occupied.Add(principal)) throw new InvalidOperationException("Admission budget exceeded.");
            var done = new TaskCompletionSource<string>(TaskCreationOptions.RunContinuationsAsynchronously);
            pending.Add(new(principal, priority, DateTimeOffset.UtcNow, execute, ct, done));
            signal.Release(); return done.Task;
        }
    }
    public object Snapshot(string principal)
    {
        lock (gate) return new { active = occupied.Count - pending.Count, queued = pending.Count,
            concurrency = workers.Length, capacity, ownQueued = pending.Any(w => w.Principal == principal),
            ownRunning = occupied.Contains(principal) && !pending.Any(w => w.Principal == principal) };
    }
    private async Task Worker()
    {
        try
        {
            while (true)
            {
                await signal.WaitAsync(stop.Token);
                Work? next;
                lock (gate)
                {
                    // Aging eventually outranks the fixed, operator-selected health priority.
                    next = pending.OrderBy(w => w.Priority - (DateTimeOffset.UtcNow - w.Enqueued).TotalSeconds / 2).FirstOrDefault();
                    if (next is not null) pending.Remove(next);
                }
                if (next is null) continue;
                try
                {
                    next.Cancellation.ThrowIfCancellationRequested();
                    using var linked = CancellationTokenSource.CreateLinkedTokenSource(stop.Token, next.Cancellation);
                    next.Completion.TrySetResult(await next.Execute(linked.Token));
                }
                catch (OperationCanceledException) { next.Completion.TrySetCanceled(); }
                catch (Exception ex) { next.Completion.TrySetException(ex); }
                finally { lock (gate) occupied.Remove(next.Principal); }
            }
        }
        catch (OperationCanceledException) { }
    }
    public async ValueTask DisposeAsync()
    {
        stop.Cancel(); await Task.WhenAll(workers);
        lock (gate) foreach (var w in pending) w.Completion.TrySetCanceled();
        stop.Dispose(); signal.Dispose();
    }
}
