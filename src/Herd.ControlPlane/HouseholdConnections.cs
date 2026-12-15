using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using Herd.Contracts;
using Herd.Core;

internal sealed class HouseholdConnections(RuntimeConfig config, StateStore store, string? operatorHost,
    Func<string, AgentDefinition?> definition)
{
    public const string CallbackPath = "/operator/connections/homeassistant/callback";
    private sealed record Pending(string Node, string Browser, DateTimeOffset ExpiresAt);
    private sealed record Probe(string Source, string Node, string Status, string Code, DateTimeOffset At);
    private readonly Dictionary<string, Pending> pending = [];
    private readonly object gate = new();
    private Probe[] probes = store.Read("household-connection-probes.json", Array.Empty<Probe>());
    private const string Cookie = "herd_ha_authorization";
    private string ClientId => "http://" + operatorHost + ":17640/";

    public void Map(WebApplication app)
    {
        app.MapGet("/operator/connections", () => Results.Json(Cards(), Wire.Json));
        app.MapPost("/operator/connections/homeassistant/{node}/authorize", (string node, HttpContext c) =>
        {
            try { return Start(node, c); }
            catch (Exception ex) when (ex is IOException or InvalidOperationException or UnauthorizedAccessException)
            { return Results.Json(new { code = "homeassistant-authorization-storage-unavailable" }, statusCode: 409); }
        });
        app.MapGet(CallbackPath, (Delegate)Complete);
        app.MapPost("/operator/connections/homeassistant/{node}/verify", async (string node, HttpContext c) =>
        {
            if (config.HomeAssistant?.ContainsKey(node) != true) return Results.NotFound();
            var result = await VerifyHome(node, c.RequestAborted);
            return Results.Json(new { result.Status, result.Code, result.At }, Wire.Json);
        });
        app.MapPost("/operator/connections/homeassistant/{node}/revoke", RevokeHome);
        app.MapPost("/operator/connections/domusmind/verify", async (HttpContext c) =>
        {
            var connection = config.DomusMindAgenda?.GetValueOrDefault("shepherd");
            var principal = config.Principals.SingleOrDefault(p => p.Name == "shepherd");
            if (connection is null || principal is null) return Results.Json(new { code = "domusmind-not-configured" }, statusCode: 409);
            if (definition("shepherd") is not { } specialist || !specialist.RequestedCapabilities.Contains(DomusMindReads.Children) ||
                !specialist.Nodes.Contains(connection.Node)) return Results.Json(new { code = "shepherd-directory-permission-required" }, statusCode: 409);
            Probe result;
            try
            {
                using var lifetime = CancellationTokenSource.CreateLinkedTokenSource(c.RequestAborted);
                lifetime.CancelAfter(TimeSpan.FromSeconds(20));
                var request = new CapabilityRequest(Guid.NewGuid().ToString("N"), DomusMindReads.Children, connection.Node,
                    DomusMindReads.Resource, JsonSerializer.SerializeToElement(new { }), "operator-connection-verify",
                    "verify-" + Guid.NewGuid().ToString("N"), DateTimeOffset.UtcNow.AddSeconds(20), []);
                var data = await new DomusMindAgendaAdapter(config).Invoke(principal, request, lifetime.Token);
                result = Record("domusmind", connection.Node, data.GetProperty("status").GetString() == "ok" ? "verified" : "unavailable", "selected-child-directory-verified");
            }
            catch (DomusMindReadException error) { result = Record("domusmind", connection.Node, "unavailable", error.Code); }
            catch (Exception ex) when (ex is IOException or HttpRequestException or JsonException or InvalidOperationException or OperationCanceledException or UnauthorizedAccessException)
            { result = Record("domusmind", connection.Node, "unavailable", "domusmind-verification-unavailable"); }
            return Results.Json(new { result.Status, result.Code, result.At }, Wire.Json);
        });
    }

    private object[] Cards()
    {
        List<object> cards = [];
        foreach (var (node, connection) in config.HomeAssistant ?? [])
        {
            bool present = connection.CredentialFile is { } file ? File.Exists(file) :
                !string.IsNullOrWhiteSpace(Environment.GetEnvironmentVariable(connection.TokenEnvironment!));
            Probe? probe; lock (gate) probe = probes.LastOrDefault(p => p.Source == "homeassistant" && p.Node == node);
            var path = "/operator/connections/homeassistant/" + Uri.EscapeDataString(node);
            bool canAuthorize = operatorHost is not null && connection.CredentialFile is not null && !present;
            cards.Add(new { name = "Home Assistant · " + node, source = "homeassistant", node,
                state = present ? "Credential present · verify source access" : "Authorization required",
                message = "Home Assistant grants the permissions of your signed-in account. Herd restricts this connection to " +
                    connection.EntityIds.Length + " configured sensors and independent read grants. No device actions. A saved credential alone does not establish current source readiness.",
                configured = true, credentialPresent = present, lastVerification = probe?.Status, lastVerificationCode = probe?.Code,
                lastVerifiedAt = probe?.Status == "verified" ? (DateTimeOffset?)probe.At : null,
                authorizePath = canAuthorize ? path + "/authorize" : null,
                verifyPath = present ? path + "/verify" : null,
                revokePath = present && connection.CredentialFile is not null ? path + "/revoke" : null });
        }
        if (cards.Count == 0) cards.Add(new { name = "Home Assistant", source = "homeassistant", state = "Setup required",
            message = "An operator must configure the fixed source root, permitted sensor set and private OAuth credential destination. No connection is active.", configured = false, credentialPresent = false });
        var domus = config.DomusMindAgenda?.GetValueOrDefault("shepherd");
        Probe? dmProbe; lock (gate) dmProbe = probes.LastOrDefault(p => p.Source == "domusmind");
        cards.Add(new { name = "DomusMind", source = "domusmind",
            state = domus is null ? "Setup and adult authorization required" : File.Exists(domus.CredentialFile) ? "Credential present · verify source access" : "Adult authorization required",
            message = "The private HTTPS setup, adult consent, selected children and official household timezone must be verified. HouseholdWrites remains disabled. Source verification checks the selected-child directory, not an actual agenda answer.",
            configured = domus is not null, credentialPresent = domus is not null && File.Exists(domus.CredentialFile),
            lastVerification = dmProbe?.Status, lastVerificationCode = dmProbe?.Code,
            lastVerifiedAt = dmProbe?.Status == "verified" ? (DateTimeOffset?)dmProbe.At : null,
            verifyPath = domus is not null && File.Exists(domus.CredentialFile) ? "/operator/connections/domusmind/verify" : null });
        return cards.ToArray();
    }

    private IResult Start(string node, HttpContext context)
    {
        if (operatorHost is null || config.HomeAssistant?.TryGetValue(node, out var c) != true || c is null || c.CredentialFile is null)
            return Results.Json(new { code = "homeassistant-oauth-not-configured" }, statusCode: 409);
        Private(c.CredentialFile, requireFile: false);
        if (File.Exists(c.CredentialFile)) return Results.Json(new { code = "revoke-existing-connection-before-authorizing" }, statusCode: 409);
        string state = Nonce(), browser = Nonce();
        lock (gate)
        {
            foreach (var key in pending.Where(p => p.Value.ExpiresAt <= DateTimeOffset.UtcNow).Select(p => p.Key).ToArray()) pending.Remove(key);
            if (pending.Count >= 8) return Results.Json(new { code = "authorization-capacity" }, statusCode: 429);
            pending.Add(state, new(node, browser, DateTimeOffset.UtcNow.AddMinutes(10)));
        }
        context.Response.Cookies.Append(Cookie, browser, new CookieOptions {
            HttpOnly = true, Secure = context.Request.IsHttps, SameSite = SameSiteMode.Lax, Path = CallbackPath,
            MaxAge = TimeSpan.FromMinutes(10), IsEssential = true });
        var query = new Dictionary<string, string> { ["client_id"] = ClientId, ["redirect_uri"] = ClientId.TrimEnd('/') + CallbackPath,
            ["response_type"] = "code", ["state"] = state };
        var url = c.Endpoint.TrimEnd('/') + "/auth/authorize?" + string.Join("&", query.Select(p => Uri.EscapeDataString(p.Key) + "=" + Uri.EscapeDataString(p.Value)));
        Record("homeassistant", node, "pending-authorization", "browser-login-required");
        return Results.Json(new { url, expiresInSeconds = 600 });
    }

    private async Task<IResult> Complete(HttpContext context)
    {
        context.Response.Headers["Referrer-Policy"] = "no-referrer";
        if (context.Request.Query["state"].Count != 1 || context.Request.Query["code"].Count != 1 ||
            context.Request.Query["state"].ToString() is not { Length: > 0 and <= 128 } state ||
            context.Request.Query["code"].ToString() is not { Length: > 0 and <= 4096 } code)
            return Results.Json(new { code = "invalid-authorization-callback" }, statusCode: 400);
        Pending attempt;
        lock (gate)
        {
            if (!pending.TryGetValue(state, out attempt!) || attempt.ExpiresAt <= DateTimeOffset.UtcNow ||
                !context.Request.Cookies.TryGetValue(Cookie, out var browser) || !Equal(browser, attempt.Browser))
                return Results.Json(new { code = "authorization-state-or-browser-mismatch" }, statusCode: 400);
            pending.Remove(state); // A code is exchanged once, even if persistence or the source later fails.
        }
        context.Response.Cookies.Delete(Cookie, new CookieOptions { Path = CallbackPath });
        var c = config.HomeAssistant![attempt.Node];
        try
        {
            using var credentialLease = await HomeAssistantCredentialAccess.Lock(c.CredentialFile!, context.RequestAborted);
            Private(c.CredentialFile!, requireFile: false);
            if (File.Exists(c.CredentialFile)) throw new InvalidOperationException("Credential destination already exists.");
            var response = await Form(c.Endpoint, "auth/token", new() {
                ["grant_type"] = "authorization_code", ["client_id"] = ClientId, ["code"] = code }, context.RequestAborted);
            var access = Secret(response, "access_token"); var refresh = Secret(response, "refresh_token");
            if (!response.TryGetProperty("token_type", out var type) || type.ValueKind != JsonValueKind.String ||
                !string.Equals(type.GetString(), "Bearer", StringComparison.OrdinalIgnoreCase) ||
                !response.TryGetProperty("expires_in", out var life) || !life.TryGetInt32(out var seconds) || seconds is < 1 or > 86400)
                throw new InvalidDataException("Invalid token contract.");
            var now = DateTimeOffset.UtcNow;
            await Write(c.CredentialFile!, new { node = attempt.Node, endpoint = c.Endpoint, clientId = ClientId, c.EntityIds,
                expiresAt = now.AddDays(30), accessExpiresAt = now.AddSeconds(seconds), accessToken = access, refreshToken = refresh }, context.RequestAborted);
            Record("homeassistant", attempt.Node, "authorized-unverified", "credential-issued");
            // No source read is implied by login; the operator explicitly verifies or asks Shepherd next.
            return Results.Redirect("/operator/pack?authorization=homeassistant", permanent: false);
        }
        catch (Exception ex) when (ex is IOException or HttpRequestException or JsonException or InvalidOperationException or OperationCanceledException or UnauthorizedAccessException)
        {
            Record("homeassistant", attempt.Node, "authorization-uncertain", "authorization-did-not-finish");
            return Results.Json(new { code = "authorization-did-not-finish", message = "No successful source read is established. If Home Assistant created a session, revoke it in your profile before retrying." }, statusCode: 502);
        }
    }

    private async Task<Probe> VerifyHome(string node, CancellationToken ct)
    {
        var c = config.HomeAssistant![node];
        var p = config.Principals.SingleOrDefault(p => p.Kind == "agent" && p.Name == "shepherd");
        var a = definition("shepherd");
        if (p is null || a is null || !a.RequestedCapabilities.Contains(HomeAssistantReads.State) || !a.Nodes.Contains(node) ||
            !p.Grants.Any(g => g.Capability == HomeAssistantReads.State && g.Node == node && g.Resource == "entities" && !g.ApprovalRequired))
            return Record("homeassistant", node, "unavailable", "shepherd-read-permission-required");
        try
        {
            using var timeout = CancellationTokenSource.CreateLinkedTokenSource(ct); timeout.CancelAfter(TimeSpan.FromSeconds(12));
            var request = new CapabilityRequest(Guid.NewGuid().ToString("N"), HomeAssistantReads.State, node, "entities",
                JsonSerializer.SerializeToElement(new ReadHomeEntityArguments(c.EntityIds[0]), Wire.Json),
                "operator-connection-verify", "verify-" + Guid.NewGuid().ToString("N"), DateTimeOffset.UtcNow.AddSeconds(12), []);
            var result = await new HomeAssistantAdapter(config).Invoke(request, timeout.Token);
            var available = result.TryGetProperty("status", out var status) && status.GetString() == "available";
            if (c.CredentialFile is { } path)
            {
                using var credentialLease = await HomeAssistantCredentialAccess.Lock(path, timeout.Token);
                // A concurrent withdrawal must remain the newest connection fact.
                if (!File.Exists(path)) return Record("homeassistant", node, "unavailable", "credential-removed-during-verification");
                return Record("homeassistant", node, available ? "verified" : "unavailable", available ? "one-permitted-state-verified" : "source-state-unavailable");
            }
            return Record("homeassistant", node, available ? "verified" : "unavailable", available ? "one-permitted-state-verified" : "source-state-unavailable");
        }
        catch (Exception ex) when (ex is IOException or HttpRequestException or JsonException or InvalidOperationException or OperationCanceledException or UnauthorizedAccessException)
        { return Record("homeassistant", node, "unavailable", "source-verification-unavailable"); }
    }

    private async Task<IResult> RevokeHome(string node, HttpContext context)
    {
        if (config.HomeAssistant?.TryGetValue(node, out var c) != true || c is null || c.CredentialFile is null) return Results.NotFound();
        try
        {
            using var credentialLease = await HomeAssistantCredentialAccess.Lock(c.CredentialFile, context.RequestAborted);
            Private(c.CredentialFile, requireFile: true);
            var stored = Wire.Parse<JsonElement>(await File.ReadAllTextAsync(c.CredentialFile, context.RequestAborted));
            if (stored.GetProperty("node").GetString() != node || stored.GetProperty("endpoint").GetString() != c.Endpoint)
                throw new InvalidDataException("Credential binding mismatch.");
            await Form(c.Endpoint, "auth/revoke", new() { ["token"] = Secret(stored, "refreshToken") }, context.RequestAborted, allowEmpty: true);
            File.Delete(c.CredentialFile);
            Record("homeassistant", node, "revoked", "provider-acknowledged-and-local-credential-removed");
            return Results.Json(new { status = "revoked", providerAcknowledged = true, credentialRemoved = true,
                freshShepherdReadVerified = false });
        }
        catch (Exception ex) when (ex is IOException or HttpRequestException or JsonException or InvalidOperationException or OperationCanceledException or UnauthorizedAccessException)
        { return Results.Json(new { code = "revocation-unconfirmed-credential-retained" }, statusCode: 502); }
    }

    private Probe Record(string source, string node, string status, string code)
    {
        lock (gate)
        {
            var result = new Probe(source, node, status, code, DateTimeOffset.UtcNow);
            var next = probes.Append(result).TakeLast(256).ToArray();
            store.Write("household-connection-probes.json", next); probes = next; return result;
        }
    }
    private static string Nonce() => Convert.ToHexString(RandomNumberGenerator.GetBytes(32)).ToLowerInvariant();
    private static bool Equal(string left, string right) => left.Length == right.Length &&
        CryptographicOperations.FixedTimeEquals(Encoding.UTF8.GetBytes(left), Encoding.UTF8.GetBytes(right));
    private static string Secret(JsonElement data, string key)
    {
        if (!data.TryGetProperty(key, out var property) || property.ValueKind != JsonValueKind.String || property.GetString() is not { Length: > 0 and <= 8192 } value ||
            !value.All(c => char.IsAsciiLetterOrDigit(c) || c is '.' or '_' or '-' or '~')) throw new InvalidDataException("Invalid credential response.");
        return value;
    }
    private static void Private(string path, bool requireFile)
    {
        if (!OperatingSystem.IsLinux() || !Path.IsPathFullyQualified(path) || path.Split(Path.DirectorySeparatorChar).Any(p => p is "." or ".."))
            throw new InvalidDataException("Private Linux storage required.");
        var file = new FileInfo(path); var parent = file.Directory!;
        for (var directory = parent; directory is not null; directory = directory.Parent)
            if (directory.LinkTarget is not null || directory.Name == ".git" ||
                File.Exists(Path.Combine(directory.FullName, ".git")) || Directory.Exists(Path.Combine(directory.FullName, ".git")))
                throw new InvalidDataException("Unsafe private credential destination.");
        Directory.CreateDirectory(parent.FullName, UnixFileMode.UserRead | UnixFileMode.UserWrite | UnixFileMode.UserExecute);
        if ((File.GetUnixFileMode(parent.FullName) & (UnixFileMode)0x3f) != 0 || file.LinkTarget is not null ||
            requireFile && (!file.Exists || file.Length > 48000 || File.GetUnixFileMode(path) != (UnixFileMode.UserRead | UnixFileMode.UserWrite)))
            throw new InvalidDataException("Private credential permissions required.");
    }
    private static async Task Write(string path, object data, CancellationToken ct)
    {
        if (!OperatingSystem.IsLinux()) throw new InvalidDataException("Private Linux storage required.");
        var temporary = path + "." + Guid.NewGuid().ToString("N");
        try
        {
            await using (var file = new FileStream(temporary, new FileStreamOptions {
                Mode = FileMode.CreateNew, Access = FileAccess.Write, UnixCreateMode = UnixFileMode.UserRead | UnixFileMode.UserWrite }))
            {
                await JsonSerializer.SerializeAsync(file, data, Wire.Json, ct);
                await file.FlushAsync(ct);
            }
            File.Move(temporary, path, overwrite: false);
        }
        finally { File.Delete(temporary); }
    }
    private static async Task<JsonElement> Form(string endpoint, string path, Dictionary<string, string> fields, CancellationToken ct, bool allowEmpty = false)
    {
        using var http = new HttpClient(new SocketsHttpHandler { AllowAutoRedirect = false, UseProxy = false }) { Timeout = TimeSpan.FromSeconds(10) };
        using var request = new HttpRequestMessage(HttpMethod.Post, new Uri(new Uri(endpoint), path)) { Content = new FormUrlEncodedContent(fields) };
        using var response = await http.SendAsync(request, HttpCompletionOption.ResponseHeadersRead, ct);
        response.EnsureSuccessStatusCode();
        if (allowEmpty) return JsonSerializer.SerializeToElement(new { });
        await using var input = await response.Content.ReadAsStreamAsync(ct);
        using var memory = new MemoryStream(); var buffer = new byte[4096]; int size;
        while ((size = await input.ReadAsync(buffer, ct)) != 0)
        {
            if (memory.Length + size > 65536) throw new InvalidDataException("Oversized credential response.");
            memory.Write(buffer, 0, size);
        }
        return Wire.Parse<JsonElement>(Encoding.UTF8.GetString(memory.ToArray()));
    }
}
