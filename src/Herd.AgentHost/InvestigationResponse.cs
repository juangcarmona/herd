using System.Text;
using System.Text.Json;
using Herd.Contracts;

internal sealed class InvestigationResponseException(string code) : InvalidOperationException(code)
{
    public string Code { get; } = code;
}

internal static class InvestigationResponse
{
    internal sealed record Plan(string Decision, string Message);
    internal sealed record Answer(string Outcome, string[] Summary, string? Details = null);

    public static Plan ReadPlan(string value)
    {
        var plan = Parse<Plan>(value);
        if (plan.Decision is not ("delegate" or "unsupported" or "clarify") ||
            string.IsNullOrWhiteSpace(plan.Message) || plan.Message.Contains('\0') || Encoding.UTF8.GetByteCount(plan.Message) > 1200)
            throw new InvestigationResponseException("invalid-scope-decision");
        return plan;
    }

    public static Answer ReadAnswer(string value)
    {
        var answer = Parse<Answer>(value);
        if (answer.Outcome is not ("answered" or "insufficient-evidence") || answer.Summary is not { Length: >= 1 and <= 3 } ||
            answer.Summary.Any(line => string.IsNullOrWhiteSpace(line) || line.Contains('\0') || line.Length > 240))
            throw new InvestigationResponseException("invalid-answer-summary");
        if (answer.Details is { } details && (details.Contains('\0') || Encoding.UTF8.GetByteCount(details) > 2400))
            throw new InvestigationResponseException("invalid-answer-detail");
        return answer;
    }

    private static T Parse<T>(string value)
    {
        try { return Wire.Parse<T>(value); }
        catch (JsonException) { throw new InvestigationResponseException("invalid-model-output"); }
    }
}
