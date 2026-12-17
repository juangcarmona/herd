using System.Text.Json;
using Herd.Contracts;

namespace Herd.Core;

public sealed partial class PackConversations
{
    private bool MaintenanceAvailable()
    {
        var target = definition("castor");
        var principal = config.Principals.SingleOrDefault(p => p.Kind == "agent" && p.Name == "castor");
        return config.MaintenancePolicyFile is not null && target is not null && principal is not null &&
            target.Nodes.Contains("bastion") && new[] { TemporaryMaintenance.Plan, TemporaryMaintenance.Cleanup }
                .All(cap => target.RequestedCapabilities.Contains(cap) && principal.Grants.Any(g =>
                    g.Capability == cap && g.Node == "bastion" && g.Resource == TemporaryMaintenance.Resource && !g.ApprovalRequired));
    }

    // A model can propose one fixed action. Only the operator HTTP boundary can confirm it.
    public PackMaintenanceProposal ProposeMaintenance(Principal caller, AgentDefinition agent, PackClaimCommand command) => Change(d =>
    {
        var turn = Owned(d, caller, command.TurnId, command.ClaimId);
        if (turn.Status != "running" || turn.ParentId is not null || turn.IsRoutine || turn.MaintenanceId is not null ||
            !MaintenanceAvailable() || caller.Name != "castor" && !Eligible(caller, agent).Contains("castor"))
            throw new PackException("maintenance-proposal-denied");
        var previous = d.Maintenance.SingleOrDefault(m => m.SourceTurnId == turn.Id);
        if (previous is not null) return previous;
        if (d.Maintenance.Count >= 256) throw new PackException("maintenance-proposal-capacity");
        if (!ledger.Charge(turn.Ticket!.ExecutionId, caller, agent)) throw new PackException("execution-budget");
        var proposal = new PackMaintenanceProposal(Id(), turn.ThreadId, turn.Id, DateTimeOffset.UtcNow.AddMinutes(10));
        d.Maintenance.Add(proposal);
        Message(d, turn.ThreadId, "status", "castor", "Castor maintenance is awaiting your explicit confirmation below. No cleanup has started.", turn.Id);
        return proposal;
    });

    public PackMaintenanceProposal DecideMaintenance(string threadId, string proposalId, ConfirmPackMaintenance command) => Change(d =>
    {
        Enabled(); Thread(d, threadId);
        var proposal = d.Maintenance.SingleOrDefault(m => m.Id == proposalId && m.ThreadId == threadId)
            ?? throw new PackException("maintenance-proposal-not-found");
        if (proposal.Status != "pending")
        {
            if (proposal.Status == (command.Confirmed ? "confirmed" : "cancelled")) return proposal;
            throw new PackException("maintenance-decision-conflict");
        }
        if (proposal.ExpiresAt <= DateTimeOffset.UtcNow) throw new PackException("maintenance-proposal-expired");
        if (command.Confirmed)
        {
            if (!MaintenanceAvailable()) throw new PackException("maintenance-authority-denied");
            if (d.Turns.Any(t => t.ThreadId == threadId && Active(t))) throw new PackException("conversation-busy");
            if (d.Turns.Count >= 2000) throw new PackException("turn-capacity");
            var turn = new PackTurn(Id(), threadId, "castor", "Run the operator-confirmed fixed Bastion temporary maintenance.",
                "maintenance-" + proposal.Id, "queued", DateTimeOffset.UtcNow, DateTimeOffset.UtcNow.AddMinutes(5),
                MaintenanceId: proposal.Id);
            d.Turns.Add(turn); proposal = proposal with { Status = "confirmed", TurnId = turn.Id };
            Message(d, threadId, "choice", null, "Confirmed Castor's bounded Bastion temporary-cache maintenance. Existing policy and exclusions still apply.", turn.Id);
        }
        else proposal = proposal with { Status = "cancelled" };
        d.Maintenance[d.Maintenance.FindIndex(m => m.Id == proposal.Id)] = proposal;
        return proposal;
    });

    public PackTurn MaintenanceWork(Principal principal, PackClaimCommand command) => Change(d =>
        {
            var turn = Owned(d, principal, command.TurnId, command.ClaimId);
            if (principal.Name != "castor" || turn.MaintenanceId is null || turn.Status != "running" || !MaintenanceAvailable() ||
                turn.MaintenanceStarted || !d.Maintenance.Any(m => m.Id == turn.MaintenanceId && m.Status == "confirmed" && m.TurnId == turn.Id))
                throw new PackException("confirmed-maintenance-required");
            turn = turn with { MaintenanceStarted = true };
            Replace(d, turn);
            return turn;
        });

    // Called only with results obtained inside the trusted gateway, never worker/model supplied receipts.
    public PackTurn FinishMaintenance(Principal principal, PackClaimCommand command, PackMaintenanceReceipt receipt) => Change(d =>
    {
        // Settlement records an already admitted effect; it must survive run closure or expiry.
        // Execution admission still uses Owned() and the live ledger in MaintenanceWork.
        var turn = Turn(d, command.TurnId);
        if (principal.Kind != "agent" || principal.Name != "castor" || turn.Agent != principal.Name ||
            turn.ClaimId != command.ClaimId || turn.Ticket is null || turn.MaintenanceId is null || !turn.MaintenanceStarted ||
            !d.Maintenance.Any(m => m.Id == turn.MaintenanceId && m.ThreadId == turn.ThreadId &&
                m.TurnId == turn.Id && m.Status == "confirmed"))
            throw new PackException("confirmed-maintenance-required");
        if (turn.MaintenanceReceipt is not null)
        {
            if (JsonSerializer.Serialize(turn.MaintenanceReceipt, Wire.Json) != JsonSerializer.Serialize(receipt, Wire.Json))
                throw new PackException("maintenance-receipt-conflict");
            return turn;
        }
        var interrupted = turn.Status != "running" || turn.Deadline <= DateTimeOffset.UtcNow ||
            ledger.Get(turn.Ticket.ExecutionId, principal.Name) is null;
        var result = MaintenanceResult(receipt);
        turn = turn with { Status = interrupted ? "uncertain" : result.Status,
            Answer = (interrupted ? "Interrupted operation; reconcile this retained receipt before retrying. " : "") + result.Answer,
            Code = interrupted ? turn.Code ?? "maintenance-result-after-interruption" : result.Code, MaintenanceReceipt = receipt };
        Replace(d, turn); Message(d, turn.ThreadId, "answer", "castor", turn.Answer!, turn.Id); return turn;
    });

    private static (string Status, string Code, string Answer) MaintenanceResult(PackMaintenanceReceipt receipt)
    {
        var result = receipt.Cleanup ?? receipt.Plan;
        var step = receipt.Cleanup is null ? "plan" : "cleanup";
        if (result.Status != Decision.Executed || result.Data is not { ValueKind: JsonValueKind.Object } data)
            return ("uncertain", result.Code, "Castor: no verified cleanup result. Inspect the retained receipt before retrying. Code: " + result.Code);
        var status = data.GetProperty("status").GetString()!;
        if (step == "plan" || status is "blocked" or "not-needed")
            return ("completed", status, "Castor: no files deleted. Result: " + status + ". The approved temporary-cache policy was not expanded. This does not resolve root-disk pressure.");
        var entries = data.GetProperty("removedEntries").GetInt64();
        var bytes = data.GetProperty("removedBytes").GetInt64();
        var remains = data.GetProperty("pressureRemains").GetBoolean();
        return (status == "partial" ? "partial" : "completed", status,
            $"Castor Bastion: {entries:N0} temporary-cache entries removed; {bytes / 1073741824d:F2} GiB allocated space reclaimed. " +
            (remains ? "Storage pressure remains. " : "The cleanup pressure condition has cleared. ") +
            "Only approved temporary roots were eligible. Reclaiming /tmp on tmpfs does not free the root disk. See the retained receipt for before/after measurements.");
    }
}
