# Switching GSIs

This page covers both a single-image GSI and recovery or migration to a full
device ROM. A full ROM may require its own vendor, boot and verification
images; do not assume the GSI's stock-vendor instructions apply to it.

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

## Interrupted flash

If any partition flash fails, **do not reboot, change slots, wipe data, or
retry blindly**. Keep the phone in its current fastboot mode, check the exact
error and partition state, and keep the original stock backup and last working
image available. In WSL, a mode change can require reattaching the USB device
with `usbipd` before `fastboot devices` sees it again.

If an attempt to install another ROM stopped after flashing only `system_a`,
and the original vendor, boot and vbmeta for the previously working GSI are
still installed, restoring that GSI's checked system image is a possible
recovery path. It does not wipe userdata, but successful boot and data
compatibility are not guaranteed. Verify the current slot and that the phone is
in fastbootd before flashing; use the [same-GSI update](update.md) procedure.
If vendor, boot, vbmeta, or other partitions have already changed, stop and
identify the complete state rather than restoring only `system_a`.

## Full device ROMs

Before switching, read the ROM author's instructions and confirm the exact
model, hardware region, firmware and bootloader requirements. A model code alone
does not establish the region; a vendor fingerprint identifies installed
firmware, not necessarily the device's sales region. A ROM that bundles vendor
or boot images changes more than a GSI, and its own recovery and signing
requirements take precedence. Check hashes, keep your original backup offline,
and expect a data wipe. Never flash another region's vendor or boot images
without confirming compatibility.

The first GSI install in this guide removes `system_ext_a` and `product_a` to
make room. A full-ROM installer may assume those logical partitions already
exist. One observed installer flashed `system_a` successfully but then failed
on `system_ext_a` with `No such file or directory`; retrying it unchanged does
not recreate the partitions. Fastboot's `Invalid sparse file format at header
magic` message by itself can be harmless when sending a raw image; a failed
`Writing` operation is not.

If the ROM author confirms the required partition layout, the two names are
verified absent, the active slot is `a`, and the ROM's `system_ext.img` and
`product.img` are **raw ext4 images**, fastbootd can recreate them. Run from
the ROM's image directory, one command at a time; stop if any step fails:

```bash
fastboot devices
fastboot getvar is-userspace
fastboot getvar current-slot
fastboot getvar is-logical:system_ext_a
fastboot getvar is-logical:product_a
```

Expect `is-userspace: yes`, `current-slot: a`, and partition-not-found results
for both names. Do not recreate an existing partition. After verifying the
image formats and checksums, create each missing partition at its raw image's
byte size:

```bash
fastboot create-logical-partition system_ext_a "$(stat -c %s system_ext.img)"
fastboot create-logical-partition product_a "$(stat -c %s product.img)"
fastboot getvar partition-size:system_ext_a
fastboot getvar partition-size:product_a
```

This was exercised on one device to resolve the missing-partition error; it is
not proof that every full ROM, partition group, OTA update or firmware region
is compatible. Android sparse image file sizes are not the required expanded
partition sizes: do not use the commands unchanged for sparse images. The
creation step changes super metadata; it is not a data-preserving guarantee for
the other slot. Follow the ROM author's complete flashing sequence after both
partitions are confirmed. If creation, resizing or flashing fails, remain in
fastbootd and resolve the error before rebooting. Do not delete `*-cow` or
other partitions as a guess.

## Restore original stock firmware

An untouched stock slot B may be a fallback only if its boot, vendor,
verification metadata and required logical partitions remain intact and
compatible. A shared `super` or vendor change can invalidate that assumption;
userdata is shared across slots. Verify the state first, and never switch
slots or reboot during an incomplete flash merely to try it.

For a complete restore, use the backup taken from **this phone**, for its
original firmware and region. A backup made with `--skip=userdata` cannot
restore personal data. Confirm the backup is complete and readable, identify
which physical partitions have changed, and follow the device and
[mtkclient write-flash documentation](https://github.com/bkerler/mtkclient/blob/main/README-USAGE.md#write-flash).
Recovery through bootrom/preloader is different from fastbootd and may need a
working USB connection and device-specific procedure.

`super.bin` is the complete physical dynamic-partition container, not a
`system_a` image. Restoring it can overwrite logical partitions and metadata
for **both slots**. Do not flash it as `system_a`, and do not use an unreviewed
bulk-write command on the backup directory: it may contain device-specific
calibration, identity, security and bootloader data. The matching stock boot,
vendor and vbmeta state may also need restoration; restoring `super` alone is
not guaranteed to boot. This repository does not provide a verified universal
full-stock-restore sequence. If partition mapping or verification is uncertain,
stop and seek device-specific help with the backup and flash history.

After the device-specific recovery procedure has established the correct
bootrom connection and confirmed the backup's `super.bin` matches this
phone's physical `super` partition, mtkclient's documented single-partition
syntax is the following. This is a **destructive example, not a complete
restore or an instruction to leave fastbootd prematurely**:

```bash
export BACKUP="/absolute/path/to/this-phones-stock-backup"
ls -lh "$BACKUP/super.bin"
python mtk.py printgpt
# Only after verifying the physical partition map, sizes and restore plan:
python mtk.py w super "$BACKUP/super.bin"
```

Run `mtk.py` from the configured mtkclient environment. Compare the backup
size with the physical partition size reported by the tool. Do not write a
missing, truncated or mismatched backup. Restore other changed partitions only
after matching each one to this phone's backup and the device-specific plan;
do not reboot or relock while the restore is incomplete. This write sequence
has not been validated as a complete stock recovery on every firmware version.

Do not relock the bootloader until the exact complete stock firmware and
verification state are independently verified; relocking a mismatched system
can make the phone unbootable.
