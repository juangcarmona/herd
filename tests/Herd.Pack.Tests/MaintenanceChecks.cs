using System.Text.Json;
using System.Text.Json.Nodes;
using Herd.Contracts;
using Herd.Core;

internal static class MaintenanceChecks
{
    public static void Run(string root, string directory)
    {
        int checks = 0;
        void Check(bool value, string failure) { checks++; if (!value) throw new Exception(failure); }
        void Reject(Action action, string failure)
        { checks++; try { action(); } catch (PackException) { return; } throw new Exception(failure); }
        var baseline = Wire.Parse<RuntimeConfig>(File.ReadAllText(Path.Combine(root, "config/runtime.example.json")));
        var owl = new AgentDefinition("herd/v1", "owl", "instructions.md", "local", ["bastion"],
            [PackConversations.ConsultCapability], new(MaxRunsPerHour: 120));
        var castor = owl with { Name = "castor", RequestedCapabilities = [TemporaryMaintenance.Plan, TemporaryMaintenance.Cleanup] };
        var sender = new Principal(62007, "owl", "agent", [new(PackConversations.ConsultCapability, "bastion", "specialists")], ["bastion"]);
        var cleaner = new Principal(62008, "castor", "agent", [new(TemporaryMaintenance.Plan, "bastion", TemporaryMaintenance.Resource),
            new(TemporaryMaintenance.Cleanup, "bastion", TemporaryMaintenance.Resource)], ["bastion"]);
        var config = baseline with { StateDirectory = directory, Principals = [sender, cleaner], MaintenancePolicyFile = "/owned/fixture-policy",
            Pack = new(true, "owl", [new("owl", "castor")]) };
        AgentDefinition? Definition(string name) => name == "owl" ? owl : name == "castor" ? castor : null;
        using var store = new StateStore(directory);
        var ledger = new ExecutionLedger(store);
        var pack = new PackConversations(store, ledger, config, Definition);
        var thread = pack.Create(new("Cleanup fixture", "maintenance-thread"));
        var sent = pack.Send(thread.Id, new("Ask Castor to clean", "maintenance-request"));
        var work = pack.Claim(sender, owl)!;
        Check(work.ConsultableAgents.Contains("castor"), "Owl cannot discover Castor");
        var command = new PackClaimCommand(sent.Id, work.Turn.ClaimId!);
        var proposal = pack.ProposeMaintenance(sender, owl, command);
        Check(proposal.Id == pack.ProposeMaintenance(sender, owl, command).Id, "proposal retry duplicated action");
        Check(pack.Claim(cleaner, castor) is null, "unconfirmed proposal started work");
        Reject(() => pack.DecideMaintenance(thread.Id, proposal.Id, new(true)), "confirmation raced the active source turn");
        Reject(() => pack.MaintenanceWork(sender, command), "Owl gained maintenance execution authority");
        pack.Complete(sender, new(sent.Id, command.ClaimId, "Use the confirmation card."));
        ledger.Close(work.Turn.Ticket!.ExecutionId, "owl");
        Reject(() => pack.DecideMaintenance("other-thread", proposal.Id, new(true)), "cross-thread confirmation accepted");
        var decided = pack.DecideMaintenance(thread.Id, proposal.Id, new(true));
        Check(decided.TurnId == pack.DecideMaintenance(thread.Id, proposal.Id, new(true)).TurnId, "duplicate confirmation queued another operation");
        Reject(() => pack.DecideMaintenance(thread.Id, proposal.Id, new(false)), "contradictory decision accepted");
        var action = pack.Claim(cleaner, castor)!;
        var claim = new PackClaimCommand(action.Turn.Id, action.Turn.ClaimId!);
        Check(action.Turn.MaintenanceId == proposal.Id, "confirmed work lost provenance");
        Reject(() => pack.Complete(cleaner, new(action.Turn.Id, claim.ClaimId, "I cleaned everything.")), "worker supplied a fabricated success");
        Reject(() => pack.Send(thread.Id, new("Broaden cleanup", "steer-cleanup", "castor", "steer")), "fixed operation accepted steering");
        Check(pack.MaintenanceWork(cleaner, claim).Id == action.Turn.Id, "confirmed work unavailable to Castor");
        Reject(() => pack.MaintenanceWork(cleaner, claim), "concurrent duplicate execute was admitted");
        var plan = new CapabilityResult(Decision.Executed, "adapter-completed", JsonSerializer.SerializeToElement(new { status = "planned" }));
        var cleanup = new CapabilityResult(Decision.Executed, "adapter-completed", JsonSerializer.SerializeToElement(new {
            status = "completed", removedEntries = 7, removedBytes = 1024, pressureRemains = true }));
        var result = pack.FinishMaintenance(cleaner, claim, new(plan, cleanup));
        Check(result.Status == "completed" && result.MaintenanceReceipt?.Cleanup == cleanup && result.Answer!.Contains("Storage pressure remains"), "receipt or remaining pressure lost");
        ledger.Close(action.Turn.Ticket!.ExecutionId, "castor");
        Reject(() => pack.MaintenanceWork(cleaner, claim), "completed work could execute again");
        Check(pack.Claim(cleaner, castor) is null, "completed action replayed");

        PackMaintenanceProposal Offer(string key)
        {
            var turn = pack.Send(thread.Id, new("Cleanup fixture", key)); var w = pack.Claim(sender, owl)!;
            var p = pack.ProposeMaintenance(sender, owl, new(turn.Id, w.Turn.ClaimId!));
            pack.Complete(sender, new(turn.Id, w.Turn.ClaimId!, "Confirm the fixed card."));
            ledger.Close(w.Turn.Ticket!.ExecutionId, "owl"); return p;
        }
        var cancelled = Offer("cancelled-request");
        Check(pack.DecideMaintenance(thread.Id, cancelled.Id, new(false)).Status == "cancelled", "cancel did not persist");
        Check(pack.Claim(cleaner, castor) is null, "cancelled proposal ran");
        var reset = Offer("reset-request"); pack.Reset(thread.Id);
        Reject(() => pack.DecideMaintenance(thread.Id, reset.Id, new(true)), "reset context left old confirmation active");
        var cancelDuringEffect = Offer("cancel-during-effect");
        pack.DecideMaintenance(thread.Id, cancelDuringEffect.Id, new(true));
        var cancelledWork = pack.Claim(cleaner, castor)!;
        var cancelledClaim = new PackClaimCommand(cancelledWork.Turn.Id, cancelledWork.Turn.ClaimId!);
        Reject(() => pack.FinishMaintenance(cleaner, cancelledClaim, new(plan, cleanup)), "unstarted action accepted an effect receipt");
        pack.MaintenanceWork(cleaner, cancelledClaim);
        pack.Cancel(thread.Id, cancelledWork.Turn.Id);
        Reject(() => pack.MaintenanceWork(cleaner, cancelledClaim), "cancellation readmitted an effect");
        Reject(() => pack.FinishMaintenance(sender, cancelledClaim, new(plan, cleanup)), "another principal settled the effect");
        Reject(() => pack.FinishMaintenance(cleaner, cancelledClaim with { ClaimId = "wrong-claim" }, new(plan, cleanup)), "wrong claim settled the effect");
        var cancelledResult = pack.FinishMaintenance(cleaner, cancelledClaim, new(plan, cleanup));
        Check(cancelledResult.Status == "uncertain" && cancelledResult.MaintenanceReceipt?.Cleanup == cleanup &&
            cancelledResult.Code == "operator-cancelled" && cancelledResult.Answer!.Contains("Interrupted operation"),
            "cancellation lost the actual receipt or concealed uncertainty");
        var messagesBeforeReplay = JsonSerializer.Serialize(pack.Get(thread.Id), Wire.Json);
        Check(JsonSerializer.Serialize(pack.FinishMaintenance(cleaner, cancelledClaim, new(plan, cleanup)), Wire.Json) ==
            JsonSerializer.Serialize(cancelledResult, Wire.Json) &&
            JsonSerializer.Serialize(pack.Get(thread.Id), Wire.Json) == messagesBeforeReplay, "duplicate settlement changed history");
        Reject(() => pack.FinishMaintenance(cleaner, cancelledClaim, new(plan, null)), "conflicting settlement replaced the receipt");
        var afterClosure = Offer("closed-run-result");
        pack.DecideMaintenance(thread.Id, afterClosure.Id, new(true));
        var closedWork = pack.Claim(cleaner, castor)!;
        var closedClaim = new PackClaimCommand(closedWork.Turn.Id, closedWork.Turn.ClaimId!);
        pack.MaintenanceWork(cleaner, closedClaim);
        ledger.Close(closedWork.Turn.Ticket!.ExecutionId, "castor");
        var closedResult = pack.FinishMaintenance(cleaner, closedClaim, new(plan, cleanup));
        Check(closedResult.Status == "uncertain" && closedResult.MaintenanceReceipt?.Cleanup == cleanup,
            "closed/expired ledger discarded a late trusted result");
        var afterExpiry = Offer("expired-run-result");
        pack.DecideMaintenance(thread.Id, afterExpiry.Id, new(true));
        var expiresSoon = castor with { Budgets = castor.Budgets with { MaxRunSeconds = 1 } };
        var expiringWork = pack.Claim(cleaner, expiresSoon)!;
        var expiredClaim = new PackClaimCommand(expiringWork.Turn.Id, expiringWork.Turn.ClaimId!);
        pack.MaintenanceWork(cleaner, expiredClaim);
        Thread.Sleep(TimeSpan.FromMilliseconds(1200));
        Reject(() => pack.MaintenanceWork(cleaner, expiredClaim), "deadline expiry readmitted an effect");
        var expiredResult = pack.FinishMaintenance(cleaner, expiredClaim, new(plan, cleanup));
        Check(expiredResult.Status == "uncertain" && expiredResult.MaintenanceReceipt?.Cleanup == cleanup,
            "deadline expiry discarded the late trusted result");
        ledger.Close(expiringWork.Turn.Ticket!.ExecutionId, "castor");
        var interrupted = Offer("interrupted-request");
        pack.DecideMaintenance(thread.Id, interrupted.Id, new(true));
        var interruptedWork = pack.Claim(cleaner, castor)!;
        pack = new PackConversations(store, new ExecutionLedger(store), config, Definition);
        Check(pack.Inspect(cleaner, interruptedWork.Turn.Id).Status == "uncertain", "restart concealed uncertain action");
        Check(pack.Claim(cleaner, castor) is null, "restart replayed uncertain action");
        // Expiry is persisted independently of any model's text or clock claims.
        var statePath = Path.Combine(directory, "pack-conversations.json");
        var state = JsonNode.Parse(File.ReadAllText(statePath))!;
        var pending = state["maintenance"]!.AsArray();
        pending.Add(JsonSerializer.SerializeToNode(new PackMaintenanceProposal("expired-proposal", thread.Id, sent.Id, DateTimeOffset.UtcNow.AddSeconds(-1)), Wire.Json));
        File.WriteAllText(statePath, state.ToJsonString());
        pack = new PackConversations(store, new ExecutionLedger(store), config, Definition);
        Reject(() => pack.DecideMaintenance(thread.Id, "expired-proposal", new(true)), "expired confirmation ran");
        Console.WriteLine($"PASS: {checks} confirmed Castor maintenance assertions; proposal, identity, replay, receipts and restart.");
    }
}
