package com.mg4x.lab.cockpitshell.offline.core;

import java.util.Objects;

/**
 * Compile-time target configuration. In the offline prototype both target
 * packages are empty (DEVICE_UNVERIFIED), so no external app can be launched.
 */
public final class TargetConfig {
    private final String label;
    private final String packageName;

    private TargetConfig(String label, String packageName) {
        this.label = Objects.requireNonNull(label, "label");
        this.packageName = packageName == null ? "" : packageName.trim();
    }

    public static TargetConfig unverified(String label) {
        return new TargetConfig(label, "");
    }

    public static TargetConfig withVerifiedPackage(String label, String packageName) {
        return new TargetConfig(label, packageName);
    }

    public String getLabel() {
        return label;
    }

    public String getPackageName() {
        return packageName;
    }

    public boolean isConfigured() {
        return !packageName.isEmpty();
    }
}