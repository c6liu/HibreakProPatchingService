#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
LOCAL="$ROOT/local"
ANDROID_HOME="${ANDROID_HOME:-$HOME/Android/Sdk}"
NDK_VERSION="27.2.12479018"
SIGNER_SHA256="e1299fd6fcf4da527dd53735b56127e8ea922a321128123b9c32d619bba1d835"
DEFAULT_AOSP_HEADERS="$LOCAL/ir-hal-headers"
DEFAULT_SECILC="$LOCAL/selinux-prefix-3.11/usr/bin/secilc"
DEFAULT_SIGNER="$LOCAL/uber-apk-signer.jar"
DEFAULT_BUILD_PYTHON="$LOCAL/venv/bin/python"
AOSP_HEADERS="${AOSP_HEADERS:-$DEFAULT_AOSP_HEADERS}"
SECILC="${SECILC:-$DEFAULT_SECILC}"
APK_SIGNER_JAR="${APK_SIGNER_JAR:-$DEFAULT_SIGNER}"
HIBREAK_BUILD_PYTHON="${HIBREAK_BUILD_PYTHON:-$DEFAULT_BUILD_PYTHON}"
LOCAL_AOSP=$([[ "$AOSP_HEADERS" == "$DEFAULT_AOSP_HEADERS" ]] && echo true || echo false)
LOCAL_SECILC=$([[ "$SECILC" == "$DEFAULT_SECILC" ]] && echo true || echo false)
LOCAL_SIGNER=$([[ "$APK_SIGNER_JAR" == "$DEFAULT_SIGNER" ]] && echo true || echo false)
LOCAL_BUILD_PYTHON=$([[ "$HIBREAK_BUILD_PYTHON" == "$DEFAULT_BUILD_PYTHON" ]] && echo true || echo false)
CHECK_ONLY=false

usage() {
    cat <<'EOF'
Usage: tools/build/setup-build-host.sh [options]

Prepare and verify the full release-build host toolchain in this checkout.

Options:
  --check      Check an existing setup without downloading or rebuilding.
  -h, --help   Show this help.

Configure host tools through PATH or environment variables such as CC, AR,
RANLIB, PKG_CONFIG, PYTHON, JAVA_HOME, ANDROID_HOME, SECILC and
HIBREAK_BUILD_PYTHON. No system package manager is invoked.
EOF
}

fail() {
    echo "ERROR: $*" >&2
    exit 1
}

while (($#)); do
    case "$1" in
        --check) CHECK_ONLY=true ;;
        -h|--help) usage; exit 0 ;;
        *) fail "Unknown option: $1" ;;
    esac
    shift
done

if ! $CHECK_ONLY; then
    mkdir -p "$LOCAL/bin"
fi

require() {
    command -v "$1" >/dev/null 2>&1 || fail "Missing command: $1"
}

require sha256sum
if $LOCAL_AOSP || $LOCAL_SECILC || $LOCAL_BUILD_PYTHON; then
    require git
fi
if ! $CHECK_ONLY && $LOCAL_SIGNER; then
    require curl
fi
if ! $CHECK_ONLY && { $LOCAL_SECILC || $LOCAL_BUILD_PYTHON; }; then
    require flex
fi

clone_tag() {
    local repository="$1" tag="$2" commit="$3" destination="$4"
    if $CHECK_ONLY; then
        [[ -d "$destination/.git" ]] || fail "Missing source checkout: $destination"
    elif [[ ! -d "$destination/.git" ]]; then
        git clone --depth 1 --branch "$tag" "$repository" "$destination"
    fi
    [[ "$(git -C "$destination" rev-parse HEAD)" == "$commit" ]] ||
        fail "Unexpected checkout revision for $destination; expected $commit"
}

if $LOCAL_AOSP; then
    clone_tag https://android.googlesource.com/platform/hardware/libhardware \
        android-12.0.0_r1 a8568d0d3478cf8b75b36f9c7bd584cce5cfbd5c \
        "$LOCAL/aosp-libhardware"
    clone_tag https://android.googlesource.com/platform/system/core \
        android-12.0.0_r1 1d37c4499249b17f143df12cebc5ee9ea3600ce3 \
        "$LOCAL/aosp-system-core"
fi
if $LOCAL_SECILC || $LOCAL_BUILD_PYTHON; then
    clone_tag https://github.com/SELinuxProject/selinux.git \
        3.11 2233a23a4d4f1bf29054037babec13f30d038e65 \
        "$LOCAL/selinux-3.11"
fi
if $LOCAL_BUILD_PYTHON; then
    clone_tag https://github.com/SELinuxProject/setools.git \
        4.7.1 b284eb69da6710b5dc80d62f389c78395e2bb918 \
        "$LOCAL/setools"
fi

if ! $CHECK_ONLY; then
    if $LOCAL_AOSP; then
        mkdir -p "$LOCAL/ir-hal-headers"
        ln -sfn ../aosp-libhardware/include/hardware "$LOCAL/ir-hal-headers/hardware"
        ln -sfn ../aosp-system-core/libcutils/include/cutils "$LOCAL/ir-hal-headers/cutils"
        ln -sfn ../aosp-system-core/libsystem/include/system "$LOCAL/ir-hal-headers/system"
    fi

    if $LOCAL_SIGNER && { [[ ! -f "$APK_SIGNER_JAR" ]] ||
            [[ "$(sha256sum "$APK_SIGNER_JAR" | cut -d' ' -f1)" != "$SIGNER_SHA256" ]]; }; then
        signer_tmp="$(mktemp "$LOCAL/uber-apk-signer.XXXXXXXX.jar")"
        curl --fail --location --output "$signer_tmp" \
            https://github.com/patrickfav/uber-apk-signer/releases/download/v1.3.0/uber-apk-signer-1.3.0.jar
        [[ "$(sha256sum "$signer_tmp" | cut -d' ' -f1)" == "$SIGNER_SHA256" ]] ||
            fail "Downloaded uber-apk-signer hash does not match 1.3.0"
        mv "$signer_tmp" "$APK_SIGNER_JAR"
    fi
fi

source "$ROOT/tools/build/build-tools-env.sh"

GCC="$(command -v "${CC:-cc}" 2>/dev/null || command -v gcc 2>/dev/null || true)"
PYTHON="$(command -v "${PYTHON:-python3}" 2>/dev/null || true)"
MAKE_COMMAND="$(command -v "${MAKE:-make}" 2>/dev/null || true)"
AR_COMMAND="$(command -v "${AR:-ar}" 2>/dev/null || true)"
RANLIB_COMMAND="$(command -v "${RANLIB:-ranlib}" 2>/dev/null || true)"
PKG_CONFIG="$(command -v "${PKG_CONFIG:-pkg-config}" 2>/dev/null ||
    command -v pkgconf 2>/dev/null || true)"
[[ -x "$GCC" ]] || fail "No working C compiler found; set CC"
[[ -x "$PYTHON" ]] || fail "No working Python 3 found; set PYTHON"
[[ -x "$MAKE_COMMAND" ]] || fail "No working GNU Make found; set MAKE"
[[ -x "$AR_COMMAND" ]] || fail "No ar utility found; set AR"
[[ -x "$RANLIB_COMMAND" ]] || fail "No ranlib utility found; set RANLIB"
if ! $CHECK_ONLY; then
    ln -sfn "$GCC" "$LOCAL/bin/cc"
fi
if $LOCAL_BUILD_PYTHON && ! $CHECK_ONLY; then
    if [[ -z "${PCRE_CFLAGS:-}" || -z "${PCRE_LDLIBS:-}" ]]; then
        [[ -x "$PKG_CONFIG" ]] || fail "Set PCRE_CFLAGS/PCRE_LDLIBS or provide pkg-config"
        PCRE_CFLAGS="-DUSE_PCRE2 -DPCRE2_CODE_UNIT_WIDTH=8 $($PKG_CONFIG --cflags libpcre2-8)"
        PCRE_LDLIBS="$($PKG_CONFIG --libs libpcre2-8)"
    fi
fi
PREFIX="$LOCAL/selinux-prefix-3.11"
SELINUX="$LOCAL/selinux-3.11"

if ! $CHECK_ONLY && { $LOCAL_SECILC || $LOCAL_BUILD_PYTHON; }; then
    "$MAKE_COMMAND" -C "$SELINUX/libsepol" -j2 \
        CC="$GCC" AR="$AR_COMMAND" RANLIB="$RANLIB_COMMAND"
    "$MAKE_COMMAND" -C "$SELINUX/libsepol" install \
        DESTDIR="$PREFIX" PREFIX=/usr LIBDIR=/usr/lib SHLIBDIR=/usr/lib \
        CC="$GCC" AR="$AR_COMMAND" RANLIB="$RANLIB_COMMAND"

    if $LOCAL_SECILC; then
        mkdir -p "$PREFIX/usr/bin"
        "$GCC" -D_GNU_SOURCE -D_FILE_OFFSET_BITS=64 \
            -I"$PREFIX/usr/include" -o "$PREFIX/usr/bin/secilc" \
            "$SELINUX/secilc/secilc.c" "$SELINUX/libsepol/src/libsepol.a"
    fi

    if $LOCAL_BUILD_PYTHON; then
        "$MAKE_COMMAND" -B -C "$SELINUX/libselinux/src" -j2 \
            CC="$GCC" AR="$AR_COMMAND" RANLIB="$RANLIB_COMMAND" \
            CPPFLAGS="-I$PREFIX/usr/include" CFLAGS='-O2 -fPIC' \
            DISABLE_FLAGS='-DNO_X_BACKEND -DNO_ANDROID_BACKEND -DDISABLE_RPM -DDISABLE_SETRANS' \
            DISABLE_X11=y PCRE_CFLAGS="$PCRE_CFLAGS" PCRE_LDLIBS="$PCRE_LDLIBS"

        "$PYTHON" -m venv "$LOCAL/venv"
        "$LOCAL/venv/bin/pip" install --upgrade pip setuptools 'Cython>=0.29.14'
        env CC="$GCC" USERSPACE_SRC="$SELINUX" \
            "$LOCAL/venv/bin/pip" install --force-reinstall --no-deps "$LOCAL/setools"
    fi
fi

source "$ROOT/tools/build/build-tools-env.sh"

for tool in "$PYTHON" java keytool gradle adb fastboot debugfs e2fsck \
        resize2fs dumpe2fs mke2fs readelf shellcheck "$GCC" "$SECILC"; do
    require "$tool"
done

java_major="$(java -version 2>&1 | sed -n 's/.*version "\([0-9][0-9]*\).*/\1/p' | head -1)"
[[ "$java_major" =~ ^[0-9]+$ && "$java_major" -ge 21 ]] ||
    fail "Java 21 or newer is required"
[[ -x "$ANDROID_NDK_HOME/toolchains/llvm/prebuilt/linux-x86_64/bin/aarch64-linux-android30-clang" ]] ||
    fail "Missing Android NDK $NDK_VERSION"
[[ -f "$ANDROID_HOME/platforms/android-37.0/android.jar" ]] ||
    fail "Missing Android platform 37.0"
[[ -x "$ANDROID_HOME/build-tools/36.0.0/aapt2" ]] ||
    fail "Missing Android build tools 36.0.0"
for header in hardware/consumerir.h hardware/hardware.h; do
    [[ -f "$AOSP_HEADERS/$header" ]] || fail "Missing AOSP header: $header"
done
"$HIBREAK_BUILD_PYTHON" -c 'from setools import SELinuxPolicy, TERuleQuery'
signer_version="$(java -jar "$APK_SIGNER_JAR" --version 2>&1)"
[[ "$signer_version" == "Version: 1.3.0" ]] ||
    fail "uber-apk-signer 1.3.0 is required"

probe_dir="$(mktemp -d)"
trap 'rm -rf -- "$probe_dir"' EXIT
cat > "$probe_dir/policy.cil" <<'EOF'
(type kernel_t)
(user u)
(role r)
(roletype r kernel_t)
(userrole u r)
(sensitivity s0)
(sensitivityorder (s0))
(category c0)
(categoryorder (c0))
(sensitivitycategory s0 (c0))
(level l (s0 (c0)))
(levelrange lr (l l))
(userlevel u l)
(userrange u lr)
(class file (read))
(classorder (file))
(allow kernel_t kernel_t (file (read)))
(sid kernel)
(sidorder (kernel))
(sidcontext kernel (u r kernel_t lr))
(policycap functionfs_seclabel)
EOF
(
    cd "$probe_dir"
    "$SECILC" policy.cil -o policy.bin
)

echo "Build host ready."
echo "Source: tools/build/build-tools-env.sh"
