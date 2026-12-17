namespace Herd.Contracts;

// Experimental read-only node transport. It is separate from legacy EdgeBatch ingestion.
public static class NodeReadProtocol
{
    public const string Version = "herd-node-read/1";
    public const string Capability = "node.inventory.read";
    public const string Resource = "inventory";
    public const int RequestBytes = 8192;
    public const int ResultBytes = 32768;
    public const int MaxInstances = 32;
    public const int DeadlineMilliseconds = 2000;
}

public sealed record NodeGatewayConfig(string ListenAddress, int Port, string CertificateFile,
    string PrivateKeyFile, string TrustCertificateFile, string PolicyFile);
public sealed record NodeGatewayPolicy(NodeEnrollment[] Nodes);
public sealed record NodeEnrollment(string Node, string CertificateSha256, string[] RuntimeInstances);
public sealed record NodeReadRequest(string Protocol, string RequestId, string Node, string OriginAgent,
    string Capability, string Resource, string[] RuntimeInstances, long IssuedAtMs, long DeadlineMs);
public sealed record NodeReadPoll(NodeReadRequest? Request, string? RequestDigest);
public sealed record NodeReadReply(string Protocol, string RequestId, string Node, string RequestDigest,
    string Status, NodeInventorySample? Sample);
public sealed record NodeInventorySample(long SampledAtMs, NodeHostResources Resources,
    NodeRuntimeObservation[] Runtimes);
public sealed record NodeHostResources(double Load1, double Load5, double Load15, ulong MemoryTotalKib,
    ulong MemoryAvailableKib, double? CpuUsagePercent, ulong? RootDiskTotalBytes, ulong? RootDiskAvailableBytes);
public sealed record NodeRuntimeObservation(string? ServiceId, string InstanceId, string Node,
    string RuntimeKind, string? RuntimeId, string State, string EvidenceSource, long? ObservedAtMs,
    int FreshnessSeconds);
