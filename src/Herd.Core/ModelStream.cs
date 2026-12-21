using System.Text;
using System.Text.Json;
using System.Text.Json.Nodes;

namespace Herd.Core;

public sealed class ModelStreamException(string message, Exception? inner = null) : IOException(message, inner);

// Reassembles the existing single-choice completion contract while projecting only public text.
public static class ModelStream
{
    public static async Task<string> Read(Stream input, Action<string> publish, CancellationToken ct)
    {
        try { return await ReadCore(input, publish, ct); }
        catch (Exception ex) when (ex is IOException or JsonException or InvalidDataException or DecoderFallbackException
            or InvalidOperationException or FormatException or ArgumentException or OverflowException)
        { throw new ModelStreamException("The model stream did not complete safely.", ex); }
    }

    private static async Task<string> ReadCore(Stream input, Action<string> publish, CancellationToken ct)
    {
        using var reader = new StreamReader(input, new UTF8Encoding(false, true), false, 4096, leaveOpen: true);
        var line = new StringBuilder(); var payload = new StringBuilder();
        var text = new StringBuilder(); var tools = new SortedDictionary<int, JsonObject>();
        JsonNode? usage = null; string? finish = null, model = null, id = null;
        long received = 0;
        var buffer = new char[2048];

        bool Event()
        {
            if (payload.Length == 0) return false;
            var value = payload.ToString().Trim(); payload.Clear();
            if (value == "[DONE]")
            {
                if (finish is null) throw new InvalidDataException("Missing terminal model choice.");
                return true;
            }
            var root = JsonNode.Parse(value)?.AsObject() ?? throw new InvalidDataException("Invalid stream event.");
            if (root.ContainsKey("error")) throw new InvalidDataException("Model returned a stream error.");
            id ??= root["id"]?.GetValue<string>(); model ??= root["model"]?.GetValue<string>();
            if (root["usage"] is JsonObject measured) usage = measured.DeepClone();
            if (root["choices"] is not JsonArray choices) throw new InvalidDataException("Missing choices.");
            foreach (var choice in choices)
            {
                if (finish is not null) throw new InvalidDataException("Choice after terminal model output.");
                if (choice?["index"]?.GetValue<int>() != 0) throw new InvalidDataException("Unexpected choice index.");
                if (choice["finish_reason"] is JsonValue reason)
                {
                    finish = reason.GetValue<string>();
                    if (finish is not ("stop" or "tool_calls" or "length" or "content_filter"))
                        throw new InvalidDataException("Unexpected terminal reason.");
                }
                if (choice["delta"] is not JsonObject delta) continue;
                if (delta["content"] is JsonValue content)
                {
                    var addition = content.GetValue<string>(); text.Append(addition); publish(addition);
                }
                // reasoning_content, reasoning and tool arguments are never public progress.
                if (delta["tool_calls"] is not JsonArray updates) continue;
                foreach (var update in updates)
                {
                    var index = update?["index"]?.GetValue<int>() ?? -1;
                    if (index is < 0 or >= 64) throw new InvalidDataException("Invalid tool index.");
                    if (!tools.TryGetValue(index, out var tool))
                        tools[index] = tool = new JsonObject { ["id"] = "", ["type"] = "function",
                            ["function"] = new JsonObject { ["name"] = "", ["arguments"] = "" } };
                    if (update!["type"] is JsonValue type && type.GetValue<string>() != "function")
                        throw new InvalidDataException("Invalid tool type.");
                    if (update["id"] is JsonValue toolId) tool["id"] = tool["id"]!.GetValue<string>() + toolId.GetValue<string>();
                    if (update["function"] is JsonObject function)
                        foreach (var field in new[] { "name", "arguments" })
                            if (function[field] is JsonValue fragment)
                                tool["function"]![field] = tool["function"]![field]!.GetValue<string>() + fragment.GetValue<string>();
                }
            }
            return false;
        }

        string Complete()
        {
            if (finish == "tool_calls" && tools.Count == 0) throw new InvalidDataException("Missing tool calls.");
            var message = new JsonObject { ["role"] = "assistant", ["content"] = text.Length == 0 && tools.Count > 0 ? null : text.ToString() };
            if (tools.Count > 0) message["tool_calls"] = new JsonArray(tools.Values.Select(t => (JsonNode)t).ToArray());
            return new JsonObject { ["id"] = id ?? "herd-stream", ["object"] = "chat.completion", ["created"] = 0,
                ["model"] = model ?? "local", ["choices"] = new JsonArray(new JsonObject {
                    ["index"] = 0, ["message"] = message, ["finish_reason"] = finish }), ["usage"] = usage }.ToJsonString();
        }

        while (true)
        {
            var count = await reader.ReadAsync(buffer.AsMemory(), ct);
            if (count == 0) throw new InvalidDataException("Model stream ended before DONE.");
            received += Encoding.UTF8.GetByteCount(buffer.AsSpan(0, count));
            if (received > 8 * 1024 * 1024) throw new InvalidDataException("Model response too large.");
            for (int i = 0; i < count; i++)
            {
                if (buffer[i] != '\n') { line.Append(buffer[i]); if (line.Length > 65536) throw new InvalidDataException("Stream line too large."); continue; }
                var part = line.ToString().TrimEnd('\r'); line.Clear();
                if (part.Length == 0) { if (Event()) return Complete(); }
                else if (part.StartsWith("data:", StringComparison.Ordinal))
                {
                    if (payload.Length > 0) payload.Append('\n');
                    payload.Append(part.AsSpan(5).TrimStart(' '));
                    if (payload.Length > 65536) throw new InvalidDataException("Stream event too large.");
                }
            }
        }
    }
}
