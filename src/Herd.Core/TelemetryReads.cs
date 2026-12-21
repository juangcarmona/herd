using System.Globalization;
using System.Net;
using System.Net.Http.Headers;
using System.Text.Json;
using System.Text.RegularExpressions;
using Herd.Contracts;

namespace Herd.Core;

public sealed class TelemetryReadException(Decision decision, string code) : Exception(code)
{
    public Decision Decision { get; } = decision;
    public string Code { get; } = code;
}

public static class TelemetryReads
{
    public const string Metrics = "telemetry.metrics.read", Logs = "telemetry.logs.read", Traces = "telemetry.traces.read";
    public static bool Handles(string capability) => capability is Metrics or Logs or Traces;
    public static string? NodeLabel(string node) => node switch
    { "bastion" or "node-home" or "edge-hub" => node, "node-almorox" => "node-almo", _ => null };

    public static void Validate(TelemetryQueryConnection? c)
    {
        if (c is null) return;
        if (!Uri.TryCreate(c.Endpoint, UriKind.Absolute, out var u) || u.UserInfo.Length != 0 ||
            u.Query.Length != 0 || u.Fragment.Length != 0 || u.AbsolutePath != "/" ||
            u.Scheme is not ("http" or "https") ||
            (u.Scheme == "http" && !PrivateAddress(u.Host)) ||
            !Path.IsPathFullyQualified(c.CredentialFile) || c.Services is not { Length: > 0 and <= 16 } ||
            c.Services.Any(s => !Configuration.IsId(s)) || c.Services.Distinct().Count() != c.Services.Length)
            throw new InvalidDataException("Invalid telemetry query connection.");
        _ = Credential(c.CredentialFile);
    }

    private static bool PrivateAddress(string host)
    {
        if (!IPAddress.TryParse(host.Trim('[', ']'), out var ip)) return false;
        if (IPAddress.IsLoopback(ip)) return true;
        var b = ip.GetAddressBytes();
        return b.Length == 4 && (b[0] == 10 || b[0] == 192 && b[1] == 168 || b[0] == 172 && b[1] is >= 16 and <= 31);
    }

    internal static string Credential(string path)
    {
        var f = new FileInfo(path);
        var parent = f.Directory;
        if (!f.Exists || f.Length is < 1 or > 4096 || f.LinkTarget is not null ||
            parent is null || parent.LinkTarget is not null ||
            (OperatingSystem.IsLinux() && (File.GetUnixFileMode(parent.FullName) & (UnixFileMode.GroupWrite | UnixFileMode.OtherWrite)) != 0) ||
            (OperatingSystem.IsLinux() && (File.GetUnixFileMode(path) & (UnixFileMode.GroupRead | UnixFileMode.GroupWrite |
                UnixFileMode.GroupExecute | UnixFileMode.OtherRead | UnixFileMode.OtherWrite | UnixFileMode.OtherExecute)) != 0))
            throw new InvalidDataException("Private telemetry credential required.");
        var value = File.ReadAllText(path).Trim();
        if (!Regex.IsMatch(value, "^[A-Za-z0-9_=-]{16,4096}$", RegexOptions.CultureInvariant))
            throw new InvalidDataException("Invalid telemetry credential.");
        return value;
    }

    public static bool ValidArguments(CapabilityRequest r)
    {
        if (r.Arguments.ValueKind != JsonValueKind.Object || NodeLabel(r.Node) is null) return false;
        var fields = r.Arguments.EnumerateObject().ToArray();
        if (r.Capability == Traces)
            return fields.Length == 1 && fields[0].Name == "executionId" && fields[0].Value.ValueKind == JsonValueKind.String &&
                Guid.TryParseExact(fields[0].Value.GetString(), "N", out _);
        return fields.Length == 0 || fields.Length == 1 && fields[0].Name == "lookbackMinutes" && fields[0].Value.ValueKind == JsonValueKind.Number &&
            fields[0].Value.TryGetInt32(out var minutes) && minutes is 5 or 15 or 60;
    }
}

public sealed class TelemetryQueryAdapter : IDisposable
{
    private readonly TelemetryQueryConnection? connection;
    private readonly HttpClient client;
    public TelemetryQueryAdapter(TelemetryQueryConnection? connection, HttpMessageHandler? handler = null)
    {
        this.connection = connection;
        client = new(handler ?? new SocketsHttpHandler { AllowAutoRedirect = false, UseProxy = false })
            { Timeout = Timeout.InfiniteTimeSpan };
    }

    public async Task<JsonElement> Invoke(Principal principal, CapabilityRequest r, CancellationToken ct, string? knownTraceId = null)
    {
        if (connection is null) throw new TelemetryReadException(Decision.PreconditionFailed, "telemetry-not-configured");
        if (!TelemetryReads.ValidArguments(r) || (r.Capability == TelemetryReads.Metrics ? r.Resource != "resources" : !connection.Services.Contains(r.Resource)))
            throw new TelemetryReadException(Decision.Denied, "telemetry-profile-denied");
        using var timeout = CancellationTokenSource.CreateLinkedTokenSource(ct);
        timeout.CancelAfter(TimeSpan.FromSeconds(5));
        var now = DateTimeOffset.UtcNow;
        var minutes = r.Arguments.TryGetProperty("lookbackMinutes", out var m) ? m.GetInt32() : 15;
        var node = TelemetryReads.NodeLabel(r.Node)!;
        try
        {
            object result = r.Capability switch
            {
                TelemetryReads.Metrics => await Metrics(node, now, minutes, timeout.Token),
                TelemetryReads.Logs => await Logs(node, r.Resource, principal.Name, now, minutes, timeout.Token),
                TelemetryReads.Traces => await Traces(node, r.Resource, principal.Name, r.Arguments.GetProperty("executionId").GetString()!, now, knownTraceId, timeout.Token),
                _ => throw new TelemetryReadException(Decision.Denied, "telemetry-profile-denied")
            };
            var data = JsonSerializer.SerializeToElement(new { source = "grafana", node = r.Node, resource = r.Resource,
                queriedAt = now, evidence = result }, Wire.Json);
            if (System.Text.Encoding.UTF8.GetByteCount(data.GetRawText()) > 24576)
                throw new TelemetryReadException(Decision.ExecutionFailed, "telemetry-projection-too-large");
            return data;
        }
        catch (TelemetryReadException) { throw; }
        catch (OperationCanceledException) when (!ct.IsCancellationRequested)
        { throw new TelemetryReadException(Decision.ExecutionFailed, "telemetry-timeout"); }
        catch (Exception e) when (e is HttpRequestException or JsonException or InvalidOperationException or
            KeyNotFoundException or FormatException or ArgumentException or OverflowException or IOException or InvalidDataException or UnauthorizedAccessException)
        { throw new TelemetryReadException(Decision.ExecutionFailed, "telemetry-source-unavailable"); }
    }

    private async Task<JsonElement> Get(string path, CancellationToken ct)
    {
        using var request = new HttpRequestMessage(HttpMethod.Get, new Uri(new Uri(connection!.Endpoint), path));
        request.Headers.Authorization = new AuthenticationHeaderValue("Bearer", TelemetryReads.Credential(connection.CredentialFile));
        using var response = await client.SendAsync(request, HttpCompletionOption.ResponseHeadersRead, ct);
        if (response.StatusCode is HttpStatusCode.Unauthorized or HttpStatusCode.Forbidden)
            throw new TelemetryReadException(Decision.Denied, "telemetry-source-denied");
        if (!response.IsSuccessStatusCode) throw new TelemetryReadException(Decision.ExecutionFailed, "telemetry-source-unavailable");
        if (response.Content.Headers.ContentLength > 262144) throw new InvalidDataException("Telemetry response too large.");
        using var stream = await response.Content.ReadAsStreamAsync(ct);
        using var bytes = new MemoryStream();
        var buffer = new byte[8192];
        int count;
        while ((count = await stream.ReadAsync(buffer, ct)) > 0)
        {
            if (bytes.Length + count > 262144) throw new InvalidDataException("Telemetry response too large.");
            bytes.Write(buffer, 0, count);
        }
        return Wire.Parse<JsonElement>(System.Text.Encoding.UTF8.GetString(bytes.ToArray()));
    }

    private static string Query(string path, params (string Key, string Value)[] parameters) => path + "?" +
        string.Join("&", parameters.Select(p => Uri.EscapeDataString(p.Key) + "=" + Uri.EscapeDataString(p.Value)));

    private async Task<object> Metrics(string node, DateTimeOffset now, int minutes, CancellationToken ct)
    {
        string Select(string metric) => metric + "{node=\"" + node + "\"" + (metric.StartsWith("node_filesystem_", StringComparison.Ordinal) ? ",mountpoint=\"/\"" : "") + "}";
        var names = new[] { "node_memory_MemAvailable_bytes", "node_memory_MemTotal_bytes", "node_filesystem_avail_bytes", "node_filesystem_size_bytes", "node_load1" };
        string Label(string expression, string reading) => "label_replace(" + expression + ",\"reading\",\"" + reading + "\",\"\",\"\")";
        var parts = names.SelectMany(name => new[] { Label(Select(name), name), Label("timestamp(" + Select(name) + ")", name + ".observed") }).ToList();
        const string cpu = "cpu_utilization_percent";
        parts.Add(Label("100 * (1 - avg by (node) (rate(node_cpu_seconds_total{node=\"" + node + "\",mode=\"idle\"}[" + minutes + "m])))", cpu));
        parts.Add(Label("min by (node) (timestamp(node_cpu_seconds_total{node=\"" + node + "\",mode=\"idle\"}))", cpu + ".observed"));
        var doc = await Get(Query("/api/datasources/proxy/uid/prometheus/api/v1/query", ("query", string.Join(" or ", parts))), ct);
        if (doc.GetProperty("status").GetString() != "success" || doc.GetProperty("data").GetProperty("resultType").GetString() != "vector")
            throw new InvalidDataException("Invalid metric result.");
        var rows = doc.GetProperty("data").GetProperty("result");
        if (rows.GetArrayLength() > 32) throw new InvalidDataException("Metric series limit.");
        var values = new Dictionary<string, double>(StringComparer.Ordinal);
        foreach (var row in rows.EnumerateArray())
        {
            var labels = row.GetProperty("metric");
            if (labels.GetProperty("node").GetString() != node) throw new InvalidDataException("Wrong metric node.");
            var name = labels.GetProperty("reading").GetString()!;
            if (!names.Append(cpu).Any(n => name == n || name == n + ".observed")) throw new InvalidDataException("Wrong metric profile.");
            if (double.TryParse(row.GetProperty("value")[1].GetString(), NumberStyles.Float, CultureInfo.InvariantCulture, out var value) && double.IsFinite(value))
                if (!values.TryAdd(name, value)) throw new InvalidDataException("Duplicate metric result.");
        }
        var result = new List<object>();
        var stale = false;
        foreach (var name in names.Append(cpu))
            if (values.TryGetValue(name, out var value) && values.TryGetValue(name + ".observed", out var stamp))
            {
                var observed = DateTimeOffset.FromUnixTimeMilliseconds(checked((long)(stamp * 1000)));
                if (observed > now.AddSeconds(60)) throw new InvalidDataException("Future metric sample.");
                stale |= now - observed > TimeSpan.FromSeconds(90);
                result.Add(new { name, value, observedAt = observed, ageSeconds = (now - observed).TotalSeconds,
                    unit = name.EndsWith("_bytes", StringComparison.Ordinal) ? "By" : name == cpu ? "%" : "1",
                    status = now - observed > TimeSpan.FromSeconds(90) ? "stale" : "observed" });
            }
        return new { status = result.Count == 0 ? "unknown" : result.Count < 6 ? "partial" : stale ? "stale" : "observed", cpuWindowMinutes = minutes,
            measurements = result, missing = names.Append(cpu).Where(n => !values.ContainsKey(n) || !values.ContainsKey(n + ".observed")).ToArray() };
    }

    private async Task<object> Logs(string node, string service, string principal, DateTimeOffset now, int minutes, CancellationToken ct)
    {
        var doc = await Get(Query("/api/datasources/proxy/uid/loki/loki/api/v1/query_range",
            ("query", "{node=\"" + node + "\",service_name=\"" + service + "\"}" +
                (service.StartsWith("herd", StringComparison.Ordinal) ? " | herd_agent_id = \"" + principal + "\"" : "")),
            ("start", now.AddMinutes(-minutes).ToUnixTimeMilliseconds() + "000000"),
            ("end", now.ToUnixTimeMilliseconds() + "000000"), ("limit", "100"), ("direction", "backward")), ct);
        if (doc.GetProperty("status").GetString() != "success") throw new InvalidDataException("Invalid log result.");
        var records = new List<object>();
        foreach (var stream in doc.GetProperty("data").GetProperty("result").EnumerateArray())
        {
            var labels = stream.GetProperty("stream");
            if (labels.GetProperty("node").GetString() != node || labels.GetProperty("service_name").GetString() != service)
                throw new InvalidDataException("Wrong log scope.");
            foreach (var entry in stream.GetProperty("values").EnumerateArray())
            {
                if (records.Count >= 100) throw new InvalidDataException("Log event limit.");
                var ns = long.Parse(entry[0].GetString()!, CultureInfo.InvariantCulture);
                var observed = DateTimeOffset.FromUnixTimeMilliseconds(ns / 1000000);
                if (observed < DateTimeOffset.FromUnixTimeMilliseconds(now.AddMinutes(-minutes).ToUnixTimeMilliseconds()) || observed > now.AddSeconds(1))
                    throw new InvalidDataException("Log time scope.");
                var metadata = entry.GetArrayLength() > 2 ? entry[2] : default;
                string? Field(string key)
                {
                    var perRecord = Safe(metadata, key);
                    var perStream = Safe(labels, key);
                    if (perRecord is not null && perStream is not null && perRecord != perStream)
                        throw new InvalidDataException("Conflicting log metadata.");
                    return perRecord ?? perStream;
                }
                if (service.StartsWith("herd", StringComparison.Ordinal) && Field("herd_agent_id") != principal)
                    throw new InvalidDataException("Peer execution metadata denied.");
                records.Add(new { observedAt = observed, eventName = Field("event_name"), errorType = Field("error_type"),
                    severity = Field("severity_text"), executionId = Guid.TryParseExact(Field("herd_execution_id"), "N", out var execution)
                        ? execution.ToString("N") : null, body = "metadata-only" });
            }
        }
        return new { status = records.Count == 0 ? "unknown" : "observed", windowMinutes = minutes, records,
            limitReached = records.Count == 100, logBodiesAvailable = false };
    }

    private async Task<object> Traces(string node, string service, string principal, string execution, DateTimeOffset now, string? knownTraceId, CancellationToken ct)
    {
        var search = "{ resource.host.name = \"" + node + "\" && resource.service.name = \"" + service +
            "\" && span.herd.execution.id = \"" + execution + "\" && span.herd.agent.id = \"" + principal + "\" }";
        // The gateway's own execution metadata avoids Tempo's eventual search-index lag.
        // A caller cannot supply this trace ID, and every returned span is still filtered.
        var id = knownTraceId;
        if (id is null)
        {
            var result = await Get(Query("/api/datasources/proxy/uid/tempo/api/search", ("q", search),
                ("start", now.AddHours(-1).ToUnixTimeSeconds().ToString(CultureInfo.InvariantCulture)),
                ("end", now.ToUnixTimeSeconds().ToString(CultureInfo.InvariantCulture)), ("limit", "1")), ct);
            var matches = result.GetProperty("traces");
            if (matches.GetArrayLength() == 0) return new { status = "unknown", executionId = execution, spans = Array.Empty<object>() };
            id = matches[0].GetProperty("traceID").GetString()!;
        }
        if (!Regex.IsMatch(id, "^[a-f0-9]{32}$", RegexOptions.CultureInvariant)) throw new InvalidDataException("Trace identifier.");
        var doc = await Get("/api/datasources/proxy/uid/tempo/api/v2/traces/" + id, ct);
        if (doc.TryGetProperty("trace", out var nested)) doc = nested;
        var spans = new List<object>();
        if (doc.ValueKind != JsonValueKind.Object || !doc.TryGetProperty("resourceSpans", out _))
            return new { status = "unknown", executionId = execution, spans };
        foreach (var resource in doc.GetProperty("resourceSpans").EnumerateArray())
        {
            var attrs = Attributes(resource.GetProperty("resource"));
            if (attrs.GetValueOrDefault("host.name") != node || attrs.GetValueOrDefault("service.name") != service) continue;
            foreach (var scope in resource.GetProperty("scopeSpans").EnumerateArray())
                foreach (var span in scope.GetProperty("spans").EnumerateArray())
                {
                    var fields = Attributes(span);
                    if (fields.GetValueOrDefault("herd.execution.id") != execution || fields.GetValueOrDefault("herd.agent.id") != principal) continue;
                    if (spans.Count >= 50) continue;
                    var start = long.Parse(span.GetProperty("startTimeUnixNano").GetString()!, CultureInfo.InvariantCulture);
                    var end = long.Parse(span.GetProperty("endTimeUnixNano").GetString()!, CultureInfo.InvariantCulture);
                    if (end < start) throw new InvalidDataException("Trace timing.");
                    var observed = DateTimeOffset.FromUnixTimeMilliseconds(start / 1000000);
                    if (observed > now.AddSeconds(60)) throw new InvalidDataException("Future trace timing.");
                    if (observed < now.AddHours(-1)) continue;
                    spans.Add(new { operation = Safe(span, "name"), observedAt = observed,
                        durationMilliseconds = (end - start) / 1000000d, errorType = fields.GetValueOrDefault("error.type") is { } e && Technical(e) ? e : null });
                }
        }
        return new { status = spans.Count == 0 ? "unknown" : "observed", executionId = execution, traceId = spans.Count == 0 ? null : id,
            spans, limitReached = spans.Count == 50, coverage = "one matching trace within the last hour; authorized spans only" };
    }

    private static Dictionary<string, string> Attributes(JsonElement element)
    {
        var result = new Dictionary<string, string>();
        if (element.TryGetProperty("attributes", out var attributes))
            foreach (var entry in attributes.EnumerateArray())
                if (entry.GetProperty("value").TryGetProperty("stringValue", out var value))
                    if (!result.TryAdd(entry.GetProperty("key").GetString()!, value.GetString()!))
                        throw new InvalidDataException("Duplicate trace attribute.");
        return result;
    }
    private static bool Technical(string value) => Regex.IsMatch(value, "^[A-Za-z0-9_.-]{1,128}$", RegexOptions.CultureInvariant);
    private static string? Safe(JsonElement element, string key) => element.ValueKind == JsonValueKind.Object &&
        element.TryGetProperty(key, out var v) && v.ValueKind == JsonValueKind.String && v.GetString() is { } s && Technical(s) ? s : null;
    public void Dispose() => client.Dispose();
}
