# OC-001 — MG4X Cockpit Shell 离线代码原型（V1 边界，0.2.0）

- 日期：2026-12-27（UTC+8）
- 任务来源：用户指令“离线代码推进”“继续”
- 位置：独立实验室 `14-INDEPENDENT-PROTOTYPES/OC-001_COCKPIT_SHELL_V1_OFFLINE/`
- 基线输入：`UNIT-007G` 的 A3 最小安全约束、`UNIT-007H` 的 V1 产品边界与页面规范
- 状态：`OFFLINE_PROTOTYPE_BUILT` / 设备行为 `DEVICE_UNVERIFIED` / 模拟器 `NOT_TESTED`
- 不是正式工程基线，不是 UNIT-008，不访问正式仓库，不接触车机或实车。

## 1. 这一步做了什么

把“非 HOME、零权限、单 Activity、无网络、无持久化”的产品边界写成了可离线编译、可静态审计、可做 JVM 逻辑测试的 Android 原型代码，并在 0.2.0 按 `UNIT-007H` 页面规范修正了 0.1.0 的离线可检出偏差。

**0.2.0 增量：**

1. **页面结构对齐 `PAGE_STRUCTURE_SPEC`**：根视图改为固定竖屏 `LinearLayout`，移除 `ScrollView`；顶部显示时间/日期与系统电量，中部为等宽导航/媒体入口卡片，底部固定显示纯状态文本“车辆数据未接入”、返回说明与版本状态；没有虚构车辆数据卡。
2. **入口触控优先保留**：两个入口按钮均 `minHeight=64dp`（引用 `@dimen/touch_min_height`）；次要说明单行省略，入口状态最多三行，极端字体下优先折叠次要说明。
3. **入口门禁加固**：`EntryPolicy` 校验每个包名段必须以 ASCII 字母开头、限制总长度 255，并拒绝把本应用自身包名作为目标，避免自启动循环；空/非法/自身包名均 fail-closed，只有合法外部包名才返回“启动请求”语义。
4. **状态刷新加固**：`ClockText.millisUntilNextMinute()` 按下一分钟边界安排前台刷新；电量读取捕获 `RuntimeException` 并降级为 `电量 -- · 未知`，不因厂商限制崩溃或编造数值。
5. **版本与证据重建**：`versionCode=2`、`versionName=0.2.0-offline`；重新离线构建、重跑 JVM 测试与静态审计，覆盖旧 0.1.0 APK，不保留旧包在 `dist/`。

**保持不变的实现边界：**

1. **单个 Activity**：`MainActivity` 是唯一组件，`MAIN + LAUNCHER` 手动启动；没有 `CATEGORY_HOME` / `ROLE_HOME`。
2. **真实值才显示**：时间/日期取本机；电量只使用 `BatteryManager` 观测值，缺失或越界显示 `电量 -- · 未知`；不写任何模拟 SOC、续航、里程、导航或媒体状态。
3. **入口默认 fail-closed**：`navigation_target_package` 与 `media_target_package` 两个编译期资源保持为空，含义是 `DEVICE_UNVERIFIED`。因此当前 APK 点击“打开地图/打开音乐”只会显示“目标应用待实车确认，不会发起跳转”，不会调用外部应用，也不会猜测第三方包名。
4. **未来可替换的入口门禁**：合法包名只表示“可请求启动”；仍需 `PackageManager.getLaunchIntentForPackage` 取得 launcher Intent，若不存在则提示失败；发出请求后文案明确“已发送启动请求（不等于目标应用已打开）”。
5. **退出不拦截**：不重写 Back、不监听 Home、不申请角色、不自启动；退出交回 Android 与原厂桌面。
6. **零权限与最小组件**：Manifest 无 `uses-permission`、无 `queries`、无 service/receiver/provider/alias，`allowBackup=false`、`debuggable=false`、`usesCleartextTraffic=false`。
7. **无第三方运行时依赖**：只引用 Android 平台 API 与 JDK 标准库；无网络库、无 AppCompat、无 WebView、无数据库、无 SharedPreferences、无文件写入。

## 2. 源码与构建方式

```text
OC-001_COCKPIT_SHELL_V1_OFFLINE/
├── app/
│   ├── AndroidManifest.xml
│   ├── res/...                         # 1 个固定单屏布局 + 颜色/尺寸/主题/背景
│   └── src/com/mg4x/lab/cockpitshell/offline/
│       ├── MainActivity.java
│       └── core/                       # 纯 Java 可测逻辑
├── core-tests/CoreTestMain.java       # 54 条 JVM 断言
├── tools/
│   ├── build_offline.sh                # aapt2 + javac + d8 + zipalign + apksigner
│   └── audit_oc001.py                  # 115 项静态审计
├── evidence/                           # 实际命令输出与签名/Manifest 证据
└── dist/
    ├── MG4X_CockpitShell_Offline_0.2.0.apk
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
| 纯 Java 核心测试 | **54 / 54 PASS，0 FAIL** | `evidence/core-tests.txt` |
| 静态审计 | **115 / 115 PASS，0 FAIL** | `evidence/static_audit.txt` |
| 离线构建 | 成功生成 APK，退出码 0 | `evidence/build-log.txt` |
| APK 对齐 | `zipalign -c 4` 成功 | `evidence/zipalign_check.txt` |
| APK 签名校验 | `apksigner verify` 显示 `Verifies`；v3 签名有效，1 signer | `evidence/apksigner_verify.txt` |
| Manifest/badging | 0 permission；minSdk 30；targetSdk 30；versionCode 2 / 0.2.0-offline；1 个 launchable Activity；无 debug/native-code | `evidence/aapt2_badging.txt`、`evidence/manifest_dump.txt` |

APK SHA-256（与 `dist/SHA256SUMS.txt` 一致）：

```text
d3791aee442ff5045bd34d9516e27453c3ad62a33dab564cd0cbcc6303440aaf  MG4X_CockpitShell_Offline_0.2.0.apk
```

APK 大小：约 25 KB。签名证书为**本机调试/研究密钥**（`androiddebugkey`，证书 SHA-256 `148a7a04949ddc82c3094f8961a29114333cf01dc12fc87ff203876e1bd5f786`），**不是上游发布签名，不得用于正式发布或覆盖安装，也不得据此声称可安全安装到 MG4X 510**。仓库不包含 keystore。0.1.0 的离线 APK（SHA-256 `e32ce6054b18a2d9e55d0a9091270a945f832f6a88ccb32fef0d4350f9651c79`）仅保留在 Git/公开镜像历史中，不再作为当前交付物。

## 4. 证据等级（严格区分）

- `OFFLINE_BUILD_VERIFIED`：本机离线编译、打包、对齐、签名校验通过。
- `JVM_SIMULATED`：54 条断言只测试纯 Java 策略/格式化/调度函数，不是 Android 运行时测试。
- `STATIC_MANIFEST_VERIFIED`：aapt2 反编译 Manifest/badging 与静态 XML 审计证明 0 权限、单组件、无 debug、无网络/背景组件；固定单屏布局约束由静态 XML 审计确认，不代表实车排版已通过。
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

1. 由 ChatGPT/用户先复核 0.2.0 原型与 `UNIT-007H` 产品边界的一致性。
2. 视觉/字号/色值/触控精确规范仍待 `UNIT-007I`，实车可读性与 Insets 仍待 `UNIT-007K` 等授权验证；离线布局修正不能替代这些门禁。
3. 若要继续扩展界面或入口，只允许在本独立目录继续；正式工程/仓库仍需用户单独授权。
4. 真实车机测试必须另行获得明确授权，且应先做 A3 级安装/启动/退出与返回原厂桌面验证。
5. 只有拿到 MG4X 510 实车证据后，才允许在单独审查中填写导航/媒体目标包名；不得把本离线 APK 当作实车成果。