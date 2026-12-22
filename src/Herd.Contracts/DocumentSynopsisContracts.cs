namespace Herd.Contracts;

public sealed record DocumentSynopsisRequest(string Protocol, Guid RequestId, DateTimeOffset IssuedAtUtc,
    DateTimeOffset ExpiresAtUtc, Guid HouseholdId, Guid DocumentId, Guid FileId, string? Text, string[] PngPages);
public sealed record DocumentSynopsisResult(string Protocol, Guid RequestId, Guid DocumentId, Guid FileId,
    string Status, string? Text, string Model, string Profile, string ExecutionId);
