using System.Text.Json.Serialization;

namespace Herd.Contracts;

public sealed record PackGrant(string Sender, string Recipient);
public sealed record PackConfig(bool Enabled = false, string FirstResponder = "owl", PackGrant[]? Grants = null,
    string? TimeZone = null, bool RoutinesEnabled = false);
public sealed record CreatePackThread(string Title, string RequestKey);
public sealed record SendPackMessage(string Message, string RequestKey, string? Agent = null, string BusyAction = "queue");
public sealed record PackMessage(string Id, string Kind, string? Agent, string Text, DateTimeOffset At, string? TurnId = null);
public sealed record PackModelCycle(string Id, string ThreadId, string TurnId, string Agent, string ExecutionId,
    DateTimeOffset Started, DateTimeOffset Updated, string State, string Text = "", bool Truncated = false,
    string? FinishReason = null);
public sealed record PackQuestion(string Id, string Text, string[] Options, DateTimeOffset ExpiresAt, string? Answer = null);
public sealed record PackThread(string Id, string Title, DateTimeOffset Created, int ContextStart, PackMessage[] Messages);
public sealed record PackTurn(string Id, string ThreadId, string Agent, string Prompt, string RequestKey, string Status,
    DateTimeOffset Created, DateTimeOffset Deadline, string? ParentId = null, string? ClaimId = null,
    RunTicket? Ticket = null, string? Answer = null, string? Code = null, PackQuestion? Question = null,
    string[]? Steering = null, int Attempt = 0, bool IsRoutine = false, string? RoutineId = null,
    string? Outcome = null, string? Summary = null, bool HasRead = false, bool ReadUnavailable = false,
    RunTicket[]? Executions = null, string? MaintenanceId = null, PackMaintenanceReceipt? MaintenanceReceipt = null,
    bool MaintenanceStarted = false);
public sealed record PackContextMessage(string Kind, string? Agent, string Text);
public sealed record PackWork(PackTurn Turn, PackContextMessage[] Context, int OmittedExchanges, string[] ConsultableAgents);
public sealed record PackClaimCommand(string TurnId, string ClaimId);
public sealed record CompletePackTurn(string TurnId, string ClaimId, string Answer, string Status = "completed", string? Code = null, string? FailureType = null);
public sealed record ConsultPackAgent(string TurnId, string ClaimId, string Agent, string Question, string RequestKey);
public sealed record AskPackQuestion(string TurnId, string ClaimId, string Question, string[] Options);
public sealed record AnswerPackQuestion(string QuestionId, string Answer, string RequestKey);
public sealed record PackRoutine(string Id, string ThreadId, string Name, string Prompt, string Agent,
    string TimeZone, string LocalTime, int[] Days, bool Paused, DateTimeOffset Created, string? LastSlot = null,
    string? LastTurnId = null, int Failures = 0,
    [property: JsonIgnore(Condition = JsonIgnoreCondition.WhenWritingDefault)] bool OnSourceChange = false,
    [property: JsonIgnore(Condition = JsonIgnoreCondition.WhenWritingNull)] string? LastVerifiedSource = null,
    [property: JsonIgnore(Condition = JsonIgnoreCondition.WhenWritingNull)] string? ScheduleApproval = null,
    [property: JsonIgnore(Condition = JsonIgnoreCondition.WhenWritingNull)] DateTimeOffset? ScheduleApprovedAt = null);
public sealed record CreatePackRoutine(string Name, string Prompt, string Agent, string TimeZone,
    string LocalTime, int[] Days, bool Confirmed, bool OnSourceChange = false);
public sealed record PackTriggerDecision(string Id, string RoutineId, string ThreadId, string Origin, string? Slot,
    DateTimeOffset At, DateTimeOffset? ScheduledAt, string Owner, string AuthorizedBy, string? ScheduleApproval, DateTimeOffset? ScheduleApprovedAt,
    string Policy, string PolicyRevision, string Decision, string Reason, string WorkOutcome, string DeliveryOutcome,
    string? SourceRevision = null, string? TurnId = null, string? ExecutionId = null, string? RecheckedPolicyRevision = null);
public sealed record ReportPackRoutine(string TurnId, string ClaimId, string Outcome, string Summary);
public sealed record PackMaintenanceProposal(string Id, string ThreadId, string SourceTurnId,
    DateTimeOffset ExpiresAt, string Status = "pending", string? TurnId = null);
public sealed record ConfirmPackMaintenance(bool Confirmed);
public sealed record PackMaintenanceReceipt(CapabilityResult Plan, CapabilityResult? Cleanup);
