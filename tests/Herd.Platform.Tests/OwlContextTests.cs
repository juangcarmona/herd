using Herd.Contracts;
using Herd.Core;

internal static class OwlContextTests
{
    internal static int Run(string directory)
    {
        using var store = new StateStore(Path.Combine(directory, "owl-context"));
        var owl = new OwlContextStore(store);
        var now = DateTimeOffset.UtcNow;
        var household = Guid.NewGuid();
        var audience = new DocumentAnswerAudience("telegram-group", Guid.NewGuid());
        var actor = Guid.NewGuid();
        var scope = StateStore.Digest("synthetic-actor");
        int assertions = 0;
        void Check(bool success, string description)
        {
            if (!success) throw new Exception(description);
            assertions++;
        }
        Check(File.Exists(Path.Combine(directory, "owl-context", OwlContextStore.FileName)), "opted-in empty snapshot exists");

        OwlTurn Offer(OwlContextStore context, string label, DateTimeOffset at, OwlTopic? target = null, string kind = "create")
        {
            var turn = new OwlTurn(OwlEnvelope.Version, Guid.NewGuid(), at, at.AddSeconds(45), household, audience, actor,
                label, DateOnly.FromDateTime(at.UtcDateTime), ["shopping.create", "agenda.read"]);
            var started = context.Begin(scope, turn, at);
            FamilyIntentProposal? proposal = kind switch
            {
                "create" => new FamilyShoppingCreate(new(label)),
                "agenda" => new FamilyAgendaRead(new(DateOnly.FromDateTime(at.UtcDateTime), "household", false)),
                _ => null,
            };
            context.Finish(scope, turn, started.Order, new(turn.RequestId, kind == "resume" ? "resumed" : "proposed",
                Proposal: proposal, Target: target), at);
            return turn;
        }
        OwlAck Receipt(OwlTurn turn, OwlResource? resource, DateTimeOffset at, string outcome = "applied") =>
            new(OwlEnvelope.Version, Guid.NewGuid(), at, at.AddSeconds(45), household, audience, actor, turn.RequestId,
                Guid.NewGuid(), outcome, resource);
        Guid? Focus(OwlContextStore context, DateTimeOffset at) => context.Begin(scope,
            new(OwlEnvelope.Version, Guid.NewGuid(), at, at.AddSeconds(45), household, audience, actor,
                "Añade pan", null, ["shopping.add"]), at).Focus;

        var older = Offer(owl, "Navidad", now);
        var newer = Offer(owl, "Compra semanal", now.AddSeconds(1));
        var nav = new OwlResource(Guid.NewGuid(), "Navidad");
        var week = new OwlResource(Guid.NewGuid(), "Compra semanal");
        var weekAck = Receipt(newer, week, now.AddSeconds(70));
        var weekTopic = owl.Ack(scope, weekAck, now.AddSeconds(70)).Target!;
        owl = new OwlContextStore(store);
        Check(owl.Ack(scope, weekAck with { RequestId = Guid.NewGuid() }, now.AddSeconds(71)).Target == weekTopic,
            "lost acknowledgement retries original receipt after restart");
        var navTopic = owl.Ack(scope, Receipt(older, nav, now.AddSeconds(80)), now.AddSeconds(80)).Target!;
        Check(Focus(owl, now.AddSeconds(81)) == weekTopic.TopicId, "older acknowledgement cannot take focus");

        var delayed = Offer(owl, "Tercera lista", now.AddSeconds(82));
        var resume = Offer(owl, "Volvamos a Navidad", now.AddSeconds(83), navTopic, "resume");
        Check(Focus(owl, now.AddSeconds(84)) == weekTopic.TopicId, "resume is provisional until lookup succeeds");
        owl.Ack(scope, Receipt(resume, nav, now.AddSeconds(85), "read"), now.AddSeconds(85));
        var agenda = Offer(owl, "Hoy", now.AddSeconds(86), kind: "agenda");
        owl.Ack(scope, Receipt(agenda, null, now.AddSeconds(87), "read"), now.AddSeconds(87));
        owl.Ack(scope, Receipt(delayed, new(Guid.NewGuid(), "Tercera lista"), now.AddSeconds(88)), now.AddSeconds(88));
        Check(Focus(owl, now.AddSeconds(89)) == navTopic.TopicId, "late acknowledgement after resume and Agenda cannot take focus");

        var expired = Offer(owl, "Caducada", now.AddSeconds(90));
        try
        {
            owl.Ack(scope, Receipt(expired, new(Guid.NewGuid(), "Caducada"), now.AddMinutes(12)), now.AddMinutes(12));
            throw new Exception("expired proposal was accepted");
        }
        catch (OwlContextConflict conflict) when (conflict.Message == "stale-turn") { assertions++; }
        return assertions;
    }
}
