package com.mg4x.lab.cockpitshell.offline.core;

import java.util.Objects;

/** Pure-Java launch decision. A READY decision means only "may request launch". */
public final class EntryDecision {
    private final boolean launchAllowed;
    private final EntryAvailability availability;
    private final String packageName;
    private final String message;

    public EntryDecision(boolean launchAllowed, EntryAvailability availability,
                         String packageName, String message) {
        this.launchAllowed = launchAllowed;
        this.availability = Objects.requireNonNull(availability, "availability");
        this.packageName = packageName == null ? "" : packageName;
        this.message = Objects.requireNonNull(message, "message");
    }

    public boolean isLaunchAllowed() {
        return launchAllowed;
    }

    public EntryAvailability getAvailability() {
        return availability;
    }

    public String getPackageName() {
        return packageName;
    }

    public String getMessage() {
        return message;
    }
}