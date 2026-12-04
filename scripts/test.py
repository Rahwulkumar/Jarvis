"""Run Jarvis and preserved upstream suites in separate, isolated Qt processes."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
os.chdir(ROOT)
sys.path.insert(0, str(ROOT))
os.environ['QT_QPA_PLATFORM'] = 'offscreen'


def run():
    from PySide6 import QtCore
    settings = QtCore.QSettings
    with tempfile.TemporaryDirectory(prefix='jarvis-tests-') as directory:
        ini = str(Path(directory) / 'settings.ini')
        with patch.object(QtCore, 'QSettings', side_effect=lambda *args: settings(ini, settings.IniFormat)):
            if '--nimva' in sys.argv:
                from vendor.nimva import app, windows_input
                sys.modules['app'] = app
                sys.modules['windows_input'] = windows_input
                start = 'vendor/nimva/tests'
            else:
                start = 'tests'
            result = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.discover(start))
    return 0 if result.wasSuccessful() else 1


if __name__ == '__main__':
    code = run()
    if '--nimva' not in sys.argv:
        upstream = subprocess.run([sys.executable, '-X', 'utf8', __file__, '--nimva'])
        code = code or upstream.returncode
    raise SystemExit(code)
