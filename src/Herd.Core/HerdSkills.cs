using System.Security.Cryptography;
using System.Text;
using System.Text.RegularExpressions;
using Herd.Contracts;

namespace Herd.Core;

// First-party guidance travels with the reviewed assembly, not an operator-supplied path.
internal static class HerdSkills
{
    internal const string HomeAssistant = "home-assistant";
    private static readonly Lazy<AgentSkillBundle> HomeAssistantBundle = new(() =>
    {
        using var stream = typeof(HerdSkills).Assembly.GetManifestResourceStream("Herd.Skills.home-assistant.SKILL.md")
            ?? throw new InvalidDataException("Packaged Home Assistant skill is missing.");
        using var reader = new StreamReader(stream, Encoding.UTF8);
        var content = reader.ReadToEnd();
        var description = Regex.Match(content, "^description: (.+)$", RegexOptions.Multiline);
        var version = Regex.Match(content, "^  version: \"([^\"]+)\"$", RegexOptions.Multiline);
        if (!description.Success || !version.Success || !content.StartsWith("---\nname: home-assistant\n", StringComparison.Ordinal))
            throw new InvalidDataException("Invalid packaged Home Assistant skill metadata.");
        var bundle = new AgentSkillBundle(HomeAssistant, version.Groups[1].Value, description.Groups[1].Value,
            content, Convert.ToHexStringLower(SHA256.HashData(Encoding.UTF8.GetBytes(content))), []);
        RuntimeSkillCatalog.ValidateBundle(bundle);
        return bundle;
    });

    internal static AgentSkillBundle? Find(string name) => name == HomeAssistant ? HomeAssistantBundle.Value : null;
}
