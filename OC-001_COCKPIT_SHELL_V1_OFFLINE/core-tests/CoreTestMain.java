import com.mg4x.lab.cockpitshell.offline.core.BatteryText;
import com.mg4x.lab.cockpitshell.offline.core.ClockText;
import com.mg4x.lab.cockpitshell.offline.core.EntryAvailability;
import com.mg4x.lab.cockpitshell.offline.core.EntryDecision;
import com.mg4x.lab.cockpitshell.offline.core.EntryPolicy;
import com.mg4x.lab.cockpitshell.offline.core.TargetConfig;

import java.time.LocalDateTime;

/** Dependency-free JVM test harness for the pure-Java policy layer. */
public final class CoreTestMain {
    private static int total;
    private static int failed;

    public static void main(String[] args) {
        testUnverifiedTargetsFailClosed();
        testInvalidPackagesFailClosed();
        testValidPackagesOnlyReturnLaunchRequest();
        testExplicitFailureDecisions();
        testSelfTargetRejected();
        testBatteryHonesty();
        testClockFormatting();
        testNextMinuteScheduling();
        System.out.println("CORE_TESTS_TOTAL=" + total);
        System.out.println("CORE_TESTS_PASSED=" + (total - failed));
        System.out.println("CORE_TESTS_FAILED=" + failed);
        if (failed > 0) {
            System.exit(1);
        }
    }

    private static void testUnverifiedTargetsFailClosed() {
        EntryDecision nullDecision = EntryPolicy.evaluate(null);
        check("null target denied", !nullDecision.isLaunchAllowed());
        check("null target reason", nullDecision.getAvailability() == EntryAvailability.TARGET_UNVERIFIED);

        TargetConfig empty = TargetConfig.unverified("地图");
        check("unverified package empty", !empty.isConfigured() && empty.getPackageName().isEmpty());
        EntryDecision emptyDecision = EntryPolicy.evaluate(empty);
        check("empty target denied", !emptyDecision.isLaunchAllowed());
        check("empty target reason", emptyDecision.getAvailability() == EntryAvailability.TARGET_UNVERIFIED);
        check("empty target no package", emptyDecision.getPackageName().isEmpty());

        TargetConfig whitespace = TargetConfig.withVerifiedPackage("音乐", "   ");
        check("whitespace normalized empty", !whitespace.isConfigured());
        check("whitespace denied", !EntryPolicy.evaluate(whitespace).isLaunchAllowed());

        TargetConfig trimmed = TargetConfig.withVerifiedPackage("地图", "  com.example.maps  ");
        check("package trimmed", "com.example.maps".equals(trimmed.getPackageName()));
    }

    private static void testInvalidPackagesFailClosed() {
        String[] invalid = {
                "maps", ".com.example.maps", "com..example.maps", "com.example.",
                "1com.example.maps", "com.example.maps-extra", "com.example.maps extra",
                "com.example.maps/evil", "com.example.maps:1",
                "com.1example.maps", "com.example.1maps", "com.example._private"
        };
        for (String packageName : invalid) {
            EntryDecision decision = EntryPolicy.evaluate(
                    TargetConfig.withVerifiedPackage("地图", packageName));
            check("invalid denied: " + packageName,
                    !decision.isLaunchAllowed()
                            && decision.getAvailability() == EntryAvailability.TARGET_INVALID
                            && decision.getPackageName().isEmpty());
        }
        String tooLong = "com." + "a".repeat(260);
        EntryDecision longDecision = EntryPolicy.evaluate(
                TargetConfig.withVerifiedPackage("地图", tooLong));
        check("invalid denied: package longer than 255",
                !longDecision.isLaunchAllowed()
                        && longDecision.getAvailability() == EntryAvailability.TARGET_INVALID
                        && longDecision.getPackageName().isEmpty());
    }

    private static void testValidPackagesOnlyReturnLaunchRequest() {
        EntryDecision nav = EntryPolicy.evaluate(
                TargetConfig.withVerifiedPackage("地图", "com.example.maps"));
        check("valid nav allowed", nav.isLaunchAllowed());
        check("valid nav ready", nav.getAvailability() == EntryAvailability.READY);
        check("valid nav package", "com.example.maps".equals(nav.getPackageName()));
        check("valid nav message is request only",
                nav.getMessage().contains("启动请求") && nav.getMessage().contains("不等于"));

        EntryDecision media = EntryPolicy.evaluate(
                TargetConfig.withVerifiedPackage("音乐", "com.example.music_player2"));
        check("valid media allowed", media.isLaunchAllowed());
        check("valid media package", "com.example.music_player2".equals(media.getPackageName()));

        EntryDecision mixedCase = EntryPolicy.evaluate(
                TargetConfig.withVerifiedPackage("地图", "Com.Example2.Maps_3"));
        check("valid mixed case allowed", mixedCase.isLaunchAllowed());
        check("valid mixed case ready", mixedCase.getAvailability() == EntryAvailability.READY);
        check("valid mixed case preserved", "Com.Example2.Maps_3".equals(mixedCase.getPackageName()));
    }

    private static void testExplicitFailureDecisions() {
        EntryDecision noIntent = EntryPolicy.noLaunchIntent(TargetConfig.unverified("地图"));
        check("no launch intent denied", !noIntent.isLaunchAllowed());
        check("no launch intent reason", noIntent.getAvailability() == EntryAvailability.NO_LAUNCH_INTENT);
        EntryDecision failed = EntryPolicy.launchFailed();
        check("launch failed denied", !failed.isLaunchAllowed());
        check("launch failed reason", failed.getAvailability() == EntryAvailability.LAUNCH_FAILED);
        check("launch failed message", failed.getMessage().contains("保持原状态"));
    }

    private static void testSelfTargetRejected() {
        String self = "com.mg4x.lab.cockpitshell.offline";
        EntryDecision selfDecision = EntryPolicy.evaluate(
                TargetConfig.withVerifiedPackage("地图", self), self);
        check("self package denied", !selfDecision.isLaunchAllowed());
        check("self package invalid reason",
                selfDecision.getAvailability() == EntryAvailability.TARGET_INVALID);
        check("self package not forwarded", selfDecision.getPackageName().isEmpty());

        EntryDecision nullSelf = EntryPolicy.evaluate(
                TargetConfig.withVerifiedPackage("地图", "com.example.maps"), null);
        check("null self package does not block other target", nullSelf.isLaunchAllowed());
    }

    private static void testBatteryHonesty() {
        check("battery null unknown", "电量 -- · 未知".equals(BatteryText.format(null, null)));
        check("battery negative unknown", "电量 -- · 未知".equals(BatteryText.format(-1, false)));
        check("battery over 100 unknown", "电量 -- · 未知".equals(BatteryText.format(101, true)));
        check("battery zero not charging",
                "电量 0% · 未充电".equals(BatteryText.format(0, false)));
        check("battery 100 charging",
                "电量 100% · 充电中".equals(BatteryText.format(100, true)));
        check("battery charging unknown",
                "电量 57% · 充电状态未知".equals(BatteryText.format(57, null)));
    }

    private static void testClockFormatting() {
        LocalDateTime sample = LocalDateTime.of(2026, 12, 27, 9, 5);
        check("clock time", "09:05".equals(ClockText.time(sample)));
        check("clock date", "12月27日 星期日".equals(ClockText.date(sample)));

        LocalDateTime midnight = LocalDateTime.of(2024, 2, 29, 0, 0);
        check("leap day time", "00:00".equals(ClockText.time(midnight)));
        check("leap day date", "2月29日 星期四".equals(ClockText.date(midnight)));
    }

    private static void testNextMinuteScheduling() {
        check("next minute at exact minute",
                60_000L == ClockText.millisUntilNextMinute(
                        LocalDateTime.of(2026, 12, 27, 12, 0, 0)));
        check("next minute at 30s",
                30_000L == ClockText.millisUntilNextMinute(
                        LocalDateTime.of(2026, 12, 27, 12, 0, 30)));
        check("next minute subsecond",
                500L == ClockText.millisUntilNextMinute(
                        LocalDateTime.of(2026, 12, 27, 12, 0, 59, 500_000_000)));
        check("next minute end of day",
                1L == ClockText.millisUntilNextMinute(
                        LocalDateTime.of(2026, 12, 27, 23, 59, 59, 999_000_000)));
    }

    private static void check(String name, boolean condition) {
        total++;
        if (condition) {
            System.out.println("PASS " + name);
        } else {
            failed++;
            System.out.println("FAIL " + name);
        }
    }
}