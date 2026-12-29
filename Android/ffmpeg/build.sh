#!/usr/bin/env bash
# Build the LGPL FFmpeg that the Android app bundles: arm64-v8a, shared
# libraries, plus the ffmpeg and ffprobe programs renamed lib*_exec.so so
# the APK installer puts them in the app's executable native library folder.
# Output: Android/ffmpeg/out/arm64-v8a/. Nothing here is committed.
set -euo pipefail

VERSION=9.1
SHA256=1a4d394ae63d190a526cd052eb4415c156b5c5e2df37efab41a7de0b8fde2433
URL="https://ffmpeg.org/releases/ffmpeg-$VERSION.tar.xz"
API=29
NDK_VERSION=30.0.16248370

here="$(cd "$(dirname "$0")" && pwd)"
src="$here/src"
out="$here/out/arm64-v8a"
stamp="$here/out/.stamp"
want="$(sha256sum "$0" | cut -d' ' -f1)"

if [[ -f "$stamp" && "$(cat "$stamp")" == "$want" && -f "$out/libffmpeg_exec.so" ]]; then
  echo "FFmpeg $VERSION already built in $out"
  exit 0
fi

sdk="${ANDROID_HOME:-${ANDROID_SDK_ROOT:-$HOME/Android/Sdk}}"
ndk="${ANDROID_NDK_HOME:-$sdk/ndk/$NDK_VERSION}"
bin="$ndk/toolchains/llvm/prebuilt/linux-x86_64/bin"
[[ -x "$bin/aarch64-linux-android$API-clang" ]] || { echo "NDK $NDK_VERSION not found at $ndk" >&2; exit 1; }

mkdir -p "$src"
tarball="$src/ffmpeg-$VERSION.tar.xz"
if [[ ! -f "$tarball" ]] || ! echo "$SHA256  $tarball" | sha256sum -c --status; then
  curl -fL --retry 3 -o "$tarball.part" "$URL"
  mv "$tarball.part" "$tarball"
fi
echo "$SHA256  $tarball" | sha256sum -c --quiet

tree="$src/ffmpeg-$VERSION"
rm -rf "$tree" "$here/out"
tar -C "$src" -xf "$tarball"

flags=(
  --prefix="$src/install"
  --target-os=android --arch=aarch64 --cpu=armv8-a --enable-cross-compile
  --cc="$bin/aarch64-linux-android$API-clang"
  --cxx="$bin/aarch64-linux-android$API-clang++"
  --ar="$bin/llvm-ar" --nm="$bin/llvm-nm" --ranlib="$bin/llvm-ranlib"
  --strip="$bin/llvm-strip"
  --enable-shared --disable-static --enable-pic
  --enable-jni --enable-mediacodec
  --disable-doc --disable-debug --disable-network
  --disable-vulkan --disable-ffplay --disable-sdl2 --disable-xlib --disable-libxcb
  --disable-avdevice
)
echo "configure ${flags[*]}"
(cd "$tree" && ./configure "${flags[@]}" > "$src/configure.log")

# LGPL only: refuse a build that turned on GPL or nonfree parts.
grep -q '^#define CONFIG_GPL 0' "$tree/config.h" || { echo "GPL enabled; refusing" >&2; exit 1; }
grep -q '^#define CONFIG_NONFREE 0' "$tree/config.h" || { echo "nonfree enabled; refusing" >&2; exit 1; }

make -C "$tree" -j"$(nproc)" > "$src/make.log"
make -C "$tree" install > /dev/null

mkdir -p "$out"
for lib in avcodec avformat avfilter avutil swscale swresample; do
  "$bin/llvm-strip" -o "$out/lib$lib.so" "$src/install/lib/lib$lib.so"
done
"$bin/llvm-strip" -o "$out/libffmpeg_exec.so" "$src/install/bin/ffmpeg"
"$bin/llvm-strip" -o "$out/libffprobe_exec.so" "$src/install/bin/ffprobe"
echo "$want" > "$stamp"
ls -la "$out"
