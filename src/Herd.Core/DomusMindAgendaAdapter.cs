using System.Net;
using System.Net.Http.Headers;
using System.Text;
using System.Text.Json;
using Herd.Contracts;
using ModelContextProtocol;
using ModelContextProtocol.Client;
using ModelContextProtocol.Protocol;

namespace Herd.Core;

// Only Gateway supplies the peer-authenticated principal. The model never selects an integration identity.
public sealed class DomusMindAgendaAdapter(RuntimeConfig config)
{
    public async Task<JsonElement> Invoke(Principal principal, CapabilityRequest request, CancellationToken ct)
    {
        if (!OperatingSystem.IsLinux()) throw new InvalidDataException("Linux gateway required.");
        if (principal.Name != "shepherd" || principal.Kind != "agent" ||
            !principal.Grants.Any(g => g.Capability == request.Capability && g.Node == request.Node && g.Resource == DomusMindReads.Resource && !g.ApprovalRequired) ||
            config.DomusMindAgenda?.TryGetValue(principal.Name, out var c) != true || c is null || c.Node != request.Node)
            throw new DomusMindReadException(Decision.Denied, "domusmind-connection-scope-denied");
        if (!DomusMindReads.Handles(request.Capability) || !DomusMindReads.ValidArguments(request))
            throw new DomusMindReadException(Decision.InvalidRequest, "invalid-domusmind-arguments");
        (DateOnly Day, TimeZoneInfo Zone)? window = request.Capability == DomusMindReads.Agenda
            ? DomusMindReads.ResolveDay(Wire.Parse<ReadChildrenAgendaArguments>(request.Arguments.GetRawText()).When, c, DateTimeOffset.UtcNow) : null;
        // The private parent and exclusive lock serialize rotation across gateway processes. No token is cached in an agent.
        DomusMindCredentials.CheckPrivate(c.CredentialFile);
        await using var tokenLock = new FileStream(c.CredentialFile + ".lock", new FileStreamOptions {
            Mode = FileMode.OpenOrCreate, Access = FileAccess.ReadWrite, Share = FileShare.None,
            UnixCreateMode = UnixFileMode.UserRead | UnixFileMode.UserWrite });
        var tokens = DomusMindCredentials.Load(principal.Name, c);
        if (tokens.AccessExpiresAt <= DateTimeOffset.UtcNow.AddSeconds(30)) tokens = await DomusMindCredentials.Refresh(tokens, c, ct);
        using var http = new HttpClient(new FixedMcpHandler(new Uri(c.Resource), tokens.AccessToken)) { Timeout = TimeSpan.FromSeconds(15) };
        var transport = new HttpClientTransport(new HttpClientTransportOptions {
            Endpoint = new Uri(c.Resource), TransportMode = HttpTransportMode.StreamableHttp, EnableStandaloneGetStream = false
        }, http, ownsHttpClient: false);
        try
        {
            await using var client = await McpClient.CreateAsync(transport, new McpClientOptions {
                ClientInfo = new Implementation { Name = "herd-shepherd-connector", Version = "1.0" }, ProtocolVersion = "2026-07-28"
            }, cancellationToken: ct);
            var directory = await Call(client, "household_members_list", new(), ct);
            // Revalidate the household-owned authority on every read. A persisted
            // connector setting alone cannot certify the current household zone.
            if (!directory.TryGetProperty("householdTimeZone", out var sourceZone) ||
                !directory.TryGetProperty("timeZoneAuthority", out var authority) ||
                sourceZone.GetString() != c.HouseholdTimeZone ||
                authority.GetString() != "domusmind:household-settings" ||
                c.TimeZoneAuthority != "domusmind:household-settings" || c.HouseholdTimeZone is null)
                throw new DomusMindReadException(Decision.PreconditionFailed, "household-time-zone-authority-mismatch");
            var members = DomusMindAgendaProjection.Members(directory, c);
            if (window is null)
                return JsonSerializer.SerializeToElement(new { status = "ok", source = "domusmind", coverage = "selected-authorized-children",
                    observedAt = DateTimeOffset.UtcNow, members, householdTimeZoneEstablished = c.HouseholdTimeZone is not null }, Wire.Json);
            var (day, zone) = window.Value;
            var start = DomusMindDayBoundary.Start(day, zone);
            var end = DomusMindDayBoundary.Start(day.AddDays(1), zone);
            if (start >= end || DateOnly.FromDateTime(TimeZoneInfo.ConvertTimeFromUtc(start, zone)) != day)
                throw new DomusMindReadException(Decision.PreconditionFailed, "household-calendar-date-unavailable");
            var agenda = await Call(client, "agenda_get", new() {
                ["from"] = start.ToString("yyyy-MM-dd", System.Globalization.CultureInfo.InvariantCulture),
                ["to"] = end.AddTicks(-1).ToString("yyyy-MM-dd", System.Globalization.CultureInfo.InvariantCulture)
            }, ct);
            return DomusMindAgendaProjection.Agenda(agenda, members, day, zone, start, end);
        }
        catch (DomusMindReadException) { throw; }
        catch (Exception e) when (e is McpException or HttpRequestException or JsonException or InvalidOperationException)
        {
            for (Exception? cause = e; cause is not null; cause = cause.InnerException)
                if (cause is DomusMindReadException known) throw known;
            throw new DomusMindReadException(Decision.ExecutionFailed, "domusmind-source-unavailable");
        }
    }

    private static async Task<JsonElement> Call(McpClient client, string tool, Dictionary<string, object?> arguments, CancellationToken ct)
    {
        var result = await client.CallToolAsync(tool, arguments, cancellationToken: ct);
        if (result.IsError == true)
        {
            var denied = result.StructuredContent is JsonElement error && error.TryGetProperty("code", out var code) && code.GetString() == "ACCESS_DENIED";
            throw new DomusMindReadException(denied ? Decision.Denied : Decision.ExecutionFailed,
                denied ? "domusmind-access-denied" : "domusmind-source-error");
        }
        if (result.StructuredContent is not JsonElement content || content.ValueKind != JsonValueKind.Object)
            throw new InvalidDataException("DomusMind structured result required.");
        return content.Clone();
    }

    private sealed class FixedMcpHandler(Uri endpoint, string token) : DelegatingHandler(
        new SocketsHttpHandler { AllowAutoRedirect = false, UseProxy = false })
    {
        protected override async Task<HttpResponseMessage> SendAsync(HttpRequestMessage request, CancellationToken ct)
        {
            if (request.RequestUri != endpoint || (request.Method != HttpMethod.Post && request.Method != HttpMethod.Delete))
                throw new DomusMindReadException(Decision.Denied, "domusmind-transport-scope-denied");
            request.Headers.Authorization = new AuthenticationHeaderValue("Bearer", token);
            var response = await base.SendAsync(request, ct);
            try
            {
                if (response.StatusCode is HttpStatusCode.Unauthorized or HttpStatusCode.Forbidden)
                    throw new DomusMindReadException(Decision.Denied, "domusmind-access-denied");
                if (!response.IsSuccessStatusCode) throw new HttpRequestException("DomusMind transport rejected.");
                var media = response.Content.Headers.ContentType;
                var body = await DomusMindCredentials.ReadBounded(response.Content, ct);
                response.Content.Dispose();
                response.Content = new ByteArrayContent(Encoding.UTF8.GetBytes(body));
                response.Content.Headers.ContentType = media;
                return response;
            }
            catch { response.Dispose(); throw; }
        }
    }
}
