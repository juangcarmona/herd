using System.Diagnostics;
using System.Diagnostics.Metrics;
using System.Net;
using System.Text;
using System.Text.Json;
using Herd.Contracts;
using Herd.Core;
using Microsoft.Extensions.Logging;
using OpenTelemetry;
using OpenTelemetry.Logs;

var root = Path.Combine(Path.GetTempPath(), "herd-telemetry-" + Guid.NewGuid().ToString("N"));
Directory.CreateDirectory(root);
if (OperatingSystem.IsLinux()) File.SetUnixFileMode(root, UnixFileMode.UserRead | UnixFileMode.UserWrite | UnixFileMode.UserExecute);
var token = Path.Combine(root, "query.token");
File.WriteAllText(token, "glsa_fake_fixture_only_1234567890");
if (OperatingSystem.IsLinux()) File.SetUnixFileMode(token, UnixFileMode.UserRead | UnixFileMode.UserWrite);
var connection = new TelemetryQueryConnection("http://127.0.0.1:3000", token, ["herd-control-plane", "litellm"]);
var principal = new Principal(42001, "suricata", "agent", [], ["bastion", "node-almorox"]);
int passed = 0;
void Check(bool ok, string description) { if (!ok) throw new Exception(description); passed++; }
CapabilityRequest Request(string capability, object args, string resource = "resources", string node = "node-almorox") =>
    new(Guid.NewGuid().ToString("N"), capability, node, resource, JsonSerializer.SerializeToElement(args),
        "correlation", "key-" + Guid.NewGuid().ToString("N"), DateTimeOffset.UtcNow.AddSeconds(30), []);
async Task Reject(Func<Task> action, string code)
{
    try { await action(); } catch (TelemetryReadException e) { Check(e.Code == code, "Wrong failure code: " + e.Code); return; }
    throw new Exception("Expected rejection: " + code);
}
try
{
    using (var activity = new Activity("GET /SENSITIVE_PATH").Start())
    {
        activity.SetTag("url.full", "https://example.invalid/?token=SENSITIVE");
        activity.SetTag("herd.execution.id", new string('a', 32));
        activity.SetStatus(ActivityStatusCode.Error, "SENSITIVE_EXCEPTION");
        new SafeTelemetryTraceProcessor().OnEnd(activity);
        Check(activity.DisplayName == "http.server" && activity.GetTagItem("url.full") is null &&
            activity.StatusDescription is null, "Trace content escaped before SDK export");
        Check(activity.GetTagItem("herd.execution.id") is not null, "Trace correlation was removed");
    }
    var capture = new LogCapture();
    using (var factory = LoggerFactory.Create(b => b.AddOpenTelemetry(o =>
        o.AddProcessor(new SafeTelemetryLogProcessor()).AddProcessor(new SimpleLogRecordExportProcessor(capture)))))
    {
        factory.CreateLogger("fixture").LogError(new InvalidOperationException("SENSITIVE_EXCEPTION"), "SENSITIVE_BODY {prompt}", "SENSITIVE_PROMPT");
        Check(capture.Safe && capture.Count == 1, "Log content escaped before SDK export");
    }
    TelemetryReads.Validate(connection);
    var operational = SafeTelemetryLogProcessor.OperationalFields(new(DateTimeOffset.UtcNow,
        principal.Name, new string('a', 32), "pack.complete", "ExecutionFailed", "secret-token", "correlation", ErrorType: "secret-token"));
    Check(!operational.Any(p => Equals(p.Value, "secret-token")), "Caller-controlled code escaped through an allowed telemetry field");
    Check(TelemetryReads.NodeLabel("node-almorox") == "node-almo", "Node alias changed");
    Check(!TelemetryReads.ValidArguments(Request(TelemetryReads.Metrics, new { lookbackMinutes = "15" })), "String window accepted");
    Check(!TelemetryReads.ValidArguments(Request(TelemetryReads.Metrics, new { lookbackMinutes = 1440 })), "Unbounded window accepted");
    Check(!TelemetryReads.ValidArguments(Request(TelemetryReads.Metrics, new { query = "arbitrary" })), "Raw query accepted");
    Check(!TelemetryReads.ValidArguments(Request(TelemetryReads.Metrics, new { }, node: "unknown")), "Unknown node accepted");
    var now = DateTimeOffset.UtcNow;
    var stamp = now.AddSeconds(-120).ToUnixTimeMilliseconds() / 1000d;
    object Row(string reading, double value, string node = "node-almo") => new { metric = new { node, reading }, value = new object[] { now.ToUnixTimeSeconds(), value.ToString(System.Globalization.CultureInfo.InvariantCulture) } };
    var metricBody = JsonSerializer.Serialize(new { status = "success", data = new { resultType = "vector", result = new[] {
        Row("node_memory_MemAvailable_bytes", 100), Row("node_memory_MemAvailable_bytes.observed", stamp) } } });
    var handler = new FixtureHandler(request =>
    {
        Check(request.Headers.Authorization?.Scheme == "Bearer", "Missing query authentication");
        var uri = Uri.UnescapeDataString(request.RequestUri!.ToString());
        Check(uri.Contains("node=\"node-almo\"", StringComparison.Ordinal), "Alias missing from fixed selector");
        Check(uri.Contains("timestamp(node_memory_MemAvailable_bytes", StringComparison.Ordinal), "Original sample time not requested");
        return Reply(metricBody);
    });
    using (var adapter = new TelemetryQueryAdapter(connection, handler))
    {
        var result = await adapter.Invoke(principal, Request(TelemetryReads.Metrics, new { lookbackMinutes = 15 }), default);
        Check(result.GetProperty("node").GetString() == "node-almorox", "Logical node identity lost");
        var evidence = result.GetProperty("evidence");
        Check(evidence.GetProperty("status").GetString() == "partial", "Missing metrics became healthy");
        Check(evidence.GetProperty("measurements")[0].GetProperty("status").GetString() == "stale", "Stale metric became fresh");
        Check(evidence.GetProperty("measurements")[0].GetProperty("ageSeconds").GetDouble() >= 120, "Source timestamp replaced with query time");
    }
    using (var adapter = new TelemetryQueryAdapter(connection, new FixtureHandler(_ => Reply(metricBody.Replace("node-almo", "bastion")))))
        await Reject(async () => await adapter.Invoke(principal, Request(TelemetryReads.Metrics, new { }), default), "telemetry-source-unavailable");
    using (var adapter = new TelemetryQueryAdapter(connection, new FixtureHandler(_ => new(HttpStatusCode.Forbidden))))
        await Reject(async () => await adapter.Invoke(principal, Request(TelemetryReads.Metrics, new { }), default), "telemetry-source-denied");
    using (var adapter = new TelemetryQueryAdapter(connection, new FixtureHandler(_ => new(HttpStatusCode.Found))))
        await Reject(async () => await adapter.Invoke(principal, Request(TelemetryReads.Metrics, new { }), default), "telemetry-source-unavailable");
    using (var adapter = new TelemetryQueryAdapter(connection, new FixtureHandler(_ => Reply(new string('x', 262145)))))
        await Reject(async () => await adapter.Invoke(principal, Request(TelemetryReads.Metrics, new { }), default), "telemetry-source-unavailable");
    var logBody = JsonSerializer.Serialize(new { status = "success", data = new { result = new[] {
        new { stream = new { node = "bastion", service_name = "herd-control-plane" }, values = new object[][] {
            [ (DateTimeOffset.UtcNow.ToUnixTimeMilliseconds() * 1000000).ToString(), "SENSITIVE_RAW_BODY",
                new { herd_agent_id = "hawk", error_type = "transport" } ] } } } } });
    using (var adapter = new TelemetryQueryAdapter(connection, new FixtureHandler(_ => Reply(logBody))))
        await Reject(async () => await adapter.Invoke(principal, Request(TelemetryReads.Logs, new { }, "herd-control-plane", "bastion"), default), "telemetry-source-unavailable");
    using (var adapter = new TelemetryQueryAdapter(connection, new FixtureHandler(_ => Reply(logBody.Replace("\"hawk\"", "\"suricata\"")))))
    {
        var result = await adapter.Invoke(principal, Request(TelemetryReads.Logs, new { }, "herd-control-plane", "bastion"), default);
        Check(!result.GetRawText().Contains("SENSITIVE_RAW_BODY", StringComparison.Ordinal), "Log body escaped projection");
        Check(result.GetProperty("evidence").GetProperty("records").GetArrayLength() == 1, "Authorized metadata missing");
    }
    using (var adapter = new TelemetryQueryAdapter(null))
        await Reject(async () => await adapter.Invoke(principal, Request(TelemetryReads.Metrics, new { }), default), "telemetry-not-configured");

    var traceExecution = Guid.NewGuid().ToString("N");
    object[] Attributes(Dictionary<string, string> values) => values.Select(v => (object)new { key = v.Key, value = new { stringValue = v.Value } }).ToArray();
    object Span(string actor) => new { name = actor == principal.Name ? "capability" : "SENSITIVE_PEER_SPAN",
        startTimeUnixNano = (DateTimeOffset.UtcNow.ToUnixTimeMilliseconds() * 1000000).ToString(),
        endTimeUnixNano = (DateTimeOffset.UtcNow.AddMilliseconds(10).ToUnixTimeMilliseconds() * 1000000).ToString(),
        attributes = Attributes(new() { ["herd.execution.id"] = traceExecution, ["herd.agent.id"] = actor }) };
    var traceBody = JsonSerializer.Serialize(new { trace = new { resourceSpans = new[] { new {
        resource = new { attributes = Attributes(new() { ["host.name"] = "bastion", ["service.name"] = "herd-control-plane" }) },
        scopeSpans = new[] { new { spans = new[] { Span(principal.Name), Span("hawk") } } } } } } });
    using (var adapter = new TelemetryQueryAdapter(connection, new FixtureHandler(r =>
    {
        Check(r.RequestUri!.AbsolutePath.Contains("/api/v2/traces/", StringComparison.Ordinal), "Known trace unnecessarily waited for search indexing");
        return Reply(traceBody);
    })))
    {
        var result = await adapter.Invoke(principal, Request(TelemetryReads.Traces, new { executionId = traceExecution }, "herd-control-plane", "bastion"),
            default, new string('a', 32));
        Check(result.GetProperty("evidence").GetProperty("spans").GetArrayLength() == 1, "Peer trace span was exposed");
        Check(!result.GetRawText().Contains("SENSITIVE_PEER_SPAN", StringComparison.Ordinal), "Peer trace metadata escaped projection");
    }
    using (var adapter = new TelemetryQueryAdapter(connection, new StalledHandler()))
        await Reject(async () => await adapter.Invoke(principal, Request(TelemetryReads.Metrics, new { }), default), "telemetry-timeout");

    // Gateway checks must reject cross-node requests and foreign executions before making a backend request.
    using var store = new StateStore(Path.Combine(root, "state"));
    var ledger = new ExecutionLedger(store);
    var agent = new AgentDefinition("herd/v1", principal.Name, "instructions.md", "local", principal.Nodes,
        [TelemetryReads.Metrics, TelemetryReads.Traces], new());
    var allowed = principal with { Grants = [new(TelemetryReads.Metrics, "bastion", "resources"), new(TelemetryReads.Traces, "bastion", "herd-control-plane")] };
    var ticket = ledger.Begin(allowed, agent, "telemetry-fixture");
    var gateway = new Gateway(store, ledger, new UnusedAdapter());
    var request = Request(TelemetryReads.Metrics, new { }, node: "bastion") with { ExecutionId = ticket.ExecutionId, Deadline = ticket.Deadline };
    var denied = await gateway.Invoke(allowed, agent, request with { Node = "node-almorox" }, default);
    Check(denied.Status == Decision.Denied, "Cross-node policy bypass");
    var foreign = await gateway.Invoke(allowed, agent, Request(TelemetryReads.Traces,
        new { executionId = Guid.NewGuid().ToString("N") }, "herd-control-plane", "bastion") with { ExecutionId = ticket.ExecutionId, Deadline = ticket.Deadline }, default);
    Check(foreign.Code == "telemetry-execution-scope-denied", "Foreign execution lookup allowed");
    var missing = await gateway.Invoke(allowed, agent, request, default);
    Check(missing.Code == "telemetry-not-configured", "Unconfigured source became observed");
    var replay = await gateway.Invoke(allowed, agent, request, default);
    Check(replay.Code == "fresh-telemetry-request-required" && replay.Data is null, "Telemetry replay returned cached payload");
    var conflict = await gateway.Invoke(allowed, agent, request with { Arguments = JsonSerializer.SerializeToElement(new { lookbackMinutes = 60 }) }, default);
    Check(conflict.Status == Decision.Denied && conflict.Code == "idempotency-conflict", "Conflicting telemetry replay was not denied");
    Check(!File.ReadAllText(Path.Combine(root, "state", "receipts.json")).Contains("SENSITIVE", StringComparison.Ordinal), "Payload retained in receipt");
    ledger.Close(ticket.ExecutionId, allowed.Name);
    Check(ledger.OwnsRetainedExecution(ticket.ExecutionId, allowed.Name) && ledger.Get(ticket.ExecutionId, allowed.Name) is null,
        "Historical ownership weakened active-run admission");
    var lookup = ledger.Begin(allowed, agent, "telemetry-closed-lookup");
    var ownTrace = await gateway.Invoke(allowed, agent, Request(TelemetryReads.Traces,
        new { executionId = ticket.ExecutionId }, "herd-control-plane", "bastion") with { ExecutionId = lookup.ExecutionId, Deadline = lookup.Deadline }, default);
    Check(ownTrace.Code == "telemetry-not-configured", "Completed own execution failed ownership authorization");
    ledger.Close(lookup.ExecutionId, allowed.Name);
    Console.WriteLine($"PASS: {passed} telemetry contract, freshness, privacy and policy assertions.");
}
finally { Directory.Delete(root, true); }

static HttpResponseMessage Reply(string value) => new(HttpStatusCode.OK) { Content = new StringContent(value, Encoding.UTF8, "application/json") };
sealed class FixtureHandler(Func<HttpRequestMessage, HttpResponseMessage> respond) : HttpMessageHandler
{
    protected override Task<HttpResponseMessage> SendAsync(HttpRequestMessage request, CancellationToken ct) => Task.FromResult(respond(request));
}
sealed class UnusedAdapter : ICapabilityAdapter
{
    public Task<JsonElement> Invoke(CapabilityRequest request, CancellationToken ct) => throw new Exception("Unexpected adapter invocation");
}
sealed class StalledHandler : HttpMessageHandler
{
    protected override async Task<HttpResponseMessage> SendAsync(HttpRequestMessage request, CancellationToken ct)
    {
        await Task.Delay(TimeSpan.FromSeconds(30), ct);
        throw new Exception("Source cancellation failed");
    }
}
sealed class LogCapture : BaseExporter<LogRecord>
{
    public bool Safe { get; private set; }
    public int Count { get; private set; }
    public override ExportResult Export(in Batch<LogRecord> batch)
    {
        foreach (var record in batch)
        {
            Count++;
            Safe = record.Body == "metadata-only" && record.FormattedMessage == "metadata-only" && record.Exception is null &&
                !(record.Attributes?.Any(a => a.Key == "prompt") ?? false);
        }
        return ExportResult.Success;
    }
}
