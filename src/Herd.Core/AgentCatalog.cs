using Herd.Contracts;
using System.Text;
using System.Text.Json;
using System.Text.RegularExpressions;

namespace Herd.Core;

public sealed record AgentDocument(string Manifest, string Instructions);
public sealed record DefinitionDiagnostic(string File, string Path, string Message, string Severity = "error", int Line = 1, int Column = 1);
public sealed record DefinitionValidation(bool Valid, DefinitionDiagnostic[] Diagnostics);
public sealed record AgentDeployment(string Name, uint Uid, int Port, AgentDocument Document);
public sealed record CatalogState(Dictionary<string, AgentDeployment> Active, Dictionary<string, AgentDocument> Drafts);

// Operator-owned desired state. No grants, credentials or executable commands are accepted here.
public sealed class AgentCatalog
{
    private readonly RuntimeConfig baseline;
    private readonly string? path;
    private readonly object gate = new();
    private CatalogState state;
    private readonly Dictionary<string, AgentDeployment> running;
    private static readonly string[] Initial = ["suricata", "hawk", "spider", "shepherd", "cricket", "dolphin"];
    public AgentCatalog(RuntimeConfig config, string? path)
    {
        baseline = config; this.path = path;
        if (path is not null && !Path.IsPathFullyQualified(path)) throw new InvalidDataException("Absolute catalog path required.");
        state = path is not null && File.Exists(path) ? Wire.Parse<CatalogState>(File.ReadAllText(path)) : new([], []);
        running = Baseline();
        foreach (var (name, entry) in state.Active)
        {
            if (name != entry.Name || !Validate(entry.Document, name).Valid) throw new InvalidDataException("Invalid managed definition.");
            if (running.TryGetValue(name, out var original))
            {
                if (entry.Uid != original.Uid || entry.Port != original.Port) throw new InvalidDataException("Changed deployment identity.");
            }
            else if (baseline.Principals.Any(p => p.Name == name || p.Uid == entry.Uid) || entry.Uid is < 62100 or > 62115 || entry.Port is < 17645 or > 17660)
                throw new InvalidDataException("Invalid managed deployment allocation.");
            running[name] = entry;
        }
        if (running.Values.Select(e => e.Uid).Distinct().Count() != running.Count || running.Values.Select(e => e.Port).Distinct().Count() != running.Count)
            throw new InvalidDataException("Duplicate managed identity or port.");
    }
    private Dictionary<string, AgentDeployment> Baseline() => baseline.Principals.Where(p => p.Kind == "agent").ToDictionary(p => p.Name, p =>
    {
        var directory = Path.Combine(baseline.AgentsDirectory, p.Name);
        // Show all effective fields, including legacy defaults, in the operator editor.
        var definition = Configuration.Agent(Path.Combine(directory, "agent.json"), baseline);
        var document = new AgentDocument(JsonSerializer.Serialize(definition, new JsonSerializerOptions(Wire.Json) { WriteIndented = true }) + "\n", File.ReadAllText(Path.Combine(directory, "instructions.md")));
        // Existing development configurations can use their current UID and have no HTTP deployment.
        int index = Array.IndexOf(Initial, p.Name);
        return new AgentDeployment(p.Name, p.Uid, index < 0 ? 0 : 17641 + index, document);
    });
    public AgentDeployment[] Deployments => running.Values.OrderBy(e => e.Port).ToArray();
    public AgentDocument Running(string name) => running[name].Document;
    public RuntimeConfig Runtime()
    {
        var additions = running.Values.Where(e => !baseline.Principals.Any(p => p.Name == e.Name)).Select(e =>
        {
            var definition = Wire.Parse<AgentDefinition>(e.Document.Manifest);
            return new Principal(e.Uid, e.Name, "agent", [], definition.Nodes);
        });
        var config = baseline with { Principals = [..baseline.Principals, ..additions] };
        Configuration.Validate(config); return config;
    }
    public static string Revision(AgentDocument? document) => document is null ? "new" : StateStore.Digest(JsonSerializer.Serialize(document, Wire.Json));
    public object[] List()
    {
        lock (gate) return running.Keys.Concat(state.Drafts.Keys).Concat(state.Active.Keys).Distinct().Order().Select(name =>
        {
            running.TryGetValue(name, out var current); state.Active.TryGetValue(name, out var desired);
            var draft = state.Drafts.GetValueOrDefault(name) ?? desired?.Document ?? current!.Document;
            return (object)new { name, port = current?.Port, uid = current?.Uid, running = current is not null,
                pending = Revision(desired?.Document ?? current?.Document) != Revision(current?.Document),
                draft = Revision(draft) != Revision(current?.Document), revision = Revision(draft) };
        }).ToArray();
    }
    public object Read(string name)
    {
        lock (gate)
        {
            running.TryGetValue(name, out var current); state.Active.TryGetValue(name, out var desired);
            var document = state.Drafts.GetValueOrDefault(name) ?? desired?.Document ?? current?.Document ?? throw new KeyNotFoundException();
            var principal = baseline.Principals.SingleOrDefault(p => p.Name == name);
            return new { name, document, revision = Revision(document), activeRevision = Revision(current?.Document),
                grants = principal?.Grants ?? [], validation = Validate(document, name) };
        }
    }
    public DefinitionValidation Validate(AgentDocument? d, string? expectedName = null)
    {
        if (d is null) return new(false, [new("agent.json", "$", "Se requiere una definición de agente.")]);
        List<DefinitionDiagnostic> issues = [];
        void Error(string field, string message) => issues.Add(new("agent.json", field, message));
        if (d.Manifest is null || Encoding.UTF8.GetByteCount(d.Manifest) > 32768)
            return new(false, [new("agent.json", "$", "El manifiesto supera los 32 KiB.")]);
        try
        {
            var doc = Wire.Parse<JsonElement>(d.Manifest);
            if (doc.ValueKind != JsonValueKind.Object) return new(false, [new("agent.json", "$", "Se requiere un objeto JSON.")]);
            string[] required = ["apiVersion", "name", "instructions", "inferenceProfile", "nodes", "requestedCapabilities", "budgets", "scheduleSeconds"];
            foreach (var key in required) if (!doc.TryGetProperty(key, out _)) Error(key, "Falta el campo obligatorio «" + key + "».");
            if (doc.TryGetProperty("budgets", out var budgets) && budgets.ValueKind == JsonValueKind.Object)
            {
                foreach (var key in new[] { "maxToolCalls", "maxIterations", "maxRunSeconds", "maxRunsPerHour", "maxInputBytes", "maxOutputTokens", "maxRetries", "maxReservedTokensPerRun" })
                    if (!budgets.TryGetProperty(key, out _)) Error("budgets." + key, "Falta el límite «" + key + "».");
            }
            var a = Wire.Parse<AgentDefinition>(d.Manifest);
            if (!Regex.IsMatch(a.Name ?? "", "^[a-z][a-z0-9-]{0,31}$")) Error("name", "Usa un nombre en inglés: minúsculas, números o guiones; máximo 32 caracteres.");
            if (expectedName is not null && a.Name != expectedName) Error("name", "La identidad del agente no se puede renombrar.");
            if (a.ApiVersion != "herd/v1") Error("apiVersion", "La versión debe ser herd/v1.");
            if (a.Instructions != "instructions.md") Error("instructions", "El archivo debe ser instructions.md.");
            if (a.InferenceProfile is null || !baseline.InferenceProfiles.ContainsKey(a.InferenceProfile)) Error("inferenceProfile", "Selecciona un perfil de inferencia configurado.");
            if (a.Nodes is null || a.Nodes.Length == 0) Error("nodes", "Indica al menos un nodo.");
            if (a.RequestedCapabilities is null || a.RequestedCapabilities.Length == 0) Error("requestedCapabilities", "Solicita al menos una capacidad.");
            else foreach (var c in a.RequestedCapabilities.Where(c => !Configuration.Capabilities.Contains(c))) Error("requestedCapabilities", "Capacidad desconocida: " + c);
            try { RuntimeSkillCatalog.Resolve(baseline, a.Skills); }
            catch (Exception ex) when (ex is InvalidDataException or IOException or JsonException)
            { Error("skills", ex.Message); }
            try { Configuration.ValidateAgent(a, baseline); }
            catch (Exception ex) when (ex is InvalidDataException or ArgumentException or NullReferenceException)
            { if (issues.Count == 0) Error("$", "Revisa nodos únicos, capacidades y límites: tools 1–20; iteraciones 1–8; tiempo 5–300 s; ejecuciones/h 1–120; entrada 256–192000 bytes; salida 16–4096 tokens; reintentos 0–2; reserva 1000–1000000; intervalo 60–86400 s."); }
        }
        catch (JsonException ex) { issues.Add(new("agent.json", ex.Path ?? "$", "JSON inválido: " + ex.Message, Line: (int)(ex.LineNumber ?? 0) + 1, Column: (int)(ex.BytePositionInLine ?? 0) + 1)); }
        if (string.IsNullOrWhiteSpace(d.Instructions)) issues.Add(new("instructions.md", "$", "Escribe la misión y las instrucciones del agente."));
        else if (Encoding.UTF8.GetByteCount(d.Instructions) > 16384) issues.Add(new("instructions.md", "$", "Las instrucciones superan los 16 KiB."));
        return new(!issues.Any(e => e.Severity == "error"), issues.ToArray());
    }
    public string Save(string name, AgentDocument document, string expectedRevision)
    {
        lock (gate)
        {
            if (!Configuration.IsId(name) || !Validate(document, name).Valid) throw new InvalidDataException("Invalid definition.");
            var existing = state.Drafts.GetValueOrDefault(name) ?? state.Active.GetValueOrDefault(name)?.Document ?? running.GetValueOrDefault(name)?.Document;
            if (Revision(existing) != expectedRevision) throw new InvalidOperationException("revision-conflict");
            if (existing is null && (name is "gateway" or "aspire-dashboard" || baseline.Principals.Any(p => p.Name == name) ||
                state.Drafts.Keys.Concat(state.Active.Keys).Except(baseline.Principals.Where(p => p.Kind == "agent").Select(p => p.Name)).Distinct().Count() >= 16))
                throw new InvalidDataException("Reserved identity or capacity reached.");
            var drafts = new Dictionary<string, AgentDocument>(state.Drafts) { [name] = document };
            Write(state with { Drafts = drafts }); return Revision(document);
        }
    }
    public CatalogState Activate(string name, string expectedRevision)
    {
        lock (gate)
        {
            var document = state.Drafts.GetValueOrDefault(name) ?? state.Active.GetValueOrDefault(name)?.Document ?? running.GetValueOrDefault(name)?.Document ?? throw new KeyNotFoundException();
            if (Revision(document) != expectedRevision) throw new InvalidOperationException("revision-conflict");
            if (!Validate(document, name).Valid) throw new InvalidDataException("Invalid definition.");
            var deployments = running.Values.Concat(state.Active.Values).ToArray();
            var existing = state.Active.GetValueOrDefault(name) ?? running.GetValueOrDefault(name);
            var next = existing is not null ? existing with { Document = document } : new AgentDeployment(name,
                Enumerable.Range(62100, 16).Select(v => (uint)v).First(v => !deployments.Any(e => e.Uid == v) && !baseline.Principals.Any(p => p.Uid == v)),
                Enumerable.Range(17645, 16).First(v => !deployments.Any(e => e.Port == v)), document);
            var active = new Dictionary<string, AgentDeployment>(state.Active) { [name] = next };
            var previous = state; Write(state with { Active = active }); return previous;
        }
    }
    public void Restore(CatalogState previous) { lock (gate) Write(state with { Active = previous.Active }); }
    private void Write(CatalogState next)
    {
        if (path is null) throw new InvalidOperationException("Operator catalog is disabled.");
        Directory.CreateDirectory(Path.GetDirectoryName(path)!);
        var temp = path + ".tmp";
        using (var stream = new FileStream(temp, FileMode.Create, FileAccess.Write, FileShare.None))
        {
            if (OperatingSystem.IsLinux()) File.SetUnixFileMode(temp, UnixFileMode.UserRead | UnixFileMode.UserWrite);
            JsonSerializer.Serialize(stream, next, Wire.Json); stream.Flush(true);
        }
        File.Move(temp, path, true); state = next;
    }
}
