using System.Net.Http.Headers;
using System.Text.Json;
using Herd.Contracts;

namespace Herd.Core;

public sealed record DomusMindTokens(string Principal, string Issuer, string Resource, string ClientId,
    Guid HouseholdId, Guid[] MemberIds, string IntegrationName, string AuthorizationId, string Scope,
    DateTimeOffset GrantExpiresAt, DateTimeOffset AccessExpiresAt, string AccessToken, string RefreshToken);

internal static class DomusMindCredentials
{
    internal static void CheckPrivate(string path)
    {
        if (!OperatingSystem.IsLinux()) throw new InvalidDataException("Linux private storage required.");
        var file = new FileInfo(path);
        var parent = file.Directory!;
        if (!file.Exists || file.Length > 48000 || file.LinkTarget is not null ||
            File.GetUnixFileMode(path) != (UnixFileMode.UserRead | UnixFileMode.UserWrite) ||
            (File.GetUnixFileMode(parent.FullName) & (UnixFileMode.GroupRead | UnixFileMode.GroupWrite | UnixFileMode.GroupExecute |
                UnixFileMode.OtherRead | UnixFileMode.OtherWrite | UnixFileMode.OtherExecute)) != 0)
            throw new DomusMindReadException(Decision.PreconditionFailed, "domusmind-private-credentials-required");
        for (var directory = parent; directory is not null; directory = directory.Parent)
            if (directory.LinkTarget is not null || directory.Name == ".git" || File.Exists(Path.Combine(directory.FullName, ".git")) ||
                Directory.Exists(Path.Combine(directory.FullName, ".git")))
                throw new DomusMindReadException(Decision.PreconditionFailed, "domusmind-private-credentials-required");
    }

    internal static DomusMindTokens Load(string principal, DomusMindAgendaConnection c)
    {
        CheckPrivate(c.CredentialFile);
        var t = Wire.Parse<DomusMindTokens>(File.ReadAllText(c.CredentialFile));
        if (t.Principal != principal || t.IntegrationName != principal || t.Issuer != c.Issuer || t.Resource != c.Resource ||
            t.ClientId != c.ClientId || t.HouseholdId != c.HouseholdId || t.MemberIds is null ||
            !t.MemberIds.Order().SequenceEqual(c.MemberIds.Order()) || string.IsNullOrWhiteSpace(t.AuthorizationId) ||
            !ValidScope(t.Scope) || !ValidSecret(t.AccessToken) || !ValidSecret(t.RefreshToken))
            throw new DomusMindReadException(Decision.Denied, "domusmind-credential-binding-denied");
        if (t.GrantExpiresAt <= DateTimeOffset.UtcNow)
            throw new DomusMindReadException(Decision.Denied, "domusmind-grant-expired");
        return t;
    }

    internal static bool ValidScope(string? scope)
    {
        var scopes = scope?.Split(' ', StringSplitOptions.RemoveEmptyEntries) ?? [];
        return scopes.Contains(DomusMindReads.Scope) && scopes.All(s => s is DomusMindReads.Scope or "offline_access");
    }
    internal static bool ValidSecret(string? value) => value is { Length: > 0 and <= 16000 } && !value.Any(char.IsControl);

    internal static async Task<DomusMindTokens> Refresh(DomusMindTokens t, DomusMindAgendaConnection c, CancellationToken ct)
    {
        if (!OperatingSystem.IsLinux()) throw new InvalidDataException("Linux private storage required.");
        using var http = new HttpClient(new SocketsHttpHandler { AllowAutoRedirect = false, UseProxy = false }) { Timeout = TimeSpan.FromSeconds(10) };
        using var message = new HttpRequestMessage(HttpMethod.Post, new Uri(new Uri(c.Issuer), "oauth/token"))
        {
            Content = new FormUrlEncodedContent(new Dictionary<string, string> {
                ["grant_type"] = "refresh_token", ["refresh_token"] = t.RefreshToken,
                ["client_id"] = c.ClientId, ["resource"] = c.Resource, ["scope"] = t.Scope })
        };
        using var response = await http.SendAsync(message, HttpCompletionOption.ResponseHeadersRead, ct);
        if (!response.IsSuccessStatusCode)
            throw new DomusMindReadException(Decision.Denied, "domusmind-refresh-rejected");
        var data = Wire.Parse<JsonElement>(await ReadBounded(response.Content, ct));
        var scope = data.TryGetProperty("scope", out var s) ? s.GetString() : t.Scope;
        var access = data.GetProperty("access_token").GetString();
        var refresh = data.GetProperty("refresh_token").GetString();
        var seconds = data.GetProperty("expires_in").GetInt32();
        if (data.GetProperty("token_type").GetString() != "Bearer" || !ValidScope(scope) ||
            !ValidSecret(access) || !ValidSecret(refresh) || seconds is < 1 or > 900)
            throw new DomusMindReadException(Decision.Denied, "domusmind-token-contract-rejected");
        var next = t with { Scope = scope!, AccessToken = access!, RefreshToken = refresh!, AccessExpiresAt = DateTimeOffset.UtcNow.AddSeconds(seconds) };
        var temp = c.CredentialFile + "." + Guid.NewGuid().ToString("N");
        try
        {
            await using (var stream = new FileStream(temp, new FileStreamOptions { Mode = FileMode.CreateNew, Access = FileAccess.Write,
                UnixCreateMode = UnixFileMode.UserRead | UnixFileMode.UserWrite }))
                await JsonSerializer.SerializeAsync(stream, next, Wire.Json, ct);
            File.Move(temp, c.CredentialFile, true);
        }
        finally { if (File.Exists(temp)) File.Delete(temp); }
        return next;
    }

    internal static async Task<string> ReadBounded(HttpContent content, CancellationToken ct)
    {
        if (content.Headers.ContentLength > 65536) throw new InvalidDataException("DomusMind response size limit.");
        await using var input = await content.ReadAsStreamAsync(ct);
        using var output = new MemoryStream();
        var buffer = new byte[4096];
        int n;
        while ((n = await input.ReadAsync(buffer, ct)) != 0)
        {
            if (output.Length + n > 65536) throw new InvalidDataException("DomusMind response size limit.");
            output.Write(buffer, 0, n);
        }
        return System.Text.Encoding.UTF8.GetString(output.ToArray());
    }
}
