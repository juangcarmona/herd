using System.Text;
using System.Text.Json.Nodes;
using Herd.Core;

internal static class StreamChecks
{
    public static async Task Run()
    {
        string Event(object value) => "data: " + System.Text.Json.JsonSerializer.Serialize(value) + "\r\n\r\n";
        object Chunk(object delta, string? finish = null) => new { id = "fixture", model = "local", choices = new[] { new { index = 0, delta, finish_reason = finish } } };
        var frames = Event(Chunk(new { reasoning_content = "PRIVATE_REASONING", content = "Hello " })) +
            Event(Chunk(new { content = "🌿" }, "stop")) +
            Event(new { choices = Array.Empty<object>(), usage = new { total_tokens = 30 } }) + "data: [DONE]\n\n";
        var published = new StringBuilder();
        var result = JsonNode.Parse(await ModelStream.Read(new MemoryStream(Encoding.UTF8.GetBytes(frames)), s => published.Append(s), default))!;
        if (published.ToString() != "Hello 🌿" || result["usage"]!["total_tokens"]!.GetValue<int>() != 30 || result.ToJsonString().Contains("PRIVATE_REASONING"))
            throw new Exception("Public stream text, UTF-8, usage or private reasoning separation failed.");
        var first = new { tool_calls = new[] { new { index = 0, id = "call-a", type = "function", function = new { name = "Read", arguments = "{\"node\":" } } } };
        var second = new { tool_calls = new[] { new { index = 0, function = new { name = "Capability", arguments = "\"bastion\"}" } } } };
        var tools = Event(Chunk(first)) + Event(Chunk(second, "tool_calls")) + "data: [DONE]\n\n";
        result = JsonNode.Parse(await ModelStream.Read(new MemoryStream(Encoding.UTF8.GetBytes(tools)), _ => throw new Exception("Tool arguments became public text."), default))!;
        var function = result["choices"]![0]!["message"]!["tool_calls"]![0]!["function"]!;
        if (function["name"]!.GetValue<string>() != "ReadCapability" || function["arguments"]!.GetValue<string>() != "{\"node\":\"bastion\"}")
            throw new Exception("Fragmented tools did not reconstruct the established MAF contract.");
        foreach (var invalid in new[] { Event(Chunk(new { content = "unfinished" })), "data: [DONE]\n\n", "data: {invalid}\n\n", "data: " + new string('x', 65537) + "\n\n" })
        {
            try { await ModelStream.Read(new MemoryStream(Encoding.UTF8.GetBytes(invalid)), _ => { }, default); }
            catch (ModelStreamException) { continue; }
            throw new Exception("Invalid or interrupted stream was accepted as complete.");
        }
        Console.WriteLine("PASS: public streamed text, UTF-8, usage, fragmented tools and fail-closed stream framing.");
    }
}
