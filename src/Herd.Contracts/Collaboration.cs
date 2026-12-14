namespace Herd.Contracts;

public sealed record CommunicationGrant(string Sender, string Recipient, string Intent, string Capability, string Node, string Resource);
public sealed record InvestigationLimits(int MaxSeconds = 120, int MaxModelCalls = 4, int MaxToolCalls = 6,
    long? MaxReservedTokens = null, int MaxConversations = 100, int MaxMessages = 32, int MaxMessageBytes = InvestigationLimits.MaximumMessageBytes,
    int QueueCapacity = 8, int MaxChildren = 1, int MaxDepth = 1, int HeartbeatSeconds = 15)
{
    public const int MaximumMessageBytes = 65536;
}
public sealed record CollaborationConfig(bool Enabled, CommunicationGrant[] Grants, InvestigationLimits? Limits = null);
public sealed record CreateInvestigation(string Question, string IdempotencyKey);
public sealed record DelegateInvestigation(string TaskId, string ClaimId, string Message, string IdempotencyKey);
public sealed record CompleteInvestigation(string TaskId, string ClaimId, string Answer, string? Outcome = null, string? Details = null);
public sealed record FailInvestigation(string TaskId, string ClaimId, string Code, string? Summary = null);
public sealed record ConversationEvidence(string Source, string Node, string Resource, string Classification, string Summary,
    DateTimeOffset? Timestamp = null, int? FreshnessSeconds = null);
public sealed record ConversationMessage(long Sequence, string Sender, string Kind, string Text, DateTimeOffset Timestamp,
    ConversationEvidence[] Evidence);
public sealed record InvestigationUsage(int ModelCalls, int ToolCalls, long ReservedTokens, long? ActualTokens);
public sealed record ConversationView(string Id, string Status, long Revision, DateTimeOffset Created, DateTimeOffset Deadline,
    ConversationMessage[] Messages, InvestigationUsage Usage, string? Code = null);
public sealed record DirectoryAgent(string Name, string Availability, string[] RequestedCapabilities, CommunicationGrant[] EffectiveScope);
public sealed record CollaborationWork(string ConversationId, string TaskId, string ClaimId, string Phase, string Question,
    string? ChildResult, DateTimeOffset Deadline, RunTicket Ticket, string Capability, string Node, string Resource);
