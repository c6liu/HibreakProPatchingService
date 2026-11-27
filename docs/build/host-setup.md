# Set up a build computer

Read the command rules and USB notes in
[Prepare your Linux computer](../install/prepare-computer.md) and clone the
repository as described there. The project does not require a particular
Linux package manager. Provision the tools with your distribution, a tool
manager, a local SDK, or explicit paths.

## Provision host tools

Provide these commands through `PATH`:

- Linux x86-64, Bash and coreutils; `git`, `curl`, `sha256sum`, `unzip`.
- Python 3.10 or newer with `venv` support; `PYTHON` may name an exact executable.
- Java 21 or newer with `keytool`; set `JAVA_HOME` when Java is not on `PATH`.
- Gradle, `cc`, `ar`, `ranlib`, `make`, `flex`, `readelf` and `shellcheck`.
- e2fsprogs: `debugfs`, `e2fsck`, `resize2fs`, `dumpe2fs`, `mke2fs`.
- Android SDK platform-tools: `adb` and `fastboot`.
- PCRE2 development files and either `pkg-config`/`pkgconf`, or explicit
  `PCRE_CFLAGS` and `PCRE_LDLIBS`.

Java must be 21 or newer. The C compiler, GNU Make and binutils commands can
be selected without changing a system default:

```bash
export CC=/path/to/cc
export AR=/path/to/ar
export RANLIB=/path/to/ranlib
export MAKE=/path/to/make
export PYTHON=/path/to/python3
export JAVA_HOME=/path/to/jdk
export PATH="$JAVA_HOME/bin:$PATH"
```

The default source APK build also needs the Android SDK packages listed in
[Download build tools and input images](inputs.md#source-apk-prerequisites):
platform 37.0, build tools 36.0.0, platform-tools and NDK
27.2.12479018. Select the SDK and NDK with paths rather than installation
method:

```bash
export ANDROID_HOME=/path/to/android-sdk
export ANDROID_NDK_HOME="$ANDROID_HOME/ndk/27.2.12479018"
```

Enough disk space is required for the original GSI, a second full image and
temporary files: allow at least 10 GiB free or 40 GiB when retaining backups.
No root access or host mounting is needed to build an image.

## Prepare the pinned project tools

From the repository root, let the setup script download only the pinned AOSP,
SELinux and signing inputs and build the project-local SELinux 3.11/SETools
runtime:

```bash
tools/build/setup-build-host.sh
source tools/build/build-tools-env.sh
tools/build/setup-build-host.sh --check
```

The script is idempotent and does not invoke a system package manager. It
refuses unexpected source revisions and verifies the signer download hash.
Host compiler, Java, Gradle, Android SDK and system-library packages remain
under the user's control.

To supply existing tools instead, set paths before running setup or preflight:

```bash
export AOSP_HEADERS=/path/to/android-12-headers
export SECILC=/path/to/secilc-3.11-or-newer
export APK_SIGNER_JAR=/path/to/uber-apk-signer.jar
export HIBREAK_BUILD_PYTHON=/path/to/python-with-setools

tools/build/setup-build-host.sh --check
source tools/build/build-tools-env.sh
```

External `secilc` is tested with a policy using `functionfs_seclabel`, which is
required by recent Android GSIs. The Python selected by
`HIBREAK_BUILD_PYTHON` must import SETools; adding a package to another Python
interpreter does not satisfy this check.

Keep device-specific inputs and signing identity in an untracked file such as
`local/build-inputs.sh`. Store only paths, alias and public certificate
fingerprint there; never store keystore passwords. Then export `BASE`, `VENDOR`
and, for source APK release signing, all three `APK_RELEASE_*` variables.

Run build commands from the repository root. The
[unified release builder](build-image.md) accepts `--ndk` and `--secilc`, or
reads `ANDROID_NDK_HOME` and `SECILC`; it does not install host tools or accept
passwords on the command line.
