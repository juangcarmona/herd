using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using System.Text.Json.Nodes;
using Herd.Contracts;
using Herd.Core;
using static EvidenceHttp;

internal static class OwlEndpoint
{
    internal const string TurnRoute = "/family/v1/owl/turn";
    internal const string AckRoute = "/family/v1/owl/ack";
    internal const string ContextRoute = "/family/v1/owl/context";

    internal static bool Matches(PathString path) => path == TurnRoute || path == AckRoute || path == ContextRoute;

    internal static async Task Handle(HttpContext context, DocumentAnswers documents, OwlContextStore store,
        InferenceProfile profile,
        Func<OwlTurn, string, string, string?, JsonObject, Func<bool>, CancellationToken, Task<(OwlRun, string)>> dispatch)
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
            if (certificate is null || !documents.AllowsClient(certificate))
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
            var body = await ReadBody(context.Request, 8192, timeout.Token);
            if (body is null)
            {
                await Error(context, 413, "request-too-large");
                return;
            }

            OwlEnvelope request = context.Request.Path.Value switch
            {
                TurnRoute => Wire.Parse<OwlTurn>(body),
                AckRoute => Wire.Parse<OwlAck>(body),
                _ => Wire.Parse<OwlContextCommand>(body),
            };
            var now = DateTimeOffset.UtcNow;
            if (!DocumentAnswers.ValidOwl(request, now) || !ValidPayload(request))
            {
                await Error(context, 400, "invalid-request");
                return;
            }

            bool StillAllowed() => documents.AllowsOwl(certificate, request);
            if (!StillAllowed())
            {
                await Error(context, 403, "scope-denied");
                return;
            }

            var client = Convert.ToHexString(SHA256.HashData(certificate.RawData));
            var scope = StateStore.Digest($"{client}/{request.HouseholdId:N}/{request.Audience.Id:N}/{request.ActorId:N}");
            object response;
            switch (request)
            {
                case OwlTurn turn:
                    var state = store.Begin(scope, turn, now);
                    var result = await OwlCoordinator.Plan(turn, state, profile,
                        (role, parent, payload, cancellation) => dispatch(turn, scope, role, parent, payload, StillAllowed, cancellation),
                        context.RequestAborted);
                    if (!StillAllowed()) throw new UnauthorizedAccessException();
                    store.Finish(scope, turn, state.Order, result, DateTimeOffset.UtcNow);
                    response = result;
                    break;
                case OwlAck ack:
                    response = store.Ack(scope, ack, now);
                    break;
                case OwlContextCommand command:
                    store.Apply(scope, command, now);
                    response = new { protocol = OwlEnvelope.Version, status = command.Action == "close" ? "closed" : "reset" };
                    break;
                default:
                    throw new InvalidOperationException("Unknown Owl request.");
            }
            if (!StillAllowed()) throw new UnauthorizedAccessException();
            await context.Response.WriteAsJsonAsync(response, Wire.Json, context.RequestAborted);
        }
        catch (OwlContextConflict conflict) { await Error(context, 409, conflict.Message); }
        catch (UnauthorizedAccessException) { await Error(context, 403, "scope-denied"); }
        catch (RunBudgetExceededException) { await Error(context, 429, "run-budget-exceeded"); }
        catch (Exception ex) when (ex is JsonException or DecoderFallbackException) { await Error(context, 400, "invalid-request"); }
        catch (OperationCanceledException) { await Error(context, 408, "request-timeout"); }
        catch (IOException) { await Error(context, 503, "gateway-unavailable"); }
    }

    private static bool ValidPayload(OwlEnvelope request) => request switch
    {
        OwlTurn turn => OwlCoordinator.ValidTurn(turn),
        OwlAck ack => ack.ReceiptId != Guid.Empty && ack.TurnId != Guid.Empty &&
            (ack.Outcome is "applied" or "read" or "canceled" or "rejected" or "failed" or "uncertain" or "target_unavailable") &&
            (ack.Resource is null || (ack.Resource.Id != Guid.Empty && !string.IsNullOrWhiteSpace(ack.Resource.Name) &&
                ack.Resource.Name.Length <= 200)),
        OwlContextCommand command => command.Action is "reset" or "close",
        _ => false,
    };
}
