using System.ComponentModel;
using System.Net.Http.Json;
using System.Text.Json;
using Herd.Contracts;
using Herd.Core;
using Microsoft.Extensions.AI;

internal static class HomeAssistantTools
{
    public static List<AITool> Create(AgentDefinition agent, RunTicket ticket, HttpClient client, CancellationToken cancellation)
    {
        List<AITool> tools = [];
        async Task<JsonElement> Read(string capability, string node, object arguments)
        {
            var request = new CapabilityRequest(ticket.ExecutionId, capability, node, "entities",
                JsonSerializer.SerializeToElement(arguments, Wire.Json), "run-" + ticket.ExecutionId,
                "tool-" + Guid.NewGuid().ToString("N"), ticket.Deadline, []);
            using var response = await client.PostAsJsonAsync("/capabilities", request, Wire.Json, cancellation);
            response.EnsureSuccessStatusCode();
            return Wire.Parse<JsonElement>(await response.Content.ReadAsStringAsync(cancellation));
        }
        if (agent.RequestedCapabilities.Contains(HomeAssistantReads.Find))
            tools.Add(AIFunctionFactory.Create(async (
                [Description("An authorized logical house node from your runtime definition.")] string node,
                [Description("One of: temperature, humidity, battery, any. Use any to list the permitted sensor catalog.")] string measurement,
                [Description("Optional exact Home Assistant room name. Omit or use null to list permitted sensors across rooms, including unassigned sensors. A catalog request does not need a room.")] string? room = null) =>
                    await Read(HomeAssistantReads.Find, node, new FindHomeSensorsArguments(room, measurement)),
                "FindHomeSensors", "List permitted Home Assistant sensors and their actual room assignments, optionally filtering by room and measurement. Discovery does not require the operator to know room names. Resolve ambiguous selections before reading one entity."));
        if (agent.RequestedCapabilities.Contains(HomeAssistantReads.State))
            tools.Add(AIFunctionFactory.Create(async (
                [Description("The same authorized logical house node used to identify the sensor.")] string node,
                [Description("The exact permitted sensor entity ID returned by discovery, or explicitly provided by the operator.")] string entityId) =>
                    await Read(HomeAssistantReads.State, node, new ReadHomeEntityArguments(entityId)),
                "ReadHomeEntityState", "Read one permitted Home Assistant sensor state. State timestamps are not proof of physical measurement time. Preserve unavailable and unknown outcomes."));
        return tools;
    }
}
