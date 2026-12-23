using Herd.Contracts;
using Herd.Core;

internal static class PackEndpoints
{
    private static readonly SemaphoreSlim Streams = new(16, 16);
    public static void Map(WebApplication app, PackConversations? pack,
        Func<HttpContext, Principal> principal, Func<HttpContext, AgentDefinition> agent)
    {
        app.MapGet("/operator/pack", () => Asset("pack.html", "text/html"));
        app.MapGet("/operator/pack/app.js", () => Asset("pack.js", "text/javascript"));
        app.MapGet("/operator/pack/live.js", () => Asset("pack-live.js", "text/javascript"));
        app.MapGet("/operator/pack/app.css", () => Asset("pack.css", "text/css"));
        app.MapGet("/operator/pack/tokens.css", () => Asset("pack-tokens.css", "text/css"));
        app.MapGet("/operator/pack/markdown.js", () => Asset("pack-markdown.js", "text/javascript"));
        app.MapGet("/operator/pack/maintenance.js", () => Asset("pack-maintenance.js", "text/javascript"));
        app.MapGet("/operator/pack/workspace.js", () => Asset("workspace.js", "text/javascript"));
        app.MapGet("/operator/pack/agents.js", () => Asset("agents.js", "text/javascript"));
        app.MapGet("/operator/pack/management.html", () => Asset("management.html", "text/html"));
        app.MapGet("/operator/pack/management.css", () => Asset("management.css", "text/css"));
        app.MapGet("/operator/brand/herd-mark.svg", () => Asset("brand/herd-mark.svg", "image/svg+xml"));
        app.MapGet("/operator/brand/brand.css", () => Asset("brand/brand.css", "text/css"));
        app.MapGet("/operator/brand/favicon.svg", () => Asset("brand/favicon.svg", "image/svg+xml"));
        app.MapGet("/operator/brand/favicon-32.png", () => Results.File(Path.Combine(AppContext.BaseDirectory, "wwwroot", "brand", "favicon-32.png"), "image/png"));
        app.MapGet("/operator/brand/apple-touch-icon.png", () => Results.File(Path.Combine(AppContext.BaseDirectory, "wwwroot", "brand", "apple-touch-icon.png"), "image/png"));
        app.MapGet("/agent-icons.js", () => Asset("agent-icons.js", "text/javascript"));
        app.MapGet("/agent-icons.css", () => Asset("agent-icons.css", "text/css"));
        app.MapGet("/animal-icons/LICENSE.txt", () => Asset("animal-icons/LICENSE.txt", "text/plain"));
        // Register only packaged illustrations; request text never selects a filesystem path.
        foreach (var file in Directory.EnumerateFiles(Path.Combine(AppContext.BaseDirectory, "wwwroot", "animal-icons"), "*.svg"))
            app.MapGet("/animal-icons/" + Path.GetFileName(file), () => Results.File(file, "image/svg+xml"));
        IResult Invoke(Func<PackConversations, object?> action)
        {
            if (pack is null) return Results.Json(new { code = "pack-disabled" }, statusCode: 503);
            try
            {
                var result = action(pack);
                return result is null ? Results.NoContent() : Results.Json(result, Wire.Json);
            }
            catch (PackException error)
            {
                var status = error.Code.EndsWith("not-found", StringComparison.Ordinal) ? 404 :
                    error.Code.Contains("denied", StringComparison.Ordinal) || error.Code.Contains("identity", StringComparison.Ordinal) ? 403 :
                    error.Code.Contains("capacity", StringComparison.Ordinal) ? 429 :
                    error.Code.StartsWith("invalid", StringComparison.Ordinal) ? 400 : 409;
                return Results.Json(new { code = error.Code }, statusCode: status);
            }
        }
        app.MapGet("/operator/pack/status", () => Results.Json(pack?.Status() ?? new { enabled = false }, Wire.Json));
        app.MapGet("/operator/pack/threads", () => Invoke(p => p.Threads().Select(t => new { t.Id, t.Title, t.Created })));
        app.MapGet("/operator/pack/threads/{id}", (string id) => Invoke(p => p.Get(id)));
        app.MapGet("/operator/pack/threads/{id}/events", async (string id, HttpContext c) =>
        {
            if (pack is null) { c.Response.StatusCode = 503; return; }
            try { _ = pack.Get(id); } catch (PackException) { c.Response.StatusCode = 404; return; }
            if (!await Streams.WaitAsync(0, c.RequestAborted)) { c.Response.StatusCode = 429; c.Response.Headers.RetryAfter = "2"; return; }
            try
            {
                c.Features.Get<Microsoft.AspNetCore.Http.Features.IHttpResponseBodyFeature>()?.DisableBuffering();
                c.Response.ContentType = "text/event-stream";
                c.Response.Headers.CacheControl = "no-store"; c.Response.Headers["X-Accel-Buffering"] = "no";
                string? previous = null; var heartbeat = DateTimeOffset.UtcNow;
                while (!c.RequestAborted.IsCancellationRequested)
                {
                    var snapshot = System.Text.Json.JsonSerializer.Serialize(pack.Get(id), Wire.Json);
                    if (System.Text.Encoding.UTF8.GetByteCount(snapshot) > 8 * 1024 * 1024)
                    {
                        await c.Response.WriteAsync("event: fallback\ndata: {}\n\n", c.RequestAborted);
                        await c.Response.Body.FlushAsync(c.RequestAborted); return;
                    }
                    if (snapshot != previous)
                    {
                        await c.Response.WriteAsync("event: snapshot\ndata: " + snapshot + "\n\n", c.RequestAborted);
                        await c.Response.Body.FlushAsync(c.RequestAborted); previous = snapshot;
                    }
                    else if (DateTimeOffset.UtcNow - heartbeat > TimeSpan.FromSeconds(10))
                    {
                        await c.Response.WriteAsync(": heartbeat\n\n", c.RequestAborted);
                        await c.Response.Body.FlushAsync(c.RequestAborted); heartbeat = DateTimeOffset.UtcNow;
                    }
                    await Task.Delay(250, c.RequestAborted);
                }
            }
            catch (OperationCanceledException) when (c.RequestAborted.IsCancellationRequested) { }
            catch (IOException) when (c.RequestAborted.IsCancellationRequested) { }
            finally { Streams.Release(); }
        });
        app.MapPost("/operator/pack/threads", async (HttpContext c) =>
        { var command = await Read<CreatePackThread>(c); return Invoke(p => p.Create(command)); });
        app.MapPost("/operator/pack/threads/{id}/messages", async (string id, HttpContext c) =>
        { var command = await Read<SendPackMessage>(c); return Invoke(p => p.Send(id, command)); });
        app.MapPost("/operator/pack/threads/{id}/answers", async (string id, HttpContext c) =>
        { var command = await Read<AnswerPackQuestion>(c); return Invoke(p => p.Answer(id, command)); });
        app.MapPost("/operator/pack/threads/{id}/reset", async (string id, HttpContext c) =>
        { await Empty(c); return Invoke(p => { p.Reset(id); return new { reset = true }; }); });
        app.MapPost("/operator/pack/threads/{id}/turns/{turn}/cancel", async (string id, string turn, HttpContext c) =>
        { await Empty(c); return Invoke(p => { p.Cancel(id, turn); return new { cancelled = true }; }); });
        app.MapPost("/operator/pack/threads/{id}/routines", async (string id, HttpContext c) =>
        { var command = await Read<CreatePackRoutine>(c); return Invoke(p => p.CreateRoutine(id, command)); });
        app.MapPost("/operator/pack/threads/{id}/routines/preview", async (string id, HttpContext c) =>
        { var command = await Read<CreatePackRoutine>(c); return Invoke(p => p.PreviewRoutine(id, command)); });
        app.MapPost("/operator/pack/threads/{id}/routines/{routine}/pause", async (string id, string routine, HttpContext c) =>
        { await Empty(c); return Invoke(p => p.SetRoutinePaused(id, routine, true)); });
        app.MapPost("/operator/pack/threads/{id}/routines/{routine}/resume", async (string id, string routine, HttpContext c) =>
        { await Empty(c); return Invoke(p => p.SetRoutinePaused(id, routine, false)); });
        app.MapPost("/operator/pack/threads/{id}/routines/{routine}/delete", async (string id, string routine, HttpContext c) =>
        { await Empty(c); return Invoke(p => { p.DeleteRoutine(id, routine); return new { deleted = true }; }); });
        app.MapPost("/operator/pack/threads/{id}/routines/{routine}/run", async (string id, string routine, HttpContext c) =>
        { var command = await Read<RoutineRunInput>(c); return Invoke(p => p.RunOperatorRoutineNow(id, routine, command.RequestKey)); });
        app.MapGet("/pack/status", (HttpContext c) => principal(c).Kind == "agent"
            ? Results.Json(pack?.Status() ?? new { enabled = false }, Wire.Json) : Results.StatusCode(403));
        app.MapPost("/pack/claim", async (HttpContext c) =>
        { await Empty(c); return Invoke(p => p.Claim(principal(c), agent(c))); });
        app.MapGet("/pack/turns/{id}", (string id, HttpContext c) => Invoke(p => p.Inspect(principal(c), id)));
        app.MapPost("/pack/complete", async (HttpContext c) =>
        {
            // JSON escaping can use six bytes per retained character. This larger
            // transport allowance applies only after the agent transport boundary.
            var size = c.Features.Get<Microsoft.AspNetCore.Http.Features.IHttpMaxRequestBodySizeFeature>();
            if (size is { IsReadOnly: false }) size.MaxRequestBodySize = 8 * 1024 * 1024;
            var command = await Read<CompletePackTurn>(c); return Invoke(p => p.Complete(principal(c), command));
        });
        app.MapPost("/pack/consult", async (HttpContext c) =>
        { var command = await Read<ConsultPackAgent>(c); return Invoke(p => p.Consult(principal(c), agent(c), command)); });
        app.MapPost("/pack/question", async (HttpContext c) =>
        { var command = await Read<AskPackQuestion>(c); return Invoke(p => p.Ask(principal(c), agent(c), command)); });
        app.MapPost("/pack/steering", async (HttpContext c) =>
        { var command = await Read<PackClaimCommand>(c); return Invoke(p => p.TakeSteering(principal(c), command)); });
        app.MapPost("/pack/wait", async (HttpContext c) =>
        { var command = await Read<PackClaimCommand>(c); return Invoke(p => p.WaitForSpecialist(principal(c), command)); });
        app.MapPost("/pack/routine-report", async (HttpContext c) =>
        { var command = await Read<ReportPackRoutine>(c); return Invoke(p => p.ReportRoutine(principal(c), command)); });
    }
    private static async Task<T> Read<T>(HttpContext c) => Wire.Parse<T>(await new StreamReader(c.Request.Body).ReadToEndAsync(c.RequestAborted));
    private static async Task Empty(HttpContext c) { _ = await Read<System.Text.Json.JsonElement>(c); }
    private sealed record RoutineRunInput(string RequestKey);
    private static IResult Asset(string name, string contentType) =>
        Results.Content(File.ReadAllText(Path.Combine(AppContext.BaseDirectory, "wwwroot", name)), contentType);
}
