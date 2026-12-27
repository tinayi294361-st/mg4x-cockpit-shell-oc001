#!/usr/bin/env python3
"""Static audit for OC-001 0.2.0 offline prototype (not an independent review)."""
from __future__ import annotations

import hashlib
import pathlib
import re
import sys
import xml.etree.ElementTree as ET

ANDROID = "{http://schemas.android.com/apk/res/android}"
APK_NAME = "MG4X_CockpitShell_Offline_0.2.0.apk"
checks = 0
failures = 0


def check(name: str, condition: bool) -> None:
    global checks, failures
    checks += 1
    if condition:
        print(f"PASS {name}")
    else:
        failures += 1
        print(f"FAIL {name}")


def by_id(root: ET.Element, view_id: str) -> ET.Element | None:
    for node in root.iter():
        if node.get(ANDROID + "id") == "@+id/" + view_id:
            return node
    return None


def main(root_dir: str) -> int:
    root = pathlib.Path(root_dir)
    manifest_path = root / "app/AndroidManifest.xml"
    strings_path = root / "app/res/values/strings.xml"
    dimens_path = root / "app/res/values/dimens.xml"
    layout_path = root / "app/res/layout/activity_main.xml"
    source_dir = root / "app/src"
    evidence = root / "evidence"
    dist = root / "dist"

    manifest_text = manifest_path.read_text(encoding="utf-8")
    strings_text = strings_path.read_text(encoding="utf-8")
    layout_text = layout_path.read_text(encoding="utf-8")
    source_files = sorted(source_dir.rglob("*.java"))
    all_source = "\n".join(p.read_text(encoding="utf-8") for p in source_files)

    manifest = ET.fromstring(manifest_text)
    application = manifest.find("application")
    activity_nodes = manifest.findall(".//activity")
    intent_filters = manifest.findall(".//intent-filter")

    check("xml manifest parses", manifest.tag == "manifest")
    check("no uses-permission", manifest.find("uses-permission") is None
          and manifest.find("uses-permission-sdk-23") is None)
    check("no permission element", manifest.find("permission") is None)
    check("no queries element", manifest.find("queries") is None)
    check("exactly one activity", len(activity_nodes) == 1)
    check("no service", manifest.find(".//service") is None)
    check("no receiver", manifest.find(".//receiver") is None)
    check("no provider", manifest.find(".//provider") is None)
    check("no activity-alias", manifest.find(".//activity-alias") is None)
    check("exactly one intent-filter", len(intent_filters) == 1)
    check("application present", application is not None)
    if application is not None:
        check("allowBackup=false",
              application.get(ANDROID + "allowBackup") == "false")
        check("debuggable=false",
              application.get(ANDROID + "debuggable") == "false")
        check("usesCleartextTraffic=false",
              application.get(ANDROID + "usesCleartextTraffic") == "false")

    if len(activity_nodes) == 1:
        activity = activity_nodes[0]
        check("activity is MainActivity",
              activity.get(ANDROID + "name") == ".MainActivity")
        check("activity exported=true",
              activity.get(ANDROID + "exported") == "true")
        actions = [a.get(ANDROID + "name") for a in activity.findall(".//action")]
        categories = [c.get(ANDROID + "name") for c in activity.findall(".//category")]
        check("only MAIN action",
              actions == ["android.intent.action.MAIN"])
        check("only LAUNCHER category (no HOME)",
              categories == ["android.intent.category.LAUNCHER"])

    check("manifest has no CATEGORY_HOME", "CATEGORY_HOME" not in manifest_text)
    check("manifest has no ROLE_HOME", "ROLE_HOME" not in manifest_text)

    strings = ET.fromstring(strings_text)
    values = {
        node.get("name"): (node.text or "").strip()
        for node in strings.findall("string")
    }
    check("navigation target package is empty (DEVICE_UNVERIFIED)",
          values.get("navigation_target_package", None) == "")
    check("media target package is empty (DEVICE_UNVERIFIED)",
          values.get("media_target_package", None) == "")

    # 0.2.0 layout contract from UNIT-007H PAGE_STRUCTURE_SPEC.
    layout = ET.fromstring(layout_text)
    check("layout parses", layout.tag == "LinearLayout")
    check("layout root is fixed vertical LinearLayout",
          layout.tag == "LinearLayout"
          and layout.get(ANDROID + "orientation") == "vertical")
    check("layout root fitsSystemWindows=true",
          layout.get(ANDROID + "fitsSystemWindows") == "true")
    forbidden_widgets = {
        "ScrollView", "HorizontalScrollView", "NestedScrollView", "WebView"
    }
    layout_tags = {node.tag.split("}")[-1] for node in layout.iter()}
    check("layout contains no ScrollView/HorizontalScrollView",
          "ScrollView" not in layout_tags
          and "HorizontalScrollView" not in layout_tags
          and "NestedScrollView" not in layout_tags)
    check("layout contains no WebView", "WebView" not in layout_tags)
    check("layout text has no ScrollView token", "ScrollView" not in layout_text)
    check("layout has no nested weight row for footer? footer is last",
          len(list(layout)) > 0
          and list(layout)[-1].get(ANDROID + "id") == "@+id/footer_status")

    required_ids = [
        "root_screen", "time_text", "date_text", "battery_text",
        "entry_row", "navigation_card", "media_card",
        "navigation_button", "media_button", "navigation_status",
        "media_status", "feedback_text", "vehicle_data_text", "footer_version",
    ]
    for view_id in required_ids:
        check(f"layout id present: {view_id}", by_id(layout, view_id) is not None)

    nav_card = by_id(layout, "navigation_card")
    media_card = by_id(layout, "media_card")
    nav_button = by_id(layout, "navigation_button")
    media_button = by_id(layout, "media_button")

    def text_view(text_ref: str) -> ET.Element | None:
        for node in layout.iter():
            if node.get(ANDROID + "text") == text_ref:
                return node
        return None

    check("navigation card width=0dp weight=1",
          nav_card is not None
          and nav_card.get(ANDROID + "layout_width") == "0dp"
          and nav_card.get(ANDROID + "layout_weight") == "1")
    check("media card width=0dp weight=1",
          media_card is not None
          and media_card.get(ANDROID + "layout_width") == "0dp"
          and media_card.get(ANDROID + "layout_weight") == "1")
    check("cards are equal width and height match_parent",
          nav_card is not None and media_card is not None
          and nav_card.get(ANDROID + "layout_height") == "match_parent"
          and media_card.get(ANDROID + "layout_height") == "match_parent")
    check("navigation and media buttons minHeight=64dp dimen",
          nav_button is not None and media_button is not None
          and nav_button.get(ANDROID + "minHeight") == "@dimen/touch_min_height"
          and media_button.get(ANDROID + "minHeight") == "@dimen/touch_min_height"
          and nav_button.get(ANDROID + "layout_height") == "wrap_content"
          and media_button.get(ANDROID + "layout_height") == "wrap_content")
    dimens = ET.fromstring(dimens_path.read_text(encoding="utf-8"))
    dimen_values = {
        node.get("name"): (node.text or "").strip()
        for node in dimens.findall("dimen")
    }
    check("touch_min_height dimension is 64dp",
          dimen_values.get("touch_min_height") == "64dp")

    nav_description = text_view("@string/navigation_description")
    media_description = text_view("@string/media_description")
    check("secondary descriptions are single-line foldable",
          nav_description is not None and media_description is not None
          and nav_description.get(ANDROID + "maxLines") == "1"
          and media_description.get(ANDROID + "maxLines") == "1"
          and nav_description.get(ANDROID + "ellipsize") == "end"
          and media_description.get(ANDROID + "ellipsize") == "end")
    check("entry status lines allow three lines max",
          by_id(layout, "navigation_status") is not None
          and by_id(layout, "navigation_status").get(ANDROID + "maxLines") == "3"
          and by_id(layout, "media_status") is not None
          and by_id(layout, "media_status").get(ANDROID + "maxLines") == "3")
    feedback = by_id(layout, "feedback_text")
    check("feedback text is polite live region and max two lines",
          feedback is not None
          and feedback.get(ANDROID + "accessibilityLiveRegion") == "polite"
          and feedback.get(ANDROID + "maxLines") == "2")
    vehicle = by_id(layout, "vehicle_data_text")
    check("vehicle data text references pure status string",
          vehicle is not None
          and vehicle.get(ANDROID + "text") == "@string/vehicle_data_not_connected")
    check("vehicle data status string exact",
          values.get("vehicle_data_not_connected") == "车辆数据未接入")
    check("footer version is 0.2.0-offline and honest",
          values.get("footer_version", "").startswith("版本 0.2.0-offline")
          and "不代表实车通过" in values.get("footer_version", ""))
    string_values_text = "\n".join(values.values())
    check("no custom return-to-desktop control string",
          "返回桌面" not in string_values_text
          and "返回系统桌面" not in string_values_text)

    forbidden_vehicle_terms = ["SOC", "续航", "里程", "车速", "挡位", "kWh"]
    for term in forbidden_vehicle_terms:
        check(f"strings exclude fictional vehicle term: {term}",
              term not in string_values_text)
        check(f"source excludes fictional vehicle term: {term}",
              term not in all_source)

    forbidden_source = [
        "CATEGORY_HOME", "ROLE_HOME", "ACTION_BOOT_COMPLETED",
        "AccessibilityService", "NotificationListenerService", "DeviceAdminReceiver",
        "MediaProjection", "WebView", "registerReceiver", "bindService",
        "startService", "startForegroundService", "getSharedPreferences",
        "openFileOutput", "SQLiteDatabase", "HttpURLConnection", "java.net.",
        "okhttp", "retrofit", "PackageManager.queryIntentActivities",
        "QUERY_ALL_PACKAGES", "startActivityForResult",
    ]
    for token in forbidden_source:
        check(f"source excludes {token}", token not in all_source)

    check("source includes no INTERNET permission", "INTERNET" not in all_source)
    check("source uses EntryPolicy fail-closed gate",
          "EntryPolicy.evaluate" in all_source)
    check("source passes own package to prevent self-launch loop",
          "EntryPolicy.evaluate(target, getPackageName())" in all_source
          and "selfPackageName" in all_source)
    check("source calls getLaunchIntentForPackage only after policy",
          "EntryPolicy.evaluate(target, getPackageName())" in all_source
          and "getLaunchIntentForPackage(decision.getPackageName())" in all_source)
    check("source aligns clock refresh to next minute",
          "ClockText.millisUntilNextMinute(now)" in all_source
          and "postDelayed(this, ClockText.millisUntilNextMinute(now))" in all_source)
    check("source catches battery runtime failures fail-soft",
          "catch (RuntimeException ignored)" in all_source)
    check("no third-party java imports",
          not re.search(r"^import\s+(?!android\.|java\.|com\.mg4x\.)", all_source, re.M))

    badging_path = evidence / "aapt2_badging.txt"
    check("aapt2 badging evidence exists", badging_path.exists())
    if badging_path.exists():
        badging = badging_path.read_text(encoding="utf-8", errors="replace")
        check("badging has no uses-permission", "uses-permission:" not in badging)
        check("badging has no debug flag", "application-debuggable" not in badging)
        check("badging package correct",
              "package: name='com.mg4x.lab.cockpitshell.offline'" in badging)
        check("badging versionCode 2 and versionName 0.2.0-offline",
              "versionCode='2'" in badging and "versionName='0.2.0-offline'" in badging)
        check("badging minSdk 30", "sdkVersion:'30'" in badging)
        check("badging targetSdk 30", "targetSdkVersion:'30'" in badging)
        check("badging launchable MainActivity",
              "launchable-activity: name='com.mg4x.lab.cockpitshell.offline.MainActivity'" in badging)

    manifest_dump_path = evidence / "manifest_dump.txt"
    check("manifest dump evidence exists", manifest_dump_path.exists())
    if manifest_dump_path.exists():
        dump = manifest_dump_path.read_text(encoding="utf-8", errors="replace")
        check("merged manifest dump has no service tag", "E: service" not in dump)
        check("merged manifest dump has no receiver tag", "E: receiver" not in dump)
        check("merged manifest dump has no provider tag", "E: provider" not in dump)
        check("merged manifest dump has no uses-permission tag",
              "E: uses-permission" not in dump)

    core_tests_path = evidence / "core-tests.txt"
    check("core test evidence exists", core_tests_path.exists())
    if core_tests_path.exists():
        core_tests = core_tests_path.read_text(encoding="utf-8", errors="replace")
        check("core tests record 54 total and 0 failed",
              "CORE_TESTS_TOTAL=54" in core_tests
              and "CORE_TESTS_FAILED=0" in core_tests)

    apk_path = dist / APK_NAME
    sums_path = dist / "SHA256SUMS.txt"
    check("0.2.0 apk exists", apk_path.exists())
    check("apk checksum file exists", sums_path.exists())
    if apk_path.exists() and sums_path.exists():
        actual_sha = hashlib.sha256(apk_path.read_bytes()).hexdigest()
        expected_line = f"{actual_sha}  {APK_NAME}\n"
        check("apk checksum file matches actual apk bytes",
              sums_path.read_text(encoding="utf-8") == expected_line)
        check("old 0.1.0 apk is not left in dist",
              not (dist / "MG4X_CockpitShell_Offline_0.1.0.apk").exists())

    print(f"STATIC_AUDIT_TOTAL={checks}")
    print(f"STATIC_AUDIT_PASSED={checks - failures}")
    print(f"STATIC_AUDIT_FAILED={failures}")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "."))