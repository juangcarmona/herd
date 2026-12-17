using Herd.Contracts;
using System.Globalization;
using System.Net;
using System.Security.Cryptography;
using System.Security.Cryptography.X509Certificates;
using System.Text;
using System.Text.Json;
using System.Text.RegularExpressions;
using System.Runtime.InteropServices;

namespace Herd.Core;

public sealed class NodeReadException(Decision decision, string code) : Exception(code)
{
    public Decision Decision { get; } = decision;
    public string Code { get; } = code;
}

public sealed class NodeReadCoordinator(NodeGatewayConfig config)
{
    private sealed class Pending(NodeReadRequest request, string digest, NodeEnrollment enrollment)
    {
        public NodeReadRequest Request { get; } = request;
        public string Digest { get; } = digest;
        public NodeEnrollment Enrollment { get; } = enrollment;
        public TaskCompletionSource<NodeReadReply> Completion { get; } = new(TaskCreationOptions.RunContinuationsAsynchronously);
        public bool Polled { get; set; }
    }

    private readonly object gate = new();
    private readonly Dictionary<string, Pending> pending = new(StringComparer.Ordinal);
    private static readonly Regex HexDigest = new("^[0-9a-f]{64}$", RegexOptions.CultureInvariant);

    public async Task<JsonElement> Invoke(Principal principal, CapabilityRequest capability, CancellationToken cancellationToken)
    {
        var enrollment = NodeGatewaySecurity.ReadPolicy(config).Nodes.SingleOrDefault(x => x.Node == capability.Node);
        if (enrollment is null || capability.Resource != NodeReadProtocol.Resource)
            throw new NodeReadException(Decision.Denied, "node-not-enrolled-or-runtime-not-selected");

        var now = DateTimeOffset.UtcNow.ToUnixTimeMilliseconds();
        var requestedDeadline = capability.Deadline.ToUnixTimeMilliseconds();
        var request = new NodeReadRequest(NodeReadProtocol.Version, Guid.NewGuid().ToString("N"), enrollment.Node,
            principal.Name, NodeReadProtocol.Capability, NodeReadProtocol.Resource, enrollment.RuntimeInstances,
            now, Math.Min(requestedDeadline, now + NodeReadProtocol.DeadlineMilliseconds));
        var raw = JsonSerializer.Serialize(request, Wire.Json);
        var bytes = Encoding.UTF8.GetBytes(raw);
        if (bytes.Length > NodeReadProtocol.RequestBytes)
            throw new NodeReadException(Decision.InvalidRequest, "node-request-too-large");
        var digest = Convert.ToHexString(SHA256.HashData(bytes)).ToLowerInvariant();
        var item = new Pending(request, digest, enrollment);
        lock (gate)
        {
            PruneExpired();
            if (pending.Count >= 32) throw new NodeReadException(Decision.BudgetExceeded, "node-read-capacity");
            pending.Add(request.RequestId, item);
        }

        try
        {
            var remaining = Math.Max(1, request.DeadlineMs - DateTimeOffset.UtcNow.ToUnixTimeMilliseconds());
            using var timeout = CancellationTokenSource.CreateLinkedTokenSource(cancellationToken);
            timeout.CancelAfter(TimeSpan.FromMilliseconds(remaining));
            NodeReadReply reply;
            try { reply = await item.Completion.Task.WaitAsync(timeout.Token); }
            catch (OperationCanceledException) when (!cancellationToken.IsCancellationRequested)
            { throw new NodeReadException(Decision.ExecutionFailed, "node-read-indeterminate"); }

            if (reply.Status == "denied") throw new NodeReadException(Decision.Denied, "node-read-denied");
            if (reply.Status == "unavailable") throw new NodeReadException(Decision.ExecutionFailed, "node-unavailable");
            return JsonSerializer.SerializeToElement(new
            {
                protocol = NodeReadProtocol.Version, requestId = request.RequestId, requestDigest = digest,
                node = request.Node, originAgent = principal.Name, capability = request.Capability,
                resource = request.Resource, evidenceKind = "Observed", source = "node-runtime-inventory",
                sample = reply.Sample
            }, Wire.Json);
        }
        finally { lock (gate) pending.Remove(request.RequestId); }
    }

    public NodeReadPoll Poll(X509Certificate2 certificate)
    {
        var enrollment = NodeGatewaySecurity.MatchCertificate(config, certificate);
        lock (gate)
        {
            PruneExpired();
            var item = pending.Values.FirstOrDefault(x => x.Request.Node == enrollment.Node && !x.Polled);
            if (item is null) return new(null, null);
            var current = NodeGatewaySecurity.ReadPolicy(config).Nodes.SingleOrDefault(x => x.Node == enrollment.Node);
            if (current is null || !NodeGatewaySecurity.SameEnrollment(current, item.Enrollment))
            { pending.Remove(item.Request.RequestId); return new(null, null); }
            item.Polled = true;
            return new(item.Request, item.Digest);
        }
    }

    public bool Complete(X509Certificate2 certificate, NodeReadReply reply)
    {
        var enrollment = NodeGatewaySecurity.MatchCertificate(config, certificate);
        if (reply is null || !Guid.TryParseExact(reply.RequestId, "N", out var requestId) ||
            requestId.ToString("N") != reply.RequestId) return false;
        lock (gate)
        {
            PruneExpired();
            if (!pending.TryGetValue(reply.RequestId, out var item) || !item.Polled ||
                item.Request.Node != enrollment.Node || !NodeGatewaySecurity.SameEnrollment(enrollment, item.Enrollment) ||
                reply.Protocol != NodeReadProtocol.Version || reply.Node != enrollment.Node ||
                reply.RequestDigest != item.Digest || !HexDigest.IsMatch(reply.RequestDigest) ||
                reply.Status is not ("observed" or "denied" or "unavailable")) return false;
            if (reply.Status == "observed")
            {
                if (reply.Sample is null || !ValidSample(item, reply.Sample)) return false;
            }
            else if (reply.Sample is not null) return false;
            pending.Remove(reply.RequestId);
            item.Completion.TrySetResult(reply);
            return true;
        }
    }

    private static bool ValidSample(Pending item, NodeInventorySample sample)
    {
        var now = DateTimeOffset.UtcNow.ToUnixTimeMilliseconds();
        var time = sample.SampledAtMs;
        if (time < item.Request.IssuedAtMs - 1000 || time > item.Request.DeadlineMs + 1000 || time > now + 1000 ||
            sample.Resources is null || !ValidResources(sample.Resources) || sample.Runtimes is null || sample.Runtimes.Length > NodeReadProtocol.MaxInstances ||
            sample.Runtimes.Any(x => x is null) ||
            sample.Runtimes.Select(x => x.InstanceId).Distinct(StringComparer.Ordinal).Count() != sample.Runtimes.Length ||
            !sample.Runtimes.Select(x => x.InstanceId).Order(StringComparer.Ordinal)
                .SequenceEqual(item.Enrollment.RuntimeInstances.Order(StringComparer.Ordinal), StringComparer.Ordinal)) return false;

        foreach (var runtime in sample.Runtimes)
        {
            bool unknownRuntime = runtime.RuntimeKind == "unknown";
            if (!Configuration.IsId(runtime.InstanceId) || runtime.Node != item.Request.Node || runtime.FreshnessSeconds is < 1 or > 30 ||
                runtime.RuntimeId is { } id && (id.Length > 128 || !Regex.IsMatch(id, "^[A-Za-z0-9._:-]+$", RegexOptions.CultureInvariant))) return false;
            if (unknownRuntime)
            {
                if (runtime.ServiceId is not null || runtime.RuntimeId is not null || runtime.ObservedAtMs is not null ||
                    runtime.State != "unknown" || runtime.EvidenceSource != "unknown") return false;
                continue;
            }
            if (!Configuration.IsId(runtime.ServiceId) || runtime.RuntimeKind is not ("container" or "systemd" or "process") ||
                runtime.State is not ("active" or "inactive" or "failed" or "unknown") ||
                runtime.EvidenceSource is not ("local-proc" or "local-runtime-projection" or "unknown") ||
                runtime.InstanceId is null) return false;
            bool fresh = runtime.ObservedAtMs is long observed && observed <= now + 1000 &&
                now - observed <= Math.Min(30, runtime.FreshnessSeconds) * 1000L;
            if (fresh)
            {
                if (runtime.EvidenceSource == "unknown" || runtime.State == "unknown") return false;
            }
            else if (runtime.State != "unknown" || runtime.EvidenceSource != "unknown") return false;
        }
        return true;
    }

    private static bool ValidResources(NodeHostResources value) =>
        double.IsFinite(value.Load1) && value.Load1 >= 0 && value.Load1 <= 1_000_000 &&
        double.IsFinite(value.Load5) && value.Load5 >= 0 && value.Load5 <= 1_000_000 &&
        double.IsFinite(value.Load15) && value.Load15 >= 0 && value.Load15 <= 1_000_000 &&
        value.MemoryTotalKib > 0 && value.MemoryAvailableKib <= value.MemoryTotalKib &&
        (value.CpuUsagePercent is null || double.IsFinite(value.CpuUsagePercent.Value) && value.CpuUsagePercent is >= 0 and <= 100) &&
        (value.RootDiskTotalBytes is null || value.RootDiskTotalBytes > 0) &&
        (value.RootDiskAvailableBytes is null || value.RootDiskTotalBytes is not null && value.RootDiskAvailableBytes <= value.RootDiskTotalBytes);

    private void PruneExpired()
    {
        var now = DateTimeOffset.UtcNow.ToUnixTimeMilliseconds();
        foreach (var key in pending.Where(x => x.Value.Request.DeadlineMs < now).Select(x => x.Key).ToArray())
        {
            var item = pending[key]; pending.Remove(key);
            item.Completion.TrySetException(new NodeReadException(Decision.ExecutionFailed, "node-read-indeterminate"));
        }
    }
}

public static class NodeGatewaySecurity
{
    [DllImport("libc", SetLastError = true)] private static extern int statx(int directory, string path, int flags, uint mask, [Out] byte[] metadata);
    [DllImport("libc")] private static extern uint geteuid();
    private const uint StatxUidMode = 0x8 | 0x2;
    private const int AtSymlinkNoFollow = 0x100;
    private const ushort FileTypeMask = 0xf000, RegularFile = 0x8000, DirectoryFile = 0x4000, SymlinkFile = 0xa000;
    private const ushort StickyBit = 0x0200;

    public static void ValidateConfiguration(NodeGatewayConfig config)
    {
        if (!IPAddress.TryParse(config.ListenAddress, out var address) || !PrivateAddress(address) ||
            config.Port is < 1024 or > 65535 || config.Port == 17640 ||
            !Absolute(config.CertificateFile) || !Absolute(config.PrivateKeyFile) || !Absolute(config.TrustCertificateFile) || !Absolute(config.PolicyFile))
            throw new InvalidDataException("Invalid node gateway configuration.");
        foreach (var path in new[] { config.CertificateFile, config.PrivateKeyFile, config.TrustCertificateFile, config.PolicyFile }) EnsureOwnerOnly(path);
        _ = ReadPolicy(config);
        using var root = LoadCertificate(config.TrustCertificateFile);
        using var server = X509Certificate2.CreateFromPemFile(config.CertificateFile, config.PrivateKeyFile);
        if (!server.HasPrivateKey || !ChainValid(server, root, "1.3.6.1.5.5.7.3.1")) throw new InvalidDataException("Node gateway server certificate is not trusted.");
    }

    public static NodeGatewayPolicy ReadPolicy(NodeGatewayConfig config)
    {
        EnsureOwnerOnly(config.PolicyFile);
        var info = new FileInfo(config.PolicyFile);
        if (info.Length > 32 * 1024) throw new InvalidDataException("Node enrollment policy exceeds limit.");
        var policy = Wire.Parse<NodeGatewayPolicy>(File.ReadAllText(config.PolicyFile));
        if (policy.Nodes is null || policy.Nodes.Length > 256 ||
            policy.Nodes.Any(x => !Configuration.IsId(x.Node) || x.CertificateSha256 is null ||
                !Regex.IsMatch(x.CertificateSha256, "^[0-9a-f]{64}$", RegexOptions.CultureInvariant) ||
                x.RuntimeInstances is not { Length: > 0 and <= NodeReadProtocol.MaxInstances } ||
                x.RuntimeInstances.Any(id => !Configuration.IsId(id)) || x.RuntimeInstances.Distinct(StringComparer.Ordinal).Count() != x.RuntimeInstances.Length) ||
            policy.Nodes.Select(x => x.Node).Distinct(StringComparer.Ordinal).Count() != policy.Nodes.Length ||
            policy.Nodes.Select(x => x.CertificateSha256).Distinct(StringComparer.Ordinal).Count() != policy.Nodes.Length)
            throw new InvalidDataException("Invalid protected node enrollment policy.");
        return policy;
    }

    public static X509Certificate2 LoadServerCertificate(NodeGatewayConfig config) =>
        X509Certificate2.CreateFromPemFile(config.CertificateFile, config.PrivateKeyFile);

    private static X509Certificate2 LoadCertificate(string path) =>
        X509Certificate2.CreateFromPem(File.ReadAllText(path));

    public static bool ValidateClientCertificate(NodeGatewayConfig config, X509Certificate2? certificate)
    {
        if (certificate is null) return false;
        try
        {
            var fingerprint = Fingerprint(certificate);
            if (!ReadPolicy(config).Nodes.Any(x => x.CertificateSha256 == fingerprint)) return false;
            EnsureOwnerOnly(config.TrustCertificateFile);
            using var root = LoadCertificate(config.TrustCertificateFile);
            return ChainValid(certificate, root, "1.3.6.1.5.5.7.3.2");
        }
        catch (Exception ex) when (ex is IOException or CryptographicException or InvalidDataException or JsonException) { return false; }
    }

    public static NodeEnrollment MatchCertificate(NodeGatewayConfig config, X509Certificate2 certificate)
    {
        if (!ValidateClientCertificate(config, certificate)) throw new UnauthorizedAccessException("Node certificate rejected.");
        return ReadPolicy(config).Nodes.Single(x => x.CertificateSha256 == Fingerprint(certificate));
    }

    public static bool SameEnrollment(NodeEnrollment left, NodeEnrollment right) => left.Node == right.Node &&
        left.CertificateSha256 == right.CertificateSha256 && left.RuntimeInstances.Order(StringComparer.Ordinal)
            .SequenceEqual(right.RuntimeInstances.Order(StringComparer.Ordinal), StringComparer.Ordinal);

    private static bool ChainValid(X509Certificate2 certificate, X509Certificate2 root, string requiredEku)
    {
        var now = DateTime.UtcNow;
        if (now < certificate.NotBefore.ToUniversalTime() || now > certificate.NotAfter.ToUniversalTime()) return false;
        var eku = certificate.Extensions.OfType<X509EnhancedKeyUsageExtension>().SingleOrDefault();
        if (eku is null || !eku.EnhancedKeyUsages.Cast<Oid>().Any(x => x.Value == requiredEku) ||
            certificate.Extensions.OfType<X509BasicConstraintsExtension>().SingleOrDefault()?.CertificateAuthority != false) return false;
        using var chain = new X509Chain();
        chain.ChainPolicy.TrustMode = X509ChainTrustMode.CustomRootTrust;
        chain.ChainPolicy.CustomTrustStore.Add(root);
        chain.ChainPolicy.RevocationMode = X509RevocationMode.NoCheck;
        chain.ChainPolicy.DisableCertificateDownloads = true;
        chain.ChainPolicy.VerificationFlags = X509VerificationFlags.NoFlag;
        return chain.Build(certificate);
    }

    private static string Fingerprint(X509Certificate2 certificate) => Convert.ToHexString(SHA256.HashData(certificate.RawData)).ToLowerInvariant();
    private static bool Absolute(string path) => !string.IsNullOrWhiteSpace(path) && Path.IsPathFullyQualified(path);
    private static bool PrivateAddress(IPAddress address)
    {
        if (IPAddress.IsLoopback(address)) return true;
        var bytes = address.GetAddressBytes();
        if (address.AddressFamily == System.Net.Sockets.AddressFamily.InterNetwork)
            return bytes[0] == 10 || bytes[0] == 172 && bytes[1] is >= 16 and <= 31 || bytes[0] == 192 && bytes[1] == 168;
        return address.AddressFamily == System.Net.Sockets.AddressFamily.InterNetworkV6 && address.IsIPv6UniqueLocal;
    }

    private static void EnsureOwnerOnly(string path)
    {
        if (!OperatingSystem.IsLinux() || !Absolute(path)) throw new InvalidDataException("Protected node gateway file unavailable.");
        var full = Path.GetFullPath(path);
        var parts = full.Split(Path.DirectorySeparatorChar, StringSplitOptions.RemoveEmptyEntries);
        var current = Path.DirectorySeparatorChar.ToString();
        foreach (var part in parts.Take(parts.Length - 1))
        {
            current = Path.Combine(current, part);
            var directory = ReadMetadata(current);
            uint directoryUid = BitConverter.ToUInt32(directory, 20);
            ushort directoryMode = BitConverter.ToUInt16(directory, 28);
            if ((directoryMode & FileTypeMask) != DirectoryFile || directoryUid != 0 && directoryUid != geteuid())
                throw new InvalidDataException("Node gateway parent directories must be trusted service or root directories.");
            bool stickyWorldWritableRoot = directoryUid == 0 && (directoryMode & StickyBit) != 0;
            if ((directoryMode & 0x12) != 0 && !stickyWorldWritableRoot)
                throw new InvalidDataException($"Node gateway parent directory is writable by group or other: {current} ({directoryMode:x4}, uid {directoryUid}).");
        }
        var mode = ReadMetadata(full);
        uint uid = BitConverter.ToUInt32(mode, 20);
        ushort permissions = BitConverter.ToUInt16(mode, 28);
        if ((permissions & FileTypeMask) == SymlinkFile || (permissions & FileTypeMask) != RegularFile ||
            uid != geteuid() || (permissions & 0x3f) != 0)
            throw new InvalidDataException("Node gateway files must be owned by the service user and inaccessible to group/other.");
    }

    private static byte[] ReadMetadata(string path)
    {
        var metadata = new byte[256];
        if (statx(-100, path, AtSymlinkNoFollow, StatxUidMode, metadata) != 0)
            throw new InvalidDataException("Protected node gateway file metadata unavailable.");
        return metadata;
    }
}
