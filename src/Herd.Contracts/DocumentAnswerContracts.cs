namespace Herd.Contracts;

public sealed record DocumentAnswersConfig(string ListenAddress, int Port, string CertificateFile,
    string PrivateKeyFile, string TrustCertificateFile, string PolicyFile, bool AllowPrivateNetwork = false,
    bool EnableIntentPlanning = false, bool EnableOwlCoordination = false, bool EnableSynopsis = false);

public sealed record DocumentAnswerAudience(string Kind, Guid Id);
public sealed record DocumentAnswerGrant(string CertificateSha256, Guid HouseholdId, DocumentAnswerAudience Audience,
    string Purpose);
public sealed record DocumentAnswerPolicy(DocumentAnswerGrant[] Grants);

public sealed record DocumentEvidence(string Id, string Text);
public sealed record DocumentAnswerRequest(string Protocol, Guid RequestId, DateTimeOffset IssuedAtUtc,
    DateTimeOffset ExpiresAtUtc, Guid HouseholdId, DocumentAnswerAudience Audience, string Question, string Locale,
    DocumentEvidence[] Evidence);
public sealed record DocumentAnswerQuote(string EvidenceId, string Text);
public sealed record DocumentAnswerResult(string Protocol, Guid RequestId, string Status, DocumentAnswerQuote[] Quotes,
    string Model, string ExecutionId);
