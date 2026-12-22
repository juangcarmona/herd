using Herd.Contracts;
using Herd.Core;
using System.Text;
using System.Text.Json;
using static EvidenceHttp;

internal static class DocumentAnswerEndpoint
{
    internal static async Task Handle(HttpContext context, DocumentAnswers documents,
        Func<DocumentAnswerRequest, Func<bool>, CancellationToken, Task<DocumentAnswerResult>> complete)
    {
        context.Response.Headers.CacheControl = "no-store";
        if (!HttpMethods.IsPost(context.Request.Method) || context.Request.Path != DocumentAnswers.Route ||
            context.Request.QueryString != QueryString.Empty)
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
            var body = await ReadBody(context.Request, DocumentAnswers.RequestBytes, timeout.Token);
            if (body is null)
            {
                await Error(context, 413, "request-too-large");
                return;
            }
            var request = Wire.Parse<DocumentAnswerRequest>(body);
            var now = DateTimeOffset.UtcNow;
            if (!DocumentAnswers.Valid(request, now))
            {
                await Error(context, 400, "invalid-request");
                return;
            }
            bool StillAllowed() => documents.AllowsClient(certificate, request);
            if (!StillAllowed())
            {
                await Error(context, 403, "scope-denied");
                return;
            }
            if (DocumentAnswers.RequiresConcreteDate(request))
            {
                await Error(context, 422, "concrete-date-required");
                return;
            }
            int reservation = documents.Reserve(request, now);
            if (reservation != 0)
            {
                await Error(context, reservation, reservation == 409 ? "replay" : "busy");
                return;
            }

            DocumentAnswerResult result;
            try
            {
                result = await complete(request, StillAllowed, context.RequestAborted);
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
                await Error(context, 503, "provider-unavailable");
                return;
            }

            if (!StillAllowed())
            {
                await Error(context, 403, "scope-denied");
                return;
            }
            if (request.ExpiresAtUtc <= DateTimeOffset.UtcNow)
            {
                await Error(context, 503, "provider-unavailable");
                return;
            }
            await context.Response.WriteAsJsonAsync(result, Wire.Json, context.RequestAborted);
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
