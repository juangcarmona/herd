using System.Text.Json;
using Herd.Contracts;

internal static class ExecutionBudgetContext
{
    public static string Describe(AgentDefinition agent, RunTicket ticket) =>
        "\nAuthenticated execution budget: " + JsonSerializer.Serialize(new
        {
            budgets = agent.Budgets,
            deadlineUtc = ticket.Deadline
        }, Wire.Json) +
        "\nThese configured limits are hard ceilings, not a balance of remaining shared allowance. " +
        "The gateway can enforce stricter shared investigation limits. " +
        "Invoke required tools before explanation, keep requests and summaries short, " +
        "and reserve output space for the result. If evidence or allowance is insufficient, " +
        "state that limitation instead of claiming completion.\n";
}
