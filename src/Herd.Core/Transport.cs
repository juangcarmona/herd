using System.Net.Sockets;
using System.Runtime.InteropServices;
using Microsoft.Win32.SafeHandles;

namespace Herd.Core;

public static class LocalTransport
{
    public static HttpClient Client(string socketPath)
    {
        var inherited = Environment.GetEnvironmentVariable("HERD_SOCKET_FD");
        int claimed = 0;
        var handler = new SocketsHttpHandler { UseProxy = false, ConnectCallback = async (_, ct) =>
        {
            if (inherited is not null)
            {
                if (Interlocked.Exchange(ref claimed, 1) != 0) throw new IOException("Isolated gateway connection closed; restart the bounded run.");
                return new NetworkStream(new Socket(new SafeSocketHandle((IntPtr)int.Parse(inherited), true)), true);
            }
            var socket = new Socket(AddressFamily.Unix, SocketType.Stream, ProtocolType.Unspecified);
            try { await socket.ConnectAsync(new UnixDomainSocketEndPoint(socketPath), ct); return new NetworkStream(socket, true); }
            catch { socket.Dispose(); throw; }
        }};
        return new HttpClient(handler) { BaseAddress = new Uri("http://herd.local"), Timeout = TimeSpan.FromMinutes(6) };
    }
}

public static class KernelIdentity
{
    [StructLayout(LayoutKind.Sequential)] private struct Credentials { public int Pid; public uint Uid; public uint Gid; }
    [DllImport("libc", SetLastError = true)] private static extern int getsockopt(int fd, int level, int name, out Credentials value, ref uint length);
    public static uint PeerUid(Socket socket)
    {
        uint length = 12;
        if (!OperatingSystem.IsLinux() || getsockopt(socket.Handle.ToInt32(), 1, 17, out var credentials, ref length) != 0 || length != 12)
            throw new UnauthorizedAccessException("Kernel credentials unavailable.");
        return credentials.Uid;
    }
}
