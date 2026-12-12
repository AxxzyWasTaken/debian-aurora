# SPDX-License-Identifier: MIT
from pathlib import Path
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]
DROPIN = ROOT / 'packages/aurora-boot/grub/46-aurora-sme.cfg'


class AuroraSmeDropinTests(unittest.TestCase):
    def test_rules_installs_sme_dropin(self):
        rules = (ROOT / 'packages/aurora-boot/debian/rules').read_text()
        self.assertIn(
            'install -Dm644 -t $(PKG)/etc/default/grub.d '
            'grub/40-aurora-console.cfg grub/45-aurora-mte.cfg grub/46-aurora-sme.cfg\n',
            rules,
        )

    def test_sme_dropin_chroot_idempotent_and_preserves_opt_in(self):
        self.assertTrue(DROPIN.is_file())
        for shell in ('sh', 'bash'):
            subprocess.run([shell, '-n', str(DROPIN)], check=True)
            cases = [
                ('', '', 'arm64.nosme'),
                ('quiet', '', 'quiet arm64.nosme'),
                ('quiet arm64.nosme', '', 'quiet arm64.nosme'),
                ('quiet', 'arm64.nosme', 'quiet'),
                ('quiet id_aa64pfr1.sme=2', '', 'quiet id_aa64pfr1.sme=2'),
                ('quiet', 'id_aa64pfr1.sme=2', 'quiet'),
                ('quiet id-aa64pfr1.sme=2', '', 'quiet id-aa64pfr1.sme=2'),
                ('quiet', 'id-aa64pfr1.sme=2', 'quiet'),
            ]
            for cmdline, default_cmdline, expected in cases:
                with self.subTest(shell=shell, cmdline=cmdline, default=default_cmdline):
                    script = (
                        'set -eu\n'
                        f'GRUB_CMDLINE_LINUX={cmdline!r}\n'
                        f'GRUB_CMDLINE_LINUX_DEFAULT={default_cmdline!r}\n'
                        f'. {str(DROPIN)!r}\n'
                        f'. {str(DROPIN)!r}\n'
                        'printf "%s" "$GRUB_CMDLINE_LINUX"\n'
                    )
                    res = subprocess.run([shell, '-c', script], capture_output=True, text=True, check=True)
                    self.assertEqual(res.stderr, '')
                    self.assertEqual(res.stdout, expected)


if __name__ == '__main__':
    unittest.main()
