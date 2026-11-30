# Post-install verification

Use these checks after installing an image. Host tests and historical reports
do not replace checks on the physical phone.

## HiBreak action and overlay update

On 2026-11-11, the user reported that the updated overlay, screen-off actions,
and app/shortcut assignments work on the HiBreak. ADB subsequently confirmed
that the then-active system APK matched the supplied release APK
byte-for-byte. That check predates the package/daemon identity rename and
AppCompat icon-tint changes; it does not validate the current build.
This is a successful user-reported device check, not an
independent exhaustive test of every gesture, shortcut provider, permission
state, or lock-screen condition; use the remaining checks below for broader
release validation. The subsequent removal of modern launcher shortcuts
requires a fresh device check.

### Setup and input

Press Power right after the Bigme logo flashes, wait for boot, open **Eink
Settings**, enable **Eink Accessibility Service**, and allow **Display over
other apps**. When crossing the package-identity rename, configure preferences
again; old app data and bindings are not migrated automatically. See the
[migration notes](../install/update.md#one-time-app-and-daemon-identity-migration).

Top/bottom customization buttons have separate
single/double/long-press mappings, including screen-off mappings.
With the accessibility service enabled, internal `madev` fingerprint-sensor F9
touch and F7 touch-and-hold events are consumed without running a custom-button
action. Verify that neither reaches the focused app, while pressing Power still
locks/wakes the phone and fingerprint unlocking still works. A USB/Bluetooth
keyboard must retain F7, F9, F1/F2 and other keys; side-button scan-code handling
is restricted to the internal `mtk-kpd` device.

### Appearance and layout

Settings and the floating menu use standard Material 3 widgets and system
dynamic colors in light/dark mode. Check text contrast, selected refresh-mode
highlighting, all three switches, frontlight sliders, dialogs, and back
navigation on the physical e-ink panel after updating the source-built APK.
Check the settings/close icons and all frontlight icons for visible,
theme-appropriate tints in both light and dark mode. Cool indicators should
use **mode_cool** and warm indicators **sunny**.

Rotate with the popup open and closed, with gesture navigation and three-button
navigation. It should stay inside system bars/cutouts, remain centred and no wider
than 640 dp, and scroll to all controls in landscape without resetting their values.
Rotate again while a settings choice dialog is open; its selection should survive,
and Back/cancel must leave the saved value unchanged.

With **Force accent color** off, confirm the shade and scheme controls are
disabled and service startup does not replace Android's current palette.
Enable it and try all five gray presets, including black and white. Select
**Custom gray**: its thin Material slider should appear with a black-to-white
gradient, no tick marks/end stops, and a live hex readout. Touch drags should
apply on release; accessibility changes should apply immediately. Rotate after
saving and check that the custom shade and preset are retained. Switching the
override off must leave the current Android palette in place, not restore or
apply a different one; re-enabling it should apply the saved shade.

### Frontlight controls

At the temperature slider's centre the label should be 50%, not a neutral-white label.
With **Use Android brightness for frontlight** on (the default), check that the system
slider, auto-brightness and an app brightness override (e.g. a reader) change
the frontlight, that the popup shows combined brightness and temperature sliders, that it
snaps to the neutral-white stop, that moving
it keeps brightness steady at medium brightness, and that turning the switch
off restores the previous cold/warm values. `adb logcat -s DisplayBrightness`
reports if the app fell back to the slider-only setting.

Drag the popup brightness slider and check that output changes before release,
Android's saved brightness updates, and auto-brightness remains in its previous
mode (test both enabled and disabled). While dragging, delayed Android brightness
events must not move the thumb or override the live output. Later auto-brightness
adjustments should still take effect. Check the independent cold/warm sliders for
approximately even perceived brightness steps, including off and full output.

In a dark room, sweep each brightness slider (combined, cold and warm) slowly
from off to full. Relative light changes should feel consistent throughout,
with no curve joins at 40% or 60%. Off-to-minimum remains a physical step;
native integer rounding can leave roughly the first 0.2% of popup travel off.
The first non-off Android setting (2) should reach code 1 on both channels
at neutral white. Repeat with Android's system slider in native mode: its
lowest settings should be dim and step finely, not double per step.

After booting the rebuilt image, check
`adb shell getprop sys.brightness.disable_gamma_conversion` returns `true`.
In manual mode without an app override or screen dimming, set the system
slider near 25%, 50% and 75%, then reopen the popup: its combined slider should
show approximately the same position. Move the popup slider to those positions
and reopen the system slider to check the reverse direction. Saved integer
settings should be about 65, 128 and 192, respectively. Allow for rounding
and the native slider's track padding. The property is read once by the
tested System UI; changing it after startup does not update the existing
process. No System UI restart or reboot is performed by the builder.
Intermediate light levels no longer match the
previous build. Compare popup combined and independent sliders at matching
percentages: they should follow the same relative curve, allowing for the
native cap, mixing and rounding.

After releasing the popup brightness slider, wait for Android display events
and reopen the popup: it must not return to the previous brightness. Compare
`adb shell settings get system screen_brightness` with the display service's
cached brightness; the obsolete `screen_brightness_float` setting is not authoritative.
For manual brightness without dimming or an app override, the expected linear
value is approximately `(screen_brightness - 1) / 254`, clamped to 0–1.
Light output follows the shared exponential curve rather than this linear
value. The native popup percentage is this normalized value times 100, not
the saved integer divided by 255. Inspect the authoritative values with:

```bash
adb shell settings get system screen_brightness_mode
adb shell settings get system screen_brightness
adb shell dumpsys display | grep -E 'mCachedBrightnessInfo\.(adjustedBrightness|brightness)='
```

Repeat with auto-brightness enabled: its mode must remain enabled, but later
automatic changes may legitimately move the slider. Test a rapid drag followed
by release without moving the thumb again, then change temperature and rotate
or reopen the popup. The released brightness must not revert merely because
a stale display event arrived during the drag. Allow for integer rounding.

### Boot brightness

For boot-brightness verification, select a manual brightness and record both
Android values above. After a separately authorized reboot, inspect the
physical frontlight **before touching any sliders or cycling the screen**.
It should match the pre-reboot level while the saved brightness and
automatic/manual mode remain unchanged. Repeat in independent-channel mode.
With auto-brightness enabled, the mode must remain enabled, but the effective
level may legitimately change. If the physical output is wrong despite
correct Android values, record that mismatch first; screen off/on was a
confirmed workaround on the earlier build. Host reapply tests do not prove
the physical boot fix.

For wake restoration, test both native and independent modes across repeated
sleep/wake cycles. The service reapplies the current brightness immediately,
then after 500 ms and 1500 ms; a new sleep or service shutdown cancels retries.
Observe the actual LEDs, including a brightness change during the retry window.

### App and shortcut actions

The Apps and Shortcuts picker supports search and preserves the current
assignment when cancelled. Only app-provided shortcut configuration is
supported; modern launcher shortcuts are not listed or launched.
Screen-off app/shortcut launches wake the display without bypassing the
lock screen. Screen-off Clear Screen is removed, with existing assignments
migrated to Nothing. The overlay's top-right X closes it.

On Android 16, noninteractive keys may be dropped before reaching accessibility.
The root daemon therefore monitors the HiBreak's `mtk-kpd` side-key events without
grabbing the input device and forwards them to a receiver restricted to senders
with `INJECT_EVENTS`. The app accepts the bridge only for gestures starting with
the screen off; normal accessibility input continues to handle screen-on gestures.
Both the updated APK **and daemon** are required, so install this fix with an image
update, not just an APK update. Launching an app wakes the display but does not
bypass a secure lock screen.

### Service and display diagnostics

For a separate GC16 experiment, create a diagnostic image from a successfully
built enforcing release image:

```bash
python3 tools/image/add-gc16-diagnostic.py "$IMAGE" build/HiBreakPro-gc16-diagnostic.img
```

This image adds an ADB-accessible debug trigger and must not be distributed as a
release. It retains the input APK and its signature; build a new release first
if testing source changes. After an explicitly authorized flash, with the
display awake and a safe test image visible, arm a one-shot GC16 request:

```bash
adb shell setprop debug.hibreak.gc16_test 1
```

The request does not itself force a compositor frame. Make a visible change and
observe the physical panel; then clear any unconsumed request:

```bash
adb shell setprop debug.hibreak.gc16_test 2
adb logcat -d -s init:I '*:S'
```

Do not arm the request while the display is off. A successful property write or
screenshot does not prove that the composer accepted GC16 or that the panel
updated. Use the regular release image to remove the debug hook after testing.

```bash
adb devices
adb shell getprop sys.boot_completed
adb shell pm path com.lmqr.eink_settings
adb shell getprop init.svc.eink_server
adb shell getprop debug.sf.enable_gl_backpressure
adb shell getprop debug.sf.enable_hwc_backpressure
adb shell dumpsys SurfaceFlinger | grep 'h/w composer disabled'
adb logcat -d -s hibreak-display EinkDaemon
tools/device/collect-diagnostics.sh build/diagnostics-after-boot
```

Expect boot completion `1`, the APK at
`/system/priv-app/EinkSettings/HiBreakEink.apk`, daemon state `running`,
both backpressure properties `false`, and disabled HWC. The daemon should
remain running; the display-helper init oneshot services normally show
`stopped` **after successful completion**;
inspect logs, not that state alone. A running daemon also does not prove that
the app can send commands or that the panel responds.

Eink Settings is a persistent system app: `adb install` fails with
"persistent app, not updateable". Update it by building and flashing a new image.

### Check for an APK override

If the popup still shows the old order after flashing, check the active APK:

```bash
adb shell pm path com.lmqr.eink_settings
```

A `/data/app/` path means an older installed update overrides the system copy.
After confirming the new image contains the corrected app, remove only that
package's update (this may reset app preferences):

```bash
adb shell cmd package uninstall-system-updates com.lmqr.eink_settings
adb shell pm path com.lmqr.eink_settings
```

The path should now be `/system/priv-app/EinkSettings/HiBreakEink.apk`.
Check accessibility and overlay permissions again. The popup order is
**HD, Regal, Fast, Extreme, Hyper**.

Do not assume a successful package install proves mode speed or AOD appearance.
Test a selected mode, lock/unlock, and inspect the physical panel. See
[Findings](../research/README.md) for unsupported controls and the boot power-button issue.

## XRZ v2 overlay

If the image includes XRZ v2, follow its
[label and log checks](../build/xrz-overlay.md). Confirm SELinux remains
enforcing and check all four exact property labels. Do not interpret blank
shell `getprop` values as missing properties: the shell lacks read access on
the inspected build.

The [first v2 device snapshot](../research/display/xrz-graphics-policy.md#first-on-device-v2-check-2026-11-04)
confirmed the labels and loaded composer permissions, with no retained
composer crash or framework restart. It did not establish successful property
writes or stability across repeated sleep/wake and scrolling tests.

## Migration verification status

The default release builder includes the init e-ink bridge and enforcing
migrations for the HiBreak daemon and display/AOD helpers. Device checks and
reported results are summarized in the
[build and device-verification guidance](../build/build-image.md#init-bridge-and-enforcing-migrations).

The user reported that the migration test images and all features work. These
reports were not accompanied by a complete log set or regression matrix, so
they are useful device evidence, not independent confirmation of every
hardware path. The tested defaults are limited to the documented GSI/vendor
image pair. Upstream PHH services remain outside the migrations, and the PHH
root domain remains permissive; neither the policy reduction nor the enforcing
migrations are a claim that the full upstream policy is hardened or free of
existing neverallow diagnostics.
