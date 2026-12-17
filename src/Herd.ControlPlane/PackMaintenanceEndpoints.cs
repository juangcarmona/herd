using System.Text.Json;
using Herd.Contracts;
using Herd.Core;

internal static class PackMaintenanceEndpoints
{
    public static void Map(WebApplication app, PackConversations? pack, Gateway gateway,
        Func<HttpContext, Principal> principal, Func<HttpContext, AgentDefinition> agent)
    {
        IResult Invoke(Func<object> action)
        {
            if (pack is null) return Results.NotFound();
            try { return Results.Json(action(), Wire.Json); }
            catch (PackException error) { return Error(error); }
        }
        app.MapPost("/pack/maintenance/propose", async (HttpContext context) =>
        {
            var input = await Read<PackClaimCommand>(context);
            return Invoke(() => pack!.ProposeMaintenance(principal(context), agent(context), input));
        });
        app.MapPost("/operator/pack/threads/{thread}/maintenance/{proposal}", async (string thread, string proposal, HttpContext context) =>
        {
            var input = await Read<ConfirmPackMaintenance>(context);
            return Invoke(() => pack!.DecideMaintenance(thread, proposal, input));
        });
        app.MapPost("/pack/maintenance/execute", async (HttpContext context) =>
        {
            if (pack is null) return Results.NotFound();
            var input = await Read<PackClaimCommand>(context);
            var caller = principal(context); var definition = agent(context);
            try
            {
                var turn = pack.MaintenanceWork(caller, input);
                async Task<CapabilityResult> Run(string capability, string operation)
                {
                    var ticket = turn.Ticket!;
                    return await gateway.Invoke(caller, definition, new CapabilityRequest(ticket.ExecutionId, capability,
                        "bastion", TemporaryMaintenance.Resource, JsonSerializer.SerializeToElement(new { }),
                        "pack-maintenance-" + operation, "pack-maintenance-" + operation + "-" + ticket.ExecutionId,
                        ticket.Deadline, []), context.RequestAborted);
                }
                var plan = await Run(TemporaryMaintenance.Plan, "plan");
                CapabilityResult? cleanup = null;
                if (plan.Status == Decision.Executed && plan.Data is { ValueKind: JsonValueKind.Object } data &&
                    data.TryGetProperty("status", out var status) && status.GetString() == "planned")
                    cleanup = await Run(TemporaryMaintenance.Cleanup, "cleanup");
                return Results.Json(pack.FinishMaintenance(caller, input, new(plan, cleanup)), Wire.Json);
            }
            catch (PackException error) { return Error(error); }
        });
    }
    private static IResult Error(PackException error) => Results.Json(new { code = error.Code },
        statusCode: error.Code.EndsWith("not-found", StringComparison.Ordinal) ? 404 :
            error.Code.Contains("denied", StringComparison.Ordinal) || error.Code.Contains("required", StringComparison.Ordinal) ? 403 : 409);
    private static async Task<T> Read<T>(HttpContext context) =>
        Wire.Parse<T>(await new StreamReader(context.Request.Body).ReadToEndAsync(context.RequestAborted));
}
