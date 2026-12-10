using Herd.Contracts;
using System.Text.Json;

namespace Herd.Core;

public sealed record EdgeCommandResult(string Id, Decision Status, string Code, JsonElement? Data);
public static class EdgeCommands
{
    // Initial command execution is deliberately limited to deterministic host health reads.
    public static EdgeCommandResult Execute(EdgeCommand command, string localNode, IReadOnlySet<string> localGrants)
    {
        if (!Configuration.IsId(command.Id) || command.Node != localNode || command.Resource != "host" ||
            !localGrants.Contains(command.Capability) || command.Capability != "system.health.read")
            return new(command.Id, Decision.Denied, "local-scope-or-capability", null);
        if (command.Deadline <= DateTimeOffset.UtcNow || command.Deadline > DateTimeOffset.UtcNow.AddMinutes(5) ||
            command.Arguments.ValueKind != JsonValueKind.Object || command.Arguments.EnumerateObject().Any())
            return new(command.Id, Decision.InvalidRequest, "invalid-or-expired", null);
        return new(command.Id, Decision.Executed, "local-observation", JsonSerializer.SerializeToElement(new
        { timestamp = DateTimeOffset.UtcNow, load = File.ReadAllText("/proc/loadavg").Trim(), memory = File.ReadLines("/proc/meminfo").Take(4).ToArray() }));
    }
}
