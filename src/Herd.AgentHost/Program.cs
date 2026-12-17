using System.ClientModel;
using System.ClientModel.Primitives;
using System.ComponentModel;
using System.Net.Http.Json;
using System.Text.Json;
using Herd.Contracts;
using Herd.Core;
using Microsoft.Agents.AI;
using Microsoft.Extensions.AI;
using OpenAI;

var requested = Value("--agent") ?? throw new ArgumentException("--agent required.");
var socket = Environment.GetEnvironmentVariable("HERD_SOCKET") ?? throw new InvalidOperationException("HERD_SOCKET required.");
var state = Environment.GetEnvironmentVariable("HERD_AGENT_STATE") ?? throw new InvalidOperationException("HERD_AGENT_STATE required.");
Directory.CreateDirectory(state);
using var startup = LocalTransport.Client(socket);
AgentDescription? description = null;
for (int attempt = 0; attempt < 50; attempt++)
{
    try { description = Wire.Parse<AgentDescription>(await startup.GetStringAsync("/agent")); break; }
    catch (HttpRequestException) when (attempt < 49) { await Task.Delay(200); }
}
var agent = description!.Definition;
var nativeOnly = TemporaryMaintenance.NativeOnly(agent);
if (requested != agent.Name) throw new UnauthorizedAccessException("Requested identity differs from kernel-authenticated policy.");
if (args.Contains("--validate")) { Console.WriteLine($"ready:{agent.Name}"); return; }
if (nativeOnly && (!args.Contains("--serve") || args.Contains("--pack-worker") || args.Contains("--collaboration-worker")))
    throw new InvalidOperationException("This native-only agent accepts bounded maintenance requests through its service endpoint.");
if (args.Contains("--pack-worker"))
{
    using var stopping = new CancellationTokenSource();
    Console.CancelKeyPress += (_, e) => { e.Cancel = true; stopping.Cancel(); };
    using var terminate = System.Runtime.InteropServices.PosixSignalRegistration.Create(
        System.Runtime.InteropServices.PosixSignal.SIGTERM, context => { context.Cancel = true; stopping.Cancel(); });
    using var gate = new SemaphoreSlim(1);
    await new PackWorker(startup, description, state, gate).RunAsync(stopping.Token);
    return;
}
if (args.Contains("--collaboration-worker"))
{
    using var stopping = new CancellationTokenSource();
    Console.CancelKeyPress += (_, e) => { e.Cancel = true; stopping.Cancel(); };
    using var terminate = System.Runtime.InteropServices.PosixSignalRegistration.Create(
        System.Runtime.InteropServices.PosixSignal.SIGTERM, context => { context.Cancel = true; stopping.Cancel(); });
    using var gate = new SemaphoreSlim(1);
    await new CollaborationWorker(startup, agent, description.Instructions, state, gate, description.Skills).RunAsync(stopping.Token);
    return;
}
if (args.Contains("--serve"))
{
    var builder = WebApplication.CreateBuilder(Array.Empty<string>());
    builder.WebHost.UseUrls("http://0.0.0.0:8080");
    builder.WebHost.ConfigureKestrel(k => k.Limits.MaxRequestBodySize = 8192);
    builder.Services.Configure<Microsoft.AspNetCore.Http.Json.JsonOptions>(o =>
    { o.SerializerOptions.UnmappedMemberHandling = System.Text.Json.Serialization.JsonUnmappedMemberHandling.Disallow; });
    var web = builder.Build();
    using var busy = new SemaphoreSlim(1);
    web.Use(async (context, next) =>
    {
        if (context.Request.Path.StartsWithSegments("/api")) context.Response.Headers.CacheControl = "no-store";
        context.Response.Headers.ContentSecurityPolicy = "default-src 'self'; style-src 'self'; script-src 'self'; frame-ancestors 'none'; base-uri 'none'";
        context.Response.Headers.XContentTypeOptions = "nosniff";
        await next(context);
    });
    web.MapGet("/", () => Results.Content(File.ReadAllText(Path.Combine(AppContext.BaseDirectory, "wwwroot/index.html")), "text/html"));
    web.MapGet("/app.css", () => Results.Content(File.ReadAllText(Path.Combine(AppContext.BaseDirectory, "wwwroot/app.css")), "text/css"));
    web.MapGet("/tokens.css", () => Results.Content(File.ReadAllText(Path.Combine(AppContext.BaseDirectory, "wwwroot/tokens.css")), "text/css"));
    web.MapGet("/task-card.js", () => Results.Content(File.ReadAllText(Path.Combine(AppContext.BaseDirectory, "wwwroot/task-card.js")), "text/javascript"));
    web.MapGet("/task-card.css", () => Results.Content(File.ReadAllText(Path.Combine(AppContext.BaseDirectory, "wwwroot/task-card.css")), "text/css"));
    web.MapGet("/app.js", () => Results.Content(File.ReadAllText(Path.Combine(AppContext.BaseDirectory, "wwwroot/app.js")), "text/javascript"));
    web.MapGet("/text-size.js", () => Results.Content(File.ReadAllText(Path.Combine(AppContext.BaseDirectory, "wwwroot/text-size.js")), "text/javascript"));
    web.MapGet("/agent-icons.js", () => Results.Content(File.ReadAllText(Path.Combine(AppContext.BaseDirectory, "wwwroot/agent-icons.js")), "text/javascript"));
    web.MapGet("/agent-icons.css", () => Results.Content(File.ReadAllText(Path.Combine(AppContext.BaseDirectory, "wwwroot/agent-icons.css")), "text/css"));
    web.MapGet("/animal-icons/LICENSE.txt", () => Results.Content(File.ReadAllText(Path.Combine(AppContext.BaseDirectory, "wwwroot/animal-icons/LICENSE.txt")), "text/plain"));
    foreach (var file in Directory.EnumerateFiles(Path.Combine(AppContext.BaseDirectory, "wwwroot", "animal-icons"), "*.svg"))
        web.MapGet("/animal-icons/" + Path.GetFileName(file), () => Results.File(file, "image/svg+xml"));
    web.MapGet("/api/agent", () => Results.Json(new { name = agent.Name, agent.Nodes, capabilities = agent.RequestedCapabilities,
        state = busy.CurrentCount == 0 ? "working" : "ready", deployment = "isolated-container", budgets = agent.Budgets }, Wire.Json));
    web.MapGet("/api/telemetry", async Task<IResult> (HttpContext context) =>
    {
        try
        {
            using var timeout = CancellationTokenSource.CreateLinkedTokenSource(context.RequestAborted);
            timeout.CancelAfter(TimeSpan.FromSeconds(4));
            using var probe = LocalTransport.Client(socket);
            using var response = await probe.GetAsync("/telemetry", timeout.Token);
            return response.IsSuccessStatusCode ? Results.Text(await response.Content.ReadAsStringAsync(timeout.Token), "application/json") : Results.StatusCode((int)response.StatusCode);
        }
        catch (Exception ex) when (ex is HttpRequestException or OperationCanceledException) { return Results.StatusCode(503); }
    });
    web.MapGet("/api/tasks", async Task<IResult> (HttpContext context) =>
    {
        try
        {
            using var timeout = CancellationTokenSource.CreateLinkedTokenSource(context.RequestAborted);
            timeout.CancelAfter(TimeSpan.FromSeconds(4));
            using var probe = LocalTransport.Client(socket);
            using var response = await probe.GetAsync("/tasks", timeout.Token);
            return Results.Text(await response.Content.ReadAsStringAsync(timeout.Token), "application/json", statusCode: (int)response.StatusCode);
        }
        catch (Exception ex) when (ex is HttpRequestException or OperationCanceledException) { return Results.StatusCode(503); }
    });
    web.MapGet("/api/tasks/{id}", async Task<IResult> (string id, HttpContext context) =>
    {
        if (!Guid.TryParseExact(id, "N", out _)) return Results.BadRequest();
        try
        {
            using var timeout = CancellationTokenSource.CreateLinkedTokenSource(context.RequestAborted);
            timeout.CancelAfter(TimeSpan.FromSeconds(4));
            using var probe = LocalTransport.Client(socket);
            using var response = await probe.GetAsync("/tasks/" + id, timeout.Token);
            return Results.Text(await response.Content.ReadAsStringAsync(timeout.Token), "application/json", statusCode: (int)response.StatusCode);
        }
        catch (Exception ex) when (ex is HttpRequestException or OperationCanceledException) { return Results.StatusCode(503); }
    });
    web.MapGet("/api/roster", async Task<IResult> () =>
    {
        try
        {
            using var timeout = new CancellationTokenSource(TimeSpan.FromSeconds(3));
            using var probe = LocalTransport.Client(socket);
            return Results.Text(await probe.GetStringAsync("/roster", timeout.Token), "application/json");
        }
        catch (Exception ex) when (ex is HttpRequestException or OperationCanceledException) { return Results.StatusCode(503); }
    });
    web.MapGet("/health/ready", async () =>
    {
        try
        {
            using var timeout = new CancellationTokenSource(TimeSpan.FromSeconds(2));
            using var probe = LocalTransport.Client(socket);
            using var response = await probe.GetAsync("/health/ready", timeout.Token);
            return response.IsSuccessStatusCode ? Results.Json(new { status = "ready", agent = agent.Name, identityVerified = true }) : Results.StatusCode(503);
        }
        catch (Exception ex) when (ex is HttpRequestException or OperationCanceledException) { return Results.StatusCode(503); }
    });
    web.MapPost("/api/maintenance", async Task<IResult> (HttpContext context) =>
    {
        if (!agent.RequestedCapabilities.Contains(TemporaryMaintenance.Plan) ||
            !agent.RequestedCapabilities.Contains(TemporaryMaintenance.Cleanup) || !agent.Nodes.Contains("bastion"))
            return Results.StatusCode(404);
        if (!context.Request.HasJsonContentType()) return Results.BadRequest(new { error = "JSON is required." });
        MaintenanceInput input;
        try { input = Wire.Parse<MaintenanceInput>(await new StreamReader(context.Request.Body).ReadToEndAsync(context.RequestAborted)); }
        catch (JsonException) { return Results.BadRequest(new { error = "Invalid maintenance request." }); }
        if (input.EventId is not null && !Configuration.IsId(input.EventId))
            return Results.BadRequest(new { error = "A valid event identifier is required." });
        if (!await busy.WaitAsync(0, context.RequestAborted))
            return Results.Conflict(new { error = "The agent is handling another operation.", code = "agent-busy" });
        try { return Results.Json(await RunMaintenance(input.EventId, context.RequestAborted), Wire.Json); }
        catch (OperationCanceledException)
        { return Results.Json(new { error = "Maintenance was cancelled or timed out; inspect its receipt before retrying." }, statusCode: 408); }
        catch (Exception ex) when (ex is HttpRequestException or IOException or InvalidOperationException or JsonException)
        {
            web.Logger.LogWarning("Agent {Agent} maintenance failed: {ErrorType}", agent.Name, ex.GetType().Name);
            return Results.Json(new { error = "Maintenance failed; inspect gateway receipts before retrying." }, statusCode: 503);
        }
        finally { busy.Release(); }
    });
    web.MapPost("/api/chat", async Task<IResult> (HttpContext context) =>
    {
        if (nativeOnly) return Results.StatusCode(404);
        if (!context.Request.HasJsonContentType()) return Results.BadRequest(new { error = "JSON is required." });
        ChatInput input;
        try { input = Wire.Parse<ChatInput>(await new StreamReader(context.Request.Body).ReadToEndAsync(context.RequestAborted)); }
        catch (JsonException) { return Results.BadRequest(new { error = "Invalid request." }); }
        if (string.IsNullOrWhiteSpace(input.Message) || input.Message.Length > 4096 || (input.RequestId is not null && !Configuration.IsId(input.RequestId)) || (input.RetainPublicQuery && input.RequestId is null)) return Results.BadRequest(new { error = "Enter a query of up to 4096 characters with a valid identifier." });
        if (input.RetainPublicQuery)
        {
            try
            {
                using var timeout = CancellationTokenSource.CreateLinkedTokenSource(context.RequestAborted);
                timeout.CancelAfter(TimeSpan.FromSeconds(4));
                using var probe = LocalTransport.Client(socket);
                var index = Wire.Parse<RequestSummary[]>(await probe.GetStringAsync("/tasks", timeout.Token));
                var accepted = index.SingleOrDefault(task => task.RequestKey == input.RequestId);
                if (accepted is not null)
                {
                    var retained = Wire.Parse<AgentTask>(await probe.GetStringAsync("/tasks/" + accepted.Id, timeout.Token));
                    if (retained.Question != input.Message) return Results.Conflict(new { error = "This identifier belongs to another question.", code = "request-key-conflict" });
                    if (retained.Status == "returned") return Results.Json(new Assessment(retained.Answer!, retained.Id));
                    return Results.Conflict(new { error = "This request is already saved. Check its history before sending another.", executionId = retained.Id, retained.Status });
                }
            }
            catch (Exception ex) when (ex is HttpRequestException or OperationCanceledException)
            { return Results.Json(new { error = "History could not be checked. No new model query was started.", code = "history-unavailable" }, statusCode: 503); }
        }
        if (!await busy.WaitAsync(0, context.RequestAborted)) return Results.Conflict(new { error = "The agent is handling another query.", code = "agent-busy" });
        try { return Results.Json(await Run(input.Message, null, context.RequestAborted, input.RequestId, input.RetainPublicQuery)); }
        catch (HistoryAdmissionException)
        { return Results.Json(new { error = "The request could not be saved. No model query was started. Check history availability or capacity.", code = "history-admission-blocked" }, statusCode: 503); }
        catch (OperationCanceledException) { return Results.Json(new { error = "The query was cancelled or timed out." }, statusCode: 408); }
        catch (Exception ex) when (ex is HttpRequestException or ClientResultException or IOException or InvalidOperationException)
        { web.Logger.LogWarning("Agent {Agent} request failed: {ErrorType}", agent.Name, ex.GetType().Name); return Results.Json(new { error = "The query failed. Check agent status and limits in Aspire." }, statusCode: 503); }
        finally { busy.Release(); }
    });
    Console.WriteLine($"Herd agent {agent.Name} ready; kernel-authenticated identity; independently granted capabilities.");
    var worker = nativeOnly ? Task.CompletedTask :
        new CollaborationWorker(startup, agent, description.Instructions, state, busy, description.Skills)
            .RunAsync(web.Lifetime.ApplicationStopping);
    var packWorker = nativeOnly ? Task.CompletedTask :
        new PackWorker(startup, description, state, busy).RunAsync(web.Lifetime.ApplicationStopping);
    try { await web.RunAsync(); }
    finally
    {
        web.Lifetime.StopApplication();
        await Task.WhenAll(worker, packWorker);
    }
    return;
}
Console.WriteLine((await Run(Value("--prompt") ?? "Read your authorized observations and provide one concise evidence-based assessment. State unavailable data explicitly.", Value("--event"), CancellationToken.None)).Answer);
async Task<MaintenanceAssessment> RunMaintenance(string? eventId, CancellationToken cancellation)
{
    using var client = LocalTransport.Client(socket);
    using var ownLock = new FileStream(Path.Combine(state, "run.lock"), FileMode.OpenOrCreate, FileAccess.ReadWrite, FileShare.None);
    using var begin = await client.PostAsJsonAsync("/runs", new BeginRun(eventId ?? "maintenance-" + Guid.NewGuid().ToString("N")), Wire.Json, cancellation);
    begin.EnsureSuccessStatusCode();
    var ticket = Wire.Parse<RunTicket>(await begin.Content.ReadAsStringAsync(cancellation));
    try
    {
        using var timeout = CancellationTokenSource.CreateLinkedTokenSource(cancellation);
        timeout.CancelAfter(ticket.Deadline - DateTimeOffset.UtcNow);
        async Task<CapabilityResult> InvokeMaintenance(string capability, string operation)
        {
            var request = new CapabilityRequest(ticket.ExecutionId, capability, "bastion", TemporaryMaintenance.Resource,
                JsonSerializer.SerializeToElement(new { }), "maintenance-" + operation,
                "maintenance-" + operation + "-" + ticket.ExecutionId, ticket.Deadline, []);
            using var response = await client.PostAsJsonAsync("/capabilities", request, Wire.Json, timeout.Token);
            response.EnsureSuccessStatusCode();
            return Wire.Parse<CapabilityResult>(await response.Content.ReadAsStringAsync(timeout.Token));
        }
        var plan = await InvokeMaintenance(TemporaryMaintenance.Plan, "plan");
        CapabilityResult? cleanup = null;
        if (plan.Status == Decision.Executed && plan.Data is { ValueKind: JsonValueKind.Object } data &&
            data.TryGetProperty("status", out var status) && status.ValueKind == JsonValueKind.String && status.GetString() == "planned")
            cleanup = await InvokeMaintenance(TemporaryMaintenance.Cleanup, "cleanup");
        return new(ticket.ExecutionId, plan, cleanup);
    }
    finally
    {
        try
        {
            using var timeout = new CancellationTokenSource(TimeSpan.FromSeconds(5));
            using var close = await client.PostAsync($"/runs/{ticket.ExecutionId}/close", null, timeout.Token);
        }
        catch (Exception ex) when (ex is HttpRequestException or OperationCanceledException)
        { Console.Error.WriteLine("Maintenance run close not acknowledged; gateway deadline remains authoritative."); }
    }
}
async Task<Assessment> Run(string prompt, string? eventOverride, CancellationToken requestCancellation, string? requestId = null, bool retainPublicQuery = false)
{
    if (nativeOnly) throw new InvalidOperationException("Native-only agents cannot enter model execution.");
    using var fresh = args.Contains("--serve") ? LocalTransport.Client(socket) : null;
    var client = fresh ?? startup;
// A local advisory lock complements the independent gateway's persistent per-agent concurrency budget.
using var ownLock = new FileStream(Path.Combine(state, "run.lock"), FileMode.OpenOrCreate, FileAccess.ReadWrite, FileShare.None);
var eventId = eventOverride ?? requestId ?? "manual-" + Guid.NewGuid().ToString("N");
using var begin = await client.PostAsJsonAsync("/runs", new BeginRun(eventId), Wire.Json); begin.EnsureSuccessStatusCode();
var ticket = Wire.Parse<RunTicket>(await begin.Content.ReadAsStringAsync());
client.DefaultRequestHeaders.Add("X-Herd-Execution", ticket.ExecutionId);
using var cancel = new CancellationTokenSource(ticket.Deadline - DateTimeOffset.UtcNow);
using var linked = CancellationTokenSource.CreateLinkedTokenSource(cancel.Token, requestCancellation);
bool recordPublicQuery = retainPublicQuery && args.Contains("--serve") && eventOverride is null;
bool historyAccepted = false, historyCompleted = false;
string failureStatus = "failed";
try
{
    if (recordPublicQuery)
    {
        using var recorded = await client.PostAsJsonAsync($"/tasks/{ticket.ExecutionId}", new RecordTaskQuestion(prompt, requestId), Wire.Json, linked.Token);
        if (!recorded.IsSuccessStatusCode) throw new HistoryAdmissionException();
        historyAccepted = true;
    }
    var householdSources = Wire.Parse<AgentDescription>(await client.GetStringAsync("/agent", linked.Token)).HouseholdSources;
    var tools = AgentReadTools.Create(agent, ticket, client, linked.Token, householdSources);
    var openai = new OpenAIClient(new ApiKeyCredential("gateway-no-secret"), new OpenAIClientOptions
    {
        Endpoint = new Uri("http://herd.local/v1"), Transport = new HttpClientPipelineTransport(client), RetryPolicy = new ClientRetryPolicy(0)
    });
    using var chat = openai.GetChatClient(agent.InferenceProfile).AsIChatClient().AsBuilder()
        .UseFunctionInvocation(configure: c => c.MaximumIterationsPerRequest = agent.Budgets.MaxIterations).Build();
    using var skills = new AgentSkillContext(agent, description.Skills);
    var presentation = recordPublicQuery
        ? "\nHuman-facing operator presentation: preserve any declared machine-readable output contract; do not add prose outside it. " +
            "Otherwise lead with a concise conclusion and use Markdown tables for repeated sensor readings or agenda entries when supported by evidence. " +
            "Keep unknown values and missing evidence explicit; never invent rooms, times, readings or source freshness."
        : "";
    var ai = chat.AsAIAgent(new ChatClientAgentOptions
    {
        Name = agent.Name, AIContextProviders = skills.Provider is null ? [] : [skills.Provider],
        ChatOptions = new() { Instructions = skills.RequiredInstructions + description.Instructions + ExecutionBudgetContext.Describe(agent, ticket) + presentation +
            "\nAuthenticated runtime definition; use exact capability and node identifiers. Requested capabilities remain subject to independent gateway grants.\n" +
            JsonSerializer.Serialize(new { agent.Name, agent.Nodes, agent.RequestedCapabilities, householdSources }, Wire.Json), Tools = tools,
            MaxOutputTokens = agent.Budgets.MaxOutputTokens, Temperature = 0.1f }
    });
    var input = prompt;
    if (input.Length > 4096) throw new ArgumentException("Prompt size limit.");
    var result = await ai.RunAsync(input, cancellationToken: linked.Token);
    if (recordPublicQuery)
    {
        using var saved = await client.PostAsJsonAsync($"/tasks/{ticket.ExecutionId}/result",
            new RecordTaskResult("returned", result.Text), Wire.Json, linked.Token);
        saved.EnsureSuccessStatusCode(); historyCompleted = true;
    }
    // Operational metadata only; the public result is retained separately as operator product data.
    File.WriteAllText(Path.Combine(state, "last-run.json"), JsonSerializer.Serialize(new { ticket.ExecutionId, agent.Name, completedAt = DateTimeOffset.UtcNow, status = "completed" }, Wire.Json));
    return new(result.Text, ticket.ExecutionId);
}
catch (OperationCanceledException) { failureStatus = "cancelled"; throw; }
finally
{
    if (historyAccepted && !historyCompleted)
    {
        try
        {
            using var timeout = new CancellationTokenSource(TimeSpan.FromSeconds(4));
            using var failed = await client.PostAsJsonAsync($"/tasks/{ticket.ExecutionId}/result",
                new RecordTaskResult(failureStatus), Wire.Json, timeout.Token);
        }
        catch (Exception ex) when (ex is HttpRequestException or OperationCanceledException)
        { Console.Error.WriteLine("Public task termination not acknowledged; retained history remains uncertain."); }
    }
    try { using var timeout = new CancellationTokenSource(TimeSpan.FromSeconds(5)); using var close = await client.PostAsync($"/runs/{ticket.ExecutionId}/close", null, timeout.Token); }
    catch (Exception ex) when (ex is HttpRequestException or OperationCanceledException) { Console.Error.WriteLine("Run close not acknowledged; gateway deadline remains authoritative."); }
}
}
string? Value(string name) { int i = Array.IndexOf(args, name); return i >= 0 && i + 1 < args.Length ? args[i + 1] : null; }

sealed record ChatInput(string Message, string? RequestId = null, bool RetainPublicQuery = false);
sealed record MaintenanceInput(string? EventId = null);
sealed record MaintenanceAssessment(string ExecutionId, CapabilityResult Plan, CapabilityResult? Cleanup);

sealed record Assessment(string Answer, string ExecutionId);
sealed class HistoryAdmissionException : InvalidOperationException { }
