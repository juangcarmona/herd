using System.Text.Json;
using System.Text.RegularExpressions;
using Herd.Contracts;

namespace Herd.Core;

public sealed record FindHomeSensorsArguments(string? Room, string Measurement);
public sealed record ReadHomeEntityArguments(string EntityId);

public static partial class HomeAssistantReads
{
    public const string Find = "homeassistant.sensors.find";
    public const string State = "homeassistant.state.read";
    public static bool Handles(string capability) => capability is Find or State;

    [GeneratedRegex("^sensor\\.[a-z0-9_]{1,120}\\z")]
    private static partial Regex EntityPattern();
    [GeneratedRegex("^[A-Z][A-Z0-9_]{0,63}\\z")]
    private static partial Regex EnvironmentPattern();
    public static bool IsEntity(string? value) => value is not null && EntityPattern().IsMatch(value);

    public static bool ValidArguments(CapabilityRequest request)
    {
        if (request.Resource != "entities") return false;
        try
        {
            if (request.Capability == Find)
            {
                var args = Wire.Parse<FindHomeSensorsArguments>(request.Arguments.GetRawText());
                return (args.Room is null || args.Room is { Length: > 0 and <= 128 } && !string.IsNullOrWhiteSpace(args.Room) &&
                    !args.Room.Any(char.IsControl)) && args.Measurement is "temperature" or "humidity" or "battery" or "any";
            }
            return IsEntity(Wire.Parse<ReadHomeEntityArguments>(request.Arguments.GetRawText()).EntityId);
        }
        catch (JsonException) { return false; }
    }

    public static bool PermittedEntity(RuntimeConfig? config, CapabilityRequest request) =>
        config?.HomeAssistant?.TryGetValue(request.Node, out var connection) == true &&
        connection.EntityIds.Contains(Wire.Parse<ReadHomeEntityArguments>(request.Arguments.GetRawText()).EntityId, StringComparer.Ordinal);

    public static void Validate(RuntimeConfig config)
    {
        if (config.HomeAssistant is null) return;
        if (config.HomeAssistant.Count > 16) throw new InvalidDataException("Too many household connections.");
        foreach (var (node, connection) in config.HomeAssistant)
        {
            if (!Configuration.IsId(node) || !config.Principals.Any(p => p.Nodes.Contains(node)) || connection is null ||
                !Uri.TryCreate(connection.Endpoint, UriKind.Absolute, out var endpoint) ||
                endpoint.Scheme is not ("http" or "https") || endpoint.UserInfo.Length != 0 ||
                endpoint.Query.Length != 0 || endpoint.Fragment.Length != 0 || endpoint.AbsolutePath != "/" ||
                (endpoint.Scheme == "http" && !PrivateOrLoopback(endpoint.Host)) ||
                (connection.CredentialFile is null
                    ? connection.TokenEnvironment is null || !EnvironmentPattern().IsMatch(connection.TokenEnvironment)
                    : connection.TokenEnvironment is not null || !Path.IsPathFullyQualified(connection.CredentialFile)) ||
                connection.EntityIds is not { Length: > 0 and <= 64 } || connection.EntityIds.Any(e => !IsEntity(e)) ||
                connection.EntityIds.Distinct(StringComparer.Ordinal).Count() != connection.EntityIds.Length)
                throw new InvalidDataException("Invalid household connection or entity scope.");
        }
    }

    private static bool PrivateOrLoopback(string host)
    {
        if (!System.Net.IPAddress.TryParse(host.Trim('[', ']'), out var ip)) return false;
        if (System.Net.IPAddress.IsLoopback(ip)) return true;
        var b = ip.GetAddressBytes();
        return b.Length == 4 && (b[0] == 10 || b[0] == 192 && b[1] == 168 || b[0] == 172 && b[1] is >= 16 and <= 31);
    }
}
