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
        "\nNon-null configured limits are hard ceilings, not a balance of remaining shared allowance. " +
        "Null token limits mean Herd does not impose a token ceiling; the model context and execution deadline still apply. " +
        "The gateway can enforce stricter shared investigation limits. " +
        "Invoke required tools before explanation. Aim for a concise answer: start with the conclusion, " +
        "then include supporting detail only when useful. Brevity is a preference, not a reason to omit necessary facts or stop mid-answer. " +
        "If evidence or allowance is insufficient, " +
        "state that limitation instead of claiming completion.\n";
}
