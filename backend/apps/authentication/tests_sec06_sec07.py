import unittest
import os
import subprocess
import sys


class SEC06SEC07SecurityTests(unittest.TestCase):
    def _run_subcommand(self, code, extra_env=None):
        clean_env = os.environ.copy()
        clean_env['SKIP_DOTENV'] = '1'
        clean_env.pop('SECRET_KEY', None)
        clean_env.pop('ALLOWED_HOSTS', None)
        clean_env.pop('CORS_ALLOWED_ORIGINS', None)
        clean_env.pop('CORS_ALLOW_ALL_ORIGINS', None)
        if extra_env:
            clean_env.update(extra_env)

        setup_code = (
            "import os, sys, dotenv; "
            "dotenv.load_dotenv = lambda *a, **k: False; "
            "sys.path.insert(0, 'backend'); "
        )
        cmd = [
            sys.executable,
            "-c",
            setup_code + code
        ]
        return subprocess.run(cmd, capture_output=True, text=True, env=clean_env)

    def test_production_fails_without_secret_key(self):
        result = self._run_subcommand(
            "import config.settings",
            extra_env={'DEBUG': 'False'}
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("ImproperlyConfigured", result.stderr)
        self.assertIn("SECRET_KEY es obligatoria en producción", result.stderr)

    def test_production_fails_without_allowed_hosts(self):
        result = self._run_subcommand(
            "import config.settings",
            extra_env={'DEBUG': 'False', 'SECRET_KEY': 'test-key-prod-1234'}
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("ImproperlyConfigured", result.stderr)
        self.assertIn("ALLOWED_HOSTS es obligatoria en producción", result.stderr)

    def test_local_dev_works_with_comfortable_defaults(self):
        result = self._run_subcommand(
            "import config.settings; print('DEV_OK', config.settings.ALLOWED_HOSTS)",
            extra_env={'DEBUG': 'True'}
        )
        self.assertEqual(result.returncode, 0)
        self.assertIn("DEV_OK", result.stdout)
        self.assertIn("localhost", result.stdout)
