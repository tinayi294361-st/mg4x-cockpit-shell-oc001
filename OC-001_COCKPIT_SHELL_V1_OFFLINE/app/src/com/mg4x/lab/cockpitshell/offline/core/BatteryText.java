package com.mg4x.lab.cockpitshell.offline.core;

/** Formats only observed battery values; missing or invalid values stay UNKNOWN. */
public final class BatteryText {
    private BatteryText() {
    }

    public static String format(Integer percent, Boolean charging) {
        if (percent == null || percent < 0 || percent > 100) {
            return "电量 -- · 未知";
        }
        final String chargingText;
        if (charging == null) {
            chargingText = "充电状态未知";
        } else if (charging) {
            chargingText = "充电中";
        } else {
            chargingText = "未充电";
        }
        return "电量 " + percent + "% · " + chargingText;
    }
}