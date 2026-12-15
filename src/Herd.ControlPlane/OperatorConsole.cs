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
            ? Results.Redirect("/operator/pack") : Asset("console.html", "text/html"));
        app.MapGet("/operator/requests", () => Asset("console.html", "text/html"));
        app.MapGet("/task-card.css", () => Asset("task-card.css", "text/css"));
        app.MapGet("/console.css", () => Asset("console.css", "text/css"));
        app.MapGet("/console-licenses.txt", () => Asset("console-licenses.txt", "text/plain"));
        app.MapGet("/console.js", () => Asset("console.js", "text/javascript"));
        app.MapGet("/text-size.js", () => Asset("text-size.js", "text/javascript"));
        app.MapGet("/operator/catalog", () => Results.Json(new { agents = catalog.List(),
            canApply = Environment.GetEnvironmentVariable("HERD_ALLOW_APPLY") == "1",
            profiles = baseline.InferenceProfiles.Keys, capabilities = Configuration.Capabilities.Order(),
            nodes = baseline.Principals.SelectMany(p => p.Nodes).Distinct().Order() }, Wire.Json));
        app.MapGet("/operator/agents/{name}", (string name) =>
        {
            try { return Results.Json(catalog.Read(name), Wire.Json); }
            catch (KeyNotFoundException) { return Results.NotFound(); }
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
            if (!validation.Valid) return Results.Json(new { error = "Corrige los errores antes de guardar.", validation }, statusCode: 422);
            try { return Results.Json(new { revision = catalog.Save(name, input.Document, input.Revision) }); }
            catch (InvalidOperationException) { return Results.Conflict(new { error = "La definición ha cambiado. Recarga antes de guardar para no sobrescribir otra edición." }); }
            catch (InvalidDataException) { return Results.BadRequest(new { error = "Nombre reservado o límite de agentes alcanzado." }); }
        });
        app.MapPost("/operator/agents/{name}/activate", async Task<IResult> (string name, HttpContext c) =>
        {
            if (Environment.GetEnvironmentVariable("HERD_ALLOW_APPLY") != "1") return Results.StatusCode(403);
            var input = await Read<ActivateInput>(c);
            if (!ledger.TryDrain()) return Results.Conflict(new { error = "Hay una consulta en curso o un despliegue pendiente. Espera a que termine y vuelve a activar." });
            if (!admission.IsIdle) { ledger.Resume(); return Results.Conflict(new { error = "El modelo todavía está finalizando una inferencia. Vuelve a activar cuando termine." }); }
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
                return Results.Accepted(value: new { status = "restarting", name, message = "Definición preparada. Aspire está reiniciando los agentes para aplicarla." });
            }
            catch (Exception ex) when (ex is IOException or InvalidOperationException or InvalidDataException or KeyNotFoundException or OperationCanceledException or System.ComponentModel.Win32Exception)
            {
                if (previous is not null) catalog.Restore(previous);
                ledger.Resume();
                return Results.Conflict(new { error = "No se pudo activar. El borrador se conserva; revisa la revisión y el servicio de Aspire." });
            }
        });
    }
    private static IResult Asset(string name, string contentType) => Results.Content(File.ReadAllText(Path.Combine(AppContext.BaseDirectory, "wwwroot", name)), contentType);
    private static async Task<T> Read<T>(HttpContext c)
    {
        if (!c.Request.HasJsonContentType()) throw new JsonException();
        return Wire.Parse<T>(await new StreamReader(c.Request.Body).ReadToEndAsync(c.RequestAborted));
    }
    private sealed record ValidateInput(string? Name, AgentDocument Document);
    private sealed record SaveInput(string Revision, AgentDocument Document);
    private sealed record ActivateInput(string Revision);
}
