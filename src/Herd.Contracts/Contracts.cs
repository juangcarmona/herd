using System.Text.Json;
using System.Text.Json.Serialization;

namespace Herd.Contracts;

public static class Wire
{
    public static readonly JsonSerializerOptions Json = new(JsonSerializerDefaults.Web)
    {
        UnmappedMemberHandling = JsonUnmappedMemberHandling.Disallow,
        PropertyNameCaseInsensitive = false,
        Converters = { new JsonStringEnumConverter() }
    };
    public static T Parse<T>(string text)
    {
        using var doc = JsonDocument.Parse(text, new() { MaxDepth = 32 });
        Check(doc.RootElement);
        return JsonSerializer.Deserialize<T>(text, Json) ?? throw new JsonException("Null document.");
    }
    private static void Check(JsonElement e)
    {
        if (e.ValueKind == JsonValueKind.Object)
        {
            HashSet<string> names = new(StringComparer.Ordinal);
            foreach (var p in e.EnumerateObject())
            {
                if (!names.Add(p.Name)) throw new JsonException("Duplicate property.");
                Check(p.Value);
            }
        }
        else if (e.ValueKind == JsonValueKind.Array) foreach (var v in e.EnumerateArray()) Check(v);
    }
}

public sealed record Budgets(int MaxToolCalls = 6, int MaxIterations = 4, int MaxRunSeconds = 120,
    int MaxRunsPerHour = 12, int MaxInputBytes = 48000, int? MaxOutputTokens = null, int MaxRetries = 1, long? MaxReservedTokensPerRun = null);
public sealed record SkillBindings(string[] Required, string[] Optional);
public sealed record SkillResource(string Name, string Content, string Sha256);
public sealed record AgentSkillBundle(string Name, string Version, string Description, string Content, string Sha256, SkillResource[] Resources, bool Required = false);
public sealed record SkillCatalogSnapshot(string Schema, string Source, string Revision, string License, AgentSkillBundle[] Skills);
public sealed record HouseholdSourceStatus(string Source, string? Node, bool Configured, string Authorization,
    string[] PermittedCapabilities, int? PermittedSensors = null);
public sealed record AgentDescription(AgentDefinition Definition, string Instructions, AgentSkillBundle[]? Skills = null,
    HouseholdSourceStatus[]? HouseholdSources = null);
public sealed record AgentDefinition(string ApiVersion, string Name, string Instructions, string InferenceProfile,
    string[] Nodes, string[] RequestedCapabilities, Budgets Budgets, int ScheduleSeconds = 300, SkillBindings? Skills = null);
public sealed record InferenceProfile(string Provider, string Endpoint, string Model, int TimeoutSeconds = 120, string? ApiKeyEnvironment = null);
public sealed record Grant(string Capability, string Node, string Resource, bool ApprovalRequired = false);
public sealed record Principal(uint Uid, string Name, string Kind, Grant[] Grants, string[] Nodes);
public sealed record HomeAssistantConnection(string Endpoint, string? TokenEnvironment, string[] EntityIds, string? CredentialFile = null);
public sealed record DomusMindAgendaConnection(string Node, string Issuer, string Resource, string ClientId,
    string CredentialFile, Guid HouseholdId, Guid[] MemberIds, string? HouseholdTimeZone = null, string? TimeZoneAuthority = null);
public sealed record TelemetryQueryConnection(string Endpoint, string CredentialFile, string[] Services);
public sealed record RuntimeConfig(string SocketPath, string StateDirectory, string AgentsDirectory,
    Dictionary<string, InferenceProfile> InferenceProfiles, Principal[] Principals,
    string CollectorDirectory, string? ObservationFile = null, int InferenceConcurrency = 1, int QueueCapacity = 8, string? DiscoveryConfig = null, CollaborationConfig? Collaboration = null,
    Dictionary<string, HomeAssistantConnection>? HomeAssistant = null, string? ConferenceOpportunitiesFile = null, string? AiNewsFile = null, string? SkillCatalogFile = null,
    Dictionary<string, DomusMindAgendaConnection>? DomusMindAgenda = null, PackConfig? Pack = null,
    string? MaintenancePolicyFile = null, NodeGatewayConfig? NodeGateway = null, TelemetryQueryConnection? TelemetryQuery = null,
    FamilySynthesisConfig? FamilySynthesis = null, DocumentAnswersConfig? DocumentAnswers = null);
public sealed record BeginRun(string EventId);
public sealed record RunTicket(string ExecutionId, DateTimeOffset Deadline);
public sealed record CapabilityRequest(string ExecutionId, string Capability, string Node, string Resource,
    JsonElement Arguments, string CorrelationId, string IdempotencyKey, DateTimeOffset Deadline,
    string[] Evidence);
public enum Decision { Allowed, Denied, ApprovalRequired, InvalidRequest, BudgetExceeded,
    PreconditionFailed, ExecutionFailed, Executed, VerificationFailed }
public sealed record CapabilityResult(Decision Status, string Code, JsonElement? Data = null);
public enum EvidenceKind { Configured, Observed, Inferred, Unknown }
public sealed record Observation(string Id, string Source, string Node, string Resource, string Type,
    DateTimeOffset Timestamp, int FreshnessSeconds, EvidenceKind EvidenceKind, JsonElement Data, string Provenance);
public sealed record EdgeRegistration(string Node, string[] Capabilities);
public sealed record EdgeBatch(string BatchId, Observation[] Observations);
public sealed record Proposal(string Problem, string[] Evidence, string Operation, string Node, string Resource,
    JsonElement Arguments, string ExpectedOutcome, string Risk, string[] Preconditions,
    string Verification, string? Rollback);
public sealed record EdgeCommand(string Id, string Capability, string Node, string Resource,
    JsonElement Arguments, DateTimeOffset Deadline);

public enum ResourceKind { Site, Network, Node, Device, Service, Container, Interface, Route,
    VpnPeer, Sensor, Capability, Identity, Dependency, Incident, DesiredState, ObservedState }
public sealed record InventoryResource(string Id, ResourceKind Kind, string Site, string[] Dependencies,
    EvidenceKind EvidenceKind, string Source, DateTimeOffset? Timestamp, JsonElement Data);
