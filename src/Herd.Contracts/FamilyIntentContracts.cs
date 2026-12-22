using System.Text.Json.Serialization;

namespace Herd.Contracts;

public sealed record FamilyIntentTurn(Guid TurnId, string Text, DateOnly? HouseholdDay, IReadOnlySet<string> AllowedIntents,
    bool HasCurrentShoppingList = false);

public sealed record FamilyIntentRequest(string Protocol, Guid TurnId, DateTimeOffset IssuedAtUtc, DateTimeOffset ExpiresAtUtc,
    Guid HouseholdId, DocumentAnswerAudience Audience, string Text, string Locale, DateOnly? HouseholdDate, string[] AllowedIntents,
    bool? HasCurrentShoppingList = null)
{
    public const string CurrentProtocol = "herd-family-intent/0.1";
    public const string ShoppingProtocol = "herd-family-intent/0.2";
}

[JsonPolymorphic(TypeDiscriminatorPropertyName = "kind")]
[JsonDerivedType(typeof(FamilyAgendaRead), "agenda.read")]
[JsonDerivedType(typeof(FamilyAgendaOverlap), "agenda.overlap")]
[JsonDerivedType(typeof(FamilyAgendaCreate), "agenda.create")]
[JsonDerivedType(typeof(FamilyShoppingCreate), "shopping.create")]
[JsonDerivedType(typeof(FamilyShoppingAdd), "shopping.add")]
[JsonDerivedType(typeof(FamilyShoppingPurchase), "shopping.purchase")]
[JsonDerivedType(typeof(FamilyShoppingCatalog), "shopping.catalog")]
[JsonDerivedType(typeof(FamilyShoppingItems), "shopping.items")]
[JsonDerivedType(typeof(FamilyShoppingPending), "shopping.pending")]
[JsonDerivedType(typeof(FamilyPropertyList), "property.list")]
[JsonDerivedType(typeof(FamilySensorTemperature), "sensor.temperature")]
[JsonDerivedType(typeof(FamilyDocumentMeal), "documents.meal")]
public abstract record FamilyIntentProposal;

public sealed record FamilyAgendaRead(FamilyAgendaReadArguments Arguments) : FamilyIntentProposal;
public sealed record FamilyAgendaOverlap(FamilyDateArguments Arguments) : FamilyIntentProposal;
public sealed record FamilyAgendaCreate(FamilyAgendaCreateArguments Arguments) : FamilyIntentProposal;
public sealed record FamilyShoppingCreate(FamilyShoppingCreateArguments Arguments) : FamilyIntentProposal;
public sealed record FamilyShoppingAdd(FamilyShoppingAddArguments Arguments) : FamilyIntentProposal;
public sealed record FamilyShoppingPurchase(FamilyShoppingPurchaseArguments Arguments) : FamilyIntentProposal;
public sealed record FamilyShoppingCatalog(FamilyNoArguments Arguments) : FamilyIntentProposal;
public sealed record FamilyShoppingItems(FamilyShoppingItemsArguments Arguments) : FamilyIntentProposal;
public sealed record FamilyShoppingPending(FamilyShoppingPendingArguments Arguments) : FamilyIntentProposal;
public sealed record FamilyPropertyList(FamilyNoArguments Arguments) : FamilyIntentProposal;
public sealed record FamilySensorTemperature(FamilySensorArguments Arguments) : FamilyIntentProposal;
public sealed record FamilyDocumentMeal(FamilyDateArguments Arguments) : FamilyIntentProposal;

public sealed record FamilyAgendaReadArguments(DateOnly Date, string Scope, bool ByMember);
public sealed record FamilyDateArguments(DateOnly Date);
public sealed record FamilyAgendaCreateArguments(string Title, DateOnly Date, string Time);
public sealed record FamilyShoppingCreateArguments(string Name);
public sealed record FamilyShoppingAddArguments(string? ListName, FamilyShoppingAddItem[] Items);
public sealed record FamilyShoppingAddItem(string Name, string? Quantity, string? Note);
public sealed record FamilyShoppingPurchaseArguments(string? ListName, FamilyShoppingProduct[] Items, bool Purchased);
public sealed record FamilyShoppingProduct(string Name);
public sealed record FamilyShoppingItemsArguments(string ListName);
public sealed record FamilyShoppingPendingArguments(string? ListName);
public sealed record FamilySensorArguments(string Site, string Room);
public sealed record FamilyNoArguments;

public sealed record FamilyIntentClarification(string Reason, [property: JsonIgnore] string Prompt, string[]? Choices = null);
public sealed record FamilyIntentResult(Guid TurnId, string Status, FamilyIntentProposal? Proposal = null,
    FamilyIntentClarification? Clarification = null, string? Code = null)
{
    public string Protocol { get; init; } = FamilyIntentRequest.CurrentProtocol;
}
