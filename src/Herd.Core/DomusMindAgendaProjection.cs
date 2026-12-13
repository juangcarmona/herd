using System.Globalization;
using System.Text.Json;
using Herd.Contracts;

namespace Herd.Core;

internal sealed record AuthorizedChild(Guid MemberId, string Name);
internal sealed record ChildEvent(string Title, DateTimeOffset StartsAt, DateTimeOffset? EndsAt, bool AllDay, string Status);
internal sealed record ChildAgenda(Guid MemberId, string Name, ChildEvent[] Events);

internal static class DomusMindAgendaProjection
{
    internal static AuthorizedChild[] Members(JsonElement value, DomusMindAgendaConnection connection)
    {
        var list = value.GetProperty("members");
        if (list.ValueKind != JsonValueKind.Array || list.GetArrayLength() != connection.MemberIds.Length)
            throw new DomusMindReadException(Decision.Denied, "domusmind-member-scope-denied");
        var members = list.EnumerateArray().Select(m => {
            if (m.GetProperty("role").GetString() != "Child")
                throw new DomusMindReadException(Decision.Denied, "domusmind-member-scope-denied");
            return new AuthorizedChild(m.GetProperty("memberId").GetGuid(), Text(m, "name", 128));
        }).ToArray();
        if (!members.Select(m => m.MemberId).Order().SequenceEqual(connection.MemberIds.Order()))
            throw new DomusMindReadException(Decision.Denied, "domusmind-member-scope-denied");
        return members;
    }

    internal static JsonElement Agenda(JsonElement value, AuthorizedChild[] members, DateOnly day, TimeZoneInfo zone,
        DateTime start, DateTime end)
    {
        foreach (var key in new[] { "events", "listItems", "notes" })
            if (value.GetProperty(key).GetArrayLength() != 0)
                throw new DomusMindReadException(Decision.Denied, "domusmind-broad-agenda-rejected");
        var agendas = value.GetProperty("memberAgendas");
        if (agendas.GetArrayLength() != members.Length)
            throw new DomusMindReadException(Decision.Denied, "domusmind-member-scope-denied");
        List<ChildAgenda> output = [];
        HashSet<Guid> seen = [];
        var count = 0;
        foreach (var agenda in agendas.EnumerateArray())
        {
            var id = agenda.GetProperty("memberId").GetGuid();
            var child = members.SingleOrDefault(m => m.MemberId == id);
            if (child is null || !seen.Add(id) || Text(agenda, "memberName", 128) != child.Name)
                throw new DomusMindReadException(Decision.Denied, "domusmind-member-scope-denied");
            var events = agenda.GetProperty("events");
            count += events.GetArrayLength();
            if (count > 128) throw new InvalidDataException("DomusMind agenda event limit.");
            List<ChildEvent> selected = [];
            foreach (var item in events.EnumerateArray())
            {
                var begins = Instant(item.GetProperty("startsAtUtc"));
                var finishes = item.GetProperty("endsAtUtc").ValueKind == JsonValueKind.Null ? (DateTimeOffset?)null : Instant(item.GetProperty("endsAtUtc"));
                if (finishes < begins) throw new InvalidDataException("Invalid event interval.");
                var allDay = item.GetProperty("allDay").GetBoolean();
                // All-day dates are calendar labels; timed events use the household-local interval.
                var beginDate = DateOnly.FromDateTime(begins.UtcDateTime);
                var finishDate = DateOnly.FromDateTime(finishes?.UtcDateTime ?? begins.UtcDateTime);
                var inside = allDay ? beginDate <= day && (finishDate == beginDate ? beginDate == day : finishDate > day) :
                    begins < end && (finishes.HasValue ? finishes > start : begins >= start);
                if (inside) selected.Add(new(Text(item, "title", 256), allDay ? begins : TimeZoneInfo.ConvertTime(begins, zone),
                    finishes is null || allDay ? finishes : TimeZoneInfo.ConvertTime(finishes.Value, zone), allDay, Text(item, "status", 32)));
            }
            output.Add(new(id, child.Name, selected.OrderBy(e => e.StartsAt).ToArray()));
        }
        var result = JsonSerializer.SerializeToElement(new { status = output.All(a => a.Events.Length == 0) ? "empty" : "ok",
            source = "domusmind", coverage = "selected-authorized-children", date = day.ToString("yyyy-MM-dd", CultureInfo.InvariantCulture),
            timeZone = zone.Id, observedAt = DateTimeOffset.UtcNow, members = output }, Wire.Json);
        if (System.Text.Encoding.UTF8.GetByteCount(result.GetRawText()) > 32000) throw new InvalidDataException("DomusMind projected evidence limit.");
        return result;
    }

    private static string Text(JsonElement item, string key, int limit)
    {
        var text = item.GetProperty(key).GetString();
        if (string.IsNullOrWhiteSpace(text) || text.Length > limit || text.Any(char.IsControl)) throw new InvalidDataException("Invalid agenda text.");
        return text;
    }
    private static DateTimeOffset Instant(JsonElement element)
    {
        var text = element.GetString();
        if (text is null || !text.EndsWith('Z') || !DateTimeOffset.TryParse(text, CultureInfo.InvariantCulture, DateTimeStyles.RoundtripKind, out var value))
            throw new InvalidDataException("Explicit UTC event timestamp required.");
        return value;
    }
}
