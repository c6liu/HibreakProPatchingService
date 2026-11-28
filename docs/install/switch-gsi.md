# Switching GSIs

**Plan to erase all data.** Back up personal files and download/check a
prebuilt image, or build the desired GSI.
If slot A is already prepared, its vbmeta is configured and its stock
`product`/`system_ext` are already deleted, do not repeat those operations.
Set `IMAGE` to the checked final image. Verify the image, enter fastbootd, and
confirm the selected slot:

```bash
e2fsck -fn "$IMAGE"
adb reboot fastboot
fastboot getvar is-userspace
fastboot getvar current-slot
```

Expect `yes` and `a`. Run one of the following routes. In both routes, ADB only
enters fastbootd; the `fastboot` command performs the system-image transfer.

## Project helper route

Preview the destructive actions first:

```bash
tools/device/flash-system.sh "$IMAGE" a --wipe-data
```

Inspect the image path, slot and wipe, then execute:

```bash
tools/device/flash-system.sh "$IMAGE" a --wipe-data --flash
```

## Native ADB/fastboot route

Run these commands one at a time from fastbootd. Stop immediately on any
error. `fastboot -w` runs in the bootloader because fastbootd cannot wipe
userdata on this phone:

```bash
fastboot flash system_a "$IMAGE"
fastboot reboot bootloader
fastboot getvar is-userspace
fastboot -w
fastboot reboot
```

Before `fastboot -w`, expect `is-userspace: no`. Do not retry `adb reboot
fastboot` after the system flash; stay in the bootloader and resolve any wipe
failure before rebooting.

## Recovery factory reset after switching

On one HiBreak Pro, switching GSIs repeatedly reached recovery's "Can't load
Android system" prompt even after the helper's `--wipe-data` / bootloader
`fastboot -w` completed successfully. Selecting recovery's **Factory data
reset** allowed the new GSI to boot. A successful fastboot wipe is therefore
not sufficient evidence of a usable clean installation on this device.

If this happens, first confirm the complete system flash succeeded, then use
**Factory data reset** at the recovery prompt and reboot. This erases shared
userdata for both slots. Do not reset or reboot after a failed or incomplete
system flash. The reason recovery's reset succeeds where the fastboot wipe
does not has not been established; do not erase `metadata` or other partitions
as a guessed fix.

**Press Power after reboot**, then repeat [first-boot setup](first-boot-setup.md).
