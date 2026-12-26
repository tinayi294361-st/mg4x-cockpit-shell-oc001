#!/usr/bin/env python3
"""Static audit for OC-001 offline prototype (not an independent review)."""
from __future__ import annotations

import pathlib
import re
import sys
import xml.etree.ElementTree as ET

ANDROID = "{http://schemas.android.com/apk/res/android}"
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


def main(root_dir: str) -> int:
    root = pathlib.Path(root_dir)
    manifest_path = root / "app/AndroidManifest.xml"
    strings_path = root / "app/res/values/strings.xml"
    source_dir = root / "app/src"
    evidence = root / "evidence"
    dist = root / "dist"

    manifest_text = manifest_path.read_text(encoding="utf-8")
    strings_text = strings_path.read_text(encoding="utf-8")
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
    check("source calls getLaunchIntentForPackage only after policy",
          "EntryPolicy.evaluate(target)" in all_source
          and "getLaunchIntentForPackage(decision.getPackageName())" in all_source)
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

    check("apk exists", (dist / "MG4X_CockpitShell_Offline_0.1.0.apk").exists())
    check("apk checksum file exists", (dist / "SHA256SUMS.txt").exists())

    print(f"STATIC_AUDIT_TOTAL={checks}")
    print(f"STATIC_AUDIT_PASSED={checks - failures}")
    print(f"STATIC_AUDIT_FAILED={failures}")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "."))