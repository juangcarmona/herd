using System.Text.Json;
using Herd;
using Microsoft.Agents.AI;
using Microsoft.Extensions.AI;
using OpenAI;
using OpenAI.Chat;
using System.ClientModel;
using ChatMessage = Microsoft.Extensions.AI.ChatMessage;

var checks = 0;
void Check(bool condition, string message)
{
    if (!condition) throw new Exception(message);
    checks++;
}
void Reject(Action action, string message)
{
    try { action(); }
    catch (Exception ex) when (ex is InvalidDataException or JsonException or ArgumentException) { checks++; return; }
    throw new Exception(message);
}

var path = Path.Combine(Path.GetTempPath(), $"herd-tests-{Guid.NewGuid():N}.json");
try
{
    var inventory = new NetworkInventory(1, [new("home-a", "home"), new("home-b", "home"), new("external-vps", "vps")],
        [new("bastion", "host", "home-a", "declared", null, null),
         new("remote-host", "host", "home-b", "observed", DateTimeOffset.UtcNow.AddDays(-2), new("ssh", true))]);
    void Save(NetworkInventory value) => File.WriteAllText(path, JsonSerializer.Serialize(value, HerdContext.JsonOptions));
    Save(inventory);
    var context = new HerdContext(path, "bastion");
    foreach (var role in HerdRoles.All)
    {
        var tools = context.ForAgent(role.Id);
        using var identity = JsonDocument.Parse(tools.GetIdentity());
        Check(identity.RootElement.GetProperty("agent").GetString() == role.Id, "Identity changed.");
        Check(!identity.RootElement.GetProperty("secretAccess").GetBoolean(), "Credentials exposed.");
        foreach (var operation in new[] { "cache.clean", "service.restart", "remote.execute", "secret.read", "*", "Snapshot.Read" })
            Check(!tools.CheckCapability("bastion", operation).Allowed, $"Unexpected grant: {role.Id}/{operation}");
        Check(!tools.CheckCapability("missing", "inventory.read").Allowed, "Unknown device permitted.");
        Check(!tools.CheckCapability("remote-host", "snapshot.read").Allowed, "Remote device substituted for local host.");
        Check(tools.CheckCapability("remote-host", "inventory.read").Allowed == !role.LocalOnly, "Scope bypass.");
        Check(tools.CheckCapability("bastion", "snapshot.read").Allowed == role.CanSnapshot, "Snapshot role bypass.");
        Check(tools.CheckCapability("bastion", "network.snapshot.read").Allowed == role.CanNetworkSnapshot, "Network snapshot role bypass.");
        Check(!tools.CheckCapability("remote-host", "network.snapshot.read").Allowed, "Remote network probe substituted.");
        using var map = JsonDocument.Parse(tools.GetNetworkInventory());
        Check(map.RootElement.GetProperty("devices").GetArrayLength() == (role.LocalOnly ? 1 : 2), "Inventory leaked out-of-scope device.");
        if (!role.LocalOnly)
        {
            var remote = map.RootElement.GetProperty("devices")[1];
            Check(remote.GetProperty("freshness").GetString() == "stale", "Old observation presented as current.");
            Check(!remote.GetProperty("executionAuthorized").GetBoolean(), "Verified SSH metadata granted execution.");
        }
        foreach (var function in tools.Functions().OfType<AIFunction>())
            Check(!function.JsonSchema.ToString().Contains("agentId", StringComparison.OrdinalIgnoreCase), "Caller can select principal.");
        if (!role.CanSnapshot)
            Check((await tools.GetInfrastructureSnapshot()).StartsWith("Denied:"), "Direct invocation bypassed role check.");
        if (!role.CanNetworkSnapshot)
            Check((await tools.GetNetworkSnapshot()).StartsWith("Denied:"), "Direct invocation bypassed network role check.");
    }
    Reject(() => context.ForAgent("root"), "Unknown principal accepted.");
    Check(!new HerdContext(path, "other-machine").ForAgent("suri").CheckCapability("bastion", "snapshot.read").Allowed,
        "Host mismatch accepted.");
    Check((await new HerdContext(path, "other-machine").ForAgent("castor").GetInfrastructureSnapshot()).StartsWith("Denied:"),
        "Collector started on wrong machine.");
    Check((await new HerdContext(path, "other-machine").ForAgent("hawk").GetNetworkSnapshot()).StartsWith("Denied:"),
        "Network collector started on wrong machine.");
    Check((await context.ForAgent("hawk").DiscoverNetwork("home-lan")).StartsWith("Denied:"), "Unconfigured discovery started.");
    Check((await new HerdContext(path, "other-machine").ForAgent("hawk").RunCommand("ip", ["route", "show"])).StartsWith("Denied:"),
        "Command started on an unverified host.");
    using var deniedCommand = JsonDocument.Parse(await context.ForAgent("hawk").RunCommand("sh", ["-c", "whoami"]));
    Check(!deniedCommand.RootElement.GetProperty("executed").GetBoolean(), "Shell command was executed.");
    using var commandCatalog = JsonDocument.Parse(await context.ForAgent("hawk").ListCommands());
    Check(commandCatalog.RootElement.GetProperty("agent").GetString() == "hawk", "Command principal changed.");
    Check(!commandCatalog.RootElement.GetProperty("shell").GetBoolean(), "Shell execution enabled.");
    var discoveryPath = path + ".discovery";
    try
    {
        File.WriteAllText(discoveryPath, """
            {"version":1,"targets":[{"id":"home-lan","cidr":"192.168.50.0/24","interface":"eth0"}]}
            """);
        var discoveryContext = new HerdContext(null, "bastion", discoveryPath);
        foreach (var role in HerdRoles.All)
        {
            var tools = discoveryContext.ForAgent(role.Id);
            Check(tools.CheckCapability("bastion", "network.discover").Allowed == (role.Id == "hawk"), "Discovery principal bypass.");
            if (role.Id != "hawk")
                Check((await tools.DiscoverNetwork("home-lan")).StartsWith("Denied:"), "Agent bypassed discovery gate.");
        }
        Check((await new HerdContext(null, "other-machine", discoveryPath).ForAgent("hawk").DiscoverNetwork("home-lan")).StartsWith("Denied:"),
            "Discovery started on unverified host.");
        Check((await discoveryContext.ForAgent("hawk").DiscoverNetwork("192.168.50.0/24")).StartsWith("Denied:"), "Model supplied a subnet instead of an authorized target ID.");
        using var targets = JsonDocument.Parse(await discoveryContext.ForAgent("hawk").GetDiscoveryTargets());
        Check(targets.RootElement.GetProperty("targets")[0].GetProperty("id").GetString() == "home-lan", "Configured discovery targets unavailable.");
        using var unknown = JsonDocument.Parse(await discoveryContext.ForAgent("hawk").DiscoverNetwork("other"));
        Check(unknown.RootElement.GetProperty("result").GetProperty("status").GetString() == "unavailable", "Unknown discovery target accepted.");
    }
    finally { File.Delete(discoveryPath); }

    var observationPath = path + ".observations";
    try
    {
        File.WriteAllText(observationPath, "{}"); // Capability presence only; denied paths must never start the collector.
        foreach (var role in HerdRoles.All)
        {
            var tools = new HerdContext(null, "bastion", observationConfig: observationPath).ForAgent(role.Id);
            Check(tools.CheckCapability("bastion", "network.map.read").Allowed == (role.Id is "hawk" or "raven"), "Observed map scope bypass.");
            Check(tools.CheckCapability("bastion", "network.map.refresh").Allowed == (role.Id == "hawk"), "Observed map refresh scope bypass.");
            if (role.LocalOnly)
                Check((await tools.GetObservedNetworkMap()).StartsWith("Denied:"), "Local agent acquired household data.");
            if (role.Id != "hawk")
                Check((await tools.RefreshNetworkMap()).StartsWith("Denied:"), "Non-Hawk agent refreshed household collectors.");
        }
        Check((await new HerdContext(null, "other-machine", observationConfig: observationPath).ForAgent("hawk").RefreshNetworkMap()).StartsWith("Denied:"),
            "Observed map collector started on an unverified host.");
        Check((await context.ForAgent("hawk").GetObservedNetworkMap()).StartsWith("Denied:"), "Unconfigured map access started.");
        var hawkMap = new HerdContext(null, "bastion", observationConfig: observationPath).ForAgent("hawk");
        Check((await hawkMap.GetObservedNetworkMap(-1)).StartsWith("Denied:"), "Negative map page accepted.");
        Check((await hawkMap.GetObservedNetworkMap(limit: 1000)).StartsWith("Denied:"), "Unbounded map page accepted.");
        var readMapFunction = hawkMap.Functions().OfType<AIFunction>().Single(f => f.Name == "GetObservedNetworkMap");
        var defaultPage = await readMapFunction.InvokeAsync();
        using var unconfiguredObserver = JsonDocument.Parse(((JsonElement)defaultPage!).GetString()!);
        Check(unconfiguredObserver.RootElement.GetProperty("status").GetString() == "unavailable", "Optional page defaults did not reach the fixed collector.");
    }
    finally { File.Delete(observationPath); }

    using var baseline = JsonDocument.Parse(new HerdContext(null, "bastion").ForAgent("hawk").GetNetworkInventory());
    Check(baseline.RootElement.GetProperty("devices")[0].GetProperty("siteId").ValueKind == JsonValueKind.Null,
        "Default invented Bastion's home.");
    Check(baseline.RootElement.GetProperty("devices")[0].GetProperty("freshness").GetString() == "unknown",
        "Default fabricated an observation.");
    Save(inventory with { Devices = [inventory.Devices[0], inventory.Devices[0]] });
    Reject(() => new HerdContext(path, "bastion"), "Duplicate device accepted.");
    Save(inventory with { Devices = [inventory.Devices[0] with { SiteId = "missing" }] });
    Reject(() => new HerdContext(path, "bastion"), "Unmapped site accepted.");
    Save(inventory with { Devices = [inventory.Devices[0], inventory.Devices[1] with { Id = "remote-host\n" }] });
    Reject(() => new HerdContext(path, "bastion"), "Identifier with trailing newline accepted.");
    Save(inventory with { Devices = [inventory.Devices[0] with { Evidence = "observed" }] });
    Reject(() => new HerdContext(path, "bastion"), "Observation without timestamp accepted.");
    Save(inventory with { Devices = [inventory.Devices[0] with { Evidence = "observed", LastObservedAt = DateTimeOffset.UtcNow.AddDays(1) }] });
    Reject(() => new HerdContext(path, "bastion"), "Future observation accepted.");
    Save(inventory with { Devices = [inventory.Devices[0] with { Management = new("shell", true) }] });
    Reject(() => new HerdContext(path, "bastion"), "Arbitrary access protocol accepted.");
    Save(inventory);
    File.WriteAllText(path, File.ReadAllText(path).Replace("\"kind\":\"host\"", "\"password\":\"synthetic\",\"kind\":\"host\""));
    Reject(() => new HerdContext(path, "bastion"), "Secret field accepted in inventory.");
    Save(inventory);
    File.WriteAllText(path, File.ReadAllText(path).Replace("\"version\":1", "\"version\":2,\"version\":1"));
    Reject(() => new HerdContext(path, "bastion"), "Duplicate JSON property accepted.");

    // Discover the actual packaged source through the installed framework; no inference or network call.
    var dummyAgent = new OpenAIClient(new ApiKeyCredential("local"), new OpenAIClientOptions { Endpoint = new Uri("http://127.0.0.1:1/v1") })
        .GetChatClient("unused").AsAIAgent(name: "test");
    using var source = new AgentFileSkillsSource(Path.Combine(AppContext.BaseDirectory, "skills"), options:
        new AgentFileSkillsSourceOptions { SearchDepth = 3, AllowedResourceExtensions = [".md"], ScriptFilter = _ => false });
    var skills = (await source.GetSkillsAsync(new AgentSkillsSourceContext(dummyAgent, null))).ToArray();
    Check(skills.Length == 18, $"Expected 18 packaged skills, discovered {skills.Length}.");
    var writing = skills.Single(s => s.Frontmatter.Name == "write-for-llms");
    Check(await writing.GetScriptAsync("scripts/check_text.py") is null, "A skill script is available to run.");
    Check(await writing.GetResourceAsync("references/examples.md") is not null, "Owned skill reference unavailable.");
    Check(await writing.GetResourceAsync("../../../../etc/passwd") is null, "Skill resource escaped its root.");
    Check(await writing.GetResourceAsync("scripts/check_text.py") is null, "Script exposed as a Markdown resource.");
    foreach (var role in HerdRoles.All)
    {
        Check(role.Skills.All(name => skills.Any(s => s.Frontmatter.Name == name)), "Role skill missing from package.");
        using var provider = HerdSkills.CreateProvider(role);
    }
    using var skillClient = new SkillProbeClient();
    var skillAgent = skillClient.AsAIAgent(new ChatClientAgentOptions
    {
        Name = "hawk", AIContextProviders = [HerdSkills.CreateProvider(HerdRoles.Get("hawk"))]
    });
    var skillResponse = await skillAgent.RunAsync("Load write-for-llms.");
    Check(skillResponse.Text == "Skill loaded.", "Read-only skill load paused for approval or failed.");
    Check(skillClient.Loaded, "Native provider did not return the real skill content.");
    Console.WriteLine($"PASS: {checks} identity, scope, inventory and native skill contract checks.");
}
finally { File.Delete(path); }

sealed class SkillProbeClient : IChatClient
{
    public bool Loaded { get; private set; }
    public object? GetService(Type serviceType, object? serviceKey = null) => null;
    public void Dispose() { }
    public Task<ChatResponse> GetResponseAsync(IEnumerable<ChatMessage> messages, ChatOptions? options = null,
        CancellationToken cancellationToken = default)
    {
        var toolNames = options!.Tools!.OfType<AIFunction>().Select(f => f.Name).ToArray();
        if (toolNames.Contains("run_skill_script")) throw new Exception("Runtime exposed skill script execution.");
        if (!toolNames.Contains("load_skill")) throw new Exception("Native skill tool unavailable.");
        if (!messages.Any(m => m.Role == ChatRole.Tool))
            return Task.FromResult(new ChatResponse(new ChatMessage(ChatRole.Assistant,
                [new FunctionCallContent("load-one", "load_skill", new Dictionary<string, object?> { ["skillName"] = "write-for-llms" })])));
        Loaded = messages.Where(m => m.Role == ChatRole.Tool).SelectMany(m => m.Contents)
            .OfType<FunctionResultContent>().Any(c => c.Result?.ToString()?.Contains("# Write for LLMs") == true);
        return Task.FromResult(new ChatResponse(new ChatMessage(ChatRole.Assistant, "Skill loaded.")));
    }
    public IAsyncEnumerable<ChatResponseUpdate> GetStreamingResponseAsync(IEnumerable<ChatMessage> messages,
        ChatOptions? options = null, CancellationToken cancellationToken = default) => throw new NotSupportedException();
}
