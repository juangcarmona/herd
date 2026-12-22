using System.Text;
using System.Text.Json;
using Herd.Contracts;
using Herd.Core;
using static EvidenceHttp;

internal static class FamilyIntentEndpoint
{
    internal const string Route = "/family/v1/plan-intent";
    private const int RequestBytes = 8 * 1024;

    internal static async Task Handle(HttpContext context, DocumentAnswers documents,
        Func<FamilyIntentRequest, Func<bool>, CancellationToken, Task<FamilyIntentResult>> plan)
    {
        context.Response.Headers.CacheControl = "no-store";
        if (!HttpMethods.IsPost(context.Request.Method) || context.Request.QueryString != QueryString.Empty)
        {
            await Error(context, 404, "not-found");
            return;
        }

        try
        {
            var certificate = await context.Connection.GetClientCertificateAsync(context.RequestAborted);
            if (!documents.AllowsClient(certificate))
            {
                await Error(context, 403, "scope-denied");
                return;
            }
            if (!context.Request.HasJsonContentType())
            {
                await Error(context, 400, "invalid-request");
                return;
            }
            using var timeout = CancellationTokenSource.CreateLinkedTokenSource(context.RequestAborted);
            timeout.CancelAfter(TimeSpan.FromSeconds(2));
            var body = await ReadBody(context.Request, RequestBytes, timeout.Token);
            if (body is null)
            {
                await Error(context, 413, "request-too-large");
                return;
            }

            var envelope = Wire.Parse<JsonElement>(body);
            var request = envelope.Deserialize<FamilyIntentRequest>(Wire.Json) ?? throw new JsonException("Missing intent request.");
            var now = DateTimeOffset.UtcNow;
            if (!DocumentAnswers.ValidIntent(request, now) ||
                request.HasCurrentShoppingList is null && envelope.TryGetProperty("hasCurrentShoppingList", out _))
            {
                await Error(context, 400, "invalid-request");
                return;
            }
            bool StillAllowed() => documents.AllowsIntent(certificate, request);
            if (!StillAllowed())
            {
                await Error(context, 403, "scope-denied");
                return;
            }
            var reservation = documents.ReserveIntent(request, now);
            if (reservation != 0)
            {
                await Error(context, reservation, reservation == 409 ? "replay" : "busy");
                return;
            }

            FamilyIntentResult result;
            try
            {
                result = await plan(request, StillAllowed, context.RequestAborted);
            }
            catch (UnauthorizedAccessException)
            {
                await Error(context, 403, "scope-denied");
                return;
            }
            catch (RunBudgetExceededException)
            {
                await Error(context, 429, "run-budget-exceeded");
                return;
            }
            catch (Exception ex) when (ex is HttpRequestException or OperationCanceledException or InvalidOperationException
                or InvalidDataException or IOException or JsonException or KeyNotFoundException or FormatException)
            {
                result = new(request.TurnId, "unavailable", Code: "planner_unavailable");
            }

            if (!StillAllowed())
            {
                await Error(context, 403, "scope-denied");
                return;
            }
            if (request.ExpiresAtUtc <= DateTimeOffset.UtcNow)
                result = new(request.TurnId, "unavailable", Code: "planner_timeout");
            await context.Response.WriteAsJsonAsync(result with { Protocol = request.Protocol }, Wire.Json, context.RequestAborted);
        }
        catch (Exception ex) when (ex is JsonException or DecoderFallbackException)
        {
            await Error(context, 400, "invalid-request");
        }
        catch (OperationCanceledException)
        {
            await Error(context, 408, "request-timeout");
        }
        catch (Exception ex) when (ex is IOException or UnauthorizedAccessException or InvalidDataException)
        {
            await Error(context, 503, "gateway-unavailable");
        }
    }
}
