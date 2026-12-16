using Herd.Contracts;
using Herd.Core;
using System.Text.Json;
using Microsoft.Data.Sqlite;

internal static class AgentIndividualTests
{
    private static void Check(bool condition, string message) { if (!condition) throw new Exception(message); }
    private static void Reject(Action action, string message)
    {
        try { action(); }
        catch (Exception e) when (e is InvalidDataException or InvalidOperationException or SqliteException) { return; }
        throw new Exception(message);
    }
    private static AgentDocument Individual(AgentDocument source, string id, string display, string personality)
    {
        var definition = Wire.Parse<AgentDefinition>(source.Manifest) with { Name = id };
        return new(JsonSerializer.Serialize(definition, Wire.Json), source.Instructions,
            new(display, "suricata", "suricata", 1, personality, "Curious and observant."));
    }
    public static void Run(RuntimeConfig config, string temp)
    {
        var path = Path.Combine(temp, "individuals.json");
        var source = new AgentCatalog(config, null).Running("suricata");
        var importedActive = new AgentDeployment("legacy-active", 62101, 17646, Individual(source, "legacy-active", "Legacy Active", "Calm.") with { Persona = null });
        var legacy = JsonSerializer.Serialize(new CatalogState(new() { ["legacy-active"] = importedActive }, new() { ["legacy-draft"] = Individual(source, "legacy-draft", "Legacy", "Reserved.") with { Persona = null } }), Wire.Json);
        File.WriteAllText(path, legacy);
        var catalog = new AgentCatalog(config, path);
        Check(catalog.Deployments.Single(d => d.Name == "legacy-active") == importedActive, "migration changed a legacy UID, port or definition");
        Check(JsonSerializer.Serialize(catalog.Read("legacy-draft"), Wire.Json).Contains("legacy-draft"), "migration lost a draft");
        Check(File.ReadAllText(path) == legacy, "migration changed the JSON recovery source");
        Check(File.ReadAllBytes(Path.ChangeExtension(path, ".db")).Take(15).SequenceEqual("SQLite format 3"u8.ToArray()), "catalog is not SQLite");
        if (OperatingSystem.IsLinux()) Check(File.GetUnixFileMode(Path.ChangeExtension(path, ".db")) == (UnixFileMode.UserRead | UnixFileMode.UserWrite), "catalog permissions widened");
        var first = Individual(source, "suri", "Suri", "Concise.");
        var second = Individual(source, "vigia", "Vigía", "Explain uncertainty.");
        var firstRevision = catalog.Save("suri", first, "new");
        var secondRevision = catalog.Save("vigia", second, "new");
        Reject(() => catalog.Save("suri", second, firstRevision), "changing the stable ID was allowed");
        Check(catalog.Deployments.All(d => d.Name is not ("suri" or "vigia")), "saving an individual deployed it");
        var modified = first with { Persona = first.Persona! with { DisplayName = "Suri Home", Personality = "Brief and precise." } };
        firstRevision = catalog.Save("suri", modified, firstRevision);
        Reject(() => catalog.Save("suri", first, AgentCatalog.Revision(first)), "stale individual edit accepted");
        Check(JsonSerializer.Serialize(catalog.Read("vigia"), Wire.Json).Contains("Explain uncertainty."), "editing one individual changed another");
        var originalProfile = catalog.Profiles().Single(p => p.Id == "suricata" && p.Version == 1);
        var profile = catalog.PublishProfile("suricata", "Observer", source with { Instructions = "A new observer profile." }, 1);
        Check(profile.Version == 2 && catalog.Profiles().Contains(originalProfile), "profile history was overwritten");
        Reject(() => catalog.PublishProfile("suricata", "Stale", source, 1), "stale profile publication accepted");
        Check(JsonSerializer.Serialize(catalog.Read("suri"), Wire.Json).Contains("Brief and precise."), "profile publication replaced an individual");
        var species = catalog.Species().Single(s => s.Id == "suricata");
        catalog.SaveSpecies(species with { Personality = "A later species default." }, AgentCatalog.LibraryRevision(species));
        Reject(() => catalog.SaveSpecies(species, AgentCatalog.LibraryRevision(species)), "stale species edit accepted");
        Check(JsonSerializer.Serialize(catalog.Read("suri"), Wire.Json).Contains("Curious and observant."), "species edit silently changed an individual");
        Check(!catalog.Validate(first with { Persona = first.Persona! with { Species = "missing" } }).Valid, "unknown species accepted");
        Check(!catalog.Validate(first with { Persona = first.Persona! with { ProfileVersion = 999 } }).Valid, "missing profile version accepted");
        Check(!catalog.Validate(first with { Persona = first.Persona! with { DisplayName = new string('a', 81) } }).Valid, "unbounded display name accepted");
        catalog.SetArchived("vigia", secondRevision, true);
        Reject(() => catalog.Save("vigia", second, secondRevision), "archived individual edited");
        Reject(() => catalog.Activate("vigia", secondRevision), "archived individual activated");
        var restart = new AgentCatalog(config, path);
        Check(JsonSerializer.Serialize(restart.Read("vigia"), Wire.Json).Contains("\"archived\":true"), "archival lost on restart");
        restart.SetArchived("vigia", secondRevision, false);
        var stale = new AgentCatalog(config, path);
        restart.Activate("suri", firstRevision);
        var deployed = new AgentCatalog(config, path);
        Check(deployed.Runtime().Principals.Single(p => p.Name == "suri").Grants.Length == 0, "profile or species copied grants");
        Check(deployed.Runtime().Principals.Single(p => p.Name == "suricata") == config.Principals[0], "migration changed existing policy");
        Check(deployed.Instructions("suri").Contains("Brief and precise."), "individual personality did not reach runtime instructions");
        Check(deployed.Running("suri").Persona!.DisplayName == "Suri Home", "display name lost on restart");
        Reject(() => deployed.SetArchived("suri", firstRevision, true), "deployed individual archived without retirement");
        Reject(() => stale.Save("vigia", second with { Instructions = "stale process" }, secondRevision), "stale catalog process overwrote newer data");
        File.WriteAllText(path, "{invalid legacy ignored after migration}");
        Check(new AgentCatalog(config, path).Running("suri").Persona!.DisplayName == "Suri Home", "established database fell back to changed legacy JSON");
        using (var connection = new SqliteConnection($"Data Source={Path.ChangeExtension(path, ".db")};Pooling=False"))
        {
            connection.Open(); using var command = connection.CreateCommand(); command.CommandText = "PRAGMA user_version=999;"; command.ExecuteNonQuery();
        }
        Reject(() => new AgentCatalog(config, path), "unsupported database silently fell back to JSON");
        Console.WriteLine("PASS: individual catalog SQLite migration, same-species identities, profile versions, personality, archival, restart and independent grants.");
    }
}
