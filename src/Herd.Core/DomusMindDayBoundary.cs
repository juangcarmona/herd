namespace Herd.Core;

internal static class DomusMindDayBoundary
{
    internal static DateTime Start(DateOnly day, TimeZoneInfo zone)
    {
        var local = day.ToDateTime(TimeOnly.MinValue);
        // Calendar boundaries use the first existing instant, unlike a user's
        // ambiguous event time. A midnight gap must not make the entire day unreadable.
        if (zone.IsInvalidTime(local))
        {
            var invalid = local;
            var limit = local.AddDays(2);
            while (zone.IsInvalidTime(local) && local < limit) local = local.AddMinutes(1);
            if (zone.IsInvalidTime(local)) throw new InvalidDataException("Household day boundary is unavailable.");
            // Resolve the transition precisely, including historical sub-minute boundaries.
            var low = invalid.Ticks;
            var high = local.Ticks;
            while (high - low > 1)
            {
                var middle = low + (high - low) / 2;
                if (zone.IsInvalidTime(new DateTime(middle))) low = middle;
                else high = middle;
            }
            local = new DateTime(high);
        }
        var instant = zone.IsAmbiguousTime(local)
            ? new DateTimeOffset(local, zone.GetAmbiguousTimeOffsets(local).Max()).UtcDateTime
            : TimeZoneInfo.ConvertTimeToUtc(local, zone);
        if (DateOnly.FromDateTime(TimeZoneInfo.ConvertTimeFromUtc(instant, zone)) != day)
            throw new InvalidDataException("Household calendar date is unavailable.");
        return instant;
    }
}
