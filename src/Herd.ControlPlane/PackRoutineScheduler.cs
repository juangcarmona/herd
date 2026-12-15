using Herd.Core;

internal sealed class PackRoutineScheduler(PackConversations? pack, ILogger<PackRoutineScheduler> logger) : BackgroundService
{
    protected override async Task ExecuteAsync(CancellationToken stoppingToken)
    {
        if (pack is null) return;
        using var timer = new PeriodicTimer(TimeSpan.FromSeconds(30));
        do
        {
            try { pack.TickRoutines(DateTimeOffset.UtcNow); }
            catch (Exception ex) when (ex is IOException or InvalidOperationException)
            { logger.LogWarning("Routine tick unavailable: {ErrorType}", ex.GetType().Name); }
        } while (await timer.WaitForNextTickAsync(stoppingToken));
    }
}
