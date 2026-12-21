using Herd.Contracts;

namespace Herd.Core;

// Private operator history, never model context or shared telemetry. Only the gateway writes it.
public sealed class PackProgress
{
    private const int MaximumCycles = 128, MaximumText = 65536;
    private readonly StateStore store;
    private readonly object gate = new();
    private List<PackModelCycle> cycles;
    private DateTimeOffset saved;

    public PackProgress(StateStore store)
    {
        this.store = store;
        cycles = store.Read("pack-model-progress.json", new List<PackModelCycle>()).TakeLast(MaximumCycles)
            .Select(c => c.State is "queued" or "streaming" ? c with { State = "interrupted" } : c).ToList();
        Save();
    }

    public PackModelCycle Begin(PackTurn turn, string execution)
    {
        lock (gate)
        {
            var now = DateTimeOffset.UtcNow;
            var cycle = new PackModelCycle(Guid.NewGuid().ToString("N"), turn.ThreadId, turn.Id, turn.Agent,
                execution, now, now, "queued");
            cycles.Add(cycle);
            if (cycles.Count > MaximumCycles) cycles.RemoveAt(0);
            Save(); return cycle;
        }
    }

    public PackModelCycle[] Read(string thread)
    { lock (gate) return cycles.Where(c => c.ThreadId == thread).ToArray(); }

    public void InterruptIfActive(string id)
    {
        lock (gate)
            if (cycles.Any(c => c.Id == id && c.State is "queued" or "streaming")) Update(id, state: "interrupted");
    }

    public void Update(string id, string? text = null, string? state = null, string? finish = null)
    {
        lock (gate)
        {
            var index = cycles.FindIndex(c => c.Id == id);
            if (index < 0) return;
            var old = cycles[index];
            var addition = text ?? "";
            var room = MaximumText - old.Text.Length;
            cycles[index] = old with { Text = old.Text + addition[..Math.Min(room, addition.Length)],
                Truncated = old.Truncated || addition.Length > room, State = state ?? old.State,
                FinishReason = finish ?? old.FinishReason, Updated = DateTimeOffset.UtcNow };
            if (state is not null || DateTimeOffset.UtcNow - saved > TimeSpan.FromMilliseconds(250)) Save();
        }
    }

    private void Save()
    { store.Write("pack-model-progress.json", cycles); saved = DateTimeOffset.UtcNow; }
}
