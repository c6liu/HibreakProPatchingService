import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest import mock


ROOT = Path(__file__).resolve().parents[2]
from tools.hibreak import display_migration as migration


class DisplayMigrationTests(unittest.TestCase):
    def test_android17_mode_reaches_boot_and_wake_helpers(self):
        source = (ROOT / "tools/display/hibreak-display.rc").read_text()
        result = migration.migrate_init(source, "--aidl-android17")
        self.assertIn("hibreak-disable-hwc.sh --aidl-android17\n", result)
        self.assertIn("hibreak-wake-cycle.sh --aidl-android17\n", result)
        self.assertNotIn(".sh --aidl\n", result)
        with self.assertRaises(ValueError):
            migration.migrate_init(source, "--unknown")

    def test_init_uses_shell_entrypoints_and_preserves_service_arguments(self):
        source = (ROOT / "tools/display/hibreak-display.rc").read_text()
        result = migration.migrate_init(source)
        self.assertEqual(result.count("seclabel u:r:hibreak_display:s0"), 5)
        services = [line.split() for line in result.splitlines() if line.startswith("service ")]
        self.assertEqual([service[2] for service in services], ["/system/bin/sh"] * 5)
        self.assertEqual([service[1] for service in services if service[-1] == "--aidl"],
                         ["hibreak_disable_hwc", "hibreak_wake_cycle"])
        self.assertEqual(result.replace("seclabel u:r:hibreak_display:s0",
                                        "seclabel u:r:phhsu_daemon:s0")
                         .replace(".sh --aidl\n", ".sh\n")
                         .replace(" /system/bin/sh /system/bin/", " /system/bin/"), source)
        with self.assertRaises(ValueError):
            migration.migrate_init(source.replace("seclabel u:r:phhsu_daemon:s0", "", 1))

    def test_init_rejects_missing_or_duplicate_helper_commands(self):
        source = (ROOT / "tools/display/hibreak-display.rc").read_text()
        command = "service hibreak_aod_doze /system/bin/hibreak-aod.sh doze\n"
        for replacement in ("", command * 2):
            with self.subTest(replacement=replacement), self.assertRaisesRegex(
                    ValueError, "Expected exactly one original display helper service"):
                migration.migrate_init(source.replace(command, replacement))

    def test_contexts_are_exact_and_do_not_override_legacy(self):
        source = "persist.sys. u:object_r:system_prop:s0\n"
        result = migration.add_contexts(source, [])
        for name in migration.STATE_NAMES:
            self.assertIn(f"{name} {migration.STATE_LABEL} exact enum 0 1\n", result)
            with self.assertRaises(ValueError):
                migration.add_contexts(source + f"{name} u:object_r:system_prop:s0 exact string\n", [])

    def test_state_migration_and_aod_cycles(self):
        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory)
            bin_dir = work / "bin"
            bin_dir.mkdir()
            state = work / "state.json"
            events = work / "events"
            stub = bin_dir / "stub"
            stub.write_text(
                "#!/usr/bin/env python3\n"
                "import json, os, pathlib, sys\n"
                "name = pathlib.Path(sys.argv[0]).name\n"
                "args = sys.argv[1:]\n"
                "path = pathlib.Path(os.environ['STATE'])\n"
                "state = json.loads(path.read_text())\n"
                "with open(os.environ['EVENTS'], 'a') as f: f.write(name + ' ' + ' '.join(args) + '\\n')\n"
                "if name == 'setprop' and os.environ.get('FAIL_SETPROP') == '1': sys.exit(1)\n"
                "if name == 'getprop': print(state.get(args[0], ''))\n"
                "elif name == 'setprop':\n"
                "    state[args[0]] = args[1]; path.write_text(json.dumps(state))\n"
                "elif name == 'cmd' and args[:2] == ['settings', 'get']:\n"
                "    print(state.get('setting:' + args[-1], '0'))\n"
                "elif name == 'cmd' and args[:2] == ['settings', 'put']:\n"
                "    state['setting:' + args[-2]] = args[-1]; path.write_text(json.dumps(state))\n"
            )
            stub.chmod(0o755)
            for name in ("getprop", "setprop", "cmd", "log"):
                (bin_dir / name).symlink_to(stub)
            script = work / "aod.sh"
            script.write_text(migration.migrate_aod(
                (ROOT / "tools/display/hibreak-aod.sh").read_text()))
            env = dict(os.environ, PATH=f"{bin_dir}:{os.environ['PATH']}",
                       STATE=str(state), EVENTS=str(events))

            def run(action):
                result = subprocess.run(["sh", script, action], env=env, capture_output=True, text=True)
                self.assertEqual(result.returncode, 0, result.stderr)

            state.write_text(json.dumps({
                "persist.sys.hibreak.aod_setup": "1",
                "persist.sys.hibreak.aod_inverted": "1",
                "setting:accessibility_display_inversion_enabled": "1",
                "setting:doze_always_on": "1",
            }))
            run("setup")
            current = json.loads(state.read_text())
            self.assertEqual(current[migration.STATE_NAMES[0]], "0")
            self.assertEqual(current[migration.STATE_NAMES[1]], "1")
            self.assertEqual(current["setting:accessibility_display_inversion_enabled"], "0")
            self.assertNotIn("cmd settings put secure doze_always_on 1", events.read_text())
            run("doze")
            current = json.loads(state.read_text())
            self.assertEqual(current[migration.STATE_NAMES[0]], "1")
            self.assertEqual(current["setting:accessibility_display_inversion_enabled"], "1")
            run("wake")
            current = json.loads(state.read_text())
            self.assertEqual(current[migration.STATE_NAMES[0]], "0")
            self.assertEqual(current["setting:accessibility_display_inversion_enabled"], "0")
            run("wake")
            self.assertEqual(json.loads(state.read_text())[migration.STATE_NAMES[0]], "0")
            state.write_text(json.dumps({
                "persist.sys.hibreak.display.aod_inverted": "0",
                "persist.sys.hibreak.display.aod_setup": "1",
                "persist.sys.hibreak.aod_inverted": "1",
                "persist.sys.hibreak.aod_setup": "1",
                "persist.sys.hibreak.aod_invert": "false",
                "setting:doze_always_on": "1",
                "setting:accessibility_display_inversion_enabled": "0",
            }))
            run("doze")
            current = json.loads(state.read_text())
            self.assertEqual(current[migration.STATE_NAMES[0]], "0")
            self.assertEqual(current["setting:accessibility_display_inversion_enabled"], "0")
            state.write_text(json.dumps({
                "persist.sys.hibreak.aod_invert": "true",
                "setting:doze_always_on": "1",
                "setting:accessibility_display_inversion_enabled": "1",
            }))
            run("doze")
            self.assertNotIn(migration.STATE_NAMES[0], json.loads(state.read_text()))
            events.write_text("")
            state.write_text(json.dumps({
                "persist.sys.hibreak.aod_setup": "1",
                "persist.sys.hibreak.aod_inverted": "1",
            }))
            result = subprocess.run(["sh", script, "setup"],
                                    env=dict(env, FAIL_SETPROP="1"),
                                    capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("AOD operation failed", events.read_text())
            self.assertNotIn("cmd overlay enable", events.read_text())

    def test_unexpected_aod_source_is_rejected(self):
        with self.assertRaises(ValueError):
            migration.migrate_aod("MARK=persist.sys.hibreak.aod_inverted\n")

    def test_compiled_policy_checks_writers_and_required_grants(self):
        baseline = {("system_server", "file", "read")}
        permissions = {
            "system_prop": baseline | {
                ("hibreak_display", "file", permission)
                for permission in ("read", "open", "getattr", "map")},
            "hibreak_display_state_prop": {
                ("init", "property_service", "set"),
                ("hibreak_display", "property_service", "set")},
        }
        policy = SimpleNamespace(lookup_type=lambda _name: SimpleNamespace(ispermissive=False))
        query = mock.Mock(return_value=SimpleNamespace(results=lambda: [object()]))
        modules = {"setools": SimpleNamespace(TERuleQuery=query),
                   "setools.exception": SimpleNamespace(RuleNotConditional=Exception)}
        with mock.patch.dict(sys.modules, modules), \
                mock.patch.object(migration, "effective_permissions",
                                  side_effect=lambda _policy, target, *_args: permissions[target]):
            migration.validate_display_policy(policy, baseline)
            for cls, permission in (("fd", "use"), ("fifo_file", "write")):
                with self.subTest(cls=cls):
                    query.side_effect = lambda *args, **kwargs: SimpleNamespace(
                        results=lambda: [] if (
                            kwargs["source"], kwargs["target"], kwargs["tclass"]
                        ) == ("surfaceflinger", "hibreak_display", [cls]) else [object()])
                    with self.assertRaisesRegex(
                            ValueError, f"Missing helper grant surfaceflinger->hibreak_display:{cls}"):
                        migration.validate_display_policy(policy, baseline)
            query.side_effect = None
            permissions["hibreak_display_state_prop"].add(("phhsu_daemon", "property_service", "set"))
            migration.validate_display_policy(policy, baseline, allow_existing_phh_writer=True)
            with self.assertRaisesRegex(ValueError, "Unexpected display state property writers"):
                migration.validate_display_policy(policy, baseline)
            permissions["hibreak_display_state_prop"].remove(("phhsu_daemon", "property_service", "set"))
            permissions["hibreak_display_state_prop"].add(("untrusted_app", "property_service", "set"))
            with self.assertRaisesRegex(ValueError, "Unexpected display state property writers"):
                migration.validate_display_policy(policy, baseline, allow_existing_phh_writer=True)
            permissions["hibreak_display_state_prop"].remove(("untrusted_app", "property_service", "set"))
            query.return_value = SimpleNamespace(results=lambda: [])
            with self.assertRaisesRegex(ValueError, "Missing helper grant"):
                migration.validate_display_policy(policy, baseline)


if __name__ == "__main__":
    unittest.main()
