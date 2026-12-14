using Herd.Contracts;
using Microsoft.Data.Sqlite;
using System.Text;
using System.Text.Json;

namespace Herd.Core;

public sealed class CollaborationException(string code) : InvalidOperationException(code)
{
    public string Code { get; } = code;
}

// The aggregate and dispatch binding commit together. The existing JSON ledger is a
// conservative bridge: an interrupted bridge consumes the claim and never replays it.
public sealed class CollaborationCoordinator : IDisposable
{
    private readonly RuntimeConfig config;
    private readonly ExecutionLedger ledger;
    private readonly InvestigationLimits limits;
    private readonly Func<string, AgentDefinition?>? resolveDefinition;
    private readonly SqliteConnection database;
    private readonly object gate = new();
    private readonly Dictionary<string, DateTimeOffset> heartbeats = [];
    private const string Capability = "network.routes.read";
    private sealed class Investigation
    {
        public string Id { get; set; } = Guid.NewGuid().ToString("N");
        public string Key { get; set; } = "";
        public string Question { get; set; } = "";
        public string Status { get; set; } = "accepted";
        public string Phase { get; set; } = "investigate";
        public long Revision { get; set; }
        public DateTimeOffset Created { get; set; } = DateTimeOffset.UtcNow;
        public DateTimeOffset Deadline { get; set; }
        public List<ConversationMessage> Messages { get; set; } = [];
        public List<Binding> Bindings { get; set; } = [];
        public string? Claim { get; set; }
        public string? Task { get; set; }
        public string? Principal { get; set; }
        public string? DelegateKey { get; set; }
        public string? DelegateHash { get; set; }
        public string? ChildResult { get; set; }
        public int Models { get; set; }
        public int Tools { get; set; }
        public long Tokens { get; set; }
        public long Actual { get; set; }
        public bool UnknownUsage { get; set; }
        public int PendingUsage { get; set; }
        public bool SuccessfulRead { get; set; }
        public string? Code { get; set; }
        public List<string> PendingTools { get; set; } = [];
    }
    private sealed class Binding
    {
        public string Execution { get; set; } = "";
        public string Principal { get; set; } = "";
        public string Claim { get; set; } = "";
        public string Phase { get; set; } = "";
    }

    public CollaborationCoordinator(RuntimeConfig config, StateStore store, ExecutionLedger ledger, Func<string, AgentDefinition?>? resolveDefinition = null)
    {
        this.config = config; this.ledger = ledger; this.resolveDefinition = resolveDefinition;
        limits = config.Collaboration?.Limits ?? new();
        ValidateLimits();
        var directory = Path.Combine(config.StateDirectory, "collaboration");
        System.IO.Directory.CreateDirectory(directory);
        if (OperatingSystem.IsLinux()) File.SetUnixFileMode(directory, UnixFileMode.UserRead | UnixFileMode.UserWrite | UnixFileMode.UserExecute);
        var path = Path.Combine(directory, "investigations.db");
        // Precreate privately before SQLite writes any product content.
        using (var file = new FileStream(path, FileMode.OpenOrCreate, FileAccess.ReadWrite, FileShare.ReadWrite))
            if (OperatingSystem.IsLinux()) File.SetUnixFileMode(path, UnixFileMode.UserRead | UnixFileMode.UserWrite);
        database = new SqliteConnection(new SqliteConnectionStringBuilder { DataSource = path, Pooling = false }.ToString());
        database.Open();
        Execute("PRAGMA foreign_keys=ON; PRAGMA journal_mode=DELETE; PRAGMA synchronous=FULL; PRAGMA busy_timeout=5000;");
        var version = Convert.ToInt32(Scalar("PRAGMA user_version;"));
        if (version is not (0 or 1)) throw new CollaborationException("unsupported-schema");
        Execute("CREATE TABLE IF NOT EXISTS investigations(id TEXT PRIMARY KEY, content TEXT NOT NULL); PRAGMA user_version=1;");
        if ((string?)Scalar("PRAGMA quick_check;") != "ok") throw new CollaborationException("corrupt-storage");
        Change(all =>
        {
            // A process exit cannot prove an admitted upstream request stopped.
            // Persist quarantine first, including roots cancelled just before a crash.
            if (all.Any(item => item.PendingUsage > 0)) store.Write("inference-quarantine.json", true);
            foreach (var item in all.Where(Active))
            {
                if (item.Claim is not null) Terminal(item, "uncertain", "restart-uncertain");
                else if (item.Deadline <= DateTimeOffset.UtcNow) Terminal(item, "expired", "deadline-exceeded");
            }
            return true;
        }, expire: false);
    }

    private void ValidateLimits()
    {
        if (limits.MaxSeconds is < 1 or > 300 || limits.MaxModelCalls is < 1 or > 8 || limits.MaxToolCalls is < 1 or > 20 ||
            limits.MaxReservedTokens is < 1 or > 1000000 || limits.MaxConversations is < 1 or > 100 ||
            limits.MaxMessages is < 8 or > 32 || limits.MaxMessageBytes is < 128 or > InvestigationLimits.MaximumMessageBytes ||
            limits.QueueCapacity is < 1 or > 8 || limits.MaxChildren != 1 || limits.MaxDepth != 1 || limits.HeartbeatSeconds is < 1 or > 60)
            throw new CollaborationException("invalid-collaboration-limits");
        if (config.Collaboration?.Grants is null && config.Collaboration?.Enabled == true) throw new CollaborationException("invalid-communication-policy");
    }

    public DirectoryAgent[] Directory(Principal? caller) => Change(all =>
    {
        if (caller is not null) Authenticate(caller);
        var names = caller is null ? new[] { "suricata", "hawk", "spider" } : caller.Name == "hawk" && Policy() ? new[] { "spider" } : [];
        return names.Select(name =>
        {
            var definition = Definition(name);
            var availability = ledger.IsBusy(name) || all.Any(i => Active(i) && i.Principal == name) ? "busy" :
                heartbeats.TryGetValue(name, out var seen) ? DateTimeOffset.UtcNow - seen <= TimeSpan.FromSeconds(limits.HeartbeatSeconds) ? "available" : "offline" : "unknown";
            return new DirectoryAgent(name, availability, definition?.RequestedCapabilities ?? [],
                name == "spider" && Policy() ? [ExactGrant()] : []);
        }).ToArray();
    });
    public bool IsConfigured => Policy();
    public ConversationView[] List() => Change(all => all.OrderByDescending(i => i.Created).Select(View).ToArray());
    public ConversationView Get(string id, Principal? caller = null) => Change(all =>
    {
        var item = Find(all, id);
        if (caller is not null) { Authenticate(caller); if (caller.Name != "hawk" && !(caller.Name == "spider" && item.DelegateKey is not null)) Deny("not-member"); }
        return View(item);
    });
    public ConversationView Create(CreateInvestigation command) => Change(all =>
    {
        Enabled(); Text(command.Question); Key(command.IdempotencyKey);
        var old = all.FirstOrDefault(i => i.Key == command.IdempotencyKey);
        if (old is not null) { if (old.Question != command.Question) Deny("idempotency-conflict"); return View(old); }
        if (!Policy()) Deny("communication-denied");
        if (all.Count >= limits.MaxConversations || all.Count(Active) >= limits.QueueCapacity) Deny("capacity-exhausted");
        var item = new Investigation { Key = command.IdempotencyKey, Question = command.Question, Deadline = DateTimeOffset.UtcNow.AddSeconds(limits.MaxSeconds) };
        Add(item, "operator", "question", command.Question); all.Add(item); return View(item);
    });

    public CollaborationWork? Claim(Principal caller, AgentDefinition definition)
    {
        lock (gate)
        {
            Authenticate(caller); Enabled();
            if (definition.Name != caller.Name || Definition(caller.Name) is not { } current || !current.RequestedCapabilities.SequenceEqual(definition.RequestedCapabilities)) Deny("invalid-worker");
            definition = Definition(caller.Name) ?? throw new CollaborationException("invalid-worker");
            heartbeats[caller.Name] = DateTimeOffset.UtcNow;
            if (ledger.IsBusy(caller.Name)) return null;
            var selected = Change(all =>
            {
                if (all.Any(i => Active(i) && i.Principal == caller.Name)) return null;
                var item = all.FirstOrDefault(i => Active(i) && i.Claim is null && (i.Phase == "read" ? caller.Name == "spider" : caller.Name == "hawk"));
                if (item is null) return null;
                if (!Policy()) { Terminal(item, "denied", "communication-denied"); return null; }
                item.Task = Guid.NewGuid().ToString("N"); item.Claim = Guid.NewGuid().ToString("N"); item.Principal = caller.Name; item.Status = "running";
                Add(item, caller.Name, "claimed", item.Phase); return item;
            });
            if (selected is null) return null;
            RunTicket? ticket = null;
            try
            {
                ticket = ledger.Begin(caller, definition, "collaboration-" + selected.Task, selected.Deadline);
                Change(all => { var item = Find(all, selected.Id); item.Bindings.Add(new() { Execution = ticket.ExecutionId, Principal = caller.Name, Claim = selected.Claim!, Phase = selected.Phase }); item.Revision++; return true; });
            }
            catch
            {
                Change(all => { Terminal(Find(all, selected.Id), "uncertain", "run-bridge-failed"); return true; });
                if (ticket is not null) ledger.Close(ticket.ExecutionId, caller.Name);
                throw new CollaborationException("run-bridge-failed");
            }
            return new(selected.Id, selected.Task!, selected.Claim!, selected.Phase, selected.Question, selected.ChildResult,
                selected.Deadline, ticket with { Deadline = ticket.Deadline < selected.Deadline ? ticket.Deadline : selected.Deadline }, Capability, "bastion", "routes");
        }
    }

    public ConversationView Delegate(Principal caller, DelegateInvestigation command) => Change(all =>
    {
        Authenticate(caller); Text(command.Message); Key(command.IdempotencyKey);
        var item = all.FirstOrDefault(i => i.Bindings.Any(b => b.Claim == command.ClaimId) && i.Task == command.TaskId || i.DelegateKey == command.IdempotencyKey && i.Bindings.Any(b => b.Claim == command.ClaimId)) ?? throw new CollaborationException("unknown-claim");
        var hash = StateStore.Digest(command.TaskId + "\n" + command.ClaimId + "\n" + command.Message);
        if (item.DelegateKey == command.IdempotencyKey) { if (item.DelegateHash != hash || caller.Name != "hawk") Deny("idempotency-conflict"); return View(item); }
        Current(item, caller, command.TaskId, command.ClaimId);
        if (caller.Name != "hawk" || item.Phase != "investigate" || item.DelegateKey is not null || !Policy()) Deny("delegation-denied");
        item.DelegateKey = command.IdempotencyKey; item.DelegateHash = hash;
        Add(item, "hawk", "delegation", command.Message); item.Status = "waiting-child"; item.Phase = "read";
        Release(item); return View(item);
    });
    public ConversationView Complete(Principal caller, CompleteInvestigation command) => Change(all =>
    {
        Authenticate(caller); Text(command.Answer);
        var item = ByClaim(all, command.TaskId, command.ClaimId); Current(item, caller, command.TaskId, command.ClaimId);
        if (item.Phase == "read" && caller.Name == "spider")
        {
            if (!item.SuccessfulRead) Deny("missing-authoritative-evidence");
            Add(item, "spider", "result", command.Answer); item.ChildResult = command.Answer; item.Phase = "synthesize"; item.Status = "accepted"; Release(item);
        }
        else if (item.Phase == "synthesize" && caller.Name == "hawk")
        {
            if (command.Outcome is not (null or "answered" or "insufficient-evidence")) Deny("invalid-outcome");
            Add(item, "hawk", "answer", command.Answer);
            if (!string.IsNullOrWhiteSpace(command.Details))
            {
                Text(command.Details);
                Add(item, "hawk", "answer-detail", command.Details);
            }
            Terminal(item, command.Outcome == "insufficient-evidence" ? "insufficient-evidence" : "completed", null);
        }
        else Deny("invalid-phase");
        return View(item);
    });
    public ConversationView Fail(Principal caller, FailInvestigation command) => Change(all =>
    {
        Authenticate(caller); var item = ByClaim(all, command.TaskId, command.ClaimId); Current(item, caller, command.TaskId, command.ClaimId);
        if (!Configuration.IsId(command.Code)) Deny("invalid-failure-code");
        if (command.Summary is not null)
        {
            Text(command.Summary);
            if (item.Messages.Count < limits.MaxMessages - 1) Add(item, caller.Name, "limitation", command.Summary);
        }
        Terminal(item, "failed", command.Code); return View(item);
    });
    public ConversationView Cancel(string id) => Change(all => { var item = Find(all, id); if (Active(item)) Terminal(item, "cancelled", "operator-cancelled"); return View(item); });
    public bool BlocksStandalone(string principal) => Change(all => all.Any(Active) && principal is "hawk" or "spider");

    public bool BeforeModel(string executionId, string principal, long tokens) => Change(all =>
    {
        var item = all.FirstOrDefault(i => i.Bindings.Any(b => b.Execution == executionId));
        if (item is null) return AllowsStandalone(all, executionId, principal);
        if (!Bound(item, executionId, principal) || tokens < 0) return false;
        if (item.Models >= limits.MaxModelCalls || limits.MaxReservedTokens is { } tokenLimit && tokens > tokenLimit - item.Tokens)
        { Terminal(item, "budget-exceeded", "parent-model-budget"); return false; }
        item.Models++; item.Tokens += tokens; item.PendingUsage++; item.Revision++; return true;
    });
    public void RecordUsage(string executionId, string principal, long? actualTokens) => Change(all =>
    {
        var item = all.FirstOrDefault(i => i.Bindings.Any(b => b.Execution == executionId && b.Principal == principal));
        if (item is not null && item.PendingUsage > 0)
        {
            item.PendingUsage--;
            if (actualTokens is >= 0 && actualTokens <= long.MaxValue - item.Actual) item.Actual += actualTokens.Value;
            else item.UnknownUsage = true;
            item.Revision++;
        }
        return true;
    });
    public bool BeforeTool(Principal caller, CapabilityRequest request) => Change(all =>
    {
        Authenticate(caller);
        var item = all.FirstOrDefault(i => i.Bindings.Any(b => b.Execution == request.ExecutionId));
        if (item is null) return AllowsStandalone(all, request.ExecutionId, caller.Name);
        if (!Bound(item, request.ExecutionId, caller.Name) || item.Phase != "read" || caller.Name != "spider" ||
            request.Capability != Capability || request.Node != "bastion" || request.Resource != "routes" || !Policy() ||
            request.Deadline > item.Deadline || request.Deadline <= DateTimeOffset.UtcNow) return false;
        if (item.Tools >= limits.MaxToolCalls) { Terminal(item, "budget-exceeded", "parent-tool-budget"); return false; }
        if (!Configuration.IsId(request.CorrelationId) || !Configuration.IsId(request.IdempotencyKey)) return false;
        item.Tools++; item.PendingTools.Add(request.ExecutionId + ":" + request.CorrelationId); item.Revision++; return true;
    });
    public void ToolCompleted(Principal caller, CapabilityRequest request, CapabilityResult result) => Change(all =>
    {
        Authenticate(caller);
        var item = all.FirstOrDefault(i => i.Bindings.Any(b => b.Execution == request.ExecutionId && b.Principal == caller.Name));
        if (item is null || !item.PendingTools.Remove(request.ExecutionId + ":" + request.CorrelationId)) return true;
        // Only gateway-captured data enters evidence. Agent completion has no evidence field.
        if (Active(item) && Bound(item, request.ExecutionId, caller.Name))
        {
            if (result.Status == Decision.Executed) item.SuccessfulRead = true;
            var summary = result.Data?.GetRawText() ?? result.Code;
            if (Encoding.UTF8.GetByteCount(summary) > 1800) summary = "Tool result exceeded public evidence bound; status: " + result.Status;
            var classification = "unknown";
            DateTimeOffset? timestamp = null;
            int? freshness = null;
            if (result.Data is { ValueKind: JsonValueKind.Object } data)
            {
                foreach (var field in new[] { "observedAt", "timestamp", "timestamp_utc", "routeObservedAt" })
                    if (data.TryGetProperty(field, out var time) && time.ValueKind == JsonValueKind.String && time.TryGetDateTimeOffset(out var observed)) { timestamp = observed; break; }
                if (data.TryGetProperty("freshnessSeconds", out var fresh) && fresh.ValueKind == JsonValueKind.Number && fresh.TryGetInt32(out var seconds) && seconds is >= 0 and <= 86400) freshness = seconds;
                if (data.TryGetProperty("evidenceKind", out var kind) && kind.ValueKind == JsonValueKind.String && kind.GetString() is "Observed" or "Configured" or "Synthetic" or "Cached") classification = kind.GetString()!.ToLowerInvariant();
                if (data.TryGetProperty("status", out var status) && status.ValueKind == JsonValueKind.String && status.GetString() == "cached") classification = "cached";
            }
            Add(item, "gateway", "evidence", result.Code, [new("gateway:network.routes.read", "bastion", "routes", classification, summary, timestamp, freshness)]);
        }
        return true;
    });

    private bool AllowsStandalone(List<Investigation> all, string execution, string principal)
    {
        if (principal is not ("hawk" or "spider")) return true;
        var firstAccepted = all.Where(Active).Select(item => (DateTimeOffset?)item.Created).Min();
        if (firstAccepted is null) return true;
        var run = ledger.Get(execution, principal);
        return run is not null && run.Started < firstAccepted.Value;
    }
    private bool Bound(Investigation item, string execution, string principal) => Active(item) && item.Deadline > DateTimeOffset.UtcNow &&
        item.Principal == principal && item.Bindings.Any(b => b.Execution == execution && b.Principal == principal && b.Claim == item.Claim && b.Phase == item.Phase);
    private void Current(Investigation item, Principal caller, string task, string claim)
    { if (!Active(item) || item.Deadline <= DateTimeOffset.UtcNow || item.Task != task || item.Claim != claim || item.Principal != caller.Name) Deny("stale-claim"); }
    private static Investigation ByClaim(List<Investigation> all, string task, string claim) => all.FirstOrDefault(i => i.Task == task && i.Claim == claim) ?? throw new CollaborationException("unknown-claim");
    private void Authenticate(Principal caller)
    { if (!config.Principals.Any(p => p.Uid == caller.Uid && p.Name == caller.Name && p.Kind == "agent") || caller.Kind != "agent") Deny("unknown-principal"); }
    private AgentDefinition? Definition(string name)
    {
        if (resolveDefinition is not null) return resolveDefinition(name);
        var path = Path.Combine(config.AgentsDirectory, name, "agent.json");
        return File.Exists(path) ? Configuration.Agent(path, config) : null;
    }
    private static CommunicationGrant ExactGrant() => new("hawk", "spider", "connectivity.investigate", Capability, "bastion", "routes");
    private bool Policy()
    {
        if (config.Collaboration?.Enabled != true || !config.Collaboration.Grants.Contains(ExactGrant())) return false;
        if (!config.Principals.Any(p => p.Name == "hawk" && p.Kind == "agent") || Definition("hawk") is null) return false;
        var recipient = config.Principals.FirstOrDefault(p => p.Name == "spider" && p.Kind == "agent");
        var definition = Definition("spider");
        return recipient is not null && recipient.Nodes.Contains("bastion") && recipient.Grants.Any(g => g.Capability == Capability && g.Node == "bastion" && g.Resource == "routes" && !g.ApprovalRequired) &&
            definition is not null && definition.Nodes.Contains("bastion") && definition.RequestedCapabilities.Contains(Capability);
    }
    private void Enabled() { if (config.Collaboration?.Enabled != true) Deny("collaboration-disabled"); }
    private void Text(string value) { if (string.IsNullOrWhiteSpace(value) || Encoding.UTF8.GetByteCount(value) > limits.MaxMessageBytes || value.Contains('\0')) Deny("invalid-message"); }
    private static void Key(string key) { if (string.IsNullOrEmpty(key) || key.Length > 128 || key.Any(c => !char.IsAsciiLetterOrDigit(c) && c is not '-' and not '_' and not '.')) Deny("invalid-idempotency-key"); }
    private static void Deny(string code) => throw new CollaborationException(code);
    private static bool Active(Investigation item) => item.Status is "accepted" or "running" or "waiting-child";
    private static Investigation Find(List<Investigation> all, string id) => all.FirstOrDefault(i => i.Id == id) ?? throw new CollaborationException("not-found");
    private void Add(Investigation item, string sender, string kind, string text, ConversationEvidence[]? evidence = null, bool terminal = false)
    {
        // The last slot is exclusively reserved for a finite terminal record.
        if (item.Messages.Count >= limits.MaxMessages - (terminal ? 0 : 1)) throw new CollaborationException("message-capacity");
        item.Messages.Add(new(item.Messages.Count + 1, sender, kind, text, DateTimeOffset.UtcNow, evidence ?? [])); item.Revision++;
    }
    private void Release(Investigation item) { item.Claim = null; item.Task = null; item.Principal = null; item.Revision++; }
    private void Terminal(Investigation item, string status, string? code)
    {
        if (!Active(item)) return;
        item.Status = status; item.Code = code; Add(item, "gateway", "terminal", code ?? status, terminal: true); Release(item);
    }
    private static ConversationView View(Investigation item) => new(item.Id, item.Status, item.Revision, item.Created, item.Deadline, item.Messages.ToArray(),
        new(item.Models, item.Tools, item.Tokens, item.UnknownUsage || item.PendingUsage > 0 ? null : item.Actual), item.Code);

    private T Change<T>(Func<List<Investigation>, T> action, bool expire = true)
    {
        try { return ChangeStored(action, expire); }
        catch (Exception error) when (error is SqliteException or IOException or UnauthorizedAccessException or JsonException)
        { throw new CollaborationException("collaboration-storage-unavailable"); }
    }
    private T ChangeStored<T>(Func<List<Investigation>, T> action, bool expire)
    {
        lock (gate)
        {
            using var transaction = database.BeginTransaction();
            var all = new List<Investigation>();
            using (var command = database.CreateCommand())
            {
                command.Transaction = transaction; command.CommandText = "SELECT content FROM investigations";
                using var reader = command.ExecuteReader();
                while (reader.Read()) all.Add(JsonSerializer.Deserialize<Investigation>(reader.GetString(0), Wire.Json) ?? throw new CollaborationException("corrupt-storage"));
            }
            foreach (var item in all.Where(i => expire && Active(i) && i.Deadline <= DateTimeOffset.UtcNow)) Terminal(item, "expired", "deadline-exceeded");
            T result = default!;
            CollaborationException? capacityError = null;
            try { result = action(all); }
            catch (CollaborationException error) when (error.Code == "message-capacity")
            {
                capacityError = error;
                foreach (var item in all.Where(i => Active(i) && i.Messages.Count >= limits.MaxMessages - 1)) Terminal(item, "failed", "message-capacity");
            }
            foreach (var item in all)
            {
                using var command = database.CreateCommand(); command.Transaction = transaction;
                command.CommandText = "INSERT INTO investigations(id,content) VALUES($id,$content) ON CONFLICT(id) DO UPDATE SET content=excluded.content";
                command.Parameters.AddWithValue("$id", item.Id); command.Parameters.AddWithValue("$content", JsonSerializer.Serialize(item, Wire.Json)); command.ExecuteNonQuery();
            }
            transaction.Commit();
            // Commit terminal/released state before cancelling legacy run tokens.
            foreach (var item in all)
                foreach (var binding in item.Bindings.Where(b => !Active(item) || item.Claim != b.Claim))
                    if (ledger.Get(binding.Execution, binding.Principal) is not null) ledger.Close(binding.Execution, binding.Principal);
            if (capacityError is not null) throw capacityError;
            return result;
        }
    }
    private void Execute(string sql) { using var command = database.CreateCommand(); command.CommandText = sql; command.ExecuteNonQuery(); }
    private object? Scalar(string sql) { using var command = database.CreateCommand(); command.CommandText = sql; return command.ExecuteScalar(); }
    public void Dispose() => database.Dispose();
}
