# Versioning overrides — frameledger

This file says how frameledger numbers its releases: what each number
means, what makes it 1.0, and the breaking surfaces.

## What each number means

A version is MAJOR.MINOR.PATCH, as
[Semantic Versioning 2.0.0](https://semver.org/spec/v2.0.0.html) numbers
it. A change is breaking when something a user relied on stops
working; [§ Breaking surfaces](#breaking-surfaces) lists what that
covers here.

- **From 1.0.0**, a breaking change bumps the MAJOR. Something a user
  can now do that they could not before, or marking something
  deprecated, bumps the MINOR. Anything else, such as a fix, bumps the
  PATCH.
- **Inside `0.x`**, the MAJOR stays 0, and the MINOR moves once per
  milestone, as [§ One MINOR per milestone](#one-minor-per-milestone)
  says. A breaking change waits for that MINOR.
- **Bumping one number resets those to its right**: 1.4.7 with a
  breaking change is 2.0.0.
- **A release candidate's tag ends `-rc.N`**, such as `v0.1.0-rc.1`.

## What makes it 1.0

**MAJOR stays 0 until every item in `ROADMAP.md`'s 1.0.0 section has
shipped.** That section holds each engine finding and fixing a
bottleneck with frameledger (FLED-0014) and a version a stranger's
engine can use (FLED-0015), met once the 0.6.0 to 0.9.0 items have
shipped and a stranger's engine is analysed: a writer built from the
format spec alone produces files the analyser accepts
([discovery](../discovery.md) S7).

## One MINOR per milestone

Inside `0.x`, each `ROADMAP.md` milestone section is released as the
next MINOR, whatever it holds: 0.5.0 is "variants and baselines". A
PATCH, such as 0.5.1, carries fixes only, and never a breaking change.

**Why.** Each milestone's number is its roadmap section's name, so an
engine reading "pinned at 0.4.0" knows which features it has, and the
roadmap can plan features for a release before they are built.

**A breaking change** waits for the next milestone's MINOR, and that
release's `CHANGELOG.md` entry names it.

## Breaking surfaces

A release that changes any of these so that existing use stops working
is breaking. They are what `docs/design.md` § The parts says engines'
scripts and writers are built to.

- **The run file**: its header, static line, rows and close line,
  `docs/specs/FLED-0001-run-file-format.md` § 4.1 to § 4.5. A file
  that one release reads must still be read by the next, with the same
  values (DOOM Ants).
  `docs/specs/FLED-0040-format-stability-promise.md` owns the rule:
  what a schema may gain, what takes a new number, and that an older
  schema is read for ever. The reverse
  is not promised: a file with a newer `schema` than the analyser's is
  exit 3, naming both versions (INV-2), so update the analyser before
  or with the header (Vestige).
- **The budget file**, § 4.12.
- **The writer's interface**: the functions, types and limits
  `include/frameledger.h` declares, § 4.6. It compiles without a
  warning as C and as C++17 under the flags `tests/writer/test_compile.sh`
  uses, since an engine building with warnings as errors breaks on a
  new warning as surely as on a renamed function (Vestige).
- **The commands**: each command's flags, defaults and exit codes, and
  its JSON result's keys and meanings, § 4.7 to § 4.21.
  `docs/specs/FLED-0041-json-result-schemas.md` holds each result to
  a schema, and to every schema a release shipped. Standard
  output holds only the result, the engine's output going to standard
  error under `alternate` (INV-81). `alternate` names its run files
  `old-1.csv`, `base-1.csv`, `<name>-1.csv` and so on, and scripts
  read them (DOOM Ants).
- **Verdicts.** A deliberate change to the statistics or verdict
  rules, giving a different verdict on the same files, is breaking. A
  fix that makes a verdict match the spec is a fix (DOOM Ants).
- **How it is run**: `python3 -I src/frameledger`, the
  `frameledger.pyz` bundle, the `frameledger` and `frameledger.cmd`
  launchers (§ 4.7), the Python 3.10 floor, and the systems it runs
  on: Linux, Windows and macOS (discovery S11). Dropping one is
  breaking (DOOM Ants).

**The promises hold between releases.** A checkout of `main` between
releases carries none (DOOM Ants).

**Adding is not breaking**: a new key in a JSON result, a new value
in an open set such as a warning code, a new flag or command, or a new
optional header field. A script must ignore keys and values it does
not know (UT Ants, Vestige). Removing, renaming or changing the meaning of
any of them is breaking. So is a new value in a closed set, such as a
verdict or an exit code; FLED-0041 § 4.3 names the closed sets.

**When a break is allowed, and what must come before it**:
[`docs/support-policy.md`](../support-policy.md#when-a-breaking-change-is-allowed).

## Not surfaces

- **Plain text and Markdown output.** They are for people; scripts
  read the JSON. Their wording may change in any release.
- **The analyser's modules.** Nothing outside this repository imports
  them.
