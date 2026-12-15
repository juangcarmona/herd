using System.Globalization;
using Herd.Contracts;

namespace Herd.Core;

public sealed partial class PackConversations
{
    private static readonly HashSet<string> RoutineReads = [
        "system.health.read", "system.resources.read", "services.status.read", "containers.status.read",
        "network.topology.read", "network.routes.read", "vpn.status.read", "homeassistant.entities.read", "climate.status.read",
        HomeAssistantReads.Find, HomeAssistantReads.State, DomusMindReads.Children, DomusMindReads.Agenda,
        "conferences.opportunities.read", "ai.news.read"];

    public PackRoutine CreateRoutine(string threadId, CreatePackRoutine command) => Change(d =>
    {
        Enabled(); Thread(d, threadId);
        if (config.Pack?.RoutinesEnabled != true || !command.Confirmed) throw new PackException("routine-confirmation-required");
        Text(command.Name, 80); Text(command.Prompt, 4096);
        if (command.TimeZone != config.Pack.TimeZone || command.Days is not { Length: > 0 and <= 7 } ||
            command.Days.Any(day => day is < 0 or > 6) || command.Days.Distinct().Count() != command.Days.Length ||
            !TimeOnly.TryParseExact(command.LocalTime, "HH:mm", CultureInfo.InvariantCulture, DateTimeStyles.None, out _))
            throw new PackException("invalid-routine-schedule");
        var target = definition(command.Agent);
        if (target is null || !target.RequestedCapabilities.Any(RoutineReads.Contains) ||
            target.RequestedCapabilities.Any(capability => !RoutineReads.Contains(capability) && capability != QuestionCapability))
            throw new PackException("routine-read-only-specialist-required");
        if (d.Routines.Count >= 64) throw new PackException("routine-capacity");
        var routine = new PackRoutine(Id(), threadId, command.Name, command.Prompt, command.Agent,
            command.TimeZone, command.LocalTime, command.Days, false, DateTimeOffset.UtcNow);
        routine = routine with { LastSlot = ElapsedSlot(routine, routine.Created) };
        d.Routines.Add(routine);
        Message(d, threadId, "status", command.Agent, "Confirmed read-only routine: " + command.Name + " at " + command.LocalTime + " (" + command.TimeZone + ").", null);
        return routine;
    });

    public PackRoutine SetRoutinePaused(string threadId, string routineId, bool paused) => Change(d =>
    {
        var index = d.Routines.FindIndex(r => r.Id == routineId && r.ThreadId == threadId);
        if (index < 0) throw new PackException("routine-not-found");
        var next = d.Routines[index] with { Paused = paused, Failures = paused ? d.Routines[index].Failures : 0,
            LastSlot = paused ? d.Routines[index].LastSlot : ElapsedSlot(d.Routines[index], DateTimeOffset.UtcNow) };
        d.Routines[index] = next;
        Message(d, threadId, "status", next.Agent, paused ? "Routine paused: " + next.Name : "Routine resumed: " + next.Name, null);
        return next;
    });

    public void DeleteRoutine(string threadId, string routineId) => Change(d =>
    {
        if (d.Turns.Any(t => t.RoutineId == routineId && Active(t))) throw new PackException("routine-busy");
        if (d.Routines.RemoveAll(r => r.Id == routineId && r.ThreadId == threadId) == 0) throw new PackException("routine-not-found");
        Message(d, threadId, "status", null, "Routine deleted. Its recorded conversation remains available.", null); return true;
    });

    public PackTurn RunRoutineNow(string threadId, string routineId, string requestKey) => Change(d =>
    {
        if (config.Pack?.RoutinesEnabled != true) throw new PackException("routines-disabled");
        Key(requestKey);
        var r = d.Routines.SingleOrDefault(r => r.Id == routineId && r.ThreadId == threadId) ?? throw new PackException("routine-not-found");
        var key = "routine-now:" + routineId + ":" + requestKey;
        if (d.Requests.TryGetValue(key, out var existing)) return Turn(d, existing);
        if (d.Turns.Any(t => t.ThreadId == threadId && Active(t))) throw new PackException("conversation-busy");
        var turn = RoutineTurn(d, r, key, DateTimeOffset.UtcNow);
        d.Requests[key] = turn.Id; return turn;
    });

    public int TickRoutines(DateTimeOffset now)
    {
        lock (gate) if (config.Pack?.RoutinesEnabled != true || !data.Routines.Any(r => !r.Paused)) return 0;
        return Change(d =>
    {
        if (config.Pack?.RoutinesEnabled != true) return 0;
        int started = 0;
        foreach (var r in d.Routines.Where(r => !r.Paused).ToArray())
        {
            var zone = TimeZoneInfo.FindSystemTimeZoneById(r.TimeZone);
            var local = TimeZoneInfo.ConvertTime(now, zone);
            var day = DateOnly.FromDateTime(local.DateTime);
            var slot = day.ToString("yyyy-MM-dd", CultureInfo.InvariantCulture);
            if (!r.Days.Contains((int)local.DayOfWeek) || r.LastSlot == slot ||
                now < Slot(day, TimeOnly.ParseExact(r.LocalTime, "HH:mm", CultureInfo.InvariantCulture), zone)) continue;
            if (d.Turns.Any(t => t.ThreadId == r.ThreadId && Active(t))) continue;
            if (d.Turns.Count >= 2000) break;
            var turn = RoutineTurn(d, r, "routine-" + r.Id + "-" + slot, now);
            d.Routines[d.Routines.FindIndex(x => x.Id == r.Id)] = r with { LastSlot = slot, LastTurnId = turn.Id };
            started++;
        }
        return started;
        });
    }

    public static DateTimeOffset Slot(DateOnly day, TimeOnly time, TimeZoneInfo zone)
    {
        var local = DateTime.SpecifyKind(day.ToDateTime(time), DateTimeKind.Unspecified);
        while (zone.IsInvalidTime(local)) local = local.AddMinutes(1);
        return zone.IsAmbiguousTime(local) ? new DateTimeOffset(local, zone.GetAmbiguousTimeOffsets(local).Max()).ToUniversalTime()
            : new DateTimeOffset(TimeZoneInfo.ConvertTimeToUtc(local, zone));
    }

    private static string? ElapsedSlot(PackRoutine routine, DateTimeOffset now)
    {
        var zone = TimeZoneInfo.FindSystemTimeZoneById(routine.TimeZone);
        var day = DateOnly.FromDateTime(TimeZoneInfo.ConvertTime(now, zone).DateTime);
        return now >= Slot(day, TimeOnly.ParseExact(routine.LocalTime, "HH:mm", CultureInfo.InvariantCulture), zone)
            ? day.ToString("yyyy-MM-dd", CultureInfo.InvariantCulture) : null;
    }

    public PackTurn ReportRoutine(Principal p, ReportPackRoutine command) => Change(d =>
    {
        var t = Owned(d, p, command.TurnId, command.ClaimId);
        if (!t.IsRoutine || t.Status != "running") throw new PackException("not-a-routine-turn");
        if (command.Outcome is not ("news" or "no-news" or "unavailable")) throw new PackException("invalid-routine-outcome");
        Text(command.Summary, 280);
        t = t with { Outcome = !t.HasRead || t.ReadUnavailable ? "unavailable" : command.Outcome, Summary = command.Summary };
        Replace(d, t); return t;
    });

    public bool BeforeTool(Principal p, CapabilityRequest request)
    {
        lock (gate)
        {
            var t = data.Turns.SingleOrDefault(t => t.Ticket?.ExecutionId == request.ExecutionId && t.Agent == p.Name);
            return t is null || t.Status == "running" && (!t.IsRoutine || RoutineReads.Contains(request.Capability));
        }
    }

    public void ToolCompleted(Principal p, CapabilityRequest request, CapabilityResult result)
    {
        lock (gate) if (!data.Turns.Any(t => t.Ticket?.ExecutionId == request.ExecutionId && t.Agent == p.Name && t.IsRoutine)) return;
        Change(d =>
    {
        var t = d.Turns.SingleOrDefault(t => t.Ticket?.ExecutionId == request.ExecutionId && t.Agent == p.Name);
        if (t is null || !t.IsRoutine) return false;
        bool unavailable = result.Status != Decision.Executed;
        if (result.Data is { ValueKind: System.Text.Json.JsonValueKind.Object } source && source.TryGetProperty("status", out var status))
            unavailable |= status.ValueKind != System.Text.Json.JsonValueKind.String || status.GetString() is "unavailable" or "unknown" or "partial" or "ambiguous" or "not-found" or "cached";
        Replace(d, t with { HasRead = true, ReadUnavailable = t.ReadUnavailable || unavailable });
        return true;
        });
    }

    private static PackTurn RoutineTurn(Data d, PackRoutine routine, string key, DateTimeOffset now)
    {
        if (d.Turns.Count >= 2000) throw new PackException("turn-capacity");
        var turn = new PackTurn(Id(), routine.ThreadId, routine.Agent, routine.Prompt, key, "queued", now,
            now.AddMinutes(30), IsRoutine: true, RoutineId: routine.Id);
        d.Turns.Add(turn); Message(d, routine.ThreadId, "routine", routine.Agent, routine.Name + ": " + routine.Prompt, turn.Id);
        return turn;
    }

    private static void SettleRoutine(Data d, PackTurn turn)
    {
        if (!turn.IsRoutine || turn.RoutineId is null) return;
        var index = d.Routines.FindIndex(r => r.Id == turn.RoutineId);
        if (index < 0) return;
        var routine = d.Routines[index];
        int failures = turn.Status == "completed" && turn.Outcome is "news" or "no-news" ? 0 : routine.Failures + 1;
        d.Routines[index] = routine with { LastTurnId = turn.Id, Failures = failures, Paused = routine.Paused || failures >= 3 };
        if (failures >= 3) Message(d, turn.ThreadId, "status", turn.Agent, "Routine paused after repeated unavailable or failed occurrences.", turn.Id);
    }
}
