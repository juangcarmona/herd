using System.Collections.Concurrent;

namespace Herd.Core;

// Enrollment, renewal and revocation share one gateway-side boundary for each fixed credential path.
public static class HomeAssistantCredentialAccess
{
    private static readonly ConcurrentDictionary<string, SemaphoreSlim> Locks = new(StringComparer.Ordinal);
    public static async Task<IDisposable> Lock(string path, CancellationToken ct)
    {
        var semaphore = Locks.GetOrAdd(path, _ => new SemaphoreSlim(1));
        await semaphore.WaitAsync(ct); return new Lease(semaphore);
    }
    private sealed class Lease(SemaphoreSlim semaphore) : IDisposable
    {
        private SemaphoreSlim? current = semaphore;
        public void Dispose() => Interlocked.Exchange(ref current, null)?.Release();
    }
}
