using Herd.Contracts;
using Herd.Core;
using System.Net.Http.Json;
using System.Text.Json;

var path = Environment.GetEnvironmentVariable("HERD_EDGE_CONFIG") ?? throw new ArgumentException("HERD_EDGE_CONFIG required.");
var config = Wire.Parse<EdgeConfig>(File.ReadAllText(path));
if (!Configuration.IsId(config.Name) || !Configuration.IsId(config.Node) || !Path.IsPathFullyQualified(config.StateDirectory) ||
    !Path.IsPathFullyQualified(config.SocketPath) || config.IntervalSeconds is < 30 or > 3600) throw new InvalidDataException("Invalid edge configuration.");
using var store = new StateStore(config.StateDirectory);
using var client = LocalTransport.Client(config.SocketPath); client.Timeout = TimeSpan.FromSeconds(5);
using var cancel = new CancellationTokenSource();
Console.CancelKeyPress += (_, e) => { e.Cancel = true; cancel.Cancel(); };
do
{
    var time = DateTimeOffset.UtcNow;
    var command = new EdgeCommand("sample-" + Guid.NewGuid().ToString("N"), "system.health.read", config.Node, "host",
        JsonSerializer.SerializeToElement(new { }), time.AddSeconds(5));
    var result = EdgeCommands.Execute(command, config.Node, new HashSet<string> { "system.health.read" });
    if (result.Status != Decision.Executed || result.Data is null) throw new InvalidDataException("Local observer denied.");
    var observation = new Observation(command.Id, config.Name, config.Node, "host", command.Capability,
        time, config.IntervalSeconds * 2, EvidenceKind.Observed, result.Data.Value, "edge:" + config.Name);
    // A single replaceable spool item bounds disk and drops obsolete unsent health samples during an outage.
    var pending = store.Read<EdgeBatch?>("pending.json", null) ?? new EdgeBatch("batch-" + Guid.NewGuid().ToString("N"), [observation]);
    if (pending.Observations.Any(o => o.Timestamp < time.AddHours(-1)))
        pending = new EdgeBatch("batch-" + Guid.NewGuid().ToString("N"), [observation]);
    store.Write("pending.json", pending);
    try
    {
        using var registration = await client.PostAsJsonAsync("/edge/register", new EdgeRegistration(config.Node, ["system.health.read"]), Wire.Json, cancel.Token);
        registration.EnsureSuccessStatusCode();
        using var heartbeat = await client.PostAsync("/edge/heartbeat", null, cancel.Token); heartbeat.EnsureSuccessStatusCode();
        using var delivery = await client.PostAsJsonAsync("/edge/observations", pending, Wire.Json, cancel.Token); delivery.EnsureSuccessStatusCode();
        store.Write<EdgeBatch?>("pending.json", null);
        Console.WriteLine("observed:delivered");
    }
    catch (Exception ex) when (ex is HttpRequestException or TaskCanceledException)
    { Console.WriteLine("offline:bounded-spool-retained"); }
    if (args.Contains("--once")) break;
    await Task.Delay(TimeSpan.FromSeconds(config.IntervalSeconds), cancel.Token);
} while (!cancel.IsCancellationRequested);
sealed record EdgeConfig(string Name, string Node, string SocketPath, string StateDirectory, int IntervalSeconds = 30);
