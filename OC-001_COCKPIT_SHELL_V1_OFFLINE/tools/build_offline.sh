#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
JDK_HOME="${JDK_HOME:-/home/user/tools/jdk17}"
ANDROID_SDK="${ANDROID_SDK:-/home/user/tools/android-sdk}"
BUILD_TOOLS="$ANDROID_SDK/build-tools/33.0.1"
ANDROID_JAR="$ANDROID_SDK/platforms/android-33/android.jar"
DEBUG_KEYSTORE="${DEBUG_KEYSTORE:-/home/user/.config/.android/debug.keystore}"
APP_ID="com.mg4x.lab.cockpitshell.offline"
APK_NAME="MG4X_CockpitShell_Offline_0.1.0.apk"

BUILD="$ROOT/build"
DIST="$ROOT/dist"
EVIDENCE="$ROOT/evidence"

rm -rf "$BUILD"
mkdir -p "$BUILD/gen" "$BUILD/classes" "$BUILD/dex" "$BUILD/core-test" "$DIST" "$EVIDENCE"

echo "== toolchain =="
{
  echo "build_time_utc=$(date -u +%Y-%m-%dT%H:%M:%SZ)"
  "$JDK_HOME/bin/java" -version 2>&1
  "$JDK_HOME/bin/javac" -version 2>&1
  "$BUILD_TOOLS/aapt2" version 2>&1 || true
  "$BUILD_TOOLS/d8" --version 2>&1 || true
  "$BUILD_TOOLS/apksigner" version 2>&1 || true
  echo "android_jar=$ANDROID_JAR"
  echo "build_tools=$BUILD_TOOLS"
} | tee "$EVIDENCE/toolchain.txt"

echo "== pure-Java core tests =="
"$JDK_HOME/bin/javac" -encoding UTF-8 --release 17 \
  -d "$BUILD/core-test" \
  $(find "$ROOT/app/src" -path '*/core/*.java' -print) \
  "$ROOT/core-tests/CoreTestMain.java"
"$JDK_HOME/bin/java" -Dfile.encoding=UTF-8 -cp "$BUILD/core-test" CoreTestMain \
  | tee "$EVIDENCE/core-tests.txt"

echo "== compile resources =="
"$BUILD_TOOLS/aapt2" compile --dir "$ROOT/app/res" -o "$BUILD/res.zip"

echo "== link resources and generate R.java =="
"$BUILD_TOOLS/aapt2" link \
  -o "$BUILD/resources.apk" \
  -I "$ANDROID_JAR" \
  --manifest "$ROOT/app/AndroidManifest.xml" \
  --java "$BUILD/gen" \
  --min-sdk-version 30 \
  --target-sdk-version 30 \
  --version-code 1 \
  --version-name 0.1.0-offline \
  "$BUILD/res.zip"

R_JAVA="$(find "$BUILD/gen" -name R.java -print -quit)"
echo "R_JAVA=$R_JAVA"
if [ -z "$R_JAVA" ]; then
  echo "R.java was not generated" >&2
  exit 1
fi

echo "== compile app java =="
"$JDK_HOME/bin/javac" -encoding UTF-8 -source 8 -target 8 \
  -Xlint:-options \
  -bootclasspath "$ANDROID_JAR" \
  -d "$BUILD/classes" \
  "$R_JAVA" \
  $(find "$ROOT/app/src" -name '*.java' -print)

echo "== dex =="
"$BUILD_TOOLS/d8" --lib "$ANDROID_JAR" --min-api 30 \
  --output "$BUILD/dex" \
  $(find "$BUILD/classes" -name '*.class' -print)

echo "== package, align, sign =="
cp "$BUILD/resources.apk" "$BUILD/unsigned.apk"
(cd "$BUILD/dex" && zip -qj "$BUILD/unsigned.apk" classes.dex)
"$BUILD_TOOLS/zipalign" -f 4 "$BUILD/unsigned.apk" "$BUILD/aligned.apk"
rm -f "$DIST/$APK_NAME"
"$BUILD_TOOLS/apksigner" sign \
  --ks "$DEBUG_KEYSTORE" \
  --ks-key-alias androiddebugkey \
  --ks-pass pass:android \
  --key-pass pass:android \
  --v4-signing-enabled false \
  --out "$DIST/$APK_NAME" \
  "$BUILD/aligned.apk"
rm -f "$DIST/$APK_NAME.idsig"

echo "== verify artifact =="
"$BUILD_TOOLS/zipalign" -c 4 "$DIST/$APK_NAME" \
  > "$EVIDENCE/zipalign_check.txt" 2>&1
"$BUILD_TOOLS/apksigner" verify --verbose --print-certs "$DIST/$APK_NAME" \
  > "$EVIDENCE/apksigner_verify.txt" 2>&1
"$BUILD_TOOLS/aapt2" dump badging "$DIST/$APK_NAME" \
  > "$EVIDENCE/aapt2_badging.txt"
"$BUILD_TOOLS/aapt2" dump xmltree --file AndroidManifest.xml "$DIST/$APK_NAME" \
  > "$EVIDENCE/manifest_dump.txt"

echo "== sha256 =="
(cd "$DIST" && sha256sum "$APK_NAME" > SHA256SUMS.txt)
cat "$DIST/SHA256SUMS.txt"

echo "== static audit =="
python3 "$ROOT/tools/audit_oc001.py" "$ROOT" | tee "$EVIDENCE/static_audit.txt"

echo "DONE: $DIST/$APK_NAME"