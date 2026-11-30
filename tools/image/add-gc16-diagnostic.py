#!/usr/bin/env python3
"""Add an opt-in GC16 test hook to a copy of a patched GSI image."""

import argparse
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from tools.hibreak import image

DESTINATION = "system/etc/init/hibreak-gc16-diagnostic.rc"
SOURCE = ROOT / "tools/display/hibreak-gc16-diagnostic.rc"


def build(source, output):
    if not source.is_file() or source.stat().st_size == 0:
        raise ValueError(f"Missing input image: {source}")
    if output.exists():
        raise ValueError(f"Output already exists: {output}")
    if not image.image_exists(source, "system/etc/init/hibreak-eink-control.rc"):
        raise ValueError("Input is missing the enforcing e-ink control bridge")
    if image.image_exists(source, DESTINATION):
        raise ValueError("Input already has the GC16 diagnostic hook")
    with tempfile.TemporaryDirectory(prefix="hibreak-gc16-") as directory:
        work = Path(directory)
        image.copy_and_grow(source, output, 16 * 1024 * 1024)
        image.install(output, SOURCE, DESTINATION, "0100644",
                      "u:object_r:system_file:s0", work)
        image.shrink_and_check(output, strict_final=True)
    print(f"Diagnostic image: {output}")
    print("Do not distribute as a release; the image exposes a GC16 debug trigger.")
    print("Nothing has been flashed.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    try:
        build(args.source, args.output)
    except (OSError, ValueError) as error:
        parser.exit(1, f"Error: {error}\n")


if __name__ == "__main__":
    main()