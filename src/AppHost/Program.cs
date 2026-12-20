using Microsoft.Extensions.DependencyInjection;
using Herd.Contracts;
using Herd.Core;
using Microsoft.Extensions.Diagnostics.HealthChecks;

var lanHost = Environment.GetEnvironmentVariable("ASPIRE_LAN_HOST") ?? throw new InvalidOperationException("ASPIRE_LAN_HOST required.");
if (!System.Net.IPAddress.TryParse(lanHost, out var address) || !address.GetAddressBytes().Take(2).SequenceEqual(new byte[] { 192, 168 }))
    throw new InvalidOperationException("Explicit private LAN address required.");
var configPath = Environment.GetEnvironmentVariable("HERD_RUNTIME_CONFIG") ?? throw new InvalidOperationException("HERD_RUNTIME_CONFIG required.");
var config = Wire.Parse<RuntimeConfig>(File.ReadAllText(configPath)); Configuration.Validate(config);
var catalogPath = Environment.GetEnvironmentVariable("HERD_AGENT_CATALOG");
var catalog = new AgentCatalog(config, catalogPath);
var root = Path.GetFullPath(Path.Combine(AppContext.BaseDirectory, "../../../../../"));
var image = Environment.GetEnvironmentVariable("HERD_AGENT_IMAGE") ?? "herd-agent:local";
if (Environment.GetEnvironmentVariable("ASPNETCORE_URLS") is null)
    Environment.SetEnvironmentVariable("ASPNETCORE_URLS", $"https://{lanHost}:18888");
var builder = DistributedApplication.CreateBuilder(args);
builder.Services.AddHealthChecks().AddCheck("gateway-ready", new GatewayHealth(config.SocketPath));
var gateway = builder.AddExecutable("gateway", "/usr/bin/dotnet", root,
        Path.Combine(root, ".state/package/control-plane/Herd.ControlPlane.dll"))
    .WithEnvironment("HERD_RUNTIME_CONFIG", configPath)
    .WithHealthCheck("gateway-ready");
if (Environment.GetEnvironmentVariable("HERD_OTLP_ENDPOINT") is { Length: > 0 } telemetryEndpoint)
{
    if (!Uri.TryCreate(telemetryEndpoint, UriKind.Absolute, out var destination) || destination.Scheme is not ("http" or "https") ||
        destination.UserInfo.Length != 0 || destination.Query.Length != 0 || destination.Fragment.Length != 0 || destination.AbsolutePath != "/")
        throw new InvalidDataException("Invalid explicit telemetry endpoint.");
    gateway.WithEnvironment("OTEL_EXPORTER_OTLP_ENDPOINT", telemetryEndpoint)
        .WithEnvironment("OTEL_EXPORTER_OTLP_PROTOCOL", "http/protobuf")
        .WithEnvironment("OTEL_RESOURCE_ATTRIBUTES", "host.name=bastion,node=bastion,service.namespace=herd,deployment.environment.name=production")
        .WithEnvironment("HERD_OTLP_LOGS", "1");
    foreach (var signal in new[] { "TRACES", "METRICS", "LOGS" })
        gateway.WithEnvironment("OTEL_EXPORTER_OTLP_" + signal + "_ENDPOINT", telemetryEndpoint.TrimEnd('/') + "/v1/" + signal.ToLowerInvariant())
            .WithEnvironment("OTEL_EXPORTER_OTLP_" + signal + "_PROTOCOL", "http/protobuf")
            .WithEnvironment("OTEL_EXPORTER_OTLP_" + signal + "_HEADERS", "");
    gateway.WithEnvironment("OTEL_EXPORTER_OTLP_HEADERS", "");
}
else gateway.WithOtlpExporter();
foreach (var variable in (config.HomeAssistant?.Values.Select(c => c.TokenEnvironment).OfType<string>() ?? []).Distinct(StringComparer.Ordinal))
    gateway.WithEnvironment(variable, Environment.GetEnvironmentVariable(variable));
if (catalogPath is not null)
{
    gateway.WithEnvironment("HERD_AGENT_CATALOG", catalogPath)
        .WithEnvironment("HERD_OPERATOR_HOST", lanHost)
        .WithEnvironment("HERD_ALLOW_APPLY", Environment.GetEnvironmentVariable("HERD_ALLOW_APPLY") ?? "0")
        .WithUrl($"http://{lanHost}:17640/", "Gestionar Herd");
}
foreach (var deployment in catalog.Deployments)
{
    var role = deployment.Name; var port = deployment.Port;
    if (port == 0) throw new InvalidDataException("Agent deployment port required.");
    var url = $"http://{lanHost}:{port}";
    builder.Services.AddHealthChecks().AddCheck(role + "-ready", new AgentHealth(url));
    // Aspire 17 certificate injection must be disabled for a read-only container root.
#pragma warning disable ASPIRECERTIFICATES001
    builder.AddContainer(role, image).WithContainerName("herd-" + role)
        .WithArgs(role).WithoutHttpsCertificate()
        .WithCertificateTrustScope(Aspire.Hosting.ApplicationModel.CertificateTrustScope.None)
        .WithBindMount(Path.GetDirectoryName(config.SocketPath)!, "/run/herd", isReadOnly: true)
        .WithVolume("herd-" + role + "-state", "/state")
        .WithContainerRuntimeArgs("--user", $"{deployment.Uid}:1003", "--read-only", "--cap-drop=ALL",
            "--security-opt=no-new-privileges", "--memory=768m", "--memory-swap=768m", "--cpus=1",
            "--pids-limit=128", "--publish", $"{lanHost}:{port}:8080")
        .WithUrl(url, "Herd " + role)
        .WithHealthCheck(role + "-ready").WaitFor(gateway);
#pragma warning restore ASPIRECERTIFICATES001
}
builder.Build().Run();
sealed class GatewayHealth(string socket) : IHealthCheck
{
    public async Task<HealthCheckResult> CheckHealthAsync(HealthCheckContext context, CancellationToken ct = default)
    {
        try { using var client = LocalTransport.Client(socket); using var response = await client.GetAsync("/health/ready", ct);
            return response.IsSuccessStatusCode ? HealthCheckResult.Healthy() : HealthCheckResult.Unhealthy("Gateway rejected operator."); }
        catch (Exception ex) when (ex is HttpRequestException or TaskCanceledException) { return HealthCheckResult.Unhealthy("Gateway unavailable."); }
    }
}
sealed class AgentHealth(string url) : IHealthCheck
{
    static readonly HttpClient Client = new(new SocketsHttpHandler { UseProxy = false }) { Timeout = TimeSpan.FromSeconds(3) };
    public async Task<HealthCheckResult> CheckHealthAsync(HealthCheckContext context, CancellationToken ct = default)
    {
        try { using var response = await Client.GetAsync(url + "/health/ready", ct);
            return response.IsSuccessStatusCode ? HealthCheckResult.Healthy() : HealthCheckResult.Unhealthy("Agent not ready."); }
        catch (Exception ex) when (ex is HttpRequestException or TaskCanceledException) { return HealthCheckResult.Unhealthy("Agent unavailable."); }
    }
}
