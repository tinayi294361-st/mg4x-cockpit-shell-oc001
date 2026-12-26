package com.mg4x.lab.cockpitshell.offline.core;

import java.time.LocalDateTime;
import java.time.format.DateTimeFormatter;
import java.util.Locale;

/** Deterministic local time/date formatting for display only. */
public final class ClockText {
    private static final DateTimeFormatter TIME =
            DateTimeFormatter.ofPattern("HH:mm", Locale.SIMPLIFIED_CHINESE);
    private static final DateTimeFormatter DATE =
            DateTimeFormatter.ofPattern("M月d日 EEEE", Locale.SIMPLIFIED_CHINESE);

    private ClockText() {
    }

    public static String time(LocalDateTime now) {
        return TIME.format(now);
    }

    public static String date(LocalDateTime now) {
        return DATE.format(now);
    }
}