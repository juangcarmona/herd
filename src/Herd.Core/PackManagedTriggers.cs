using System.Globalization;
using System.Text.Json;
using Herd.Contracts;

namespace Herd.Core;

public sealed partial class PackConversations
{
    private const string TriggerOwner = "trusted-pack-operator";
    private const string TriggerPolicy = "cricket-source-change-v1";

    private void ValidateRoutine(Data d, string threadId, CreatePackRoutine command)
    {
        Enabled(); Thread(d, threadId);
        if (config.Pack?.RoutinesEnabled != true) throw new PackException("routine-confirmation-required");
        Text(command.Name, 80); Text(command.Prompt, 4096);
        if (command.TimeZone != config.Pack.TimeZone || command.Days is not { Length: > 0 and <= 7 } ||
            command.Days.Any(day => day is < 0 or > 6) || command.Days.Distinct().Count() != command.Days.Length ||
            !TimeOnly.TryParseExact(command.LocalTime, "HH:mm", CultureInfo.InvariantCulture, DateTimeStyles.None, out _))
            throw new PackException("invalid-routine-schedule");
        var target = definition(command.Agent);
        if (target is null || !target.RequestedCapabilities.Any(RoutineReads.Contains) ||
            target.RequestedCapabilities.Any(capability => !RoutineReads.Contains(capability) && capability != QuestionCapability))
            throw new PackException("routine-read-only-specialist-required");
        if (command.OnSourceChange && (command.Agent != "cricket" ||
            !target.RequestedCapabilities.SequenceEqual([ConferenceSnapshot.Capability])))
            throw new PackException("invalid-managed-trigger-specialist");
    }

    public object PreviewRoutine(string threadId, CreatePackRoutine command)
    {
        lock (gate)
        {
            ValidateRoutine(data, threadId, command);
            if (!command.OnSourceChange) throw new PackException("invalid-managed-trigger-mode");
            var next = NextTriggerSlot(command.TimeZone, command.LocalTime, command.Days, DateTimeOffset.UtcNow);
            return new { owner = TriggerOwner, command.TimeZone, nextSlotUtc = next, startsPaused = true };
        }
    }

    private static DateTimeOffset NextTriggerSlot(string timeZone, string localTime, int[] days, DateTimeOffset now,
        string? lastSlot = null)
    {
        var zone = TimeZoneInfo.FindSystemTimeZoneById(timeZone);
        var day = DateOnly.FromDateTime(TimeZoneInfo.ConvertTime(now, zone).DateTime);
        if (DateOnly.TryParseExact(lastSlot, "yyyy-MM-dd", CultureInfo.InvariantCulture, DateTimeStyles.None, out var consumed) && consumed >= day)
            day = consumed.AddDays(1);
        var time = TimeOnly.ParseExact(localTime, "HH:mm", CultureInfo.InvariantCulture);
        return Enumerable.Range(0, 8).Select(day.AddDays)
            .Where(date => days.Contains((int)date.DayOfWeek)).Select(date => Slot(date, time, zone))
            .First(slot => slot > now);
    }

    private static object TriggerStatus(Data d, PackRoutine routine, DateTimeOffset now) => new
    {
        routineId = routine.Id, owner = TriggerOwner, routine.TimeZone,
        nextSlotUtc = routine.Paused ? (DateTimeOffset?)null : NextTriggerSlot(routine.TimeZone, routine.LocalTime, routine.Days, now, routine.LastSlot),
        lastDecision = d.TriggerDecisions.LastOrDefault(decision => decision.RoutineId == routine.Id)
    };

    public object RunOperatorRoutineNow(string threadId, string routineId, string requestKey)
    {
        lock (gate)
        {
            if (!data.Routines.Any(r => r.Id == routineId && r.ThreadId == threadId && r.OnSourceChange))
                return RunRoutineNow(threadId, routineId, requestKey);
            return Change(d =>
            {
                Enabled(); Key(requestKey);
                if (config.Pack?.RoutinesEnabled != true) throw new PackException("routines-disabled");
                var routine = d.Routines.Single(r => r.Id == routineId && r.ThreadId == threadId);
                var key = "trigger-now:" + routineId + ":" + requestKey;
                if (d.Requests.TryGetValue(key, out var previous))
                    return d.TriggerDecisions.SingleOrDefault(r => r.Id == previous) ?? throw new PackException("routine-receipt-expired");
                if (d.Requests.Keys.Count(k => k.StartsWith("trigger-now:", StringComparison.Ordinal)) >= 2048)
                    throw new PackException("routine-receipt-capacity");
                var receipt = DecideManagedRun(d, routine, "manual", DateTimeOffset.UtcNow);
                d.Requests[key] = receipt.Id;
                return receipt;
            });
        }
    }

    private (bool Allowed, string Revision) ManagedPolicy()
    {
        var descriptor = definition("cricket");
        var principal = config.Principals.SingleOrDefault(p => p.Kind == "agent" && p.Name == "cricket");
        var exactGrant = principal?.Grants.SingleOrDefault(g => g.Capability == ConferenceSnapshot.Capability &&
            g.Node == "bastion" && g.Resource == ConferenceSnapshot.Resource);
        var correctAgent = descriptor?.RequestedCapabilities.SequenceEqual([ConferenceSnapshot.Capability]) == true;
        var allowed = config.Pack?.RoutinesEnabled == true && correctAgent && principal is not null &&
            Permitted(principal, descriptor!, ConferenceSnapshot.Capability, ConferenceSnapshot.Resource);
        return (allowed, StateStore.Digest(JsonSerializer.Serialize(new
        {
            policy = TriggerPolicy, enabled = config.Pack?.RoutinesEnabled == true, uid = principal?.Uid,
            correctAgent, nodeRequested = descriptor?.Nodes.Contains("bastion") == true, exactGrant
        }, Wire.Json)));
    }

    private PackTriggerDecision DecideManagedRun(Data d, PackRoutine routine, string origin, DateTimeOffset now,
        string? slot = null, DateTimeOffset? scheduledAt = null)
    {
        var policy = ManagedPolicy();
        var decision = new PackTriggerDecision(Id(), routine.Id, routine.ThreadId, origin, slot, now, scheduledAt,
            TriggerOwner, TriggerOwner, slot is null ? null : routine.ScheduleApproval, slot is null ? null : routine.ScheduleApprovedAt,
            TriggerPolicy, policy.Revision,
            "allowed", "source-changed", "queued", "pack-queued");
        if (!policy.Allowed || slot is not null && routine.ScheduleApproval is null)
            decision = decision with { Decision = "denied", Reason = "source-or-schedule-not-authorized", WorkOutcome = "denied", DeliveryOutcome = "not-sent" };
        else if (d.Turns.Any(t => t.ThreadId == routine.ThreadId && Active(t)) || d.Turns.Count >= 2000 ||
            Thread(d, routine.ThreadId).Messages.Length >= 4000)
            decision = decision with { Decision = "skipped", Reason = "overlap-or-capacity", WorkOutcome = "skipped", DeliveryOutcome = "not-sent" };
        else
        {
            try
            {
                var file = config.ConferenceOpportunitiesFile ?? throw new InvalidDataException("Conference snapshot is not configured.");
                var revision = ConferenceSnapshot.Revision(file, now);
                if (revision.Length == 0 || revision == routine.LastVerifiedSource)
                    decision = decision with { Reason = revision.Length == 0 ? "no-eligible-opportunities" : "source-unchanged",
                        WorkOutcome = "no-news", DeliveryOutcome = "not-sent" };
                else
                {
                    var turn = RoutineTurn(d, routine, "trigger-" + decision.Id, now);
                    decision = decision with { SourceRevision = revision, TurnId = turn.Id };
                }
            }
            catch (Exception ex) when (ex is IOException or UnauthorizedAccessException or JsonException or InvalidDataException)
            {
                decision = decision with { Reason = "source-unavailable", WorkOutcome = "unavailable", DeliveryOutcome = "not-sent" };
            }
        }
        var failures = decision.WorkOutcome switch
        {
            "no-news" => 0,
            "unavailable" or "denied" => routine.Failures + 1,
            _ => routine.Failures
        };
        d.Routines[d.Routines.FindIndex(r => r.Id == routine.Id)] = routine with
        {
            LastSlot = slot ?? routine.LastSlot, LastTurnId = decision.TurnId ?? routine.LastTurnId,
            Failures = failures, Paused = routine.Paused || failures >= 3
        };
        d.TriggerDecisions.Add(decision);
        if (d.TriggerDecisions.Count > 2048)
            d.TriggerDecisions.RemoveAt(d.TriggerDecisions.FindIndex(r => r.WorkOutcome is not ("queued" or "running")));
        return decision;
    }

    private bool RejectRevokedManagedWork(Data d, PackTurn turn)
    {
        var index = d.TriggerDecisions.FindIndex(r => r.TurnId == turn.Id);
        if (index < 0) return false;
        var current = ManagedPolicy();
        if (current.Allowed) return false;
        var rejected = turn with { Status = "failed", Outcome = "unavailable", Code = "source-grant-revoked" };
        Replace(d, rejected);
        SettleRoutine(d, rejected);
        d.TriggerDecisions[index] = d.TriggerDecisions[index] with { WorkOutcome = "denied", DeliveryOutcome = "not-sent",
            RecheckedPolicyRevision = current.Revision };
        return true;
    }

    private static void RecordManagedClaim(Data d, PackTurn turn)
    {
        var index = d.TriggerDecisions.FindIndex(r => r.TurnId == turn.Id);
        if (index >= 0)
            d.TriggerDecisions[index] = d.TriggerDecisions[index] with { ExecutionId = turn.Ticket?.ExecutionId, WorkOutcome = "running" };
    }

    private static PackTriggerDecision? RecordManagedOutcome(Data d, PackTurn turn, string delivery)
    {
        var index = d.TriggerDecisions.FindIndex(r => r.TurnId == turn.Id);
        if (index < 0) return null;
        return d.TriggerDecisions[index] = d.TriggerDecisions[index] with
        {
            WorkOutcome = turn.Status == "completed" ? turn.Outcome ?? "unavailable" : turn.Status, DeliveryOutcome = delivery
        };
    }

    private static bool ManagedSourceChanged(Data d, PackTurn turn, CapabilityResult result)
    {
        var decision = d.TriggerDecisions.SingleOrDefault(r => r.TurnId == turn.Id);
        if (decision is null) return false;
        if (result.Data is not { ValueKind: JsonValueKind.Object } source) return true;
        try { return ConferenceSnapshot.Revision(source, DateTimeOffset.UtcNow) != decision.SourceRevision; }
        catch (InvalidDataException) { return true; }
    }
}
