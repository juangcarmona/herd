using System.Net.Http.Headers;
using System.Net.WebSockets;
using System.Text;
using System.Text.Json;
using Herd.Contracts;

namespace Herd.Core;

// Home Assistant is the assignment authority. Only this trusted adapter sees its credential.
public sealed class HomeAssistantAdapter(RuntimeConfig config) : ICapabilityAdapter
{
    private const int MaximumResponseBytes = 2 * 1024 * 1024;
    private const int MaximumRegistryEntries = 4096;
    private const int MaximumMatches = 20;

    public async Task<JsonElement> Invoke(CapabilityRequest request, CancellationToken cancellation)
    {
        if (!HomeAssistantReads.Handles(request.Capability) || !HomeAssistantReads.ValidArguments(request))
            throw new InvalidDataException("Invalid household request.");
        if (config.HomeAssistant is null || !config.HomeAssistant.TryGetValue(request.Node, out var connection))
            return Result(new { status = "unavailable", reason = "household-source-not-configured", node = request.Node });
        if (request.Capability == HomeAssistantReads.State && !HomeAssistantReads.PermittedEntity(config, request))
            throw new InvalidDataException("Entity outside household scope.");
        using var timeout = CancellationTokenSource.CreateLinkedTokenSource(cancellation);
        timeout.CancelAfter(TimeSpan.FromSeconds(10));
        using var handler = new SocketsHttpHandler { AllowAutoRedirect = false, UseProxy = false };
        using var http = new HttpClient(handler) { Timeout = Timeout.InfiniteTimeSpan, BaseAddress = new Uri(connection.Endpoint) };
        try
        {
            string? token;
            try { token = await HomeAssistantCredentials.Token(connection, request.Node, http, timeout.Token); }
            catch (Exception ex) when (ex is InvalidDataException or FileNotFoundException or DirectoryNotFoundException or UnauthorizedAccessException or JsonException)
            { return AuthorizationRequired(request.Node, "household-credential-unavailable"); }
            if (string.IsNullOrWhiteSpace(token) || token.Length > 8192 || token.Any(char.IsControl))
                return AuthorizationRequired(request.Node, "household-credential-unavailable");
            if (request.Capability == HomeAssistantReads.State)
            {
                var args = Wire.Parse<ReadHomeEntityArguments>(request.Arguments.GetRawText());
                var state = await State(http, token, args.EntityId, timeout.Token);
                return Result(new { status = StateStatus(state), source = "home-assistant-api", node = request.Node,
                    entityId = args.EntityId, value = Text(state, "state"), unit = Unit(state),
                    retrievedAt = DateTimeOffset.UtcNow, lastChanged = Timestamp(state, "last_changed"),
                    lastUpdated = Timestamp(state, "last_updated"), lastReported = Timestamp(state, "last_reported"),
                    measurementObservedAt = (DateTimeOffset?)null,
                    timeSemantics = "Home Assistant state timestamps; physical measurement time is not established" });
            }
            return await Find(http, token, connection, request, timeout.Token);
        }
        catch (OperationCanceledException) when (!cancellation.IsCancellationRequested)
        { return Result(new { status = "unavailable", reason = "household-source-timeout", node = request.Node }); }
        catch (HttpRequestException ex) when (ex.StatusCode is System.Net.HttpStatusCode.Unauthorized or System.Net.HttpStatusCode.Forbidden)
        { return AuthorizationRequired(request.Node, "household-authorization-required"); }
        catch (HomeAssistantAuthorizationException)
        { return AuthorizationRequired(request.Node, "household-authorization-required"); }
        catch (Exception ex) when (ex is HttpRequestException or WebSocketException or JsonException or InvalidDataException or IOException or InvalidOperationException or UnauthorizedAccessException)
        {
            // Do not return endpoint, source error bodies, token or exception text to an agent.
            return Result(new { status = "unavailable", reason = "household-source-unavailable", node = request.Node });
        }
    }

    private static JsonElement AuthorizationRequired(string node, string reason) => Result(new {
        status = "unavailable", reason, node, authorization = "required", providerAuthorizationEstablished = false,
        operatorAction = "Open Connections in Herd and authorize Home Assistant. Tool permission alone does not establish provider authorization." });

    private sealed class HomeAssistantAuthorizationException : Exception { }

    private static async Task<JsonElement> Find(HttpClient http, string token, HomeAssistantConnection connection,
        CapabilityRequest request, CancellationToken cancellation)
    {
        var args = Wire.Parse<FindHomeSensorsArguments>(request.Arguments.GetRawText());
        var registries = await Registries(http, connection.Endpoint, token, cancellation);
        var entities = Registry(registries[0], "entity_id");
        var devices = Registry(registries[1], "id");
        var areas = Registry(registries[2], "area_id");
        List<(string EntityId, JsonElement Entity, string? DeviceId, JsonElement? Device, string? AreaId, string? AreaName, string AreaSource)> permitted = [];
        bool incomplete = false;
        foreach (var id in connection.EntityIds)
        {
            if (!entities.TryGetValue(id, out var entry)) { incomplete = true; continue; }
            if (Text(entry, "disabled_by") is not null) continue;
            var deviceId = Text(entry, "device_id");
            JsonElement? device = deviceId is not null && devices.TryGetValue(deviceId, out var found) ? found : null;
            if (deviceId is not null && device is null) { incomplete = true; continue; }
            var entityArea = Text(entry, "area_id");
            var deviceArea = device is { } parent ? Text(parent, "area_id") : null;
            var areaId = entityArea ?? deviceArea;
            var areaName = areaId is not null && areas.TryGetValue(areaId, out var area) ? Text(area, "name") : null;
            if (areaId is not null && areaName is null) incomplete = true;
            permitted.Add((id, entry, deviceId, device, areaId, areaName, entityArea is not null ? "entity" : deviceArea is not null ? "device" : "unassigned"));
        }
        var matching = permitted.Where(x => x.AreaName is not null && SameRoom(x.AreaName, args.Room)).ToArray();
        var roomIds = matching.Select(x => x.AreaId).Distinct(StringComparer.Ordinal).ToArray();
        if (roomIds.Length > 1)
            return Result(new { status = "ambiguous", reason = "area-name-not-unique", source = "home-assistant-api", node = request.Node,
                retrievedAt = DateTimeOffset.UtcNow, areas = matching.Select(x => new { areaId = x.AreaId, name = x.AreaName }).Distinct().Take(MaximumMatches),
                truncated = roomIds.Length > MaximumMatches });

        List<object> matches = [];
        foreach (var item in matching)
        {
            string? measurement = null;
            if (args.Measurement != "any")
            {
                // Classification comes from HA state metadata, never a brand or guessed ID suffix.
                var state = await State(http, token, item.EntityId, cancellation);
                measurement = Attribute(state, "device_class");
                if (measurement is null) { incomplete = true; continue; }
                if (measurement != args.Measurement) continue;
            }
            var deviceName = item.Device is { } device ? Text(device, "name_by_user") ?? Text(device, "name") : null;
            var name = Text(item.Entity, "name") ?? deviceName ?? Text(item.Entity, "original_name") ?? item.EntityId;
            matches.Add(new { entityId = item.EntityId, name, deviceId = item.DeviceId, deviceName,
                areaId = item.AreaId, area = item.AreaName, areaSource = item.AreaSource, measurement });
        }
        return Result(new { status = incomplete ? "partial" : matches.Count == 0 ? "not-found" : matches.Count > 1 ? "ambiguous" : "matched",
            source = "home-assistant-api", node = request.Node, retrievedAt = DateTimeOffset.UtcNow,
            room = args.Room, measurement = args.Measurement, matches = matches.Take(MaximumMatches),
            truncated = matches.Count > MaximumMatches, incomplete,
            unassigned = permitted.Count(x => x.AreaId is null) });
    }

    private static bool SameRoom(string left, string right) => string.Equals(
        left.Trim().Normalize(NormalizationForm.FormKC), right.Trim().Normalize(NormalizationForm.FormKC), StringComparison.OrdinalIgnoreCase);

    private static async Task<JsonElement> State(HttpClient http, string token, string entityId, CancellationToken cancellation)
    {
        using var message = new HttpRequestMessage(HttpMethod.Get, "api/states/" + Uri.EscapeDataString(entityId));
        message.Headers.Authorization = new AuthenticationHeaderValue("Bearer", token);
        using var response = await http.SendAsync(message, HttpCompletionOption.ResponseHeadersRead, cancellation);
        response.EnsureSuccessStatusCode();
        if (response.Content.Headers.ContentLength > MaximumResponseBytes) throw new InvalidDataException("Oversized source response.");
        await using var stream = await response.Content.ReadAsStreamAsync(cancellation);
        using var memory = new MemoryStream(); byte[] buffer = new byte[8192];
        while (true)
        {
            var length = await stream.ReadAsync(buffer, cancellation); if (length == 0) break;
            if (memory.Length + length > MaximumResponseBytes) throw new InvalidDataException("Oversized source response.");
            memory.Write(buffer, 0, length);
        }
        var state = Wire.Parse<JsonElement>(Encoding.UTF8.GetString(memory.ToArray()));
        if (Text(state, "entity_id") != entityId || Text(state, "state") is null ||
            !state.TryGetProperty("attributes", out var attributes) || attributes.ValueKind != JsonValueKind.Object)
            throw new InvalidDataException("Invalid source entity state.");
        return state;
    }

    private static string StateStatus(JsonElement state) => Text(state, "state") switch
    { "unknown" => "unknown", "unavailable" => "unavailable", _ => "available" };
    private static string? Unit(JsonElement state) => Attribute(state, "unit_of_measurement");
    private static string? Attribute(JsonElement state, string property) => state.TryGetProperty("attributes", out var attributes)
        ? Text(attributes, property) : null;
    private static DateTimeOffset? Timestamp(JsonElement state, string property)
    {
        var value = Text(state, property);
        if (value is null) return null;
        if (!DateTimeOffset.TryParse(value, System.Globalization.CultureInfo.InvariantCulture,
            System.Globalization.DateTimeStyles.None, out var timestamp)) throw new InvalidDataException("Invalid source timestamp.");
        return timestamp;
    }

    private static string? Text(JsonElement element, string property)
    {
        if (element.ValueKind != JsonValueKind.Object) throw new InvalidDataException("Invalid source object.");
        if (!element.TryGetProperty(property, out var value) || value.ValueKind == JsonValueKind.Null) return null;
        if (value.ValueKind != JsonValueKind.String || value.GetString() is not { Length: <= 256 } text)
            throw new InvalidDataException("Invalid or oversized source text.");
        return text;
    }

    private static Dictionary<string, JsonElement> Registry(JsonElement result, string identity)
    {
        if (result.ValueKind != JsonValueKind.Array || result.GetArrayLength() > MaximumRegistryEntries)
            throw new InvalidDataException("Invalid or oversized source registry.");
        Dictionary<string, JsonElement> map = new(StringComparer.Ordinal);
        foreach (var item in result.EnumerateArray())
        {
            var id = Text(item, identity) ?? throw new InvalidDataException("Missing source identity.");
            if (!map.TryAdd(id, item)) throw new InvalidDataException("Duplicate source identity.");
        }
        return map;
    }

    private static async Task<JsonElement[]> Registries(HttpClient http, string endpoint, string token, CancellationToken cancellation)
    {
        var address = new UriBuilder(endpoint) { Scheme = new Uri(endpoint).Scheme == "https" ? "wss" : "ws", Path = "/api/websocket" }.Uri;
        using var socket = new ClientWebSocket();
        // The shared no-redirect/no-proxy handler also governs the WebSocket handshake.
        await socket.ConnectAsync(address, http, cancellation);
        var hello = await Receive(socket, cancellation);
        if (Text(hello, "type") != "auth_required") throw new InvalidDataException("Invalid source handshake.");
        await Send(socket, new { type = "auth", access_token = token }, cancellation);
        var authentication = Text(await Receive(socket, cancellation), "type");
        if (authentication == "auth_invalid") throw new HomeAssistantAuthorizationException();
        if (authentication != "auth_ok") throw new InvalidDataException("Source authentication failed.");
        List<JsonElement> results = [];
        foreach (var command in new[] { "config/entity_registry/list", "config/device_registry/list", "config/area_registry/list" })
        {
            var id = results.Count + 1;
            await Send(socket, new { id, type = command }, cancellation);
            var response = await Receive(socket, cancellation);
            if (Text(response, "type") != "result" || !response.TryGetProperty("id", out var responseId) ||
                responseId.ValueKind != JsonValueKind.Number || !responseId.TryGetInt32(out var number) || number != id ||
                !response.TryGetProperty("success", out var success) || success.ValueKind != JsonValueKind.True ||
                !response.TryGetProperty("result", out var result))
                throw new InvalidDataException("Source registry read failed.");
            results.Add(result.Clone());
        }
        return results.ToArray();
    }

    private static async Task Send(ClientWebSocket socket, object data, CancellationToken cancellation) =>
        await socket.SendAsync(JsonSerializer.SerializeToUtf8Bytes(data, Wire.Json).AsMemory(), WebSocketMessageType.Text, true, cancellation);

    private static async Task<JsonElement> Receive(ClientWebSocket socket, CancellationToken cancellation)
    {
        using var memory = new MemoryStream(); byte[] buffer = new byte[8192];
        while (true)
        {
            var part = await socket.ReceiveAsync(buffer.AsMemory(), cancellation);
            if (part.MessageType != WebSocketMessageType.Text || memory.Length + part.Count > MaximumResponseBytes)
                throw new InvalidDataException("Invalid or oversized source message.");
            memory.Write(buffer, 0, part.Count);
            if (part.EndOfMessage) break;
        }
        return Wire.Parse<JsonElement>(Encoding.UTF8.GetString(memory.ToArray()));
    }

    private static JsonElement Result(object data) => JsonSerializer.SerializeToElement(data, Wire.Json);
}
