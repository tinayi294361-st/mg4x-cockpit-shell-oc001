# OC-001 — MG4X Cockpit Shell 离线代码原型（V1 边界）

- 日期：2026-12-27（UTC+8）
- 任务来源：用户指令“离线代码推进”
- 位置：独立实验室 `14-INDEPENDENT-PROTOTYPES/OC-001_COCKPIT_SHELL_V1_OFFLINE/`
- 基线输入：`UNIT-007G` 的 A3 最小安全约束、`UNIT-007H` 的 V1 产品边界
- 状态：`OFFLINE_PROTOTYPE_BUILT` / 设备行为 `DEVICE_UNVERIFIED` / 模拟器 `NOT_TESTED`
- 不是正式工程基线，不是 UNIT-008，不访问正式仓库，不接触车机或实车。

## 1. 这一步做了什么

把“非 HOME、零权限、单 Activity、无网络、无持久化”的产品边界写成了可离线编译、可静态审计、可做 JVM 逻辑测试的 Android 原型代码，而不是继续增加文档。

**实现内容：**

1. **单个 Activity**：`MainActivity` 是唯一组件，`MAIN + LAUNCHER` 手动启动；没有 `CATEGORY_HOME` / `ROLE_HOME`。
2. **单页布局**：`activity_main.xml` 横屏优先、可滚动、`fitsSystemWindows`；左侧显示时间/日期/电量/边界提示，右侧为导航入口和媒体入口卡片。
3. **真实值才显示**：时间/日期取本机；电量只使用 `BatteryManager` 观测值，缺失或越界显示 `电量 -- · 未知`；不写任何模拟 SOC、续航、里程、导航或媒体状态。
4. **入口默认 fail-closed**：`navigation_target_package` 与 `media_target_package` 两个编译期资源保持为空，含义是 `DEVICE_UNVERIFIED`。因此当前 APK 点击“打开地图/打开音乐”只会显示“目标应用待实车确认，不会发起跳转”，不会调用外部应用，也不会猜测第三方包名。
5. **未来可替换的入口门禁**：`EntryPolicy` 只允许合法包名通过；合法后仍要由 `PackageManager.getLaunchIntentForPackage` 获取 launcher Intent，若不存在则提示失败；启动请求发出后文案明确“已发送启动请求（不等于目标应用已打开）”。
6. **退出不拦截**：不重写 Back、不监听 Home、不申请角色、不自启动；退出交回 Android 与原厂桌面。
7. **零权限与最小组件**：Manifest 无 `uses-permission`、无 `queries`、无 service/receiver/provider/alias，`allowBackup=false`、`debuggable=false`、`usesCleartextTraffic=false`。
8. **无第三方运行时依赖**：只引用 Android 平台 API 与 JDK 标准库；无网络库、无 AppCompat、无 WebView、无数据库、无 SharedPreferences、无文件写入。

## 2. 源码与构建方式

```text
OC-001_COCKPIT_SHELL_V1_OFFLINE/
├── app/
│   ├── AndroidManifest.xml
│   ├── res/...                         # 1 个布局 + 颜色/尺寸/主题/背景
│   └── src/com/mg4x/lab/cockpitshell/offline/
│       ├── MainActivity.java
│       └── core/                       # 纯 Java 可测逻辑
├── core-tests/CoreTestMain.java       # 39 条 JVM 断言
├── tools/
│   ├── build_offline.sh                # aapt2 + javac + d8 + zipalign + apksigner
│   └── audit_oc001.py                  # 62 项静态审计
├── evidence/                           # 实际命令输出与签名/Manifest 证据
└── dist/
    ├── MG4X_CockpitShell_Offline_0.1.0.apk
    └── SHA256SUMS.txt
```

复现命令（离线，无 Gradle/网络）：

```bash
./tools/build_offline.sh
```

本机实际使用的工具链记录在 `evidence/toolchain.txt`（JDK 17.0.21.1、android-33、build-tools 33.0.1、aapt2 2.19、d8 3.3.20、apksigner 0.9）。

## 3. 实际结果（全部有原始输出）

| 检查 | 实际结果 | 证据 |
|---|---|---|
| 纯 Java 核心测试 | **39 / 39 PASS，0 FAIL** | `evidence/core-tests.txt` |
| 静态审计 | **62 / 62 PASS，0 FAIL** | `evidence/static_audit.txt` |
| 离线构建 | 成功生成 APK，退出码 0 | `evidence/build-log.txt` |
| APK 对齐 | `zipalign -c 4` 成功 | `evidence/zipalign_check.txt` |
| APK 签名校验 | `apksigner verify` 显示 `Verifies`；v3 签名有效，1 signer | `evidence/apksigner_verify.txt` |
| Manifest/badging | 0 permission；minSdk 30；targetSdk 30；1 个 launchable Activity；无 debug/native-code | `evidence/aapt2_badging.txt`、`evidence/manifest_dump.txt` |

APK SHA-256（与 `dist/SHA256SUMS.txt` 一致）：

```text
e32ce6054b18a2d9e55d0a9091270a945f832f6a88ccb32fef0d4350f9651c79  MG4X_CockpitShell_Offline_0.1.0.apk
```

APK 大小：约 25 KB。签名证书为**本机调试/研究密钥**（`androiddebugkey`，证书 SHA-256 `148a7a04949ddc82c3094f8961a29114333cf01dc12fc87ff203876e1bd5f786`），**不是上游发布签名，不得用于正式发布或覆盖安装，也不得据此声称可安全安装到 MG4X 510**。仓库不包含 keystore。

## 4. 证据等级（严格区分）

- `OFFLINE_BUILD_VERIFIED`：本机离线编译、打包、对齐、签名校验通过。
- `JVM_SIMULATED`：39 条断言只测试纯 Java 策略/格式化函数，不是 Android 运行时测试。
- `STATIC_MANIFEST_VERIFIED`：aapt2 反编译 Manifest 与 badging 证明 0 权限、单组件、无 debug、无网络/背景组件。
- `EMULATOR_SMOKE_NOT_RUN`：未启动模拟器，未做 Activity 启动/点击/旋转/字体缩放运行测试。
- `DEVICE_UNVERIFIED`：MG4X 510 上安装、启动、横屏布局、Insets、字体缩放、原厂桌面返回、目标应用包名/签名/Intent 全部未验证。
- 不是独立审查，不是 ChatGPT 复核，不是 V1 验收通过，不是 A3 实车通过。

本次没有证明：

- 不证明 APK 可在 MG4X 510 上安装或启动；
- 不证明导航/媒体入口可用（包名仍未确认，当前明确禁用）；
- 不证明布局在 2560×1320 实车屏幕或大字体下可读；
- 不证明应用退出/Home 后原厂桌面的实际行为；
- 不关闭任何既有 `BLOCKER`，不解除正式仓库、构建、安装、模拟器、车机/实车冻结。

## 5. 下一步门禁

1. 由 ChatGPT/用户先复核本原型与 `UNIT-007H` 产品边界的一致性。
2. 若要继续扩展界面或入口，只允许在本独立目录继续；正式工程/仓库仍需用户单独授权。
3. 真实车机测试必须另行获得明确授权，且应先做 A3 级安装/启动/退出与返回原厂桌面验证。
4. 只有拿到 MG4X 510 实车证据后，才允许在单独审查中填写导航/媒体目标包名；不得把本离线 APK 当作实车成果。