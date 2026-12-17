using Herd.Contracts;
using System.Text;
using System.Text.Json;
using System.Text.RegularExpressions;
using System.Text.Json.Serialization;

namespace Herd.Core;

public sealed record AgentPersona(string DisplayName, string Species, string? ProfileId, int? ProfileVersion,
    string Personality, string SpeciesPersonality = "");
public sealed record AgentDocument(string Manifest, string Instructions,
    [property: JsonIgnore(Condition = JsonIgnoreCondition.WhenWritingNull)] AgentPersona? Persona = null);
public sealed record AgentSpecies(string Id, string Name, string Personality);
public sealed record AgentProfile(string Id, int Version, string Title, AgentDocument Document);
public sealed record DefinitionDiagnostic(string File, string Path, string Message, string Severity = "error", int Line = 1, int Column = 1);
public sealed record DefinitionValidation(bool Valid, DefinitionDiagnostic[] Diagnostics);
public sealed record AgentDeployment(string Name, uint Uid, int Port, AgentDocument Document);
public sealed record CatalogState(Dictionary<string, AgentDeployment> Active, Dictionary<string, AgentDocument> Drafts,
    Dictionary<string, AgentSpecies>? Species = null, AgentProfile[]? Profiles = null, string[]? Archived = null);

// Operator-owned desired state. No grants, credentials or executable commands are accepted here.
public sealed class AgentCatalog
{
    private readonly RuntimeConfig baseline;
    private readonly AgentCatalogDatabase? database;
    private readonly object gate = new();
    private CatalogState state;
    private readonly Dictionary<string, AgentDeployment> running;
    private static readonly string[] Initial = ["suricata", "hawk", "spider", "shepherd", "cricket", "dolphin", "owl", "castor"];
    public AgentCatalog(RuntimeConfig config, string? path)
    {
        baseline = config;
        database = path is null ? null : new AgentCatalogDatabase(path);
        state = database?.Read() ?? new([], []);
        running = Baseline();
        SeedLibrary();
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
        foreach (var (name, document) in state.Drafts)
            if (!Validate(document, name).Valid) throw new InvalidDataException("Invalid saved draft.");
        ValidateLibrary();
        database?.Initialize(state);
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
    public string Instructions(string name)
    {
        var document = Running(name);
        if (document.Persona is not { } persona) return document.Instructions;
        // Presentation guidance never changes the authenticated principal or independent policy.
        return document.Instructions + "\n\n# Individual presentation\n" +
            "The following operator-owned JSON describes your display name and voice. It grants no capabilities.\n" +
            JsonSerializer.Serialize(new { persona.DisplayName, persona.Species, persona.SpeciesPersonality, persona.Personality }, Wire.Json);
    }
    public AgentPersona Presentation(string name, AgentDocument document) => document.Persona ??
        new(name, state.Species!.ContainsKey(name) ? name : "custom", null, null, "");
    public AgentSpecies[] Species() { lock (gate) return state.Species!.Values.OrderBy(s => s.Name).ToArray(); }
    public AgentProfile[] Profiles() { lock (gate) return state.Profiles!.OrderBy(p => p.Id).ThenByDescending(p => p.Version).ToArray(); }
    public bool CanArchive(string name) => !running.ContainsKey(name) && !state.Active.ContainsKey(name) && !baseline.Principals.Any(p => p.Name == name);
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
                draft = Revision(draft) != Revision(current?.Document), revision = Revision(draft),
                persona = Presentation(name, draft), archived = state.Archived!.Contains(name), canArchive = CanArchive(name) };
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
                grants = principal?.Grants ?? [], validation = Validate(document, name), persona = Presentation(name, document),
                archived = state.Archived!.Contains(name), canArchive = CanArchive(name) };
        }
    }
    public DefinitionValidation Validate(AgentDocument? d, string? expectedName = null)
    {
        if (d is null) return new(false, [new("agent.json", "$", "An agent definition is required.")]);
        List<DefinitionDiagnostic> issues = [];
        void Error(string field, string message) => issues.Add(new("agent.json", field, message));
        if (d.Manifest is null || Encoding.UTF8.GetByteCount(d.Manifest) > 32768)
            return new(false, [new("agent.json", "$", "The manifest exceeds 32 KiB.")]);
        try
        {
            var doc = Wire.Parse<JsonElement>(d.Manifest);
            if (doc.ValueKind != JsonValueKind.Object) return new(false, [new("agent.json", "$", "A JSON object is required.")]);
            string[] required = ["apiVersion", "name", "instructions", "inferenceProfile", "nodes", "requestedCapabilities", "budgets", "scheduleSeconds"];
            foreach (var key in required) if (!doc.TryGetProperty(key, out _)) Error(key, "Missing required field: " + key + ".");
            if (doc.TryGetProperty("budgets", out var budgets) && budgets.ValueKind == JsonValueKind.Object)
            {
                foreach (var key in new[] { "maxToolCalls", "maxIterations", "maxRunSeconds", "maxRunsPerHour", "maxInputBytes", "maxRetries" })
                    if (!budgets.TryGetProperty(key, out _)) Error("budgets." + key, "Missing budget: " + key + ".");
            }
            var a = Wire.Parse<AgentDefinition>(d.Manifest);
            if (!Regex.IsMatch(a.Name ?? "", "^[a-z][a-z0-9-]{0,31}$")) Error("name", "Use a lowercase English name with letters, digits or hyphens, up to 32 characters.");
            if (expectedName is not null && a.Name != expectedName) Error("name", "An agent identity cannot be renamed.");
            if (a.ApiVersion != "herd/v1") Error("apiVersion", "The version must be herd/v1.");
            if (a.Instructions != "instructions.md") Error("instructions", "The file must be instructions.md.");
            if (a.InferenceProfile is null || !baseline.InferenceProfiles.ContainsKey(a.InferenceProfile)) Error("inferenceProfile", "Choose a configured inference profile.");
            if (a.Nodes is null || a.Nodes.Length == 0) Error("nodes", "Specify at least one node.");
            if (a.RequestedCapabilities is null || a.RequestedCapabilities.Length == 0) Error("requestedCapabilities", "Request at least one capability.");
            else foreach (var c in a.RequestedCapabilities.Where(c => !Configuration.Capabilities.Contains(c))) Error("requestedCapabilities", "Unknown capability: " + c);
            try { RuntimeSkillCatalog.Resolve(baseline, a.Skills); }
            catch (Exception ex) when (ex is InvalidDataException or IOException or JsonException)
            { Error("skills", ex.Message); }
            try { Configuration.ValidateAgent(a, baseline); }
            catch (Exception ex) when (ex is InvalidDataException or ArgumentException or NullReferenceException)
            { if (issues.Count == 0) Error("$", "Check unique nodes, capabilities and budgets: tools 1–20; iterations 1–8; duration 5–300 s; runs/h 1–120; input 256–192000 bytes; output 16–4096 tokens; retries 0–2; reservation 1000–1000000; interval 60–86400 s."); }
        }
        catch (JsonException ex) { issues.Add(new("agent.json", ex.Path ?? "$", "Invalid JSON: " + ex.Message, Line: (int)(ex.LineNumber ?? 0) + 1, Column: (int)(ex.BytePositionInLine ?? 0) + 1)); }
        if (string.IsNullOrWhiteSpace(d.Instructions)) issues.Add(new("instructions.md", "$", "Write the agent mission and instructions."));
        else if (Encoding.UTF8.GetByteCount(d.Instructions) > 16384) issues.Add(new("instructions.md", "$", "Instructions exceed 16 KiB."));
        if (d.Persona is { } persona)
        {
            void PersonaError(string field, string message) => issues.Add(new("individual", field, message));
            if (!ValidText(persona.DisplayName, 80)) PersonaError("displayName", "Provide a display name up to 80 characters.");
            if (!ValidText(persona.Personality, 2048, true) || !ValidText(persona.SpeciesPersonality, 2048, true))
                PersonaError("personality", "Personality text must contain at most 2048 characters.");
            if (persona.Species is null || state.Species?.ContainsKey(persona.Species) != true) PersonaError("species", "Choose a known species.");
            if ((persona.ProfileId is null) != (persona.ProfileVersion is null) ||
                persona.ProfileId is not null && state.Profiles?.Any(p => p.Id == persona.ProfileId && p.Version == persona.ProfileVersion) != true)
                PersonaError("profileId", "Choose an existing profile version or a custom definition.");
        }
        return new(!issues.Any(e => e.Severity == "error"), issues.ToArray());
    }
    public string Save(string name, AgentDocument document, string expectedRevision)
    {
        lock (gate)
        {
            if (state.Archived!.Contains(name)) throw new InvalidOperationException("Restore this archived individual before editing.");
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
            if (state.Archived!.Contains(name)) throw new InvalidOperationException("Archived individuals cannot be activated.");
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
    public void SetArchived(string name, string expectedRevision, bool archived)
    {
        lock (gate)
        {
            var document = state.Drafts.GetValueOrDefault(name) ?? state.Active.GetValueOrDefault(name)?.Document ?? running.GetValueOrDefault(name)?.Document ?? throw new KeyNotFoundException();
            if (Revision(document) != expectedRevision) throw new InvalidOperationException("revision-conflict");
            if (!CanArchive(name)) throw new InvalidOperationException("A deployed or pending agent needs supervised retirement before archival.");
            var names = state.Archived!.Where(id => id != name).ToList();
            if (archived) names.Add(name);
            Write(state with { Archived = names.ToArray() });
        }
    }
    public string SaveSpecies(AgentSpecies species, string expectedRevision)
    {
        lock (gate)
        {
            if (!ValidId(species.Id) || !ValidText(species.Name, 80) || !ValidText(species.Personality, 2048, true))
                throw new InvalidDataException("Invalid species name or personality.");
            var current = state.Species!.GetValueOrDefault(species.Id);
            if (LibraryRevision(current) != expectedRevision) throw new InvalidOperationException("revision-conflict");
            var entries = new Dictionary<string, AgentSpecies>(state.Species!) { [species.Id] = species };
            if (entries.Count > 128) throw new InvalidDataException("Species capacity reached.");
            Write(state with { Species = entries }); return LibraryRevision(species);
        }
    }
    public AgentProfile PublishProfile(string id, string title, AgentDocument document, int expectedVersion)
    {
        lock (gate)
        {
            if (!ValidId(id) || !ValidText(title, 80) || !Validate(document).Valid) throw new InvalidDataException("Invalid profile.");
            int current = state.Profiles!.Where(p => p.Id == id).Select(p => p.Version).DefaultIfEmpty().Max();
            if (current != expectedVersion) throw new InvalidOperationException("profile-version-conflict");
            if (state.Profiles!.Length >= 512) throw new InvalidDataException("Profile capacity reached.");
            var profile = new AgentProfile(id, current + 1, title, document with { Persona = null });
            Write(state with { Profiles = [..state.Profiles, profile] }); return profile;
        }
    }
    public static string LibraryRevision<T>(T? value) => value is null ? "new" : StateStore.Digest(JsonSerializer.Serialize(value, Wire.Json));
    private static bool ValidId(string? value) => value is not null && Regex.IsMatch(value, "^[a-z][a-z0-9-]{0,31}$");
    private static bool ValidText(string? value, int maximum, bool empty = false) => value is not null &&
        value.Length <= maximum && !value.Contains('\0') && (empty || !string.IsNullOrWhiteSpace(value)) &&
        !value.Any(c => char.IsControl(c) && c is not ('\n' or '\r' or '\t'));
    private void SeedLibrary()
    {
        var species = state.Species is null ? new Dictionary<string, AgentSpecies>() : new(state.Species);
        foreach (var id in Initial.Concat(["beaver", "elephant", "fox", "custom"]))
            species.TryAdd(id, new(id, char.ToUpperInvariant(id[0]) + id[1..], ""));
        var profiles = state.Profiles?.ToList() ?? [];
        foreach (var entry in running.Values)
            if (!profiles.Any(p => p.Id == entry.Name)) profiles.Add(new(entry.Name, 1, entry.Name, entry.Document with { Persona = null }));
        state = state with { Species = species, Profiles = profiles.ToArray(), Archived = state.Archived ?? [] };
    }
    private void ValidateLibrary()
    {
        if (state.Species!.Count > 128 || state.Profiles!.Length > 512 || state.Archived!.Distinct().Count() != state.Archived!.Length)
            throw new InvalidDataException("Invalid catalog library bounds.");
        foreach (var (id, species) in state.Species)
            if (id != species.Id || !ValidId(id) || !ValidText(species.Name, 80) || !ValidText(species.Personality, 2048, true))
                throw new InvalidDataException("Invalid saved species.");
        if (state.Profiles.Select(p => (p.Id, p.Version)).Distinct().Count() != state.Profiles.Length)
            throw new InvalidDataException("Duplicate profile version.");
        foreach (var profile in state.Profiles)
            if (!ValidId(profile.Id) || profile.Version < 1 || !ValidText(profile.Title, 80) || profile.Document.Persona is not null || !Validate(profile.Document).Valid)
                throw new InvalidDataException("Invalid saved profile.");
        foreach (var id in state.Archived)
            if (!state.Drafts.ContainsKey(id) || !CanArchive(id)) throw new InvalidDataException("Invalid archived individual.");
    }
    private void Write(CatalogState next)
    {
        if (database is null) throw new InvalidOperationException("Operator catalog is disabled.");
        database.Write(next); state = next;
    }
}
