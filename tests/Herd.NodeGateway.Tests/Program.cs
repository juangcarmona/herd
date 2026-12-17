using Herd.Contracts;
using Herd.Core;
using System.Security.Cryptography;
using System.Security.Cryptography.X509Certificates;
using System.Text.Json;

var rootPath = Path.Combine("/tmp", "herd-node-gateway-tests-" + Guid.NewGuid().ToString("N"));
Directory.CreateDirectory(rootPath);
SetPrivate(rootPath, true);
try
{
    using var caKey = RSA.Create(2048);
    var caRequest = new CertificateRequest("CN=Herd Test Root", caKey, HashAlgorithmName.SHA256, RSASignaturePadding.Pkcs1);
    caRequest.CertificateExtensions.Add(new X509BasicConstraintsExtension(true, false, 0, true));
    caRequest.CertificateExtensions.Add(new X509KeyUsageExtension(X509KeyUsageFlags.KeyCertSign | X509KeyUsageFlags.CrlSign, true));
    using var ca = caRequest.CreateSelfSigned(DateTimeOffset.UtcNow.AddDays(-5), DateTimeOffset.UtcNow.AddDays(5));
    using var client = Leaf("CN=node-home", ca, "1.3.6.1.5.5.7.3.2", out var clientKey);
    using var server = Leaf("CN=herd-test", ca, "1.3.6.1.5.5.7.3.1", out var serverKey);
    using var otherClient = Leaf("CN=other-node", ca, "1.3.6.1.5.5.7.3.2", out var otherKey);
    using var wrongUsage = Leaf("CN=wrong-usage", ca, "1.3.6.1.5.5.7.3.1", out var wrongUsageKey);
    using var expired = Leaf("CN=expired-node", ca, "1.3.6.1.5.5.7.3.2", out var expiredKey, true);
    Check(server.HasPrivateKey && server.GetRSAPublicKey()!.ExportParameters(false).Modulus!
        .SequenceEqual(serverKey.ExportParameters(false).Modulus!), "generated server certificate matches retained private key");
    var serverKeyPem = serverKey.ExportPkcs8PrivateKeyPem();
    using var pemPair = X509Certificate2.CreateFromPem(server.ExportCertificatePem(), serverKeyPem);
    Check(pemPair.HasPrivateKey, "server certificate and key PEM pair loads");
    using (var importedKey = RSA.Create())
    {
        importedKey.ImportFromPem(serverKeyPem);
        Check(server.GetRSAPublicKey()!.ExportParameters(false).Exponent!.SequenceEqual(importedKey.ExportParameters(false).Exponent!), "server PEM key roundtrip matches certificate");
    }

    var certFile = Save("server.pem", server.ExportCertificatePem());
    var keyFile = Save("server-key.pem", serverKeyPem);
    var trustFile = Save("root.pem", ca.ExportCertificatePem());
    var clientFile = Save("client.pem", client.ExportCertificatePem());
    var otherFile = Save("other.pem", otherClient.ExportCertificatePem());
    var policyFile = Path.Combine(rootPath, "policy.json");
    using var pemPairFromFiles = X509Certificate2.CreateFromPem(File.ReadAllText(certFile), File.ReadAllText(keyFile));
    Check(pemPairFromFiles.HasPrivateKey, "saved certificate and key PEM pair loads");
    var policy = new NodeGatewayPolicy([Enrollment("node-home", client, ["svc-api", "svc-db"])]);
    SavePolicy(policyFile, policy);
    var config = new NodeGatewayConfig("127.0.0.1", 17641, certFile, keyFile, trustFile, policyFile);

    NodeGatewaySecurity.ValidateConfiguration(config);
    using var clientFromPem = X509Certificate2.CreateFromPem(File.ReadAllText(clientFile));
    using var otherFromPem = X509Certificate2.CreateFromPem(File.ReadAllText(otherFile));
    Check(NodeGatewaySecurity.MatchCertificate(config, clientFromPem).Node == "node-home", "certificate maps to enrolled node");
    Check(!NodeGatewaySecurity.ValidateClientCertificate(config, otherFromPem), "trusted but unenrolled certificate rejected");
    SavePolicy(policyFile, new([Enrollment("node-home", wrongUsage, ["svc-api"])]));
    using var wrongUsagePublic = X509Certificate2.CreateFromPem(wrongUsage.ExportCertificatePem());
    Check(!NodeGatewaySecurity.ValidateClientCertificate(config, wrongUsagePublic), "serverAuth-only node certificate rejected");
    SavePolicy(policyFile, new([Enrollment("node-home", expired, ["svc-api"])]));
    using var expiredPublic = X509Certificate2.CreateFromPem(expired.ExportCertificatePem());
    Check(!NodeGatewaySecurity.ValidateClientCertificate(config, expiredPublic), "expired leaf rejected");
    SavePolicy(policyFile, policy);

    var coordinator = new NodeReadCoordinator(config);
    var principal = new Principal(1, "suricata", "agent", [], ["node-home"]);
    var capability = Capability();
    var invocation = coordinator.Invoke(principal, capability, CancellationToken.None);
    NodeReadPoll poll = new(null, null);
    for (var attempt = 0; attempt < 100 && poll.Request is null; attempt++)
    { poll = coordinator.Poll(clientFromPem); if (poll.Request is null) await Task.Delay(10); }
    Check(poll.Request is not null, "pending request becomes available to enrolled node");
    Check(coordinator.Poll(clientFromPem).Request is null, "poll delivers each pending request once");
    var request = poll.Request ?? throw new InvalidOperationException("Node request was not returned.");
    var rawRequest = JsonSerializer.Serialize(request, Wire.Json);
    var expectedDigest = Convert.ToHexString(SHA256.HashData(System.Text.Encoding.UTF8.GetBytes(rawRequest))).ToLowerInvariant();
    Check(expectedDigest == poll.RequestDigest && request.OriginAgent == "suricata", "canonical request digest and kernel principal binding");

    var now = DateTimeOffset.UtcNow.ToUnixTimeMilliseconds();
    var stale = Runtime("svc-api", "node-home", now - 60_000) with { State = "active", EvidenceSource = "local-runtime-projection" };
    var unknown = stale with { ServiceId = null, RuntimeKind = "unknown", RuntimeId = null, State = "unknown", EvidenceSource = "unknown", ObservedAtMs = null };
    var sample = Sample(request, now, [unknown, Runtime("svc-db", request.Node, now)]);
    var reply = new NodeReadReply(NodeReadProtocol.Version, request.RequestId, request.Node,
        poll.RequestDigest!, "observed", sample);
    Check(RejectsUnauthorized(() => coordinator.Complete(otherFromPem, reply)), "wrong certificate cannot submit result");
    Check(!coordinator.Complete(clientFromPem, reply with { Node = "other-node" }), "wrong-node result rejected");
    Check(!coordinator.Complete(clientFromPem, reply with { RequestDigest = new string('0', 64) }), "wrong digest rejected");
    Check(!coordinator.Complete(clientFromPem, reply with { Sample = null }), "observed result requires a sample");
    Check(!coordinator.Complete(clientFromPem, reply with { Sample = sample with { Resources = null! } }), "null resources rejected");
    Check(!coordinator.Complete(clientFromPem, reply with { Sample = sample with { Runtimes = [null!] } }), "null runtime entry rejected");
    Check(!coordinator.Complete(clientFromPem, reply with { Sample = Sample(request, now,
        [stale, Runtime("svc-db", request.Node, now)]) }), "stale runtime cannot be reported active");
    Check(coordinator.Complete(clientFromPem, reply), "enrolled node result accepted");
    var result = await invocation;
    Check(result.GetProperty("originAgent").GetString() == "suricata" && result.GetProperty("node").GetString() == "node-home" &&
        result.GetProperty("sample").GetProperty("runtimes").GetArrayLength() == 2, "typed protected observation envelope returned");
    Check(!coordinator.Complete(clientFromPem, reply), "duplicate or late result rejected");

    await ReceiptRetention.Run(Path.Combine(rootPath, "receipt-retention"));
    Console.WriteLine("Node gateway focused tests passed.");
}
finally { Directory.Delete(rootPath, true); }

string Save(string name, string value)
{
    var path = Path.Combine(rootPath, name);
    File.WriteAllText(path, value);
    SetPrivate(path);
    return path;
}

X509Certificate2 Leaf(string subject, X509Certificate2 issuer, string eku, out RSA key, bool expired = false)
{
    key = RSA.Create(2048);
    var request = new CertificateRequest(subject, key, HashAlgorithmName.SHA256, RSASignaturePadding.Pkcs1);
    request.CertificateExtensions.Add(new X509BasicConstraintsExtension(false, false, 0, true));
    request.CertificateExtensions.Add(new X509KeyUsageExtension(X509KeyUsageFlags.DigitalSignature, true));
    var usages = new OidCollection { new(eku) };
    request.CertificateExtensions.Add(new X509EnhancedKeyUsageExtension(usages, true));
    var notBefore = expired ? DateTimeOffset.UtcNow.AddDays(-2) : DateTimeOffset.UtcNow.AddMinutes(-1);
    var notAfter = expired ? DateTimeOffset.UtcNow.AddDays(-1) : DateTimeOffset.UtcNow.AddDays(1);
    var leaf = request.Create(issuer, notBefore, notAfter, RandomNumberGenerator.GetBytes(16));
    return leaf.CopyWithPrivateKey(key);
}

NodeEnrollment Enrollment(string node, X509Certificate2 certificate, string[] runtimes) =>
    new(node, Convert.ToHexString(SHA256.HashData(certificate.RawData)).ToLowerInvariant(), runtimes);

void SavePolicy(string path, NodeGatewayPolicy value)
{
    File.WriteAllText(path, JsonSerializer.Serialize(value, Wire.Json));
    SetPrivate(path);
}

void SetPrivate(string path, bool directory = false)
{
    if (!OperatingSystem.IsLinux()) throw new PlatformNotSupportedException("Focused node gateway tests require Linux file permissions.");
    File.SetUnixFileMode(path, directory
        ? UnixFileMode.UserRead | UnixFileMode.UserWrite | UnixFileMode.UserExecute
        : UnixFileMode.UserRead | UnixFileMode.UserWrite);
}

CapabilityRequest Capability() => new(Guid.NewGuid().ToString("N"), NodeReadProtocol.Capability, "node-home",
    NodeReadProtocol.Resource, JsonSerializer.SerializeToElement(new { }), "correlation-one", "idempotency-one",
    DateTimeOffset.UtcNow.AddSeconds(2), []);

NodeInventorySample Sample(NodeReadRequest request, long at, NodeRuntimeObservation[] runtimes) =>
    new(at, new NodeHostResources(0.1, 0.2, 0.3, 1024, 512, 10, 1000, 500), runtimes);

NodeRuntimeObservation Runtime(string instance, string node, long at) =>
    new("service-" + instance, instance, node, "systemd", "svc-" + instance, "active", "local-runtime-projection", at, 10);

static void Check(bool success, string message)
{
    if (!success) throw new InvalidOperationException(message);
}

static bool RejectsUnauthorized(Func<bool> action)
{
    try { action(); return false; }
    catch (UnauthorizedAccessException) { return true; }
}
