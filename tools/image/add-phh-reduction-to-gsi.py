#!/usr/bin/env python3
"""Apply the exact host-tested PHH grant reduction to a separate experimental image."""

import argparse
from collections import Counter
import hashlib
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tools.hibreak import image
from tools.hibreak.policy import compile_pair, neverallow_failures, prepare_ir_policy


EXT_POLICY = "system/system_ext/etc/selinux/system_ext_sepolicy.cil"
EXT_SHA256 = "a9e1954bb0bb99e2346133c712133478dde536f6a9da52fc945ea4e9146a4036"
REMOVED_LINES = frozenset((
    806, 827, 833, 886, 927, 928, 931, 934, 945, 946, 949, 958, 972, 984,
    997, 1000, 1003, 1006, 1012, 1018, 1021, 1024, 1033, 1036, 1048, 1049,
    1050, 1051, 1052, 1053, 1054, 1057, 1058, 1059, 1060, 1061, 1067, 1068,
    1069, 1070, 1071, 1075, 1076, 1077, 1078, 1084, 1085, 1086, 1087,
    1093, 1099, 1108, 1114, 1126, 1132, 1135, 1136, 1139, 1142, 1148,
    1150, 1153, 1155, 1158, 1159, 1171, 1179, 1191, 1194, 1197,
))
REMOVED_RULE_SHA256 = (
    "0028c80c5e0c089ef8cc352fe964634a5019e5afd18a588a339af7c81283858a",
    "0366e2b90962bc41504ea0e7d4c43a4e62d16093339c09aaab07467f2cf9d94d",
    "04006e5bade10468b38ae9523ba948da259b0ff30f1c2782089932bbcc295b6a",
    "04b038bda0e08bbcb29d55a1c43f194a0f181eed89bf84a64ee4f1010d717fe1",
    "080f00d942a117a0fce816ac48d66973979a211d27bc5b6e507d1f18e06489a0",
    "096e3ec37a8c490bbd94a26762c7a2188f3903bf52f9d23e7d5479dd8f7d04bd",
    "09848f5fb52631b4f91ee95ed11366384cb31a7880ffe9a149470ae55527df87",
    "0c645c49dc5d6077c0d391c8a90758b79c74522f11f524814bb689c9595ed7bf",
    "0da07469242465322a18aa9fd22d29d7309d5529b113a96d8f2d47baecf20ffc",
    "0f15d580fc631974e44439f749918f4141f3f7353779ec5b22a770cd7643344d",
    "14bf72a730a90f90ab093884ae2c2c7c82551317d8e5ace70f19de6def21a865",
    "14c86801567c03c9b012a504ee7b3d447fb7eec46327a0f0141370957e5eab1b",
    "1cb6710b74ff9d5b64669ebe032dbfc4d3a4333126c4f8aa0222babd24f191cb",
    "1e1403fc2bc2430bb9e959dcf610916e35bb6c30f45059ae68ab108854a3c864",
    "1fe3d72ee02ac80b308d4012584c92c9305d2a3cd9436c39af88b427864b6131",
    "279f982c050ebd4afc689268032e99d6d4fc229807fc7cd3b4cd8039d977d9da",
    "27fba8d6a482127cc2c80f72bbfc2dcc98bd08d2cf8f00d3080e41c1e9538af0",
    "2c2ed3f6c215ab5ee665446c35a693a1a29f2262febf59bbc6e120d4d167d96f",
    "2dc78209f025ca83262812783cc1a640508dc56fdadb51eafadf239b3cd848eb",
    "3674ed80e9242c8194dfe2023511507a7c4983812fd8cfb492a0b2adfc481976",
    "3c6569153f544bff5e32d7a771f82fc2e124c92904822513c2807dfc614a410c",
    "40850dbd794eb9a38e3052f0246a19000d9c05b51937b8eb7abd0cf2528dd5f2",
    "45d5593d843a0b356fe0060a21cb9e51e3d69a6371cd5c0cff679f611c52098e",
    "4a1eb4ee36b3637fc64cf858f45b9f0c281dc3617bbdb3734380424ed99feca2",
    "4f983c954419debd4914251dfc119a35e9b92d7e2cbe5dc9d4201e409e01888f",
    "50171145a28c4e0883820426aba654694f1718a028de37b69686526ffc138fa1",
    "58d4a3a3f836f0740c75dc0437332a9fd3243010a7a00fd4480a03f70208d15d",
    "6052cd789f4ffa9b214cf2b0b79b54713ed85e9747109917820b1681ea1a469c",
    "644b6216705636e2387149eadd222a52e5985ebdbae7060cc9143697ba587975",
    "65a702b5b6c06babd5324c71a436303498975444a384bc12147bf9ad2371a4a4",
    "702e8195daef92caa83f5e4e65c6c0c2bc3ed59a90eff1dae39fd4cd3ddc0600",
    "7356803c0b77229ac65c559504e784877e18ecc93d02b9fd9d30d45b5a5cdff5",
    "7734b1b796f3d6f01aded76a6d97afc3202f2c0917afa319f9e4482fae30c310",
    "7750d99acc3ad8fdaf9833f767fda0e341deaba2100db8e113321349fd428eaa",
    "7750d99acc3ad8fdaf9833f767fda0e341deaba2100db8e113321349fd428eaa",
    "7c90ad58732285b32a6a7858b35011db2615f52b71cd44a5b3e5252b1e3215a7",
    "80611abf48909ea081182ee85f30be654d0e517bf2e30ec873c488d301a3ea6d",
    "857a1bc35199deba94e26e39f991ea2f866a4b826170bfb563a43d1613038328",
    "87b9349e95822618190d089cebfe491387bacdbe89235829eeb7c65c5b078929",
    "87b9349e95822618190d089cebfe491387bacdbe89235829eeb7c65c5b078929",
    "8d60451191f99b749e83e858df6ef2a45aa9e9347bcab8e83f68c911b81f61c7",
    "91d020f5fd4f28b928f01d1250caf314bc30c63aba3afb58112e0f2fdc2b5f47",
    "9251a69f91731a09da554a5988848d4a56fd281b846e3a2b701d8f1f6a7cc89f",
    "98ff175f288ce4472db586bbe1fe7b011d38f429f634ebf5e75e6f349e632a2f",
    "9a53492e1baa3771c41d4146b1bdbea5eb2ecc2885da331515abae7eae752c58",
    "a3f8510b94b502e4ec743e1514b11aa4792cb4c7fdf30a47d79ce738684dfdb6",
    "a9bab00851272a76942e69fa79c294ff06734ad9d30c5ea2c25a90ce230be62e",
    "ac93d9172da29fe996ddf9aa42bd1ebde4d63f9295efb715eb6eb620a67c4fc2",
    "ac99c663eae2fad9204a65e6347817b08e0ec8ebcec3ccf6855f3d19a59eff6c",
    "b088423b5d15a6ffa0aa1c3ea41db56cd58e1fd106fe3858632b0f1567f8caf0",
    "b338d3bfb7f08d00ab25263d9e68fd96bb9d6bc7de080784e845dd286f34b43a",
    "b3be4ea4bd106b82c8c1f20f1492c0be3626c86ea776dcff911f0959cb8d7fc3",
    "b68ba691c91c008e54b85bacfb9cc0607f4b62899fac05a28b33b27b8d7d83e5",
    "b8e6b8bdcdd18e53a4a609c352d11ad5caa4bca9b234ce14baf49767ea50a344",
    "bdbb3a472276e1cabe33bb5911abeeddd098a937be0cea38ab559d9865470798",
    "c38e59e32cd2f7ad460e36ff71493afb2bb850daec0e24b354b47a31d1ccca91",
    "c682b7f040917fcd9fd02c2986d0baf8a4a32b28f228e7e16abe47f907c8cda5",
    "c9419cbf03a660083b5467e4b82ea64ca7ae5d44f761cb2d3858725240d8ed0d",
    "cb04934308017756789f5f905d3cbf452848032b16e4cd4e993fa00a1d024ddf",
    "cf3b14623930315af40aa973a0afae6939fd797a93090094a1615610190504c7",
    "d18477b13a6360af845de4baab2d3311c5636451ee4b2a44e853d1122335f7d1",
    "d18477b13a6360af845de4baab2d3311c5636451ee4b2a44e853d1122335f7d1",
    "d238ccd1471a8feac35b969d530f7a8adb6ac05b7f2a053c8e742fb67ac59f26",
    "d2ea582a666a06f78a0c033e31ad2256e908feaa714329b15a08555f96297033",
    "d58ecf43022ee80fd7ad73ab885c6acd7ec43f73148f9a26be36b6490cae953f",
    "dcf413d32bc59ab374a8aea6642e3511fa5fc9a85e30d4179be3063acf6bfd4b",
    "ea611078e3039311e110d07d5d0bb285b905d13a7fe85a00c429602b64a8c931",
    "f638118307d235c431434b82d9cd1e774cfbf589d7f879ef840e648a55c1aee9",
    "f830952acb9821ca891cab12555f661f43031880cc838f1662dd5c67c943b76a",
    "fbb531d04b905c34f3948bfa058e081731ac1d7fcf91c3e2b44c789ba4813243",
)


def reduce_policy(content, *, allow_untested_inputs=False):
    exact = hashlib.sha256(content).hexdigest() == EXT_SHA256
    if not exact and not allow_untested_inputs:
        raise ValueError("Unsupported system-ext policy: requires the exact EvoX 11.11 20260920 baseline")
    lines = content.decode().splitlines(keepends=True)
    expected = Counter(REMOVED_RULE_SHA256)
    matches = []
    found = Counter()
    for number, line in enumerate(lines, 1):
        rule = line.rstrip("\n").encode()
        digest = hashlib.sha256(rule).hexdigest()
        if digest in expected:
            if not rule.startswith(b"(allow phhsu_daemon ") or rule.count(b"(") != rule.count(b")"):
                raise ValueError(f"Unexpected PHH grant at line {number}")
            matches.append(number - 1)
            found[digest] += 1
    if found != expected:
        missing = sum((expected - found).values())
        extra = sum((found - expected).values())
        raise ValueError(f"Unsupported PHH grant set: missing={missing}, unexpected={extra}")
    for number in matches:
        lines[number] = "; experiment removed grant\n"
    return "".join(lines).encode()


def diagnostic_constraint(block):
    heading = block.split("\n    <root>", 1)[0]
    heading = re.sub(r" at .*?:\d+$", "", heading, flags=re.MULTILINE)
    return heading.rstrip()


def prepare_reduction(source, vendor, work, compiler, *, parallel_compile=False,
                      allow_untested_inputs=False):
    diagnostics = []
    _, _, inputs = prepare_ir_policy(
        source, vendor, work, compiler, allow_existing_ir=True,
        diagnostics_out=diagnostics, parallel_compile=parallel_compile,
    )
    ext = work / "ext.cil"
    if ext not in inputs:
        raise ValueError("GSI has no system-ext policy")
    ext.write_bytes(reduce_policy(ext.read_bytes(),
                                  allow_untested_inputs=allow_untested_inputs))
    command = [compiler, "-m", "-M", "true", "-G", "-c", "30", *map(str, inputs),
               "-o", str(work / "reduced.policy"), "-f", str(work / "reduced.contexts")]
    failures = (compile_pair(command) if parallel_compile
                else neverallow_failures(subprocess.run(command, capture_output=True)))
    ordinary = sum(block.startswith("neverallow ") for block in failures)
    extended = len(failures) - ordinary
    if allow_untested_inputs:
        added = {diagnostic_constraint(block) for block in failures} - {
            diagnostic_constraint(block) for block in diagnostics[0]
        }
        if added:
            raise ValueError("PHH reduction adds neverallow diagnostics:\n" +
                             "\n".join(sorted(added)))
    if not allow_untested_inputs and (ordinary, extended) != (371, 15):
        raise ValueError(
            f"Unexpected reduced policy conflicts: ordinary={ordinary}, extended={extended}; "
            "expected 371 and 15 for the tested GSI/vendor pair"
        )
    if not parallel_compile:
        image.run(*command, "-N")
    digest = hashlib.sha256()
    for path in inputs:
        digest.update(path.read_bytes())
    digest_file = work / "policy-digest"
    digest_file.write_text(digest.hexdigest() + "\n")
    vendor_digest = image.extract(
        vendor, "/etc/selinux/precompiled_sepolicy.plat_sepolicy_and_mapping.sha256",
        work / "vendor-policy-digest",
    ).read_text().strip()
    if not re.fullmatch(r"[0-9a-fA-F]{64}", vendor_digest):
        raise ValueError("Invalid vendor precompiled policy digest")
    if vendor_digest.lower() == digest.hexdigest():
        raise ValueError("Reduced policy digest matches vendor precompiled policy")
    print(f"WARNING: EXPERIMENTAL PHH reduction removes 70 root grants; "
          f"{len(failures)} conflicts remain.")
    print("phhsu_daemon remains permissive. This is not hardening and is not device-validated.")
    return ext, digest_file


def build_image(source, output, files, work):
    if os.path.lexists(output):
        raise ValueError(f"Refusing to overwrite: {output}")
    if len(files) != 2:
        raise ValueError("Expected exactly two PHH policy inputs")
    complete = False
    try:
        image.copy_and_grow(source, output, 32 * 1024 * 1024)
        for file, destination in zip(files, (
            EXT_POLICY, f"{image.POLICY}/plat_sepolicy_and_mapping.sha256",
        )):
            image.install(output, file, destination, "0100644", "u:object_r:system_file:s0", work)
        image.shrink_and_check(output, strict_final=True)
        complete = True
    finally:
        if not complete:
            output.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--vendor-image", required=True, type=Path)
    parser.add_argument("--secilc", default="secilc")
    parser.add_argument("--check-only", action="store_true")
    parser.add_argument("--allow-untested-inputs", action="store_true",
                        help="Apply the exact 70 canonical grants to a different policy layout")
    args = parser.parse_args()
    for tool in ("debugfs", "e2fsck", "resize2fs", "dumpe2fs", "cp", args.secilc):
        if not tool or not shutil.which(tool):
            parser.error(f"Missing dependency: {tool}")
    for path in (args.source, args.vendor_image):
        if not path.is_file() or path.stat().st_size == 0:
            parser.error(f"Missing input: {path}")
    for path in (args.source, args.vendor_image, args.output, Path(tempfile.gettempdir())):
        if any(char in str(path) for char in ('"', "\\", "\n", "\r")):
            parser.error(f"Unsupported path characters: {path}")
    if os.path.lexists(args.output):
        parser.error(f"Refusing to overwrite: {args.output}")
    with tempfile.TemporaryDirectory(prefix="hibreak-phh-reduction-") as directory:
        work = Path(directory)
        files = prepare_reduction(
            args.source, args.vendor_image, work, args.secilc,
            allow_untested_inputs=args.allow_untested_inputs)
        if args.check_only:
            print("Preflight passed; no image written.")
            return
        build_image(args.source, args.output, files, work)
    print(f"Verified experimental PHH-reduced image: {args.output}")
    print("No vendor partition was modified and no device was accessed.")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, subprocess.CalledProcessError) as error:
        if isinstance(error, subprocess.CalledProcessError):
            print(((error.stdout or b"") + (error.stderr or b"")).decode(errors="replace"),
                  file=sys.stderr)
        raise SystemExit(str(error))
