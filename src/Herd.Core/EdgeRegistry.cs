using Herd.Contracts;

namespace Herd.Core;

public sealed record NodeState(string Principal, string Node, string[] Capabilities, DateTimeOffset LastHeartbeat);
public sealed class EdgeRegistry
{
    private readonly StateStore store;
    private readonly object gate = new();
    private readonly Dictionary<string, NodeState> nodes;
    private readonly Dictionary<string, Observation> observations;
    private readonly Dictionary<string, string> batches;
    public EdgeRegistry(StateStore store)
    {
        this.store = store; nodes = store.Read("nodes.json", new Dictionary<string, NodeState>());
        observations = store.Read("observations.json", new Dictionary<string, Observation>());
        batches = store.Read("batches.json", new Dictionary<string, string>());
    }
    public bool Register(Principal p, EdgeRegistration request)
    {
        lock (gate)
        {
            if (p.Kind != "edge" || p.Nodes.Length != 1 || request.Node != p.Nodes[0] ||
                request.Capabilities is not { Length: > 0 and <= 16 } || request.Capabilities.Any(c => !p.Grants.Any(g => g.Capability == c && g.Node == request.Node))) return false;
            nodes[p.Name] = new(p.Name, request.Node, request.Capabilities, DateTimeOffset.UtcNow);
            store.Write("nodes.json", nodes); return true;
        }
    }
    public bool Heartbeat(Principal p)
    {
        lock (gate)
        {
            if (!nodes.TryGetValue(p.Name, out var n) || p.Kind != "edge") return false;
            nodes[p.Name] = n with { LastHeartbeat = DateTimeOffset.UtcNow }; store.Write("nodes.json", nodes); return true;
        }
    }
    public bool Ingest(Principal p, EdgeBatch batch)
    {
        lock (gate)
        {
            if (p.Kind != "edge" || !nodes.ContainsKey(p.Name) || !Configuration.IsId(batch.BatchId) ||
                batch.Observations is not { Length: > 0 and <= 32 } || batches.Count >= 8192) return false;
            string key = p.Name + ":" + batch.BatchId;
            var fingerprint = StateStore.Digest(System.Text.Json.JsonSerializer.Serialize(batch, Wire.Json));
            if (batches.TryGetValue(key, out var old)) return old == fingerprint;
            foreach (var o in batch.Observations)
                if (!Configuration.IsId(o.Id) || !Configuration.IsId(o.Resource) || !p.Nodes.Contains(o.Node) ||
                    o.Source != p.Name || o.Provenance != "edge:" + p.Name || o.EvidenceKind != EvidenceKind.Observed ||
                    !nodes[p.Name].Capabilities.Contains(o.Type) || o.Timestamp > DateTimeOffset.UtcNow.AddSeconds(30) ||
                    o.Timestamp < DateTimeOffset.UtcNow.AddDays(-1) || o.FreshnessSeconds is < 1 or > 3600 ||
                    o.Data.GetRawText().Length > 16384) return false;
            if (observations.Count + batch.Observations.Length > 1024) return false;
            foreach (var o in batch.Observations)
            {
                var observationKey = p.Name + ":" + o.Resource + ":" + o.Type;
                if (!observations.TryGetValue(observationKey, out var prior) || prior.Timestamp < o.Timestamp) observations[observationKey] = o;
            }
            store.Write("observations.json", observations); batches.Add(key, fingerprint); store.Write("batches.json", batches); return true;
        }
    }
    public object Health()
    {
        lock (gate) return nodes.Values.Select(n => new { n.Node,
            state = (DateTimeOffset.UtcNow - n.LastHeartbeat).TotalSeconds <= 90 ? "ready" : "unreachable",
            n.LastHeartbeat, n.Capabilities }).ToArray();
    }
    public Observation[] Read(string node, string type)
    { lock (gate) return observations.Values.Where(o => o.Node == node && o.Type == type).ToArray(); }
}
