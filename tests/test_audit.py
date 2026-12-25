# SPDX-License-Identifier: LicenseRef-MITNC-1.0
# Copyright (c) 2026 OpenStick Fusion contributors
"""Offline, synthetic positive and negative controls for the release scanner."""
import string
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools.audit import audit, flags


class PrivacyTests(unittest.TestCase):
    def test_addresses(self):
        for groups in [
            ["fe80", "", "1"], ["", "", "1"], ["", "", ""],
            ["2001", "db8", "", ""], ["2001", "db8", "", "2"],
            ["2001", "db8", "0", "0", "0", "0", "0", "1"],
        ]:
            address = ":".join(groups)
            self.assertIn("IP", set(flags(address)))
            self.assertIn("IP", set(flags("[" + address + "]:443")))
        self.assertIn("IP", set(flags(":".join(["fe80", "", "1%test"]))))

    def test_wireless(self):
        for suffix in ['=" lab room"', "='!example'", ": demo lab", " 测试网络"]:
            self.assertTrue(set(flags("SS" + "ID" + suffix)))
        for first in ["T:WPA;", "S:example;"]:
            self.assertIn("wireless", set(flags("WIFI" + ":" + first + "P:example;;")))

    def test_credentials(self):
        self.assertIn("age identity", set(flags("AGE-SECRET-" + "KEY-1" + "X" * 58)))
        lowercase = string.ascii_lowercase + string.digits
        encoded = "Z012ABCDefghIJklmNo" + "/pq45rstUVWxyz98765"
        for token in [lowercase, encoded, encoded.replace("/", ""), encoded + "=="]:
            self.assertIn("opaque string", set(flags(token)))
        self.assertIn("opaque string", set(flags("https://example.org/file/" + lowercase)))
        self.assertIn("unlabelled hex", set(flags("tokenless " + "b012de57" * 8)))

    def test_benign(self):
        for line in [
            "Linux 6.18.71-ufi-fusion2", "12:30:15", "a:b:c", "1:2:3:4:5:6:7:8:9",
            "SSID, MAC, and raw logs must stay private.", "CONFIG_USB_CONFIGFS_MASS_STORAGE=y",
            "0123456789abcdef" * 4, "0123456789" * 4,
            "https://github.com/ExampleRepo/source/commit/" + "abcdef1234" * 4,
        ]:
            self.assertFalse(set(flags(line)))

    def test_link_and_metadata(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            readme = root / "README.md"
            readme.write_text("safe", encoding="utf-8")
            (root / "CHANGELOG.md").symlink_to(readme)
            (root / "CONTRIBUTING.md").hardlink_to(readme)
            (root / "SECURITY.md").write_bytes(b"bad" + bytes([255]))
            (root / "LICENSE.md").write_bytes(bytes(256 * 1024 + 1))
            findings = audit(root)
            for name in ["README.md", "CONTRIBUTING.md", "CHANGELOG.md", "LICENSE.md"]:
                self.assertIn(name + " unsafe file type, link or size", findings)
            self.assertIn("SECURITY.md invalid text", findings)

    def test_redaction(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            marker = "private-example"
            (root / "README.md").write_text("ss" + "id=" + marker, encoding="utf-8")
            (root / marker).touch()
            findings = audit(root)
            self.assertIn("README.md:1 assignment", findings)
            self.assertIn("unreviewed entry (name withheld)", findings)
            self.assertNotIn(marker, "\n".join(findings))


if __name__ == "__main__":
    unittest.main()
