#!/usr/bin/env python3
"""Set USB, ADB and native-brightness slider defaults in one GSI build.prop."""

import sys
from pathlib import Path


def update_build_prop(path: Path, partition: str, usb_config: str = "mtp") -> None:
    lines = path.read_text().splitlines(keepends=True)
    for key, value in (
        ("persist.sys.usb.config", usb_config),
        ("ro.adb.secure", "1"),
        ("sys.brightness.disable_gamma_conversion", "true"),
    ):
        indices = [index for index, line in enumerate(lines) if line.startswith(key + "=")]
        if len(indices) > 1:
            existing_values = {lines[index].split("=", 1)[1].strip() for index in indices}
            if len(existing_values) != 1:
                raise ValueError(f"Conflicting {key} entries in {partition}")
            for index in reversed(indices[1:]):
                del lines[index]
        if indices:
            lines[indices[0]] = f"{key}={value}\n"
        elif (
            key in ("persist.sys.usb.config", "ro.adb.secure",
                    "sys.brightness.disable_gamma_conversion")
            and partition == "system/build.prop"
        ):
            if lines and not lines[-1].endswith("\n"):
                lines[-1] += "\n"
            lines.append(f"{key}={value}\n")
    path.write_text("".join(lines))


def main() -> None:
    if len(sys.argv) not in (3, 4):
        raise SystemExit("Usage: update-build-prop.py <build.prop> <image-path> [usb-config]")
    try:
        usb_config = sys.argv[3] if len(sys.argv) == 4 else "mtp"
        update_build_prop(Path(sys.argv[1]), sys.argv[2], usb_config)
    except (OSError, ValueError) as error:
        raise SystemExit(str(error))


if __name__ == "__main__":
    main()
