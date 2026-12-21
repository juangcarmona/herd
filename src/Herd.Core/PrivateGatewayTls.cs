using System.Net;
using System.Runtime.InteropServices;
using System.Security.Cryptography;
using System.Security.Cryptography.X509Certificates;

namespace Herd.Core;

internal static class PrivateGatewayTls
{
    [DllImport("libc", SetLastError = true)] private static extern int statx(int directory, string path, int flags, uint mask, [Out] byte[] metadata);
    [DllImport("libc")] private static extern uint geteuid();
    private const uint StatxUidMode = 0x8 | 0x2;
    private const int AtSymlinkNoFollow = 0x100;
    private const ushort FileTypeMask = 0xf000, RegularFile = 0x8000, DirectoryFile = 0x4000, SymlinkFile = 0xa000;
    private const ushort StickyBit = 0x0200;

    internal static X509Certificate2 LoadCertificate(string path) =>
        X509Certificate2.CreateFromPem(File.ReadAllText(path));

    internal static bool ChainValid(X509Certificate2 certificate, X509Certificate2 root, string requiredEku)
    {
        var now = DateTime.UtcNow;
        if (now < certificate.NotBefore.ToUniversalTime() || now > certificate.NotAfter.ToUniversalTime()) return false;
        var eku = certificate.Extensions.OfType<X509EnhancedKeyUsageExtension>().SingleOrDefault();
        if (eku is null || !eku.EnhancedKeyUsages.Cast<Oid>().Any(x => x.Value == requiredEku) ||
            certificate.Extensions.OfType<X509BasicConstraintsExtension>().SingleOrDefault()?.CertificateAuthority != false) return false;
        using var chain = new X509Chain();
        chain.ChainPolicy.TrustMode = X509ChainTrustMode.CustomRootTrust;
        chain.ChainPolicy.CustomTrustStore.Add(root);
        chain.ChainPolicy.RevocationMode = X509RevocationMode.NoCheck;
        chain.ChainPolicy.DisableCertificateDownloads = true;
        chain.ChainPolicy.VerificationFlags = X509VerificationFlags.NoFlag;
        return chain.Build(certificate);
    }

    internal static string Fingerprint(X509Certificate2 certificate) => Convert.ToHexString(SHA256.HashData(certificate.RawData)).ToLowerInvariant();
    internal static bool Absolute(string path) => !string.IsNullOrWhiteSpace(path) && Path.IsPathFullyQualified(path);
    internal static bool PrivateAddress(IPAddress address)
    {
        if (IPAddress.IsLoopback(address)) return true;
        var bytes = address.GetAddressBytes();
        if (address.AddressFamily == System.Net.Sockets.AddressFamily.InterNetwork)
            return bytes[0] == 10 || bytes[0] == 172 && bytes[1] is >= 16 and <= 31 || bytes[0] == 192 && bytes[1] == 168;
        return address.AddressFamily == System.Net.Sockets.AddressFamily.InterNetworkV6 && address.IsIPv6UniqueLocal;
    }

    internal static void EnsureOwnerOnly(string path)
    {
        if (!OperatingSystem.IsLinux() || !Absolute(path)) throw new InvalidDataException("Protected gateway file unavailable.");
        var full = Path.GetFullPath(path);
        var parts = full.Split(Path.DirectorySeparatorChar, StringSplitOptions.RemoveEmptyEntries);
        var current = Path.DirectorySeparatorChar.ToString();
        foreach (var part in parts.Take(parts.Length - 1))
        {
            current = Path.Combine(current, part);
            var directory = ReadMetadata(current);
            uint directoryUid = BitConverter.ToUInt32(directory, 20);
            ushort directoryMode = BitConverter.ToUInt16(directory, 28);
            if ((directoryMode & FileTypeMask) != DirectoryFile || directoryUid != 0 && directoryUid != geteuid())
                throw new InvalidDataException("Gateway parent directories must be trusted service or root directories.");
            bool stickyWorldWritableRoot = directoryUid == 0 && (directoryMode & StickyBit) != 0;
            if ((directoryMode & 0x12) != 0 && !stickyWorldWritableRoot)
                throw new InvalidDataException($"Gateway parent directory is writable by group or other: {current} ({directoryMode:x4}, uid {directoryUid}).");
        }
        var mode = ReadMetadata(full);
        uint uid = BitConverter.ToUInt32(mode, 20);
        ushort permissions = BitConverter.ToUInt16(mode, 28);
        if ((permissions & FileTypeMask) == SymlinkFile || (permissions & FileTypeMask) != RegularFile ||
            uid != geteuid() || (permissions & 0x3f) != 0)
            throw new InvalidDataException("Gateway files must be owned by the service user and inaccessible to group/other.");
    }

    private static byte[] ReadMetadata(string path)
    {
        var metadata = new byte[256];
        if (statx(-100, path, AtSymlinkNoFollow, StatxUidMode, metadata) != 0)
            throw new InvalidDataException("Protected gateway file metadata unavailable.");
        return metadata;
    }
}
