import unittest
import os
import subprocess
import sys


class SEC06SEC07SecurityTests(unittest.TestCase):
    def test_production_fails_without_secret_key(self):
        cmd = [
            sys.executable,
            "-c",
            "import os, sys; sys.path.insert(0, 'backend'); os.environ['DEBUG'] = 'False'; os.environ.pop('SECRET_KEY', None); import config.settings"
        ]
        result = subprocess.run(cmd, capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("ImproperlyConfigured", result.stderr)
        self.assertIn("SECRET_KEY es obligatoria en producción", result.stderr)

    def test_production_fails_without_allowed_hosts(self):
        cmd = [
            sys.executable,
            "-c",
            "import os, sys; sys.path.insert(0, 'backend'); os.environ['DEBUG'] = 'False'; os.environ['SECRET_KEY'] = 'test-key-prod-1234'; os.environ.pop('ALLOWED_HOSTS', None); import config.settings"
        ]
        result = subprocess.run(cmd, capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("ImproperlyConfigured", result.stderr)
        self.assertIn("ALLOWED_HOSTS es obligatoria en producción", result.stderr)

    def test_local_dev_works_with_comfortable_defaults(self):
        cmd = [
            sys.executable,
            "-c",
            "import os, sys; sys.path.insert(0, 'backend'); os.environ['DEBUG'] = 'True'; os.environ.pop('SECRET_KEY', None); os.environ.pop('ALLOWED_HOSTS', None); import config.settings; print('DEV_OK', config.settings.ALLOWED_HOSTS)"
        ]
        result = subprocess.run(cmd, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0)
        self.assertIn("DEV_OK", result.stdout)
        self.assertIn("localhost", result.stdout)
