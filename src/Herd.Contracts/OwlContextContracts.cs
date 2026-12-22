namespace Herd.Contracts;

public record OwlEnvelope(string Protocol, Guid RequestId, DateTimeOffset IssuedAtUtc, DateTimeOffset ExpiresAtUtc,
    Guid HouseholdId, DocumentAnswerAudience Audience, Guid ActorId)
{
    public const string Version = "herd-owl-context/1";
}

public sealed record OwlTurn(string Protocol, Guid RequestId, DateTimeOffset IssuedAtUtc, DateTimeOffset ExpiresAtUtc,
    Guid HouseholdId, DocumentAnswerAudience Audience, Guid ActorId, string Text, DateOnly? HouseholdDate,
    string[] AllowedIntents, Guid? ReplyToReceiptId = null, OwlChoice? Choice = null)
    : OwlEnvelope(Protocol, RequestId, IssuedAtUtc, ExpiresAtUtc, HouseholdId, Audience, ActorId);
public sealed record OwlChoice(Guid TurnId, Guid TopicId);

public sealed record OwlAck(string Protocol, Guid RequestId, DateTimeOffset IssuedAtUtc, DateTimeOffset ExpiresAtUtc,
    Guid HouseholdId, DocumentAnswerAudience Audience, Guid ActorId, Guid TurnId, Guid ReceiptId,
    string Outcome, OwlResource? Resource)
    : OwlEnvelope(Protocol, RequestId, IssuedAtUtc, ExpiresAtUtc, HouseholdId, Audience, ActorId);

public sealed record OwlContextCommand(string Protocol, Guid RequestId, DateTimeOffset IssuedAtUtc, DateTimeOffset ExpiresAtUtc,
    Guid HouseholdId, DocumentAnswerAudience Audience, Guid ActorId, string Action)
    : OwlEnvelope(Protocol, RequestId, IssuedAtUtc, ExpiresAtUtc, HouseholdId, Audience, ActorId);

public sealed record OwlResource(Guid Id, string Name);
public sealed record OwlTopic(Guid TopicId, Guid ResourceId, string Name);
public sealed record OwlTopicChoice(Guid TopicId, Guid ResourceId, string Name);
public sealed record OwlRun(string Agent, string Animal, string ExecutionId, string? ParentExecutionId);

public sealed record OwlTurnResult(Guid TurnId, string Status, OwlRun? Coordinator = null, OwlRun? Specialist = null,
    FamilyIntentProposal? Proposal = null, OwlTopic? Target = null, string? Reason = null, OwlTopicChoice[]? Choices = null,
    string[]? ClockChoices = null, string? LookupListName = null)
{
    public string Protocol => OwlEnvelope.Version;
}

public sealed record OwlAckResult(Guid ReceiptId, string Status, OwlTopic? Target)
{
    public string Protocol => OwlEnvelope.Version;
}
