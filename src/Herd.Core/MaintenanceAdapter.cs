using System.Diagnostics;
using System.Text.Json;
using Herd.Contracts;

namespace Herd.Core;

public static class TemporaryMaintenance
{
    public const string Plan = "maintenance.temp.plan";
    public const string Cleanup = "maintenance.temp.cleanup";
    public const string Resource = "temporary-files";
    public static bool Handles(string capability) => capability is Plan or Cleanup;
    public static bool NativeOnly(AgentDefinition definition) =>
        definition.RequestedCapabilities.Length > 0 && definition.RequestedCapabilities.All(Handles);
}

// The trusted gateway selects the executable, operation and private policy. The
// agent supplies no paths, commands or cleanup options; its run binds both steps.
public sealed class MaintenanceAdapter(RuntimeConfig config) : ICapabilityAdapter
{
    private const int OutputLimit = 32768;
    public async Task<JsonElement> Invoke(CapabilityRequest request, CancellationToken cancellation)
    {
        if (!TemporaryMaintenance.Handles(request.Capability) || request.Node != "bastion" ||
            request.Resource != TemporaryMaintenance.Resource ||
            request.Arguments.ValueKind != JsonValueKind.Object || request.Arguments.EnumerateObject().Any() ||
            !Guid.TryParseExact(request.ExecutionId, "N", out _) || config.MaintenancePolicyFile is null)
            throw new InvalidDataException("Maintenance scope or policy unavailable.");
        var processInfo = new ProcessStartInfo("/usr/bin/python3")
        {
            RedirectStandardOutput = true, RedirectStandardError = true, UseShellExecute = false
        };
        foreach (var argument in new[] {
            Path.Combine(config.CollectorDirectory, "temporary_maintenance.py"),
            "--policy", config.MaintenancePolicyFile,
            "--operation", request.Capability == TemporaryMaintenance.Plan ? "plan" : "cleanup",
            "--execution", request.ExecutionId })
            processInfo.ArgumentList.Add(argument);
        processInfo.Environment.Clear();
        processInfo.Environment["PATH"] = "/usr/bin:/bin";
        processInfo.Environment["LANG"] = "C.UTF-8";
        using var process = Process.Start(processInfo) ?? throw new IOException("Maintenance helper unavailable.");
        using var timeout = CancellationTokenSource.CreateLinkedTokenSource(cancellation);
        timeout.CancelAfter(TimeSpan.FromSeconds(60));
        try
        {
            var output = ReadBounded(process.StandardOutput, timeout.Token);
            var errors = ReadBounded(process.StandardError, timeout.Token);
            // Observe reader failures immediately: an oversized response must not
            // deadlock behind a full pipe while the process is still running.
            var pending = new List<Task> { output, errors, process.WaitForExitAsync(timeout.Token) };
            while (pending.Count > 0)
            {
                var finished = await Task.WhenAny(pending);
                await finished;
                pending.Remove(finished);
            }
            if (process.ExitCode != 0) throw new InvalidDataException("Maintenance helper rejected the operation.");
            var text = await output;
            if (System.Text.Encoding.UTF8.GetByteCount(text) > OutputLimit)
                throw new InvalidDataException("Maintenance helper output limit.");
            using var document = JsonDocument.Parse(text, new JsonDocumentOptions { MaxDepth = 16 });
            var result = document.RootElement;
            var allowed = request.Capability == TemporaryMaintenance.Plan
                ? new[] { "planned", "not-needed", "no-candidates", "blocked" }
                : new[] { "completed", "not-needed", "blocked", "partial" };
            if (result.ValueKind != JsonValueKind.Object ||
                !result.TryGetProperty("executionId", out var execution) || execution.GetString() != request.ExecutionId ||
                !result.TryGetProperty("status", out var status) || status.ValueKind != JsonValueKind.String ||
                !allowed.Contains(status.GetString()))
                throw new InvalidDataException("Maintenance helper returned an invalid receipt.");
            return result.Clone();
        }
        catch
        {
            try { process.Kill(entireProcessTree: true); }
            catch (InvalidOperationException) { }
            throw;
        }
    }

    private static async Task<string> ReadBounded(StreamReader reader, CancellationToken cancellation)
    {
        byte[] buffer = new byte[4096];
        using var output = new MemoryStream();
        while (true)
        {
            int count = await reader.BaseStream.ReadAsync(buffer, cancellation);
            if (count == 0) return System.Text.Encoding.UTF8.GetString(output.ToArray());
            if (output.Length + count > OutputLimit) throw new InvalidDataException("Maintenance helper output limit.");
            output.Write(buffer, 0, count);
        }
    }
}
