# JARVIS-01 source baseline

Status: source review and development setup, 3 December 2026. This is preparation
for [JARVIS-01](https://github.com/Rahwulkumar/Jarvis/issues/2), not an integrated
Jarvis build or a frozen milestone scope.

## Source provenance

- Jarvis starting revision: `60d81c34c5905871c56da250c98bd65e53659cab`.
- Public Nimva candidate: [da018b77ea798c66f3d46de39f792b885c026fd2](https://github.com/Rahwulkumar/Nimva/tree/da018b77ea798c66f3d46de39f792b885c026fd2).
  The source is MIT licensed. Preserve `LICENSE` and `THIRD_PARTY_NOTICES.md`
  when importing it. Its dependency ranges are not a reproducible release lock.
- Two locally available Windows test archives contain identical `app.py` files.
  Their raw SHA-256 is
  `c688a7f0a584a26c9b53f306d5081b08d66c8196479592940350a2da799259d9`.
  They differ from the public candidate and do not contain a `LICENSE` file.
  Archive contents remain outside this repository.
- Comparing against every public revision touching `app.py`, the archive's
  normalized source matches
  [27752681a9752b1161aacc352b6b5c59882f0e4b](https://github.com/Rahwulkumar/Nimva/tree/27752681a9752b1161aacc352b6b5c59882f0e4b).
  This identifies that file's source revision, not the complete archive or a
  running installation.
- Comparing text with line endings normalized, both archives match the public
  candidate's `windows_input.py` and `requirements.txt`.
- AST comparison finds unchanged `load_model`, `on_press`, `on_release`,
  `hotkey_pressed`, `hotkey_released`, `change_mode`, `finish`, and `paste_text`.
  `begin` adds audio-level reporting and renames unused callback arguments;
  `transcribe` changes the short-recording status. Other differences include
  companions, the compact notch and ready/error feedback.
- These comparisons do not establish which source built the user's working app.
  No running `Nimva.exe` or `Tenerife.exe` was found at inspection time. The older
  archive mentioned in the spec has not been identified by this inspection.

## Integration boundary

The public candidate's `Events.paste` signal connects directly to
`App.paste_text`. `App.transcribe` emits final text and the foreground target
through that signal. `paste_text` writes the clipboard and sends paste input.
Command mode must branch before that clipboard handler. Capture purpose must be
fixed at turn start, with stale results rejected after a purpose change or
cancellation. Hold/toggle capture gestures are separate from dictation/command
purpose.

Typed and spoken requests must share an executor that resolves provider-owned
Windows app identity, rechecks it, dispatches once, and observes the outcome.
A launch acknowledgement alone cannot justify a spoken success. The common
command path must run with no planner loaded.

## Environment and evidence

Python 3.11.9 AMD64 is installed. Development dependencies were evaluated in a
separate environment outside this checkout; the system Python environment and
the existing Nimva source are not modified. The expected local Parakeet model
directory and its upstream sample WAV exist. Presence alone does not verify the
download hash or model revision. File hashes below identify the assets tested.

- Windows-input suite: `py -3.11 -m unittest discover -s tests -p test_windows_input.py -v`
  in the pinned public Nimva checkout: **8 tests passed**. These tests use a fake
  Windows API; they verify ABI layout and injection guards, not real paste or
  foreground activation.
- Full upstream discovery suite: **32 tests passed, no skips, in 11.074 seconds**
  on Windows with Python UTF-8 mode and Qt's offscreen platform. The optional
  `TENERIFE_TEST_MODEL` pointed to the existing local Parakeet directory. The
  upstream sample WAV passed actual CPU inference through the controller.
  Audio capture, the keyboard hook and Windows injection were simulated.
  Qt clipboard/event-loop behavior was real. `QSettings` construction was
  redirected to a temporary INI file so tests did not edit Nimva's preferences.
- `py -3.11 -X utf8 -m compileall -q app.py windows_input.py tests`: passed.
- Windows `Get-StartApps` discovers Calculator as
  `Microsoft.WindowsCalculator_8wekyb3d8bbwe!App`; no launch/focus claim is made.
- Human microphone capture, hold/toggle dictation, audible output, Calculator
  launch/focus and matched latency measurements: pending.

This section records the initial pre-import baseline. Jarvis implementation and
new verification are documented in [JARVIS-01](jarvis-01.md). Upstream tests alone
do not establish Jarvis acceptance. Do not mark JARVIS-01 complete from this report.

### Tested runtime versions

These are observations from `pip freeze`, not approved shipping dependencies:

```text
cffi==2.1.1
numpy==2.4.6
pycparser==3.12
pynput==1.8.2
PySide6==6.12.1
PySide6_Addons==6.12.1
PySide6_Essentials==6.12.1
PySide6_Pdf==6.12.1.140
PySide6_WebEngine==6.12.1.140
scipy==1.17.1
sherpa-onnx==1.13.8
sherpa-onnx-core==1.13.8
shiboken6==6.12.1
six==1.17.0
sounddevice==0.5.6
```

Reproduce the suite from the pinned Nimva checkout in an environment containing
those packages. Set `TENERIFE_TEST_MODEL` to the provisioned model directory.
The following runner isolates settings and enables the optional inference test:

```python
import os, pathlib, tempfile, unittest
from unittest.mock import patch
os.environ['QT_QPA_PLATFORM'] = 'offscreen'
from PySide6 import QtCore
settings = QtCore.QSettings
with tempfile.TemporaryDirectory() as directory:
    ini = str(pathlib.Path(directory) / 'settings.ini')
    with patch.object(QtCore, 'QSettings',
                      side_effect=lambda *args: settings(ini, settings.IniFormat)):
        result = unittest.TextTestRunner(verbosity=2).run(
            unittest.defaultTestLoader.discover('tests'))
raise SystemExit(not result.wasSuccessful())
```

Run with `python -X utf8` to handle the upstream source's Unicode text on
Windows. This runner does not change upstream tests or replace their assertions.

### Tested model assets

SHA-256 of the installed `sherpa-onnx-nemo-parakeet-tdt-0.6b-v3-int8` files:

| File | SHA-256 |
|---|---|
| `encoder.int8.onnx` | `1afbe69c1ffdabee94755f42e4daf1d93549131a3da11356bda84fcef0f2c479` |
| `decoder.int8.onnx` | `0222a86147299d4dee90edf95b6d13827edb42ad8b7c9cf0b2582f030937c0b5` |
| `joiner.int8.onnx` | `cbd02f3696e9944970111fb439d9c3fd365a80374565f13f2b9c7007d253fc98` |
| `tokens.txt` | `d58544679ea4bc6ac563d1f545eb7d474bd6cfa467f0a6e2c1dc1c7d37e3c35d` |
| `test_wavs/en.wav` | `148b936b43ce7c546a866e64da059f0458aee2d65e617f16e9d94f06e8d99ed6` |

## Next implementation gates

The subsequent explicit instruction to implement issue #2 authorizes that slice;
broader milestone decisions remain with issue #1. Issue #2 identifies the critical
behavior boundaries: transcript routing and verified action execution. Preserve
existing dictation tests and cover duplicate final results, stale capture
results, failed launch, and absence of a verified outcome at those boundaries.

Browser profile selection, the YouTube explicit-browser conflict policy and
launch interruption expectations remain milestone decisions. They need not
prevent source comparison or existing-suite execution. Product work belongs on
its own ticket branch and draft PR after the applicable gates are settled.

Workflow references inspected: Matt Pocock's `grill-with-docs`, `domain-modeling`
and `tdd` instructions, with upstream revision
`fe3b143d813e0d9f0b22531e4e4c5f239745d643` as the candidate workflow baseline.
This records inspection, not completion of those workflows or installation of
their hooks.
