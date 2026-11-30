#!/usr/bin/env bash

# Source this file after running setup-build-host.sh.
HIBREAK_TOOLS_ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)
HIBREAK_DEFAULT_BUILD_PYTHON="$HIBREAK_TOOLS_ROOT/local/venv/bin/python"
HIBREAK_BUILD_PYTHON_VALUE="${HIBREAK_BUILD_PYTHON:-$HIBREAK_DEFAULT_BUILD_PYTHON}"
HIBREAK_ANDROID_HOME="${ANDROID_HOME:-${ANDROID_SDK_ROOT:-$HOME/Android/Sdk}}"
HIBREAK_PKG_CONFIG="${PKG_CONFIG:-$(command -v pkg-config 2>/dev/null || command -v pkgconf 2>/dev/null || true)}"

export ANDROID_HOME="$HIBREAK_ANDROID_HOME"
export ANDROID_SDK_ROOT="$HIBREAK_ANDROID_HOME"
export ANDROID_NDK_HOME="${ANDROID_NDK_HOME:-$HIBREAK_ANDROID_HOME/ndk/27.2.12479018}"
if [[ -n "${JAVA_HOME:-}" ]]; then
    export PATH="$JAVA_HOME/bin:$PATH"
fi
export AOSP_HEADERS="${AOSP_HEADERS:-$HIBREAK_TOOLS_ROOT/local/ir-hal-headers}"
export SECILC="${SECILC:-$HIBREAK_TOOLS_ROOT/local/selinux-prefix-3.11/usr/bin/secilc}"
export APK_SIGNER_JAR="${APK_SIGNER_JAR:-$HIBREAK_TOOLS_ROOT/local/uber-apk-signer.jar}"
export HIBREAK_BUILD_PYTHON="$HIBREAK_BUILD_PYTHON_VALUE"
export PATH="$HIBREAK_TOOLS_ROOT/local/bin:$HIBREAK_ANDROID_HOME/platform-tools:$HIBREAK_ANDROID_HOME/cmdline-tools/latest/bin:$PATH"
if [[ "$HIBREAK_BUILD_PYTHON_VALUE" == "$HIBREAK_DEFAULT_BUILD_PYTHON" ]]; then
    export LD_LIBRARY_PATH="$HIBREAK_TOOLS_ROOT/local/selinux-prefix-3.11/usr/lib:$HIBREAK_TOOLS_ROOT/local/selinux-3.11/libselinux/src:$HIBREAK_TOOLS_ROOT/local/selinux-3.11/libsepol/src${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
    if [[ -n "${PCRE2_LIBDIR:-}" ]]; then
        export LD_LIBRARY_PATH="$LD_LIBRARY_PATH:$PCRE2_LIBDIR"
    elif [[ -x "$HIBREAK_PKG_CONFIG" ]]; then
        HIBREAK_PCRE2_LIBDIR="$($HIBREAK_PKG_CONFIG --variable=libdir libpcre2-8 2>/dev/null || true)"
        if [[ -n "$HIBREAK_PCRE2_LIBDIR" ]]; then
            export LD_LIBRARY_PATH="$LD_LIBRARY_PATH:$HIBREAK_PCRE2_LIBDIR"
        fi
    fi
fi

unset HIBREAK_TOOLS_ROOT HIBREAK_DEFAULT_BUILD_PYTHON HIBREAK_BUILD_PYTHON_VALUE
unset HIBREAK_ANDROID_HOME HIBREAK_PKG_CONFIG HIBREAK_PCRE2_LIBDIR
