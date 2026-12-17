import importlib.util
import json
import os
import stat
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


SCRIPT = Path(__file__).resolve().parents[1] / "run/node_runtime_projection.py"
SPEC = importlib.util.spec_from_file_location("node_runtime_projection", SCRIPT)
producer = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(producer)


class ProjectionProducerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(dir="/tmp")
        self.root = Path(self.temp.name)
        os.chmod(self.root, 0o700)
        self.config = self.root / "config.json"
        self.output = self.root / "projection.json"
        self.value = {
            "node": "node-home",
            "outputFile": str(self.output),
            "runtimes": [{
                "serviceId": "homeassistant",
                "instanceId": "homeassistant",
                "containerName": "homeassistant",
            }],
        }
        self.write_config()

    def tearDown(self):
        self.temp.cleanup()

    def write_config(self, value=None, mode=0o600):
        self.config.write_text(json.dumps(self.value if value is None else value), encoding="utf-8")
        os.chmod(self.config, mode)

    def systemd_entry(self, unit_name):
        service_id, instance_id, _ = producer.SYSTEMD_UNITS[unit_name]
        return {
            "runtimeKind": "systemd",
            "serviceId": service_id,
            "instanceId": instance_id,
            "unitName": unit_name,
        }

    @staticmethod
    def completed(stdout, returncode=0):
        return subprocess.CompletedProcess([], returncode, stdout, b"ignored stderr")

    @patch.object(producer.subprocess, "run")
    def test_reads_fixed_container_name_and_emits_exact_contract(self, run):
        run.return_value = self.completed(("a" * 64 + "|running\n").encode())
        node, output, entries = producer._read_config(self.config)
        projection = producer._projection(node, entries)
        producer._publish(output, projection)

        run.assert_called_once_with(
            ["/usr/bin/docker", "inspect", "--format", "{{.Id}}|{{.State.Status}}", "homeassistant"],
            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            timeout=2, check=False, env={"PATH": "/usr/bin:/bin", "LANG": "C"}, close_fds=True,
        )
        self.assertEqual(set(projection), {"node", "runtimes"})
        record = projection["runtimes"][0]
        self.assertEqual(set(record), {
            "serviceId", "instanceId", "node", "runtimeKind", "runtimeId", "state",
            "evidenceSource", "observedAtMs", "freshnessSeconds",
        })
        self.assertEqual(record["runtimeKind"], "container")
        self.assertEqual(record["state"], "active")
        self.assertEqual(record["evidenceSource"], "local-runtime-projection")
        self.assertEqual(record["freshnessSeconds"], 30)
        self.assertIsInstance(record["observedAtMs"], int)
        self.assertEqual(stat.S_IMODE(self.output.stat().st_mode), 0o600)

    @patch.object(producer.subprocess, "run")
    def test_selected_fixed_systemd_units_keep_service_instance_and_runtime_identity(self, run):
        selections = [
            self.systemd_entry("herd-control-plane.service"),
            self.systemd_entry("bastion-ai-qwen4-ninfer.service"),
        ]
        configured = dict(self.value, runtimes=selections)
        self.write_config(configured)
        run.side_effect = [
            self.completed(b"ActiveState=active\nId=herd-control-plane.service\n"),
            self.completed(b"Id=bastion-ai-qwen4-ninfer.service\nActiveState=inactive\n"),
        ]

        node, output, entries = producer._read_config(self.config)
        projection = producer._projection(node, entries)
        producer._publish(output, projection)

        expected_prefix = [producer.SYSTEMCTL, "--system", "show", "--no-pager",
                           "--property=Id", "--property=ActiveState"]
        self.assertEqual(run.call_args_list[0].args[0], expected_prefix + ["herd-control-plane.service"])
        uid = os.getuid()
        runtime_directory = f"/run/user/{uid}"
        self.assertEqual(run.call_args_list[1].args[0], [
            producer.SYSTEMCTL, "--user", "show", "--no-pager", "--property=Id",
            "--property=ActiveState", "bastion-ai-qwen4-ninfer.service",
        ])
        self.assertEqual(run.call_args_list[0].kwargs["env"], {"PATH": "/usr/bin:/bin", "LANG": "C"})
        self.assertEqual(run.call_args_list[1].kwargs["env"], {
            "PATH": "/usr/bin:/bin",
            "LANG": "C",
            "XDG_RUNTIME_DIR": runtime_directory,
            "DBUS_SESSION_BUS_ADDRESS": f"unix:path={runtime_directory}/bus",
        })
        for call in run.call_args_list:
            self.assertEqual(call.kwargs["timeout"], 2)
            self.assertIs(call.kwargs["stdin"], subprocess.DEVNULL)
            self.assertIs(call.kwargs["stdout"], subprocess.PIPE)
            self.assertIs(call.kwargs["stderr"], subprocess.DEVNULL)
            self.assertTrue(call.kwargs["close_fds"])
        self.assertEqual(
            [(item["serviceId"], item["instanceId"], item["runtimeKind"], item["runtimeId"], item["state"])
             for item in projection["runtimes"]],
            [
                ("herd", "herd-control-plane", "systemd", "herd-control-plane.service", "active"),
                ("local-ai-inference", "qwen4-inference", "systemd", "bastion-ai-qwen4-ninfer.service", "inactive"),
            ],
        )
        self.assertEqual({item["evidenceSource"] for item in projection["runtimes"]}, {producer.SOURCE})
        self.assertEqual({item["freshnessSeconds"] for item in projection["runtimes"]}, {30})
        self.assertTrue(all(isinstance(item["observedAtMs"], int) for item in projection["runtimes"]))
        self.assertEqual(json.loads(output.read_text(encoding="ascii")), projection)

    def test_systemd_allowlist_rejects_unapproved_or_mismatched_unit_selection(self):
        cases = [
            {"runtimeKind": "systemd", "serviceId": "herd", "instanceId": "herd-control-plane",
             "unitName": "arbitrary.service"},
            {"runtimeKind": "systemd", "serviceId": "other", "instanceId": "herd-control-plane",
             "unitName": "herd-control-plane.service"},
            {"runtimeKind": "systemd", "serviceId": "herd", "instanceId": "herd-control-plane",
             "unitName": ["herd-control-plane.service"]},
            {"runtimeKind": "systemd", "serviceId": "herd", "instanceId": "herd-control-plane",
             "unitName": "herd-control-plane.service; reboot"},
        ]
        for selection in cases:
            with self.subTest(selection=selection):
                self.write_config(dict(self.value, runtimes=[selection]))
                with self.assertRaises(producer.ProjectionError):
                    producer._read_config(self.config)

    def test_explicit_container_discriminator_preserves_fixed_docker_selection(self):
        selection = {
            "runtimeKind": "container",
            "serviceId": "homeassistant",
            "instanceId": "homeassistant",
            "containerName": "homeassistant",
        }
        self.write_config(dict(self.value, runtimes=[selection]))
        _, _, runtimes = producer._read_config(self.config)
        self.assertEqual(runtimes, [{
            "serviceId": "homeassistant",
            "instanceId": "homeassistant",
            "runtimeKind": "container",
            "sourceId": "homeassistant",
        }])

    @patch.object(producer.subprocess, "run")
    def test_systemd_failures_transitions_and_ambiguous_output_are_unknown(self, run):
        unit = "herd-control-plane.service"
        cases = [
            self.completed(b"", returncode=1),
            self.completed(b"Id=herd-control-plane.service\nActiveState=failed\n", returncode=1),
            self.completed(b"Id=herd-control-plane.service\nActiveState=activating\n"),
            self.completed(b"Id=other.service\nActiveState=active\n"),
            self.completed(b"Id=herd-control-plane.service\nActiveState=active\nType=notify\n"),
            self.completed(b"Id=herd-control-plane.service\nId=herd-control-plane.service\nActiveState=active\n"),
            self.completed(b"Id=herd-control-plane.service\n"),
            self.completed(b"x" * 257),
            self.completed(b"Id=herd-control-plane.service\nActiveState=\xff\n"),
        ]
        for result in cases:
            with self.subTest(result=result.stdout):
                run.return_value = result
                self.assertEqual(producer._inspect_systemd(unit), (None, "unknown"))
        run.side_effect = subprocess.TimeoutExpired([producer.SYSTEMCTL], 2)
        self.assertEqual(producer._inspect_systemd(unit), (None, "unknown"))
        run.side_effect = OSError("system manager unavailable")
        self.assertEqual(producer._inspect_systemd(unit), (None, "unknown"))

    @patch.object(producer.subprocess, "run")
    def test_systemd_failed_state_is_reported_as_failed(self, run):
        unit = "herd-control-plane.service"
        run.return_value = self.completed(b"Id=herd-control-plane.service\nActiveState=failed\n")
        self.assertEqual(producer._inspect_systemd(unit), (unit, "failed"))

    @patch.object(producer.subprocess, "run")
    def test_same_service_can_keep_two_docker_instances_distinct(self, run):
        configured = dict(self.value, runtimes=[
            {"runtimeKind": "container", "serviceId": "domusmind", "instanceId": "domusmind-prod",
             "containerName": "homeassistant"},
            {"runtimeKind": "container", "serviceId": "domusmind", "instanceId": "domusmind-dev",
             "containerName": "mqtt"},
        ])
        self.write_config(configured)
        run.side_effect = [
            self.completed(("a" * 64 + "|running\n").encode()),
            self.completed(("b" * 64 + "|exited\n").encode()),
        ]
        node, _, selections = producer._read_config(self.config)
        projection = producer._projection(node, selections)

        self.assertEqual([call.args[0][-1] for call in run.call_args_list], ["homeassistant", "mqtt"])
        self.assertEqual(
            [(item["serviceId"], item["instanceId"], item["runtimeId"], item["state"])
             for item in projection["runtimes"]],
            [
                ("domusmind", "domusmind-prod", "a" * 64, "active"),
                ("domusmind", "domusmind-dev", "b" * 64, "inactive"),
            ],
        )

    @patch.object(producer.subprocess, "run")
    def test_failed_or_invalid_inspect_never_reports_active(self, run):
        cases = [
            self.completed(b"", returncode=1),
            self.completed(b"not-container-id|running\n"),
            self.completed(b"a" * 200),
        ]
        for result in cases:
            with self.subTest(result=result.stdout):
                run.return_value = result
                runtime_id, state = producer._inspect("homeassistant")
                self.assertIsNone(runtime_id)
                self.assertEqual(state, "unknown")

    def test_rejects_untrusted_config_and_duplicate_or_unsafe_selection(self):
        self.write_config(mode=0o644)
        with self.assertRaises(producer.ProjectionError):
            producer._read_config(self.config)

        self.write_config()
        duplicate = dict(self.value)
        duplicate["runtimes"] = [self.value["runtimes"][0], self.value["runtimes"][0]]
        self.write_config(duplicate)
        with self.assertRaises(producer.ProjectionError):
            producer._read_config(self.config)

        unsafe = dict(self.value)
        unsafe["runtimes"] = [{"serviceId": "../ha", "instanceId": "ha", "containerName": "homeassistant"}]
        self.write_config(unsafe)
        with self.assertRaises(producer.ProjectionError):
            producer._read_config(self.config)

        unapproved_container = dict(self.value)
        unapproved_container["runtimes"] = [{"serviceId": "ha", "instanceId": "ha", "containerName": "postgres"}]
        self.write_config(unapproved_container)
        with self.assertRaises(producer.ProjectionError):
            producer._read_config(self.config)

    def test_duplicate_json_fields_are_rejected(self):
        self.config.write_text('{"node":"node-home","node":"node-home"}', encoding="utf-8")
        os.chmod(self.config, 0o600)
        with self.assertRaises(producer.ProjectionError):
            producer._read_config(self.config)

    def test_does_not_replace_valid_projection_if_selection_is_invalid(self):
        self.output.write_text('{"existing":true}\n', encoding="ascii")
        os.chmod(self.output, 0o600)
        before = self.output.read_bytes()
        invalid = dict(self.value)
        invalid["runtimes"] = [{"serviceId": "ha", "instanceId": "bad id", "containerName": "homeassistant"}]
        self.write_config(invalid)
        with self.assertRaises(producer.ProjectionError):
            node, output, runtimes = producer._read_config(self.config)
            producer._publish(output, producer._projection(node, runtimes))
        self.assertEqual(self.output.read_bytes(), before)


if __name__ == "__main__":
    unittest.main()
