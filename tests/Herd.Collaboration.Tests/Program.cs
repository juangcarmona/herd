using Herd.Contracts;
using Herd.Core;
using Microsoft.Data.Sqlite;
using System.Text.Json;

var checks = 0;
void Check(bool condition, string message) { if (!condition) throw new Exception(message); checks++; }
void Denied(Action operation, string code)
{
    try { operation(); throw new Exception("Expected " + code); }
    catch (CollaborationException error) { Check(error.Code == code, error.Code + " instead of " + code); }
}
using (var f = new Fixture())
{
    Check(f.Coordinator.Directory(null).Length == 3, "operator directory");
    Check(f.Coordinator.Directory(f.Hawk).Single().Name == "spider", "filtered directory");
    var created = f.Coordinator.Create(new("Synthetic connectivity?", "create-one"));
    Check(f.Coordinator.Create(new("Synthetic connectivity?", "create-one")).Id == created.Id, "create replay");
    Denied(() => f.Coordinator.Create(new("changed", "create-one")), "idempotency-conflict");
    Denied(() => f.Coordinator.Get(created.Id, f.Suricata), "not-member");
    Denied(() => f.Coordinator.Claim(f.Hawk with { Uid = 99999 }, f.HawkDefinition), "unknown-principal");
    var hawk = f.Coordinator.Claim(f.Hawk, f.HawkDefinition)!;
    Check(hawk.Phase == "investigate", "initial phase");
    Check(f.Coordinator.BlocksStandalone("hawk"), "block standalone");
    Check(!f.Coordinator.BeforeModel(Guid.NewGuid().ToString("N"), "hawk", 10), "unparented model denied");
    Check(!f.Coordinator.BeforeTool(f.Hawk, f.Request(hawk)), "initial Hawk has no read");
    Check(f.Coordinator.BeforeModel(hawk.Ticket.ExecutionId, "hawk", 100), "model reservation");
    f.Coordinator.RecordUsage(hawk.Ticket.ExecutionId, "hawk", 40);
    var delegation = new DelegateInvestigation(hawk.TaskId, hawk.ClaimId, "Please read synthetic routes.", "delegate-one");
    f.Coordinator.Delegate(f.Hawk, delegation);
    Check(f.Coordinator.BlocksStandalone("hawk"), "waiting Hawk cannot escape into standalone");
    Check(!f.Coordinator.BeforeModel(Guid.NewGuid().ToString("N"), "hawk", 10), "waiting unparented model denied");
    f.Coordinator.Delegate(f.Hawk, delegation);
    Denied(() => f.Coordinator.Delegate(f.Hawk, delegation with { Message = "changed" }), "idempotency-conflict");
    Check(!f.Coordinator.BeforeModel(hawk.Ticket.ExecutionId, "hawk", 1), "closed binding denied");
    var spider = f.Coordinator.Claim(f.Spider, f.SpiderDefinition)!;
    Check(spider.Phase == "read", "child phase");
    Denied(() => f.Coordinator.Complete(f.Spider, new(spider.TaskId, spider.ClaimId, "forged evidence")), "missing-authoritative-evidence");
    Check(!f.Coordinator.BeforeTool(f.Spider, f.Request(spider) with { Node = "other" }), "scope forgery");
    Check(!f.Coordinator.BeforeTool(f.Spider, f.Request(spider) with { ExecutionId = Guid.NewGuid().ToString("N") }), "unparented tool denied");
    Check(f.Coordinator.BeforeModel(spider.Ticket.ExecutionId, "spider", 100), "child model");
    f.Coordinator.RecordUsage(spider.Ticket.ExecutionId, "spider", null);
    var request = f.Request(spider);
    Check(f.Coordinator.BeforeTool(f.Spider, request), "exact child read");
    var readResult = await f.Gateway.Invoke(f.Spider, f.SpiderDefinition, request, CancellationToken.None);
    Check(readResult.Status == Decision.Executed && f.Adapter.Calls == 1, "real gateway and synthetic adapter invoked once");
    f.Coordinator.ToolCompleted(f.Spider, request, readResult);
    f.Coordinator.Complete(f.Spider, new(spider.TaskId, spider.ClaimId, "Synthetic route observed."));
    var synthesis = f.Coordinator.Claim(f.Hawk, f.HawkDefinition)!;
    Check(synthesis.Phase == "synthesize", "synthesis phase");
    Check(!f.Coordinator.BeforeTool(f.Hawk, f.Request(synthesis)), "synthesis cannot read");
    Check(f.Coordinator.BeforeModel(synthesis.Ticket.ExecutionId, "hawk", 100), "synthesis model");
    f.Coordinator.RecordUsage(synthesis.Ticket.ExecutionId, "hawk", 50);
    var result = f.Coordinator.Complete(f.Hawk, new(synthesis.TaskId, synthesis.ClaimId, "Supported by synthetic evidence; VPN unknown."));
    Check(result.Status == "completed" && result.Usage.ModelCalls == 3 && result.Usage.ToolCalls == 1 && result.Usage.ReservedTokens == 300 && result.Usage.ActualTokens is null, "shared measured/unknown usage");
    Check(result.Messages.Single(m => m.Kind == "evidence").Evidence.Single().Classification == "synthetic", "captured evidence");
    Check(f.BackupRoundTrip(created.Id), "consistent SQLite backup and restored retained terminal");
    f.Restart();
    Check(f.Coordinator.Get(created.Id).Status == "completed" && f.Coordinator.Claim(f.Hawk, f.HawkDefinition) is null, "terminal restart no replay");
    Check(!f.Quarantined, "recorded unknown usage has no pending upstream reservation");
}
using (var f = new Fixture())
{
    var id = f.Coordinator.Create(new("Synthetic routes cannot establish live reachability", "insufficient")).Id;
    var hawk = f.Coordinator.Claim(f.Hawk, f.HawkDefinition)!;
    f.Coordinator.Delegate(f.Hawk, new(hawk.TaskId, hawk.ClaimId, "Read exact synthetic route scope", "child"));
    var child = f.Coordinator.Claim(f.Spider, f.SpiderDefinition)!;
    var request = f.Request(child);
    Check(f.Coordinator.BeforeTool(f.Spider, request), "insufficient answer still requires exact authorization");
    f.Coordinator.ToolCompleted(f.Spider, request, await f.Gateway.Invoke(f.Spider, f.SpiderDefinition, request, CancellationToken.None));
    f.Coordinator.Complete(f.Spider, new(child.TaskId, child.ClaimId, "Synthetic routes only"));
    var synthesis = f.Coordinator.Claim(f.Hawk, f.HawkDefinition)!;
    Denied(() => f.Coordinator.Complete(f.Hawk, new(synthesis.TaskId, synthesis.ClaimId, "Answer", "invented")), "invalid-outcome");
    Denied(() => f.Coordinator.Complete(f.Hawk, new(synthesis.TaskId, synthesis.ClaimId, "Answer", "answered", new string('x', InvestigationLimits.MaximumMessageBytes + 1))), "invalid-message");
    var result = f.Coordinator.Complete(f.Hawk, new(synthesis.TaskId, synthesis.ClaimId, "Live reachability is unknown.", "insufficient-evidence", "| Check | Result |\n| --- | --- |\n| Reachability | Unknown |"));
    Check(result.Status == "insufficient-evidence" && result.Usage.ToolCalls == 1, "successful read does not imply a sufficient answer");
    f.Restart();
    Check(f.Coordinator.Get(id).Messages.Any(m => m.Kind == "answer-detail" && m.Text.Contains("| Reachability | Unknown |")), "formatted detail survives restart separately from the conclusion");
    Check(f.Coordinator.Get(id).Status == "insufficient-evidence" && f.Coordinator.Claim(f.Hawk, f.HawkDefinition) is null, "insufficient result survives restart without replay");
}
using (var f = new Fixture())
{
    var id = f.Coordinator.Create(new("Unsupported synthetic household question", "unsupported")).Id;
    var hawk = f.Coordinator.Claim(f.Hawk, f.HawkDefinition)!;
    var result = f.Coordinator.Fail(f.Hawk, new(hawk.TaskId, hawk.ClaimId, "unsupported-question", "Use the household specialist; no read was performed."));
    Check(result.Status == "failed" && result.Usage.ToolCalls == 0 && result.Messages.Any(m => m.Kind == "limitation"), "unsupported question retains useful limitation without a read");
    Check(f.Coordinator.Claim(f.Spider, f.SpiderDefinition) is null, "unsupported question does not dispatch child work");
}
using (var f = new Fixture(new(MaxModelCalls: 1)))
{
    var id = f.Coordinator.Create(new("Budget", "budget")).Id;
    var work = f.Coordinator.Claim(f.Hawk, f.HawkDefinition)!;
    Check(f.Coordinator.BeforeModel(work.Ticket.ExecutionId, "hawk", 10), "first budget reservation");
    Check(!f.Coordinator.BeforeModel(work.Ticket.ExecutionId, "hawk", 10), "budget refusal");
    Check(f.Coordinator.Get(id).Status == "budget-exceeded", "finite parent budget terminal");
}
using (var f = new Fixture())
{
    var id = f.Coordinator.Create(new("Cancel", "cancel")).Id;
    var work = f.Coordinator.Claim(f.Hawk, f.HawkDefinition)!;
    f.Coordinator.Cancel(id);
    Check(!f.Coordinator.BeforeModel(work.Ticket.ExecutionId, "hawk", 10), "cancel blocks effects");
    Denied(() => f.Coordinator.Complete(f.Hawk, new(work.TaskId, work.ClaimId, "late")), "unknown-claim");
    Check(f.Coordinator.Get(id).Status == "cancelled", "cancel retained");
}
using (var f = new Fixture())
{
    var id = f.Coordinator.Create(new("Interrupted", "interrupted")).Id;
    var work = f.Coordinator.Claim(f.Hawk, f.HawkDefinition)!;
    f.Coordinator.BeforeModel(work.Ticket.ExecutionId, "hawk", 10);
    f.Restart();
    Check(f.Coordinator.Get(id).Status == "uncertain", "restart uncertain");
    Check(f.Quarantined, "pending durable model reservation quarantines inference at restart");
    Check(f.Coordinator.Claim(f.Hawk, f.HawkDefinition) is null, "uncertain never replayed");
}
using (var f = new Fixture(new(MaxReservedTokens: 10)))
{
    var id = f.Coordinator.Create(new("Tokens", "tokens")).Id;
    var work = f.Coordinator.Claim(f.Hawk, f.HawkDefinition)!;
    Check(!f.Coordinator.BeforeModel(work.Ticket.ExecutionId, "hawk", 11), "parent tokens bounded");
    Check(f.Coordinator.Get(id).Usage.ReservedTokens == 0 && f.Coordinator.Get(id).Status == "budget-exceeded", "token refusal retained");
}
using (var f = new Fixture(new(MaxModelCalls: 1)))
{
    var id = f.Coordinator.Create(new("No default token ceiling", "uncapped-tokens")).Id;
    var work = f.Coordinator.Claim(f.Hawk, f.HawkDefinition)!;
    Check(f.Coordinator.BeforeModel(work.Ticket.ExecutionId, "hawk", 1000001), "default token ceiling remains");
    Check(!f.Coordinator.BeforeModel(work.Ticket.ExecutionId, "hawk", 1), "uncapped tokens bypassed parent model limit");
    Check(f.Coordinator.Get(id).Usage.ReservedTokens == 1000001, "uncapped token accounting lost");
}
using (var f = new Fixture(new(MaxConversations: 1)))
{
    var id = f.Coordinator.Create(new("Capacity", "capacity")).Id;
    Denied(() => f.Coordinator.Create(new("Other", "other")), "capacity-exhausted");
    f.Coordinator.Cancel(id);
    Denied(() => f.Coordinator.Create(new("Other", "other")), "capacity-exhausted");
    Check(f.Coordinator.Get(id).Messages.Last().Kind == "terminal", "reserved terminal capacity");
}
using (var f = new Fixture())
{
    var id = f.Coordinator.Create(new("Queued", "queued")).Id;
    f.Restart();
    Check(f.Coordinator.Claim(f.Hawk, f.HawkDefinition)?.ConversationId == id, "safe unclaimed restart");
}
using (var f = new Fixture())
{
    Check(f.Coordinator.IsConfigured, "exact collaboration and infrastructure grants are ready");
    f.Config.Collaboration!.Grants[0] = f.Config.Collaboration.Grants[0] with { Resource = "other" };
    Check(!f.Coordinator.IsConfigured, "missing communication grant is not ready");
    Denied(() => f.Coordinator.Create(new("Unconfigured", "unconfigured")), "communication-denied");
    Check(f.Coordinator.List().Length == 0, "unconfigured submission persists no investigation");
}
using (var f = new Fixture())
{
    f.Config.Principals[0] = f.Hawk with { Name = "unrelated-edge", Kind = "edge" };
    Configuration.Validate(f.Config);
    Check(!f.Coordinator.IsConfigured, "missing Hawk principal is not ready");
    Denied(() => f.Coordinator.Create(new("Missing coordinator", "no-hawk")), "communication-denied");
    Check(f.Coordinator.List().Length == 0, "missing coordinator persists no investigation");
}
using (var f = new Fixture(activeDefinition: definition => definition.Name == "hawk" ? null : definition))
{
    Check(!f.Coordinator.IsConfigured, "missing active Hawk definition is not ready");
    Denied(() => f.Coordinator.Create(new("Missing definition", "no-hawk-definition")), "communication-denied");
    Check(f.Coordinator.List().Length == 0, "missing coordinator definition persists no investigation");
}
using (var f = new Fixture())
{
    var id = f.Coordinator.Create(new("Revoked", "revoked")).Id;
    f.Config.Collaboration!.Grants[0] = f.Config.Collaboration.Grants[0] with { Resource = "other" };
    Check(f.Coordinator.Create(new("Revoked", "revoked")).Id == id, "accepted replay survives policy removal without new work");
    Check(f.Coordinator.Claim(f.Hawk, f.HawkDefinition) is null && f.Coordinator.Get(id).Status == "denied", "policy revocation at dispatch");
}
using (var f = new Fixture())
{
    f.Coordinator.Claim(f.Spider, f.SpiderDefinition);
    Check(f.Coordinator.Directory(f.Hawk).Single().Availability == "available", "authenticated idle heartbeat");
    var id = f.Coordinator.Create(new("Read revocation", "read-revoked")).Id;
    var hawk = f.Coordinator.Claim(f.Hawk, f.HawkDefinition)!;
    f.Coordinator.Delegate(f.Hawk, new(hawk.TaskId, hawk.ClaimId, "Exact read", "child"));
    var spider = f.Coordinator.Claim(f.Spider, f.SpiderDefinition)!;
    f.Spider.Grants[0] = f.Spider.Grants[0] with { Resource = "other" };
    Check(!f.Coordinator.BeforeTool(f.Spider, f.Request(spider)), "recipient revocation at read");
    Check(f.Adapter.Calls == 0, "revoked adapter untouched");
    f.Coordinator.Cancel(id);
}
using (var f = new Fixture())
{
    var ticket = f.Ledger.Begin(f.Hawk, f.HawkDefinition, "standalone");
    var id = f.Coordinator.Create(new("Busy", "busy")).Id;
    Check(f.Coordinator.BeforeModel(ticket.ExecutionId, "hawk", 10), "preexisting valid standalone model survives new root");
    var standaloneRequest = new CapabilityRequest(ticket.ExecutionId, "network.routes.read", "bastion", "routes", JsonSerializer.SerializeToElement(new { }), "correlation", "standalone-read", ticket.Deadline, []);
    Check(f.Coordinator.BeforeTool(f.Hawk, standaloneRequest), "preexisting valid standalone passes collaboration gate");
    Check(!f.Coordinator.BeforeModel(Guid.NewGuid().ToString("N"), "hawk", 10), "unmapped nonexistent ticket still denied");
    Check(f.Coordinator.Directory(null).Single(a => a.Name == "hawk").Availability == "busy", "standalone busy directory");
    Check(f.Coordinator.Claim(f.Hawk, f.HawkDefinition) is null && f.Coordinator.Get(id).Status == "accepted", "busy standalone does not consume durable claim");
    f.Ledger.Close(ticket.ExecutionId, "hawk");
    Check(f.Coordinator.Claim(f.Hawk, f.HawkDefinition) is not null, "claim after standalone released");
}
using (var f = new Fixture(new(QueueCapacity: 1)))
{
    f.Coordinator.Create(new("Queue", "queue"));
    Denied(() => f.Coordinator.Create(new("Other", "other")), "capacity-exhausted");
}
using (var f = new Fixture(new(MaxMessages: 8)))
{
    var id = f.Coordinator.Create(new("Small history", "history")).Id;
    var hawk = f.Coordinator.Claim(f.Hawk, f.HawkDefinition)!;
    f.Coordinator.Delegate(f.Hawk, new(hawk.TaskId, hawk.ClaimId, "Read", "child"));
    var spider = f.Coordinator.Claim(f.Spider, f.SpiderDefinition)!;
    var request = f.Request(spider);
    f.Coordinator.BeforeTool(f.Spider, request);
    var result = await f.Gateway.Invoke(f.Spider, f.SpiderDefinition, request, CancellationToken.None);
    f.Coordinator.ToolCompleted(f.Spider, request, result);
    f.Coordinator.Complete(f.Spider, new(spider.TaskId, spider.ClaimId, "Synthetic observed"));
    var synthesis = f.Coordinator.Claim(f.Hawk, f.HawkDefinition)!;
    Denied(() => f.Coordinator.Complete(f.Hawk, new(synthesis.TaskId, synthesis.ClaimId, "Summary")), "message-capacity");
    var terminal = f.Coordinator.Get(id);
    Check(terminal.Status == "failed" && terminal.Messages.Length == 8 && terminal.Messages.Last().Kind == "terminal", "finite reserved terminal on full history");
}
using (var f = new Fixture(new(MaxSeconds: 1)))
{
    var id = f.Coordinator.Create(new("Expire", "expire")).Id;
    await Task.Delay(1100);
    Check(f.Coordinator.Claim(f.Hawk, f.HawkDefinition) is null && f.Coordinator.Get(id).Status == "expired", "deadline refuses dispatch");
}
using (var f = new Fixture(new(MaxSeconds: 5)))
{
    var id = f.Coordinator.Create(new("Bound actual run", "bound-run")).Id;
    var work = f.Coordinator.Claim(f.Hawk, f.HawkDefinition) ?? throw new Exception("Root expired before the bounded-run claim.");
    var run = f.Ledger.Get(work.Ticket.ExecutionId, "hawk") ?? throw new Exception("Root expired before the bounded-run assertions.");
    var cancellation = f.Ledger.Cancellation(work.Ticket.ExecutionId, "hawk");
    Check(run.Deadline == work.Deadline && work.Ticket.Deadline == run.Deadline, "persisted ledger deadline is root deadline");
    Check(f.Coordinator.BeforeModel(work.Ticket.ExecutionId, "hawk", 10), "bounded pending model admitted");
    // Keep setup clear of expiry on slower disks, then wait for the actual root deadline.
    var untilExpiry = work.Deadline - DateTimeOffset.UtcNow + TimeSpan.FromMilliseconds(100);
    if (untilExpiry > TimeSpan.Zero) await Task.Delay(untilExpiry);
    Check(cancellation.IsCancellationRequested, "actual execution cancellation expires with root");
    Check(f.Ledger.Get(work.Ticket.ExecutionId, "hawk") is null && !f.Ledger.Charge(work.Ticket.ExecutionId, f.Hawk, f.HawkDefinition, model: true, tokens: 10), "ledger rejects effects after root expiry without coordinator read");
    f.Restart();
    Check(f.Coordinator.Get(id).Status == "uncertain" && f.Quarantined, "expired claimed model recovers uncertain and quarantined");
}
using (var f = new Fixture())
{
    var id = f.Coordinator.Create(new("Cancel then crash", "cancel-crash")).Id;
    var work = f.Coordinator.Claim(f.Hawk, f.HawkDefinition)!;
    f.Coordinator.BeforeModel(work.Ticket.ExecutionId, "hawk", 10);
    f.Coordinator.Cancel(id);
    f.Restart();
    Check(f.Coordinator.Get(id).Status == "cancelled" && f.Quarantined, "cancelled pending upstream remains quarantined after restart");
}
using (var f = new Fixture())
{
    try { f.Ledger.Begin(f.Hawk, f.HawkDefinition, "expired-bound", DateTimeOffset.UtcNow.AddSeconds(-1)); throw new Exception("Expired bound admitted"); }
    catch (InvalidOperationException) { Check(!f.Ledger.IsBusy("hawk") && f.Ledger.Snapshot("hawk").Length == 0, "expired server deadline refused before reservation"); }
    var shortDefinition = f.HawkDefinition with { Budgets = f.HawkDefinition.Budgets with { MaxRunSeconds = 5 } };
    var now = DateTimeOffset.UtcNow;
    var ticket = f.Ledger.Begin(f.Hawk, shortDefinition, "tight-agent-bound", now.AddHours(1));
    Check(ticket.Deadline <= now.AddSeconds(6), "root bound cannot extend tighter per-agent deadline");
}
using (var f = new Fixture(activeDefinition: definition => definition.Name == "hawk" ? definition with { Budgets = definition.Budgets with { MaxRunSeconds = 5, MaxIterations = 1 } } : definition))
{
    f.Coordinator.Create(new("Active definition", "active-definition"));
    var now = DateTimeOffset.UtcNow;
    var work = f.Coordinator.Claim(f.Hawk, f.HawkDefinition)!;
    Check(f.Ledger.Get(work.Ticket.ExecutionId, "hawk")!.Deadline <= now.AddSeconds(6), "claim uses activated tighter budget instead of baseline file");
}
using (var f = new Fixture(activeDefinition: definition => definition.Name == "spider" ? definition with { RequestedCapabilities = ["vpn.status.read"] } : definition))
{
    var directory = f.Coordinator.Directory(null).Single(a => a.Name == "spider");
    Check(directory.RequestedCapabilities.SequenceEqual(["vpn.status.read"]) && directory.EffectiveScope.Length == 0, "directory uses activated capabilities and scope");
    Check(f.Coordinator.Directory(f.Hawk).Length == 0, "activated removal revokes discoverable communication");
}
using (var f = new Fixture(activeDefinition: definition => definition.Name == "spider" ? null : definition))
{
    Check(f.Coordinator.Directory(null).Single(a => a.Name == "spider").RequestedCapabilities.Length == 0 && f.Coordinator.Directory(f.Hawk).Length == 0, "resolver null never falls back to baseline definition");
}
using (var f = new Fixture())
{
    f.Coordinator.Create(new("Mint race", "mint-race"));
    var raced = f.Ledger.Begin(f.Hawk, f.HawkDefinition, "raced-unparented");
    Check(!f.Coordinator.BeforeModel(raced.ExecutionId, "hawk", 10), "standalone minted after root cannot escape binding");
}
Console.WriteLine($"PASS: {checks} collaboration assertions; SQLite transactions, three phases, scope, replay, budgets, cancellation, restart, capacity and revocation.");

sealed class Fixture : IDisposable
{
    private readonly string root = Path.Combine(Path.GetTempPath(), "herd-collaboration-" + Guid.NewGuid().ToString("N"));
    private StateStore store;
    private readonly Func<string, AgentDefinition?>? resolveDefinition;
    public RuntimeConfig Config { get; }
    public Principal Hawk { get; } = new(42001, "hawk", "agent", [], ["bastion"]);
    public Principal Spider { get; } = new(42002, "spider", "agent", [new("network.routes.read", "bastion", "routes"), new("vpn.status.read", "bastion", "vpn")], ["bastion"]);
    public Principal Suricata { get; } = new(42003, "suricata", "agent", [], ["bastion"]);
    public AgentDefinition HawkDefinition { get; }
    public AgentDefinition SpiderDefinition { get; }
    public CollaborationCoordinator Coordinator { get; private set; }
    public Gateway Gateway { get; private set; }
    public ExecutionLedger Ledger { get; private set; }
    public SyntheticAdapter Adapter { get; } = new();
    public Fixture(InvestigationLimits? limits = null, Func<AgentDefinition, AgentDefinition?>? activeDefinition = null)
    {
        Directory.CreateDirectory(root);
        var agents = Path.Combine(root, "agents");
        HawkDefinition = Definition("hawk", ["network.topology.read"]); SpiderDefinition = Definition("spider", ["network.routes.read", "vpn.status.read"]);
        Config = new(Path.Combine(root, "gateway.sock"), Path.Combine(root, "state"), agents, new() { ["local"] = new("OpenAICompatible", "http://127.0.0.1:1/v1", "fixture") }, [Hawk, Spider, Suricata], root,
            Collaboration: new(true, [new("hawk", "spider", "connectivity.investigate", "network.routes.read", "bastion", "routes")], limits));
        foreach (var definition in new[] { HawkDefinition, SpiderDefinition, Definition("suricata", ["system.health.read"]) })
        {
            var directory = Path.Combine(agents, definition.Name); Directory.CreateDirectory(directory);
            File.WriteAllText(Path.Combine(directory, "agent.json"), JsonSerializer.Serialize(definition, Wire.Json));
            File.WriteAllText(Path.Combine(directory, "instructions.md"), "Synthetic fixture.");
        }
        if (activeDefinition is not null)
        {
            var definitions = new[] { HawkDefinition, SpiderDefinition, Definition("suricata", ["system.health.read"]) }.ToDictionary(d => d.Name, activeDefinition);
            resolveDefinition = name => definitions.GetValueOrDefault(name);
        }
        store = new(Config.StateDirectory); Ledger = new ExecutionLedger(store); Coordinator = new(Config, store, Ledger, resolveDefinition); Gateway = new(store, Ledger, Adapter);
    }
    private static AgentDefinition Definition(string name, string[] capabilities) => new("herd/v1", name, "instructions.md", "local", ["bastion"], capabilities, new());
    public CapabilityRequest Request(CollaborationWork work) => new(work.Ticket.ExecutionId, "network.routes.read", "bastion", "routes", JsonSerializer.SerializeToElement(new { }), "correlation", "tool-one", work.Deadline, []);
    public bool BackupRoundTrip(string id)
    {
        var path = Path.Combine(Config.StateDirectory, "collaboration", "investigations.db");
        var permissions = OperatingSystem.IsLinux() ? File.GetUnixFileMode(path) : UnixFileMode.UserRead | UnixFileMode.UserWrite;
        if ((permissions & (UnixFileMode.GroupRead | UnixFileMode.GroupWrite | UnixFileMode.OtherRead | UnixFileMode.OtherWrite)) != 0) return false;
        using var source = new SqliteConnection(new SqliteConnectionStringBuilder { DataSource = path, Mode = SqliteOpenMode.ReadOnly }.ToString());
        source.Open();
        using var backup = new SqliteConnection(new SqliteConnectionStringBuilder { DataSource = Path.Combine(root, "backup.db") }.ToString());
        backup.Open(); source.BackupDatabase(backup);
        using var command = backup.CreateCommand(); command.CommandText = "SELECT content FROM investigations WHERE id=$id"; command.Parameters.AddWithValue("$id", id);
        using var document = JsonDocument.Parse((string)command.ExecuteScalar()!);
        using var version = source.CreateCommand(); version.CommandText = "SELECT sqlite_version()";
        Console.WriteLine("SQLite native version: " + version.ExecuteScalar());
        return document.RootElement.GetProperty("status").GetString() == "completed";
    }
    public bool Quarantined => store.Read("inference-quarantine.json", false);
    public void Restart() { Coordinator.Dispose(); store.Dispose(); store = new(Config.StateDirectory); Ledger = new ExecutionLedger(store); Coordinator = new(Config, store, Ledger, resolveDefinition); Gateway = new(store, Ledger, Adapter); }
    public void Dispose() { Coordinator.Dispose(); store.Dispose(); Directory.Delete(root, true); }
}

sealed class SyntheticAdapter : ICapabilityAdapter
{
    public int Calls { get; private set; }
    public Task<JsonElement> Invoke(CapabilityRequest request, CancellationToken cancellation)
    {
        cancellation.ThrowIfCancellationRequested(); Calls++;
        return Task.FromResult(JsonSerializer.SerializeToElement(new { evidenceKind = "Synthetic", routes = new[] { "fixture" } }));
    }
}
