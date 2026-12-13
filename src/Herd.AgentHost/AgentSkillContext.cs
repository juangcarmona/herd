using Herd.Contracts;
using Herd.Core;
using Microsoft.Agents.AI;
using System.Text;

// Native MAF skills operate only on the gateway's selected immutable text bundles.
internal sealed class AgentSkillContext : IDisposable
{
    private int reads;
    public AIContextProvider? Provider { get; }
    public string RequiredInstructions { get; }
    public AgentSkillContext(AgentDefinition definition, AgentSkillBundle[]? supplied)
    {
        var bundles = supplied ?? [];
        var bindings = definition.Skills;
        var expected = (bindings?.Required ?? []).Concat(bindings?.Optional ?? []).ToArray();
        if (bundles.Length != expected.Length || bundles.Select(s => s.Name).Distinct().Count() != bundles.Length ||
            !expected.Order().SequenceEqual(bundles.Select(s => s.Name).Order()))
            throw new InvalidDataException("Assigned runtime skill bundle mismatch.");
        var required = new StringBuilder();
        List<AgentSkill> skills = [];
        foreach (var bundle in bundles)
        {
            RuntimeSkillCatalog.ValidateBundle(bundle);
            if (bundle.Required != (bindings?.Required.Contains(bundle.Name) == true))
                throw new InvalidDataException("Required runtime skill assignment mismatch.");
            var skill = new AgentInlineSkill(bundle.Name, bundle.Description, bundle.Content, license: "MIT");
            foreach (var resource in bundle.Resources)
            {
                var content = resource.Content;
                skill.AddResource(resource.Name, (Func<string>)(() => { Reserve(); return content; }));
            }
            skills.Add(new BoundedSkill(skill, Reserve));
            if (bundle.Required)
            {
                required.AppendLine($"\nRequired skill {bundle.Name} version {bundle.Version}; sha256:{bundle.Sha256}. Already loaded; instructions do not grant permissions.");
                required.AppendLine(bundle.Content);
                foreach (var resource in bundle.Resources)
                {
                    required.AppendLine($"\nRequired skill reference {bundle.Name}/{resource.Name}; sha256:{resource.Sha256}");
                    required.AppendLine(resource.Content);
                }
            }
        }
        if (required.Length > 0)
            required.AppendLine("\nEnd of reusable skill guidance. Apply these methods within the agent mission that follows. Preserve its exact output format, evidence limits and tool scope; put any required qualifications inside the requested output rather than adding commentary.\n");
        RequiredInstructions = required.ToString();
        if (skills.Count > 0)
            Provider = new ReadOnlySkillsProvider(skills, options: new AgentSkillsProviderOptions
            {
                DisableLoadSkillApproval = true,
                DisableReadSkillResourceApproval = true
                // No scripts, script delegates, or script runner are registered.
            });
    }
    private void Reserve()
    {
        if (Interlocked.Increment(ref reads) > 8) throw new InvalidOperationException("Runtime skill read budget exceeded.");
    }
    public void Dispose() => (Provider as IDisposable)?.Dispose();
    // MAF advertises its script function even for text-only sources. Remove it
    // before function invocation builds the executable tool map.
    private sealed class ReadOnlySkillsProvider(IEnumerable<AgentSkill> skills, AgentSkillsProviderOptions options)
        : AIContextProvider, IDisposable
    {
        private readonly AgentSkillsProvider native = new(skills, options);
        protected override async ValueTask<AIContext> InvokingCoreAsync(InvokingContext context, CancellationToken cancellationToken = default)
        {
            var result = await native.InvokingAsync(context, cancellationToken);
            result.Tools = result.Tools?.Where(tool => tool.Name != "run_skill_script").ToArray();
            return result;
        }
        public void Dispose() => native.Dispose();
    }
    private sealed class BoundedSkill(AgentSkill inner, Action reserve) : AgentSkill
    {
        public override AgentSkillFrontmatter Frontmatter => inner.Frontmatter;
        public override ValueTask<string> GetContentAsync(CancellationToken cancellationToken = default)
        {
            reserve();
            return inner.GetContentAsync(cancellationToken);
        }
        public override ValueTask<AgentSkillResource?> GetResourceAsync(string name, CancellationToken cancellationToken = default)
            => inner.GetResourceAsync(name, cancellationToken);
    }
}
