# Nimva source import

Source: https://github.com/Rahwulkumar/Nimva

Revision: `da018b77ea798c66f3d46de39f792b885c026fd2`.

Imported `app.py`, `windows_input.py`, `nimva.ico`, the two companion sprite
sheets, the three existing test modules, `LICENSE`, and `THIRD_PARTY_NOTICES.md`.
The model download script is reused at `scripts/Download-Model.ps1`.
No model weights, user recordings or real browser data are included.

Local changes to `app.py`: remove one whitespace-only line; use a package-relative `windows_input` import; accept
an optional `settings` constructor argument so Jarvis has separate preferences.
The audio callback is bound to its capture buffer and drops audio after that
buffer is retired, including when device cleanup fails. Resampling, recognition,
hold/toggle and guarded dictation paste otherwise remain upstream code.
Jarvis's subclass consumes final text before the paste handler.
The upstream tests are preserved unmodified and run in an isolated process with
temporary preferences and import aliases. See `scripts/test.py`.

See `docs/nimva-baseline.md` for comparison with the available local test
archives. Which revision built the user's currently used application remains a
human baseline confirmation. Passing fixture tests is not that confirmation.

The rewrite also maps spoken Jarvis replies to a companion animation state using the existing sprite frames.
