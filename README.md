# Jarvis for Windows

Jarvis is a Windows voice assistant with Nimva dictation built in. This draft
runs typed and finalized voice requests through the same assistant. It can find
an installed app, open or focus a supported site through an explicitly paired
browser profile, and refer back to a tab it verified.

## Start on Windows

Install 64-bit Python 3.11 if running from source. Run `Download-Model.bat`
once to provision Parakeet, then `Start.bat`. A packaged build runs from
`dist\Jarvis\Jarvis.exe`. Keep its complete folder together. The same model
provisioning step applies to the packaged build.

Try **Open Calculator** by typing and then using F8. Select hold or toggle from
the tray menu. **Dictation** uses Nimva’s existing insertion behavior.
**Stop speaking** silences the current task’s speech. **Cancel task** discards
its pending context and prevents dispatch where possible.

## Connect Chrome and Brave

1. Open `chrome://extensions` or `brave://extensions` in the profile you want
   Jarvis to control. Turn on developer mode and load the `browser-extension`
   folder as an unpacked extension. A packaged build includes that folder.
2. Open the extension popup. Select **Chrome** or **Brave** and paste the code
   displayed by the corresponding **Pair profile** button in Jarvis. Pair once
   per Jarvis launch. Open the popup again if the extension is waiting to retry.
3. Try **Open TradingView in Chrome** and **Open YouTube in Brave**. Switch to
   another tab, then say **Go back to that chart**. Closing the chart turns that
   follow-up into a stale result. Say **Open TradingView** to authorize reopening.

The extension requests access to the two supported sites. It runs in the
selected profile and confirms a tab’s current destination, active status and
window focus before reporting success. Jarvis keeps verified references in
memory for up to 30 minutes. A browser connection change invalidates its old
references. Commands for these two sites follow the assigned browser. A
conflicting explicit browser choice asks for clarification.

## Optional local interpretation

The direct command path works without a language model. To try a model you
already run locally through Ollama, set `JARVIS_OLLAMA_MODEL` to its local
model name before launching Jarvis. Jarvis sends the unmatched request to the
local Ollama endpoint. The model proposes one supported browser intent and
Jarvis asks you to **Confirm** before executing it. A confirmation expires
after 30 seconds or another request.

## Verification

Run `python -X utf8 scripts/test.py` and
`node --test tests/browser-actions.test.mjs`. Use `Build-Exe.bat` to build the
Windows executable. Configure `TENERIFE_TEST_MODEL` for the model-backed test.
See the [milestone tracker](https://github.com/Rahwulkumar/Jarvis/issues/1) and
[device check](docs/jarvis-01.md#exact-laptop-test). Physical capture,
audible playback, browser focus in the real Windows profiles and clean
installation still need on-device verification.
