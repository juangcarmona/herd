using Herd.Contracts;
using Herd.Core;
using System.Text.Json;
using Microsoft.Extensions.AI;

static class MaintenanceTests
{
    public static async Task<int> Run(RuntimeConfig baseline, string temporary)
    {
        int checks = 0;
        void Check(bool success, string message)
        { if (!success) throw new Exception(message); checks++; }
        async Task Reject(Func<Task> action, string message)
        {
            try { await action(); }
            catch (Exception exception) when (exception is InvalidDataException or IOException or JsonException or OperationCanceledException)
            { checks++; return; }
            throw new Exception(message);
        }
        var directory = Path.Combine(temporary, "maintenance");
        Directory.CreateDirectory(directory);
        var policy = Path.Combine(directory, "private-policy.json");
        var script = Path.Combine(directory, "temporary_maintenance.py");
        File.WriteAllText(script, """
            import argparse,json,os,pathlib,sys,time
            p=argparse.ArgumentParser()
            p.add_argument('--policy',required=True)
            p.add_argument('--operation',choices=['plan','cleanup'],required=True)
            p.add_argument('--execution',required=True)
            a=p.parse_args()
            mode=pathlib.Path(a.policy).read_text()
            if mode=='fail':sys.exit(1)
            if mode=='oversize':print('x'*40000,flush=True);time.sleep(30)
            if mode=='stderr':print('x'*40000,file=sys.stderr,flush=True);time.sleep(30)
            if mode=='wait':time.sleep(30)
            if mode=='invalid':print('[]');sys.exit(0)
            if mode=='wrong-execution':a.execution='unrelated'
            print(json.dumps(dict(status='planned' if a.operation=='plan' else 'completed',
                executionId=a.execution,operation=a.operation,inheritedSecret='HERD_SYNTHETIC_SECRET' in os.environ)))
            """);
        File.WriteAllText(policy, "normal");
        var config = baseline with { CollectorDirectory = directory, MaintenancePolicyFile = policy };
        Configuration.Validate(config);
        try { Configuration.Validate(config with { MaintenancePolicyFile = "relative.json" }); throw new Exception("Relative maintenance policy accepted"); }
        catch (InvalidDataException) { checks++; }
        var definition = Configuration.Agent(Path.Combine(baseline.AgentsDirectory, "suricata", "agent.json"), baseline) with
        {
            Name = "castor", RequestedCapabilities = [TemporaryMaintenance.Plan, TemporaryMaintenance.Cleanup]
        };
        Configuration.ValidateAgent(definition, config);
        using (var toolClient = new HttpClient())
        {
            var toolTicket = new RunTicket(Guid.NewGuid().ToString("N"), DateTimeOffset.UtcNow.AddSeconds(30));
            Check(TemporaryMaintenance.NativeOnly(definition), "Castor is not classified as native-only");
            Check(AgentReadTools.Create(definition, toolTicket, toolClient, default).Count == 0,
                "Castor maintenance capabilities became model-visible tools");
            var mixed = definition with { RequestedCapabilities = [..definition.RequestedCapabilities, "system.health.read"] };
            Check(!TemporaryMaintenance.NativeOnly(mixed), "Mixed read manifest lost model access");
            var tools = AgentReadTools.Create(mixed, toolTicket, toolClient, default).OfType<AIFunction>().ToArray();
            Check(tools.Length == 1, "Mixed manifest lost its ordinary read tool");
            foreach (var capability in new[] { TemporaryMaintenance.Plan, TemporaryMaintenance.Cleanup })
            {
                try
                {
                    await tools[0].InvokeAsync(new AIFunctionArguments(new Dictionary<string, object?> {
                        ["capability"] = capability, ["node"] = "bastion", ["resource"] = TemporaryMaintenance.Resource }));
                    throw new Exception("Generic model tool exposed maintenance execution");
                }
                catch (UnauthorizedAccessException) { checks++; }
            }
            using var workerGate = new SemaphoreSlim(1);
            var description = new AgentDescription(definition, "Native fixture");
            using var disabledPack = new DisabledPackHandler();
            using var packClient = new HttpClient(disabledPack) { BaseAddress = new Uri("http://owned.invalid") };
            await new PackWorker(packClient, description, directory, workerGate).RunAsync(default);
            Check(disabledPack.Requests.SequenceEqual(["GET /pack/status"]), "Disabled pack started native-agent work");
            await new CollaborationWorker(toolClient, definition, "Native fixture", directory, workerGate).RunAsync(default);
            Check(true, "Maintenance-only agent entered the investigation worker");
        }
        var principal = new Principal(62103, "castor", "agent", [
            new(TemporaryMaintenance.Plan, "bastion", TemporaryMaintenance.Resource),
            new(TemporaryMaintenance.Cleanup, "bastion", TemporaryMaintenance.Resource)], ["bastion"]);
        // The catalog reads the real source manifest but does not confer any grant.
        var deployment = new AgentCatalog(config with { Principals = [..config.Principals, principal] }, null)
            .Deployments.Single(item => item.Name == "castor");
        Check(deployment.Uid == 62103 && deployment.Port == 17648, "Castor reused an existing port or identity");
        var request = new CapabilityRequest(Guid.NewGuid().ToString("N"), TemporaryMaintenance.Plan,
            "bastion", TemporaryMaintenance.Resource, JsonSerializer.SerializeToElement(new { }),
            "maintenance-plan", "maintenance-plan", DateTimeOffset.UtcNow.AddSeconds(45), []);
        var adapter = new MaintenanceAdapter(config);
        Environment.SetEnvironmentVariable("HERD_SYNTHETIC_SECRET", "synthetic");
        try
        {
            var planned = await new ReadOnlyAdapters(config).Invoke(request, default);
            Check(planned.GetProperty("status").GetString() == "planned", "Plan did not reach the fixed maintenance helper");
            Check(!planned.GetProperty("inheritedSecret").GetBoolean(), "Helper inherited operator environment");
            var completed = await adapter.Invoke(request with { Capability = TemporaryMaintenance.Cleanup }, default);
            Check(completed.GetProperty("status").GetString() == "completed" &&
                  completed.GetProperty("operation").GetString() == "cleanup", "Cleanup selector was not fixed");
        }
        finally { Environment.SetEnvironmentVariable("HERD_SYNTHETIC_SECRET", null); }
        await Reject(() => new MaintenanceAdapter(config with { MaintenancePolicyFile = null }).Invoke(request, default), "Unconfigured maintenance executed");
        await Reject(() => adapter.Invoke(request with { Node = "node-home" }, default), "Remote maintenance executed");
        await Reject(() => adapter.Invoke(request with { Resource = "arbitrary" }, default), "Arbitrary resource executed");
        await Reject(() => adapter.Invoke(request with { ExecutionId = "arbitrary" }, default), "Unbound maintenance executed");
        await Reject(() => adapter.Invoke(request with { Arguments = JsonSerializer.SerializeToElement(new { path = "/tmp" }) }, default), "Agent selected cleanup paths");
        foreach (var mode in new[] { "fail", "invalid", "wrong-execution", "oversize", "stderr" })
        {
            File.WriteAllText(policy, mode);
            using var timeout = new CancellationTokenSource(TimeSpan.FromSeconds(4));
            var watch = System.Diagnostics.Stopwatch.StartNew();
            await Reject(() => adapter.Invoke(request, timeout.Token), "Invalid or oversized helper result accepted: " + mode);
            Check(watch.Elapsed < TimeSpan.FromSeconds(3), "Helper failure was not terminated promptly: " + mode + " " + watch.Elapsed);
        }
        File.WriteAllText(policy, "wait");
        using (var cancellation = new CancellationTokenSource(TimeSpan.FromMilliseconds(100)))
            await Reject(() => adapter.Invoke(request, cancellation.Token), "Cancelled helper continued");
        File.WriteAllText(policy, "normal");

        var store = new StateStore(Path.Combine(directory, "gateway"));
        var ledger = new ExecutionLedger(store);
        var ticket = ledger.Begin(principal, definition, "maintenance-event");
        var counter = new CountingMaintenanceAdapter();
        var gateway = new Gateway(store, ledger, counter, config);
        request = request with { ExecutionId = ticket.ExecutionId, Deadline = ticket.Deadline };
        Check((await gateway.Invoke(principal with { Grants = [] }, definition, request, default)).Status == Decision.Denied && counter.Calls == 0,
            "Maintenance manifest granted authority without independent policy");
        Check((await gateway.Invoke(principal, definition, request with { Arguments = JsonSerializer.SerializeToElement(new { path = "/tmp" }) }, default)).Status == Decision.InvalidRequest && counter.Calls == 0,
            "Maintenance gateway accepted path arguments");
        Check((await gateway.Invoke(principal with { Grants = [new(TemporaryMaintenance.Plan, "bastion", TemporaryMaintenance.Resource, true)] }, definition, request, default)).Status == Decision.ApprovalRequired,
            "Maintenance bypassed explicit approval requirement");
        var first = await gateway.Invoke(principal, definition, request, default);
        Check(first.Status == Decision.Executed && counter.Calls == 1, "Authorized maintenance did not execute");
        var replay = await gateway.Invoke(principal, definition, request, default);
        Check(replay.Code == "idempotent-replay" && counter.Calls == 1, "Maintenance replay executed twice");
        Check((await gateway.Invoke(principal with { Grants = [] }, definition, request, default)).Status == Decision.Denied && counter.Calls == 1,
            "Revoked maintenance grant replayed retained result");
        ledger.Close(ticket.ExecutionId, principal.Name);
        Check(ledger.Get(ticket.ExecutionId, principal.Name) is null, "Maintenance run did not close");
        Console.WriteLine($"PASS: {checks} conditional maintenance adapter and independent-policy assertions.");
        return checks;
    }

    private sealed class DisabledPackHandler : HttpMessageHandler
    {
        public List<string> Requests { get; } = [];
        protected override Task<HttpResponseMessage> SendAsync(HttpRequestMessage request, CancellationToken cancellation)
        {
            Requests.Add(request.Method + " " + request.RequestUri!.AbsolutePath);
            return Task.FromResult(new HttpResponseMessage(System.Net.HttpStatusCode.OK) {
                Content = new StringContent("{\"enabled\":false}") });
        }
    }

    private sealed class CountingMaintenanceAdapter : ICapabilityAdapter
    {
        public int Calls;
        public Task<JsonElement> Invoke(CapabilityRequest request, CancellationToken cancellation)
        {
            Calls++;
            return Task.FromResult(JsonSerializer.SerializeToElement(new { status = "planned", executionId = request.ExecutionId }));
        }
    }
}
