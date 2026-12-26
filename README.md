# MG4X Cockpit Shell OC-001 — 离线代码原型（独立实验室）

本仓库用于让外部审查方（ChatGPT / Muse 等）直接查看 MG4X Cockpit Shell「OC-001 离线代码原型」的源码、测试、静态审计证据与离线构建 APK。

> **边界声明**：本仓库属于独立实验室研究原型，不是正式 MG4X 工程基线，不构成对正式仓库、车机或实车的修改或验证；所有设备行为仍为 `DEVICE_UNVERIFIED`，未运行模拟器，未连接 MG4X 510 或实车。APK 使用 research/debug 证书签名，仅用于离线构建可复现性验证，不可作为发布包安装到车机。

## 复核入口

- 原型说明：[OC-001_COCKPIT_SHELL_V1_OFFLINE/README.md](OC-001_COCKPIT_SHELL_V1_OFFLINE/README.md)
- AndroidManifest：[app/AndroidManifest.xml](OC-001_COCKPIT_SHELL_V1_OFFLINE/app/AndroidManifest.xml)
- 主界面布局：[app/res/layout/activity_main.xml](OC-001_COCKPIT_SHELL_V1_OFFLINE/app/res/layout/activity_main.xml)
- 主 Activity：[app/src/com/mg4x/lab/cockpitshell/offline/MainActivity.java](OC-001_COCKPIT_SHELL_V1_OFFLINE/app/src/com/mg4x/lab/cockpitshell/offline/MainActivity.java)
- 核心策略：`app/src/com/mg4x/lab/cockpitshell/offline/core/`
- JVM 策略测试：[core-tests/CoreTestMain.java](OC-001_COCKPIT_SHELL_V1_OFFLINE/core-tests/CoreTestMain.java)
- 离线构建脚本：[tools/build_offline.sh](OC-001_COCKPIT_SHELL_V1_OFFLINE/tools/build_offline.sh)
- 静态审计脚本：[tools/audit_oc001.py](OC-001_COCKPIT_SHELL_V1_OFFLINE/tools/audit_oc001.py)
- 证据目录：[evidence/](OC-001_COCKPIT_SHELL_V1_OFFLINE/evidence/)
- 研究 APK：[dist/MG4X_CockpitShell_Offline_0.1.0.apk](OC-001_COCKPIT_SHELL_V1_OFFLINE/dist/MG4X_CockpitShell_Offline_0.1.0.apk)
- APK 哈希清单：[dist/SHA256SUMS.txt](OC-001_COCKPIT_SHELL_V1_OFFLINE/dist/SHA256SUMS.txt)

## 已验证事实（仅限离线范围）

| 项目 | 结果 | 证据等级 |
| --- | --- | --- |
| 离线 APK 构建 | 通过（aapt2 → javac → d8 → zipalign → apksigner） | `OFFLINE_BUILD_VERIFIED` |
| JVM 核心策略测试 | 39 / 39 PASS | `JVM_SIMULATED` |
| 静态审计 | 62 / 62 PASS | `STATIC_MANIFEST_VERIFIED` |
| APK 签名校验 | `apksigner verify` 通过（研究证书，非发布） | `OFFLINE_BUILD_VERIFIED` |
| 模拟器 / 设备 / 实车 | 未运行 / 未连接 | `EMULATOR_SMOKE_NOT_RUN` / `DEVICE_UNVERIFIED` |

- APK SHA-256：`e32ce6054b18a2d9e55d0a9091270a945f832f6a88ccb32fef0d4350f9651c79`
- 包名：`com.mg4x.lab.cockpitshell.offline`，versionName `0.1.0-offline`，minSdk 30 / targetSdk 30，compileSdk 33。
- Manifest 仅含 1 个 `MainActivity`（MAIN + LAUNCHER，landscape），0 个权限，无 service/receiver/provider/alias/queries，无网络、无持久化、无第三方库。
- 导航/媒体目标包名默认空字符串（fail-closed），当前 APK 点击仅显示「目标应用待实车确认，不会发起跳转」；真实目标包名、签名、Intent 均未验证。

## 复审限制

本仓库不关闭任何旧 BLOCKER，不创建 UNIT-008，不替代独立审查；正式仓库、构建、安装、模拟器、车机与实车仍按单独授权门禁管理。
