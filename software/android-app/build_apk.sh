#!/usr/bin/env bash
set -euo pipefail

APP_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "$APP_DIR/.." && pwd)"

SDK_DIR="${ANDROID_HOME:-$HOME/Android/Sdk}"
BUILD_TOOLS="${ANDROID_BUILD_TOOLS:-$SDK_DIR/build-tools/34.0.0}"
PLATFORM_JAR="${ANDROID_PLATFORM_JAR:-$SDK_DIR/platforms/android-34/android.jar}"

if [[ -x "$HOME/.local/jdk-17/bin/javac" ]]; then
  JDK_BIN="$HOME/.local/jdk-17/bin"
elif command -v javac >/dev/null 2>&1; then
  JDK_BIN="$(dirname "$(command -v javac)")"
else
  echo "Error: javac not found. Install JDK 17 into \$HOME/.local/jdk-17 or PATH." >&2
  exit 1
fi

export JAVA_HOME="$(dirname "$JDK_BIN")"
export PATH="$JDK_BIN:$PATH"
JAVAC="$JDK_BIN/javac"
KEYTOOL="$JDK_BIN/keytool"
if [[ ! -x "$KEYTOOL" ]]; then
  KEYTOOL="$(command -v keytool)"
fi

AAPT2="$BUILD_TOOLS/aapt2"
D8="$BUILD_TOOLS/d8"
ZIPALIGN="$BUILD_TOOLS/zipalign"
APKSIGNER="$BUILD_TOOLS/apksigner"

for tool in "$JAVAC" "$KEYTOOL" "$AAPT2" "$D8" "$ZIPALIGN" "$APKSIGNER" "$PLATFORM_JAR"; do
  if [[ ! -e "$tool" ]]; then
    echo "Missing required tool/file: $tool" >&2
    exit 1
  fi
done

BUILD_OUT="$APP_DIR/build"
rm -rf "$BUILD_OUT"
mkdir -p "$BUILD_OUT/classes" "$BUILD_OUT/dex" "$BUILD_OUT/demo/assets" "$BUILD_OUT/prod/assets" "$APP_DIR/assets"

echo "[1/5] Generating Demo & Siap Pakai HTML editions + ESP32 LittleFS bundle..."
python3 - "$ROOT_DIR/dashboard.html" "$BUILD_OUT/demo/assets/dashboard.html" "$BUILD_OUT/prod/assets/dashboard.html" "$ROOT_DIR/firmware/esp32_master/data/index.html" <<'PY'
import os, sys

src_path, demo_out, prod_out, littlefs_out = sys.argv[1:5]
html = open(src_path, "r", encoding="utf-8").read()
assert 'data-edition="demo"' in html, "dashboard.html missing data-edition attribute"

demo_html = html.replace('data-edition="prod"', 'data-edition="demo"', 1)
prod_html = html.replace('data-edition="demo"', 'data-edition="prod"', 1)

for p, content in ((demo_out, demo_html), (prod_out, prod_html), (littlefs_out, prod_html)):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, "w", encoding="utf-8").write(content)
PY
cp "$BUILD_OUT/demo/assets/dashboard.html" "$APP_DIR/assets/dashboard.html"

echo "[2/5] Compiling Java sources once to classes.dex..."
"$JAVAC" \
  --release 8 \
  -Xlint:all \
  -classpath "$PLATFORM_JAR" \
  -d "$BUILD_OUT/classes" \
  "$APP_DIR/src/id/pkm/powergridsawah/MainActivity.java"

mapfile -t CLASS_FILES < <(find "$BUILD_OUT/classes" -name "*.class")
"$D8" --min-api 21 --lib "$PLATFORM_JAR" --output "$BUILD_OUT/dex" "${CLASS_FILES[@]}"

KEYSTORE="${KEYSTORE_PATH:-$APP_DIR/powergrid-sawah.keystore}"
KEY_ALIAS="${KEYSTORE_ALIAS:-powergridsawah}"
KEYSTORE_PASS="${KEYSTORE_PASS:?Set KEYSTORE_PASS environment variable before building signed APKs (e.g. export KEYSTORE_PASS=...)}"
KEY_PASS="${KEY_PASS:-$KEYSTORE_PASS}"
KEYSTORE_DNAME="${KEYSTORE_DNAME:-CN=PKM Power Grid Sawah, OU=Fisika FST, O=Universitas Airlangga, L=Surabaya, S=Jawa Timur, C=ID}"
export KEYSTORE_PASS KEY_PASS

if [[ ! -f "$KEYSTORE" ]]; then
  echo "Generating signing keystore at $KEYSTORE..."
  "$KEYTOOL" -genkeypair \
    -v \
    -keystore "$KEYSTORE" \
    -storetype PKCS12 \
    -alias "$KEY_ALIAS" \
    -keyalg RSA \
    -keysize 2048 \
    -validity 10000 \
    -storepass:env KEYSTORE_PASS \
    -keypass:env KEY_PASS \
    -dname "$KEYSTORE_DNAME"
fi

rm -f "$ROOT_DIR/PowerGridSawah-v1.0.apk" \
      "$ROOT_DIR/PowerGridSawah-v1.1.apk" \
      "$ROOT_DIR/PowerGridSawah-v1.2.apk" \
      "$ROOT_DIR/PowerGridSawah-v2.0.apk" \
      "$ROOT_DIR/PowerGridSawah-DEMO-v2.1.apk" \
      "$ROOT_DIR/PowerGridSawah-SiapPakai-v2.1.apk" \
      "$ROOT_DIR/PowerGridSawah-DEMO-v2.2.apk" \
      "$ROOT_DIR/PowerGridSawah-SiapPakai-v2.2.apk" \
      "$ROOT_DIR/PowerGridSawah-DEMO-v2.3.apk" \
      "$ROOT_DIR/PowerGridSawah-SiapPakai-v2.3.apk" \
      "$ROOT_DIR/PowerGridSawah-DEMO-v2.4.apk" \
      "$ROOT_DIR/PowerGridSawah-SiapPakai-v2.4.apk"

build_variant() {
  local variant="$1"
  local manifest="$2"
  local res_dir="$3"
  local assets_dir="$4"
  local out_apk="$5"
  local work="$BUILD_OUT/$variant"
  mkdir -p "$work/gen"

  echo "[3-5/5][$variant] Building $out_apk..."
  "$AAPT2" compile --dir "$res_dir" -o "$work/res.zip"
  "$AAPT2" link \
    -I "$PLATFORM_JAR" \
    --manifest "$manifest" \
    -A "$assets_dir" \
    --java "$work/gen" \
    -o "$work/unsigned-unaligned.apk" \
    "$work/res.zip"

  python3 - "$work/unsigned-unaligned.apk" "$BUILD_OUT/dex/classes.dex" <<'PY'
import sys, zipfile
apk_path, dex_path = sys.argv[1], sys.argv[2]
with zipfile.ZipFile(apk_path, "a") as zf:
    zf.write(dex_path, "classes.dex", compress_type=zipfile.ZIP_STORED)
PY

  "$ZIPALIGN" -p -f 4 "$work/unsigned-unaligned.apk" "$work/unsigned-aligned.apk"

  "$APKSIGNER" sign \
    --ks "$KEYSTORE" \
    --ks-key-alias "$KEY_ALIAS" \
    --ks-pass env:KEYSTORE_PASS \
    --key-pass env:KEY_PASS \
    --min-sdk-version 21 \
    --v1-signing-enabled true \
    --v2-signing-enabled true \
    --v3-signing-enabled true \
    --v4-signing-enabled false \
    --out "$out_apk" \
    "$work/unsigned-aligned.apk"

  "$APKSIGNER" verify --verbose --print-certs "$out_apk"
  "$ZIPALIGN" -c -p 4 "$out_apk"
}

build_variant "demo" "$APP_DIR/AndroidManifest.demo.xml" "$APP_DIR/res-demo" "$BUILD_OUT/demo/assets" "$ROOT_DIR/PowerGridSawah-DEMO-v2.5.apk"
build_variant "prod" "$APP_DIR/AndroidManifest.xml" "$APP_DIR/res" "$BUILD_OUT/prod/assets" "$ROOT_DIR/PowerGridSawah-SiapPakai-v2.5.apk"

echo "SUCCESS: Built both signed APKs (DEMO & SiapPakai)."
