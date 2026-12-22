using Herd.Contracts;

namespace Herd.Core;

public sealed class OwlContextConflict(string code) : Exception(code);
public sealed class OwlContextStore(StateStore store)
{
    public const string FileName = "owl-family-context-v1.json";
    private const int ActorLimit = 128;
    private const int TopicLimit = 20;
    private const int PendingLimit = 24;
    private const int ReceiptLimit = 64;
    private readonly object gate = new();
    private Document state = Load(store);
    private sealed record Document(int Version, Dictionary<string, Actor> Actors);
    private sealed record Actor(DateTimeOffset Expires, long Order, long FocusOrder, Guid? Focus,
        OwlTopic[] Topics, Dictionary<Guid, TopicVersion> Versions, Guid[] Unavailable, Pending[] Pending,
        Receipt[] Receipts, Dictionary<Guid, DateTimeOffset> Requests);
    private sealed record TopicVersion(long Order, DateTimeOffset Expires);
    private sealed record Pending(Guid Id, long Order, DateTimeOffset Expires, string State, Guid? ResourceId,
        string? InputHash, Guid[]? Choices, string? ResourceNameHash = null);
    private sealed record Receipt(Guid Id, Guid Turn, string Outcome, OwlResource? Resource, OwlAckResult Result);
    public sealed record TurnContext(long Order, OwlTopic[] Topics, Guid[] Unavailable, Guid? Focus, Guid? Reply, bool UnknownReply, Guid? Selection);

    private static Document Load(StateStore store)
    {
        var document = store.Read(FileName, new Document(1, []));
        if (document.Version != 1 || document.Actors is null || document.Actors.Count > ActorLimit ||
            document.Actors.Any(entry => entry.Key.Length != 64 || !entry.Key.All(char.IsAsciiHexDigit) || !ValidActor(entry.Value)))
            throw new InvalidDataException("Invalid Owl context document.");
        var current = document with { Actors = document.Actors.Where(entry => entry.Value.Expires > DateTimeOffset.UtcNow).ToDictionary() };
        // An opted-in empty context is a real, owner-only snapshot from first startup.
        store.Write(FileName, current);
        return current;
    }

    private static bool ValidActor(Actor? actor) => actor is
        {
            Order: >= 0, FocusOrder: >= 0, Topics: { Length: <= TopicLimit }, Versions: { Count: <= TopicLimit },
            Unavailable: { Length: <= TopicLimit }, Pending: { Length: <= PendingLimit }, Receipts: { Length: <= ReceiptLimit },
            Requests: { Count: <= 128 },
        } && actor.FocusOrder <= actor.Order && actor.Topics.Length == actor.Versions.Count &&
        actor.Topics.All(topic => topic is not null && topic.TopicId != Guid.Empty && topic.ResourceId != Guid.Empty &&
            !string.IsNullOrWhiteSpace(topic.Name) && topic.Name.Length <= 200 &&
            actor.Versions.TryGetValue(topic.TopicId, out var version) && version is not null && version.Order <= actor.Order) &&
        actor.Topics.Select(topic => topic.TopicId).Distinct().Count() == actor.Topics.Length &&
        actor.Topics.Select(topic => topic.ResourceId).Distinct().Count() == actor.Topics.Length &&
        (actor.Focus is null || actor.Versions.ContainsKey(actor.Focus.Value)) && actor.Unavailable.All(actor.Versions.ContainsKey) &&
        actor.Pending.All(pending => pending is not null && pending.Id != Guid.Empty && pending.Order <= actor.Order &&
            pending.Expires != default && pending.State is "planning" or "choice" or "resume" or "shopping-write" or
                "shopping-read" or "agenda-write" or "agenda-read") &&
        actor.Pending.Select(pending => pending.Id).Distinct().Count() == actor.Pending.Length &&
        actor.Receipts.All(receipt => receipt is not null && receipt.Id != Guid.Empty && receipt.Turn != Guid.Empty && receipt.Result is not null) &&
        actor.Receipts.Select(receipt => receipt.Id).Distinct().Count() == actor.Receipts.Length;

    private Actor Current(string scope, DateTimeOffset now)
    {
        if (state.Actors.TryGetValue(scope, out var saved) && saved.Expires > now)
        {
            var topics = saved.Topics.Where(topic => saved.Versions[topic.TopicId].Expires > now).ToArray();
            var alive = topics.Select(topic => topic.TopicId).ToHashSet();
            return saved with
            {
                Topics = topics,
                Versions = saved.Versions.Where(entry => alive.Contains(entry.Key)).ToDictionary(),
                Unavailable = saved.Unavailable.Where(alive.Contains).ToArray(),
                Focus = saved.Focus is { } focus && alive.Contains(focus) ? focus : null,
                Pending = saved.Pending.Where(entry => entry.Expires > now).ToArray(),
                Requests = saved.Requests.Where(entry => entry.Value > now).ToDictionary(),
            };
        }
        return new(now.AddDays(30), 0, 0, null, [], [], [], [], [], []);
    }

    private void Save(string scope, Actor actor, DateTimeOffset now)
    {
        var actors = state.Actors.Where(entry => entry.Value.Expires > now).ToDictionary();
        if (!actors.ContainsKey(scope) && actors.Count >= ActorLimit) throw new OwlContextConflict("context-capacity");
        actors[scope] = actor with { Expires = now.AddDays(30) };
        var next = new Document(1, actors);
        store.Write(FileName, next);
        state = next;
    }

    private static Actor Reserve(Actor actor, Guid id, DateTimeOffset now)
    {
        if (actor.Requests.ContainsKey(id)) throw new OwlContextConflict("replay");
        if (actor.Requests.Count >= 128) throw new OwlContextConflict("context-busy");
        return actor with { Requests = new(actor.Requests) { [id] = now.AddSeconds(65) } };
    }

    public TurnContext Begin(string scope, OwlTurn turn, DateTimeOffset now)
    {
        lock (gate)
        {
            var actor = Reserve(Current(scope, now), turn.RequestId, now);
            if (actor.Pending.Length >= PendingLimit) throw new OwlContextConflict("context-busy");
            Guid? reply = null;
            if (turn.ReplyToReceiptId is { } replyId)
            {
                reply = actor.Receipts.SingleOrDefault(receipt => receipt.Id == replyId)?.Result.Target?.TopicId;
                if (!actor.Topics.Any(topic => topic.TopicId == reply)) reply = null;
            }

            var pending = actor.Pending;
            if (turn.Choice is { } choice)
            {
                var offered = pending.SingleOrDefault(item => item.Id == choice.TurnId);
                if (offered?.Choices?.Contains(choice.TopicId) != true ||
                    offered.InputHash != StateStore.Digest(turn.Text) ||
                    !actor.Topics.Any(topic => topic.TopicId == choice.TopicId))
                    throw new OwlContextConflict("stale-choice");
                pending = pending.Where(item => item.Id != choice.TurnId).ToArray();
            }

            var order = actor.Order + 1;
            var reservation = new Pending(turn.RequestId, order, turn.ExpiresAtUtc, "planning", null, null, null);
            Save(scope, actor with { Order = order, Pending = [.. pending, reservation] }, now);
            return new(order, actor.Topics, actor.Unavailable, actor.Focus, reply, turn.ReplyToReceiptId is not null && reply is null, turn.Choice?.TopicId);
        }
    }

    public void Finish(string scope, OwlTurn turn, long order, OwlTurnResult result, DateTimeOffset now)
    {
        lock (gate)
        {
            var actor = Current(scope, now);
            var active = actor.Pending.SingleOrDefault(item => item.Id == turn.RequestId && item.Order == order && item.State == "planning");
            if (active is null) throw new OwlContextConflict("stale-turn");
            var pending = actor.Pending.Where(item => item.Id != turn.RequestId).ToArray();
            if (result.Choices is { Length: > 0 } choices)
                pending = [.. pending, new(turn.RequestId, order, now.AddMinutes(10), "choice", null,
                    StateStore.Digest(turn.Text), choices.Select(item => item.TopicId).ToArray())];
            else if (result.Status is "proposed" or "resumed")
            {
                var kind = result.Proposal switch
                {
                    FamilyShoppingCreate or FamilyShoppingAdd or FamilyShoppingPurchase => "shopping-write",
                    FamilyShoppingPending => "shopping-read",
                    FamilyAgendaRead => "agenda-read",
                    FamilyAgendaCreate => "agenda-write",
                    _ => "resume",
                };
                var name = result.Proposal switch
                {
                    FamilyShoppingAdd add => add.Arguments.ListName,
                    FamilyShoppingPurchase purchase => purchase.Arguments.ListName,
                    FamilyShoppingPending list => list.Arguments.ListName,
                    _ => result.LookupListName,
                };
                var nameHash = name is null ? null : StateStore.Digest(name.ToUpperInvariant());
                pending = [.. pending, new(turn.RequestId, order, now.AddMinutes(10), kind,
                    result.Target?.ResourceId, null, null, nameHash)];
            }
            Save(scope, actor with { Pending = pending }, now);
        }
    }

    public OwlAckResult Ack(string scope, OwlAck ack, DateTimeOffset now)
    {
        lock (gate)
        {
            var actor = Current(scope, now);
            if (actor.Receipts.SingleOrDefault(item => item.Id == ack.ReceiptId) is { } prior)
            {
                if (prior.Turn != ack.TurnId || prior.Outcome != ack.Outcome || prior.Resource != ack.Resource)
                    throw new OwlContextConflict("receipt-conflict");
                return prior.Result;
            }
            actor = Reserve(actor, ack.RequestId, now);
            var turn = actor.Pending.SingleOrDefault(item => item.Id == ack.TurnId && item.State is not ("choice" or "planning"))
                ?? throw new OwlContextConflict("stale-turn");
            bool shopping = turn.State is "shopping-write" or "shopping-read" or "resume";
            bool success = ack.Outcome is "applied" or "read";
            if ((ack.Outcome == "applied" && turn.State is not ("shopping-write" or "agenda-write")) ||
                (ack.Outcome == "read" && turn.State is not ("shopping-read" or "agenda-read" or "resume")) ||
                (success && shopping) != (ack.Resource is not null) ||
                (ack.Resource is { } claimed && turn.ResourceId is { } expected && claimed.Id != expected) ||
                (ack.Resource is { } named && turn.ResourceNameHash is { } nameHash &&
                    StateStore.Digest(named.Name.ToUpperInvariant()) != nameHash) ||
                (ack.Outcome == "target_unavailable" && turn.ResourceId is null && turn.ResourceNameHash is null))
                throw new OwlContextConflict("receipt-conflict");

            OwlTopic? topic = null;
            if (ack.Resource is { } resource)
            {
                var known = actor.Topics.SingleOrDefault(item => item.ResourceId == resource.Id);
                if (known is null && actor.Topics.Length >= TopicLimit) throw new OwlContextConflict("topic-capacity");
                topic = known ?? new(Guid.NewGuid(), resource.Id, resource.Name);
                if (known is null || actor.Versions[topic.TopicId].Order < turn.Order)
                {
                    topic = topic with { Name = resource.Name };
                    actor = actor with
                    {
                        Topics = [.. actor.Topics.Where(item => item.TopicId != topic.TopicId), topic],
                        Versions = new(actor.Versions) { [topic.TopicId] = new(turn.Order, now.AddDays(30)) },
                        Unavailable = actor.Unavailable.Where(id => id != topic.TopicId).ToArray(),
                    };
                    if (turn.Order > actor.FocusOrder)
                        actor = actor with { FocusOrder = turn.Order, Focus = topic.TopicId };
                }
            }
            if (ack.Outcome == "target_unavailable" &&
                actor.Topics.SingleOrDefault(item => item.ResourceId == turn.ResourceId) is { } unavailable &&
                actor.Versions[unavailable.TopicId].Order < turn.Order)
                actor = actor with
                {
                    Versions = new(actor.Versions) { [unavailable.TopicId] = actor.Versions[unavailable.TopicId] with { Order = turn.Order } },
                    Unavailable = actor.Unavailable.Append(unavailable.TopicId).Distinct().ToArray(),
                };

            var result = new OwlAckResult(ack.ReceiptId, "recorded", topic);
            var receipts = actor.Receipts.Append(new(ack.ReceiptId, ack.TurnId, ack.Outcome, ack.Resource, result)).TakeLast(ReceiptLimit).ToArray();
            Save(scope, actor with { Pending = actor.Pending.Where(item => item.Id != ack.TurnId).ToArray(), Receipts = receipts }, now);
            return result;
        }
    }

    public void Apply(string scope, OwlContextCommand command, DateTimeOffset now)
    {
        lock (gate)
        {
            var actor = Reserve(Current(scope, now), command.RequestId, now);
            var cleared = actor with { Focus = null, FocusOrder = actor.Order, Pending = [] };
            if (command.Action == "reset") cleared = cleared with { Topics = [], Versions = [], Receipts = [], Unavailable = [] };
            Save(scope, cleared, now);
        }
    }
}
