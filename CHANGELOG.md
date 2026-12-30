# Changelog

All notable changes to Agent Letterbox for Rex are documented here.

Versions are whole numbers. This edition starts at 1.

## [4] — 2026-12-28 (Rex edition)

- Add whole-thread closeout with exact plan hashes, preflight, apply and rollback. Finished, filed threads move into monthly archives while open and recent work stays active. Ack-requiring letters without a recorded result are labelled `filed_no_result_on_record`, not `closed`.
- Add monthly archived reads, replies and file resolution, plus closeout-aware owed queries using exact ID/relation/path routing. Any archive-coverage mismatch falls back to the original full scan and is reported in scope. Non-owed queries keep their existing behavior.
- Closeout builds write-once manifests, per-box ledgers and global routing; queries never build missing indexes. `letterbox read` checks a closed-out letter's full bytes against its closeout index and refuses with `closeout_letter_changed` if they differ; an archived letter that no closeout lists is read as before. Rollback with the approved plan also recovers a closeout interrupted between writing its manifest and the manifest's hash. The letter printed is the bytes that were checked, read once. If a closeout fails and its rollback then fails with a different error, the message names both (`closeout_failed: …; rollback_failed: …`). A manifest that is empty, not JSON objects or has no valid `closeout_date` refuses with `closeout_manifest_invalid`, in `rebuild-index` too. Closeout planning reads each letter once. New closeout plans record neutral closure metadata (`decided_by: operator`, `evidence_id: closeout-rule-v1`); plans made by earlier previews still apply and roll back. The installer no longer leaves a fresh install as a modified checkout, which could stop a later update.
- Index and routing files carry raw-byte SHA-256 sidecars checked on every load; a changed, swapped or unhashed index refuses instead of answering. `closeout rebuild-index` rebuilds derived files.

- The fresh-install check sources the box env before it prints the directory, so an empty variable is not a failed setup. A vulnerability report goes to the repository's private advisory page. The query page links to the frontmatter section that states publication time and supersession.

- This edition is a public beta. The copy-this prompt, the install commands, and `install.sh` use https://github.com/SimonMallas/agent-letterbox-rex. Rex itself is invite-only and at preview versions. This edition is new and has had days of use, not months. The files and the words are public so a person can try them, and they can still change.

- The readme opens with a Quick install jump to the install section. That section still holds the copy-this prompt and the commands. The section stays where it is.
- The copy-this prompt is a short pointer at this checkout. It stops when this checkout is absent, names no remote, and does not clone another tree. The install rules stay on this page: `install.sh` with `AGENT_LETTERBOX_REPO`, stop if the launcher is not this checkout, an empty directory for `--dir`, and stop if a layout or a bridge would change.

## 3 — 2026-12-03

- Query treats Bridge letters and other letters with an endpoint outside the scanned participants as potentially external: reply route `external`, answer `unknown`. This does not prove the sender's transport. Strict time filters no longer infer a UTC time from an external letter's ID when its sent field is absent.
- Query scans each letter's header with one bounded read in the usual case, retaining the same results and improving speed. Short reads may need another read. The bounded prefix may bring body bytes into memory, but those bytes are never parsed or shown.
- Correct the Method copy and its exit drill.
- Name the category verifiable coordination memory.

## 2 — 2026-11-26

- Exact id and token misses now return not found after a complete, unchanged fast-path scan instead of repeating the lookup through the legacy shell reader. Malformed input and observed file or directory changes still use the legacy path; valid hits are unchanged.
- A NUL anywhere in a letter header makes that letter damaged. It cannot be read, nudged, filed, answered or rung directly by id, display id, token or path, and `check` marks it MALFORMED instead of listing it as open work. NUL in the body remains allowed. The letter is not rewritten or removed and stays in the inbox for manual inspection. Without the Python helper, `check` does more shell-side work and is slower on large inboxes.
- `letterbox doctor` prints three read-only lines: `registration:` (whether this agent's registry row points at the block it runs in: `ok`, `not registered`, `stale`, `mismatch` or `unknown`), `phone relay:` (the state and heartbeat age Agent Letter Bridge reports, when `ALB_BINARY` and `ALB_ROOT` are set to absolute paths) and `Desk:` (the listener, ring and pin state Letterbox Desk reports, when `letterbox-desk` is on `PATH`). `unknown` means the check could not tell. Each external command it runs is given 1.5 seconds, and without `python3` all three lines are `unknown`.
- A plain `letterbox check` on your own inbox prints the `registration:` line when it reads `not registered`, `stale` or `mismatch`. There is no registration line when it is `ok` or cannot be determined.
- `letterbox desk` asks the `letterbox-desk` launcher to start Letterbox Desk, and `letterbox desk update [--yes]` asks it to review and accept a changed helper or doorbell pin; nothing is downloaded or installed. Without the launcher on `PATH` the command stops with the address of the Desk repository.
- The helper passes the Letterbox it selected to the doorbell adapter as `LETTERBOX_DIR`. Before, the bundled adapter reached through an explicitly set doorbell, with `LETTERBOX_DIR` not exported, stopped with an error instead of ringing. An explicit `LETTERBOX_REX_REGISTRY` still takes precedence.

## 1 — 2026-11-20

This is the Rex edition. It rings a registered Rex block.

- `letterbox rex` registers a block by its full id. A label or a short id is refused. The doorbell is typed with `rex send`, then Enter after the usual pause. Every Rex command passes `--autostart=false`, which means this adapter does not start a server. On lookup, no live block is `surface_not_found`, and exit 4 is `server_unreachable` and is not retried. A failed send is `send_failed`.
- The binary is `REX_BIN_PATH` if that is set, otherwise `REX_BIN_DIR`, then the Mac app bundle, then a `rex` on `PATH` only when `rex version` says it is this Rex. That ask runs the PATH program once. A Perl script of the same name is not executed.
- A shell in front is not typed. A program that says it is blocked, including a permission question, is not typed. Text already sitting in a block that is not a shell and not blocked is joined to the doorbell, and Enter submits both.
- Settings are `REX_BIN_PATH`, `REX_BIN_DIR`, `LETTERBOX_REX_REGISTRY`, `LETTERBOX_REX_PATTERNS`, and `LETTERBOX_REX_SUBMIT`.
- The `thread` field on a reply is additive and optional. Letters without it remain valid. Readers ignore unknown fields.
- An ownership reply uses `letterbox reply`. A delegate requires `--ack`.
- `progress` records a note. `nudge` rings an open letter again. A doorbell token is accepted by prefix and pattern.
