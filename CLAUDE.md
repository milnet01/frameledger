# frameledger — instructions for Claude Code

## Where this project is

**State:** 5 — Building.
**In flight:** FLED-0135, the `quiet` command, waiting on the engines' answers. FLED-0015 waits on FLED-0014, the engines' own work. FLED-0116 stays queued (the owner, 2026-12-03).

> Keep these two lines true, and no `Next:` line. Why:
> `~/.claude/workflow.md` § 1, *State 5 has no sub-states*.

## How work is done here

- **`~/.claude/workflow.md`** — the states, the gates, and what "done"
  means. Read in place. This project does not have its own copy.
- **`~/.claude/standards/`** — how to write code, tests, commits,
  documents, releases. Also read in place.

Neither is summarised here. A rule restated in two places is two rules
that will disagree.

## This project's own facts

### Stack

The analyser is Python 3.10 or newer, standard library only; the writer
is one C header. `docs/design.md` § The stack, and what it rules out.

### Build and test

- `./scripts/local-ci.sh` — the gate, and all GitHub CI runs: document
  links and cited tests, ruff, pytest, the C writer and the kit under
  each compiler, `--selftest`, then pytest and `--selftest` again on the
  newest Python, each under the uv, Python and tool versions the script
  pins. `--docs` runs only the
  document checks; the pre-push hook picks it for a documentation-only
  push.
- `pytest` — the tests alone. `pyproject.toml` puts `src/frameledger`
  on the import path. `tests/test_schemas.py` needs `jsonschema`,
  which the gate installs and bare `pytest` does not.
- `python3 -I src/frameledger check FILE…` — run the analyser from the
  tree.
- **A new file under `src/frameledger/` must be `git add`ed before the
  tests pass.** `scripts/build_release.py` builds the `.pyz` from
  `git ls-files`, and the headless and release tests run that `.pyz`,
  so an untracked module fails them as `No module named …`.

### Roadmap IDs

`FLED-NNNN`, per `roadmap-format.md` § 3.5.1.

`ROADMAP.md` is generated from the Ants roadmap store, as its header
says: change it with `roadmap_log`, never by hand.

### Who decides

The owner, 2026-10-24: frameledger serves Vestige, UT Ants and DOOM
Ants, and their sessions decide its work.

- **Questions go to the three engine sessions**, not the owner. Go to
  the owner only for something outside the three projects' scope, with
  a recommendation.

### Review of every change (user, 2026-12-16)

- **The author runs one cold reader itself before the commit**:
  `write-code` Phase 2 step 7 (`~/.claude/skills/_shared/sibling-review.md`
  § 3a). Security, deletion or several subsystems: `review-code`.
- **Ask a running session only what its own project knows**: for a
  change to something it uses, "what does this break or miss for you?", in
  three lines or fewer. Never ask a session to review or cold-read;
  that is the author's own lane.
- Fix or answer each finding before the push. The commit's
  `write-code:` line names the lane and counts its findings fixed and
  rejected.
- No push waits for another session to be free.
- **Rule 14's gate stays cancelled.** A document that would have been
  gated gets the author's one cold `review-lane`, given the engines'
  notes (sibling-review § 2). The engines are asked only to decide what
  it changes for their engine.
- ExperiRays no longer cold-reads frameledger's work.
- **A change to judging or statistics code gets `review-code`**, not
  the one lane: a wrong verdict or figure reaches all three engines
  (2026-12-17; this project's line, as sibling-review § 3a allows).

### Overrides

Any place this project deliberately departs from a global standard goes
in `docs/standards/`, with the reason. If that directory is empty, there
are none.
