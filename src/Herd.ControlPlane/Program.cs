using Herd.Contracts;
using Herd.Core;
using Microsoft.AspNetCore.Connections.Features;
using Microsoft.AspNetCore.Server.Kestrel.Core;
using Microsoft.AspNetCore.Server.Kestrel.Https;
using System.Net.Http.Headers;
using System.Security.Cryptography.X509Certificates;
using System.Text;
using System.Text.Json;
using System.Text.Json.Nodes;
using OpenTelemetry.Resources;
using OpenTelemetry.Trace;
using OpenTelemetry.Metrics;
using OpenTelemetry.Logs;
using System.Reflection;
using Microsoft.AspNetCore.RateLimiting;
using System.Threading.RateLimiting;

var path = Environment.GetEnvironmentVariable("HERD_RUNTIME_CONFIG") ?? throw new InvalidOperationException("HERD_RUNTIME_CONFIG required.");
var baseline = Wire.Parse<RuntimeConfig>(File.ReadAllText(path)); Configuration.Validate(baseline);
var catalog = new AgentCatalog(baseline, Environment.GetEnvironmentVariable("HERD_AGENT_CATALOG"));
var config = catalog.Runtime();
var operatorHost = Environment.GetEnvironmentVariable("HERD_OPERATOR_HOST");
if (operatorHost is not null && (!System.Net.IPAddress.TryParse(operatorHost, out var managementAddress) ||
    !(System.Net.IPAddress.IsLoopback(managementAddress) || managementAddress.GetAddressBytes().Take(2).SequenceEqual(new byte[] { 192, 168 }))))
    throw new InvalidDataException("Explicit private operator listener required.");
var manifests = config.Principals.Where(p => p.Kind == "agent").ToDictionary(p => p.Name,
    p => Wire.Parse<AgentDefinition>(catalog.Running(p.Name).Manifest));
foreach (var manifest in manifests.Values) Configuration.ValidateAgent(manifest, config);
var assignedSkills = manifests.ToDictionary(k => k.Key, k => RuntimeSkillCatalog.Resolve(config, k.Value.Skills));
if (manifests.Any(k => k.Key != k.Value.Name)) throw new InvalidDataException("Manifest identity mismatch.");
if (args is ["--render-timers", var output])
{
    if (!Path.IsPathFullyQualified(output)) throw new ArgumentException("Absolute timer output directory required.");
    foreach (var manifest in manifests.Values)
    {
        var directory = Path.Combine(output, $"herd@{manifest.Name}.timer.d"); Directory.CreateDirectory(directory);
        File.WriteAllText(Path.Combine(directory, "schedule.conf"), $"[Timer]\nOnUnitInactiveSec=\nOnUnitInactiveSec={manifest.ScheduleSeconds}s\n");
    }
    Console.WriteLine("Rendered timer drop-ins; nothing installed or started."); return;
}
var telemetryName = Environment.GetEnvironmentVariable("OTEL_SERVICE_NAME");
if (string.IsNullOrWhiteSpace(telemetryName)) telemetryName = "herd-control-plane";
else if (telemetryName.Any(char.IsControl)) throw new InvalidDataException("OTEL_SERVICE_NAME contains control characters.");
using var store = new StateStore(config.StateDirectory);
await GatewaySocket.RemoveStaleAsync(config.SocketPath);
var ledger = new ExecutionLedger(store);
using var collaboration = config.Collaboration?.Enabled == true ? new CollaborationCoordinator(config, store, ledger, name => manifests.GetValueOrDefault(name)) : null;
var telemetry = new InferenceTelemetry(store);
var taskHistory = new TaskHistory(store, ledger, telemetry);
var pack = config.Pack?.Enabled == true ? new PackConversations(store, ledger, config, name => manifests.GetValueOrDefault(name), telemetry) : null;
var nodeReads = config.NodeGateway is null ? null : new NodeReadCoordinator(config.NodeGateway);
var gateway = new Gateway(store, ledger, new ReadOnlyAdapters(config), config, nodeReads, telemetry);
var family = config.FamilySynthesis is { } familyConfig ? new FamilySynthesis(familyConfig, store) : null;
using var familyCertificate = config.FamilySynthesis is { } familyTls
    ? X509Certificate2.CreateFromPemFile(familyTls.CertificateFile, familyTls.PrivateKeyFile) : null;
var documents = config.DocumentAnswers is { } documentConfig ? new DocumentAnswers(documentConfig, store) : null;
var owlContext = config.DocumentAnswers?.EnableOwlCoordination == true ? new OwlContextStore(store) : null;
var owlRoles = owlContext is null ? null : new Dictionary<string, (AgentDefinition Definition, string Animal, string Instructions)>
{
    [OwlCoordinator.Owl] = LoadOwlRole("family-owl", "owl", "family.coordinate"),
    [OwlCoordinator.Agenda] = LoadOwlRole("agenda-specialist", "rooster", "family.agenda.plan"),
    [OwlCoordinator.Shopping] = LoadOwlRole("shopping-specialist", "squirrel", "family.shopping.plan"),
};

(AgentDefinition Definition, string Animal, string Instructions) LoadOwlRole(string name, string animal, string capability)
{
    var directory = Path.Combine(config.AgentsDirectory, name);
    var definition = Configuration.Agent(Path.Combine(directory, "agent.json"), config);
    if (definition.Name != name || definition.InferenceProfile != "local" ||
        !definition.RequestedCapabilities.SequenceEqual([capability]) || definition.Skills is not null ||
        !manifests.ContainsKey("shepherd") || !DocumentAnswers.ApprovedProfile(config.InferenceProfiles["local"]))
        throw new InvalidDataException("Invalid bounded family coordination role.");
    return (definition, animal, File.ReadAllText(Path.Combine(directory, definition.Instructions)));
}

using var documentCertificate = config.DocumentAnswers is { } documentTls
    ? X509Certificate2.CreateFromPemFile(documentTls.CertificateFile, documentTls.PrivateKeyFile) : null;
var edges = new EdgeRegistry(store);
await using var admission = new Admission(config.InferenceConcurrency, config.QueueCapacity);
using var upstream = new HttpClient(new SocketsHttpHandler { AllowAutoRedirect = false, UseProxy = false }) { Timeout = Timeout.InfiniteTimeSpan };
bool quarantined = store.Read("inference-quarantine.json", false);
void QuarantineInference()
{
    // Persist safety before ancillary progress can fail. The model slot may still be busy.
    quarantined = true; store.Write("inference-quarantine.json", true);
}
int failures = 0;
DateTimeOffset circuitUntil = DateTimeOffset.MinValue;
var builder = WebApplication.CreateBuilder(Array.Empty<string>());
var telemetryInstance = Guid.NewGuid().ToString("N");
var telemetryVersion = typeof(SafeTelemetryLogProcessor).Assembly.GetCustomAttribute<AssemblyInformationalVersionAttribute>()?.InformationalVersion;
void ConfigureTelemetryResource(ResourceBuilder resource) =>
    resource.AddService(telemetryName, "herd", telemetryVersion, serviceInstanceId: telemetryInstance);
// The only server configuration is the validated operator document; no implicit TCP endpoints from appsettings/environment.
builder.Configuration.Sources.Clear();
// The SDK binds exporter settings through IConfiguration. Restore only OTEL
// inputs; do not re-enable implicit Kestrel, policy or application configuration.
var otelKeys = new List<string> { "OTEL_EXPORTER_OTLP_ENDPOINT", "OTEL_EXPORTER_OTLP_PROTOCOL", "OTEL_EXPORTER_OTLP_HEADERS",
    "OTEL_RESOURCE_ATTRIBUTES", "OTEL_SERVICE_NAME", "OTEL_METRIC_EXPORT_INTERVAL", "OTEL_METRIC_EXPORT_TIMEOUT",
    "OTEL_BSP_SCHEDULE_DELAY", "OTEL_BSP_MAX_QUEUE_SIZE", "OTEL_BSP_EXPORT_TIMEOUT",
    "OTEL_BLRP_SCHEDULE_DELAY", "OTEL_BLRP_MAX_QUEUE_SIZE", "OTEL_BLRP_EXPORT_TIMEOUT" };
foreach (var signal in new[] { "TRACES", "METRICS", "LOGS" })
    foreach (var suffix in new[] { "ENDPOINT", "PROTOCOL", "HEADERS", "TIMEOUT" })
        otelKeys.Add("OTEL_EXPORTER_OTLP_" + signal + "_" + suffix);
builder.Configuration.AddInMemoryCollection(otelKeys.Select(key => new KeyValuePair<string, string?>(key, Environment.GetEnvironmentVariable(key))));
builder.Logging.ClearProviders(); builder.Logging.AddSimpleConsole(o => o.SingleLine = true);
// OAuth callback query values are credentials; never send request URLs to console logs.
builder.Logging.AddFilter("Microsoft.AspNetCore.Hosting.Diagnostics", LogLevel.Warning);
if (Environment.GetEnvironmentVariable("HERD_OTLP_LOGS") == "1")
    builder.Logging.AddOpenTelemetry(o =>
    {
        var resource = ResourceBuilder.CreateDefault();
        ConfigureTelemetryResource(resource);
        o.SetResourceBuilder(resource);
        o.AddProcessor(new SafeTelemetryLogProcessor());
        o.AddOtlpExporter();
    });
builder.Services.AddHostedService(services => new PackRoutineScheduler(pack, services.GetRequiredService<ILogger<PackRoutineScheduler>>()));
builder.Services.AddOpenTelemetry().ConfigureResource(ConfigureTelemetryResource)
    .WithTracing(t => t.AddSource("Herd.Platform").AddAspNetCoreInstrumentation(o =>
        { o.Filter = context => context.Request.Path != HouseholdConnections.CallbackPath &&
            context.Connection.LocalPort != config.FamilySynthesis?.Port &&
            context.Connection.LocalPort != config.DocumentAnswers?.Port; o.RecordException = false; })
        .AddProcessor(new SafeTelemetryTraceProcessor()).AddOtlpExporter())
    .WithMetrics(m => m.AddMeter("Herd.Platform").AddOtlpExporter());
builder.Services.AddRateLimiter(options =>
{
    options.RejectionStatusCode = 429;
    options.OnRejected = async (rejection, cancellation) =>
    {
        var context = rejection.HttpContext;
        if (context.Features.Get<PeerIdentity>() is not null) return;
        var seconds = rejection.Lease.TryGetMetadata(MetadataName.RetryAfter, out var retry)
            ? Math.Max(1, (int)Math.Ceiling(retry.TotalSeconds)) : 60;
        context.Response.Headers.RetryAfter = seconds.ToString(System.Globalization.CultureInfo.InvariantCulture);
        context.Response.Headers.CacheControl = "no-store";
        var message = $"Herd is receiving too many requests. Wait {seconds} seconds, then reload. Your saved work is kept.";
        if (context.Request.Headers.Accept.Any(value => value?.Contains("text/html", StringComparison.OrdinalIgnoreCase) == true))
        {
            context.Response.ContentType = "text/plain; charset=utf-8";
            await context.Response.WriteAsync(message, cancellation);
        }
        else await context.Response.WriteAsJsonAsync(new { code = "operator-rate-limited", message }, cancellation);
    };
    options.GlobalLimiter = PartitionedRateLimiter.Create<HttpContext, (uint Uid, bool Assets)>(context =>
    {
        var peer = context.Features.Get<PeerIdentity>();
        // Polling must not consume the allowance needed to open the interface.
        // Both buckets remain bounded; agents retain their per-UID allowance.
        bool assets = peer is null && context.Request.Method == "GET" && (IsAnimalIconAsset(context.Request.Path) || context.Request.Path.Value is
            "/" or "/operator/requests" or "/operator/pack" or "/console.js" or "/console.css" or
            "/console-licenses.txt" or "/text-size.js" or "/task-card.css" or "/operator/pack/app.js" or
            "/operator/pack/app.css" or "/operator/pack/tokens.css" or "/operator/pack/markdown.js" or
            "/operator/pack/live.js" or "/operator/pack/workspace.js" or "/operator/pack/agents.js" or
            "/operator/pack/management.html" or "/operator/pack/management.css" or
            "/operator/brand/herd-mark.svg" or "/operator/brand/brand.css" or "/operator/brand/favicon.svg" or
            "/operator/brand/favicon-32.png" or "/operator/brand/apple-touch-icon.png");
        return RateLimitPartition.GetFixedWindowLimiter((Uid: peer?.Uid ?? uint.MaxValue, Assets: assets),
            key => new FixedWindowRateLimiterOptions { PermitLimit = key.Uid == uint.MaxValue || collaboration is not null || pack is not null ? 240 : 60, Window = TimeSpan.FromMinutes(1), QueueLimit = 0 });
    });
});
builder.WebHost.ConfigureKestrel(k =>
{
    k.Limits.MaxRequestBodySize = 262144; k.Limits.MaxConcurrentConnections = 32;
    k.Limits.RequestHeadersTimeout = TimeSpan.FromSeconds(10);
    if (operatorHost is not null) k.Listen(System.Net.IPAddress.Parse(operatorHost), 17640);
    if (config.NodeGateway is { } nodeConfig)
    {
        var certificate = NodeGatewaySecurity.LoadServerCertificate(nodeConfig);
        k.Listen(System.Net.IPAddress.Parse(nodeConfig.ListenAddress), nodeConfig.Port, listen =>
        {
            listen.Protocols = HttpProtocols.Http1;
            listen.UseHttps(https =>
            {
                https.ServerCertificate = certificate;
                https.HandshakeTimeout = TimeSpan.FromSeconds(2);
                https.ClientCertificateMode = ClientCertificateMode.RequireCertificate;
                https.ClientCertificateValidation = (client, _, _) => NodeGatewaySecurity.ValidateClientCertificate(nodeConfig, client);
            });
        });
    }
    if (config.FamilySynthesis is { } listener)
        k.Listen(System.Net.IPAddress.Parse(listener.ListenAddress), listener.Port, options =>
        {
            options.Protocols = HttpProtocols.Http1;
            options.UseHttps(https =>
            {
                https.ServerCertificate = familyCertificate!;
                https.HandshakeTimeout = TimeSpan.FromSeconds(2);
                https.ClientCertificateMode = ClientCertificateMode.RequireCertificate;
                https.ClientCertificateValidation = (client, _, _) => family!.ResolveClient(client) is not null;
            });
        });
    if (config.DocumentAnswers is { } documentListener)
        k.Listen(System.Net.IPAddress.Parse(documentListener.ListenAddress), documentListener.Port, options =>
        {
            options.Protocols = HttpProtocols.Http1;
            options.UseHttps(https =>
            {
                https.ServerCertificate = documentCertificate!;
                https.HandshakeTimeout = TimeSpan.FromSeconds(2);
                https.ClientCertificateMode = ClientCertificateMode.RequireCertificate;
                https.ClientCertificateValidation = (client, _, _) => documents!.AllowsClient(client);
            });
        });
    k.ListenUnixSocket(config.SocketPath, listen =>
    {
        listen.Protocols = HttpProtocols.Http1;
        listen.Use(next => async connection =>
        {
            var socket = connection.Features.Get<IConnectionSocketFeature>()?.Socket ?? throw new UnauthorizedAccessException();
            connection.Features.Set(new PeerIdentity(KernelIdentity.PeerUid(socket)));
            await next(connection);
        });
    });
});
var app = builder.Build();
if (Environment.GetEnvironmentVariable("HERD_OTLP_LOGS") == "1")
{
    var operational = app.Services.GetRequiredService<ILoggerFactory>().CreateLogger("Herd.Operation");
    store.AuditObserver = e => operational.Log(LogLevel.Information, new EventId(1000),
        SafeTelemetryLogProcessor.OperationalFields(e),
        null, static (_, _) => "metadata-only");
}
async Task<string> ReadNodeBody(HttpContext context, CancellationToken cancellationToken)
{
    using var body = new MemoryStream();
    var buffer = new byte[4096];
    while (true)
    {
        int read = await context.Request.Body.ReadAsync(buffer, cancellationToken);
        if (read == 0) break;
        if (body.Length + read > NodeReadProtocol.ResultBytes) throw new InvalidDataException("Node result exceeds limit.");
        body.Write(buffer, 0, read);
    }
    return new System.Text.UTF8Encoding(false, true).GetString(body.ToArray());
}
app.Use(async (context, next) =>
{
    if (documents is not null && context.Connection.LocalPort == config.DocumentAnswers!.Port)
    {
        if (context.Request.Path == DocumentSynopsis.Route)
            await DocumentSynopsisEndpoint.Handle(context, documents, CompleteDocumentSynopsis);
        else if (owlContext is not null && OwlEndpoint.Matches(context.Request.Path))
            await OwlEndpoint.Handle(context, documents, owlContext, config.InferenceProfiles["local"], DispatchOwlRole);
        else if (config.DocumentAnswers.EnableIntentPlanning && context.Request.Path == FamilyIntentEndpoint.Route)
            await FamilyIntentEndpoint.Handle(context, documents, CompleteFamilyIntent);
        else
            await DocumentAnswerEndpoint.Handle(context, documents, CompleteDocumentAnswer);
        return;
    }
    if (family is not null && context.Connection.LocalPort == config.FamilySynthesis!.Port)
    {
        await FamilySynthesisEndpoint.Handle(context, family, CompleteFamilySelection);
        return;
    }
    if (config.NodeGateway is { } nodeConfig && context.Connection.LocalPort == nodeConfig.Port)
    {
        try
        {
            var certificate = await context.Connection.GetClientCertificateAsync();
            if (certificate is null) { context.Response.StatusCode = 403; return; }
            _ = NodeGatewaySecurity.MatchCertificate(nodeConfig, certificate);
            if (context.Request.Method == "GET" && context.Request.Path == "/node/v1/poll" &&
                context.Request.QueryString == QueryString.Empty && context.Request.ContentLength is null or 0 &&
                !context.Request.Headers.ContainsKey("Transfer-Encoding"))
            {
                var poll = nodeReads!.Poll(certificate);
                await context.Response.WriteAsJsonAsync(poll, Wire.Json, context.RequestAborted);
                return;
            }
            if (context.Request.Method == "POST" && context.Request.Path == "/node/v1/result" && context.Request.QueryString == QueryString.Empty)
            {
                using var bodyTimeout = CancellationTokenSource.CreateLinkedTokenSource(context.RequestAborted);
                bodyTimeout.CancelAfter(TimeSpan.FromMilliseconds(NodeReadProtocol.DeadlineMilliseconds));
                var reply = Wire.Parse<NodeReadReply>(await ReadNodeBody(context, bodyTimeout.Token));
                context.Response.StatusCode = nodeReads!.Complete(certificate, reply) ? 200 : 403;
                return;
            }
            context.Response.StatusCode = 404;
        }
        catch (Exception ex) when (ex is UnauthorizedAccessException or InvalidDataException or System.Security.Cryptography.CryptographicException)
        { context.Response.StatusCode = 403; }
        catch (Exception ex) when (ex is JsonException or DecoderFallbackException)
        { context.Response.StatusCode = 400; }
        catch (OperationCanceledException) { context.Response.StatusCode = 408; }
        return;
    }
    var peer = context.Features.Get<PeerIdentity>();
    // The operator listener is an explicitly enabled trusted-LAN control surface.
    // Agent UIDs can never use these endpoints through their Unix transport.
    bool managementPath = context.Request.Path.StartsWithSegments("/operator");
    if (peer is null)
    {
        if (operatorHost is null || context.Connection.LocalPort != 17640 ||
            context.Request.Host.Value != operatorHost + ":17640" ||
            (!managementPath && !IsAnimalIconAsset(context.Request.Path) && context.Request.Path != "/" && context.Request.Path != "/console.js" && context.Request.Path != "/console.css" && context.Request.Path != "/console-licenses.txt" && context.Request.Path != "/text-size.js" && context.Request.Path != "/task-card.css"))
        { context.Response.StatusCode = 403; return; }
        bool navigation = context.Request.Method == "GET" &&
            (context.Request.Path == "/" || context.Request.Path == "/operator/pack" || context.Request.Path == "/operator/requests" || context.Request.Path == HouseholdConnections.CallbackPath) &&
            context.Request.Headers["Sec-Fetch-Mode"] == "navigate";
        if ((context.Request.Headers["Sec-Fetch-Site"] == "cross-site" && !navigation) ||
            (context.Request.Method != "GET" && context.Request.Headers.Origin != "http://" + operatorHost + ":17640"))
        { context.Response.StatusCode = 403; return; }
        try { await next(context); }
        catch (JsonException) { context.Response.StatusCode = 400; }
        return;
    }
    var p = config.Principals.SingleOrDefault(p => p.Uid == peer?.Uid);
    if (p is null) { context.Response.StatusCode = 403; return; }
    if (managementPath || IsAnimalIconAsset(context.Request.Path) || context.Request.Path == "/console.js" || context.Request.Path == "/console.css" || context.Request.Path == "/console-licenses.txt" || context.Request.Path == "/text-size.js" || context.Request.Path == "/task-card.css" || context.Request.Path == "/")
    { context.Response.StatusCode = 403; return; }
    context.Items["principal"] = p;
    try { await next(context); }
    catch (Exception ex) when (ex is JsonException or InvalidDataException or ArgumentException)
    { if (!context.Response.HasStarted) { context.Response.StatusCode = 400; await context.Response.WriteAsync("invalid-request"); } }
    catch (OperationCanceledException) { if (!context.Response.HasStarted) context.Response.StatusCode = 408; }
    catch (InvalidOperationException) { if (!context.Response.HasStarted) context.Response.StatusCode = 429; }
});
app.UseRateLimiter();
OperatorConsole.Map(app, catalog, baseline, ledger, admission);
Principal Principal(HttpContext c) => (Principal)c.Items["principal"]!;
AgentDefinition Agent(HttpContext c) => manifests.TryGetValue(Principal(c).Name, out var a) ? a : throw new InvalidDataException("Agent identity required.");
async Task<T> Read<T>(HttpContext c) => Wire.Parse<T>(await new StreamReader(c.Request.Body).ReadToEndAsync(c.RequestAborted));
CollaborationEndpoints.Map(app, collaboration, Principal, Agent);
TaskHistoryEndpoints.Map(app, taskHistory, collaboration, Principal);
PackEndpoints.Map(app, pack, Principal, Agent);
PackMaintenanceEndpoints.Map(app, pack, gateway, Principal, Agent);
new HouseholdConnections(config, store, operatorHost, name => manifests.GetValueOrDefault(name)).Map(app);
app.MapGet("/health/live", () => new { status = "alive" });
app.MapGet("/health/ready", () => new { policy = "loaded", inference = quarantined ? "quarantined" : circuitUntil > DateTimeOffset.UtcNow ? "unavailable" : "configured-not-probed", nodes = edges.Health() });
object TelemetrySnapshot(Principal principal, AgentDefinition definition) => new {
    agent = principal.Name, generatedAt = DateTimeOffset.UtcNow, windowHours = 24,
    model = config.InferenceProfiles[definition.InferenceProfile].Model,
    inferenceStatus = quarantined ? "quarantined" : circuitUntil > DateTimeOffset.UtcNow ? "unavailable" : "configured",
    admission = admission.Snapshot(principal.Name), runs = ledger.Snapshot(principal.Name),
    samples = telemetry.Read(principal.Name), events = store.AuditTail(principal.Name) };
app.MapGet("/telemetry", (HttpContext context) => Results.Json(TelemetrySnapshot(Principal(context), Agent(context)), Wire.Json));
// This read belongs to the trusted operator transport. It never impersonates an agent or starts work.
app.MapGet("/operator/agents/{name}/telemetry", IResult (string name) => {
    var principal = config.Principals.SingleOrDefault(p => p.Kind == "agent" && p.Name == name);
    return principal is not null && manifests.TryGetValue(name, out var definition)
        ? Results.Json(TelemetrySnapshot(principal, definition), Wire.Json) : Results.NotFound();
});
app.MapGet("/agent", (HttpContext c) => Results.Json(new AgentDescription(Agent(c), catalog.Instructions(Principal(c).Name),
    assignedSkills[Principal(c).Name], HouseholdSourceContext.Describe(config, Principal(c), Agent(c))), Wire.Json));
app.MapGet("/roster", () => Results.Json(catalog.Deployments.Select(e => new { e.Name, e.Port }), Wire.Json));
app.MapPost("/runs", async Task<IResult> (HttpContext c) =>
{
    var principal = Principal(c);
    if (collaboration?.BlocksStandalone(principal.Name) == true) return Results.StatusCode(409);
    return Results.Json(ledger.Begin(principal, Agent(c), (await Read<BeginRun>(c)).EventId), Wire.Json);
});
app.MapPost("/runs/{id}/close", (string id, HttpContext c) => { ledger.Close(id, Principal(c).Name); return Results.NoContent(); });
app.MapPost("/capabilities", async Task<IResult> (HttpContext c) =>
{
    var principal = Principal(c); var request = await Read<CapabilityRequest>(c);
    if (collaboration?.BeforeTool(principal, request) == false) return Results.StatusCode(403);
    if (pack?.BeforeTool(principal, request) == false) return Results.StatusCode(403);
    var result = await gateway.Invoke(principal, Agent(c), request, c.RequestAborted);
    collaboration?.ToolCompleted(principal, request, result);
    result = pack?.ToolCompleted(principal, request, result) ?? result;
    return Results.Json(result, Wire.Json);
});
app.MapPost("/edge/register", async Task<IResult> (HttpContext c) => edges.Register(Principal(c), await Read<EdgeRegistration>(c)) ? Results.Ok() : Results.StatusCode(403));
app.MapPost("/edge/heartbeat", (HttpContext c) => edges.Heartbeat(Principal(c)) ? Results.Ok() : Results.StatusCode(403));
app.MapPost("/edge/observations", async Task<IResult> (HttpContext c) => edges.Ingest(Principal(c), await Read<EdgeBatch>(c)) ? Results.Ok() : Results.StatusCode(403));
bool OutputLimited(JsonElement response) => response.TryGetProperty("choices", out var choices) &&
    choices.ValueKind == JsonValueKind.Array && choices.EnumerateArray().Any(choice =>
        choice.ValueKind == JsonValueKind.Object && choice.TryGetProperty("finish_reason", out var reason) &&
        reason.ValueKind == JsonValueKind.String && reason.GetString() is "length" or "content_filter");
app.MapPost("/v1/chat/completions", async Task<IResult> (HttpContext c) =>
{
    var p = Principal(c); var a = Agent(c);
    var runId = c.Request.Headers["X-Herd-Execution"].ToString();
    var run = ledger.Get(runId, p.Name);
    if (run is null) return Results.StatusCode(403);
    var text = await new StreamReader(c.Request.Body).ReadToEndAsync(c.RequestAborted);
    // Reject duplicate fields before using the flexible OpenAI protocol document.
    Wire.Parse<JsonElement>(text);
    var body = JsonNode.Parse(text)?.AsObject() ?? throw new InvalidDataException();
    string[] allowed = ["model", "messages", "tools", "tool_choice", "max_tokens", "max_completion_tokens", "temperature", "stream", "parallel_tool_calls"];
    if (body.Any(x => !allowed.Contains(x.Key)) || body["model"]?.GetValue<string>() != a.InferenceProfile ||
        body["messages"] is not JsonArray || body["stream"]?.GetValue<bool>() == true || Encoding.UTF8.GetByteCount(text) > a.Budgets.MaxInputBytes)
        return Results.BadRequest("invalid-inference-request");
    // Account for input and any explicitly configured output reservation. Without
    // a token ceiling, generated output is measured from provider usage afterward.
    long reservation = Encoding.UTF8.GetByteCount(text) + (a.Budgets.MaxOutputTokens ?? 0);
    if (collaboration?.BeforeModel(runId, p.Name, reservation) == false ||
        !ledger.Charge(runId, p, a, model: true, tokens: reservation)) return Results.StatusCode(429);
    var profile = config.InferenceProfiles[a.InferenceProfile];
    body["model"] = profile.Model;
    body.Remove("max_completion_tokens"); body.Remove("max_tokens");
    if (a.Budgets.MaxOutputTokens is { } outputLimit) body["max_tokens"] = outputLimit;
    var liveCycle = pack?.BeginModel(p, runId);
    body["temperature"] = 0.1; body["stream"] = liveCycle is not null;
    if (liveCycle is not null) body["stream_options"] = new JsonObject { ["include_usage"] = true };
    var result = await CompleteInference(p, a, new RunTicket(run.Id, run.Deadline), body, profile, liveCycle, reservation, a.Budgets.MaxRetries, c.RequestAborted);
    using var completion = JsonDocument.Parse(result);
    var filtered = completion.RootElement.GetProperty("choices").EnumerateArray().Any(choice =>
        choice.TryGetProperty("finish_reason", out var reason) && reason.GetString() == "content_filter");
    return OutputLimited(completion.RootElement)
        ? Results.Json(new { error = new { code = filtered ? "model-content-filter" : "model-output-limit",
            message = filtered ? "The model response was withheld before completion." : "The model output was truncated before completion." } }, statusCode: 422)
        : Results.Text(result, "application/json");
});
async Task<FamilySynthesisResult> CompleteFamilySelection(FamilySynthesisRequest request, Func<bool> stillAllowed, CancellationToken ct)
{
    var definition = manifests["shepherd"];
    var profile = config.InferenceProfiles[definition.InferenceProfile];
    if (!FamilySynthesis.IsLocalProfile(profile) || collaboration?.BlocksStandalone(definition.Name) == true)
        throw new InvalidOperationException("Family inference unavailable.");

    // Keep service executions out of the agent's own run namespace. Only the
    // gateway can drive this ticket; the existing Shepherd queue and budgets apply.
    var principal = new Principal(uint.MaxValue, FamilySynthesis.PrincipalName, "service", [], []);
    var outputLimit = Math.Min(FamilySynthesis.ModelOutputTokens,
        definition.Budgets.MaxOutputTokens ?? FamilySynthesis.ModelOutputTokens);
    var body = FamilySynthesis.BuildPrompt(request, outputLimit);
    body["model"] = profile.Model;
    var requestBytes = Encoding.UTF8.GetByteCount(body.ToJsonString());
    if (requestBytes > definition.Budgets.MaxInputBytes) throw new InvalidDataException("Family inference input exceeds limit.");
    var reservation = requestBytes + outputLimit;
    var deadline = DateTimeOffset.UtcNow.AddSeconds(20);
    var expires = FamilySynthesis.ExpiresAt(request);
    var run = ledger.Begin(principal, definition, "family-" + request.RequestId.ToString("N"),
        expires < deadline ? expires : deadline);
    try
    {
        store.Audit(principal.Name, run.ExecutionId, "family.synthesize", Decision.Allowed,
            "family-selection-admitted", request.RequestId.ToString("N"));
        if (!ledger.Charge(run.ExecutionId, principal, definition, model: true, tokens: reservation))
            throw new InvalidOperationException("Family inference budget exhausted.");
        var output = await CompleteInference(principal, definition, run, body, profile, null, reservation, 0, ct, stillAllowed);
        return FamilySynthesis.Project(request, output, run.ExecutionId, profile.Model);
    }
    finally { ledger.Close(run.ExecutionId, principal.Name); }
}

async Task<DocumentSynopsisResult> CompleteDocumentSynopsis(DocumentSynopsisRequest request, Func<bool> stillAllowed, CancellationToken ct)
{
    var definition = manifests["shepherd"];
    var profile = config.InferenceProfiles[definition.InferenceProfile];
    if (!DocumentAnswers.ApprovedProfile(profile) || collaboration?.BlocksStandalone(definition.Name) == true)
        throw new InvalidOperationException("Document synopsis inference unavailable.");
    var principal = new Principal(uint.MaxValue, DocumentAnswers.PrincipalName, "service", [], []);
    var limit = Math.Min(DocumentSynopsis.OutputTokens, definition.Budgets.MaxOutputTokens ?? DocumentSynopsis.OutputTokens);
    var body = DocumentSynopsis.BuildPrompt(request, limit);
    body["model"] = profile.Model;
    var content = body.ToJsonString(DocumentAnswers.ModelJson);
    var bytes = Encoding.UTF8.GetByteCount(content);
    if (bytes > definition.Budgets.MaxInputBytes) throw new DocumentSynopsisBudgetException();
    var reservation = bytes + limit;
    var deadline = DateTimeOffset.UtcNow.AddSeconds(45);
    var run = ledger.Begin(principal, definition, "document-synopsis-" + request.RequestId.ToString("N"),
        request.ExpiresAtUtc < deadline ? request.ExpiresAtUtc : deadline);
    try
    {
        store.Audit(principal.Name, run.ExecutionId, "document.synopsis", Decision.Allowed,
            "document-synopsis-admitted", request.RequestId.ToString("N"));
        if (!ledger.Charge(run.ExecutionId, principal, definition, model: true, tokens: reservation))
            throw new InvalidOperationException("Document synopsis inference budget exhausted.");
        var output = await CompleteInference(principal, definition, run, body, profile, null, reservation, 0, ct,
            stillAllowed, content, 8192);
        return DocumentSynopsis.Project(request, output, run.ExecutionId, profile.Model);
    }
    finally { ledger.Close(run.ExecutionId, principal.Name); }
}

async Task<DocumentAnswerResult> CompleteDocumentAnswer(DocumentAnswerRequest request, Func<bool> stillAllowed, CancellationToken ct)
{
    var definition = manifests["shepherd"];
    var profile = config.InferenceProfiles[definition.InferenceProfile];
    if (!DocumentAnswers.ApprovedProfile(profile) || collaboration?.BlocksStandalone(definition.Name) == true)
        throw new InvalidOperationException("Document answer inference unavailable.");

    var principal = new Principal(uint.MaxValue, DocumentAnswers.PrincipalName, "service", [], []);
    var outputLimit = Math.Min(DocumentAnswers.ModelOutputTokens,
        definition.Budgets.MaxOutputTokens ?? DocumentAnswers.ModelOutputTokens);
    var body = DocumentAnswers.BuildPrompt(request, outputLimit);
    body["model"] = profile.Model;
    var content = body.ToJsonString(DocumentAnswers.ModelJson);
    var requestBytes = Encoding.UTF8.GetByteCount(content);
    if (requestBytes > definition.Budgets.MaxInputBytes) throw new InvalidDataException("Document answer input exceeds limit.");
    var reservation = requestBytes + outputLimit;
    var deadline = DateTimeOffset.UtcNow.AddSeconds(15);
    var run = ledger.Begin(principal, definition, "document-answer-" + request.RequestId.ToString("N"),
        request.ExpiresAtUtc < deadline ? request.ExpiresAtUtc : deadline);
    try
    {
        store.Audit(principal.Name, run.ExecutionId, "document.answer", Decision.Allowed,
            "document-answer-admitted", request.RequestId.ToString("N"));
        if (!ledger.Charge(run.ExecutionId, principal, definition, model: true, tokens: reservation))
            throw new InvalidOperationException("Document answer inference budget exhausted.");
        var output = await CompleteInference(principal, definition, run, body, profile, null, reservation, 0, ct,
            stillAllowed, content, DocumentAnswers.ModelResponseBytes);
        return DocumentAnswers.Project(request, output, run.ExecutionId, profile.Model);
    }
    finally { ledger.Close(run.ExecutionId, principal.Name); }
}

async Task<FamilyIntentResult> CompleteFamilyIntent(FamilyIntentRequest request, Func<bool> stillAllowed, CancellationToken ct)
{
    var definition = manifests["shepherd"];
    var profile = config.InferenceProfiles[definition.InferenceProfile];
    if (collaboration?.BlocksStandalone(definition.Name) == true)
        return new(request.TurnId, "unavailable", Code: "planner_unavailable");

    // Share Shepherd's document workload budget. A separate name would grant another allowance.
    var principal = new Principal(uint.MaxValue, DocumentAnswers.PrincipalName, "service", [], []);
    var turn = new FamilyIntentTurn(request.TurnId, request.Text, request.HouseholdDate,
        request.AllowedIntents.ToHashSet(StringComparer.Ordinal), request.HasCurrentShoppingList is true);
    return await FamilyIntentPlanner.PlanAsync(turn, profile, async (body, limit) =>
    {
        var maximum = Math.Min(FamilyIntentPlanner.ModelOutputTokens,
            definition.Budgets.MaxOutputTokens ?? FamilyIntentPlanner.ModelOutputTokens);
        body["max_tokens"] = maximum;
        var content = body.ToJsonString(DocumentAnswers.ModelJson);
        var bytes = Encoding.UTF8.GetByteCount(content);
        if (bytes > definition.Budgets.MaxInputBytes) throw new InvalidDataException("Family intent input exceeds limit.");
        var reservation = bytes + maximum;
        var run = ledger.Begin(principal, definition, "family-intent-" + request.TurnId.ToString("N"), request.ExpiresAtUtc);
        try
        {
            store.Audit(principal.Name, run.ExecutionId, "family.intent", Decision.Allowed,
                "family-intent-admitted", request.TurnId.ToString("N"));
            if (!ledger.Charge(run.ExecutionId, principal, definition, model: true, tokens: reservation))
                throw new InvalidOperationException("Family intent inference budget exhausted.");
            return await CompleteInference(principal, definition, run, body, profile, null, reservation, 0, limit,
                stillAllowed, content, FamilyIntentPlanner.ModelResponseBytes);
        }
        finally { ledger.Close(run.ExecutionId, principal.Name); }
    }, ct);
}

async Task<(OwlRun, string)> DispatchOwlRole(OwlTurn turn, string scope, string role, string? parentExecutionId, JsonObject body,
    Func<bool> stillAllowed, CancellationToken ct)
{
    if (!stillAllowed()) throw new UnauthorizedAccessException();
    var worker = owlRoles![role];
    var shared = manifests["shepherd"];
    var profile = config.InferenceProfiles[worker.Definition.InferenceProfile];
    // All roles and the legacy planner spend from the same existing workload allowance.
    var definition = worker.Definition with { Budgets = shared.Budgets };
    var principal = new Principal(uint.MaxValue, DocumentAnswers.PrincipalName, "service", [], []);
    var messages = body["messages"]!.AsArray();
    messages[0]!["content"] = worker.Instructions.Trim() + "\n" + messages[0]!["content"]!.GetValue<string>();
    var maximum = Math.Min(body["max_tokens"]!.GetValue<int>(), shared.Budgets.MaxOutputTokens ?? 256);
    body["max_tokens"] = maximum;
    var content = body.ToJsonString(DocumentAnswers.ModelJson);
    int input = Encoding.UTF8.GetByteCount(content);
    if (input > shared.Budgets.MaxInputBytes) throw new InvalidDataException("Owl input exceeds limit.");
    var reservation = input + maximum;
    var eventId = "owl-" + StateStore.Digest($"{scope}/{turn.RequestId:N}/{role}")[..60].ToLowerInvariant();
    var ticket = ledger.Begin(principal, definition, eventId, turn.ExpiresAtUtc);
    var capability = worker.Definition.RequestedCapabilities[0];
    try
    {
        store.Audit(principal.Name, ticket.ExecutionId, capability, Decision.Allowed,
            "family-owl-role-admitted", turn.RequestId.ToString("N"));
        if (parentExecutionId is not null)
            store.Audit(principal.Name, ticket.ExecutionId, capability, Decision.Allowed,
                "family-owl-child-run", parentExecutionId);
        if (!ledger.Charge(ticket.ExecutionId, principal, definition, model: true, tokens: reservation))
            throw new RunBudgetExceededException();
        var result = await CompleteInference(principal, definition, ticket, body, profile, null,
            reservation, 0, ct, stillAllowed, content, FamilyIntentPlanner.ModelResponseBytes);
        return (new OwlRun(role, worker.Animal, ticket.ExecutionId, parentExecutionId), result);
    }
    finally { ledger.Close(ticket.ExecutionId, principal.Name); }
}

async Task<string> CompleteInference(Principal p, AgentDefinition a, RunTicket run, JsonObject body,
    InferenceProfile profile, PackModelCycle? liveCycle, long reservation, int maxRetries, CancellationToken requestAborted,
    Func<bool>? stillAllowed = null, string? serializedBody = null, int responseBytes = 8 * 1024 * 1024)
{
    var runId = run.ExecutionId;
    var remaining = run.Deadline - DateTimeOffset.UtcNow;
    if (remaining <= TimeSpan.Zero) throw new OperationCanceledException("Execution expired before admission.");
    using var deadline = CancellationTokenSource.CreateLinkedTokenSource(requestAborted, ledger.Cancellation(runId, p.Name));
    deadline.CancelAfter(remaining);
    var enqueued = DateTimeOffset.UtcNow;
    string result;
    try
    {
    result = await admission.Enqueue(a.Name, a.Name == "suricata" ? 0 : 1, async ct =>
    {
        if (stillAllowed is not null && !stillAllowed()) throw new UnauthorizedAccessException("Family scope revoked before inference.");
        if (quarantined || circuitUntil > DateTimeOffset.UtcNow) {
            if (liveCycle is not null) pack!.Progress.Update(liveCycle.Id, state: "unavailable");
            throw new InvalidOperationException("Inference circuit open.");
        }
        if (liveCycle is not null) pack!.Progress.Update(liveCycle.Id, state: "streaming");
        using var trace = Admission.Traces.StartActivity("inference");
        trace?.SetTag("herd.agent.id", a.Name); trace?.SetTag("herd.execution.id", runId);
        var started = DateTimeOffset.UtcNow;
        var start = System.Diagnostics.Stopwatch.StartNew();
        int attempts = 0;
        void Measure(string status, long? input = null, long? output = null, long? total = null)
        {
            try
            {
                telemetry.Record(new(Guid.NewGuid().ToString("N"), p.Name, runId, started,
                    (started - enqueued).TotalMilliseconds, start.Elapsed.TotalMilliseconds,
                    input, output, total, attempts, status, trace?.TraceId.ToString()));
            }
            catch (Exception ex) when (ex is IOException or UnauthorizedAccessException)
            { app.Logger.LogWarning("Inference telemetry could not be persisted."); }
        }
        try
        {
            using var timeout = CancellationTokenSource.CreateLinkedTokenSource(ct); timeout.CancelAfter(TimeSpan.FromSeconds(profile.TimeoutSeconds));
            for (int attempt = 0; ; attempt++)
            {
                if (attempt > 0 && (collaboration?.BeforeModel(runId, p.Name, reservation) == false ||
                    !ledger.Charge(runId, p, a, model: true, tokens: reservation)))
                    throw new InvalidOperationException("Inference retry budget exhausted.");
                timeout.Token.ThrowIfCancellationRequested();
                if (ledger.Get(runId, p.Name) is null)
                    throw new OperationCanceledException("Execution expired before inference dispatch.", timeout.Token);
                using var req = new HttpRequestMessage(HttpMethod.Post, profile.Endpoint.TrimEnd('/') + "/chat/completions") { Content = new StringContent(serializedBody ?? body.ToJsonString(), Encoding.UTF8, "application/json") };
                if (profile.ApiKeyEnvironment is not null)
                {
                    var key = Environment.GetEnvironmentVariable(profile.ApiKeyEnvironment) ?? throw new InvalidDataException("Inference credential unavailable.");
                    req.Headers.Authorization = new AuthenticationHeaderValue("Bearer", key);
                }
                attempts++; Admission.ModelRequests.Add(1);
                using var response = await upstream.SendAsync(req, HttpCompletionOption.ResponseHeadersRead, timeout.Token);
                if ((int)response.StatusCode is 429 or 503 && attempt < maxRetries)
                {
                    store.Audit(p.Name, runId, "inference", Decision.Denied, "bounded-retry", "inference");
                    await Task.Delay(TimeSpan.FromMilliseconds(250 * Math.Pow(2, attempt)), timeout.Token); continue;
                }
                response.EnsureSuccessStatusCode();
                await using var stream = await response.Content.ReadAsStreamAsync(timeout.Token);
                string output;
                if (liveCycle is not null && string.Equals(response.Content.Headers.ContentType?.MediaType, "text/event-stream", StringComparison.OrdinalIgnoreCase))
                    output = await ModelStream.Read(stream, delta => pack!.Progress.Update(liveCycle.Id, text: delta), timeout.Token);
                else
                {
                using var bounded = new MemoryStream(); byte[] buffer = new byte[8192];
                while (true)
                {
                    int n = await stream.ReadAsync(buffer, timeout.Token); if (n == 0) break;
                    if (bounded.Length + n > responseBytes) throw new InvalidDataException("Inference response too large.");
                    bounded.Write(buffer, 0, n);
                }
                output = Encoding.UTF8.GetString(bounded.ToArray());
                }
                using var doc = JsonDocument.Parse(output);
                long? Count(string key) => doc.RootElement.TryGetProperty("usage", out var usage) &&
                    usage.ValueKind == JsonValueKind.Object && usage.TryGetProperty(key, out var value) &&
                    value.ValueKind == JsonValueKind.Number && value.TryGetInt64(out var number) && number >= 0 ? number : null;
                var total = Count("total_tokens");
                if (p.Kind == "agent") collaboration?.RecordUsage(runId, p.Name, total);
                if (total.HasValue) { ledger.RecordUsage(runId, total.Value); Admission.Tokens.Add(total.Value); }
                var limited = OutputLimited(doc.RootElement);
                if (liveCycle is not null)
                {
                    var choice = doc.RootElement.GetProperty("choices")[0];
                    var reason = choice.GetProperty("finish_reason").GetString();
                    pack!.Progress.Update(liveCycle.Id, state: limited ? "incomplete" : reason == "tool_calls" ? "tool" : "returned", finish: reason);
                }
                Measure(limited ? "output-limit" : "completed", Count("prompt_tokens"), Count("completion_tokens"), total);
                failures = 0; store.Audit(p.Name, runId, "inference", limited ? Decision.ExecutionFailed : Decision.Executed,
                    limited ? "model-output-limit" : "response-completed", "inference"); return output;
            }
        }
        catch (OperationCanceledException)
        {
            QuarantineInference();
            if (liveCycle is not null) pack!.Progress.Update(liveCycle.Id, state: "interrupted");
            Measure("cancelled");
            // HTTP cancellation does not prove upstream GPU work stopped. Fail closed until an operator verifies quiescence.
            Admission.Failures.Add(1); store.Audit(p.Name, runId, "inference", Decision.ExecutionFailed, "cancelled-quarantined", "inference"); throw;
        }
        catch (ModelStreamException)
        {
            QuarantineInference();
            if (liveCycle is not null) pack!.Progress.Update(liveCycle.Id, state: "interrupted");
            Measure("failed");
            Admission.Failures.Add(1); store.Audit(p.Name, runId, "inference", Decision.ExecutionFailed, "incomplete-stream-quarantined", "inference");
            throw new InvalidOperationException("Inference stream interrupted.");
        }
        catch (HttpRequestException ex)
        {
            if (ex.StatusCode is null) QuarantineInference();
            if (liveCycle is not null) pack!.Progress.Update(liveCycle.Id, state: "failed");
            Measure("failed");
            Admission.Failures.Add(1); store.Audit(p.Name, runId, "inference", Decision.ExecutionFailed, "upstream-unavailable", "inference");
            if (Interlocked.Increment(ref failures) >= 3) circuitUntil = DateTimeOffset.UtcNow.AddSeconds(30);
            throw new InvalidOperationException("Inference unavailable.");
        }
        finally { Admission.Latency.Record(start.Elapsed.TotalSeconds); }
    }, deadline.Token);
    }
    catch
    {
        if (liveCycle is not null) pack!.Progress.InterruptIfActive(liveCycle.Id);
        throw;
    }
    return result;
}

await app.StartAsync();
var nodeAuthority = config.NodeGateway is { } configuredNode
    ? new UriBuilder("https", System.Net.IPAddress.Parse(configuredNode.ListenAddress).ToString(), configuredNode.Port)
        .Uri.GetLeftPart(UriPartial.Authority) : null;
var familyAuthority = config.FamilySynthesis is { } configuredFamily
    ? new UriBuilder("https", System.Net.IPAddress.Parse(configuredFamily.ListenAddress).ToString(), configuredFamily.Port)
        .Uri.GetLeftPart(UriPartial.Authority) : null;
var documentAuthority = config.DocumentAnswers is { } configuredDocuments
    ? new UriBuilder("https", System.Net.IPAddress.Parse(configuredDocuments.ListenAddress).ToString(), configuredDocuments.Port)
        .Uri.GetLeftPart(UriPartial.Authority) : null;
if (app.Urls.Any(url => !url.StartsWith("http://unix:", StringComparison.Ordinal) &&
    url != "http://" + operatorHost + ":17640" && url != nodeAuthority && url != familyAuthority && url != documentAuthority))
    throw new InvalidOperationException("Unexpected listener.");
if (OperatingSystem.IsLinux()) File.SetUnixFileMode(config.SocketPath, UnixFileMode.UserRead | UnixFileMode.UserWrite | UnixFileMode.GroupRead | UnixFileMode.GroupWrite);
await app.WaitForShutdownAsync();

static bool IsAnimalIconAsset(PathString path) => path == "/agent-icons.js" || path == "/agent-icons.css" ||
    path.StartsWithSegments("/animal-icons");

sealed record PeerIdentity(uint Uid);
