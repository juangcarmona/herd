using Herd.Contracts;
using Herd.Core;
using System.Text;
using System.Text.Json;

internal static class FamilySynthesisEndpoint
{
    internal static async Task Handle(HttpContext context, FamilySynthesis family,
        Func<FamilySynthesisRequest, Func<bool>, CancellationToken, Task<FamilySynthesisResult>> complete)
    {
        context.Response.Headers.CacheControl = "no-store";
        if (!HttpMethods.IsPost(context.Request.Method) || context.Request.Path != FamilySynthesis.Route ||
            context.Request.QueryString != QueryString.Empty)
        {
            await Error(context, 404, "not-found");
            return;
        }

        try
        {
            var certificate = await context.Connection.GetClientCertificateAsync(context.RequestAborted);
            var grant = family.ResolveClient(certificate);
            if (grant is null)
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
            var body = await ReadBody(context.Request, timeout.Token);
            if (body is null)
            {
                await Error(context, 413, "request-too-large");
                return;
            }
            var request = Wire.Parse<FamilySynthesisRequest>(body);
            var now = DateTimeOffset.UtcNow;
            if (!FamilySynthesis.Valid(request, now))
            {
                await Error(context, 400, "invalid-request");
                return;
            }
            bool StillAllowed() => FamilySynthesis.Matches(family.ResolveClient(certificate), request);
            if (!FamilySynthesis.Matches(grant, request) || !StillAllowed())
            {
                await Error(context, 403, "scope-denied");
                return;
            }
            int reservation = family.Reserve(request, now);
            if (reservation != 0)
            {
                await Error(context, reservation, reservation == 409 ? "replay" : "busy");
                return;
            }
            if (request.Status == "unavailable")
            {
                await Error(context, 503, "provider-unavailable");
                return;
            }

            FamilySynthesisResult result;
            try
            {
                result = await complete(request, StillAllowed, context.RequestAborted);
            }
            catch (UnauthorizedAccessException)
            {
                await Error(context, 403, "scope-denied");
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
            if (FamilySynthesis.ExpiresAt(request) < DateTimeOffset.UtcNow)
            {
                await Error(context, 503, "provider-unavailable");
                return;
            }
            await context.Response.WriteAsJsonAsync(result, Wire.Json, context.RequestAborted);
        }
        catch (Exception ex) when (ex is JsonException or DecoderFallbackException)
        { await Error(context, 400, "invalid-request"); }
        catch (OperationCanceledException)
        { await Error(context, 408, "request-timeout"); }
        catch (Exception ex) when (ex is IOException or UnauthorizedAccessException or InvalidDataException)
        { await Error(context, 503, "gateway-unavailable"); }
    }

    private static async Task<string?> ReadBody(HttpRequest request, CancellationToken ct)
    {
        if (request.ContentLength > FamilySynthesis.RequestBytes) return null;
        var buffer = new byte[FamilySynthesis.RequestBytes + 1];
        int offset = 0;
        while (offset < buffer.Length)
        {
            int read = await request.Body.ReadAsync(buffer.AsMemory(offset), ct);
            if (read == 0) return new UTF8Encoding(false, true).GetString(buffer, 0, offset);
            offset += read;
        }
        return null;
    }

    private static Task Error(HttpContext context, int status, string code)
    {
        if (context.RequestAborted.IsCancellationRequested || context.Response.HasStarted) return Task.CompletedTask;
        context.Response.StatusCode = status;
        return context.Response.WriteAsJsonAsync(new { code }, Wire.Json, context.RequestAborted);
    }
}
