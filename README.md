# Jarvis for Windows

Jarvis is a planned local desktop assistant with Nimva speech input built into one application. The first milestone takes a real spoken request, verifies the Windows action and speaks the observed result.

- [Windows Codex handoff](START_HERE.md)
- [First-milestone specification](docs/first-milestone.md)
- [Product scope](docs/product-scope.md)
- [GitHub issue tracker](https://github.com/Rahwulkumar/Jarvis/issues)

The first Windows implementation embeds Nimva in Jarvis. Human microphone,
speaker and clean-install acceptance checks are pending.

On Windows with 64-bit Python 3.11, run `Download-Model.bat` once (it reuses the
existing Nimva model), then `Start.bat`. In the Jarvis window, try **Open
Calculator**. In **Commands** mode, F8 captures the same request without using
the clipboard. Choose **Dictation** to retain Nimva's guarded paste behavior.
Use the tray menu to choose hold or toggle capture. No language model is loaded.
In Commands, F8 activates the Jarvis window so Windows can authorize the later
app focus request. Dictation keeps the original foreground text field.

Run `.venv\Scripts\python.exe -X utf8 scripts\test.py` for automated checks, or
`Build-Exe.bat` to build `dist\Jarvis\Jarvis.exe`. Keep the whole `dist\Jarvis`
folder together. Setup needs internet; the provisioned app works locally.

See [JARVIS-01 verification and live test](docs/jarvis-01.md) for evidence,
limitations and exact microphone/speaker checks. This slice uses the installed
Windows SAPI voice while Piper remains unprovisioned.

Start from [the milestone issue](https://github.com/Rahwulkumar/Jarvis/issues/1).
