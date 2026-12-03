# Jarvis contributor instructions

Jarvis is one local Windows assistant with Nimva embedded. Read `START_HERE.md`, `docs/first-milestone.md` and the linked issue before editing product code. The first-milestone document governs its scope when the older product SRS differs. Preserve the rest of the product goals as follow-on work.

Use Matt Pocock’s grilling, spec, ticket, TDD and review workflow in `START_HERE.md`. Start with the actual source and test evidence. Keep the smallest proven implementation with Ponytail. Record decisions in the parent issue, use a branch and draft PR for a ticket, and post tests and blockers there. Obtain sign-off for genuine product decisions before freezing the scope. Distinguish mocked, automated Windows and human-on-device evidence in every PR.

Jarvis owns its microphone and final transcript routing. In command mode, never route speech through the dictation clipboard path. Verify an action before announcing success. The local model proposes typed intent when needed, and normal app/tab commands can run with it unloaded. Keep action validation, target identity and authority in application code. Preserve cancellation and safe retries. Keep voice transcripts, raw recordings, real browser profile data, secrets and unrestricted test logs out of commits and issues.

Product changes use pull requests and the build/review loop in `START_HERE.md`. Fix and re-test each review finding. Do not self-merge or push product changes directly to `main`. Merge permission requires the independent review decision for the current PR head and passing acceptance evidence. Any new commit invalidates an earlier decision.
