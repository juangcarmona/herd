using Herd.Contracts;
using System.Text.Json;

namespace Herd.Core;

public sealed record CycleResult(Proposal Plan, CapabilityRequest Request, CapabilityResult Execution, bool Verified);
public static class SimulatedAutonomy
{
    public static async Task<CycleResult> Run(Gateway gateway, Principal principal, AgentDefinition definition,
        RunTicket ticket, Observation monitor, CancellationToken cancellation)
    {
        // Monitor/knowledge and analysis are deterministic for the first simulation. LLM suggestions have no authority.
        if (monitor.Node != "simulation" || monitor.Resource != "incident" || monitor.Source != "simulation" ||
            monitor.EvidenceKind != EvidenceKind.Observed || monitor.Type != "incident.state" ||
            monitor.Timestamp > DateTimeOffset.UtcNow || monitor.Timestamp.AddSeconds(monitor.FreshnessSeconds) < DateTimeOffset.UtcNow ||
            monitor.Data.GetProperty("state").GetString() != "open" || !Configuration.IsId(monitor.Id))
            throw new InvalidDataException("Fresh simulated incident evidence required.");
        var arguments = JsonSerializer.SerializeToElement(new { expectedState = "open" });
        var plan = new Proposal("Synthetic incident remains open", [monitor.Id], "simulation.incident.resolve",
            "simulation", "incident", arguments, "Synthetic state becomes resolved", "low",
            ["state-is-open", "fresh-observation", "independent-policy-grant"], "state-is-resolved", null);
        var request = new CapabilityRequest(ticket.ExecutionId, plan.Operation, plan.Node, plan.Resource,
            plan.Arguments, "cycle-" + ticket.ExecutionId, "plan-" + monitor.Id, ticket.Deadline, plan.Evidence);
        var result = await gateway.Invoke(principal, definition, request, cancellation);
        bool verified = result.Status == Decision.Executed && result.Data is { } data && data.GetProperty("verified").GetBoolean();
        return new(plan, request, result, verified);
    }
}
