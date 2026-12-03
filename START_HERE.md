# Jarvis Windows Codex handoff

## Goal

Build one Windows Jarvis app on Rahul’s ROG with Nimva built into it. The first end-to-end result is typing or saying “Open Calculator,” seeing the actual Windows app open or focus, and hearing Jarvis confirm the observed outcome. It must still dictate with Nimva’s normal behavior. The complete milestone adds selected Brave and Chrome profiles, follow-up context, continuous conversation between replies, and reading local text with stop and resume.

## GitHub setup and handoff

1. Open a local checkout of `Rahwulkumar/Jarvis` in Windows Codex. This is the public repository the owner created. Keep this work separate from `Rahwulkumar/Nimva`, and keep recordings, profile data, device-specific logs and private documents local.
2. Read `AGENTS.md`, `docs/first-milestone.md`, `docs/product-scope.md` and the accepted GitHub issues. Use the issue with the exact `[JARVIS-00]` key as the index. Reuse the existing `[JARVIS-NN]` issues and dependency links. Planning issues can exist while decisions or feasibility checks remain open.
3. Use the matching upstream instructions before each phase. Review and pin revisions you actually use. Read the relevant `SKILL.md` files and linked rules even if no skill installer is available. If hooks or plugins need a separate trust or installation choice, the instructions can be used directly while that is pending.

| Phase | Upstream workflow |
|---|---|
| Clarify and challenge | [Grill Me](https://github.com/mattpocock/skills), [Grill with Docs](https://github.com/mattpocock/skills/blob/main/skills/engineering/grill-with-docs/SKILL.md), and [Wayfinder](https://github.com/mattpocock/skills) to resolve the genuinely blocking decisions in dependency order. Use the current spec and independent review as input. Ask substantive product questions individually with a recommendation. Verify technical questions yourself. |
| Freeze and track | [To Spec](https://github.com/mattpocock/skills/blob/main/skills/engineering/to-spec/SKILL.md) and [To Tickets](https://github.com/mattpocock/skills/blob/main/skills/engineering/to-tickets/SKILL.md). Link the frozen scope and tests from the parent issue, then update the draft tickets into accepted vertical slices. |
| Build and test | [Implement](https://github.com/mattpocock/skills) and [TDD](https://github.com/mattpocock/skills/blob/main/skills/engineering/tdd/SKILL.md). Use a focused failing behavior test, implementation to make it pass, and a small cleanup pass. Work the unblocked ticket order. |
| Review before merge | [Code Review](https://github.com/mattpocock/skills/blob/main/skills/engineering/code-review/SKILL.md) for separate spec compliance and code standards reviews. Check architecture against the spec and look for simpler seams using [Improve Codebase Architecture](https://github.com/mattpocock/skills). Use [Dietrich Gebert’s Ponytail](https://github.com/DietrichGebert/Ponytail) while coding and use its review for unnecessary dependencies, code paths and failure cases. Reuse Nimva and platform capabilities where they pass the tests. |

## How the two Codex sessions coordinate

- Windows Codex builds and tests locally, pushes review branches, opens draft PRs and posts evidence on the issue. This chat can read the issues and PRs through GitHub when Rahul shares the repo or PR link and asks for review. GitHub is the shared record. It does not automatically wake either session when a comment is posted.
- Post status when picking up a ticket, when blocked, and after testing. Include ticket and spec references, branch/commit, commands and results, Windows versus fixture evidence, manual checks still due, and the next unblocked ticket. Review comments and any decisions before continuing. Resolve comments by showing the change and evidence in the PR.
- Keep one working branch per implementation slice. Push the branch and create a draft PR with a `Closes #…` reference only when the PR covers the full issue. Keep partially completed issues open. Never force-push, change visibility, or merge a PR unless Rahul explicitly authorizes that action. Initializing the new private repository is a setup commit. Product work goes through the review workflow.

## Start here on Windows

Find the Nimva source that matches Rahul’s installed build. There is an accessible [public Nimva source repository](https://github.com/Rahwulkumar/Nimva) and an inspected archive referenced by the spec. Record the exact revision used and compare it with the working local build before importing. The two snapshots may differ. Preserve applicable notices and pin the dependencies separately. Run the baseline recording and dictation check, then start JARVIS-01 once the parent issue’s scope is approved.

Keep raw voice tests, logs containing local paths or account data, browser profiles, and credentials local. Attach only redacted measurements and synthesized fixtures suitable for the repo. Mark anything needing physical microphone, speaker or visual confirmation as pending until Rahul actually verifies it.
