using Herd.Contracts;
using Herd.Core;
using System.Text.Json;

internal static class ReceiptRetention
{
    public static async Task Run(string directory)
    {
        using var store = new StateStore(directory);
        var result = new CapabilityResult(Decision.ExecutionFailed, "fixture-reserved", null);
        var old = new Dictionary<string, Receipt>();
        var retention = new Dictionary<string, NodeReceiptRetention>();
        for (var i = 0; i < 8189; i++)
        {
            old["suricata:expired-" + i] = new("fixture", result);
            retention["suricata:expired-" + i] = new("fixture", DateTimeOffset.UtcNow.AddSeconds(-1));
        }
        old["suricata:still-valid"] = new("fixture", result);
        retention["suricata:still-valid"] = new("fixture", DateTimeOffset.UtcNow.AddMinutes(2));
        old["suricata:crash-mismatch"] = new("new-reservation", result);
        retention["suricata:crash-mismatch"] = new("older-reservation", DateTimeOffset.UtcNow.AddSeconds(-1));
        old["suricata:legacy"] = new("fixture", result);
        store.Write("receipts.json", old);
        store.Write("node-read-receipt-retention.json", retention);
        var ledger = new ExecutionLedger(store);
        var principal = new Principal(1, "suricata", "agent",
            [new Grant(NodeReadProtocol.Capability, "node-home", NodeReadProtocol.Resource)], ["node-home"]);
        var agent = Wire.Parse<AgentDefinition>(File.ReadAllText("agents/suricata/agent.json")) with
            { Nodes = ["node-home"], RequestedCapabilities = [NodeReadProtocol.Capability] };
        var ticket = ledger.Begin(principal, agent, "receipt-retention");
        var request = new CapabilityRequest(ticket.ExecutionId, NodeReadProtocol.Capability, "node-home",
            NodeReadProtocol.Resource, JsonSerializer.SerializeToElement(new { }), "retention-test", "new-read", ticket.Deadline, []);
        var adapter = new NeverInvoke();
        var gateway = new Gateway(store, ledger, adapter);
        var outcome = await gateway.Invoke(principal, agent, request, CancellationToken.None);
        if (outcome.Status != Decision.PreconditionFailed || outcome.Code == "receipt-capacity-requires-operator-rotation")
            throw new InvalidOperationException("Expired read receipts did not release bounded capacity.");
        var kept = store.Read("receipts.json", new Dictionary<string, Receipt>());
        var expiry = store.Read("node-read-receipt-retention.json", new Dictionary<string, NodeReceiptRetention>());
        if (kept.Count != 4 || !kept.ContainsKey("suricata:still-valid") || !kept.ContainsKey("suricata:legacy") ||
            !kept.ContainsKey("suricata:crash-mismatch") || expiry["suricata:new-read"].RetainUntil != request.Deadline)
            throw new InvalidOperationException("Live or legacy reservations changed during read-receipt pruning.");
        var duplicate = await gateway.Invoke(principal, agent, request with { IdempotencyKey = "still-valid" }, CancellationToken.None);
        if (duplicate.Code != "fresh-node-authorization-required" || duplicate.Data is not null)
            throw new InvalidOperationException("A still-valid read reservation was reopened.");
        var expired = await gateway.Invoke(principal, agent, request with { Deadline = DateTimeOffset.UtcNow.AddSeconds(-1) }, CancellationToken.None);
        if (expired.Status != Decision.InvalidRequest)
            throw new InvalidOperationException("Expired requests must remain inadmissible after pruning.");
        ledger.Close(ticket.ExecutionId, principal.Name);
    }

    private sealed class NeverInvoke : ICapabilityAdapter
    {
        public Task<JsonElement> Invoke(CapabilityRequest request, CancellationToken cancellation) =>
            throw new InvalidOperationException("Node reads must not use a generic adapter.");
    }
}
