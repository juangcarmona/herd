using System.Text.Json;
using Herd.Contracts;
using Herd.Core;

int checks = 0;
if (!OperatingSystem.IsLinux()) throw new PlatformNotSupportedException("Linux gateway qualification required.");
void Check(bool condition, string message) { checks++; if (!condition) throw new Exception(message); }
void Reject(Action action, string message)
{
    checks++;
    try { action(); } catch (PackException) { return; }
    throw new Exception(message);
}
var root = Path.GetFullPath(args.Length > 0 ? args[0] : ".");
var directory = Path.Combine(Path.GetTempPath(), "herd-pack-" + Guid.NewGuid().ToString("N"));
Directory.CreateDirectory(directory);
try
{
    var config = Wire.Parse<RuntimeConfig>(File.ReadAllText(Path.Combine(root, "config/runtime.example.json")));
    var owl = new AgentDefinition("herd/v1", "owl", "instructions.md", "local", ["bastion"],
        [PackConversations.ConsultCapability, PackConversations.QuestionCapability], new(MaxRunsPerHour: 120));
    var shepherd = owl with { Name = "shepherd", RequestedCapabilities = [PackConversations.QuestionCapability, "system.health.read"] };
    var principals = new[] {
        new Principal(62005, "owl", "agent", [new(PackConversations.ConsultCapability, "bastion", "specialists"),
            new(PackConversations.QuestionCapability, "bastion", "conversations")], ["bastion"]),
        new Principal(62004, "shepherd", "agent", [new(PackConversations.QuestionCapability, "bastion", "conversations")], ["bastion"]),
        new Principal(62006, "other", "agent", [], ["bastion"]) };
    config = config with { StateDirectory = directory, Principals = principals,
        Pack = new(true, "owl", [new("owl", "shepherd")], "Europe/Madrid") };
    PackConversations.Validate(config);
    using var store = new StateStore(directory);
    var ledger = new ExecutionLedger(store);
    AgentDefinition? Definition(string name) => name == "owl" ? owl : name == "shepherd" ? shepherd : null;
    var pack = new PackConversations(store, ledger, config, Definition);
    var thread = pack.Create(new("Home", "thread-home"));
    Check(pack.Create(new("Home", "thread-home")).Id == thread.Id, "thread replay duplicated history");
    Reject(() => pack.Create(new("Different", "thread-home")), "thread key reused for different content");
    var sent = pack.Send(thread.Id, new("How is the living room?", "question-one"));
    Check(pack.Send(thread.Id, new(sent.Prompt, "question-one")).Id == sent.Id, "message replay duplicated work");
    Reject(() => pack.Send(thread.Id, new("Changed", "question-one")), "message key conflict ignored");
    var parent = pack.Claim(principals[0], owl)!;
    Check(parent.Turn.Agent == "owl" && parent.ConsultableAgents.SequenceEqual(["shepherd"]), "default speaker or directory wrong");
    Check(pack.Claim(principals[0], owl) is null, "busy agent claimed twice");
    Reject(() => pack.Consult(principals[0], owl, new(sent.Id, parent.Turn.ClaimId!, "other", "Read", "consult-denied")), "ungranted consultation admitted");
    var child = pack.Consult(principals[0], owl, new(sent.Id, parent.Turn.ClaimId!, "shepherd", "Read the living room", "consult-one"));
    Check(pack.Consult(principals[0], owl, new(sent.Id, parent.Turn.ClaimId!, "shepherd", child.Prompt, "consult-one")).Id == child.Id, "consult replay duplicated work");
    var recipient = pack.Claim(principals[1], shepherd)!;
    Check(recipient.Turn.Id == child.Id && recipient.ConsultableAgents.Length == 0, "recipient identity or consultation depth wrong");
    Reject(() => pack.Inspect(principals[2], child.Id), "unrelated principal read specialist task");
    Reject(() => pack.Complete(principals[0], new(child.Id, recipient.Turn.ClaimId!, "Forged answer")), "parent impersonated specialist");
    var asked = pack.Ask(principals[1], shepherd, new(child.Id, recipient.Turn.ClaimId!, "Which sensor?", ["Window", "Door"]));
    ledger.Close(recipient.Turn.Ticket!.ExecutionId, "shepherd");
    pack.WaitForSpecialist(principals[0], new(sent.Id, parent.Turn.ClaimId!));
    ledger.Close(parent.Turn.Ticket!.ExecutionId, "owl");
    Check(asked.Status == "waiting-user", "question not retained as waiting");
    var resumed = pack.Answer(thread.Id, new(asked.Question!.Id, "Window", "answer-one"));
    Check(pack.Answer(thread.Id, new(asked.Question.Id, "Window", "answer-one")).Id == resumed.Id, "answer replay duplicated work");
    Reject(() => pack.Answer(thread.Id, new(asked.Question.Id, "Door", "answer-two")), "conflicting answer changed choice");
    var continued = pack.Claim(principals[1], shepherd)!;
    Check(continued.Context.Any(c => c.Kind == "choice" && c.Text == "Window"), "continuation lost chosen sensor");
    pack.Complete(principals[1], new(child.Id, continued.Turn.ClaimId!, "Fixture: 21.4 C; source sample time unknown."));
    ledger.Close(continued.Turn.Ticket!.ExecutionId, "shepherd");
    var returned = pack.Claim(principals[0], owl)!;
    Check(returned.Turn.Id == sent.Id && returned.Context.Any(c => c.Agent == "shepherd" && c.Text.Contains("21.4")), "parent did not resume with attributed specialist evidence");
    pack.Complete(principals[0], new(sent.Id, returned.Turn.ClaimId!, "Shepherd reports 21.4 C in this fixture."));
    ledger.Close(returned.Turn.Ticket!.ExecutionId, "owl");
    var followup = pack.Send(thread.Id, new("And humidity?", "question-two"));
    var following = pack.Claim(principals[0], owl)!;
    Check(following.Context.Any(c => c.Text.Contains("Which sensor")) && following.Context.Any(c => c.Text.Contains("21.4")), "follow-up context lost exchange");
    var correction = new SendPackMessage("Use the study instead", "steer-one", BusyAction: "steer");
    pack.Send(thread.Id, correction);
    Check(pack.Send(thread.Id, correction).Id == followup.Id, "steer replay did not resolve to same turn");
    Reject(() => pack.Complete(principals[0], new(followup.Id, following.Turn.ClaimId!, "Old answer")), "pending steering lost at completion");
    Check(pack.TakeSteering(principals[0], new(followup.Id, following.Turn.ClaimId!)).SequenceEqual([correction.Message]), "correction was not consumed once");
    Check(pack.TakeSteering(principals[0], new(followup.Id, following.Turn.ClaimId!)).Length == 0, "correction repeated");
    pack.Complete(principals[0], new(followup.Id, following.Turn.ClaimId!, "Study result unavailable.", "partial"));
    ledger.Close(following.Turn.Ticket!.ExecutionId, "owl");
    pack.Reset(thread.Id);
    pack.Send(thread.Id, new("Start fresh", "question-reset"));
    var fresh = pack.Claim(principals[0], owl)!;
    Check(fresh.Context.Length == 1 && fresh.Context[0].Text == "Start fresh", "context reset reused earlier exchanges");
    pack.Cancel(thread.Id, fresh.Turn.Id);
    Check(ledger.Get(fresh.Turn.Ticket!.ExecutionId, "owl") is null, "cancel kept an active run");
    Reject(() => pack.Complete(principals[0], new(fresh.Turn.Id, fresh.Turn.ClaimId!, "Late answer")), "cancelled worker overwrote terminal state");
    pack.Send(thread.Id, new("Interrupted work", "question-crash"));
    var crashed = pack.Claim(principals[0], owl)!;
    var recoveredLedger = new ExecutionLedger(store);
    var recovered = new PackConversations(store, recoveredLedger, config, Definition);
    var detail = JsonSerializer.SerializeToElement(recovered.Get(thread.Id), Wire.Json);
    Check(detail.GetProperty("turns").EnumerateArray().Single(t => t.GetProperty("id").GetString() == crashed.Turn.Id)
        .GetProperty("status").GetString() == "uncertain", "restart replayed or completed interrupted work");
    Check(recovered.Claim(principals[0], owl) is null, "uncertain work was automatically replayed");
    Check(detail.GetProperty("thread").GetProperty("messages").EnumerateArray().Any(m => m.GetProperty("text").GetString()!.Contains("21.4")), "context reset erased retained original answer");
    Check(File.GetUnixFileMode(Path.Combine(directory, "pack-conversations.json")) == (UnixFileMode.UserRead | UnixFileMode.UserWrite), "public conversation storage not private");
    var queueThread = recovered.Create(new("Queue isolation", "queue-thread"));
    var firstQueued = recovered.Send(queueThread.Id, new("Only read the study", "queue-first"));
    var secondQueued = recovered.Send(queueThread.Id, new("Instead use the kitchen", "queue-second"));
    var queuedClaim = recovered.Claim(principals[0], owl)!;
    Check(queuedClaim.Turn.Id == firstQueued.Id && !queuedClaim.Context.Any(c => c.Text.Contains("kitchen")), "later queued prompt implicitly steered earlier work");
    Check(queuedClaim.Turn.Deadline == queuedClaim.Turn.Ticket!.Deadline, "running deadline exceeded authenticated execution deadline");
    recoveredLedger.Close(queuedClaim.Turn.Ticket.ExecutionId, "owl");
    var nextQueued = recovered.Claim(principals[0], owl)!;
    Check(nextQueued.Turn.Id == secondQueued.Id && recovered.Inspect(principals[0], firstQueued.Id).Status == "expired", "closed execution left its conversation blocked");
    var quickChild = recovered.Consult(principals[0], owl, new(nextQueued.Turn.Id, nextQueued.Turn.ClaimId!, "shepherd", "Clarify the room", "quick-child"));
    var quickClaim = recovered.Claim(principals[1], shepherd)!;
    var quickQuestion = recovered.Ask(principals[1], shepherd, new(quickChild.Id, quickClaim.Turn.ClaimId!, "Which room?", ["Study", "Kitchen"]));
    recoveredLedger.Close(quickClaim.Turn.Ticket!.ExecutionId, "shepherd");
    recovered.Answer(queueThread.Id, new(quickQuestion.Question!.Id, "The upstairs reading room", "quick-answer"));
    Check(recovered.WaitForSpecialist(principals[0], new(nextQueued.Turn.Id, nextQueued.Turn.ClaimId!)).Status == "running", "quick free-text answer interrupted the parent");
    var quickResumed = recovered.Claim(principals[1], shepherd)!;
    Check(quickResumed.Context.Any(c => c.Text == "The upstairs reading room"), "free-text clarification lost on resumption");
    var anotherQuestion = recovered.Ask(principals[1], shepherd, new(quickChild.Id, quickResumed.Turn.ClaimId!, "Which floor?", ["Upstairs", "Downstairs"]));
    recoveredLedger.Close(quickResumed.Turn.Ticket!.ExecutionId, "shepherd");
    recovered.WaitForSpecialist(principals[0], new(nextQueued.Turn.Id, nextQueued.Turn.ClaimId!));
    recoveredLedger.Close(nextQueued.Turn.Ticket!.ExecutionId, "owl");
    recovered.Cancel(queueThread.Id, quickChild.Id);
    var afterChildCancelled = recovered.Claim(principals[0], owl)!;
    Check(afterChildCancelled.Turn.Id == nextQueued.Turn.Id, "cancelling the specialist left the parent waiting");
    recovered.Cancel(queueThread.Id, afterChildCancelled.Turn.Id);
    var routineConfig = config with { Pack = config.Pack! with { RoutinesEnabled = true } };
    var routines = new PackConversations(store, recoveredLedger, routineConfig, Definition);
    var routineThread = routines.Create(new("Morning", "morning-thread"));
    var schedule = new CreatePackRoutine("Morning health", "Read host health; report changes only.", "shepherd",
        "Europe/Madrid", "09:00", [0, 1, 2, 3, 4, 5, 6], false);
    Reject(() => routines.CreateRoutine(routineThread.Id, schedule), "unconfirmed routine created");
    Reject(() => routines.CreateRoutine(routineThread.Id, schedule with { Confirmed = true, Agent = "owl" }), "routine received consultation authority");
    var routine = routines.CreateRoutine(routineThread.Id, schedule with { Confirmed = true });
    var tomorrow = DateOnly.FromDateTime(TimeZoneInfo.ConvertTime(DateTimeOffset.UtcNow, TimeZoneInfo.FindSystemTimeZoneById("Europe/Madrid")).DateTime).AddDays(1);
    var due = PackConversations.Slot(tomorrow, new TimeOnly(9, 0), TimeZoneInfo.FindSystemTimeZoneById("Europe/Madrid"));
    Check(routines.TickRoutines(due) == 1 && routines.TickRoutines(due) == 0, "routine slot duplicated or missed");
    var occurrence = routines.Claim(principals[1], shepherd)!;
    Check(occurrence.Turn.IsRoutine, "scheduled work lost routine origin");
    Reject(() => routines.Ask(principals[1], shepherd, new(occurrence.Turn.Id, occurrence.Turn.ClaimId!, "Choose", ["A", "B"])), "unattended routine asked a person");
    var reported = routines.ReportRoutine(principals[1], new(occurrence.Turn.Id, occurrence.Turn.ClaimId!, "no-news", "No changes"));
    Check(reported.Outcome == "unavailable", "no source read was treated as no-news");
    var unavailable = routines.Complete(principals[1], new(occurrence.Turn.Id, occurrence.Turn.ClaimId!, "No verified source reading."));
    recoveredLedger.Close(occurrence.Turn.Ticket!.ExecutionId, "shepherd");
    Check(unavailable.Outcome == "unavailable", "completion lost unavailable outcome");
    var manual = routines.RunRoutineNow(routineThread.Id, routine.Id, "manual-once");
    Check(routines.RunRoutineNow(routineThread.Id, routine.Id, "manual-once").Id == manual.Id, "manual routine replay duplicated turn");
    var reading = routines.Claim(principals[1], shepherd)!;
    var sourceRequest = new CapabilityRequest(reading.Turn.Ticket!.ExecutionId, "system.health.read", "bastion", "host",
        JsonSerializer.SerializeToElement(new { }), "pack-test", "read-once", reading.Turn.Ticket.Deadline, []);
    Check(!routines.BeforeTool(principals[1], sourceRequest with { Capability = "simulation.incident.resolve" }), "routine permitted a write-like operation");
    routines.ToolCompleted(principals[1], sourceRequest, new(Decision.Executed, "adapter-completed", JsonSerializer.SerializeToElement(new { status = "available" })));
    Check(routines.ReportRoutine(principals[1], new(reading.Turn.Id, reading.Turn.ClaimId!, "no-news", "Source read; no changes.")).Outcome == "no-news", "verified read could not report no-news");
    routines.Complete(principals[1], new(reading.Turn.Id, reading.Turn.ClaimId!, "No change in the owned fixture."));
    recoveredLedger.Close(reading.Turn.Ticket.ExecutionId, "shepherd");
    Check(PackConversations.Slot(new(2026, 3, 29), new(2, 30), TimeZoneInfo.FindSystemTimeZoneById("Europe/Madrid")) == DateTimeOffset.Parse("2026-03-29T01:00:00Z"), "spring gap did not move to first valid minute");
    Check(PackConversations.Slot(new(2026, 10, 25), new(2, 30), TimeZoneInfo.FindSystemTimeZoneById("Europe/Madrid")) == DateTimeOffset.Parse("2026-10-25T00:30:00Z"), "autumn slot did not choose first occurrence");
    ManagedTriggerChecks.Run(config, Path.Combine(directory, "managed-triggers"), Check);
    MaintenanceChecks.Run(root, Path.Combine(directory, "maintenance"));
    await StreamChecks.Run();
    Console.WriteLine($"PASS: {checks} pack conversation assertions; identity, consultation, clarification, context, steering, cancellation and restart.");
}
finally { Directory.Delete(directory, true); }
