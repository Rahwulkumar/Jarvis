"""Opt-in: replay a synthetic 'Open Calculator' WAV through real ASR/Windows/TTS.

This plays a spoken reply and can open/focus Calculator. It does not test a mic.
"""
import argparse
import json
import os
from pathlib import Path
import sys
import tempfile
import threading
import time
import wave
from unittest.mock import patch

import numpy as np
from scipy.signal import resample_poly
from math import gcd
from PySide6.QtCore import QSettings
from PySide6.QtWidgets import QApplication

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from jarvis import JarvisApp
from vendor.nimva import app as nimva


def wait(qt, condition, timeout=30):
    deadline = time.monotonic() + timeout
    while not condition():
        if time.monotonic() > deadline:
            raise RuntimeError('Smoke check timed out')
        qt.processEvents()
        time.sleep(.005)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--audio', required=True, help='Synthetic Open Calculator WAV, PCM16 mono')
    args = parser.parse_args()
    with wave.open(args.audio) as recording:
        if recording.getnchannels() != 1 or recording.getsampwidth() != 2:
            raise ValueError('Supply PCM16 mono synthetic audio')
        rate = recording.getframerate()
        if recording.getnframes() > rate * 60:
            raise ValueError('Supply a synthetic fixture under 60 seconds')
        audio = np.frombuffer(recording.readframes(recording.getnframes()), dtype='<i2').astype(np.float32) / 32768
    factor = gcd(rate, 16000)
    audio = resample_poly(audio, 16000 // factor, rate // factor).astype(np.float32)
    qt = QApplication([])
    qt.setQuitOnLastWindowClosed(False)
    measurements = {}
    with tempfile.TemporaryDirectory() as directory, patch.object(nimva.keyboard, 'Listener'):
        for app_type, name in ((nimva.App, 'nimva'), (JarvisApp, 'jarvis')):
            settings = QSettings(str(Path(directory) / (name + '.ini')), QSettings.IniFormat)
            window = app_type(settings=settings)
            wait(qt, lambda: window.model is not None and not window.busy)
            transcripts = []
            decode_times = []
            window.events.paste.disconnect(window.paste_text if name == 'nimva' else window.final_text)
            # Measure ASR first, without dispatching actions or using the clipboard.
            window.events.paste.connect(lambda text, target: transcripts.append(text))
            for _ in range(5):
                start = time.perf_counter()
                thread = threading.Thread(target=window.transcribe, args=([audio], 16000, False, None))
                thread.start()
                wait(qt, lambda: not thread.is_alive())
                qt.processEvents()
                decode_times.append(round((time.perf_counter() - start) * 1000, 1))
            if len(transcripts) != 5 or any(t.strip(' .!?').casefold() != 'open calculator' for t in transcripts):
                raise RuntimeError('Synthetic command was not recognized as expected; no action dispatched')
            measurements[name + '_decode_ms'] = decode_times
            window.events.paste.disconnect()
            if name == 'jarvis':
                window.show_panel()
                qt.processEvents()
                window.events.paste.connect(window.final_text)
                outcomes = []
                window.command_done.connect(lambda task, outcome: outcomes.append(outcome))
                voice_states = []
                window.speech.voice.stateChanged.connect(lambda state: voice_states.append((time.perf_counter(), state.name)))
                token = window.router.begin('command', None)
                window.capture_target = token
                window.busy = True
                original = qt.clipboard().mimeData()
                before = {format: bytes(original.data(format)) for format in original.formats()} if original else {}
                start = time.perf_counter()
                threading.Thread(target=window.transcribe, args=([audio], 16000, False, token)).start()
                wait(qt, lambda: bool(outcomes))
                measurements['verified_action'] = outcomes[-1].verified
                current = qt.clipboard().mimeData()
                after = {format: bytes(current.data(format)) for format in current.formats()} if current else {}
                measurements['command_clipboard_unchanged'] = before == after
                wait(qt, lambda: any(state == 'Speaking' for _, state in voice_states))
                measurements['replay_to_speaking_state_ms'] = round((next(t for t, state in voice_states if state == 'Speaking') - start) * 1000, 1)
                wait(qt, lambda: not window.speech.speaking)
                window.shutdown()
                window.panel.close()
            window.listener.stop()
            window.tray.hide()
            window.close()
            del window
    print(json.dumps(measurements, indent=2))
    return 0 if measurements['verified_action'] and measurements['command_clipboard_unchanged'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
