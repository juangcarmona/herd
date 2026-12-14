using Herd.Contracts;
using Herd.Core;
using System.Text.Json;

internal static class CollaborationEndpoints
{
    public static void Map(WebApplication app, CollaborationCoordinator? coordinator,
        Func<HttpContext, Principal> principal, Func<HttpContext, AgentDefinition> agent)
    {
        IResult Invoke(Func<CollaborationCoordinator, object?> action)
        {
            if (coordinator is null) return Results.Json(new { code = "collaboration-disabled" }, statusCode: 503);
            try
            {
                var value = action(coordinator);
                return value is null ? Results.NoContent() : Results.Json(value, Wire.Json);
            }
            catch (CollaborationException error)
            {
                int status = error.Code switch
                {
                    "not-found" or "unknown-claim" => 404,
                    "capacity-exhausted" => 429,
                    "invalid-message" or "invalid-idempotency-key" or "invalid-failure-code" => 400,
                    "unknown-principal" or "not-member" or "invalid-worker" or "delegation-denied" => 403,
                    _ => 409
                };
                return Results.Json(new { code = error.Code }, statusCode: status);
            }
        }
        async Task<T> Read<T>(HttpContext context) => Wire.Parse<T>(
            await new StreamReader(context.Request.Body).ReadToEndAsync(context.RequestAborted));
        async Task Empty(HttpContext context)
        {
            var value = await Read<JsonElement>(context);
            if (value.ValueKind != JsonValueKind.Object || value.EnumerateObject().Any()) throw new JsonException("Empty object required.");
        }

        app.MapGet("/operator/conversations/status", () =>
        {
            var ready = coordinator?.IsConfigured == true;
            return Results.Json(new { enabled = coordinator is not null, ready,
                code = coordinator is null ? "collaboration-disabled" : ready ? "ready" : "communication-denied" });
        });
        app.MapGet("/operator/conversations/directory", () => Invoke(c => c.Directory(null)));
        app.MapGet("/operator/conversations", () => Invoke(c => c.List()));
        app.MapGet("/operator/conversations/{id}", (string id) => Invoke(c => c.Get(id)));
        app.MapPost("/operator/conversations", async Task<IResult> (HttpContext context) =>
        {
            var command = await Read<CreateInvestigation>(context);
            return Invoke(c => c.Create(command));
        });
        app.MapPost("/operator/conversations/{id}/cancel", async Task<IResult> (string id, HttpContext context) =>
        {
            await Empty(context); return Invoke(c => c.Cancel(id));
        });
        app.MapGet("/collaboration/status", (HttpContext context) =>
            principal(context).Kind == "agent" ? Results.Json(new { enabled = coordinator is not null }) : Results.StatusCode(403));
        app.MapGet("/collaboration/directory", (HttpContext context) => Invoke(c => c.Directory(principal(context))));
        app.MapPost("/collaboration/claim", async Task<IResult> (HttpContext context) =>
        {
            await Empty(context); return Invoke(c => c.Claim(principal(context), agent(context)));
        });
        app.MapPost("/collaboration/delegate", async Task<IResult> (HttpContext context) =>
        {
            var command = await Read<DelegateInvestigation>(context); return Invoke(c => c.Delegate(principal(context), command));
        });
        app.MapPost("/collaboration/complete", async Task<IResult> (HttpContext context) =>
        {
            var command = await Read<CompleteInvestigation>(context); return Invoke(c => c.Complete(principal(context), command));
        });
        app.MapPost("/collaboration/fail", async Task<IResult> (HttpContext context) =>
        {
            var command = await Read<FailInvestigation>(context); return Invoke(c => c.Fail(principal(context), command));
        });
    }
}
