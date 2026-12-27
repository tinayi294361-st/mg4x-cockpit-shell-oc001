package com.mg4x.lab.cockpitshell.offline.core;

import java.time.LocalDateTime;
import java.time.format.DateTimeFormatter;
import java.util.Locale;
import java.util.Objects;

/** Deterministic local time/date formatting and display-only tick scheduling. */
public final class ClockText {
    private static final DateTimeFormatter TIME =
            DateTimeFormatter.ofPattern("HH:mm", Locale.SIMPLIFIED_CHINESE);
    private static final DateTimeFormatter DATE =
            DateTimeFormatter.ofPattern("M月d日 EEEE", Locale.SIMPLIFIED_CHINESE);
    private static final long MINUTE_MS = 60_000L;

    private ClockText() {
    }

    public static String time(LocalDateTime now) {
        return TIME.format(now);
    }

    public static String date(LocalDateTime now) {
        return DATE.format(now);
    }

    /** Milliseconds until the next local minute boundary; used for display refresh. */
    public static long millisUntilNextMinute(LocalDateTime now) {
        Objects.requireNonNull(now, "now");
        long elapsedMs = now.getSecond() * 1_000L + now.getNano() / 1_000_000L;
        return MINUTE_MS - elapsedMs;
    }
}