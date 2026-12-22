namespace Herd.Contracts;

public sealed record FamilySynthesisConfig(string ListenAddress, int Port, string CertificateFile,
    string PrivateKeyFile, string TrustCertificateFile, string PolicyFile);
public sealed record FamilySynthesisPolicy(FamilySynthesisGrant[] Grants);
public sealed record FamilySynthesisGrant(string CertificateSha256, Guid HouseholdId, Guid AudienceId, string[] Operations);

public sealed record FamilyEvidenceRow(string Title, string? Time = null, string? Parent = null, bool? Checked = null);

public sealed record FamilySynthesisRequest(string Protocol, Guid RequestId, DateTimeOffset IssuedAt,
    Guid HouseholdId, Guid AudienceId, string Operation, string Status, string Question, FamilyEvidenceRow[] Rows,
    DateOnly? Date = null, string? TimeZone = null);

public sealed record FamilySynthesisResult(string Protocol, Guid RequestId, string Producer, string Source,
    string Status, string ExecutionId, string Model, string Text);
