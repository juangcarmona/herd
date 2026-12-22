using Herd.Contracts;
using System.Text;

internal static class EvidenceHttp
{
    internal static async Task<string?> ReadBody(HttpRequest request, int limit, CancellationToken ct)
    {
        if (request.ContentLength > limit) return null;
        var buffer = new byte[limit + 1];
        int offset = 0;
        while (offset < buffer.Length)
        {
            int read = await request.Body.ReadAsync(buffer.AsMemory(offset), ct);
            if (read == 0) return new UTF8Encoding(false, true).GetString(buffer, 0, offset);
            offset += read;
        }
        return null;
    }

    internal static Task Error(HttpContext context, int status, string code)
    {
        if (context.RequestAborted.IsCancellationRequested || context.Response.HasStarted) return Task.CompletedTask;
        context.Response.StatusCode = status;
        return context.Response.WriteAsJsonAsync(new { code }, Wire.Json, context.RequestAborted);
    }
}
