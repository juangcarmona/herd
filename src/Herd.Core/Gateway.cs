using Herd.Contracts;
using System.Text.Json;

namespace Herd.Core;

public sealed record Receipt(string Fingerprint, CapabilityResult Result);
public sealed record NodeReceiptRetention(string Fingerprint, DateTimeOffset RetainUntil);
public sealed class Gateway
{
    private readonly StateStore store;
    private readonly ExecutionLedger ledger;
    private readonly ICapabilityAdapter adapter;
    private readonly ICapabilityAdapter simulation;
    private readonly RuntimeConfig? config;
    private readonly DomusMindAgendaAdapter? domusMind;
    private readonly NodeReadCoordinator? nodeReads;
    private readonly TelemetryQueryAdapter telemetry;
    private readonly InferenceTelemetry? inferenceTelemetry;
    private readonly Dictionary<string, Receipt> receipts;
    private readonly Dictionary<string, NodeReceiptRetention> nodeReceiptRetention;
    private readonly SemaphoreSlim gate = new(1);
    public Gateway(StateStore store, ExecutionLedger ledger, ICapabilityAdapter adapter, RuntimeConfig? config = null,
        NodeReadCoordinator? nodeReads = null, InferenceTelemetry? inferenceTelemetry = null)
    {
        this.store = store; this.ledger = ledger; this.adapter = adapter;
        this.config = config;
        this.nodeReads = nodeReads;
        telemetry = new(config?.TelemetryQuery);
        this.inferenceTelemetry = inferenceTelemetry;
        domusMind = config is null ? null : new DomusMindAgendaAdapter(config);
        simulation = new SimulatedAdapter(store);
        receipts = store.Read("receipts.json", new Dictionary<string, Receipt>());
        nodeReceiptRetention = store.Read("node-read-receipt-retention.json", new Dictionary<string, NodeReceiptRetention>());
    }
    public async Task<CapabilityResult> Invoke(Principal p, AgentDefinition a, CapabilityRequest r, CancellationToken ct)
    {
        var elapsed = System.Diagnostics.Stopwatch.StartNew();
        await gate.WaitAsync(ct);
        try
        {
            using var trace = Admission.Traces.StartActivity("capability");
            CapabilityResult End(Decision status, string code, JsonElement? data = null)
            {
                store.Audit(p.Name, r.ExecutionId, r.Capability, status, code, r.CorrelationId, elapsed.Elapsed.TotalMilliseconds);
                if (status is Decision.ExecutionFailed or Decision.VerificationFailed) Admission.Failures.Add(1);
                Admission.Decisions.Add(1, new KeyValuePair<string, object?>("result", status.ToString()));
                return new(status, code, data);
            }
            if (p.Kind != "agent" || p.Name != a.Name || !Configuration.IsId(r.Capability) || !Configuration.IsId(r.Node) ||
                !Configuration.IsId(r.Resource) || !Guid.TryParseExact(r.ExecutionId, "N", out _) ||
                !Configuration.IsId(r.IdempotencyKey) || !Configuration.IsId(r.CorrelationId) ||
                r.Evidence is null || r.Evidence.Length > 16 || r.Evidence.Any(x => !Configuration.IsId(x)) ||
                r.Arguments.ValueKind != JsonValueKind.Object)
                return End(Decision.InvalidRequest, "invalid-contract");
            if (r.Deadline <= DateTimeOffset.UtcNow || r.Deadline > DateTimeOffset.UtcNow.AddMinutes(5))
                return End(Decision.InvalidRequest, "expired-or-invalid-deadline");
            trace?.SetTag("herd.agent.id", p.Name); trace?.SetTag("herd.execution.id", r.ExecutionId);
            trace?.SetTag("rpc.method", Configuration.Capabilities.Contains(r.Capability) ? r.Capability : "unknown-capability");
            var grant = p.Grants.SingleOrDefault(g => g.Capability == r.Capability && g.Node == r.Node && g.Resource == r.Resource);
            if (!Configuration.Capabilities.Contains(r.Capability) || !a.RequestedCapabilities.Contains(r.Capability) ||
                !a.Nodes.Contains(r.Node) || grant is null)
                return End(Decision.Denied, "scope-or-capability-denied");
            if (grant.ApprovalRequired) return End(Decision.ApprovalRequired, "approval-not-implemented");
            if (r.Capability == "simulation.incident.resolve")
            {
                if (r.Arguments.EnumerateObject().Any(x => x.Name != "expectedState") ||
                    !r.Arguments.TryGetProperty("expectedState", out var state) || state.GetString() != "open")
                    return End(Decision.InvalidRequest, "invalid-simulation-arguments");
            }
            else if (DomusMindReads.Handles(r.Capability))
            {
                if (!DomusMindReads.ValidArguments(r)) return End(Decision.InvalidRequest, "invalid-domusmind-arguments");
            }
            else if (HomeAssistantReads.Handles(r.Capability))
            {
                if (!HomeAssistantReads.ValidArguments(r)) return End(Decision.InvalidRequest, "invalid-household-arguments");
                if (r.Capability == HomeAssistantReads.State && !HomeAssistantReads.PermittedEntity(config, r))
                    return End(Decision.Denied, "household-entity-scope-denied");
            }
            else if (TelemetryReads.Handles(r.Capability))
            {
                if (!TelemetryReads.ValidArguments(r)) return End(Decision.InvalidRequest, "invalid-telemetry-arguments");
                if (r.Capability == TelemetryReads.Traces && !ledger.OwnsRetainedExecution(r.Arguments.GetProperty("executionId").GetString()!, p.Name))
                    return End(Decision.Denied, "telemetry-execution-scope-denied");
            }
            else if (r.Arguments.EnumerateObject().Any()) return End(Decision.InvalidRequest, "arguments-not-supported");
            // Only node reads receive expiry metadata; legacy operation receipts remain untouched.
            if (r.Capability == NodeReadProtocol.Capability)
            {
                var expired = nodeReceiptRetention.Where(x => x.Value.RetainUntil < DateTimeOffset.UtcNow)
                    .Select(x => x.Key).ToArray();
                foreach (var old in expired)
                {
                    // A crash between the two files must never expire a newer reservation.
                    if (receipts.TryGetValue(old, out var saved) && saved.Fingerprint == nodeReceiptRetention[old].Fingerprint)
                        receipts.Remove(old);
                    nodeReceiptRetention.Remove(old);
                }
                if (expired.Length > 0)
                {
                    store.Write("receipts.json", receipts);
                    store.Write("node-read-receipt-retention.json", nodeReceiptRetention);
                }
            }
            var key = p.Name + ":" + r.IdempotencyKey;
            var fingerprint = StateStore.Digest(JsonSerializer.Serialize(r, Wire.Json));
            if (receipts.TryGetValue(key, out var previous))
                return TelemetryReads.Handles(r.Capability) ? previous.Fingerprint != fingerprint
                    ? End(Decision.Denied, "idempotency-conflict") : End(Decision.PreconditionFailed, "fresh-telemetry-request-required") :
                    NodeReadProtocol.Capability == r.Capability ? End(Decision.PreconditionFailed, "fresh-node-authorization-required") :
                    DomusMindReads.Handles(r.Capability) ? End(Decision.PreconditionFailed, "fresh-domusmind-authorization-required") :
                    HomeAssistantReads.Handles(r.Capability) ? End(Decision.PreconditionFailed, "fresh-household-authorization-required") :
                    previous.Fingerprint == fingerprint ? End(previous.Result.Status, "idempotent-replay", previous.Result.Data)
                    : End(Decision.Denied, "idempotency-conflict");
            if (receipts.Count >= 8192) return End(Decision.BudgetExceeded, "receipt-capacity-requires-operator-rotation");
            var run = ledger.Get(r.ExecutionId, p.Name);
            if (run is null || r.Deadline > run.Deadline || !ledger.Charge(r.ExecutionId, p, a))
                return End(Decision.BudgetExceeded, "execution-budget");
            // Persist reservation first: after a crash, never blindly repeat a possibly executed operation.
            receipts[key] = new(fingerprint, new(Decision.ExecutionFailed, "indeterminate-reserved-operation"));
            store.Write("receipts.json", receipts);
            if (r.Capability == NodeReadProtocol.Capability)
            {
                nodeReceiptRetention[key] = new(fingerprint, r.Deadline);
                store.Write("node-read-receipt-retention.json", nodeReceiptRetention);
            }
            CapabilityResult result;
            using var timeout = CancellationTokenSource.CreateLinkedTokenSource(ct, ledger.Cancellation(r.ExecutionId, p.Name));
            timeout.CancelAfter(r.Deadline - DateTimeOffset.UtcNow);
            try
            {
                var data = TelemetryReads.Handles(r.Capability)
                    ? await telemetry.Invoke(p, r, timeout.Token, r.Capability == TelemetryReads.Traces
                        ? inferenceTelemetry?.Read(p.Name).LastOrDefault(s => s.ExecutionId == r.Arguments.GetProperty("executionId").GetString())?.TraceId : null)
                    : r.Capability == NodeReadProtocol.Capability
                    ? await (nodeReads ?? throw new InvalidDataException("Node gateway is disabled.")).Invoke(p, r, timeout.Token)
                    : DomusMindReads.Handles(r.Capability)
                    ? await (domusMind ?? throw new InvalidDataException("DomusMind connection not configured.")).Invoke(p, r, timeout.Token)
                    : await (r.Capability == "simulation.incident.resolve" ? simulation : adapter).Invoke(r, timeout.Token);
                result = End(Decision.Executed, "adapter-completed", data);
            }
            catch (DomusMindReadException e) { result = End(e.Decision, e.Code); }
            catch (NodeReadException e) { result = End(e.Decision, e.Code); }
            catch (TelemetryReadException e) { result = End(e.Decision, e.Code); }
            catch (Exception e) when (DomusMindReads.Handles(r.Capability) && e is HttpRequestException)
            { result = End(Decision.ExecutionFailed, "domusmind-source-unavailable"); }
            catch (Exception e) when (DomusMindReads.Handles(r.Capability) &&
                e is KeyNotFoundException or FormatException or ArgumentException or OverflowException or UnauthorizedAccessException)
            { result = End(Decision.PreconditionFailed, "domusmind-contract-invalid"); }
            catch (InvalidDataException) { result = End(Decision.PreconditionFailed, "preconditions-or-data-invalid"); }
            catch (OperationCanceledException) { result = End(Decision.ExecutionFailed, "cancelled"); }
            catch (Exception ex) when (ex is IOException or InvalidOperationException or JsonException)
            { result = End(Decision.ExecutionFailed, "adapter-unavailable"); }
            // Do not retain family payloads or replay stale evidence after a delegated grant is revoked.
            receipts[key] = new(fingerprint, TelemetryReads.Handles(r.Capability) || NodeReadProtocol.Capability == r.Capability || DomusMindReads.Handles(r.Capability) || HomeAssistantReads.Handles(r.Capability) ? result with { Data = null } : result);
            store.Write("receipts.json", receipts); return result;
        }
        finally { gate.Release(); }
    }
}
