using System.Text.RegularExpressions;
using Herd.Contracts;

namespace Herd.Core;

public static partial class FamilyIntentPlanner
{
    private const int MaxShoppingItems = 5;
    private const int QuantityBytes = 64;
    private const int NoteBytes = 160;
    private const string ProductWord = @"[\p{L}\p{M}\p{N}]+";

    [GeneratedRegex(ProductWord, RegexOptions.CultureInvariant)]
    private static partial Regex ProductWords();

    [GeneratedRegex(@"[,;]|\s(?:y|e|o|u)\s", RegexOptions.IgnoreCase | RegexOptions.CultureInvariant)]
    private static partial Regex ProductSeparators();

    private const string ShoppingInstructions = """
        Shopping: use the explicit list name, correcting obvious typos. Omit listName or use null
        when the request uses the current list. With neither an explicit list nor a current list,
        use clarify {reason:"missing_list"}. With no named products use clarify {reason:"missing_items"}.
        Multiple products on one list are one operation. Different lists or operations need clarification.
        Correct obvious product typos. Do not copy articles, list names or verbs into product names.
        A quantity is the complete, literal quantity phrase, e.g. "2 litros" in "2 litros de leche".
        Do not set purchased for a question, a negation, a future purchase or an undo request.
        """;

    private static FamilyIntentResult AddShopping(FamilyIntentTurn turn, FamilyShoppingAddArguments args)
    {
        if (args.Items is not { Length: >= 1 and <= MaxShoppingItems } ||
            args.Items.Any(item => item is null || !ValidShoppingName(item.Name) || !MentionsShoppingName(turn.Text, item.Name) ||
                item.Quantity is { } quantity && !StatedQuantity(turn.Text, item.Name, quantity) ||
                item.Note is { } note && (!ValidText(note, NoteBytes) || note.Contains("://", StringComparison.Ordinal) ||
                    !Literal(turn.Text, note))))
            return InvalidReply(turn);
        if (!DistinctNames(args.Items.Select(item => item.Name))) return InvalidReply(turn);
        if (args.Items.Any(item => IsUnquotedEnumeration(turn.Text, item.Name))) return Clarify(turn, "ambiguous_request");

        return WithShoppingList(turn, args.ListName, listName => new FamilyShoppingAdd(new(listName,
            args.Items.Select(item => new FamilyShoppingAddItem(item.Name.Trim(), item.Quantity, item.Note)).ToArray())));
    }

    private static FamilyIntentResult PurchaseShopping(FamilyIntentTurn turn, FamilyShoppingPurchaseArguments args)
    {
        if (!args.Purchased || args.Items is not { Length: >= 1 and <= MaxShoppingItems } ||
            args.Items.Any(item => item is null || !ValidShoppingName(item.Name) || !MentionsShoppingName(turn.Text, item.Name)) ||
            !DistinctNames(args.Items.Select(item => item.Name))) return InvalidReply(turn);
        if (args.Items.Any(item => IsUnquotedEnumeration(turn.Text, item.Name))) return Clarify(turn, "ambiguous_request");

        return WithShoppingList(turn, args.ListName, listName => new FamilyShoppingPurchase(new(listName,
            args.Items.Select(item => new FamilyShoppingProduct(item.Name.Trim())).ToArray(), true)));
    }

    private static FamilyIntentResult WithShoppingList(FamilyIntentTurn turn, string? listName,
        Func<string?, FamilyIntentProposal> proposal)
    {
        if (listName is null && !turn.HasCurrentShoppingList) return Clarify(turn, "missing_list");
        if (listName is not null && (!ValidShoppingName(listName) || !MentionsShoppingName(turn.Text, listName)))
            return InvalidReply(turn);
        return Proposed(turn, proposal(listName?.Trim()));
    }

    private static bool ValidShoppingName(string? name) => ValidName(name) && !Guid.TryParse(name, out _) &&
        !name!.Any(character => character is '\u2028' or '\u2029');

    private static bool IsUnquotedEnumeration(string text, string name) => ProductSeparators().IsMatch(name) &&
        !text.Contains($"«{name.Trim()}»", StringComparison.OrdinalIgnoreCase) &&
        !text.Contains($"\"{name.Trim()}\"", StringComparison.OrdinalIgnoreCase);

    private static bool DistinctNames(IEnumerable<string> names)
    {
        var seen = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
        return names.All(name => seen.Add(name.Trim().Normalize()));
    }

    private static bool MentionsShoppingName(string text, string name)
    {
        if (Literal(text, name.Trim())) return true;
        var expected = ProductWords().Matches(name).Select(word => word.Value).ToArray();
        if (expected.Length == 0) return false;
        var stated = ProductWords().Matches(text).Select(word => word.Value).ToArray();
        int matches = 0;
        for (int index = 0; index + expected.Length <= stated.Length; index++)
        {
            if (MatchesCorrectedProduct(expected, stated.AsSpan(index, expected.Length)) && ++matches > 1)
                return false;
        }
        return matches == 1;
    }

    private static bool StatedQuantity(string text, string name, string quantity)
    {
        if (!ValidText(quantity, QuantityBytes) || quantity != quantity.Trim()) return false;
        var literalQuantity = Regex.Escape(quantity);
        var product = Regex.Escape(name.Trim());
        const string leftBoundary = @"(?<![\p{L}\p{M}\p{N}.,/])";
        const string rightBoundary = @"(?![\p{L}\p{M}\p{N}]|[.,/]\d)";
        const RegexOptions options = RegexOptions.IgnoreCase | RegexOptions.CultureInvariant;
        var exact = $@"{leftBoundary}(?:{literalQuantity}\s+(?:de\s+)?{product}|{product}\s*[:=]\s*{literalQuantity}){rightBoundary}";
        if (Regex.IsMatch(text, exact, options)) return true;
        // An explicitly spelled product must keep its own quantity. Only missing spellings can use the typo fallback.
        if (Literal(text, name.Trim())) return false;
        var words = ProductWords().Matches(name).Select(word => word.Value).ToArray();
        if (words.Length == 0) return false;
        var phrase = string.Join(@"[\s'’-]+", Enumerable.Repeat(ProductWord, words.Length));
        var adjacent = $@"{leftBoundary}(?:{literalQuantity}\s+(?:de\s+)?(?<item>{phrase})|(?<item>{phrase})\s*[:=]\s*{literalQuantity}){rightBoundary}";
        var candidates = Regex.Matches(text, adjacent, options)
            .Select(match => ProductWords().Matches(match.Groups["item"].Value).Select(word => word.Value).ToArray());
        return candidates.Count(candidate => MatchesCorrectedProduct(words, candidate)) == 1;
    }

    private static bool MatchesCorrectedProduct(string[] expected, ReadOnlySpan<string> stated)
    {
        int corrections = 0;
        for (int index = 0; index < expected.Length; index++)
        {
            var correct = expected[index].ToUpperInvariant();
            var original = stated[index].ToUpperInvariant();
            if (correct == original) continue;
            if (++corrections > 1 || Math.Min(correct.Length, original.Length) < 4 || !OneShoppingTypo(correct, original))
                return false;
        }
        return true;
    }

    private static bool OneShoppingTypo(string first, string second)
    {
        if (Math.Abs(first.Length - second.Length) > 1) return false;
        if (first.Length < second.Length) (first, second) = (second, first);
        int index = 0;
        while (index < second.Length && first[index] == second[index]) index++;
        if (first.Length > second.Length) return first.AsSpan(index + 1).SequenceEqual(second.AsSpan(index));
        if (first.AsSpan(index + 1).SequenceEqual(second.AsSpan(index + 1))) return true;
        return index + 1 < first.Length && first[index] == second[index + 1] && first[index + 1] == second[index] &&
            first.AsSpan(index + 2).SequenceEqual(second.AsSpan(index + 2));
    }
}
