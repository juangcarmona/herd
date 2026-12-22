using Microsoft.AspNetCore.Http.Features;
using Herd.Contracts;
using Herd.Core;
using System.Text;
using System.Text.Json;
using static EvidenceHttp;

internal static class DocumentSynopsisEndpoint
{
    internal static async Task Handle(HttpContext context, DocumentAnswers documents,
        Func<DocumentSynopsisRequest, Func<bool>, CancellationToken, Task<DocumentSynopsisResult>> complete)
    {
        context.Response.Headers.CacheControl = "no-store";
        if (!HttpMethods.IsPost(context.Request.Method) || context.Request.Path != DocumentSynopsis.Route
            || context.Request.QueryString != QueryString.Empty) { await Error(context, 404, "not-found"); return; }
        try
        {
            var certificate = await context.Connection.GetClientCertificateAsync(context.RequestAborted);
            if (!documents.AllowsClient(certificate)) { await Error(context, 403, "scope-denied"); return; }
            if (!context.Request.HasJsonContentType()) { await Error(context, 400, "invalid-request"); return; }
            var size = context.Features.Get<IHttpMaxRequestBodySizeFeature>();
            if (size is { IsReadOnly: false }) size.MaxRequestBodySize = DocumentSynopsis.RequestBytes;
            using var timeout = CancellationTokenSource.CreateLinkedTokenSource(context.RequestAborted);
            timeout.CancelAfter(TimeSpan.FromSeconds(3));
            var body = await ReadBody(context.Request, DocumentSynopsis.RequestBytes, timeout.Token);
            if (body is null) { await Error(context, 413, "request-too-large"); return; }
            var request = Wire.Parse<DocumentSynopsisRequest>(body);
            if (!DocumentSynopsis.Valid(request, DateTimeOffset.UtcNow)) { await Error(context, 400, "invalid-request"); return; }
            bool StillAllowed() => documents.AllowsSynopsis(certificate, request);
            if (!StillAllowed()) { await Error(context, 403, "scope-denied"); return; }
            var reservation = documents.ReserveSynopsis(request, DateTimeOffset.UtcNow);
            if (reservation != 0) { await Error(context, reservation, reservation == 409 ? "replay" : "busy"); return; }
            DocumentSynopsisResult result;
            try { result = await complete(request, StillAllowed, context.RequestAborted); }
            catch (JsonException) { await Error(context, 503, "provider-unavailable"); return; }
            if (!StillAllowed()) { await Error(context, 403, "scope-denied"); return; }
            if (request.ExpiresAtUtc <= DateTimeOffset.UtcNow) { await Error(context, 503, "provider-unavailable"); return; }
            await context.Response.WriteAsJsonAsync(result, Wire.Json, context.RequestAborted);
        }
        catch (UnauthorizedAccessException) { await Error(context, 403, "scope-denied"); }
        catch (RunBudgetExceededException) { await Error(context, 429, "run-budget-exceeded"); }
        catch (DocumentSynopsisBudgetException) { await Error(context, 413, "input-budget-exceeded"); }
        catch (Exception ex) when (ex is JsonException or DecoderFallbackException) { await Error(context, 400, "invalid-request"); }
        catch (Exception ex) when (ex is HttpRequestException or OperationCanceledException or InvalidOperationException
            or InvalidDataException or IOException or KeyNotFoundException or FormatException)
        { await Error(context, 503, "provider-unavailable"); }
    }
}
