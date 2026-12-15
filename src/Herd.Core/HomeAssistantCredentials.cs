using System.Text.Json;
using Herd.Contracts;

namespace Herd.Core;

internal sealed record HomeAssistantTokens(string Node, string Endpoint, string ClientId, string[] EntityIds,
    DateTimeOffset ExpiresAt, DateTimeOffset AccessExpiresAt, string AccessToken, string RefreshToken);

internal sealed class HomeAssistantAuthorizationException : Exception { }

// OAuth credentials stay on the gateway. Reload each invocation so removal and revocation fail closed.
internal static class HomeAssistantCredentials
{

    internal static async Task<string?> Token(HomeAssistantConnection c, string node, HttpClient http, CancellationToken ct)
    {
        if (c.CredentialFile is null) return Environment.GetEnvironmentVariable(c.TokenEnvironment!);
        if (!OperatingSystem.IsLinux()) throw new InvalidDataException("Private Linux storage required.");
        using var credentialLease = await HomeAssistantCredentialAccess.Lock(c.CredentialFile, ct);
        CheckPrivate(c.CredentialFile);
        var t = Wire.Parse<HomeAssistantTokens>(await File.ReadAllTextAsync(c.CredentialFile, ct));
        if (t.Node != node || t.Endpoint != c.Endpoint || t.EntityIds is null ||
            !t.EntityIds.Order(StringComparer.Ordinal).SequenceEqual(c.EntityIds.Order(StringComparer.Ordinal)) ||
            !Uri.TryCreate(t.ClientId, UriKind.Absolute, out var client) ||
            client.Scheme is not ("http" or "https") || client.UserInfo.Length != 0 ||
            client.Query.Length != 0 || client.Fragment.Length != 0 || client.AbsolutePath != "/" ||
            !Secret(t.AccessToken) || !Secret(t.RefreshToken) || t.ExpiresAt <= DateTimeOffset.UtcNow)
            throw new InvalidDataException("Invalid household credential binding.");
        if (t.AccessExpiresAt > DateTimeOffset.UtcNow.AddSeconds(60)) return t.AccessToken;
        using var request = new HttpRequestMessage(HttpMethod.Post, "auth/token") {
            Content = new FormUrlEncodedContent(new Dictionary<string, string> {
                ["grant_type"] = "refresh_token", ["client_id"] = t.ClientId, ["refresh_token"] = t.RefreshToken }) };
        using var response = await http.SendAsync(request, HttpCompletionOption.ResponseHeadersRead, ct);
        if (response.Content.Headers.ContentLength > 65536) throw new InvalidDataException("Oversized credential response.");
        await using var stream = await response.Content.ReadAsStreamAsync(ct);
        using var bytes = new MemoryStream();
        var buffer = new byte[4096]; int n;
        while ((n = await stream.ReadAsync(buffer, ct)) != 0)
        {
            if (bytes.Length + n > 65536) throw new InvalidDataException("Oversized credential response.");
            bytes.Write(buffer, 0, n);
        }
        if (response.StatusCode == System.Net.HttpStatusCode.BadRequest && InvalidGrant(bytes.ToArray()))
            throw new HomeAssistantAuthorizationException();
        response.EnsureSuccessStatusCode();
        var data = Wire.Parse<JsonElement>(System.Text.Encoding.UTF8.GetString(bytes.ToArray()));
        var access = data.TryGetProperty("access_token", out var a) && a.ValueKind == JsonValueKind.String ? a.GetString() : null;
        if (!Secret(access) || !data.TryGetProperty("token_type", out var type) || type.ValueKind != JsonValueKind.String ||
            !string.Equals(type.GetString(), "Bearer", StringComparison.OrdinalIgnoreCase) ||
            !data.TryGetProperty("expires_in", out var life) || !life.TryGetInt32(out var seconds) || seconds is < 1 or > 86400)
            throw new InvalidDataException("Invalid household credential response.");
        // HA keeps the original refresh token; this endpoint does not issue a replacement.
        var next = t with { AccessToken = access!, AccessExpiresAt = DateTimeOffset.UtcNow.AddSeconds(seconds) };
        CheckPrivate(c.CredentialFile);
        var temporary = c.CredentialFile + "." + Guid.NewGuid().ToString("N");
        try
        {
            await using (var output = new FileStream(temporary, new FileStreamOptions {
                Mode = FileMode.CreateNew, Access = FileAccess.Write, UnixCreateMode = UnixFileMode.UserRead | UnixFileMode.UserWrite }))
                await JsonSerializer.SerializeAsync(output, next, Wire.Json, ct);
            File.Move(temporary, c.CredentialFile, true);
        }
        finally { File.Delete(temporary); }
        return next.AccessToken;

    }

    private static bool InvalidGrant(byte[] body)
    {
        try
        {
            using var error = JsonDocument.Parse(body);
            return error.RootElement.ValueKind == JsonValueKind.Object &&
                error.RootElement.TryGetProperty("error", out var code) &&
                code.ValueKind == JsonValueKind.String && code.GetString() == "invalid_grant";
        }
        catch (JsonException) { return false; }
    }

    private static bool Secret(string? value) => value is { Length: > 0 and <= 8192 } &&
        value.All(c => char.IsAsciiLetterOrDigit(c) || c is '.' or '_' or '-' or '~');

    private static void CheckPrivate(string path)
    {
        if (!OperatingSystem.IsLinux()) throw new InvalidDataException("Private Linux storage required.");
        var file = new FileInfo(path);
        if (!file.Exists || file.Length > 48000 || file.LinkTarget is not null ||
            File.GetUnixFileMode(path) != (UnixFileMode.UserRead | UnixFileMode.UserWrite))
            throw new InvalidDataException("Private household credential required.");
        var parent = file.Directory!;
        if ((File.GetUnixFileMode(parent.FullName) & (UnixFileMode)0x3f) != 0)
            throw new InvalidDataException("Private household directory required.");
        for (var directory = parent; directory is not null; directory = directory.Parent)
            if (directory.LinkTarget is not null || directory.Name == ".git" ||
                File.Exists(Path.Combine(directory.FullName, ".git")) || Directory.Exists(Path.Combine(directory.FullName, ".git")))
                throw new InvalidDataException("Unsafe household credential location.");
    }
}
