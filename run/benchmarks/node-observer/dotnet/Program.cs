using System.Net.Sockets;
using System.Text;

Console.WriteLine("ready"); Console.Out.Flush();
long cycles = 0;
while (true)
{
    var start = System.Diagnostics.Stopwatch.StartNew();
    var load = File.ReadAllText("/proc/loadavg").Split(' ', StringSplitOptions.RemoveEmptyEntries)[0];
    var memory = string.Join(';', File.ReadLines("/proc/meminfo").Take(4));
    using var client = new TcpClient();
    await client.ConnectAsync("127.0.0.1", 18765).WaitAsync(TimeSpan.FromSeconds(2));
    client.ReceiveTimeout = 2000;
    using var stream = client.GetStream();
    stream.ReadTimeout = 2000; stream.WriteTimeout = 2000;
    var request = Encoding.ASCII.GetBytes("GET /api/system/status HTTP/1.1\r\nHost: 127.0.0.1\r\nConnection: close\r\n\r\n");
    await stream.WriteAsync(request);
    using var response = new MemoryStream();
    await stream.CopyToAsync(response).WaitAsync(TimeSpan.FromSeconds(2));
    var text = Encoding.UTF8.GetString(response.ToArray());
    var body = text[(text.IndexOf("\r\n\r\n", StringComparison.Ordinal) + 4)..];
    if (body != "{\"id\":\"fixed\",\"version\":\"1.0\",\"status\":\"UP\"}") throw new InvalidDataException("fixture response");
    Console.WriteLine($"cycle:{++cycles}:{load}:{memory.Length}"); Console.Out.Flush();
    var delay = TimeSpan.FromMilliseconds(100) - start.Elapsed;
    if (delay > TimeSpan.Zero) await Task.Delay(delay);
}
