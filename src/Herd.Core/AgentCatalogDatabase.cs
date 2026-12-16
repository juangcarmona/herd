using System.Text.Json;
using Herd.Contracts;
using Microsoft.Data.Sqlite;

namespace Herd.Core;

// AppHost and the gateway share desired state. Short transactions and a generation
// check prevent a stale process from overwriting a newer operator catalog.
internal sealed class AgentCatalogDatabase
{
    private readonly string legacyPath;
    private readonly string databasePath;
    private long generation;
    private bool initialized;

    public AgentCatalogDatabase(string path)
    {
        if (!Path.IsPathFullyQualified(path)) throw new InvalidDataException("Absolute catalog path required.");
        legacyPath = path;
        databasePath = path.EndsWith(".json", StringComparison.OrdinalIgnoreCase) ? Path.ChangeExtension(path, ".db") : path;
    }

    public CatalogState Read()
    {
        if (File.Exists(databasePath))
        {
            using var connection = Open();
            using var transaction = connection.BeginTransaction();
            var version = Scalar(connection, "PRAGMA user_version;");
            if (version is not (0 or 1)) throw new InvalidDataException("Unsupported agent catalog schema.");
            if (version == 1)
            {
                using var check = connection.CreateCommand(); check.CommandText = "PRAGMA quick_check;";
                if ((string?)check.ExecuteScalar() != "ok") throw new InvalidDataException("Corrupt agent catalog.");
                generation = Scalar(connection, "SELECT generation FROM catalog_meta WHERE id=1;");
                if (generation < 1) throw new InvalidDataException("Invalid agent catalog generation.");
                var active = Rows<AgentDeployment>(connection, "SELECT content FROM deployments;").ToDictionary(e => e.Name);
                var drafts = new Dictionary<string, AgentDocument>();
                using (var command = connection.CreateCommand())
                {
                    command.CommandText = "SELECT id, content FROM drafts;";
                    using var reader = command.ExecuteReader();
                    while (reader.Read()) drafts.Add(reader.GetString(0), Wire.Parse<AgentDocument>(reader.GetString(1)));
                }
                var result = new CatalogState(active, drafts,
                    Rows<AgentSpecies>(connection, "SELECT content FROM species;").ToDictionary(s => s.Id),
                    Rows<AgentProfile>(connection, "SELECT content FROM profiles;"),
                    Rows<string>(connection, "SELECT content FROM archived;"));
                transaction.Commit(); initialized = true; return result;
            }
        }
        // The JSON remains an untouched recovery source. An established DB always
        // wins; a corrupt or unsupported DB never falls back to stale JSON.
        return legacyPath != databasePath && File.Exists(legacyPath)
            ? Wire.Parse<CatalogState>(File.ReadAllText(legacyPath)) : new([], []);
    }

    public void Initialize(CatalogState state)
    {
        if (!initialized) Write(state);
    }

    public void Write(CatalogState state)
    {
        using var connection = Open();
        using var transaction = connection.BeginTransaction();
        long version = Scalar(connection, "PRAGMA user_version;");
        if (version is not (0 or 1)) throw new InvalidDataException("Unsupported agent catalog schema.");
        Execute(connection, """
            CREATE TABLE IF NOT EXISTS catalog_meta(id INTEGER PRIMARY KEY CHECK(id=1), generation INTEGER NOT NULL);
            INSERT OR IGNORE INTO catalog_meta VALUES(1,0);
            CREATE TABLE IF NOT EXISTS deployments(id TEXT PRIMARY KEY, uid INTEGER UNIQUE NOT NULL, port INTEGER UNIQUE NOT NULL, content TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS drafts(id TEXT PRIMARY KEY, content TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS species(id TEXT PRIMARY KEY, content TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS profiles(id TEXT NOT NULL, version INTEGER NOT NULL CHECK(version>0), content TEXT NOT NULL, PRIMARY KEY(id,version));
            CREATE TABLE IF NOT EXISTS archived(id TEXT PRIMARY KEY, content TEXT NOT NULL);
            """);
        if (Scalar(connection, "SELECT generation FROM catalog_meta WHERE id=1;") != generation)
            throw new InvalidOperationException("Catalog changed in another process. Restart or reload the gateway before editing.");
        Execute(connection, "DELETE FROM deployments; DELETE FROM drafts; DELETE FROM species; DELETE FROM profiles; DELETE FROM archived;");
        foreach (var (id, deployment) in state.Active)
            Execute(connection, "INSERT INTO deployments VALUES($id,$uid,$port,$content);", ("$id", id),
                ("$uid", (long)deployment.Uid), ("$port", deployment.Port), ("$content", Serialize(deployment)));
        foreach (var (id, document) in state.Drafts) Insert(connection, "drafts", id, document);
        foreach (var (id, species) in state.Species!) Insert(connection, "species", id, species);
        foreach (var profile in state.Profiles!)
            Execute(connection, "INSERT INTO profiles VALUES($id,$version,$content);", ("$id", profile.Id),
                ("$version", profile.Version), ("$content", Serialize(profile)));
        foreach (var id in state.Archived!) Insert(connection, "archived", id, id);
        Execute(connection, "UPDATE catalog_meta SET generation=generation+1 WHERE id=1; PRAGMA user_version=1;");
        transaction.Commit(); generation++; initialized = true;
    }

    private SqliteConnection Open()
    {
        var directory = Path.GetDirectoryName(databasePath)!;
        Directory.CreateDirectory(directory);
        using (var file = new FileStream(databasePath, FileMode.OpenOrCreate, FileAccess.ReadWrite, FileShare.ReadWrite))
            if (OperatingSystem.IsLinux()) File.SetUnixFileMode(databasePath, UnixFileMode.UserRead | UnixFileMode.UserWrite);
        var connection = new SqliteConnection(new SqliteConnectionStringBuilder { DataSource = databasePath, Pooling = false }.ToString());
        try
        {
            connection.Open();
            Execute(connection, "PRAGMA journal_mode=DELETE; PRAGMA synchronous=FULL; PRAGMA busy_timeout=5000;");
            return connection;
        }
        catch { connection.Dispose(); throw; }
    }

    private static string Serialize<T>(T value) => JsonSerializer.Serialize(value, Wire.Json);
    private static void Insert<T>(SqliteConnection connection, string table, string id, T value) =>
        Execute(connection, $"INSERT INTO {table} VALUES($id,$content);", ("$id", id), ("$content", Serialize(value)));
    private static T[] Rows<T>(SqliteConnection connection, string sql)
    {
        using var command = connection.CreateCommand(); command.CommandText = sql;
        using var reader = command.ExecuteReader(); List<T> values = [];
        while (reader.Read()) values.Add(Wire.Parse<T>(reader.GetString(0)));
        return values.ToArray();
    }
    private static long Scalar(SqliteConnection connection, string sql)
    {
        using var command = connection.CreateCommand(); command.CommandText = sql;
        return Convert.ToInt64(command.ExecuteScalar());
    }
    private static void Execute(SqliteConnection connection, string sql, params (string Key, object Value)[] parameters)
    {
        using var command = connection.CreateCommand(); command.CommandText = sql;
        foreach (var (key, value) in parameters) command.Parameters.AddWithValue(key, value);
        command.ExecuteNonQuery();
    }
}
