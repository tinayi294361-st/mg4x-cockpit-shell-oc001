package com.mg4x.lab.cockpitshell.offline.core;

/** Result of the pure-Java pre-launch policy. No Android dependency. */
public enum EntryAvailability {
    READY,
    TARGET_UNVERIFIED,
    TARGET_INVALID,
    NOT_INSTALLED,
    NO_LAUNCH_INTENT,
    LAUNCH_FAILED
}