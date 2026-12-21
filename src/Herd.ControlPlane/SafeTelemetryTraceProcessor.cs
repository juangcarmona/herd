using System.Diagnostics;
using OpenTelemetry;

internal sealed class SafeTelemetryTraceProcessor : BaseProcessor<Activity>
{
    private static readonly HashSet<string> Fields = ["http.request.method", "http.response.status_code", "http.route",
        "rpc.method", "herd.execution.id", "herd.agent.id", "herd.task.id", "herd.attempt", "error.type",
        "gen_ai.usage.input_tokens", "gen_ai.usage.output_tokens", "gen_ai.usage.total_tokens"];
    public override void OnEnd(Activity activity)
    {
        foreach (var tag in activity.TagObjects.ToArray())
            if (!Fields.Contains(tag.Key)) activity.SetTag(tag.Key, null);
        activity.SetStatus(activity.Status, null);
        if (activity.Source.Name != "Herd.Platform") activity.DisplayName = "http.server";
    }
}
