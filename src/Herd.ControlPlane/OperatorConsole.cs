using Herd.Contracts;
using Herd.Core;
using System.Diagnostics;
using System.Text.Json;

internal static class OperatorConsole
{
    public static void Map(WebApplication app, AgentCatalog catalog, RuntimeConfig baseline, ExecutionLedger ledger, Admission admission)
    {
        app.Use(async (context, next) =>
        {
            context.Response.Headers.CacheControl = "no-store";
            context.Response.Headers.ContentSecurityPolicy = "default-src 'self'; style-src 'self' 'unsafe-inline'; script-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'";
            context.Response.Headers.XContentTypeOptions = "nosniff";
            await next(context);
        });
        app.MapGet("/", (HttpContext context) => baseline.Pack?.Enabled == true && context.Request.Query.Count == 0
            ? Results.Redirect("/operator/pack") : Asset("pack.html", "text/html"));
        app.MapGet("/operator/requests", () => Asset("pack.html", "text/html"));
        app.MapGet("/task-card.css", () => Asset("task-card.css", "text/css"));
        app.MapGet("/console.css", () => Asset("management.css", "text/css"));
        app.MapGet("/console-licenses.txt", () => Asset("console-licenses.txt", "text/plain"));
        app.MapGet("/console.js", () => Asset("console.js", "text/javascript"));
        app.MapGet("/text-size.js", () => Asset("text-size.js", "text/javascript"));
        app.MapGet("/operator/catalog", () => Results.Json(new { agents = catalog.List(),
            canApply = Environment.GetEnvironmentVariable("HERD_ALLOW_APPLY") == "1",
            species = catalog.Species().Select(s => new { species = s, revision = AgentCatalog.LibraryRevision(s) }),
            agentProfiles = catalog.Profiles(),
            profiles = baseline.InferenceProfiles.Keys, capabilities = Configuration.Capabilities.Order(),
            nodes = baseline.Principals.SelectMany(p => p.Nodes).Distinct().Order() }, Wire.Json));
        app.MapGet("/operator/agents/{name}", (string name) =>
        {
            try { return Results.Json(catalog.Read(name), Wire.Json); }
            catch (KeyNotFoundException) { return Results.NotFound(); }
        });
        IResult CatalogCall(Func<object> action)
        {
            try { return Results.Json(action(), Wire.Json); }
            catch (KeyNotFoundException) { return Results.NotFound(); }
            catch (InvalidDataException e) { return Results.Json(new { error = e.Message }, statusCode: 422); }
            catch (InvalidOperationException e) { return Results.Conflict(new { error = e.Message }); }
        }
        app.MapPost("/operator/species/{id}", async Task<IResult> (string id, HttpContext c) =>
        {
            var input = await Read<SpeciesInput>(c);
            if (input.Species is null || input.Species.Id != id) return Results.BadRequest(new { error = "Species identity mismatch." });
            return CatalogCall(() => new { revision = catalog.SaveSpecies(input.Species, input.Revision) });
        });
        app.MapPost("/operator/profiles/{id}", async Task<IResult> (string id, HttpContext c) =>
        {
            var input = await Read<ProfileInput>(c);
            return CatalogCall(() => catalog.PublishProfile(id, input.Title, input.Document, input.ExpectedVersion));
        });
        app.MapPost("/operator/agents/{name}/archive", async Task<IResult> (string name, HttpContext c) =>
        {
            var input = await Read<ArchiveInput>(c);
            return CatalogCall(() => { catalog.SetArchived(name, input.Revision, input.Archived); return new { archived = input.Archived }; });
        });
        app.MapPost("/operator/validate", async Task<IResult> (HttpContext c) =>
        {
            var input = await Read<ValidateInput>(c);
            return Results.Json(catalog.Validate(input.Document, input.Name), Wire.Json);
        });
        app.MapPost("/operator/agents/{name}", async Task<IResult> (string name, HttpContext c) =>
        {
            var input = await Read<SaveInput>(c);
            var validation = catalog.Validate(input.Document, name);
            if (!validation.Valid) return Results.Json(new { error = "Fix the errors before saving.", validation }, statusCode: 422);
            try { return Results.Json(new { revision = catalog.Save(name, input.Document, input.Revision) }); }
            catch (InvalidOperationException) { return Results.Conflict(new { error = "The definition changed. Reload before saving to avoid overwriting another edit." }); }
            catch (InvalidDataException) { return Results.BadRequest(new { error = "Reserved name or agent capacity reached." }); }
        });
        app.MapPost("/operator/agents/{name}/activate", async Task<IResult> (string name, HttpContext c) =>
        {
            if (Environment.GetEnvironmentVariable("HERD_ALLOW_APPLY") != "1") return Results.StatusCode(403);
            var input = await Read<ActivateInput>(c);
            if (!ledger.TryDrain()) return Results.Conflict(new { error = "A query or deployment is active. Wait for it to finish before activating." });
            if (!admission.IsIdle) { ledger.Resume(); return Results.Conflict(new { error = "The model is still completing inference. Activate after it finishes." }); }
            CatalogState? previous = null;
            try
            {
                previous = catalog.Activate(name, input.Revision);
                // The only host action is this fixed user service restart, never caller text or shell.
                var start = new ProcessStartInfo("/usr/bin/systemd-run") { UseShellExecute = false, RedirectStandardOutput = true, RedirectStandardError = true };
                foreach (var argument in new[] { "--user", "--quiet", "--collect", "--on-active=3s", "/usr/bin/systemctl", "--user", "restart", "bastion-aspire-lan.service" }) start.ArgumentList.Add(argument);
                using var process = Process.Start(start) ?? throw new IOException();
                using var timeout = new CancellationTokenSource(TimeSpan.FromSeconds(5));
                await process.WaitForExitAsync(timeout.Token);
                if (process.ExitCode != 0) throw new IOException();
                return Results.Accepted(value: new { status = "restarting", name, message = "Definition prepared. Aspire is restarting agents to apply it." });
            }
            catch (Exception ex) when (ex is IOException or InvalidOperationException or InvalidDataException or KeyNotFoundException or OperationCanceledException or System.ComponentModel.Win32Exception)
            {
                if (previous is not null) catalog.Restore(previous);
                ledger.Resume();
                return Results.Conflict(new { error = "Activation failed. The draft is retained; check its revision and the Aspire service." });
            }
        });
    }
    private static IResult Asset(string name, string contentType) => Results.Content(File.ReadAllText(Path.Combine(AppContext.BaseDirectory, "wwwroot", name)), contentType);
    private static async Task<T> Read<T>(HttpContext c)
    {
        if (!c.Request.HasJsonContentType()) throw new JsonException();
        return Wire.Parse<T>(await new StreamReader(c.Request.Body).ReadToEndAsync(c.RequestAborted));
    }
    private sealed record SpeciesInput(string Revision, AgentSpecies Species);
    private sealed record ProfileInput(string Title, AgentDocument Document, int ExpectedVersion);
    private sealed record ArchiveInput(string Revision, bool Archived);
    private sealed record ValidateInput(string? Name, AgentDocument Document);
    private sealed record SaveInput(string Revision, AgentDocument Document);
    private sealed record ActivateInput(string Revision);
}
