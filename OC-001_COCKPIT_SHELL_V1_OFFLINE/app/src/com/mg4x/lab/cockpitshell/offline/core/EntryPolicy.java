package com.mg4x.lab.cockpitshell.offline.core;

import java.util.regex.Pattern;

/**
 * Fails closed when no verified target package is configured or when the
 * configured package name is malformed.
 */
public final class EntryPolicy {
    private static final Pattern PACKAGE_NAME =
            Pattern.compile("^[A-Za-z][A-Za-z0-9_]*(\\.[A-Za-z0-9_]+)+$");

    private EntryPolicy() {
    }

    public static EntryDecision evaluate(TargetConfig config) {
        if (config == null || !config.isConfigured()) {
            return new EntryDecision(false, EntryAvailability.TARGET_UNVERIFIED, "",
                    "目标应用待实车确认，不会发起跳转");
        }
        String packageName = config.getPackageName();
        if (!PACKAGE_NAME.matcher(packageName).matches()) {
            return new EntryDecision(false, EntryAvailability.TARGET_INVALID, "",
                    "目标应用配置无效，已拒绝跳转");
        }
        return new EntryDecision(true, EntryAvailability.READY, packageName,
                "已发送启动请求（不等于目标应用已打开）");
    }

    public static EntryDecision noLaunchIntent(TargetConfig config) {
        return new EntryDecision(false, EntryAvailability.NO_LAUNCH_INTENT, "",
                "目标应用没有可用的启动入口");
    }

    public static EntryDecision launchFailed() {
        return new EntryDecision(false, EntryAvailability.LAUNCH_FAILED, "",
                "启动失败，保持原状态");
    }
}