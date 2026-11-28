# Stock per-layer refresh command trace

Offline analysis on 2026-11-28 of the user's HiBreak Pro 3.1.6 backup.
The backup was not modified and no commands were sent to the phone.
This establishes a stock command path, not physical waveform behavior or
compatibility with a GSI compositor.

## Inputs and method

Extracted `system_a` with the locally signature-verified Arch `android-tools`
package's AOSP `lpunpack`. Read files with `debugfs`; inspected DEX instructions,
ELF symbols, AArch64 instructions, vtables, and Android-packed relocations.
Proprietary binaries and disassembly remain in ignored `local/stock-trace/`;
they are not included in the repository.

The vendor image SHA-256 is
`6ba5354d8bcd1b1b91cfc79c3cbe148ddd31df706e0aa6c6e03191f9dcff24ff`.
Extracted file identities:

| Stock file | SHA-256 |
|------------|---------|
| `/system/framework/framework.jar` | `e7da2aa27e2161021dc5703afbd7304f8983973c99eca8322b766b49501b457a` |
| `/system/framework/xrz.framework.server.jar` | `56f78432e50f0f58883d313e44f58f746aa20ab0763d2f7539ad70b34ff10a09` |
| `/system/lib64/libXrzFramework_runtime.so` | `9c82f344e4db0fc994e7b5ae3db8c70c57cdde0626d036a68b5d828730c83fd3` |
| `/system/lib64/libgui.so` | `38c1fcfae094dee5580d63377cdf587fc415327800a276d589bb1617a541290e` |
| `/system/bin/surfaceflinger` | `aae0bc0fb730d07fd0ad485e57e60daba17ea2a13fa0488df7c5e8841ce6e9ca` |
| `/vendor/bin/hw/android.hardware.graphics.composer@2.3-service` | `8b374ce789f2df7eb5e205e5b329e984e1643c78287a97120670bf7869265818` |
| `/vendor/lib64/hw/hwcomposer.mt6877.so` | `7e2c21f74fdc7d0bdfca45614d0ff25b559717cc007eb7a5cd4b8c6a0a9c4c4e` |

## Framework and Binder boundary

`DisplayPolicyController` passes a policy's package name and integer mode to
`XrzEinkManagerInternal.setLayerRefreshMode(String, int)`.
In `framework.jar`'s `classes5.dex`, this method directly calls
`nativeSetLayerRefreshMode(String, int)`; the inspected instruction offset is
`0x0ca4e4`. These methods are hidden APIs, not an ordinary application API.

The stock JNI library imports
`android::SurfaceComposerClient::setLayerRefreshMode(String8 const&, unsigned int)`.
The JNI call at ELF address `0x3fd0` forwards the string and 32-bit mode.
In stock `libgui.so`, the client function starts at `0x10aa70` and uses
`ComposerServiceAIDL`, forwarding to `remoteSetLayerRefreshMode`.

The generated Binder proxy starts at `0x129050` and sends:

1. The SurfaceComposer AIDL interface token.
2. The name, serialized with `Parcel::writeUtf8AsUtf16`.
3. One `Parcel::writeInt32` mode word.

It uses transaction **62 (`0x3e`)**, synchronous flags **0**, then reads a
Binder status and integer return value. The stock server's transaction-62
case is at `0x304e58`, corroborating the proxy. This transaction number belongs
to this exact stock interface; it must not be sent to arbitrary GSIs.

## SurfaceFlinger layer selection

The stock handler around `0x273f70` constructs these prefixes for a supplied
package/name `P`:

```text
P/
SurfaceView - [P/
HandwrittenView Background - [P/
HandwrittenView - [P/
Splash Screen P/
```

Its layer callback at `0x288e70` uses `String8::find(prefix, 0)` and accepts
matches at offset zero. It writes the requested mode to the matching layer's
32-bit field at object offset `0x2604`. That offset is a build-specific object
layout, not a supported external ABI.

Frame-state preparation reads that field at `0x1f4800`. Values **0 and -1**
take a fallback path; other overrides are combined with selected existing
layer bits before writing the output state at offset `0x2e8`. Thus the raw
Java request is not necessarily the final unmodified HWC mode word.
The output path reads this state at `0x2e5fd4` and calls the HWC layer's
refresh setter through its virtual interface.

## Composer command format

The stock compositor command writer at `0x1ad6f0` selects the display and layer,
then emits a 32-bit command queue header **`0x08000001`**, followed by **one
32-bit mode word**. The header is constructed at `0x1ad73c` / `0x1ad744`, and
the mode payload is stored at `0x1ad768`.

The vendor composer service parser at `0x128e4` / `0x128e8` separates the
low 16-bit payload length from the high 16-bit opcode. Its refresh branch at
`0x14210` recognizes **`0x08000000`**, requires length **1**, reads the mode,
and forwards it with the currently selected 64-bit display and layer IDs.

Conceptual command queue, with each item a 32-bit word:

```text
0x00000002, display_id_low, display_id_high
0x00010002, layer_id_low,   layer_id_high
0x08000001, mode_bits
```

This is a vendor extension to the composer command stream, **not** a gralloc
metadata key, SurfaceFlinger transaction 71, or a `composer_ext` service call.
The standard composer-service transport carries the command queue.

## HWC consumer and flags

The composer service obtains **`hwc2_device_t::getFunction(71)`** during
initialization (`0xdb20`), storing the function pointer in its HAL wrapper.
The wrapper at `0xaa34` passes:

```text
device pointer, uint64 display ID, uint64 layer ID, int32 mode bits
```

Vendor `hwcGetFunction` maps descriptor 71 to the wrapper at `0x71de8`, which
dispatches through mediator vtable offset `0x1e0` to
`HWCMediator::layerStateSetRefreshMode` at `0x83d10`.
That function looks up the display and layer and calls
`HWCLayer::setRefreshMode` at `0xd4634`.
The setter stores the complete 32-bit value at layer offset `0xdfc` and marks
a state-change bit when the value changes. The setter's internal `0x20000`
dirty bit is not evidence of the public `FORCE_REFRESH` flag's meaning.

`CommitPolicy::checkLayersAndSetCommitInfo` reads the mode at `0xeec98` and
explicitly tests these documented bits:

| Flag | Evidence |
|------|----------|
| `OVERLAY` (`0x02000000`) | Mask/test at `0xeecc0` and `0xeed70`. |
| `HOME` (`0x00080000`) | Mask at `0xeecc8`, propagated into commit state at `0xeecfc`. |
| `SURFACEVIEW` (`0x00010000`) | Conditional branch on bit 16 at `0xeed04`. |
| `HANDWRITTEN` (`0x00040000`) | Conditional branch on bit 18 at `0xeed08` and extraction at `0xeedc8`. |

This proves the vendor consumes at least these flags. It does not establish
the semantics of every listed effect, valid combinations, 256 physical gray
levels, or the final kernel ioctl layout. Those require further tracing and
physical validation.

## Consequences for GSI integration

The inspected RestlessOS `17.0.0-202611021750` `libgui.so` exports neither
stock refresh method. Retaining the vendor partition therefore does not
retain the stock framework/client/command-writer integration.

A port needs package-to-layer policy, mode propagation through compositor
output state, the custom command writer, and compatible layer/display IDs.
The vendor service and HAL already provide the receiving side on this backup.
An application cannot reproduce this path by setting a global property alone.

Flag consumption does **not** prove GPU composition is unnecessary. The stock
compositor supplies vendor-specific state that a GSI may omit, while the
current GPU workaround addresses observed composition/display failures.
The vendor HWC still presents the GPU-composed client target; disabling
hardware overlays does not remove the HAL entirely. Per-layer hints can lose
their useful granularity when multiple app layers are merged into that target.

Keep the known-working GPU path until a ported command path has been compared
with hardware overlays enabled, including boot/setup, text, keyboard, video,
sleep/wake and AOD. This trace alone is not a reason to change the phone's
composition setting.