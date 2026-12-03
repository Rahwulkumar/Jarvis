# JARVIS-01: embedded capture and a verified app action

Issue: https://github.com/Rahwulkumar/Jarvis/issues/2

Status: implementation under test; required human device evidence is pending.
Do not mark the PR ready or the issue complete until the required checks below
are recorded for the current PR head. Rahul retains the merge decision after
independent approval of that exact commit.

## Scope and source

One Python/Qt process hosts Nimva, a command window, Windows app discovery and
one local speech player. Typed input and finalized command speech use the same
executor. A small grammar accepts an exact installed app name after Open,
Launch, Start or Focus. It never runs user shell commands or loads an LLM.
Unknown and ambiguous names ask for correction. Focus never creates an app.

The Nimva revision, local archive comparison, tested runtime versions and model
file hashes are in [the baseline](nimva-baseline.md). Source notices remain under
`vendor/nimva`. Exact runtime requirements are in `requirements.txt`; packaging
requirements are in `requirements-build.txt`.

The first-slice instruction authorizes this scope without deciding the later
browser/profile policy. Browser tabs, continuous conversation, alias memory,
document reading and model fallback remain later tickets.

## Implementation boundaries and limits

- Every capture gets an immutable purpose and original dictation HWND. The
  final-text router consumes that capture once. Changing purpose or cancellation
  invalidates it before any clipboard or command effect. Hold/toggle gestures
  are separate from Commands/Dictation purpose.
- Dictation retains the original clipboard and guarded paste behavior. As in
  Nimva, dictation replaces clipboard text and F8 also reaches the active app.
- Discovery runs off the UI thread using `Get-StartApps`. Launch accepts only a
  validated ID returned by that catalog. Native window/process AUMIDs provide
  observation; window titles never establish identity. Existing windows are
  rechecked before activation. Multiple matching windows require user selection.
- This initial observer supports Windows apps exposing process AUMIDs, including
  Calculator. Traditional desktop apps without such identity can be discovered
  and launched but cannot yet be reliably observed or reused: the result is
  explicitly unverified. Do not treat that limitation as full M01 acceptance.
- Windows may deny foreground activation. An accepted launch or activation call
  does not count as success. A foreground identity match is required. The
  executor never automatically repeats an uncertain action.
- Command F8 is associated with the Jarvis panel using Windows
  [WM_SETHOTKEY](https://learn.microsoft.com/en-us/windows/win32/inputdev/wm-sethotkey).
  Windows activates Jarvis for that gesture before the verified app action.
  Dictation removes the binding and keeps the original foreground text field.
  An activation-hotkey conflict disables command voice capture with a visible
  error; typed commands and dictation remain available.
- One app request runs at a time; excess requests get a busy response. Cancel
  prevents dispatch where possible, suppresses stale speech and reports that
  already dispatched effects may have happened. Stop speaking does not cancel
  the task. F8 stops speech before starting capture. One-shot capture is capped
  at 60 seconds. No raw audio or transcript is saved by the app.
- Lock, disconnect, logoff or suspend cancels capture/task context and speech.
  New capture requires another manual gesture. Voice fails closed if Windows
  session notifications cannot be registered. One process owns the hotkey and
  recognizer; a per-user lock rejects a second Jarvis instance.
- Piper Lessac is not provisioned on this laptop. The provisional local fallback
  is Qt's SAPI engine using the installed Windows default voice (Microsoft David
  Desktop in this environment). Missing speech keeps the visible outcome usable.
  This is not a shipping-voice selection or a Piper quality comparison.

Native contracts: [app identity](https://learn.microsoft.com/en-us/windows/win32/api/appmodel/nf-appmodel-getapplicationusermodelid),
[foreground restrictions](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-setforegroundwindow),
[session notifications](https://learn.microsoft.com/en-us/windows/win32/termserv/wm-wtssession-change),
and [Qt speech](https://doc.qt.io/qtforpython-6/PySide6/QtTextToSpeech/QTextToSpeech.html).

## Automated and Windows evidence

- Focused routing and action tests were run failing before their implementations
  were added, then passed. They cover duplicate/stale finals, dictation isolation,
  failed launch, unknown outcome, missing/ambiguous apps, closed focus targets,
  cancellation and negative/combined input.
- `python -X utf8 scripts/test.py` runs Jarvis tests and the preserved upstream
  suite in separate processes, using temporary preferences and simulated capture
  devices. Without `TENERIFE_TEST_MODEL` the real-inference test explicitly skips.
- Native Windows adapter: **Open Calculator** verified the foreground identity
  in 2104.6 ms; **Focus Calculator** verified it in 1050.9 ms. These are two
  exploratory runs, not p95 acceptance measurements.
- Synthetic audio replay through actual Parakeet: five Nimva reference decode
  samples were 178.2, 161.5, 165.3, 149.2, 148.5 ms; embedded Jarvis samples were
  180.9, 164.8, 149.8, 159.8, 147.7 ms. Same generated PCM fixture and pinned
  recognizer settings, no physical capture. These small samples do not establish
  the installed-build regression gate or the required p95.
- The unattended end-to-end replay recognized the command, preserved the
  clipboard sentinel, and reached native speech. Windows denied foreground
  activation in that run: **the smoke check failed**, and the app reported an
  unverified outcome. It did not announce Calculator success. That result is
  separate from the two earlier native adapter successes.
- SAPI reached `Speaking` state in 103.2 ms and `Ready` after Stop in 21.8 ms
  on one probe. These are engine-state timings, not measured acoustic onset or
  audible stop latency. Actual listening remains pending.
- Local full suite after review fixes: **58 tests passed, no skips** (26 Jarvis and 32 preserved
  Nimva tests) with `TENERIFE_TEST_MODEL` set. Jarvis checks include simulated
  hold/toggle capture through the actual subclass, typed/voice execution and
  cancellation during discovery. Compile checks passed. The Windows PyInstaller
  one-folder build succeeded; packaged interactive checks and CI results are
  tracked on the draft PR.
- The rebuilt executable started with a responsive Jarvis window. Windows UI
  Automation set its command field and a native mouse click submitted Calculator;
  the packaged app reported its verified foreground outcome. This is packaged
  UI/adapter evidence, separate from acoustic recognition and listening checks.
- Controlled physical speaker-to-microphone trials used generated speech and
  native F8 events, not injected PCM or a human speaker. Across three exploratory
  trials, 2 of 6 command captures recognized the expected phrase and verified
  Calculator's foreground identity; both hold and toggle succeeded in one
  trial. The other four command captures did not recognize the expected phrase.
  The clipboard remained unchanged in all six command captures. Actual SAPI
  reply playback entered Speaking on the two verified outcomes. Acoustic
  reliability and dictation fixture matching remain unresolved; these results
  do not close the human speech/listening or performance gates.

## Review fixes

The first human toggle-mode test on `00265ec` failed with an unverified
foreground outcome. Inspection found one valid Calculator window, but it was not
foreground. A native activation-hotkey probe successfully brought the Jarvis
panel forward. The former passive F8 listener alone did not establish Windows
foreground authority for the later app action. The command-only window hotkey
addresses that boundary without relaxing target observation or forcing focus
through synthetic clicks. Human acceptance must be repeated on the fix.
The fix's full local suite passed **64 tests, zero skips**, including real ASR.
The four native adapter tests cover binding/removal, registration failure and
duplicate binding rejection. Two UI regressions check removal in Dictation and
shutdown, and that a command-binding failure does not disable dictation.

The human retry on `0e4c9db` still failed. A native trace then found a Calculator
background CoreWindow marked `DWM_CLOAKED_SHELL` even though `IsWindowVisible`
returned true. Windows accepted activation of that hidden window, but no visible
foreground outcome followed. Filtering cloaked windows selected the actual
visible app frame, and the same traced action completed with a verified outcome.
Discovery, dispatch revalidation and foreground observation now all require an
uncloaked visible window. A DWM query failure stops discovery rather than being
treated as no windows. App identity still comes from Windows, including hosted
app child windows; titles do not establish identity. See Microsoft's
[DWM visibility contract](https://learn.microsoft.com/en-us/windows/win32/api/dwmapi/ne-dwmapi-dwmwindowattribute).
Five regressions cover the hidden background/visible frame pair, hidden-window
activation and observation rejection, and visibility-query failure.
The combined fix passed **69 local tests, zero skips**, including real ASR;
the traced Windows action now completes with a verified foreground outcome.
This automated trace still requires a fresh human voice/listening check.

Separate standards and spec reviews found and reproduced stale hotkey/session
events, a late Ready event hiding active capture, retries after failed microphone
cleanup, and destructive clipboard setup in the opt-in smoke script. Fixes:

- Version queued hotkey events. Invalidation drops older events, and a held F8
  must be released before a new press can opt into capture. Shutdown rejects
  starts. Ready and stale non-listening status cannot hide active capture.
  A discarded final also clears its completed Transcribing indicator.
- Disable capture until restart if microphone close fails. Bind each callback
  to its capture buffer so late audio cannot enter a later capture.
- The smoke script compares existing clipboard MIME data without changing it,
  and handles an empty clipboard. Physical test fixtures preserve clipboard data
  locally and use only a dedicated scratch window.

Focused tests reproduced the callback/cleanup failures before the fixes and pass
afterward. Both internal reviewers confirmed their scoped findings resolved;
this is not external current-head merge approval.

For synthetic replay, generate a PCM16 mono WAV of “Open Calculator” locally
and run `python -X utf8 scripts/windows_smoke.py --audio <fixture.wav>`.
This explicitly opts into Calculator activation and speech playback. The WAV
and raw output must remain local. The script rejects unexpected recognition
before its dispatch run. It does not replace physical-microphone acceptance.

## Exact laptop test

1. Quit any separately running Nimva first so it does not also handle F8. Run
   `Download-Model.bat` once, then `Start.bat`, or run the built
   `dist\Jarvis\Jarvis.exe`. For a clean-machine check, copy that entire folder;
   the provisioned model is separate. Close and relaunch to verify startup/quit.
2. In the Jarvis window, type **Open Calculator** and press Enter. Confirm the
   actual Calculator window comes forward and the visible reply agrees with
   what you see. Confirm the short spoken reply is audible and intelligible.
3. Put a harmless sentinel in the clipboard. Leave the visible purpose at
   **Commands**. Press F8, say **Open Calculator**, then press F8 again. Confirm
   Calculator, the visible result and spoken result agree. Paste the clipboard
   into a scratch document afterward: it must still contain the sentinel.
4. From the tray, choose **Hold F8 to speak** and repeat while holding/releasing
   F8. Return to toggle and repeat. Check for exactly one action and one reply
   per finalized utterance. Record any hotkey conflict with the foreground app.
5. Choose **Dictation**, focus a scratch document, and dictate harmless text in
   both hold and toggle modes. Check accuracy and normal paste. Change focus
   during capture: text may be copied but must not be injected into a different
   foreground window. Switch purpose while recording or transcribing: the old
   turn must not paste, open an app or speak a stale result.
6. Say **Do not open Calculator**, request a nonexistent app, and try **Focus**
   on a closed supported app. No guessed launch or success reply is acceptable.
   Test Cancel before dispatch. Once dispatched, verify the app reports uncertain
   cancellation honestly rather than retrying. Test Stop speaking and F8 during
   a reply; confirm audio actually stops and no stale reply restarts.
7. Lock/unlock or suspend during a capture; no old final may execute after
   resume. Test missing/unplugged microphone, missing model, and unavailable
   output device. Typed commands must still work without ASR readiness.
8. Repeat offline after provisioning, then test the executable with no separate
   Nimva app. Try starting Jarvis twice; the second instance must not own a mic
   or another F8 hook. Record the exact PR head, setup, mode, expected/observed
   action, and whether you heard the reply. Do not upload raw voice or private text.

Record Nimva-alone and integrated microphone timings with matched recordings,
settings and environment before closing the regression gate. The automated
fixture timings above are diagnostic evidence only. Required human tests,
clean-install qualification and current-head independent approval remain open.
