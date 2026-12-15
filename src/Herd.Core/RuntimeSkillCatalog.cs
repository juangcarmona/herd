using Herd.Contracts;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using System.Text.RegularExpressions;

namespace Herd.Core;

// Operator-owned knowledge, never authority or an executable extension mechanism.
public static partial class RuntimeSkillCatalog
{
    [GeneratedRegex("^[a-z][a-z0-9]*(?:-[a-z0-9]+)*$")]
    private static partial Regex SkillName();
    private static readonly HashSet<string> TextExtensions = [".md", ".txt", ".json", ".yaml", ".yml", ".csv", ".xml"];
    private static int Bytes(string text) => Encoding.UTF8.GetByteCount(text);
    private static bool HashMatches(string text, string hash) => Convert.ToHexStringLower(SHA256.HashData(Encoding.UTF8.GetBytes(text))) == hash;
    public static void ValidateBundle(AgentSkillBundle skill)
    {
        if (skill is null || skill.Name is null || !SkillName().IsMatch(skill.Name) || skill.Name.Length > 64 || skill.Name.StartsWith("lighthouse-", StringComparison.Ordinal) ||
            skill.Name is "adr" or "architecture-docs" or "writing-for-agents" or "ponytail" ||
            string.IsNullOrWhiteSpace(skill.Version) || skill.Version.Length > 40 ||
            string.IsNullOrWhiteSpace(skill.Description) || skill.Description.Length > 1024 ||
            string.IsNullOrWhiteSpace(skill.Content) || !HashMatches(skill.Content, skill.Sha256) ||
            skill.Resources is null || skill.Resources.Length > 16)
            throw new InvalidDataException("Invalid pinned runtime skill.");
        var names = new HashSet<string>(StringComparer.Ordinal);
        var size = Bytes(skill.Content);
        foreach (var resource in skill.Resources)
        {
            if (resource is null || resource.Name is null || resource.Name.Length > 160 || resource.Name.Contains('\\') || Path.IsPathRooted(resource.Name) ||
                resource.Name.Split('/').Any(p => p is "" or "." or "..") || !TextExtensions.Contains(Path.GetExtension(resource.Name)) ||
                resource.Content is null || !HashMatches(resource.Content, resource.Sha256) || !names.Add(resource.Name))
                throw new InvalidDataException("Invalid read-only skill reference.");
            size += Bytes(resource.Content);
        }
        if (size > 32768) throw new InvalidDataException("Runtime skill exceeds 32 KiB.");
    }
    public static SkillCatalogSnapshot Read(string path)
    {
        if (!Path.IsPathFullyQualified(path) || !File.Exists(path) || (File.GetAttributes(path) & FileAttributes.ReparsePoint) != 0)
            throw new InvalidDataException("Configured runtime skill catalog is unavailable.");
        using var file = File.OpenRead(path);
        if (file.Length > 1048576) throw new InvalidDataException("Runtime skill catalog exceeds 1 MiB.");
        using var reader = new StreamReader(file);
        var catalog = Wire.Parse<SkillCatalogSnapshot>(reader.ReadToEnd());
        if (catalog.Schema != "herd/skill-catalog/v1" || catalog.Source != "https://github.com/juangcarmona/skills" || catalog.License != "MIT" ||
            catalog.Revision is null || !Regex.IsMatch(catalog.Revision, "^[0-9a-f]{40}$") || catalog.Skills is null || catalog.Skills.Length > 64 ||
            catalog.Skills.Any(s => s is null) ||
            catalog.Skills.Select(s => s.Name).Distinct().Count() != catalog.Skills.Length)
            throw new InvalidDataException("Invalid canonical runtime skill catalog.");
        foreach (var skill in catalog.Skills) ValidateBundle(skill);
        return catalog;
    }
    public static AgentSkillBundle[] Resolve(RuntimeConfig config, SkillBindings? bindings)
    {
        if (bindings is null) return [];
        if (bindings.Required is null || bindings.Optional is null || bindings.Required.Length + bindings.Optional.Length > 8)
            throw new InvalidDataException("Skills require two arrays and at most eight bindings.");
        var names = bindings.Required.Concat(bindings.Optional).ToArray();
        if (names.Any(n => n is null || !SkillName().IsMatch(n)) || names.Distinct().Count() != names.Length)
            throw new InvalidDataException("Skill bindings must be unique canonical names.");
        if (names.Length == 0) return [];
        if (config.SkillCatalogFile is null) throw new InvalidDataException("Configure the runtime skill catalog before assigning skills.");
        var catalog = Read(config.SkillCatalogFile).Skills.ToDictionary(s => s.Name);
        foreach (var name in names)
            if (HerdSkills.Find(name) is { } owned && !catalog.TryAdd(name, owned))
                throw new InvalidDataException("Pinned catalog shadows a packaged Herd skill: " + name);
        var selected = names.Select(name => catalog.TryGetValue(name, out var skill)
            ? skill with { Required = bindings.Required.Contains(name) }
            : throw new InvalidDataException("Assigned skill is absent from the pinned runtime catalog: " + name)).ToArray();
        static int Size(AgentSkillBundle skill) => Bytes(skill.Content) + skill.Resources.Sum(r => Bytes(r.Content));
        if (selected.Sum(Size) > 65536 || selected.Where(s => s.Required).Sum(Size) > 24576)
            throw new InvalidDataException("Assigned skill content exceeds the 64 KiB total or 24 KiB required limit.");
        return selected;
    }
}
