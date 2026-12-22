using System.Text.Json;
using System.Text.Json.Nodes;
using Herd.Contracts;
using Herd.Core;

internal static class FamilyIntentPlannerTests
{
    private static readonly DateOnly Day = new(2026, 12, 22);
    private static readonly InferenceProfile Local = new("OpenAICompatible", "http://127.0.0.1:12415/v1", "qwen4-ninfer");
    private static readonly HashSet<string> Intents = ["agenda.read", "agenda.overlap", "agenda.create", "shopping.create",
        "shopping.catalog", "shopping.items", "property.list", "sensor.temperature", "documents.meal"];

    internal static async Task<int> Run()
    {
        const string explicitEvent = "añade ensayo hoy a las20:00 para mí";
        const string eventArgs = """{"title":"ensayo","date":"2026-12-22","time":"20:00"}""";
        const string typo = "CVrea una lsita de la comrpa para navbidad";
        const string shoppingArgs = """{"name":"Navidad"}""";
        var assertions = 0;
        void Check(bool condition, string description)
        {
            if (!condition) throw new Exception("Family intent planner: " + description);
            assertions++;
        }

        async Task<FamilyIntentResult> Plan(string utterance, string kind, string args) =>
            await FamilyIntentPlanner.PlanAsync(new(Guid.NewGuid(), utterance, Day, Intents), Local,
                (_, _) => Task.FromResult(Completion(kind, args)));

        Check((await Plan("Qué toca hoy", "agenda.read", """{"day":"hoy","scope":"household"}""")).Proposal
            is FamilyAgendaRead { Arguments: { ByMember: false, Scope: "household", Date: var today } } && today == Day, "Agenda today");
        Check((await Plan("resumen de hoy de toda la familia, miembro a miembro", "agenda.read",
            """{"day":"hoy","scope":"household","byMember":true}""")).Proposal
            is FamilyAgendaRead { Arguments: { ByMember: true, Scope: "household" } }, "Agenda member grouping");
        Check((await Plan("¿Se solapan mis compromisos de hoy? Tengo un recordatorio de ropa de todo el día.", "agenda.overlap",
            """{"day":"hoy"}""")).Proposal is FamilyAgendaOverlap { Arguments.Date: var conflictDay } && conflictDay == Day,
            "overlap delegates date only, with no fabricated timed interval");
        var clarified = await Plan("añade que hoy tengo ensayo a las8", "clarify",
            """{"reason":"ambiguous_time","choices":["08:00","20:00"]}""");
        Check(clarified is { Status: "clarify", Proposal: null, Clarification: { Choices: ["08:00", "20:00"],
            Prompt: "¿Son las 08:00 o las 20:00?" } }, "ambiguous attached hour produces Spanish 08/20 clarification");
        Check((await Plan("añade que hoy tengo ensayo a las8", "agenda.create", eventArgs)) is
            { Proposal: null, Clarification: { Reason: "ambiguous_time", Choices: ["08:00", "20:00"] } },
            "invented 20:00 yields a replyable clarification grounded in the literal hour");
        Check((await Plan("añade que hoy tengo ensayo a las8", "clarify", """{"reason":"ambiguous_time"}""")) is
            { Proposal: null, Clarification: { Choices: ["08:00", "20:00"] } }, "missing model choices are derived from the turn");
        Check((await Plan("añade que hoy tengo ensayo a las8", "clarify", """{"reason":"ambiguous_time","choices":["09:00","21:00"]}""")) is
            { Proposal: null, Clarification: { Choices: ["08:00", "20:00"] } }, "invented choices cannot override the literal hour");
        foreach (var text in new[] { "añade que hoy tengo ensayo a las 8 o a las 9", "añade que hoy tengo ensayo a las 8 o 9",
                                     "añade que hoy tengo ensayo a las 8 de la tarde" })
            Check((await Plan(text, "clarify", """{"reason":"ambiguous_time"}""")) is
                { Proposal: null, Clarification: { Choices: null } }, "multiple or qualified hours cannot anchor a replyable pair");
        var eventResult = await Plan(explicitEvent, "agenda.create", eventArgs);
        Check(eventResult.Proposal is
            FamilyAgendaCreate { Arguments: { Title: "ensayo", Time: "20:00", Date: var date } } && date == Day,
            "explicit self event with no invented duration");
        var eventProposal = JsonSerializer.SerializeToElement(eventResult, Wire.Json).GetProperty("proposal");
        Check(eventProposal.GetProperty("kind").GetString() == "agenda.create" &&
            eventProposal.GetProperty("arguments").EnumerateObject().Select(field => field.Name).ToHashSet()
                .SetEquals(["title", "date", "time"]), "v0.1 event arguments exclude identity and duration");
        Check((await Plan("añádeme ensayo hoy a las 20:00", "agenda.create", eventArgs)).Proposal is
            FamilyAgendaCreate { Arguments.Time: "20:00" }, "natural self request does not need a specific phrase");
        Check((await Plan("añade ensayo hoy a las20:00 para otra persona", "clarify", """{"reason":"missing_subject"}"""))
            is { Proposal: null, Clarification.Reason: "missing_subject" }, "ambiguous subject clarification carries no identity");
        Check((await Plan(explicitEvent, "agenda.create", eventArgs.Replace("2026-12-22", "2026-12-23")))
            is { Proposal: null, Clarification.Reason: "missing_day" }, "date must match the trusted anchor and literal day");
        Check((await Plan("añade ensayo hoy de 20:00 a 21:00 para mí", "agenda.create", eventArgs))
            is { Proposal: null, Clarification.Reason: "ambiguous_request" }, "a range cannot silently become a point event");
        Check((await Plan("Qué toca ayer", "agenda.read", """{"scope":"household"}"""))
            is { Proposal: null, Clarification.Reason: "missing_day" }, "missing extracted date cannot silently default to today");
        Check((await Plan(typo, "shopping.create", shoppingArgs)).Proposal is
            FamilyShoppingCreate { Arguments.Name: "Navidad" }, "misspelled named-list creation");
        Check((await Plan("qué listas hay activas", "shopping.catalog", "{}")).Proposal is FamilyShoppingCatalog,
            "active list catalog is independent of items and result emptiness");
        Check((await Plan("¿qué hay en la lista Navidad?", "shopping.items", """{"listName":"Navidad"}""")).Proposal is
            FamilyShoppingItems { Arguments.ListName: "Navidad" }, "list items are separate");
        Check((await Plan("qué casas tenemos", "property.list", "{}")).Proposal is FamilyPropertyList, "property Assets");
        foreach (var site in new[] { "Almorox", "Paracuellos" })
            Check((await Plan($"qué temperatura hace en el salón de {site}", "sensor.temperature",
                JsonSerializer.Serialize(new { site, room = "salón" }))).Proposal is
                FamilySensorTemperature { Arguments: { Site: var requested, Room: "salón" } } && requested == site,
                "temperature preserves the supplied site and does not invent an entity");
        Check((await Plan("qué temperatura hace en el salón de Almorox", "sensor.temperature",
            """{"site":"Paracuellos","room":"salón"}""")) is { Proposal: null, Clarification.Reason: "ambiguous_site" },
            "invented site is withheld");
        Check((await Plan("Qué comieron ayer", "documents.meal", """{"day":"ayer"}""")).Proposal is
            FamilyDocumentMeal { Arguments.Date: var mealDate } && mealDate == Day.AddDays(-1), "yesterday meal routes to document evidence");

        var turn = new FamilyIntentTurn(Guid.NewGuid(), typo, Day, new HashSet<string> { "shopping.create" });
        var calls = 0;
        Task<string> Fixture(JsonObject request, CancellationToken cancellation)
        {
            calls++;
            var prompt = request["messages"]![0]!["content"]!.GetValue<string>();
            Check(prompt.Contains("shopping.create", StringComparison.Ordinal) && !prompt.Contains("agenda.create", StringComparison.Ordinal),
                "only admitted operation grammar enters prompt");
            Check(request["messages"]![1]!["content"]!.GetValue<string>() == typo && !request.ContainsKey("tools") &&
                !request.ContainsKey("tool_choice") && !request.ToJsonString().Contains(turn.TurnId.ToString(), StringComparison.Ordinal) &&
                request["max_tokens"]!.GetValue<int>() == FamilyIntentPlanner.ModelOutputTokens,
                "input is a bounded utterance with no tools or trusted turn identifier");
            cancellation.ThrowIfCancellationRequested();
            return Task.FromResult(Completion("shopping.create", shoppingArgs));
        }
        var result = await FamilyIntentPlanner.PlanAsync(turn, Local, Fixture);
        var repeated = await FamilyIntentPlanner.PlanAsync(turn, Local, Fixture);
        Check(calls == 2 && result == repeated && result.TurnId == turn.TurnId && result.Status == "proposed",
            "repeated model interpretation only proposes against the same trusted turn, with no command executor");
        var wire = JsonSerializer.SerializeToElement(result, Wire.Json);
        var proposal = wire.GetProperty("proposal");
        Check(proposal.EnumerateObject().Count() == 2 && proposal.GetProperty("kind").GetString() == "shopping.create" &&
            proposal.GetProperty("arguments").GetProperty("name").GetString() == "Navidad", "v0.1 proposal envelope");

        foreach (var bad in new[] {
            """{"kind":"shopping.create","arguments":{"name":"Navidad","actorId":"foreign"}}""",
            """{"kind":"shopping.create","arguments":{"name":"Navidad","tool":"CreateList"}}""",
            """{"kind":"shopping.create","arguments":{"name":"Navidad"},"turnId":"foreign"}""",
            """{"kind":"shopping.create","arguments":{"name":"Navidad","name":"Otra"}}""",
            """{"kind":"shopping_list_create","arguments":{"name":"Navidad"}}""",
            """{"kind":"property.list","arguments":{}}""",
            """{"kind":"shopping.create","arguments":{"name":"https://example.invalid"}}""",
            """{"kind":"clarify","arguments":{"reason":"ambiguous_time","choices":["08:00","20:00"]}}""",
            """{"kind":"shopping.create","arguments":null}""",
        })
        {
            var denied = await FamilyIntentPlanner.PlanAsync(turn, Local, (_, _) => Task.FromResult(CompletionContent(bad)));
            Check(denied is { Proposal: null, Code: "invalid_model_reply" }, "invalid or unauthorized proposal refused");
        }
        foreach (var invalidCompletion in new[] {
            CompletionContent("{}", model: "unexpected"), CompletionContent("{}", finish: "length"),
            CompletionContent("""{"kind":"shopping.create","arguments":{"name":"Navidad"}}""", tool: "write"),
            new string('x', FamilyIntentPlanner.ModelResponseBytes + 1),
        })
            Check((await FamilyIntentPlanner.PlanAsync(turn, Local, (_, _) => Task.FromResult(invalidCompletion)))
                is { Proposal: null, Code: "invalid_model_reply" }, "invalid completion refused");

        Check((await FamilyIntentPlanner.PlanAsync(turn, Local with { Endpoint = "https://example.invalid/v1" }, Fixture))
            is { Code: "local_profile_required" } && calls == 2, "unapproved inference is never invoked");
        Check((await FamilyIntentPlanner.PlanAsync(turn, Local, (_, _) => throw new HttpRequestException("synthetic")))
            is { Status: "unavailable", Code: "planner_unavailable", Proposal: null }, "provider failure is distinct from an empty read");
        Check((await FamilyIntentPlanner.PlanAsync(turn with { Text = new string('a', 2049) }, Local, Fixture))
            is { Code: "invalid_turn" } && calls == 2, "oversize input refused before inference");
        return assertions;
    }

    private static string Completion(string kind, string args) =>
        CompletionContent(JsonSerializer.Serialize(new { kind, arguments = Wire.Parse<JsonElement>(args) }));

    private static string CompletionContent(string content, string model = "qwen4-ninfer", string finish = "stop", string? tool = null) =>
        JsonSerializer.Serialize(new { model, choices = new[] { new { finish_reason = finish, message = new { role = "assistant", content, tool_calls = tool } } } });
}
