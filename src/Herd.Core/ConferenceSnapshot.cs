using System.Text;
using System.Text.Json;
using Herd.Contracts;

namespace Herd.Core;

internal static class ConferenceSnapshot
{
    internal const string Capability = "conferences.opportunities.read";
    internal const string Resource = "conferences";
    private const int FileLimit = 48_000;

    public static async Task<JsonElement> Read(string path, CancellationToken cancellation)
    {
        using var source = File.OpenRead(path);
        if (source.Length > FileLimit) throw new InvalidDataException("Conference snapshot size limit.");
        using var document = await JsonDocument.ParseAsync(source, cancellationToken: cancellation);
        return Validated(document.RootElement, DateTimeOffset.UtcNow).Clone();
    }

    public static string Revision(string path, DateTimeOffset now)
    {
        using var source = File.OpenRead(path);
        // Keep the preflight bounded even if a publisher writes without atomic replacement.
        var bytes = new byte[FileLimit + 1];
        var length = source.ReadAtLeast(bytes, bytes.Length, throwOnEndOfStream: false);
        if (length > FileLimit) throw new InvalidDataException("Conference snapshot size limit.");
        using var document = JsonDocument.Parse(bytes.AsMemory(0, length));
        return Revision(Validated(document.RootElement, now), now);
    }

    public static string Revision(JsonElement snapshot, DateTimeOffset now)
    {
        if (!snapshot.TryGetProperty("sources", out var sources) || sources.ValueKind != JsonValueKind.Array ||
            sources.GetArrayLength() is < 1 or > 64 ||
            !sources.EnumerateArray().Any(source => Status(source) == "read") ||
            sources.EnumerateArray().Any(source => Status(source) is not ("read" or "absent")) ||
            !snapshot.TryGetProperty("opportunities", out var opportunities) ||
            opportunities.ValueKind != JsonValueKind.Array || opportunities.GetArrayLength() > 6)
            throw new InvalidDataException("Conference evidence is incomplete.");
        var ids = new HashSet<string>(StringComparer.Ordinal);
        var rows = new List<(string Id, string Fingerprint)>();
        foreach (var row in opportunities.EnumerateArray())
        {
            if (row.ValueKind != JsonValueKind.Object || !UniqueFields(row) || !row.TryGetProperty("id", out var key) ||
                key.ValueKind != JsonValueKind.String || !Configuration.IsId(key.GetString()) || !ids.Add(key.GetString()!) ||
                !row.TryGetProperty("deadline", out var deadline) || deadline.ValueKind != JsonValueKind.String ||
                !deadline.TryGetDateTimeOffset(out var closing))
                throw new InvalidDataException("Invalid verified conference opportunity.");
            // A refreshed verification timestamp and list order do not make a new opportunity.
            if (closing > now) rows.Add((key.GetString()!, JsonSerializer.Serialize(row.EnumerateObject()
                .Where(field => field.Name != "verifiedAt").OrderBy(field => field.Name, StringComparer.Ordinal)
                .ToDictionary(field => field.Name, field => field.Value), Wire.Json)));
        }
        return rows.Count == 0 ? "" : StateStore.Digest(JsonSerializer.Serialize(rows.OrderBy(row => row.Id, StringComparer.Ordinal)
            .Select(row => row.Fingerprint), Wire.Json));
    }

    private static bool UniqueFields(JsonElement source)
    {
        var names = new HashSet<string>(StringComparer.Ordinal);
        return source.EnumerateObject().All(field => names.Add(field.Name));
    }

    private static string? Status(JsonElement source) =>
        source.ValueKind == JsonValueKind.Object && UniqueFields(source) && source.TryGetProperty("status", out var status) &&
        status.ValueKind == JsonValueKind.String ? status.GetString() : null;

    private static JsonElement Validated(JsonElement snapshot, DateTimeOffset now)
    {
        if (Encoding.UTF8.GetByteCount(JsonSerializer.Serialize(snapshot, Wire.Json)) > 36_000)
            throw new InvalidDataException("Conference evidence wire size limit.");
        if (snapshot.ValueKind != JsonValueKind.Object || !UniqueFields(snapshot) || !snapshot.TryGetProperty("observedAt", out var observed) ||
            observed.ValueKind != JsonValueKind.String || !observed.TryGetDateTimeOffset(out var timestamp) ||
            timestamp > now.AddMinutes(5) || timestamp < now.AddHours(-24))
            throw new InvalidDataException("Conference snapshot is stale or future-dated.");
        return snapshot;
    }
}
