using Herd.Contracts;
using System.Diagnostics;
using System.Text.Json;
using System.Text.Json.Nodes;

namespace Herd.Core;

public interface ICapabilityAdapter
{
    Task<JsonElement> Invoke(CapabilityRequest request, CancellationToken cancellation);
}

public sealed class ReadOnlyAdapters(RuntimeConfig config) : ICapabilityAdapter
{
    public async Task<JsonElement> Invoke(CapabilityRequest request, CancellationToken cancellation)
    {
        if (TemporaryMaintenance.Handles(request.Capability))
            return await new MaintenanceAdapter(config).Invoke(request, cancellation);
        if (HomeAssistantReads.Handles(request.Capability))
            return await new HomeAssistantAdapter(config).Invoke(request, cancellation);
        object data;
        if (request.Node != "bastion" && request.Capability is "network.routes.read" or "vpn.status.read" or "vpn.configuration.propose")
            return JsonSerializer.SerializeToElement(ReadRemoteRoutes(request.Node), Wire.Json);
        if (request.Node != "bastion" && request.Capability is not ("network.topology.read" or "homeassistant.entities.read" or "climate.status.read"))
            throw new InvalidDataException("Local adapter cannot represent a remote node.");
        switch (request.Capability)
        {
            case "ai.news.read":
                if (request.Node != "bastion" || request.Resource != "ai-news")
                    throw new InvalidDataException("AI news scope required.");
                if (config.AiNewsFile is null || !File.Exists(config.AiNewsFile))
                    return JsonSerializer.SerializeToElement(new { status = "unknown", reason = "ai-news-source-not-configured" });
                using (var news = File.OpenRead(config.AiNewsFile))
                {
                    if (news.Length > 48000) throw new InvalidDataException("AI news snapshot size limit.");
                    using var snapshot = await JsonDocument.ParseAsync(news, cancellationToken: cancellation);
                    if (System.Text.Encoding.UTF8.GetByteCount(JsonSerializer.Serialize(snapshot.RootElement, Wire.Json)) > 36000)
                        throw new InvalidDataException("AI news evidence wire size limit.");
                    var observed = snapshot.RootElement.GetProperty("observedAt").GetDateTimeOffset();
                    if (observed > DateTimeOffset.UtcNow.AddMinutes(5) || observed < DateTimeOffset.UtcNow.AddHours(-24))
                        throw new InvalidDataException("AI news snapshot is stale or future-dated.");
                    return snapshot.RootElement.Clone();
                }
            case "conferences.opportunities.read":
                if (request.Resource != "conferences") throw new InvalidDataException("Conference resource required.");
                if (config.ConferenceOpportunitiesFile is null || !File.Exists(config.ConferenceOpportunitiesFile))
                    return JsonSerializer.SerializeToElement(new { status = "unknown", reason = "conference-source-not-configured" });
                using (var source = File.OpenRead(config.ConferenceOpportunitiesFile))
                {
                    if (source.Length > 48000) throw new InvalidDataException("Conference snapshot size limit.");
                    using var snapshot = await JsonDocument.ParseAsync(source, cancellationToken: cancellation);
                    if (System.Text.Encoding.UTF8.GetByteCount(JsonSerializer.Serialize(snapshot.RootElement, Wire.Json)) > 36000)
                        throw new InvalidDataException("Conference evidence wire size limit.");
                    var observed = snapshot.RootElement.GetProperty("observedAt").GetDateTimeOffset();
                    if (observed > DateTimeOffset.UtcNow.AddMinutes(5) || observed < DateTimeOffset.UtcNow.AddHours(-24))
                        throw new InvalidDataException("Conference snapshot is stale or future-dated.");
                    return snapshot.RootElement.Clone();
                }
            case "system.health.read":
            case "system.resources.read":
                var mem = File.ReadAllLines("/proc/meminfo").Take(4).ToArray();
                data = new { evidenceKind = "Observed", observedAt = DateTimeOffset.UtcNow,
                    load = File.ReadAllText("/proc/loadavg").Trim(), memory = mem,
                    cpuCounters = File.ReadLines("/proc/stat").First(), cpuSampleInterval = "single sample; utilization unknown",
                    infrastructure = await Collect("snapshot.py", cancellation) };
                break;
            case "services.status.read":
            case "containers.status.read": data = await Collect("snapshot.py", cancellation); break;
            case "network.discovery.run":
                if (config.DiscoveryConfig is null) throw new InvalidDataException("Discovery scope is not configured.");
                data = await Collect("network_discovery.py", cancellation, ["--config", config.DiscoveryConfig, "--target", request.Resource], 45); break;
            case "network.routes.read":
            case "vpn.status.read": data = await Collect("network_snapshot.py", cancellation); break;
            case "network.topology.read": data = ReadMap(false, request.Node); break;
            case "homeassistant.entities.read":
            case "climate.status.read": data = ReadMap(true, request.Node); break;
            case "vpn.configuration.propose":
                data = new { status = "proposal-only", hubAndSpoke = true, routes = await Collect("network_snapshot.py", cancellation),
                    instruction = "No route, firewall or VPN changes are authorized." }; break;
            default: throw new InvalidDataException("Adapter unavailable.");
        }
        return JsonSerializer.SerializeToElement(data, Wire.Json);
    }
    private object ReadRemoteRoutes(string node)
    {
        if (node is not ("node-home" or "node-almorox") || config.ObservationFile is null || !File.Exists(config.ObservationFile))
            return new { status = "unknown", reason = "remote-route-source-not-configured" };
        if (new FileInfo(config.ObservationFile).Length > 4194304) throw new InvalidDataException("Observation size limit.");
        using var doc = JsonDocument.Parse(File.ReadAllText(config.ObservationFile));
        var root = doc.RootElement;
        var observer = node == "node-almorox" ? "node-almo" : node;
        var topology = root.TryGetProperty("topology", out var nested) ? nested : JsonSerializer.SerializeToElement(new { });
        var routes = topology.TryGetProperty("observed_routes", out var entries)
            ? entries.EnumerateArray().Where(e => e.GetProperty("observer").GetString() == observer)
                .SelectMany(e => e.GetProperty("routes").EnumerateArray()).Take(64).Select(e => e.Clone()).ToArray() : [];
        return new { status = routes.Length == 0 ? "unknown" : "cached", node, observer, routes,
            source = "legacy-house-observer", routeObservedAt = (string?)null, freshness = "unknown",
            sourceMapUpdatedAt = root.TryGetProperty("updated_at", out var t) ? t.Clone() : (JsonElement?)null,
            vpnPeerHandshakeHealth = "unknown", writesAuthorized = false };
    }
    private object ReadMap(bool home, string node)
    {
        if (config.ObservationFile is null || !File.Exists(config.ObservationFile))
            return new { status = "unknown", reason = "observation-source-not-configured" };
        if (new FileInfo(config.ObservationFile).Length > 4194304) throw new InvalidDataException("Observation size limit.");
        using var doc = JsonDocument.Parse(File.ReadAllText(config.ObservationFile));
        var root = doc.RootElement;
        List<JsonElement> devices = [];
        int matchingDevices = 0, evidenceBytes = 0;
        if (root.TryGetProperty("devices", out var map)) foreach (var item in map.EnumerateObject())
        {
            var v = item.Value;
            // Never provide images or camera data to a model by default.
            if (v.TryGetProperty("kind", out var kind) && kind.GetString() == "camera") continue;
            if (home && (!v.TryGetProperty("protocol", out var protocol) || protocol.GetString() != "zigbee")) continue;
            // A node grant is not permission to read the other site's observations.
            var site = node == "node-almorox" ? "home-b" : "home-a";
            if (!v.TryGetProperty("site", out var s) || s.GetString() != site) continue;
            matchingDevices++;
            if (devices.Count >= 64) continue;
            var safe = new JsonObject();
            foreach (var key in new[] { "id", "kind", "protocol", "presence", "sources", "first_seen",
                "last_positive_observation_at", "measurement_observed_at", "cached_measurements", "identity", "addresses" })
                if (v.TryGetProperty(key, out var value)) safe[key] = JsonNode.Parse(value.GetRawText());
            var projected = JsonSerializer.SerializeToElement(safe);
            // MAF embeds tool JSON in a message string. Bound the escaped size,
            // reserving 1 KiB of the 4 KiB projection for provenance and counts.
            var bytes = System.Text.Encoding.UTF8.GetByteCount(JsonSerializer.Serialize(projected.GetRawText(), Wire.Json));
            if (!home && evidenceBytes + bytes > 3072) continue;
            devices.Add(projected); evidenceBytes += bytes;
        }
        return new { status = "cached", source = "legacy-house-observer", devices,
            updatedAt = root.TryGetProperty("updated_at", out var t) && t.ValueKind == JsonValueKind.String && t.TryGetDateTimeOffset(out _)
                ? t.Clone() : (JsonElement?)null,
            freshness = "evaluate each source timestamp; registry presence is not liveness", truncatedAt = 64,
            matchingDevices, omittedDevices = matchingDevices - devices.Count,
            coverage = matchingDevices > devices.Count ? "partial; omitted devices remain unassessed" : "all matching registry entries; liveness remains unknown",
            projectionByteLimit = home ? (int?)null : 4096 };
    }
    private async Task<JsonElement> Collect(string script, CancellationToken ct, string[]? arguments = null, int seconds = 20)
    {
        // Both program and script are selected by code; model arguments never enter argv.
        var info = new ProcessStartInfo("/usr/bin/python3") { RedirectStandardOutput = true, RedirectStandardError = true, UseShellExecute = false };
        info.ArgumentList.Add(Path.Combine(config.CollectorDirectory, script));
        foreach (var argument in arguments ?? []) info.ArgumentList.Add(argument);
        info.Environment.Clear(); info.Environment["PATH"] = "/usr/bin:/bin"; info.Environment["LANG"] = "C.UTF-8";
        using var p = Process.Start(info) ?? throw new IOException("Collector unavailable.");
        using var timeout = CancellationTokenSource.CreateLinkedTokenSource(ct); timeout.CancelAfter(TimeSpan.FromSeconds(seconds));
        try
        {
            var output = ReadBounded(p.StandardOutput, timeout.Token);
            var errors = ReadBounded(p.StandardError, timeout.Token);
            await p.WaitForExitAsync(timeout.Token); await errors;
            if (p.ExitCode != 0) throw new IOException("Collector failed.");
            return JsonDocument.Parse(await output).RootElement.Clone();
        }
        catch { try { p.Kill(true); } catch (InvalidOperationException) { } throw; }
    }
    private static async Task<string> ReadBounded(StreamReader reader, CancellationToken ct)
    {
        char[] chars = new char[65537]; int total = 0;
        while (true)
        {
            int n = await reader.ReadAsync(chars.AsMemory(total), ct);
            if (n == 0) return new string(chars, 0, total);
            total += n;
            if (total >= chars.Length) throw new IOException("Collector output limit.");
        }
    }
}

public sealed class SimulatedAdapter(StateStore store) : ICapabilityAdapter
{
    public Task<JsonElement> Invoke(CapabilityRequest r, CancellationToken ct)
    {
        ct.ThrowIfCancellationRequested();
        if (r.Node != "simulation" || r.Resource != "incident" ||
            !r.Arguments.TryGetProperty("expectedState", out var e) || e.GetString() != "open" || r.Evidence.Length == 0)
            throw new InvalidDataException("Simulation preconditions failed.");
        var state = store.Read("simulation.json", "open");
        if (state != "open") throw new InvalidOperationException("Simulation state changed.");
        store.Write("simulation.json", "resolved");
        var verified = store.Read("simulation.json", "unknown") == "resolved";
        return Task.FromResult(JsonSerializer.SerializeToElement(new { simulated = true, previousState = "open", state = "resolved", verified }));
    }
}
