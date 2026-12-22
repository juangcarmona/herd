using Herd.Contracts;
using System.Text.RegularExpressions;

namespace Herd.Core;

public static partial class Configuration
{
    [GeneratedRegex("^[a-z][a-z0-9.-]{0,63}$")]
    private static partial Regex Identifier();
    public static bool IsId(string? value) => value is not null && Identifier().IsMatch(value);
    public static readonly HashSet<string> Capabilities = ["system.health.read", "system.resources.read",
        "services.status.read", "containers.status.read", "network.topology.read", "network.routes.read", "network.discovery.run",
        "vpn.status.read", "vpn.configuration.propose", "homeassistant.entities.read", "climate.status.read",
        HomeAssistantReads.Find, HomeAssistantReads.State, DomusMindReads.Children, DomusMindReads.Agenda,
        "conferences.opportunities.read", "ai.news.read", "simulation.incident.resolve",
        PackConversations.ConsultCapability, PackConversations.QuestionCapability,
        TemporaryMaintenance.Plan, TemporaryMaintenance.Cleanup, NodeReadProtocol.Capability,
        TelemetryReads.Metrics, TelemetryReads.Logs, TelemetryReads.Traces,
        "family.coordinate", "family.agenda.plan", "family.shopping.plan"];

    public static AgentDefinition Agent(string path, RuntimeConfig config)
    {
        var a = Wire.Parse<AgentDefinition>(File.ReadAllText(path));
        ValidateAgent(a, config);
        var instructions = Path.Combine(Path.GetDirectoryName(Path.GetFullPath(path))!, a.Instructions);
        if (!File.Exists(instructions) || new FileInfo(instructions).Length > 16384)
            throw new InvalidDataException("Instructions unavailable or too large.");
        return a;
    }
    public static void ValidateAgent(AgentDefinition a, RuntimeConfig config)
    {
        RuntimeSkillCatalog.Resolve(config, a.Skills);
        var b = a.Budgets;
        if (a.ApiVersion != "herd/v1" || !IsId(a.Name) || a.Instructions != "instructions.md" ||
            !config.InferenceProfiles.ContainsKey(a.InferenceProfile) || a.Nodes is not { Length: > 0 and <= 16 } ||
            a.Nodes.Any(n => !IsId(n)) || a.Nodes.Distinct().Count() != a.Nodes.Length ||
            a.RequestedCapabilities is not { Length: > 0 and <= 32 } ||
            a.RequestedCapabilities.Any(c => !Capabilities.Contains(c)) ||
            a.RequestedCapabilities.Distinct().Count() != a.RequestedCapabilities.Length || b is null ||
            b.MaxToolCalls is < 1 or > 20 || b.MaxIterations is < 1 or > 8 ||
            b.MaxRunSeconds is < 5 or > 300 || b.MaxRunsPerHour is < 1 or > 120 ||
            b.MaxInputBytes is < 256 or > 192000 || b.MaxOutputTokens is < 16 or > 4096 ||
            b.MaxRetries is < 0 or > 2 || b.MaxReservedTokensPerRun is < 1000 or > 1000000 || a.ScheduleSeconds is < 60 or > 86400)
            throw new InvalidDataException("Invalid agent manifest.");
    }
    public static void Validate(RuntimeConfig c)
    {
        if (!OperatingSystem.IsLinux() || !Path.IsPathFullyQualified(c.SocketPath) || c.SocketPath.Length > 100 ||
            !Path.IsPathFullyQualified(c.StateDirectory) || !Path.IsPathFullyQualified(c.AgentsDirectory) ||
            !Path.IsPathFullyQualified(c.CollectorDirectory) || (c.DiscoveryConfig is not null && !Path.IsPathFullyQualified(c.DiscoveryConfig)) || (c.ObservationFile is not null && !Path.IsPathFullyQualified(c.ObservationFile)) || c.QueueCapacity is < 1 or > 64 ||
            c.InferenceConcurrency is < 1 or > 3 || c.InferenceProfiles.Count != 1 ||
            !c.InferenceProfiles.ContainsKey("local") || c.Principals.Length == 0 ||
            c.Principals.Select(p => p.Uid).Distinct().Count() != c.Principals.Length ||
            c.Principals.Select(p => p.Name).Distinct().Count() != c.Principals.Length)
            throw new InvalidDataException("Invalid runtime configuration; identities must have unique UIDs.");
        foreach (var (name, p) in c.InferenceProfiles)
            if (!IsId(name) || p.Provider != "OpenAICompatible" ||
                !Uri.TryCreate(p.Endpoint, UriKind.Absolute, out var u) ||
                (u.Scheme != "https" && !(u.Scheme == "http" && u.IsLoopback)) ||
                u.UserInfo.Length != 0 || u.Query.Length != 0 || u.Fragment.Length != 0 ||
                string.IsNullOrWhiteSpace(p.Model) || p.TimeoutSeconds is < 5 or > 300)
                throw new InvalidDataException("Invalid inference profile.");
        foreach (var p in c.Principals)
        {
            if (!IsId(p.Name) || p.Kind is not ("agent" or "edge" or "operator") || p.Nodes.Length == 0 ||
                p.Nodes.Any(n => !IsId(n)) || p.Grants.Select(g => (g.Capability, g.Node, g.Resource)).Distinct().Count() != p.Grants.Length || p.Grants.Any(g => !Capabilities.Contains(g.Capability) ||
                    !p.Nodes.Contains(g.Node) || !IsId(g.Resource)))
                throw new InvalidDataException("Invalid independent policy.");
        }
        if (c.AiNewsFile is not null && !Path.IsPathFullyQualified(c.AiNewsFile))
            throw new InvalidDataException("Absolute AI news snapshot path required.");
        if (c.MaintenancePolicyFile is not null && !Path.IsPathFullyQualified(c.MaintenancePolicyFile))
            throw new InvalidDataException("Absolute maintenance policy path required.");
        if (c.SkillCatalogFile is not null) RuntimeSkillCatalog.Read(c.SkillCatalogFile);
        HomeAssistantReads.Validate(c);
        DomusMindReads.Validate(c);
        PackConversations.Validate(c);
        if (c.ConferenceOpportunitiesFile is not null && !Path.IsPathFullyQualified(c.ConferenceOpportunitiesFile))
            throw new InvalidDataException("Absolute conference snapshot path required.");
        if (c.NodeGateway is not null) NodeGatewaySecurity.ValidateConfiguration(c.NodeGateway);
        if (c.FamilySynthesis is { } family)
        {
            if (family.Port == c.NodeGateway?.Port || c.Principals.Any(p => p.Name == FamilySynthesis.PrincipalName) ||
                !c.Principals.Any(p => p.Name == "shepherd" && p.Kind == "agent") ||
                !FamilySynthesis.IsLocalProfile(c.InferenceProfiles["local"]))
                throw new InvalidDataException("Family synthesis requires a dedicated port and a loopback Shepherd profile.");
            FamilySynthesis.ValidateConfiguration(family);
        }
        if (c.DocumentAnswers is { } documents)
        {
            if (documents.Port == c.NodeGateway?.Port || documents.Port == c.FamilySynthesis?.Port ||
                c.Principals.Any(p => p.Name == DocumentAnswers.PrincipalName) ||
                !c.Principals.Any(p => p.Name == "shepherd" && p.Kind == "agent") ||
                !DocumentAnswers.ApprovedProfile(c.InferenceProfiles["local"]))
                throw new InvalidDataException("Document answers require a dedicated listener and the loopback qwen4-ninfer profile.");
            DocumentAnswers.ValidateConfiguration(documents);
        }
        TelemetryReads.Validate(c.TelemetryQuery);
    }
}
