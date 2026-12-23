using System.Text.Json;
using Herd.Contracts;
using Herd.Core;

internal static class ManagedTriggerChecks
{
    internal static void Run(RuntimeConfig baseline, string directory, Action<bool, string> check)
    {
        using var store = new StateStore(directory);
        var path = Path.Combine(directory, "conferences.json");
        var cricket = new AgentDefinition("herd/v1", "cricket", "instructions.md", "local", ["bastion"],
            ["conferences.opportunities.read"], new());
        var principal = new Principal(62005, "cricket", "agent", [new("conferences.opportunities.read", "bastion", "conferences")],
            ["bastion"]);
        var config = baseline with { StateDirectory = directory, ConferenceOpportunitiesFile = path, Principals = [principal],
            Pack = new(true, "cricket", [], "Europe/Madrid", true) };
        var ledger = new ExecutionLedger(store);
        AgentDefinition? Definition(string name) => name == "cricket" ? cricket : null;
        var pack = new PackConversations(store, ledger, config, Definition);
        var thread = pack.Create(new("Owned Cricket check", "cricket-trigger-thread"));
        var routine = pack.CreateRoutine(thread.Id, new("Conference Watch", "Inspect verified calls for talks.", "cricket", "Europe/Madrid",
            "09:00", [0, 1, 2, 3, 4, 5, 6], true, OnSourceChange: true));
        check(routine.Paused, "Managed trigger started enabled");
        var zone = TimeZoneInfo.FindSystemTimeZoneById(routine.TimeZone);
        var localDay = DateOnly.FromDateTime(TimeZoneInfo.ConvertTime(DateTimeOffset.UtcNow, zone).Date).AddDays(3);
        var due = PackConversations.Slot(localDay, new TimeOnly(9, 0), zone);
        var closing = due.AddDays(9);
        JsonElement Snapshot(DateTimeOffset observed, bool reverse = false)
        {
            var cfp = new[] { new { id = "conference-a", deadline = closing, verifiedAt = observed, excerpt = "Owned source A." },
                new { id = "conference-b", deadline = closing, verifiedAt = observed, excerpt = "Owned source B." } };
            return JsonSerializer.SerializeToElement(new { observedAt = observed, sources = new[] { new { status = "read" } },
                opportunities = reverse ? cfp.Reverse().ToArray() : cfp });
        }
        PackTriggerDecision[] Decisions() => JsonSerializer.SerializeToElement(pack.Get(thread.Id), Wire.Json)
            .GetProperty("triggerDecisions").Deserialize<PackTriggerDecision[]>(Wire.Json)!;

        var first = Snapshot(due);
        File.WriteAllText(path, first.GetRawText());
        check(pack.TickRoutines(due) == 0 && Decisions().Length == 0, "Paused trigger inspected a source");
        var resumed = pack.SetRoutinePaused(thread.Id, routine.Id, false);
        check(pack.SetRoutinePaused(thread.Id, routine.Id, false).ScheduleApproval == resumed.ScheduleApproval,
            "Repeated resume changed schedule approval");
        check(pack.TickRoutines(due) == 1 && pack.TickRoutines(due) == 0 && Decisions().Length == 1,
            "Managed scheduler duplicated a slot or caught up missed dates");
        check(Decisions()[0].Slot == localDay.ToString("yyyy-MM-dd") && Decisions()[0].ScheduledAt == due,
            "Occurrence did not retain the household civil slot");

        var claimed = pack.Claim(principal, cricket)!;
        var ticket = claimed.Turn.Ticket!;
        var request = new CapabilityRequest(ticket.ExecutionId, "conferences.opportunities.read", "bastion", "conferences",
            JsonSerializer.SerializeToElement(new { }), "owned-cricket", "fixture-read", ticket.Deadline, []);
        check(!pack.BeforeTool(principal, request with { Capability = "ai.news.read" }) && pack.BeforeTool(principal, request),
            "Managed turn escaped the fixed conference read scope");
        pack.ToolCompleted(principal, request, new(Decision.Executed, "fixture-read", first));
        pack.ReportRoutine(principal, new(claimed.Turn.Id, claimed.Turn.ClaimId!, "news", "Two owned conferences."));
        pack.Complete(principal, new(claimed.Turn.Id, claimed.Turn.ClaimId!, "Two owned conferences."));
        ledger.Close(ticket.ExecutionId, principal.Name);
        check(Decisions()[0] is { WorkOutcome: "news", DeliveryOutcome: "pack-result" } completed &&
            completed.ExecutionId == ticket.ExecutionId, "Managed outcome lost the source execution correlation");
        var later = PackConversations.Slot(localDay.AddDays(1), new TimeOnly(9, 0), zone);
        File.WriteAllText(path, Snapshot(later, reverse: true).GetRawText());
        check(pack.TickRoutines(later) == 0 &&
            Decisions()[^1] is { Reason: "source-unchanged", WorkOutcome: "no-news", DeliveryOutcome: "not-sent" },
            "Refreshed or reordered evidence dispatched a second model turn");
        check(pack.TickRoutines(due) == 0 && Decisions().Length == 2, "Older civil date replayed a completed slot");

        var queued = pack.Send(thread.Id, new("Wait on this manual work", "occupy-conversation"));
        var overlap = PackConversations.Slot(localDay.AddDays(2), new TimeOnly(9, 0), zone);
        check(pack.TickRoutines(overlap) == 0 && Decisions()[^1].Reason == "overlap-or-capacity", "A managed slot overlapped");
        pack.Cancel(thread.Id, queued.Id);
        check(pack.TickRoutines(overlap) == 0 && Decisions().Length == 3, "Overlap slot was reclaimed");

        var changed = JsonSerializer.SerializeToElement(new { observedAt = DateTimeOffset.UtcNow,
            sources = new[] { new { status = "read" } }, opportunities = new[] { new { id = "conference-new",
                deadline = closing, excerpt = "New owned source." } } });
        File.WriteAllText(path, changed.GetRawText());
        var pending = (PackTriggerDecision)pack.RunOperatorRoutineNow(thread.Id, routine.Id, "changed-source");
        var changedWork = pack.Claim(principal, cricket)!.Turn;
        var inspected = pack.ToolCompleted(principal, request with { ExecutionId = changedWork.Ticket!.ExecutionId },
            new(Decision.Executed, "fixture-read", first));
        check(inspected is { Status: Decision.VerificationFailed, Data: null }, "Worker received a different source revision");
        pack.ReportRoutine(principal, new(changedWork.Id, changedWork.ClaimId!, "news", "Unverified result."));
        var failed = pack.Complete(principal, new(changedWork.Id, changedWork.ClaimId!, "Unverified result."));
        check(failed is { Outcome: "unavailable", Summary: null } && failed.Answer != "Unverified result." &&
            Decisions().Single(decision => decision.Id == pending.Id).WorkOutcome == "unavailable", "Pack retained unverified news");
        ledger.Close(changedWork.Ticket.ExecutionId, principal.Name);

        var revoked = principal with { Grants = [new("conferences.opportunities.read", "bastion", "conferences", ApprovalRequired: true)] };
        pack = new PackConversations(store, new ExecutionLedger(store), config with { Principals = [revoked] }, Definition);
        File.Delete(path);
        var denied = (PackTriggerDecision)pack.RunOperatorRoutineNow(thread.Id, routine.Id, "denied-source");
        check(denied is { Decision: "denied", Reason: "source-or-schedule-not-authorized", TurnId: null } &&
            denied.PolicyRevision != Decisions()[0].PolicyRevision, "Denied source lost its effective policy revision");
        check(((PackTriggerDecision)pack.RunOperatorRoutineNow(thread.Id, routine.Id, "denied-source")).Id == denied.Id,
            "Denied manual request lost idempotency");
    }
}
