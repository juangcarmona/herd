var lanHost = Environment.GetEnvironmentVariable("ASPIRE_LAN_HOST")
    ?? throw new InvalidOperationException("Set ASPIRE_LAN_HOST to the development host LAN address.");
var modelUrl = Environment.GetEnvironmentVariable("SURICATA_MODEL_URL")
    ?? throw new InvalidOperationException("Set SURICATA_MODEL_URL.");
var modelName = Environment.GetEnvironmentVariable("SURICATA_MODEL")
    ?? throw new InvalidOperationException("Set SURICATA_MODEL.");
if (Environment.GetEnvironmentVariable("ASPNETCORE_URLS") is null)
    Environment.SetEnvironmentVariable("ASPNETCORE_URLS", $"https://{lanHost}:18888");
var builder = DistributedApplication.CreateBuilder(args);
builder.AddDotnetProject("herd", "../Suricata/Suricata.csproj")
    .WithHttpEndpoint(port: 17632, targetPort: 17632, isProxied: false)
    .WithEndpoint("http", endpoint => endpoint.TargetHost = lanHost)
    .WithUrlForEndpoint("http", url => { url.DisplayText = "Herd agents"; url.Url = "/devui/"; })
    .WithEnvironment("SURICATA_DEVUI_LAN", "true")
    .WithEnvironment("SURICATA_EXTRA_MOUNTS", Environment.GetEnvironmentVariable("SURICATA_EXTRA_MOUNTS") ?? "")
    .WithEnvironment("HERD_OTLP_CERT_PATH", Environment.GetEnvironmentVariable("HERD_OTLP_CERT_PATH") ?? "")
    .WithEnvironment("HERD_INVENTORY_PATH", Environment.GetEnvironmentVariable("HERD_INVENTORY_PATH") ?? "")
    .WithEnvironment("HERD_DISCOVERY_CONFIG", Environment.GetEnvironmentVariable("HERD_DISCOVERY_CONFIG") ?? "")
    .WithEnvironment("HERD_OBSERVATION_CONFIG", Environment.GetEnvironmentVariable("HERD_OBSERVATION_CONFIG") ?? "")
    .WithEnvironment("SURICATA_MODEL_URL", modelUrl)
    .WithEnvironment("SURICATA_MODEL", modelName);
builder.Build().Run();
