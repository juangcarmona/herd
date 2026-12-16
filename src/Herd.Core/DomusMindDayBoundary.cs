namespace Herd.Core;

internal static class DomusMindDayBoundary
{
    internal static DateTime Start(DateOnly day, TimeZoneInfo zone)
    {
        DateTime Instant(DateTime local) => zone.IsAmbiguousTime(local)
            ? new DateTimeOffset(local, zone.GetAmbiguousTimeOffsets(local).Max()).UtcDateTime
            : TimeZoneInfo.ConvertTimeToUtc(local, zone);
        bool BeforeBoundary(DateTime local) => zone.IsInvalidTime(local) ||
            DateOnly.FromDateTime(TimeZoneInfo.ConvertTimeFromUtc(Instant(local), zone)) < day;

        var local = day.ToDateTime(TimeOnly.MinValue);
        // Calendar boundaries use the first existing instant, including when a
        // whole calendar date is skipped. Individual ambiguous event times still fail.
        if (BeforeBoundary(local))
        {
            var low = local.Ticks;
            var limit = local.AddDays(2);
            while (BeforeBoundary(local) && local < limit) local = local.AddMinutes(1);
            if (BeforeBoundary(local)) throw new InvalidDataException("Household day boundary is unavailable.");
            // Resolve historical sub-minute transitions precisely.
            var high = local.Ticks;
            while (high - low > 1)
            {
                var middle = low + (high - low) / 2;
                if (BeforeBoundary(new DateTime(middle))) low = middle;
                else high = middle;
            }
            local = new DateTime(high);
        }
        return Instant(local);
    }
}
