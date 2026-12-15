using Herd.Contracts;

namespace Herd.Core;

// Describe this caller's connection prerequisites without probing a provider or
// exposing endpoints, credential paths, grant/member identifiers or source data.
public static class HouseholdSourceContext
{
    public static HouseholdSourceStatus[] Describe(RuntimeConfig config, Principal principal, AgentDefinition agent)
    {
        string[] Permitted(string node, Func<string, bool> handles, string resource) => principal.Grants
            .Where(g => g.Node == node && g.Resource == resource && !g.ApprovalRequired && handles(g.Capability) &&
                agent.Nodes.Contains(node) && agent.RequestedCapabilities.Contains(g.Capability))
            .Select(g => g.Capability).Distinct().Order().ToArray();
        List<HouseholdSourceStatus> sources = [];
        if (agent.RequestedCapabilities.Any(HomeAssistantReads.Handles))
        {
            foreach (var node in agent.Nodes.Where(node => config.HomeAssistant?.ContainsKey(node) == true ||
                Permitted(node, HomeAssistantReads.Handles, "entities").Length > 0))
            {
                var connection = config.HomeAssistant?.GetValueOrDefault(node);
                var permitted = Permitted(node, HomeAssistantReads.Handles, "entities");
                bool credential = connection is not null && (connection.CredentialFile is { } file
                    ? File.Exists(file) : !string.IsNullOrWhiteSpace(Environment.GetEnvironmentVariable(connection.TokenEnvironment!)));
                sources.Add(new("homeassistant", node, connection is not null,
                    permitted.Length == 0 ? "not-granted" : connection is null ? "not-configured" :
                    credential ? "credential-present-unverified" : "authorization-required", permitted, connection?.EntityIds.Length));
            }
        }
        if (agent.RequestedCapabilities.Any(DomusMindReads.Handles))
        {
            var connection = config.DomusMindAgenda?.GetValueOrDefault(principal.Name);
            var permitted = connection is null ? [] : Permitted(connection.Node, DomusMindReads.Handles, DomusMindReads.Resource);
            sources.Add(new("domusmind", connection?.Node, connection is not null,
                connection is null ? "not-configured" : permitted.Length == 0 ? "not-granted" :
                File.Exists(connection.CredentialFile) ? "credential-present-unverified" : "authorization-required", permitted));
        }
        return sources.ToArray();
    }

    public static AgentDefinition ForTools(AgentDefinition agent, HouseholdSourceStatus[]? sources) => sources is null ? agent :
        agent with { RequestedCapabilities = agent.RequestedCapabilities.Where(capability =>
            !HomeAssistantReads.Handles(capability) && !DomusMindReads.Handles(capability) ||
            sources.Any(source => source.Configured && source.PermittedCapabilities.Contains(capability))).ToArray() };
}
