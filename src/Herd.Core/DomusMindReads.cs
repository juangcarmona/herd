using System.Globalization;
using System.Text.Json;
using Herd.Contracts;

namespace Herd.Core;

public sealed record ReadChildrenAgendaArguments(string When);

public static class DomusMindReads
{
    public const string Children = "domusmind.children.resolve";
    public const string Agenda = "domusmind.agenda.read";
    public const string Resource = "children-agenda";
    public const string Scope = "mcp.agenda.read";
    public static bool Handles(string capability) => capability is Children or Agenda;

    public static bool ValidArguments(CapabilityRequest request)
    {
        if (request.Resource != Resource) return false;
        if (request.Capability == Children) return !request.Arguments.EnumerateObject().Any();
        try
        {
            var value = Wire.Parse<ReadChildrenAgendaArguments>(request.Arguments.GetRawText()).When;
            return value == "next-tuesday" || DateOnly.TryParseExact(value, "yyyy-MM-dd", CultureInfo.InvariantCulture, DateTimeStyles.None, out _);
        }
        catch (JsonException) { return false; }
    }

    public static void Validate(RuntimeConfig config)
    {
        if (config.DomusMindAgenda is null) return;
        if (config.DomusMindAgenda.Count > 8) throw new InvalidDataException("Too many DomusMind connections.");
        foreach (var (name, c) in config.DomusMindAgenda)
        {
            if (c is null || name != "shepherd" || !config.Principals.Any(p => p.Name == name && p.Kind == "agent" && p.Nodes.Contains(c.Node)) ||
                !Configuration.IsId(c.Node) || !Https(c.Issuer) || !Https(c.Resource) ||
                new Uri(c.Issuer).AbsolutePath != "/" || c.Resource != new Uri(new Uri(c.Issuer), "mcp").AbsoluteUri ||
                !Configuration.IsId(c.ClientId) || !Path.IsPathFullyQualified(c.CredentialFile) ||
                c.HouseholdId == Guid.Empty || c.MemberIds is not { Length: > 0 and <= 16 } ||
                c.MemberIds.Contains(Guid.Empty) || c.MemberIds.Distinct().Count() != c.MemberIds.Length ||
                (c.HouseholdTimeZone is null) != (c.TimeZoneAuthority is null) ||
                (c.TimeZoneAuthority is not null && (string.IsNullOrWhiteSpace(c.TimeZoneAuthority) || c.TimeZoneAuthority.Length > 256)))
                throw new InvalidDataException("Invalid DomusMind connection or selected-child scope.");
            if (c.HouseholdTimeZone is not null)
                try { _ = TimeZoneInfo.FindSystemTimeZoneById(c.HouseholdTimeZone); }
                catch (Exception e) when (e is TimeZoneNotFoundException or InvalidTimeZoneException)
                { throw new InvalidDataException("Invalid household time zone."); }
        }
    }

    public static bool Https(string value) => Uri.TryCreate(value, UriKind.Absolute, out var u) &&
        u.Scheme == "https" && u.UserInfo.Length == 0 && u.Query.Length == 0 && u.Fragment.Length == 0;

    public static (DateOnly Day, TimeZoneInfo Zone) ResolveDay(string when, DomusMindAgendaConnection c, DateTimeOffset now)
    {
        if (c.HouseholdTimeZone is null || c.TimeZoneAuthority is null)
            throw new DomusMindReadException(Decision.PreconditionFailed, "household-time-zone-not-established");
        var zone = TimeZoneInfo.FindSystemTimeZoneById(c.HouseholdTimeZone);
        var today = DateOnly.FromDateTime(TimeZoneInfo.ConvertTime(now, zone).DateTime);
        if (when != "next-tuesday") return (DateOnly.ParseExact(when, "yyyy-MM-dd", CultureInfo.InvariantCulture), zone);
        var days = ((int)DayOfWeek.Tuesday - (int)today.DayOfWeek + 7) % 7;
        return (today.AddDays(days == 0 ? 7 : days), zone);
    }
}

public sealed class DomusMindReadException(Decision decision, string code) : Exception(code)
{
    public Decision Decision { get; } = decision;
    public string Code { get; } = code;
}
