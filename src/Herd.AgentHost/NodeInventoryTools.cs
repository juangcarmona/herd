using System.ComponentModel;
using System.Net.Http.Json;
using System.Text.Json;
using Herd.Contracts;
using Microsoft.Extensions.AI;

internal static class NodeInventoryTools
{
    public static List<AITool> Create(AgentDefinition agent, RunTicket ticket, HttpClient client, CancellationToken ct)
    {
        if (!agent.RequestedCapabilities.Contains(NodeReadProtocol.Capability)) return [];
        return [AIFunctionFactory.Create(async (
            [Description("One exact machine ID from your runtime nodes. Read each requested machine separately.")] string node) =>
        {
            var request = new CapabilityRequest(ticket.ExecutionId, NodeReadProtocol.Capability, node,
                NodeReadProtocol.Resource, JsonSerializer.SerializeToElement(new { }), "run-" + ticket.ExecutionId,
                "tool-" + Guid.NewGuid().ToString("N"), ticket.Deadline, []);
            using var response = await client.PostAsJsonAsync("/capabilities", request, Wire.Json, ct);
            response.EnsureSuccessStatusCode();
            return Wire.Parse<JsonElement>(await response.Content.ReadAsStringAsync(ct));
        }, "ReadNodeInventory", "Read fresh CPU, memory, root disk capacity and selected runtime states from one enrolled machine. " +
            "Use this for machine resource questions; call once for each requested node. Never infer one node from another. " +
            "Preserve denied, unknown and unavailable outcomes; a running container does not imply application readiness.")];
    }
}
