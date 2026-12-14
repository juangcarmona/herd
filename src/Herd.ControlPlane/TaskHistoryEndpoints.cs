using Herd.Contracts;
using Herd.Core;

internal static class TaskHistoryEndpoints
{
    public static void Map(WebApplication app, TaskHistory history, CollaborationCoordinator? collaboration,
        Func<HttpContext, Principal> principal)
    {
        app.MapGet("/tasks", (HttpContext context) =>
            Results.Json(history.Index(principal(context).Name), Wire.Json));
        app.MapGet("/tasks/{id}", (string id, HttpContext context) =>
            history.Get(id, principal(context).Name) is { } task ? Results.Json(task, Wire.Json) : Results.NotFound());
        app.MapPost("/tasks/{id}", async Task<IResult> (string id, HttpContext context) =>
        {
            if (principal(context).Kind != "agent") return Results.StatusCode(403);
            var command = Wire.Parse<RecordTaskQuestion>(await new StreamReader(context.Request.Body).ReadToEndAsync(context.RequestAborted));
            return Results.Json(history.Begin(id, principal(context).Name, command.Question, command.RequestKey), Wire.Json);
        });
        app.MapPost("/tasks/{id}/result", async Task<IResult> (string id, HttpContext context) =>
        {
            if (principal(context).Kind != "agent") return Results.StatusCode(403);
            var command = Wire.Parse<RecordTaskResult>(await new StreamReader(context.Request.Body).ReadToEndAsync(context.RequestAborted));
            return Results.Json(history.Finish(id, principal(context).Name, command), Wire.Json);
        });
        app.MapGet("/operator/tasks", () =>
        {
            var investigations = (collaboration?.List() ?? []).Select(conversation =>
            {
                var question = conversation.Messages.FirstOrDefault(m => m.Kind == "question")?.Text ?? "Investigation";
                return new RequestSummary(conversation.Id, "investigation", "hawk", question[..Math.Min(question.Length, 200)],
                    conversation.Status, conversation.Created);
            });
            return Results.Json(new { items = history.Index().Concat(investigations).OrderByDescending(item => item.Created).ToArray(),
                individualCapacity = TaskHistory.Capacity }, Wire.Json);
        });
        app.MapGet("/operator/tasks/{id}", (string id) =>
            history.Get(id) is { } task ? Results.Json(task, Wire.Json) : Results.NotFound());
    }
}
