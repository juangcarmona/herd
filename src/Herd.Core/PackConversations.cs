using System.Text;
using System.Text.Json;
using System.Text.Json.Serialization;
using Herd.Contracts;

namespace Herd.Core;

public sealed class PackException(string code) : InvalidOperationException(code)
{
    public string Code { get; } = code;
}

// Only the trusted gateway owns this state. Every change is durable before workers can see it.
public sealed partial class PackConversations
{
    private const int ManagedTriggerSchema = 2;

    private sealed class Data
    {
        public Data() { }
        public int Version { get; set; } = 1;
        public List<PackThread> Threads { get; set; } = [];
        public List<PackTurn> Turns { get; set; } = [];
        public Dictionary<string, string> Requests { get; set; } = [];
        public List<PackRoutine> Routines { get; set; } = [];
        [JsonPropertyName("triggerDecisions"), JsonIgnore(Condition = JsonIgnoreCondition.WhenWritingNull)]
        public List<PackTriggerDecision>? StoredTriggerDecisions { get; set; }
        [JsonIgnore]
        public List<PackTriggerDecision> TriggerDecisions => StoredTriggerDecisions ?? [];
        public List<PackMaintenanceProposal> Maintenance { get; set; } = [];
    }
    private readonly StateStore store;
    private readonly ExecutionLedger ledger;
    private readonly RuntimeConfig config;
    private readonly Func<string, AgentDefinition?> definition;
    private readonly InferenceTelemetry? telemetry;
    private readonly object gate = new();
    private Data data;
    public PackProgress Progress { get; }
    public const string ConsultCapability = "agents.consult";
    public const string QuestionCapability = "operator.questions.ask";

    public PackConversations(StateStore store, ExecutionLedger ledger, RuntimeConfig config,
        Func<string, AgentDefinition?> definition, InferenceTelemetry? telemetry = null)
    {
        this.store = store; this.ledger = ledger; this.config = config; this.definition = definition;
        this.telemetry = telemetry;
        Progress = new PackProgress(store);
        data = store.Read("pack-conversations.json", new Data());
        if (data.Version is not (1 or ManagedTriggerSchema)) throw new PackException("unsupported-pack-schema");
        Change(d =>
        {
            foreach (var t in d.Turns.Where(t => t.Status == "running").ToArray())
            {
                var interrupted = t with { Status = "uncertain", Code = "restart-uncertain" };
                Replace(d, interrupted); SettleRoutine(d, interrupted);
                Message(d, t.ThreadId, "status", t.Agent, "Work was interrupted. Its outcome is uncertain; it was not replayed.", t.Id);
            }
            return true;
        });
    }

    public static void Validate(RuntimeConfig config)
    {
        if (config.Pack is not { } p) return;
        if (!Configuration.IsId(p.FirstResponder) || p.Grants is null || p.Grants.Length > 64 ||
            p.Grants.Any(g => g is null || !Configuration.IsId(g.Sender) || !Configuration.IsId(g.Recipient) || g.Sender == g.Recipient ||
                !config.Principals.Any(x => x.Kind == "agent" && x.Name == g.Sender) ||
                !config.Principals.Any(x => x.Kind == "agent" && x.Name == g.Recipient)) ||
            p.Grants.Distinct().Count() != p.Grants.Length ||
            p.Enabled && !config.Principals.Any(x => x.Kind == "agent" && x.Name == p.FirstResponder))
            throw new InvalidDataException("Invalid independent pack communication configuration.");
        if (p.TimeZone is not null)
            try { TimeZoneInfo.FindSystemTimeZoneById(p.TimeZone); }
            catch (Exception ex) when (ex is TimeZoneNotFoundException or InvalidTimeZoneException)
            { throw new InvalidDataException("Invalid official pack timezone."); }
        if (p.RoutinesEnabled && p.TimeZone is null) throw new InvalidDataException("Explicit pack timezone required for routines.");
    }

    public object Status() => new { enabled = config.Pack?.Enabled == true, firstResponder = config.Pack?.FirstResponder,
        timeZone = config.Pack?.TimeZone, routinesEnabled = config.Pack?.RoutinesEnabled == true,
        privacy = "shared-trusted-operator-workspace" };

    public PackThread[] Threads() { lock (gate) return data.Threads.OrderByDescending(t => t.Created).ToArray(); }
    public object Get(string id)
    {
        lock (gate)
        {
            var turns = data.Turns.Where(t => t.ThreadId == id).ToArray();
            var executions = turns.SelectMany(t => t.Executions ?? (t.Ticket is null ? [] : [t.Ticket]))
                .Select(ticket => ticket.ExecutionId).ToHashSet();
            var agents = turns.Select(t => t.Agent).Distinct().ToArray();
            var activity = agents.SelectMany(agent => store.AuditTail(agent)).Where(e => executions.Contains(e.Execution))
                .OrderBy(e => e.Timestamp).TakeLast(100).Select(e => new TaskActivity(e.Principal, e.Capability,
                    e.Code + " · " + e.Decision, e.Timestamp)).ToArray();
            var samples = agents.SelectMany(agent => telemetry?.Read(agent) ?? []).Where(s => executions.Contains(s.ExecutionId)).ToArray();
            var routines = data.Routines.Where(r => r.ThreadId == id).ToArray();
            var managedTriggers = routines.Where(r => r.OnSourceChange).Select(r => TriggerStatus(data, r, DateTimeOffset.UtcNow)).ToArray();
            return new { thread = Thread(data, id), turns, routines, managedTriggers,
                triggerDecisions = data.TriggerDecisions.Where(r => r.ThreadId == id).TakeLast(64).ToArray(),
                cycles = Progress.Read(id), maintenance = data.Maintenance.Where(m => m.ThreadId == id).Select(m =>
                    m.Status == "pending" && m.ExpiresAt <= DateTimeOffset.UtcNow ? m with { Status = "expired" } : m).ToArray(), activity,
                usage = new { modelRequests = samples.Length,
                    totalTokens = samples.Length > 0 && samples.All(s => s.TotalTokens is not null) ? samples.Sum(s => s.TotalTokens) : null,
                    meaning = "Measured retained samples across this conversation's execution attempts; missing usage is unknown." } };
        }
    }
    public PackModelCycle? BeginModel(Principal caller, string execution)
    {
        lock (gate)
        {
            var turn = data.Turns.SingleOrDefault(t => t.Status == "running" && t.Agent == caller.Name &&
                t.Ticket?.ExecutionId == execution);
            return caller.Kind == "agent" && turn is not null && ledger.Get(execution, caller.Name) is not null
                ? Progress.Begin(turn, execution) : null;
        }
    }

    public PackThread Create(CreatePackThread command) => Change(d =>
    {
        Enabled(); Text(command.Title, 160); Key(command.RequestKey);
        var key = "thread:" + command.RequestKey;
        if (d.Requests.TryGetValue(key, out var existing))
        {
            var old = Thread(d, existing);
            if (old.Title != command.Title) throw new PackException("request-key-conflict");
            return old;
        }
        if (d.Threads.Count >= 128) throw new PackException("conversation-capacity");
        var thread = new PackThread(Id(), command.Title, DateTimeOffset.UtcNow, 0, []);
        d.Threads.Add(thread); d.Requests[key] = thread.Id; return thread;
    });

    public PackTurn Send(string threadId, SendPackMessage command) => Change(d =>
    {
        Enabled(); var thread = Thread(d, threadId); Text(command.Message, 4096); Key(command.RequestKey);
        var key = "message:" + threadId + ":" + command.RequestKey;
        if (d.Requests.TryGetValue(key, out var previous))
        {
            var old = Turn(d, previous);
            if (d.Requests.GetValueOrDefault("fingerprint:" + key) != StateStore.Digest(JsonSerializer.Serialize(command, Wire.Json)))
                throw new PackException("request-key-conflict");
            return old;
        }
        var agent = command.Agent ?? config.Pack!.FirstResponder;
        if (definition(agent) is null || !config.Principals.Any(p => p.Kind == "agent" && p.Name == agent))
            throw new PackException("unknown-agent");
        var active = d.Turns.Where(t => t.ThreadId == thread.Id && t.ParentId is null && Active(t)).ToArray();
        if (command.BusyAction is not ("queue" or "stop" or "steer")) throw new PackException("invalid-busy-action");
        if (command.BusyAction == "steer")
        {
            var current = active.LastOrDefault(t => t.Agent == agent && t.Status == "running") ?? throw new PackException("no-turn-to-steer");
            if (current.IsRoutine || current.MaintenanceId is not null) throw new PackException("fixed-work-cannot-be-steered");
            if ((current.Steering?.Length ?? 0) >= 8) throw new PackException("steering-capacity");
            var steered = current with { Steering = [..current.Steering ?? [], command.Message] };
            Replace(d, steered); Message(d, thread.Id, "steer", null, command.Message, current.Id);
            d.Requests[key] = current.Id;
            d.Requests["fingerprint:" + key] = StateStore.Digest(JsonSerializer.Serialize(command, Wire.Json)); return steered;
        }
        if (command.BusyAction == "stop") foreach (var turn in active) CancelInside(d, turn);
        if (d.Turns.Count >= 2000) throw new PackException("turn-capacity");
        var next = new PackTurn(Id(), thread.Id, agent, command.Message, command.RequestKey, "queued",
            DateTimeOffset.UtcNow, DateTimeOffset.UtcNow.AddMinutes(30));
        d.Turns.Add(next); d.Requests[key] = next.Id;
        d.Requests["fingerprint:" + key] = StateStore.Digest(JsonSerializer.Serialize(command, Wire.Json));
        Message(d, thread.Id, "user", null, command.Message, next.Id);
        return next;
    });

    public void Reset(string threadId) => Change(d =>
    {
        var t = Thread(d, threadId);
        if (d.Turns.Any(x => x.ThreadId == t.Id && Active(x))) throw new PackException("conversation-busy");
        d.Maintenance = d.Maintenance.Select(m => m.ThreadId == threadId && m.Status == "pending"
            ? m with { Status = "cancelled" } : m).ToList();
        d.Threads[d.Threads.FindIndex(x => x.Id == t.Id)] = t with { ContextStart = t.Messages.Length };
        Message(d, threadId, "status", null, "Earlier exchanges will not be used as model context.", null); return true;
    });

    public PackWork? Claim(Principal caller, AgentDefinition agent)
    {
        Enabled(); Authenticate(caller, agent);
        lock (gate)
            if (!data.Turns.Any(t => t.Agent == caller.Name && t.Status == "queued") &&
                !data.Turns.Any(Expired)) return null;
        return Change<PackWork?>(d =>
    {
        Enabled(); Authenticate(caller, agent);
        if (ledger.IsBusy(caller.Name)) return null;
        foreach (var expired in d.Turns.Where(Expired).ToArray())
        {
            var terminal = expired with { Status = expired.MaintenanceId is not null && expired.Ticket is not null
                ? "uncertain" : "expired", Code = "deadline-exceeded" };
            Replace(d, terminal); SettleRoutine(d, terminal); WakeParent(d, terminal);
            if (expired.Ticket is { } oldTicket) ledger.Close(oldTicket.ExecutionId, expired.Agent);
            Message(d, expired.ThreadId, "status", expired.Agent, "The task expired before it could finish.", expired.Id);
        }
        var turn = d.Turns.FirstOrDefault(t => t.Agent == caller.Name && t.Status == "queued" &&
            (t.ParentId is not null || !d.Turns.TakeWhile(other => other.Id != t.Id).Any(other => other.ThreadId == t.ThreadId &&
                other.ParentId is null && Active(other))));
        if (turn is null) return null;
        if (RejectRevokedManagedWork(d, turn)) return null;
        var ticket = ledger.Begin(caller, agent, "pack-" + turn.Id + "-" + turn.Attempt, turn.Deadline);
        turn = turn with { Status = "running", ClaimId = Id(), Ticket = ticket, Deadline = ticket.Deadline, Attempt = turn.Attempt + 1,
            Executions = [..turn.Executions ?? [], ticket] };
        Replace(d, turn); RecordManagedClaim(d, turn);
        Message(d, turn.ThreadId, "activity", caller.Name, "Working on the conversation.", turn.Id);
        foreach (var skill in RuntimeSkillCatalog.Resolve(config, agent.Skills).Where(skill => skill.Required))
            Message(d, turn.ThreadId, "guidance", caller.Name, "Required guidance bound for native model requests: " + skill.Name + " " + skill.Version + " · " + skill.Sha256, turn.Id);
        var thread = Thread(d, turn.ThreadId);
        var precedingRoots = d.Turns.TakeWhile(t => t.Id != turn.Id).Where(t => t.ParentId is null)
            .Select(t => t.Id).Append(turn.Id).ToHashSet();
        var allowedTurns = d.Turns.Where(t => precedingRoots.Contains(t.Id) ||
            t.ParentId is { } parent && precedingRoots.Contains(parent)).Select(t => t.Id).ToHashSet();
        var eligible = thread.Messages.Skip(thread.ContextStart)
            .Where(m => turn.ParentId is null || m.TurnId == turn.Id)
            .Where(m => m.TurnId is null || allowedTurns.Contains(m.TurnId))
            .Where(m => m.Kind is "user" or "answer" or "steer" or "question" or "choice" or "routine").ToArray();
        HashSet<string> included = []; int bytes = 0;
        var exchanges = eligible.Select((message, index) => (message, index)).GroupBy(x => x.message.TurnId ?? x.message.Id)
            .OrderByDescending(group => group.Max(x => x.index)).ToArray();
        foreach (var exchange in exchanges)
        {
            var size = exchange.Sum(x => Encoding.UTF8.GetByteCount(x.message.Text));
            if (bytes + size > 20000) break; // Omit whole exchanges; the retained answer is untouched.
            included.Add(exchange.Key); bytes += size;
        }
        var context = eligible.Where(message => included.Contains(message.TurnId ?? message.Id))
            .Select(message => new PackContextMessage(message.Kind, message.Agent, message.Text)).ToArray();
        var consultable = turn.ParentId is null && !turn.IsRoutine ? Eligible(caller, agent) : [];
        return new PackWork(turn, context, exchanges.Length - included.Count, consultable);
        });
    }

    public PackTurn Complete(Principal p, CompletePackTurn command) => Change(d =>
    {
        var t = Owned(d, p, command.TurnId, command.ClaimId);
        if (command.FailureType is not (null or "transport" or "model-response" or "cancelled" or "json" or "io" or "arguments" or "operation"))
            throw new PackException("invalid-failure-type");
        if (t.MaintenanceId is not null && command.Status is not ("failed" or "uncertain"))
            throw new PackException("maintenance-receipt-required");
        if (command.Status is not ("completed" or "partial" or "failed" or "uncertain")) throw new PackException("invalid-result-status");
        if (command.Status is "completed" or "partial") Text(command.Answer, 1024 * 1024);
        if (t.Status != "running") throw new PackException("claim-not-running");
        if ((t.Steering?.Length ?? 0) > 0) throw new PackException("steering-pending");
        t = t with { Status = command.Status, Answer = command.Answer, Code = command.Code,
            Outcome = t.IsRoutine && (!t.HasRead || t.ReadUnavailable || t.Outcome is null) ? "unavailable" : t.Outcome };
        if (t.Outcome == "unavailable" && d.TriggerDecisions.Any(decision => decision.TurnId == t.Id))
            t = t with { Answer = "The verified conference evidence was unavailable for this check.", Summary = null };
        Replace(d, t); Message(d, t.ThreadId, "answer", t.Agent,
            string.IsNullOrWhiteSpace(t.Answer) ? "Work ended without a retained answer." : t.Answer, t.Id);
        if (command.Status is "uncertain" or "failed" && t.Ticket is { } ticket)
            store.Audit(p.Name, ticket.ExecutionId, "pack.complete", Decision.ExecutionFailed,
                Configuration.IsId(command.Code) ? command.Code! : "worker-failed", t.Id, errorType: command.FailureType);
        WakeParent(d, t); SettleRoutine(d, t); return t;
    });

    public PackTurn Consult(Principal caller, AgentDefinition agent, ConsultPackAgent command) => Change(d =>
    {
        Text(command.Question, 4096); Key(command.RequestKey);
        var parent = Owned(d, caller, command.TurnId, command.ClaimId);
        if (parent.Status != "running" || parent.ParentId is not null || parent.IsRoutine ||
            !Eligible(caller, agent).Contains(command.Agent)) throw new PackException("consultation-denied");
        var key = "consult:" + parent.Id + ":" + command.RequestKey;
        if (d.Requests.TryGetValue(key, out var existing))
        {
            var prior = Turn(d, existing);
            if (prior.Agent != command.Agent || prior.Prompt != command.Question) throw new PackException("request-key-conflict");
            return prior;
        }
        if (d.Turns.Count >= 2000 || d.Turns.Count(t => t.ParentId == parent.Id) >= 3) throw new PackException("consultation-capacity");
        if (!ledger.Charge(parent.Ticket!.ExecutionId, caller, agent)) throw new PackException("execution-budget");
        var child = new PackTurn(Id(), parent.ThreadId, command.Agent, command.Question, command.RequestKey,
            "queued", DateTimeOffset.UtcNow, parent.Ticket.Deadline, parent.Id, IsRoutine: parent.IsRoutine, RoutineId: parent.RoutineId);
        d.Turns.Add(child); d.Requests[key] = child.Id;
        Message(d, parent.ThreadId, "consult", caller.Name, "Consulting " + command.Agent + ": " + command.Question, child.Id);
        return child;
    });

    public PackTurn Inspect(Principal p, string turnId)
    {
        lock (gate)
        {
            var t = Turn(data, turnId);
            if (p.Kind != "agent" || t.Agent != p.Name &&
                !(t.ParentId is { } parent && Turn(data, parent).Agent == p.Name)) throw new PackException("turn-access-denied");
            return t;
        }
    }

    public PackTurn Ask(Principal caller, AgentDefinition agent, AskPackQuestion command) => Change(d =>
    {
        var t = Owned(d, caller, command.TurnId, command.ClaimId);
        if (!Permitted(caller, agent, QuestionCapability, "conversations") || t.Status != "running" || t.IsRoutine)
            throw new PackException("question-denied");
        Text(command.Question, 1000);
        if (command.Options is not { Length: >= 2 and <= 6 } || command.Options.Distinct(StringComparer.Ordinal).Count() != command.Options.Length)
            throw new PackException("invalid-question-options");
        foreach (var option in command.Options) Text(option, 240);
        if (!ledger.Charge(t.Ticket!.ExecutionId, caller, agent)) throw new PackException("execution-budget");
        var question = new PackQuestion(Id(), command.Question, command.Options, DateTimeOffset.UtcNow.AddMinutes(30));
        t = t with { Status = "waiting-user", Question = question, Deadline = question.ExpiresAt };
        Replace(d, t); Message(d, t.ThreadId, "question", t.Agent, question.Text, t.Id); return t;
    });

    public PackTurn Answer(string threadId, AnswerPackQuestion command) => Change(d =>
    {
        Key(command.RequestKey); Thread(d, threadId);
        var t = d.Turns.SingleOrDefault(t => t.ThreadId == threadId && t.Question?.Id == command.QuestionId)
            ?? throw new PackException("question-not-found");
        var q = t.Question!;
        if (q.Answer is not null)
        {
            if (q.Answer != command.Answer) throw new PackException("question-answer-conflict");
            return t;
        }
        if (t.Status != "waiting-user" || q.ExpiresAt <= DateTimeOffset.UtcNow) throw new PackException("question-no-longer-waiting");
        Text(command.Answer, 1000);
        t = t with { Status = "queued", Question = q with { Answer = command.Answer }, ClaimId = null, Ticket = null,
            Deadline = DateTimeOffset.UtcNow.AddMinutes(30) };
        Replace(d, t); Message(d, threadId, "choice", null, command.Answer, t.Id); return t;
    });

    public string[] TakeSteering(Principal p, PackClaimCommand command) => Change(d =>
    {
        var t = Owned(d, p, command.TurnId, command.ClaimId);
        var messages = t.Steering ?? []; Replace(d, t with { Steering = [] }); return messages;
    });

    public PackTurn WaitForSpecialist(Principal p, PackClaimCommand command) => Change(d =>
    {
        var t = Owned(d, p, command.TurnId, command.ClaimId);
        if (t.Status != "running") throw new PackException("claim-not-running");
        // The operator may have answered, or the child may have finished, since
        // the worker observed it. Keep the current run in that case.
        if (!d.Turns.Any(c => c.ParentId == t.Id && c.Status == "waiting-user")) return t;
        t = t with { Status = "waiting-specialist", Deadline = DateTimeOffset.UtcNow.AddMinutes(30) };
        Replace(d, t); return t;
    });

    public void Cancel(string threadId, string turnId) => Change(d =>
    { var t = Turn(d, turnId); if (t.ThreadId != threadId) throw new PackException("turn-not-found"); CancelInside(d, t); return true; });

    private void CancelInside(Data d, PackTurn t)
    {
        foreach (var current in d.Turns.Where(x => x.Id == t.Id || x.ParentId == t.Id).ToArray())
            if (Active(current))
            {
                var cancelled = current with { Status = current.MaintenanceId is not null && current.Ticket is not null
                    ? "uncertain" : "cancelled", Code = "operator-cancelled" };
                Replace(d, cancelled);
                RecordManagedOutcome(d, cancelled, "pack-status");
                if (current.Ticket is { } ticket) ledger.Close(ticket.ExecutionId, current.Agent);
            }
        Message(d, t.ThreadId, "status", t.Agent, "Work cancelled. An upstream computation may still be stopping.", t.Id);
        WakeParent(d, Turn(d, t.Id));
    }

    private static void WakeParent(Data d, PackTurn child)
    {
        if (child.ParentId is not { } parentId) return;
        var parent = Turn(d, parentId);
        if (parent.Status == "waiting-specialist")
            Replace(d, parent with { Status = "queued", ClaimId = null, Ticket = null,
                Deadline = DateTimeOffset.UtcNow.AddMinutes(30) });
    }

    private string[] Eligible(Principal caller, AgentDefinition agent) =>
        Permitted(caller, agent, ConsultCapability, "specialists")
            ? (config.Pack?.Grants ?? []).Where(g => g.Sender == caller.Name && definition(g.Recipient) is not null)
                .Select(g => g.Recipient).ToArray() : [];
    private static bool Permitted(Principal p, AgentDefinition a, string capability, string resource) =>
        p.Kind == "agent" && p.Name == a.Name && a.RequestedCapabilities.Contains(capability) &&
        a.Nodes.Contains("bastion") && p.Grants.Any(g => g.Capability == capability && g.Node == "bastion" && g.Resource == resource && !g.ApprovalRequired);
    private static void Authenticate(Principal p, AgentDefinition a)
    { if (p.Kind != "agent" || p.Name != a.Name) throw new PackException("agent-identity-required"); }
    private PackTurn Owned(Data d, Principal p, string id, string claim)
    {
        var t = Turn(d, id);
        if (p.Kind != "agent" || t.Agent != p.Name || t.ClaimId != claim || t.Ticket is null ||
            ledger.Get(t.Ticket.ExecutionId, p.Name) is null) throw new PackException("claim-denied");
        return t;
    }
    private void Enabled() { if (config.Pack?.Enabled != true) throw new PackException("pack-disabled"); }
    private static bool Active(PackTurn t) => t.Status is "queued" or "running" or "waiting-user" or "waiting-specialist";
    private bool Expired(PackTurn t) => Active(t) && (t.Deadline <= DateTimeOffset.UtcNow ||
        t.Status == "running" && t.Ticket is { } ticket && ledger.Get(ticket.ExecutionId, t.Agent) is null);
    private static string Id() => Guid.NewGuid().ToString("N");
    private static void Text(string text, int maximum)
    { if (string.IsNullOrWhiteSpace(text) || text.Length > maximum || text.Contains('\0')) throw new PackException("invalid-message"); }
    private static void Key(string key) { if (!Configuration.IsId(key)) throw new PackException("invalid-request-key"); }
    private static PackThread Thread(Data d, string id) => d.Threads.SingleOrDefault(t => t.Id == id) ?? throw new PackException("thread-not-found");
    private static PackTurn Turn(Data d, string id) => d.Turns.SingleOrDefault(t => t.Id == id) ?? throw new PackException("turn-not-found");
    private static void Replace(Data d, PackTurn turn) => d.Turns[d.Turns.FindIndex(t => t.Id == turn.Id)] = turn;
    private static void Message(Data d, string threadId, string kind, string? agent, string text, string? turnId)
    {
        var t = Thread(d, threadId);
        if (t.Messages.Length >= 4000) throw new PackException("message-capacity");
        d.Threads[d.Threads.FindIndex(x => x.Id == threadId)] = t with {
            Messages = [..t.Messages, new PackMessage(Id(), kind, agent, text, DateTimeOffset.UtcNow, turnId)] };
    }
    private T Change<T>(Func<Data, T> action)
    {
        lock (gate)
        {
            var before = JsonSerializer.Serialize(data, Wire.Json);
            var next = Wire.Parse<Data>(before);
            var result = action(next);
            if (JsonSerializer.Serialize(next, Wire.Json) == before) return result;
            store.Write("pack-conversations.json", next);
            data = next; return result;
        }
    }
}
