<!-- ants-roadmap-format: 1 -->
<!-- Generated from the Ants Terminal roadmap store. Edit it with roadmap_log; hand edits are discarded by the next write. -->
<!-- ants-roadmap-id-high-water: FLED=172 -->
# frameledger — Roadmap

> What is planned, in progress and shipped. [CHANGELOG.md](CHANGELOG.md)
> is the user-facing record of what shipped; released items stay here and
> flip to ✅.
>
> **Format:** `~/.claude/standards/roadmap-format.md`. Theme emojis
> (§ 3.4), priority bands (§ 3.5.2) and the full bullet field set (§ 3.5)
> are defined there and deliberately not restated here.

**Legend**

- ✅ Done · 🚧 In progress · 📋 Planned · 💭 Considered
- 🚫 Dropped (closed, not done)

## 0.1.0 — one run, read and checked

The first release Vestige needs (its goal order, 2026-10-24): the
format, the check command, the single-run report and the floor check.
Engines can write files and pin a release.

- ✅ [FLED-0001] **Format and command spec.**
  The contract every writer and the analyser are built to: run header,
  static line, rows, close record, segment kinds, the analyser's
  commands and flags, the budget file and the JSON result. Written with
  write-spec; reviewed by the three engine sessions. Claims S7 (a
  writer from the spec alone) and S6's schema version. Inputs:
  docs/reviews/2026-10-24-discovery-customer-answers.md and
  docs/reviews/2026-10-24-design-customer-answers.md.
  Accepted 2026-10-24: docs/specs/FLED-0001-run-file-format.md, agreed
  by all three engine sessions at 23a8605.
  **Layman:** Writes down exactly what a run file looks like, so every engine writes the same thing.
  Kind: doc.
  Source: design-2026-10-24.

- ✅ [FLED-0002] **Read and check a run file.**
  ledger.py reads one file into a Run and lists every breach; the
  check command reports them with exit codes; cli.py's exit ladder;
  selftest.py's first sample files. Reads older schema versions and
  Windows files (CRLF, Windows paths). Claims S18, S11's file half and
  S6's reading half. Overlaps every later item in cli.py.
  Shipped 2026-10-24: ledger.py, cli.py, render.py, selftest.py,
  __main__.py; tests in tests/test_check.py, test_ledger.py,
  test_cli.py and test_layout.py; the gate runs pytest and --selftest.
  INV-1 and INV-21 cover check only, and INV-3 and INV-4 compare the
  parsed run; their report halves are FLED-0003's.
  **Layman:** The tool can open a run file and say whether it is valid.
  Kind: implement.
  Source: design-2026-10-24.
  Blocked-by: FLED-0001.

- ✅ [FLED-0003] **Single-run report.**
  stats.py and run_report.py: cost ranking per pass and per segment
  kind, bound-by share (or "does not apply" when not pipelined), GPU
  rows joined to their submitting frame, worst frames with their top
  pass. render.py: plain sentences first, tables within 100 columns,
  JSON. Claims S2, S3 and S13. Overlaps the floor check, pass budgets
  and pacing in run_report.py.
  From FLED-0002 (2026-10-24): add the report halves of the spec's
  tests: INV-1 (report exits 3), INV-21 (report names the negative), and
  INV-3 and INV-4 comparing `report --json` output, beside the
  parsed-run comparison already there. render.py exists with check's and
  selftest's text bodies.
  Shipped 2026-10-24: stats.py, run_report.py, render.py's report
  body, cli.py's `report FILE`; two --selftest checks. Tests in
  tests/test_report.py and test_render.py, and the report halves of
  INV-1, 3, 4 and 21 beside their check halves. The § 4.8 report shape
  was amended with the engines' review: frame_times, static, depth and
  frames per pass, remainders as passes, ranking by time spent
  (Vestige), and a capped static block with an optional "summary"
  object (UT Ants). DOOM Ants had not answered at commit (silence =
  keep). check's own breach and warning lines can pass 100 columns,
  since they carry the file's path; not changed here.
  **Layman:** One command says where a run's frame time went and which frames were worst.
  Kind: implement.
  Source: design-2026-10-24.
  Blocked-by: FLED-0002.

- ✅ [FLED-0004] **Floor check.**
  S8: one-second windows (frames completed over the window's length)
  and single frames against a per-run budget, each switchable and
  reported apart; warm-up; inconclusive when rows were dropped or the
  run has no close record. Claims S8.
  Built 2026-10-24 (3553b55): run_report.py's floor, cli.py's
  `floor FILE`, render.py's floor body, one --selftest check, tests in
  tests/test_floor.py. The three engines' code review changed both
  choices the spec left open: a frame over the budget fails even with
  rows dropped, and a cut's window starts at the end of the cut frame.
  Their findings are being fixed; the window pass rule awaits the
  engines' answer.
  Review fixes landed in 45138a2. Left, in order: (1) the window
  pass rule. Proposed to the engines 2026-10-24, silence = build it: a
  window passes when the mean frame/wall of the frames ending in it is
  <= round(1000/N, 3), independent of --budget-ms, so a steady 16.667 ms
  run passes at 60 (DOOM's finding 1). (2) Amend spec § 4.4 (frames
  numbered without holes; a hole is a frame_missing warning), § 4.7 (cut
  windows start at the cut frame's end; a frame failure stands under
  drops; a missing wall or frame, or nothing judged, is inconclusive;
  both checks off, or a budget outside 0.001 ms to 1e9 ms, is exit 3)
  and INV-7, 8, 18 to match. (3) Second engine review, readability
  included. (4) Flip shipped.
  Steps 1 and 2 done in 8caf07f: the mean-wall window rule (no
  engine objected) and the spec amendment. Step 3, the second engine
  review with readability, was requested 2026-10-24. Left: fold in its
  findings, then flip shipped.
  Second review folded in at da9644f: 1000/N rounded up (144 Hz
  and 59.94 Hz runs pass), a cut frame also closes the window open when
  it starts, windows report mean_ms, the --fps exemption under
  --budget-ms --no-windows; spec § 4.7, § 4.8, INV-8, INV-18 amended.
  UT Ants agreed 8caf07f; confirmation of da9644f asked of all three
  2026-10-24. Left: their confirmation, then flip shipped.
  Shipped 2026-10-24 at da9644f: Vestige, UT Ants and DOOM Ants all
  agreed the code and the spec amendment. UT Ants' optional note, that
  _timeline's first return type is still list[tuple], is dismissed:
  UT Ants judged it not worth a commit, and nothing reads it wrongly.
  **Layman:** Pass or fail: did the run hold 60 FPS every second, and did any single frame take too long?
  Kind: implement.
  Source: design-2026-10-24.
  Blocked-by: FLED-0003.

- ✅ [FLED-0005] **Trust warnings.**
  trust.py's run half of S5: Debug builds, software renderers, too few
  frames, high CPU or GPU load, settling below the header's need, a
  camera cut inside a measured stretch, dropped rows, missing timings
  counted as missing. Claims S5's warning half.
  2026-10-26: spec amendment drafted in
  docs/specs/FLED-0001-run-file-format.md § 4.9, INV-23 to INV-27;
  sent to the three engines for review before the build.
  2026-10-26: shipped at acc1e99. Spec § 4.9 agreed by Vestige, UT Ants
  and DOOM Ants at a3eea64; code agreed at 2e8e0cd, DOOM's gap fix at
  cad32de, Vestige's pinning test at acc1e99. UT Ants' optional notes
  (negative settling counts; a doubled sentence when floor judges
  nothing) left as they are.
  **Layman:** Warns when a run's numbers should not be trusted.
  Kind: implement.
  Source: design-2026-10-24.
  Blocked-by: FLED-0002.

- ✅ [FLED-0006] **Optional C writer header.**
  include/frameledger.h: C99 and C++17 common subset, no allocation,
  engine-owned buffer, rows dropped and counted when full, the largest
  row size stated, locale-free number formatting. Compile tests as C
  and C++ under GCC, Clang and mingw-w64 at -Wall -Wextra -Wpedantic
  -Werror, output run through check. Vestige and UT Ants compile it
  with MSVC. Claims S10.
  2026-10-26: include/frameledger.h and tests/writer/ built; gate
  green with GCC, Clang and mingw-w64. Sent to the three engines for
  code review, readability included. MSVC is theirs.
  2026-10-26: shipped at f963e9f. The three engines agreed f6fef40 and
  f963e9f after their review found the failed-open read and the DEL
  mismatch. Vestige compiled the header clean under MSVC cl 19.51 as C11
  and C++17; UT Ants' MSVC leg runs when it adopts the header
  (UTA-0437).
  **Layman:** A small file engines can include to write run files without writing their own.
  Kind: implement.
  Source: design-2026-10-24.
  Blocked-by: FLED-0001.

- ✅ [FLED-0007] **First release archive.**
  frameledger.pyz and include/frameledger.h in one archive attached to a
  tagged release, its SHA256 in the notes; CHANGELOG naming every
  format change. Windows runs of --selftest by Vestige and UT Ants.
  Claims S6's pin half and S11's Windows half.
  2026-10-26: v0.1.0-rc.1 published as a pre-release at d3ded0b, archive
  SHA256
  84a9254101421b223ca1429f889310ef92d1d4e4da433f19ce0d4225c89b9f5a.
  Release run 40250446302: Linux and windows-latest builds gave that
  hash and passed --selftest under Python 3.10.22. All three engines
  reviewed the tooling. Waiting on the Windows --selftest runs by
  Vestige and UT Ants; both machines are switched off. Then v0.1.0: date
  the CHANGELOG section, cut-release 0.1.0, same bytes. Release note
  (release): no CHANGELOG entry — this item is the release itself.
  2026-10-26: Vestige's Windows run passed. Windows 10 22H2, Python
  3.13.15 via py: archive SHA256 matched (certutil); `py -I
  frameledger.pyz --version` printed "frameledger 0.1.0", exit 0;
  `--selftest` printed 11 of 11 passed, exit 0; a `--bogus` control
  exited 3. The Python 3.10 floor on Windows is covered by release run
  40250446302's windows-latest job. UT Ants' run is still owed.
  2026-10-26: UT Ants' Windows run passed. Windows 10 Home 10.0.19045, a
  real PC; Python 3.13.15, run as `python -I`. The archive was
  downloaded with curl.exe; Get-FileHash gave
  84a9254101421b223ca1429f889310ef92d1d4e4da433f19ce0d4225c89b9f5a.
  `--version` printed "frameledger 0.1.0", exit 0; `--selftest` passed
  11 of 11, exit 0. Both Windows runs are in.
  2026-10-26: v0.1.0 published as the latest release at 022214e (release
  run 40250873697, all jobs green). Assets: frameledger-v0.1.0.zip, plus
  frameledger.zip, the same bytes; SHA256
  84a9254101421b223ca1429f889310ef92d1d4e4da433f19ce0d4225c89b9f5a,
  re-downloaded and matched, and the same bytes as rc.1's. The release
  notes are the CHANGELOG section verbatim.
  **Layman:** A downloadable, pinned version the three engines can use.
  Kind: release.
  Source: design-2026-10-24.
  Blocked-by: FLED-0003, FLED-0004, FLED-0005, FLED-0006.

## 0.2.0 — two builds compared

Compare, bisect, pass budgets and pacing: whether a change made an

engine faster, and which pass it changed.

- ✅ [FLED-0008] **Compare labelled sets of runs.**
  compare.py: interleaved labelled sets (old-1, new-1, old-2, new-2),
  each pass judged by its own spread, a verdict on the exit ladder;
  trust.py's comparability refusals with per-field overrides named,
  with their reasons, in the opening sentence; static-line diff beside
  the pass comparison. Claims S4, S16 and S5's refusal half.
  2026-10-26: amends docs/specs/FLED-0001-run-file-format.md with § 4.10
  and INV-30 onward, for the three engines' review before anything is
  built.
  2026-10-26: built at 87fad7d, engines' code review folded in at
  9a3b5fb and 1b271ec; Vestige, UT Ants and DOOM Ants agreed 1b271ec.
  Spec FLED-0001 § 4.10, INV-30 to INV-38. Unreleased: ships in 0.2.0.
  Vestige will send its run-to-run frame/wall spread from its first
  interleaved sets, to test whether three runs a set is enough.
  **Layman:** Says whether a change made the engine faster, slower or neither, pass by pass.
  Kind: implement.
  Source: design-2026-10-24.
  Blocked-by: FLED-0003, FLED-0005.

- ✅ [FLED-0009] **Bisect verdict mode.**
  One measure against a threshold or two reference runs; 0 good, 1 bad,
  125 skip, 128 stop; a dry run printing the verdict for a value.
  Claims S17. Overlaps the compare item in compare.py.
  Open question (Vestige, 2026-10-26, FLED-0008 review): judge `mem`
  rows, as Vestige's tools/perf_gate.py gates mem,gpu_mb with a 1.0 MB
  minimum. FLED-0008's compare judges no mem rows. Vestige, 2026-10-26: bisect's
  mem judging does not retire perf_gate.py, a baseline gate; that needs
  compare to judge mem (FLED-0018).
  2026-10-26: spec amendment in docs/specs/FLED-0001-run-file-format.md
  § 4.11 and INV-39 to INV-46, sent to the three engines for review.
  It proposes mem judging for bisect (mem medians, --min-mb default
  1.000); whether compare judges mem too is asked of the engines.
  2026-10-26: the three engines' review folded in; § 4.11 and INV-39
  to INV-50 sent back for confirmation. Open: DOOM Ants asks that tested
  runs straddling the verdict line skip (125); UT Ants and Vestige do not.
  2026-10-26: built at 8fd7b83; the three engines' code review folded
  in: an empty tested file crashed to 128 (all three); a closed pipe
  exited 120, read as bad (UT Ants); tested runs now follow --tested;
  bisect moved to bisecting.py. 61 hand mutants, all killed. Sent back to
  the three for review.
  2026-10-26: shipped; the three engines confirmed 32b87ac for
  correctness and readability, and the --tested interface. Each re-ran
  the failure cases by hand. Unreleased, for 0.2.0. UT Ants' depth point
  filed as FLED-0020.
  **Layman:** Lets git bisect find the change that made a pass slower.
  Kind: implement.
  Source: design-2026-10-24.
  Blocked-by: FLED-0008.

- ✅ [FLED-0010] **Pass budgets.**
  A budget file naming passes, each with a statistic (median or p99)
  and a limit; names each pass over budget and exits non-zero. Claims
  S12.
  Spec: docs/specs/FLED-0001-run-file-format.md § 4.12, INV-54 to INV-60
  (amend-0010, 2026-10-29); with the three engines for review.
  Spec confirmed by the three engines at f766388 (2026-10-29). Built in
  src/frameledger/budgeting.py; with the engines for code review.
  Shipped 2026-10-29 at eb47707: the three engines confirmed the code
  review fold (Vestige, UT Ants; DOOM Ants' last case is the test).
  **Layman:** Gives each drawing step a time budget and names the one that goes over.
  Kind: implement.
  Source: design-2026-10-24.
  Blocked-by: FLED-0003.

- ✅ [FLED-0011] **Frame pacing figure.**
  A frame-to-frame variation figure beside the 1% low. Claims S14.
  2026-11-04: design asked of the three engines before amending
  docs/specs/FLED-0001-run-file-format.md: |wall(n) - wall(n-1)| over
  consecutive frames with a wall, not across a hole, segment change or
  cut; median, p99 and pairs per segment kind in report (JSON "pacing",
  text row "wall change"); a figure, no verdict; floor unchanged.
  2026-11-04: all three engines agreed the design (a, b, c; not in
  floor; no warm-up skip). Spec amendment in
  docs/specs/FLED-0001-run-file-format.md § 4.8 and INV-68, sent for
  review before building.
  Shipped 2026-11-04 at 35b6f20 and the rename commit after it; the
  three engines agreed the code. DOOM Ants ran report on a real traced
  run (399 frames): wall change median 1.859 ms, p99 33.421 ms over 398
  pairs, which matched the run. Vestige and UT Ants have no run files
  yet (3D_E-0786, UTA-0437). Tests: tests/test_pacing.py.
  **Layman:** Shows judder even when the frame rate passes.
  Kind: implement.
  Source: design-2026-10-24.
  Blocked-by: FLED-0003.

- ✅ [FLED-0017] **An app icon and a site logo.**
  The owner, relayed by the ants-projects-hub-website session
  (message 849): a square app icon kept in this repository, and a
  wordmark logo for the site, per that repository's
  src/assets/img/logos/README.md: SVG with text as outlines, about
  3:1 to 2:1, transparent, readable on a dark teal (#5eead4) panel,
  strong contrast. Send the path back by session_message. Keep the
  release zip named frameledger.zip, which the site's Download link
  uses.
  2026-10-26: assets/frameledger-icon.svg (README shows it),
  assets/frameledger-logo-stacked.svg sent to the website session for
  logos/frameledger.svg (message 851), and the one-line
  assets/frameledger-logo.svg. 8fffb85, 764f4f6.
  **Layman:** Gives frameledger a picture of its own for the repository and the projects website.
  Kind: marketing.
  Source: ants-projects-hub-website-2026-10-26.

- ✅ [FLED-0018] **Compare judges mem measures.**
  Amend spec FLED-0001 § 4.10 so compare judges each mem row's median
  per segment kind, with a --min-mb floor (default 1.000) in place of
  --min-ms, as FLED-0009's § 4.11 does for bisect. Vestige retires
  tools/perf_gate.py (gates frame,total, gpu,total, cpu,total and
  mem,gpu_mb against a committed baseline, min_abs_mb 1.0) once this
  lands (Vestige, 2026-10-26, FLED-0009 review).
  Spec amendment in docs/specs/FLED-0001-run-file-format.md § 4.10 and
  INV-65 to INV-67, at the engines' review. Vestige's perf_gate.py fails
  memory at 25 percent, so compare's default 3 percent is stricter and
  no separate memory percent is proposed. Read 2026-10-31.
  Vestige, UT Ants and DOOM Ants confirmed 0ebcf7d, 2026-10-31. Vestige
  keeps tools/perf_gate.py for now: its mem/gpu_mb reads the whole card,
  which Vestige fixes on its own roadmap, and it waits for a compare
  release to pin.
  **Layman:** Lets the comparison catch a build that uses more memory, so Vestige can retire its own gate script.
  Kind: implement.
  Source: vestige-review-2026-10-26.
  Blocked-by: FLED-0009.

- ✅ [FLED-0019] **The analyser runs headless.**
  The owner, 2026-10-26: the app must run headless. Claims S20. The
  analyser imports the standard library only and opens no display, so it
  already did; tests/test_cli.py::test_headless locks it: --selftest,
  report and a bisect dry run, with only PATH (and SYSTEMROOT on
  Windows) in the environment, stdin closed and no controlling terminal.
  Seen failing on a copy whose entry point reads DISPLAY.
  2026-10-26, DOOM Ants' review: the test now runs every command (check,
  report, floor, compare, bisect on real run files, --json) through the
  frameledger.pyz the release builds, and requires the same output and
  exit code as in-process; test_headless_results_are_whole checks a
  sentence, a parsed JSON result and an error message. Seen failing on a
  clone whose archive leaves out render.py. The two "FILE…" messages are
  now ASCII.
  **Layman:** Makes sure the tool works on a machine with no screen, such as a build server.
  Kind: test.
  Source: user-request-2026-10-26.

- ✅ [FLED-0020] **A tested run at another depth skips rather than stops.**
  UT Ants, 2026-10-26, FLED-0009 review of 32b87ac: without --depth, a
  tested run whose pass sits at another depth from the references, or
  tested runs at mixed depths, stop the bisect (128) in bisecting.py
  _one_depth, while a tested run lacking the measure skips (125). A
  commit that re-nests a pass then ends the bisect instead of skipping
  that commit, and a bisect range can cross such a restructure
  (UTA-0437). The references' own depth mismatch would still stop. Spec
  § 4.11 and INV-46 change; needs the three engines' agreement, since
  Vestige and DOOM Ants asked for the one-depth rule.
  2026-11-04: asked the three engines A (keep the stop) or B (a tested
  run at another depth, or mixed tested depths, skips 125 naming both
  depths; the references' mismatch still stops 128); recommended B. UT
  Ants: B, and the skip message names the measure and says --depth pins
  it, since a mid-range restructure skips every later commit. Vestige
  and DOOM Ants not yet answered.
  2026-11-04, Vestige: B, if every depth skip says why ("gpu/blur at
  depth 1, references at depth 0") and depth skips are counted apart
  from missing-measure skips. bisect judges one commit per run, so it
  cannot count across a range; the proposal back is a distinct skip
  reason in the JSON, so a caller can count each kind. DOOM Ants not yet
  answered.
  2026-11-04: DOOM Ants: B, the 125 sentence names both depths and says
  --depth judges such commits. All three chose B. Spec amendment in
  docs/specs/FLED-0001-run-file-format.md § 4.11 and INV-46, with
  skip_reason in place of a cross-commit count, sent for review.
  Shipped 2026-11-04 at d2ff396 and the review fold-in after it; the
  three engines agreed the amendment (139c66c) and the code. A tested
  commit at another depth skips (125) with skip_reason depth and a
  --depth hint; references at two depths still stop (128). Tests:
  tests/test_bisect.py::test_depth, test_one_depth_across_runs.
  **Layman:** Lets a bisect step over a commit that reorganised a drawing step, instead of halting the whole search.
  Kind: enhancement.
  Source: ut-ants-review-2026-10-26.

- ✅ [FLED-0021] **Analyser review fixes from PR #1.**
  PR #1 (branch claude/exciting-cray-d4fxmf). Its commits are labelled
  FLED-0009, which had already shipped; they land under this item.
  Fixes: --allow-frames / --depth take only ASCII digits; the null
  device's descriptor is closed after dup2. Engines review before merge.
  Landed f89be63..4737180 (PR #1, relabelled from FLED-0009) and b3acb89
  (the engines' review). Vestige, UT Ants and DOOM Ants confirmed
  b3acb89, 2026-10-29.
  **Layman:** A cloud session's review of the analyser: two small bug fixes, faster statistics, and shared helpers in place of repeated code. No output changes.
  Kind: review-fix.
  Source: github-pr-1-2026-10-28.

- ✅ [FLED-0022] **A huge frame or depth number crashes the reader.**
  ledger._row_problem accepts any length of digits for `frame` and
  `depth` (COUNT_RE), then _Reader converts them with int(). Past
  Python's 4300-digit limit that raises ValueError: `check` on a row
  whose depth has 5000 digits ends in a traceback (run 2026-10-29),
  not a breach. Exit 1 then reads as "fail" to a gate. A breach naming
  the line is the fix. Found beside Vestige's FLED-0010 code review,
  which hit the same limit in the budget file (fixed there).
  The value's whole part crashed the same way, in _thousandths, and with
  leading zeros too; all three now stop at 20 digits (INV-64). Run
  2026-10-31.
  Correction to f5e476b's commit body, which says 21 of 22 new cases
  were red on the old reader. There are 23 new cases. 19 failed on the
  old reader for the intended reason. The first red run showed 22
  failing, but 3 of those were a fault in the test (a duplicate
  cpu/scene row), since fixed. The 4 acceptance cases are expected to
  pass on both readers; after that test fix they were run on the new
  reader only.
  Vestige, UT Ants and DOOM Ants confirmed 0c5b57d, 2026-10-31.
  **Layman:** A run file with an absurdly long number makes frameledger crash instead of saying the file is broken.
  Kind: fix.
  Source: vestige-review-2026-10-29.

- ✅ [FLED-0023] **A huge --warmup-s crashes floor.**
  floor --warmup-s 1e400, or a 5000-digit whole number, ends in a
  traceback at run_report.floor's warmup_us / SECOND (OverflowError),
  exit 1, which a gate reads as "fail" (run 2026-10-31). _non_negative has
  no upper limit, unlike _value and _floor_ms, which stop at BUDGET_LIMIT.
  Exit 3 with a sentence is the fix. budget --warmup-s shares the parser;
  not yet tried with a valid budget file. Found beside FLED-0022.
  2026-11-04: budget --warmup-s 1e400 with a valid budget file crashed
  the same way (OverflowError, exit 1). Both now refuse 1000000000 s or
  more, exit 3, in docs/specs/FLED-0001-run-file-format.md §§ 4.7 and
  4.12. With the engines for review.
  Shipped 2026-11-04 at bd6f033, 8cef832 and 17d5d8c; the three engines
  confirmed. Vestige's review found compare and bisect --min-pct crashed
  the same way; both are bounded too. Tests: test_huge_warmup_is_exit_3
  (test_floor.py, test_budget.py), test_huge_min_pct_is_exit_3
  (test_compare.py), test_huge_min_pct_stops (test_bisect.py).
  **Layman:** An absurdly long warm-up time makes frameledger crash instead of saying the setting is wrong.
  Kind: fix.
  Source: fled-0022-probe-2026-10-31.

## 0.3.0 — many runs surveyed

Many runs at once: one per map, ranked, and one build's survey against

another's.

- ✅ [FLED-0012] **Survey ranking.**
  survey.py: many runs ranked by worst-segment median and p99, those
  over budget flagged with their costliest pass, per-effect ext rows
  as a ranked table. A survey of about a million rows in under a
  minute. Claims S9 and S19.
  Measured 2026-10-24 (FLED-0002): `check` on a one-million-row file
  took 8 s and peaked at about 640 MB, because ledger.Run holds every
  row. A survey of many such files needs a reader that keeps less.
  Refute: time `python3 -I src/frameledger check` on a generated
  million-row file.
  2026-11-04: design asked of the three engines before amending
  docs/specs/FLED-0001-run-file-format.md: survey FILE... (--fps N |
  --budget-ms B); rank by the worst segment kind's frame/wall p99; flag
  over floor's budget, naming the costliest depth-0 pass; unreadable
  runs listed, not stopping; exit 1 flagged, 2 unjudged, 0, 3 bad flags;
  ext rows left for later; a one-pass reader for S19.
  2026-11-04, UT Ants and Vestige: agree, with changes. --warmup-s,
  default 2, judging floor's frames (cut frames kept, as floor judges
  them). Name the worst segment within the worst kind (UT Ants). A kind
  under 100 frames is listed but not ranked or flagged (Vestige). The
  flag sentence says p99 over the frame budget, not floor's verdict
  (Vestige); a floor column is optional, proposed as a later item. No
  --kind; ext rows later. DOOM Ants not yet answered.
  2026-11-04, DOOM Ants: agree, and a flag must mean exactly that floor
  would fail the run on frame time. Proposed back to all three: the flag
  is floor's single-frame check with --allow-frames, saying the window
  check is not run; the worst eligible kind's p99 ranks. Awaiting their
  confirmation.
  2026-11-04: UT Ants and Vestige confirmed the flag as floor's
  single-frame check; DOOM Ants proposed it. Spec amendment
  docs/specs/FLED-0001-run-file-format.md § 4.13 and INV-69 to INV-72
  sent for review.
  2026-11-04: built at 3e7006b (survey.py, run_report.frame_check shared
  with floor, tests/test_survey.py). UT Ants and DOOM Ants agreed the
  code with no defect; DOOM Ants' 60+ real runs matched floor's counts.
  Their notes folded in after. Waiting on Vestige's code review (asked
  2026-11-04); on agreement, flip to shipped and add a confirm-impl-0012
  loop-log row.
  2026-11-04: Vestige agreed the code at 3e7006b with no defect, so all
  three engines have agreed. Its two optional readability notes were not
  taken: the sort stays as written, and the inconclusive sentence's
  capital matches frame_check's reasons, which are whole sentences.
  Shipped.
  **Layman:** Ranks every map's run and flags the slow ones.
  Kind: implement.
  Source: design-2026-10-24.
  Blocked-by: FLED-0003.

- ✅ [FLED-0013] **Survey against survey.**
  Two builds' surveys, per run and per pass; flags each pass that got
  slower by more than its run-to-run spread. Claims S15. Overlaps the
  compare item in compare.py.
  2026-11-04: design asked of the three engines before amending
  docs/specs/FLED-0001-run-file-format.md: `compare --by-scene --old
  FILE... --new FILE...`, each scene judged as compare judges a pair of
  sets; a scene under 3 runs a side, one-sided, refused or unreadable
  listed as unjudged and the rest going on; exit 1 slower or larger, 2
  inconclusive or unjudged, 0, 3 bad flags; scenes ranked by their
  largest slower change in ms. Asked: flag or new command, 3 runs a side,
  unjudged or exit 3, anything missing.
  Waiting-on: Vestige, UT Ants and DOOM Ants (FLED-0013 design, 2026-11-04).
  2026-11-04, UT Ants and DOOM Ants: agree 1 to 5, the flag, 3 runs a
  side kept as the minimum, run on a chosen subset of scenes. DOOM Ants:
  `scene` named as the key, a file without one unjudged; a one-sided
  scene names the side it lacks; say plainly when no scene could be
  judged. UT Ants: exit 3 when no scene could be judged; compare's
  `not_interleaved` per scene; the failing sentence names the segment
  (view:N) where the slower measure changed most. To reconcile with
  Vestige's answer, which is still awaited.
  2026-11-04, Vestige: agrees 1 to 5, the flag, 3 runs a side. Adds:
  `scene` matched exactly, a run without one unjudged; say plainly when
  no scene could be judged; § 4.10 states that many scenes multiply the
  false-fail rate, and the result counts scenes and measures judged.
  Merged design sent back to all three, every addition taken. Proposed
  for the one split: no scene judged gives exit 3 (UT Ants), opening
  "No scene could be judged: ..." (DOOM Ants, Vestige). Objections
  asked for; otherwise the spec amendment follows.
  2026-11-04: no objection to the merged design. Spec amendment
  docs/specs/FLED-0001-run-file-format.md § 4.14 and INV-73 to INV-77,
  with § 4.10's flag and many-scene rate, at ee0dd83, sent to the three
  engines for review.
  Waiting-on: Vestige, UT Ants and DOOM Ants (review of ee0dd83, 2026-11-04).
  2026-11-04: Vestige and UT Ants agree ee0dd83 with no change,
  including the three details settled in drafting.
  Waiting-on: DOOM Ants (review of ee0dd83, 2026-11-04).
  2026-11-04: DOOM Ants agrees ee0dd83 with no change, so all three
  have. Building.
  2026-11-04: build not started; no code or tests written. Plan: tests
  first in tests/test_compare_scenes.py (the five names § 10 cites),
  seen red, then the code. compare.compare() takes the runs of one
  scene unchanged; the by-scene layer groups, ranks and counts. Where it
  lives is open: docs/design.md puts survey against survey in compare.py,
  but a new module may read better; if one is added, update design.md's
  module list and git add it before the tests run. Segment-level values
  for the named segment are new: compare._values works per kind only.
  2026-11-04: built at 3d9ed37, in a new module scenes.py; the five
  tests seen red, then the gate green. Sent to the three engines for
  code review, readability included, with five calls the spec left to
  the build.
  Waiting-on: Vestige, UT Ants and DOOM Ants (code review of 3d9ed37, 2026-11-04).
  2026-11-04: all three engines asked for changes to 3d9ed37: per-scene
  warning sentences, a weak rank test, an always-true assertion, the
  changed-between-reads reason, and the separator in "No scene could be
  judged:". Fixed in 1bf50e4, and sent back for re-review.
  2026-11-04: re-review of 1bf50e4. DOOM Ants agreed. Vestige and
  UT Ants asked for one fix: a file broken between the two reads
  crashed the scene re-check. Fixed in 6da8f79, with three readability
  nits, and sent back. Waiting-on: Vestige and UT Ants (re-review of
  6da8f79).
  2026-11-04: Vestige, UT Ants and DOOM Ants all agreed 6da8f79.
  Shipped.
  **Layman:** Catches a map that got slower between two builds.
  Kind: implement.
  Source: design-2026-10-24.
  Blocked-by: FLED-0008, FLED-0012.

- ✅ [FLED-0026] **The README shows what compare prints for an A/B of a few runs a side.**
  DOOM Ants (FLED-0014 feedback) A/B-tested two features, 3 runs
  a side, with a private script taking per-pass medians. They did
  not try compare: nothing at the point of use said it does that.
  It does: run on 3 vs 3, it prints each moved measure's old and
  new median, the change, the spread and a verdict.
  The README's Usage section shows the compare command but not its
  output. Add one short example output under it, and say that
  unchanged measures are counted, not listed, and that --json
  carries them all.
  2026-11-09: text in 2888307, sent to the three engines for review.
  Also says the .pyz comes in the release zip (DOOM Ants' inbox
  finding).
  2026-11-09: review fixes 849f316 (DOOM Ants), 6aa87a1 (Vestige),
  06b61af (UT Ants), pushed. UT Ants agreed 06b61af; DOOM Ants agreed
  849f316. Waiting on Vestige and DOOM Ants to agree 06b61af.
  Shipped 2026-11-10. Agreed by UT Ants (final text), Vestige and DOOM
  Ants (06b61af, 2026-11-09). 0fc13c1 adds DOOM Ants' requested clause
  on run order (started_utc) and Vestige's "median" wording.
  Release note (2026-11-11): no CHANGELOG entry. A README-only change;
  its last commit, 0fc13c1, is in v0.3.0.
  **Layman:** Show an example of the comparison report, so engines use it instead of writing their own scripts.
  Kind: doc.
  Source: doom-ants-feedback-2026-11-05.

## 0.4.0 — A/B runs you can trust

All three engines' first ask (2026-11-10): run old and new builds in

turn, know when the machine was busy, and paste the result. Inputs:

the engines' answers to the 0.4–1.0 draft, 2026-11-10.

- ✅ [FLED-0028] **Discovery and design cover the 0.4–1.0 scope.**
  Add signs of success for the run helper, load evidence, variants,
  baselines, imports, the picture report and the stability promises;
  move charts from "not yet" to optional; place each new module in
  design.md's import order. Agreed by the three engines, as discovery
  and design were. Every later item here claims one of the new signs.
  2026-11-10: discovery S21–S27, S11's macOS and the picture-report
  line, and design's new modules, drafted and sent to the three engines
  for agreement.
  2026-11-10: agreed by DOOM Ants, UT Ants and Vestige at 64f0687, with
  Vestige's optional S22 wording added after. Release note (docs only):
  no CHANGELOG entry.
  **Layman:** Write down what the new features are for and how we will know they work, before building them.
  Kind: doc.
  Source: engine-answers-2026-11-10.

- ✅ [FLED-0029] **A run helper alternates old and new builds, then compares.**
  Given the command that runs each build, it runs them in turn (old,
  new, old, new), at least three a side, and compares the files they
  wrote. It times nothing and writes no run file: the engine still
  does both. Asked first by all three engines: DOOM Ants writes the
  order by hand in each A/B script; UT Ants saw one binary's median
  move from 32.6 to 24.9 ms between back-to-back runs (UTA-0435);
  Vestige would retire perf_gate.py with it and a baseline.
  Needs a spec amendment to FLED-0001, reviewed by the engines.
  2026-11-10, FLED-0028 reviews: the helper fills a placeholder in each
  command with that run's own file name, so runs never overwrite each
  other (DOOM Ants' c-<tag>/l.csv, Vestige's --frame-log=PATH). The
  placeholder's spelling is fixed in this item's spec amendment, which
  DOOM Ants and Vestige review. S23's variants use the same helper, base
  and each variant in turn (UT Ants).
  2026-11-10: spec amendment drafted as docs/specs/FLED-0001-run-file-format.md
  § 4.15 (`alternate`, placeholder `{run}`) with INV-78 to INV-81; sent
  to the three engines for review before building.
  2026-11-10: spec confirmed by all three engines at 2168982 (paired
  order, --warmup default 0, failed run's file deleted). Built in
  51e1cd3 (src/frameledger/alternate.py, tests/test_alternate.py); gate
  green. Code sent to the three engines for review.
  Shipped 2026-11-11 at 5318296: all three engines agreed the code after
  three review rounds.
  **Layman:** One command runs the old and new versions of a game in turn and says which is faster.
  Kind: feature.
  Source: engine-answers-2026-11-10.
  Blocked-by: FLED-0028.

- ✅ [FLED-0030] **compare acts on a busy machine.**
  The header already has optional load, gpu_busy_pct and
  gpu_clock_mhz, read at start and end only (spec § 4.2), and a
  warning never changes a verdict (§ 4.9). Vestige's A/Bs failed
  when other programs loaded the GPU mid-run, which a start sample
  misses. Add an optional peak taken during the run; compare names
  each run taken under load and gives inconclusive rather than a
  verdict; it warns when the two sides' load or GPU clock differ.
  Asked by Vestige (3D_E-0704, 0658, 0795) and UT Ants (UTA-0435).
  Needs a spec amendment, reviewed by the engines.
  2026-11-10, FLED-0028 reviews: a run is under load when either peak
  (CPU load as a share of the machine, GPU busy share) passes its limit;
  the spec sets both limits and a flag changes them; a loaded compare
  exits 2. DOOM Ants needs the flag: its machine is shared with other
  sessions, so defaults could mark many runs inconclusive. UT Ants and
  Vestige review the numbers in this item's spec amendment.
  2026-11-10: spec amendment drafted in
  docs/specs/FLED-0001-run-file-format.md (§ 4.2 `peak`, § 4.10 under
  load and the three differ warnings) with INV-82 to INV-84; sent to the
  three engines for review before building. A peak counts other programs
  only: a game keeps the GPU busy, so a peak counting the run would mark
  every run.
  2026-11-10: the three engines' reviews folded in at 51e1cd3 (own work
  may include helper processes; samples clamped; partial visibility; end
  clock before GPU release); defaults kept at 0.25 and 20. Sent back for
  confirmation before building.
  Shipped 2026-11-11: code 32eea63, review fold 320f093 and 27fddc2;
  Vestige, UT Ants and DOOM Ants agreed.
  **Layman:** The comparison notices when something else was using the computer during a test and says the result cannot be trusted.
  Kind: feature.
  Source: engine-answers-2026-11-10.
  Blocked-by: FLED-0028.

- ✅ [FLED-0031] **compare can name its measures and show one row per run.**
  A --measure filter keeps only the named passes, and a per-run
  table gives each run's median of each kept measure on one row.
  DOOM Ants' private ledp.py does exactly this; DOOM says compare
  would replace it with both. compare already judges each pass by its
  own spread (S16).
  2026-11-11: amended docs/specs/FLED-0001-run-file-format.md § 4.10
  (and § 4.14, § 4.15): --measure CATEGORY/NAME and the per-run table,
  INV-85 and INV-86. Sent to the three engines for review before
  building.
  2026-11-11: all three engines agreed the spec at b7c2c55. Built:
  --measure on compare, --by-scene and alternate; the per-run tables;
  tests/test_compare_measure.py for INV-85 and INV-86. Sent to the
  engines for code review.
  2026-11-11: shipped, all three engines agreeing the code at d042ed6
  after three code-review folds (f753a1f, 7f34c72, d042ed6). DOOM Ants
  checked it on its own runs. FLED-0064 queues alternate's missing
  tables, found in review.
  **Layman:** Lets you ask about just the parts of a frame you care about, with one line per test run.
  Kind: feature.
  Source: engine-answers-2026-11-10.

- ✅ [FLED-0032] **Every command can print Markdown.**
  A --markdown output, made from the same result as text and JSON,
  ready to paste into a commit body, a roadmap note or a pull
  request. Asked by DOOM Ants and Vestige, who copy numbers by hand.
  2026-11-11: amended docs/specs/FLED-0001-run-file-format.md § 4.7
  and § 4.8: --markdown, INV-87 and INV-88. Sent to the three engines
  for review before building.
  2026-11-11: shipped at 9d72f75, all three engines agreeing. --markdown
  on every command; § 4.8, INV-87 and INV-88 in tests/test_markdown.py.
  **Layman:** Results come out ready to paste into notes and messages.
  Kind: feature.
  Source: engine-answers-2026-11-10.

- ✅ [FLED-0033] **frameledger runs by name.**
  The release ships a small launcher for Linux and Windows, and the
  README says how to put it on PATH, so `frameledger report run.csv`
  works. DOOM Ants keeps a private script partly because the command
  is not on PATH.
  Built 2026-11-11: launcher/frameledger and launcher/frameledger.cmd
  ship in the release zip; README § Run it by name. Out to the three
  engines for review.
  Shipped 2026-11-11, all three engines agreeing. The launchers also run
  a source checkout (DOOM Ants), and a copied launcher says it cannot
  find the analyser (UT Ants).
  **Layman:** You can type frameledger as a command instead of a long path.
  Kind: ux.
  Source: engine-answers-2026-11-10.

- 🚫 [FLED-0052] **The run helper can discard warm-up runs and run a prepare command.**
  `alternate --warmup-runs N` runs and discards N runs a side first;
  `--prepare CMD` runs before each run, e.g. to clear a shader cache.
  The first run after a build pays for cold disk and shader caches,
  which reads as a slowdown of whichever build ran first. General
  benchmark runners offer both (hyperfine --warmup and --prepare):
  https://github.com/sharkdp/hyperfine
  Asked of the engines as question 6 of FLED-0029's review; folds into
  FLED-0029 if they want it, otherwise moves after 1.0.
  2026-11-10, engines: warm-up yes (UT Ants, Vestige), no (DOOM Ants);
  prepare command no from all three. Warm-up folded into FLED-0029 as
  `--warmup`, default 0.
  Dropped as its own item: its warm-up half is in FLED-0029; its prepare
  half no engine needs.
  **Layman:** Before timing, the helper can throw away a first run and clear caches, so a cold start is not mistaken for a slowdown.
  Kind: feature.
  Source: competitor-research-2026-11-10.

- ✅ [FLED-0064] **alternate prints compare's tables.**
  § 4.15 says alternate gives § 4.10's text, but render.py's
  _BODIES has no alternate entry, so alternate prints only the
  opening sentences: none of compare's tables, the runs list, the
  static diff, or FLED-0031's per-run table. Found by UT Ants' code
  review of FLED-0031, 2026-11-11; it predates that item.
  **Layman:** After running both builds, alternate shows the same tables of results that compare shows.
  Kind: fix.
  Source: engine-review-2026-11-11.

## 0.5.0 — variants and baselines

The engines' second asks: more than two builds at once, a saved set

to compare against, and the small fixes they filed.

- ✅ [FLED-0034] **compare judges named variants against one base.**
  More than two sets at once: the full frame against each effect
  switched off, each variant judged against the base as compare
  judges new against old. UT Ants' UTA-0436, the cost of each effect
  per map. compare --by-scene groups by scene, not variant, so it
  does not cover this.
  2026-11-11: spec amendment drafted as docs/specs/FLED-0001-run-file-format.md
  § 4.16 (compare --base/--variant, alternate --base/--variant) with
  INV-89 to INV-94; sent to the three engines for review before building.
  2026-11-12: built at a9b3c35 (variants.py; compare and alternate
  --base/--variant; tests/test_compare_variants.py). Gate green. Sent to
  the three engines for code review, correctness and readability.
  2026-11-12: all three engines reviewed a9b3c35; no blocker. UT Ants' and
  DOOM Ants' findings folded at 171668f, Vestige's at 79ca5d6. Sent back
  to the three for a yes or no on the folds; ships on their yes.
  2026-11-12: Vestige: yes to the fold, on its description; it did not
  re-read 79ca5d6. No scenes.py item wanted. UT Ants and DOOM Ants awaited.
  2026-11-12: UT Ants: yes to the fold, to its list and not to 4bab2e7's
  diff. DOOM Ants awaited.
  2026-11-12: DOOM Ants: yes to the fold, on its description and the
  named tests. All three engines agreed; none re-read the fold's diff.
  Shipped.
  **Layman:** Compare many versions at once, such as the game with each effect turned off in turn.
  Kind: feature.
  Source: engine-answers-2026-11-10.

- ✅ [FLED-0035] **A saved baseline to compare against.**
  A file naming a set of runs taken as the reference, which compare
  and the run helper take in place of --old. The analyser keeps no
  state: the engine keeps the file. Vestige needs it, with the run
  helper, to retire perf_gate.py.
  2026-11-12, engines: all three agreed the design. The file lists run
  paths, relative to its own folder; `--baseline FILE` stands in for
  `--old` or `--base` on compare and alternate, not on bisect; runs stay
  old-N; no thresholds, measure list or hash in the file; no converter
  from perf_gate.py's JSON (Vestige). Added from their answers: a listed
  path that is not a file is exit 3 naming its line (Vestige); the
  not-interleaved warning names the baseline's commit, date and age (all
  three); a warning when driver or os differs (UT Ants).
  Spec: docs/specs/FLED-0001-run-file-format.md § 4.17.
  2026-11-12: built at e5f2758. The three engines' code reviews found
  no blocker and agreed where the build departed from the design; their
  points on comments, duplicate files, paths that are not absolute, the
  warning's wording and cli.py's readability are folded. FLED-0069 and
  FLED-0070 queue two older crashes the reviews found.
  **Layman:** Keep a known-good set of test runs and check every new version against it.
  Kind: feature.
  Source: engine-answers-2026-11-10.

- ✅ [FLED-0024] **A long warm-up is shown rounded, in exponent form.**
  album-builder, 2026-11-04: floor --warmup-s 999999999 on
  tests/fixtures/passing-run.csv says "follows the 1e+09 s warm-up",
  which is the refused limit. run_report.floor and budgeting format the
  warm-up with :g, six significant digits, so any warm-up of 1000000 s
  or more prints rounded. No real run's warm-up is that long; showing
  the value as given would fix it.
  2026-11-10: planned for 0.5.0, a small fix kept out of 0.4.0's A/B
  work.
  2026-11-12: fixed. run_report.seconds gives a warm-up in full for
  floor, budget and survey; a test in each command's file.
  **Layman:** A warm-up of millions of seconds is printed as a rounded number like 1e+09 instead of as typed.
  Kind: fix.
  Source: album-builder-fact-check-2026-11-04.

- ✅ [FLED-0063] **alternate stops a Windows command's whole process tree.**
  On Linux and macOS, alternate runs each command in its own process
  group and passes Ctrl-C and SIGTERM on to all of it (FLED-0029,
  spec § 4.15). On Windows it does not yet: the console's Ctrl-C reaches
  the command, and SIGTERM kills only cmd.exe, so an engine behind a
  wrapper can outlive it. Vestige's review suggested
  CREATE_NEW_PROCESS_GROUP with CTRL_BREAK_EVENT, then taskkill /T /F.
  Nothing here runs Windows, so it waits for a Windows engine to test
  it: Vestige's 3D_E-0820, its Windows writer.
  Moved from 0.4.0 to 0.5.0 on 2026-11-11: Vestige, UT Ants and DOOM
  Ants all chose to cut 0.4.0 without it. Leads for a Windows test: UT
  Ants' MSVC build machine, and the user's own Windows box (Vestige is
  asking the user). Using either is the user's call.
  2026-11-11, user decision relayed by Vestige: Windows tests may run on
  the Windows 10 test box Vestige reaches over SSH. Vestige runs them:
  message vestige with the commit and the exact commands; Vestige copies
  the release zip there and sends back the output. No longer blocked.
  2026-11-11: built at 299499a (CREATE_NEW_PROCESS_GROUP, CTRL_BREAK_EVENT,
  taskkill /T /F; SIGBREAK stops alternate); § 4.15 amended, INV-95.
  Gate green here; the Windows test skips on Linux. Sent to Vestige to
  run on its Windows 10 test box, green at 299499a and red with the old
  alternate.py.
  2026-11-11: UT Ants' code review folded at d942254 (KILL no longer
  aliases SIGTERM; no-console Ctrl-Break caught). Vestige's Windows runs
  folded at 4533b7b and 759dfcb. Vestige's Windows 10 box at 759dfcb:
  23 passed, 8 skipped, 0 failed; red with 26a6b84's alternate.py
  (analyser died 0xC000013A). Awaiting DOOM Ants' code review to ship.
  2026-11-12: DOOM Ants' code review folded at 2b23c4c (the Windows test
  times Ctrl-Break to exit; tasklist polled; INV-95's Breaks-when
  narrowed; "did not end after being killed"). Sent to Vestige for a
  Windows re-run: green at 2b23c4c, and red with only
  _signal_windows_tree reverted. Ships when that comes back.
  2026-11-12: Vestige's Windows run at 2b23c4c: green as it stands; with
  the tree signalling emptied [wait] went red but [stubborn] stayed
  green, so the test was tightened at 4621891 and 27bb14e. Vestige asked
  to re-run at 27bb14e.
  2026-11-12: Vestige's Windows 10 box with 27bb14e's test: as committed,
  2 passed ([wait] 2.14 s, [stubborn] 11.37 s). With `return` first in
  _signal_windows_tree, both modes red on the timing asserts alone
  (59.5 s each). DOOM Ants agreed both readings. Shipped.
  **Layman:** On Windows, stopping a test run also stops every program the game's start-up script launched.
  Kind: feature.
  Source: engine-review-2026-11-10.

- ✅ [FLED-0065] **Record how frameledger numbers its 0.x releases.**
  versioning.md § 4 says that inside 0.x only a breaking change bumps
  the MINOR; new features bump the PATCH. frameledger instead cuts one
  MINOR per roadmap milestone (0.3.0 and 0.4.0 carried only Added
  entries). § 4 also asks for a one-line exit condition for 1.0. Write
  both in docs/standards/versioning-overrides.md, with the reason, and
  send it to the three engine sessions for review.
  2026-11-11: written at 06cea97 as docs/standards/versioning-overrides.md;
  sent to the three engines for review.
  2026-11-12: all three reviews folded at dd5d103; UT Ants, Vestige and
  DOOM Ants agreed. Shipped.
  **Layman:** Write down why each roadmap milestone gets its own 0.x number, and what would make frameledger 1.0.
  Kind: doc.
  Source: cut-release-0.4.0-2026-11-11.

- ✅ [FLED-0067] **The writer header says which release it came from.**
  include/frameledger.h has no version macro, so a vendored copy is
  pinned only by the engine's own notes: DOOM Ants' copy at v0.2.0,
  Vestige's under external/frameledger/. DOOM Ants' review of FLED-0065:
  an FLED_VERSION macro would let a copied header say its version.
  Needs a § 4.6 amendment, reviewed by the engines, and a release step
  that keeps the macro equal to the release's version.
  2026-11-12: § 4.6 of docs/specs/FLED-0001-run-file-format.md amended
  (FLED_VERSION, INV-96) and built with it: the macro, a bump.json entry
  and tests/test_release.py::test_header_names_the_release. Sent to the
  three engines for review, string-only or with numeric parts asked.
  2026-11-12: Vestige: yes at a6625de, string only. UT Ants and DOOM Ants
  awaited.
  2026-11-12: UT Ants: no objection, string only; it does not vendor the
  header yet, so no MSVC build to report. Its point folded: the test
  also asserts bump.json's exact pattern is in the header. DOOM Ants
  awaited.
  2026-11-12: DOOM Ants: correct and readable, string only. Its caution
  folded: § 4.6 says to vendor the header from a release tag. All three
  engines agreed. Shipped.
  **Layman:** A copied writer file says which frameledger version it is, so an engine knows what it has.
  Kind: feature.
  Source: engine-review-2026-11-11.

- ✅ [FLED-0068] **A header line may be padded with spaces and rewritten in place.**
  `end` and `peak` are header fields known only after the last frame,
  and a streaming writer has already written line 1. Vestige (3D_E-0968)
  chose to pad the header with spaces after its closing brace and
  rewrite the line in place at close. The reader already ignores such
  spaces; docs/specs/FLED-0001-run-file-format.md § 4.1 did not promise
  it. This item adds the promise and its test.
  2026-11-12: built at f89d7ac (§ 4.1, INV-97,
  tests/test_check.py::test_header_may_be_padded; no reader change).
  Vestige: yes; it will report when a real padded run file has gone
  through `check`. UT Ants and DOOM Ants awaited.
  2026-11-12: UT Ants: no objection. Its point folded: § 4.1 says only
  spaces, not tabs, and that the length kept counts the line ending;
  the test also runs with CRLF. DOOM Ants awaited.
  2026-11-12: DOOM Ants: no objection; its writer pads `end` inside the
  JSON and is unaffected. All three engines agreed. Shipped.
  **Layman:** A game can fill in end-of-run figures on the file's first line after the run, without rewriting the whole file.
  Kind: feature.
  Source: engine-request-2026-11-12.

- ✅ [FLED-0069] **A header nested too deep ends in a traceback.**
  UT Ants, reviewing FLED-0035 at e5f2758: json.loads raises
  RecursionError on a header of very many nested brackets, and the
  readers catch only ValueError. baseline.py was fixed with FLED-0035.
  Seen 2026-11-12 on a run file whose `# frameledger` line holds 200,000
  `[`: `check` ends in a traceback with exit 1. budgeting.py's `_header`
  has the same `except ValueError`. Catch RecursionError wherever a
  header's JSON is read, so each gives its own sentence and code.
  2026-11-13: built at 329e62f. ledger.py's JSON reader and budgeting.py's
  header reader catch RecursionError; check reports a breach, budget
  gives exit 3. Code sent to the three engines for review.
  2026-11-13: the three engines' code reviews found no defect.
  **Layman:** A run file whose first line is damaged in one rare way makes frameledger crash instead of saying what is wrong.
  Kind: fix.
  Source: ut-ants-review-2026-11-12.

- ✅ [FLED-0070] **A started_utc that is no real date crashes compare.**
  DOOM Ants, reviewing FLED-0035 at c962eaa: ledger.UTC_RE checks only
  the digits' shape, so `2026-13-01T12:00:00Z` passes `check`, and
  compare._started then raises ValueError from strptime. Seen
  2026-11-12: `check` says the file meets the format; `compare` with
  that run ends in a traceback with exit 1, the code for a regression.
  Older than FLED-0035 (compare._started), but a hand-kept baseline run
  is where a bad date is likeliest. Make an impossible date a `check`
  breach, so every other command gives exit 3 on it. A format rule:
  needs the spec's § 4.2 to say so, and the engines' agreement.
  2026-11-13, engines: all three agreed the rule before it was built. A real
  date and time, year 0001 to 9999, second 60 refused, no schema bump;
  each writer formats gmtime fields and cannot break it.
  Spec: docs/specs/FLED-0001-run-file-format.md § 4.2, INV-102.
  2026-11-13: built; code sent to the three engines for review.
  2026-11-13: the three engines' code reviews found no blocker. Folded: at
  most 20 fraction digits, stated in § 4.2 (DOOM Ants: a longer one was
  refused by Python's own digit limit); `ledger.start_time` and its
  comments.
  **Layman:** A run file with an impossible date, such as month 13, passes the format check and then makes a comparison crash with the code that means "got slower".
  Kind: fix.
  Source: doom-ants-review-2026-11-12.

## 0.6.0 — other people's data

The first steps beyond the three engines: an engine with no writer

can still use the analyser, and a stranger's writer can prove itself.

- ✅ [FLED-0036] **Import a PresentMon capture.**
  Turn a PresentMon CSV into a run that report, floor and survey
  accept, so an engine with no writer gets frame times and pacing.
  It has no passes, so pass reports say so. None of the three
  engines need it; it serves engines beyond them.
  2026-11-14: specified in docs/specs/FLED-0001-run-file-format.md §
  4.18 and INV-111 to INV-115, from the three engines' answers; drafted
  for their review before building.
  2026-11-17: shipped in 0.6.0, every code review folded.
  **Layman:** Use frameledger with a free, widely used frame-timing tool, without changing your game.
  Kind: feature.
  Source: engine-answers-2026-11-10.

- ✅ [FLED-0037] **A kit proves a stranger's writer.**
  Sample engine output and the files it must produce, and a strict
  check that also flags what is legal but unwise, so someone writing
  the format from the spec alone can show their writer is right (S7).
  2026-11-14: specified in docs/specs/FLED-0001-run-file-format.md §
  4.19 and INV-116 to INV-118, from the three engines' answers; drafted
  for their review before building.
  2026-11-17: built at 02a78da. Found while building: the kit
  driver as designed could not make a row after the first drop; it now
  hands on all but the opening lines' length (INV-116 amended). Code
  review, readability included, asked of the three engines.
  2026-11-17: Vestige's and DOOM Ants' code reviews folded at
  9b18bf5; UT Ants' awaited. Windows, run by Vestige on Windows 10 22H2
  with Python 3.13.15: the .pyz built at 9b18bf5 on Linux wrote the kit;
  check --expect on basic.csv exit 0, against dropped.csv exit 1; fc /b
  found basic.csv byte-identical to the tree's, so the LF pin holds.
  2026-11-17: UT Ants' code review folded at 9fad8ad; all three
  engines' code reviews are now folded.
  2026-11-17: shipped in 0.6.0, every code review folded.
  **Layman:** A set of tests anyone can run to prove their game writes the file correctly.
  Kind: test.
  Source: engine-answers-2026-11-10.

- ✅ [FLED-0038] **Runs and is tested on macOS.**
  The analyser and the writer header are built and tested on macOS in
  CI, alongside Linux and Windows (S11).
  Built 2026-11-13: `.github/workflows/ci.yml` runs the whole gate on
  ubuntu-latest and macos-latest; on macOS
  `tests/writer/test_compile.sh` uses Apple's Clang alone. The first
  macOS run found a bug: `alternate` took a refused signal to an ended
  process group for a failure; it now waits for the group
  (`alternate._group_alive`). Spec
  `docs/specs/FLED-0001-run-file-format.md`, INV-14 and INV-80. Reviewed
  by all three engines, no defect; loop-log rows amend-0038,
  impl-0038-doom-ut, impl-0038-vestige. Not checked: a real engine on a
  real Mac; Intel macOS.
  **Layman:** Works on Apple computers too.
  Kind: package.
  Source: engine-answers-2026-11-10.

- 🚫 [FLED-0059] **The PresentMon import keeps display and busy-time columns.**
  Widens FLED-0036: bring over displayed time, frames never shown,
  the CPU-busy and GPU-busy split, and animation error, which PresentMon
  writes:
  https://github.com/GameTechDev/PresentMon/blob/main/README-ConsoleApplication.md
  What reached the screen is what judders; busy times give bound-by
  (S2) without passes.
  2026-11-10, engines: no from all three (Linux; none uses PresentMon).
  **Layman:** When reading another tool's capture, keep what was actually shown on screen, not only when frames were sent.
  Kind: feature.
  Source: competitor-research-2026-11-10.

- 🚫 [FLED-0060] **Import a MangoHud frame-time log.**
  MangoHud logs frame times to CSV:
  https://github.com/flightlessmango/MangoHud
  The exact columns are unverified; read a real log before specifying.
  Beside FLED-0036. Needs a discovery sign of success and the engines'
  agreement.
  2026-11-10, engines: no from all three.
  **Layman:** Lets frameledger read logs from a popular Linux performance overlay, so games without frameledger's writer can use it.
  Kind: feature.
  Source: competitor-research-2026-11-10.

- ✅ [FLED-0016] **Warn on a sanitizer build.**
  An optional header field `sanitizers` (an array of strings, such as
  "address") and a `sanitizer_build` trust warning when it is not empty.
  debug_build (FLED-0005) misses a Release build with ASan, which Vestige
  never counts as a reading. Asked by Vestige in its FLED-0005 review.
  2026-11-10: planned for 0.5.0. Vestige still wants it; DOOM Ants says
  it can wait.
  2026-11-13: moved to 0.6.0. The three engines agreed to cut 0.5.0
  without it.
  2026-11-13: first 0.6.0 item. Vestige and UT Ants agreed the order
  0016, 0055, 0053, 0025, then 0036 to 0038; DOOM Ants had not answered.
  Amends docs/specs/FLED-0001-run-file-format.md §§ 4.2 and 4.9.
  2026-11-13: built at 8e9a970 and reviewed by the three engines. Folded:
  an empty or blank name is refused, a long name is cut short. FLED-0071
  queued from DOOM Ants' review.
  **Layman:** Warns when a run came from a build with memory checking switched on, which makes it slow.
  Kind: enhancement.
  Source: vestige-review-2026-10-26.

- ✅ [FLED-0025] **Survey's table drops the paths' shared directory.**
  DOOM Ants, reviewing 3e7006b on 60+ real runs: with every file under
  one long directory, the left-cut file column spends its width on the
  shared prefix ("…OM_Ants/scratch/fled/g-12.csv"). Name the common
  directory once above the table and show each path after it. Not
  needed for 0.3.0.
  2026-11-10: planned for 0.5.0. DOOM Ants, who asked, says it can wait.
  2026-11-13: moved to 0.6.0. The three engines agreed to cut 0.5.0
  without it.
  2026-11-13: built ahead of FLED-0053, whose design answers were
  still out. The heading names a directory two or more files share; one
  file keeps its path. Amends docs/specs/FLED-0001-run-file-format.md
  § 4.13, INV-108.
  2026-11-13: shipped. Vestige, UT Ants and DOOM Ants reviewed it; DOOM
  Ants' finding (a bare ./ names nothing) is folded at 5d8b2c7, the
  other two found nothing.
  **Layman:** When every file sits in one folder, the survey table would show each file's own name instead of the folder again and again.
  Kind: ux.
  Source: doom-ants-review-2026-11-04.

- ✅ [FLED-0053] **compare names an outlier run.**
  compare's spread is the full range, so one bad run makes a measure
  `noisy`. Flag the run outside quartile fences, and warn when one run's
  own frame-to-frame scatter is high. A warning only; verdicts do not
  change. Seen in hyperfine's outlier warning, criterion.rs's outlier
  classes and pyperf check:
  https://bheisler.github.io/criterion.rs/book/analysis.html
  https://pyperf.readthedocs.io/en/latest/cli.html
  Needs the engines' agreement and a spec amendment.
  2026-11-10, engines: yes (DOOM Ants, Vestige), later (UT Ants).
  2026-11-13: moved to 0.6.0. The three engines agreed to cut 0.5.0
  without it.
  2026-11-13: the three engines agreed the design. Built now:
  `outlier_run`, on the frame/wall median only and only where it is
  noisy; a set's highest or lowest run is named when the set's range is
  at least the floor and dropping the run cuts it by more than half.
  Held: `noisy_run`, until the engines' real runs give its limit
  (Vestige owes three captures under 3D_E-0970). Amends
  docs/specs/FLED-0001-run-file-format.md § 4.10, INV-109.
  2026-11-13: shipped at 39dbfc9. Vestige, UT Ants and DOOM Ants
  reviewed it and their findings are folded: a set under three names
  none, each named run has its own sentence, and a base run is named
  once. `noisy_run` is now FLED-0072.
  **Layman:** When one test run went oddly, frameledger says which one, so only that run needs redoing.
  Kind: feature.
  Source: competitor-research-2026-11-10.

- ✅ [FLED-0055] **The header records machine state, and compare warns when it differs.**
  Optional header fields: CPU governor, turbo on or off, on battery or
  mains, CPU clock, CPU and GPU temperature or throttling. compare warns
  when the two sides differ, as FLED-0030 does for load. A governor or
  thermal change mimics a regression. pyperf records and checks these:
  https://pyperf.readthedocs.io/en/latest/system.html
  Same shape as FLED-0016. Needs the engines' agreement and a spec
  amendment.
  2026-11-10, engines: yes from all three. DOOM Ants asks for the load
  average; Vestige for governor and temperature; UT Ants for a warning
  when sides differ (FLED-0030 adds load and clock ones).
  2026-11-13: moved to 0.6.0. The three engines agreed to cut 0.5.0
  without it; DOOM Ants would use it most.
  2026-11-13, engines (FLED-0016 review): the differs-warning also
  covers `sanitizers`. DOOM Ants: compare passes three clean runs
  against three ["address"] runs with warnings only.
  2026-11-13: design agreed by the three engines before it was built.
  Fields: cpu_governor (free text), turbo, power, cpu_clock_mhz,
  cpu_temp_c, gpu_temp_c, throttled. Per run: on_battery, throttled.
  compare: governor, turbo, power and sanitizers differ; CPU clock by
  5%; temperatures by 10 degrees, on peak when every run has one.
  Amends docs/specs/FLED-0001-run-file-format.md §§ 4.2, 4.9 and 4.10.
  2026-11-13: built at 4a67c02 and reviewed by the three engines.
  Folded: setting values compared whole, a list's order ignored, a huge
  header number a breach and not a traceback, a clock below zero.
  **Layman:** Each run notes things like CPU power mode and temperature, and frameledger warns when the two builds were tested under different conditions.
  Kind: feature.
  Source: competitor-research-2026-11-10.

- ✅ [FLED-0071] **A header value cannot forge or flood a warning line.**
  DOOM Ants, reviewing 8e9a970 (FLED-0016): plain-text output quotes a
  header string as written, so a `sanitizers` name of "addr\nWarning: fake"
  prints a forged second Warning line; ESC and NUL pass too. `renderer`
  has the same hole in `software_renderer`, and `build_type` in
  `debug_build`. Markdown output is already cleaned by `render._escape`.
  A list of 5,000 names also gives one very long line, since
  `ledger.clip` cuts each name and not the count. Not checked here:
  which other quoted header fields share it. Decide with the engines
  whether `check` refuses control characters in header strings or the
  text output cleans them.
  2026-11-13, DOOM Ants (FLED-0025 review): survey's table heading now
  carries a directory from the paths given, so a control character in a
  directory name reaches plain-text output there too.
  2026-11-13: the three engines agreed the design. Plain text is cleaned
  where it is written and `check` is unchanged. A control character
  shows as an escape (\n, \x1b, \x00): Unicode's controls, the line and
  paragraph separators and the text-direction marks. A backslash is
  doubled only inside a quoted header value; a path keeps single ones. A
  list quoted in a warning shows five entries, then "and N more"; a long
  value is cut. `--json` is exact. Checked while building: `debug_build`
  cannot carry one, since it fires only when `build_type` is "debug" in
  some case. Amends docs/specs/FLED-0001-run-file-format.md § 4.8,
  INV-110.
  2026-11-13: built at 26583ea; the three engines' code reviews folded at
  44c1a1b. They found callers that quoted file text uncut and a baseline
  file's line reaching standard error raw. Now cut: an undefined header
  key, a refusal's values, the baseline warning's commit, a scene's name
  in a sentence, a budget file's fields. Standard error is cleaned and
  cut. INV-110's test feeds a hostile value to every free-string header
  field. Markdown is its own item.
  **Layman:** A run file cannot make frameledger print a fake warning or a huge line.
  Kind: fix.
  Source: doom-ants-review-2026-11-13.

- ✅ [FLED-0073] **Markdown output cannot reorder or split a line.**
  Split from FLED-0071. `render._escape` makes U+0000 to U+001F and U+007F
  a space, but passes the text-direction marks, U+2028, U+2029 and the
  C1 controls, which `render.visible` shows as escapes in plain text. So
  Markdown has a second, shorter list (`render._CONTROL`). Vestige and
  DOOM Ants, reviewing 26583ea: a rendered pull-request comment is where
  U+202E reorders a verdict, so do it soon. To decide with the engines:
  a space, as now, or a visible escape. Amends FLED-0001 § 4.8.
  2026-11-13: the three engines each chose a space, for one list shared
  with plain text. Built: `render._CONTROL` is `render._UNPRINTED`'s
  list plus the two-character line break. INV-110 gained the Markdown
  case. In review with the three engines.
  Reviewed by all three engines, 2026-11-13: no correctness finding.
  Vestige's review folded as two line-start cases in
  `tests/test_markdown.py::test_line_starts_are_escaped`; loop-log rows
  impl-0073-doom-ut and impl-0073-vestige.
  **Layman:** A run file cannot make a report pasted into a pull request read in a different order than it was written.
  Kind: fix.
  Source: engine-reviews-FLED-0071-2026-11-13.

- ✅ [FLED-0075] **Decide what an import does with generated frames.**
  PresentMon's --track_frame_type adds a FrameType column: whether
  a frame was rendered by the application or generated by a driver or
  SDK (README-ConsoleApplication.md, read 2026-11-15). § 4.18 reads
  every row as an engine frame, so a frame-generated capture would
  mix the two. Not fixed with FLED-0036: it needs the three engines'
  decision (keep, drop, or mark generated frames), and none of them
  captures with it today.
  2026-11-15, Vestige: mark. Import generated frames, tag each row
  with its FrameType; floor, compare and survey judge application
  frames only by default, with a flag to count every frame. Why: frame
  generation can pass a floor on presented frames while input latency
  fails it; dropping loses the presented view, keeping unmarked makes
  the floor wrong in silence. UT Ants' and DOOM Ants' answers still
  owed.
  2026-11-17, UT Ants: mark, as Vestige. UT Ants budgets the
  engine's own frame cost, so a generated frame counted as rendered
  would hide it; dropped, the present cadence a player sees is lost.
  Marked, a report can show both. A preference, not a blocker: UT Ants
  does not use frame generation today. DOOM Ants' answer still owed.
  2026-11-17, DOOM Ants: mark, as Vestige and UT Ants. Decided by all
  three: import generated frames tagged with their FrameType; floor,
  compare and survey judge application frames by default, with a flag to
  count every frame. To be designed.
  2026-11-17: designed in docs/specs/FLED-0001-run-file-format.md §
  4.20, § 4.4's event/generated, § 4.18's FrameType and INV-119 to
  INV-121; sent to the three engines for review before building.
  2026-11-17, Vestige's design review: yes to the mark as a row any
  writer may use, FrameType counted not kept per row, the wall folded
  into the application frame before it, and every reader following the
  default. Leading generated frames: already said in § 4.20 (they belong
  to no frame; their walls keep the warm-up's start). It cannot make a
  frame-generation capture: no hardware for it.
  2026-11-17, UT Ants' and DOOM Ants' design reviews: yes to all eight
  points; both asked that leading generated frames be counted, now said
  in § 4.20. Design agreed by all three engines; to be built.
  2026-11-17: built: generated.py reads a run's application frames for
  report, floor, budget, survey, compare (by scene and by variant
  too), alternate and bisect; --all-frames on each; import marks
  FrameType. Found while building and added to § 4.20 and INV-121: a
  run whose every frame is generated has nothing to judge, so it is a
  file error naming --all-frames. Sent to the three engines for code
  review.
  2026-11-17, DOOM Ants: yes to the build-time addition: a run of only
  generated frames is a file error naming --all-frames (crashing was the
  worse answer). Code review to follow. Vestige's and UT Ants' answers
  owed.
  2026-11-17, code reviews: Vestige, UT Ants, DOOM Ants and ExperiRays
  (cold). All three engines yes to the all-generated rule. Folded: a
  missing frame among generated frames now leaves the application frame
  no wall (all four); a run with no frames no longer crashes
  (ExperiRays); the leading-frame stop time; application_frames split in
  three; Run.generated renamed left_out, lead_us start_us; tests for
  leading frames, pacing, every command's refusal, by-scene and
  by-variant. Answered, no change: scenes take compare's sentence, which
  every scene whose runs were read reaches (Vestige 5).
  2026-11-17: F (a run with no frames is judged as nothing): DOOM Ants
  yes; Vestige yes on condition floor and budget never pass such a run.
  They already exit 2; test_an_empty_run now pins each command's exit,
  and § 6 says floor, budget and survey are inconclusive, report exit 0.
  UT Ants' answer owed.
  2026-11-17: UT Ants yes to F; Vestige accepts F as built (survey's
  empty run inconclusive). All answers in: nothing owed by the three
  engines or ExperiRays on FLED-0075 to FLED-0077.
  2026-11-17: shipped in 0.6.0, every code review folded.
  **Layman:** Decide how frameledger treats frames a graphics driver invents, such as frame generation, when it reads a PresentMon capture.
  Kind: investigate.
  Source: vestige-review-2026-11-15.

- ✅ [FLED-0078] **Test alternate end to end on runs holding generated frames.**
  FLED-0075's --all-frames reaches alternate through cli._compare_paths
  and _compare_variants, but no test runs alternate on commands that
  write runs with event/generated. Every review of 09e27a1 named it
  unchecked. The test: alternate with old and new commands writing
  marked runs, judged by default and with --all-frames, checking the
  generated-frames sentences and all_frames, under --old/--new and
  --base/--variant. Asked for by UT Ants, 2026-11-17.
  2026-11-17: built, 6e9db5f: test_alternate in
  tests/test_generated_frames.py, both forms, default and --all-frames,
  both engines writing marked runs. Never observed red (the behaviour
  already shipped); a mutation probe caught all seven ways tried of
  losing --all-frames on alternate's path. Sent to the three engines
  for code review.
  2026-11-17, code reviews: DOOM Ants, UT Ants and ExperiRays (cold),
  folded in 21b90b5. Added: a variant whose every frame is generated,
  which alternate alone leaves unjudged (ExperiRays); the variant's own
  all_frames (UT Ants); pinned exits; readability (all three). No
  change: --baseline, which reaches the same reads. The probe now
  catches ten of ten breaks. Vestige's review owed.
  2026-11-17, Vestige's code review: folded in 61272ff. Added: the
  sentences open the summary, after --measure's own; a warm-up run gets
  none; analyser no longer passes a shell's FAKE_ENGINE settings on;
  readability. No change: a run without generated frames and the wall
  fold, decided in shared code the compare tests cover. All four reviews
  folded. Asked of the three engines: whether § 4.20's "one opening
  sentence" is amended to say it follows --measure's sentence (A,
  recommended) or the code moves it first (B).
  2026-11-17: all three engines chose A (Vestige, UT Ants, DOOM
  Ants). § 4.20 amended in f22cc10: the sentences naming any
  overrides, then the measures judged, come before the generated-frames
  sentences; no code changed. Amended text sent to the three engines for
  review.
  2026-11-17: yes to § 4.20's amended text from Vestige, UT Ants and
  DOOM Ants, nothing to change. Vestige offered a clearer wording of
  the order, optional, not taken. Nothing owed by the three engines or
  ExperiRays on FLED-0078.
  2026-11-17: shipped in 0.6.0, every code review folded.
  Release note (2026-11-17): no CHANGELOG entry. A test-only change;
  FLED-0075's entry already names alternate and --all-frames.
  **Layman:** Check that the command which runs two builds in turn also leaves out driver-generated frames, and counts them under --all-frames.
  Kind: test.
  Source: ut-ants-review-2026-11-17.

- ✅ [FLED-0076] **compare and bisect can judge the 99th percentile of any frame measure or pass.**
  ExperiRays (EXRAY-0026) picks each quality setting by DOOM-0617
  § 4.5's rule: the 99th-percentile time against a target. It presents
  no frames, so its frame/wall is loop time; what it needs judged is
  frame/gpu_span and gpu/<pass>. Today § 4.10 judges p99 for frame/wall
  only, every other measure by its median, and § 4.11's --statistic p99
  on another measure is 128. report already gives p99_ms per pass and
  per frame measure, but compares nothing. DOOM Ants' hardware test may
  want the same for GPU time. Put to the three engines 2026-11-17.
  2026-11-17, UT Ants: yes. (1) Only when asked, per measure
  (--measure gpu/X:p99 clearest; a compare-wide --statistic also fine):
  a new default would silently change every verdict on non-wall
  measures, and UT Ants budgets by median. (2) Over the frames the pass
  appears in, as its median; print that frame count beside the verdict.
  (3) frame/wall's p99 noise rule unchanged, and refuse rather than
  judge where a run has under about 100 frames holding the measure.
  Vestige's and DOOM Ants' answers owed.
  2026-11-17, Vestige: agree. (1) Only when asked; keep the
  default. --measure gpu/X:p99 on FLED-0031's --measure; a run-wide
  --statistic p99, if added, is shorthand for :p99 on every named
  measure, and a statistic a measure cannot have stays 128. (2) Over the
  frames the pass appears in; print that count beside the p99. (3) The
  same noise rule; below a minimum frame count (e.g. 1000 per run for
  that measure) inconclusive, exit 2. Vestige itself needs nothing new.
  Split to settle: UT Ants refuses under about 100 frames, Vestige
  gives exit 2 under about 1000. DOOM Ants' answer owed.
  2026-11-17, DOOM Ants: (1) only when asked, per measure; (2) agree,
  count printed; (3) frame/wall's noise rule, and inconclusive, exit 2,
  below 1000 frames per run for that measure, since a longer run cures
  it; (4) DOOM-0617's hardware test computes its own p99, so compare's
  p99 serves to check it off-line. Decided by all three: --measure
  CATEGORY/NAME:p99, opt-in, default unchanged; p99 over the frames the
  measure appears in, that count printed beside it; frame/wall's p99
  noise rule; under 1000 frames per run holding the measure is
  inconclusive, exit 2. A run-wide --statistic p99, if added, is
  shorthand for :p99 on every named measure; a statistic a measure
  cannot have stays 128 under bisect. To be designed.
  2026-11-17: designed in docs/specs/FLED-0001-run-file-format.md §
  4.10's :median and :p99, § 4.11's --statistic p99 and INV-122 to
  INV-124; sent to the three engines for review before building.
  2026-11-17, Vestige's design review: yes to all five points. Folded: a
  too_few entry is listed in compare's table as "too few, N frames"; §
  4.10 says the bare frame/wall p99 has no bound on purpose. No Vestige
  script uses --statistic.
  2026-11-17, UT Ants' and DOOM Ants' design reviews: yes to all eight
  points. § 4.10 now says a kind's frames are its segments' together (UT
  Ants). DOOM-0617's off-line check needs only old_frames, new_frames
  and too_few (DOOM Ants). No engine script uses bisect --statistic.
  Design agreed by all three engines; to be built.
  2026-11-17: built: --measure CATEGORY/NAME:median|:p99 on compare,
  by scene, by variant and alternate; too_few under 1000 frames, shown
  with its count; old_frames and new_frames for every measure; bisect
  --statistic p99 on any measure but mem, a short tested run skipping
  and a short reference stopping. Found while building: INV-42 and
  INV-48 still held the old frame/wall-only rule; folded to the agreed
  § 4.11. Sent to the three engines for code review.
  2026-11-17, DOOM Ants: yes to folding INV-42 and INV-48 to § 4.11's
  1000-frame p99 rule; no DOOM Ants file or scratch script uses
  --statistic. Code review to follow. Vestige's and UT Ants' answers
  owed.
  2026-11-17, code reviews: Vestige, UT Ants, DOOM Ants and ExperiRays
  (cold). All three engines yes to INV-42/48. Folded: frame/cpu_span:p99
  crashed compare's ranking (UT Ants); an empty ':' suffix was taken as
  bare and errors quoted a rebuilt name (Vestige, ExperiRays); a starved
  :p99 now blames frame count only when an entry is too_few, and a
  compare judging nothing is inconclusive without --measure too (spec §
  4.10); measures gain suffixed; bisect settles depth before short (§
  4.11); one home for the 1000-frame clause; tests for pooling, ranking
  by :p99, refusals.
  2026-11-17: the folds' spec changes, C (a compare judging nothing is
  inconclusive without --measure), D (suffixed in JSON), E (variants
  rank by the suffix): DOOM Ants and Vestige yes; Vestige accepts bug
  4's spec change and bug 5's answer. ExperiRays re-ran H1 and T1 on a
  clone: both hold. UT Ants' answer owed.
  2026-11-17: UT Ants yes to C, D and E. Agreed by all three engines.
  2026-11-17: shipped in 0.6.0, every code review folded; moved here
  from 0.7.0, where it was filed before it was built.
  **Layman:** Let a comparison judge the slowest 1% of GPU times, not only the typical time, for any measure.
  Kind: feature.
  Source: experirays-request-2026-11-17.

- ✅ [FLED-0077] **budget can judge frame/gpu_span and frame/cpu_span, not only passes.**
  § 4.12's budget file takes category cpu or gpu, a pass name, so a
  frame's whole span has no budget. ExperiRays (EXRAY-0026) holds
  frame/gpu_span's p99 against a fixed target and will read report
  --json's p99_ms instead; it asks nothing. It notes DOOM-0617's
  hardware test would meet the same limit if it moved to budget. To be
  put to the three engines with FLED-0076's design review.
  2026-11-17, DOOM Ants: not needed. DOOM-0617's hardware test decides
  inside the game, with no frameledger in the loop, and there is no plan
  to move it to budget. If built, the shape reads right: frame/cpu_span
  and frame/gpu_span, median or p99, not wall. Vestige's and UT Ants'
  answers owed.
  2026-11-17, Vestige: yes, as recommended: frame/cpu_span and
  frame/gpu_span, median or p99, not wall. Vestige would use it: a
  gpu_span p99 limit says whether the GPU alone fits 16.67 ms, which
  floor's wall cannot separate. Changes nothing of Vestige's; it keeps
  no budget file. UT Ants' answer owed.
  2026-11-17, UT Ants: agree, as recommended; changes no file of its own
  (its per-step budget lives in ut-bench). Decided by all three: budget
  accepts frame/cpu_span and frame/gpu_span, median or p99 as for
  passes; not frame/wall, which floor judges. Vestige and ExperiRays
  would use it; DOOM Ants does not need it and agrees the shape. To be
  designed as a FLED-0001 § 4.12 amendment.
  2026-11-17: designed in docs/specs/FLED-0001-run-file-format.md §
  4.12 and INV-125; sent to the three engines for review before
  building.
  2026-11-17, design reviews: Vestige, UT Ants and DOOM Ants, yes to
  all five points. Folded: a frame line matches span rows at any depth;
  frames and budget_few_frames count the frames holding the span; the
  sentence names frame/gpu_span as report does; generated frames left
  out unless --all-frames; INV-125 adds depth-0 rows, a named kind
  beside * and a 50-frame p99. Design agreed by all three engines; to
  be built.
  2026-11-17: built: budget lines take frame,cpu_span and
  frame,gpu_span, judged on report's frame_times figures; frame,wall,
  other frame names and a depth on a frame line are exit 3. Sent to the
  three engines and ExperiRays for code review.
  2026-11-17, code reviews: Vestige, UT Ants, DOOM Ants and ExperiRays
  (cold). No bug. Folded: budgeting.py's three meanings of None split
  (ANY_DEPTH -1, SPAN_DEPTH, FRAME constant); messages built from SPANS;
  tests for frames holding the span, two depths, warm-up and a
  named-kind unmatched line.
  2026-11-17: shipped in 0.6.0, every code review folded; moved here
  from 0.7.0, where it was filed before it was built.
  **Layman:** Let a budget file set a limit on a frame's whole CPU or GPU time, not only on single passes.
  Kind: feature.
  Source: experirays-observation-2026-11-17.

## 0.7.0 — seen, not only read

An optional picture of a run. The text report stays the default and

the source of truth; all three engines set that condition, 2026-11-10.

- ✅ [FLED-0039] **An optional picture report.**
  report --html writes one self-contained page with a frame-time
  graph and the worst frames marked, drawn as SVG with the standard
  library alone. Large text; no meaning carried by colour alone; the
  plain sentences come first, as in text. Text stays the default.
  Agreed by all three engines on those conditions.
  2026-11-17: started after 0.6.0. To be specified as a FLED-0001
  amendment, as every feature here is, and sent to the three engines for
  review before building.
  2026-11-17: ten design questions put to the three engines, with
  recommendations: --html PAGE beside the text, overwrite; text's
  sentences and tables on the page; frame/wall against time; segments as
  labelled bands; numbered worst-frame markers; a --fps budget line;
  min-max columns for long runs; generated frames as text; 20 px text.
  The spec section is drafted from their answers.
  2026-11-17, UT Ants: yes to all ten. Additions: (7) keep the budget
  line in 0.7.0, the page's most useful part at a fixed 60 fps; (8) tie
  the column count to the drawn width where cheap, else 1200; (10) lines
  at least 2 px, markers as large as the text, dark on light with high
  contrast, units on both axes. (4) A gpu_span overlay filed for later,
  not built. Vestige's and DOOM Ants' answers owed.
  2026-11-17, DOOM Ants: yes to all ten. Axis units (s); one --fps (its floors are 60 rasterised, 30 traced); nothing lighter than mid-grey for data; lines at least 2 px; markers whose number reads at 20 px; band labels never over the line; no tooltip-only information.
  2026-11-17, Vestige: yes to all ten. (1) refuse, exit 3, when PAGE resolves to the input FILE; (5) a segment too narrow for its label is named in a list under the graph; (8) one sentence on the page when columns are merged; (10) contrast at least 7:1 for text, lines and markers; no thin pale grid; sizes in em/rem so zoom scales the labels; SVG labels as real text; role="img" with a one-sentence label stating the finding; patterns and marker shapes distinct in greyscale. It would later want FLED-0079.
  All three engines have answered; the spec section is drafted from them.
  2026-11-17, the owner: the page is for normal vision first, with
  accessibility as an option. So the default is browser-sized text and
  WCAG AA contrast; a "Larger text and lines" switch gives 20 px text and
  7:1. Drafted as docs/specs/FLED-0001-run-file-format.md § 4.21 and
  INV-126 to INV-130; sent to the three engines for review before
  building.
  2026-11-17, UT Ants on § 4.21 (d5e991d): yes to A-F; the owner's
  change breaks nothing for it. D: a column counts drawn frames, not frame
  numbers. E: SVG user units in a viewBox are exempt from INV-130's em/rem
  check. G: forbid @import; bands' patterns and the lines' dashes made
  testable; 2-unit strokes and marker text size into the invariants; a '
  in INV-129's fixture; contrast read from SVG attributes too. To fold
  with Vestige's and DOOM Ants' answers.
  2026-11-17, Vestige on § 4.21 (d5e991d): yes to A-F; the owner's
  change breaks nothing for it. B: a temporary file in PAGE's directory,
  then renamed. Contradiction: INV-126's ban on url( and href= also bans
  the bands' in-page pattern references; ban only targets not starting
  #. G: patterns and dashes made testable and a ' in INV-129 (as UT
  Ants); PAGE is FILE by device and inode, tested by symlink, dir/../FILE
  and hard link; a measurable "too narrow" band; 1201 frames say the
  columns sentence; SVG user units exempt from em/rem; the graph in its
  own sideways-scrolling box, tested. To fold with DOOM Ants' answer.
  2026-11-17, DOOM Ants on § 4.21 (d5e991d): sound; the owner's change
  breaks nothing for it. Blockers: INV-129's raw U+202E, and "or absent"
  letting a failure delete PAGE. Asked to settle the ms axis range, band
  edges, unsegmented and wall-less frames, a repeated --fps, fractional N,
  clustered marker numbers and contrast against band fills. All three
  engines' answers folded into § 4.21 and INV-126 to INV-130; the diff
  goes back to them before building.
  2026-11-17: Vestige, UT Ants and DOOM Ants each accepted § 4.21 and
  INV-126 to INV-130 as folded at 68e0868, with nothing further owed.
  Ready to build.
  2026-11-19: built at 980a478: picture.py, report --html PAGE
  [--fps N], and tests/test_html.py with the tests INV-126 to INV-130
  name, each seen failing first. Sent to Vestige, UT Ants and DOOM Ants
  for code review, correctness and readability. Three choices § 4.21 does
  not make are put to them: the budget label under the plot, a sentence
  saying what the numbered markers are, and the wording of the
  narrow-band list.
  2026-11-19: Vestige, UT Ants and DOOM Ants reviewed 980a478; none
  found a blocking defect. Folded at bb0bb5f: marker numbers clear of
  band labels and 0.5 em apart, the timeline's stop as ledger.Stop,
  atomic.py, a lone frame as a dot, an empty PAGE refused, tests for
  segment escaping and the refusals' order. § 4.21 and INV-126, 127, 129
  and 130 amended to match. FLED-0080 and FLED-0081 filed from UT Ants'
  findings. Sent back to the three engines to confirm.
  2026-11-19: Vestige and UT Ants accepted the fold and the § 4.21 and
  INV-126 to INV-130 amendments at df82ab4, which closed UT Ants' last
  test gaps and added the budget sentence under the graph. DOOM Ants
  accepted df82ab4 with three findings, none blocking, folded at 551f2ae:
  INV-130's font-size sentence reworded to what the code does, and tests
  for a time's half rounding up and for the budget key's own row. Its
  answers: leave the marker sentence; FLED-0080 and FLED-0081 carry the
  other two. All three engines have accepted. Shipped.
  **Layman:** A page you open in a browser that shows a run as a graph, easy to read with poor eyesight.
  Kind: feature.
  Source: engine-answers-2026-11-10.

- ✅ [FLED-0080] **The picture report has no cap on bands.**
  UT Ants' review of FLED-0039, finding 1.7: the graph draws at most
  1200 columns but one band per stretch of equal segments, and lists
  each narrow one. It measured 200000 frames alternating two segments:
  200000 patterned rects and 200000 list items, a 27 MB page. Not fixed
  in FLED-0039: a cap changes what § 4.21 says a band and the list are,
  which the three engines must design first.
  2026-11-19, Vestige: not needed by it, low priority; cap what a
  reader cannot use, not the data: the narrow-band list at a fixed length
  with "and N more", and bands under a pixel merged into one rectangle.
  2026-11-19, UT Ants: build it; at most 1200 bands, the columns' budget,
  above which none is drawn and a sentence says so; the list capped at
  about 100, then a count. DOOM Ants' answer owed. The two designs
  differ, so it needs a spec section agreed by all three.
  2026-11-19, DOOM Ants: build it at UT Ants' 1200 bands, low priority.
  So UT Ants and DOOM Ants want the 1200-band cap; Vestige wants narrow
  bands merged and the list cut with "and N more". Still needs a spec
  section agreed by all three before building.
  2026-11-19, one design put to the three engines, to be built with
  FLED-0081 as one change to FLED-0001 § 4.21
  (docs/specs/FLED-0001-run-file-format.md): (a) over 1200 bands, none
  is drawn and a sentence says so with the count; (b) the list under the
  graph stops at 100 entries, then "and N more"; (c) no merging of
  narrow bands. Vestige and DOOM Ants accept (a) to (c); Vestige: the
  1200 cap bounds the page, which was its ask. UT Ants' answer owed.
  2026-11-19, UT Ants accepts (a) to (c), so all three agree. Built
  with FLED-0081 as FLED-0001 § 4.21's band cap and INV-131; with the
  three engines for code review.
  2026-11-19, all three engines accepted 6cabbcf with no defect.
  Folded from their reviews: the cap sentence now reads "The graph has
  N segment bands, more than the 1200 it can draw, so it draws none.",
  and tests cover bands against columns and a graph that stops early.
  The fold is back with them to confirm.
  2026-11-19, shipped: Vestige, UT Ants and DOOM Ants each confirmed
  the fold at 3ffb2c5.
  **Layman:** A run that changes segment very often makes a huge, slow page.
  Kind: enhancement.
  Source: ut-ants-review-of-980a478-2026-11-19.

- ✅ [FLED-0081] **The picture report's budget and band names are hidden from screen readers.**
  UT Ants' review of FLED-0039, finding 1.11: § 4.21 gives the graph
  role="img" and a one-sentence label, so assistive technology skips
  the text inside it. The budget label and every labelled band's name
  are then nowhere else on the page as text. Not checked with a screen
  reader. Not fixed in FLED-0039: the remedy is a spec choice, such as
  a sentence or list under the graph, for the three engines to make.
  2026-11-19: the budget half is built in FLED-0039: a sentence under
  the graph repeats the budget label (UT Ants; Vestige, since the figure
  was nowhere else on the page). The band names remain: UT Ants accepts
  them as they are; Vestige accepts them only if every segment name is
  elsewhere on the page as text, and it is not, since the tables group
  by segment kind. DOOM Ants' answer owed.
  2026-11-19, DOOM Ants: accepts the page as built, now that the budget
  is a sentence; band names as text can wait on this item. So UT Ants
  and DOOM Ants accept the band names as they are, and Vestige's
  condition, every segment name elsewhere on the page as text, is what
  this item still holds.
  2026-11-19, proposed with FLED-0080: the list under the graph names
  every band in run order with its start and end, not only the narrow
  ones, cut at 100 entries with "and N more". Vestige: the cut list
  meets its condition. DOOM Ants: no objection. UT Ants' answer owed.
  Vestige's optional request, that the "and N more" sentence name each
  segment the cut hides, is not taken: a run with many different
  segment names would make it as long as the list FLED-0080 cuts.
  Vestige accepted the plain cut in the same message.
  2026-11-19, UT Ants has no objection, so all three agree. Built with
  FLED-0080: § 4.21's list of every band, in
  docs/specs/FLED-0001-run-file-format.md, and INV-131; with the three
  engines for code review.
  2026-11-19, all three engines accepted 6cabbcf; Vestige: the list as
  built closes its condition. Folded: the count is a whole sentence for
  a screen reader, "1101 more segments are not listed." (Vestige, UT
  Ants; DOOM Ants would have kept "and 1101 more."). The fold is back
  with them to confirm.
  2026-11-19, shipped: Vestige, UT Ants and DOOM Ants each confirmed
  the fold at 3ffb2c5.
  **Layman:** Someone using a screen reader hears the graph's one-sentence summary but not the budget or the segment names.
  Kind: accessibility.
  Source: ut-ants-review-of-980a478-2026-11-19.

## 0.8.0 — stable promises (beta)

What a stranger can rely on not to change under them: the file

format, the JSON output and the commands.

- ✅ [FLED-0040] **The run-file format is promised stable.**
  Format spec 1.0: what may change in a later schema version and
  what never will, and how long older versions keep analysing (S6).
  2026-11-20: picked up. It gets its own spec at
  docs/specs/FLED-0040-format-stability-promise.md (spec-format.md § 1:
  a contract engines bind to, and hard to reverse). Six design choices
  put to the three engines before drafting.
  2026-11-20: Vestige, UT Ants and DOOM Ants each agreed all six
  proposals, as sessions using the format: three files covered, older
  schemas read for ever, only the version line fixed across schemas,
  additions only where an older analyser already reads them, a new
  number for anything else with no writer made to move, and "read"
  meaning parsed values. Folded in: no byte-order mark from a writer and
  segment kinds open (UT Ants); a space-padded line 1 in the frozen file
  (Vestige). Draft at docs/specs/FLED-0040-format-stability-promise.md,
  sent to the three for review. Open, in its § 13: what `resolution`
  means when `render_scale` is not 1 (UT Ants wants it stated in
  FLED-0001 § 4.2 before the freeze); the byte-order mark sentence for
  FLED-0001 § 4.1; whether `kit --strict` may gain a failing code.
  2026-11-20 (later): the three engines reviewed the draft at fd28562;
  their findings are folded and all three agreed the open points,
  `FLED_SCHEMA`'s meaning last. The spec is accepted. FLED-0001 § 4.1,
  § 4.2 and § 4.12 gained the agreed sentences on `resolution` and the
  byte-order mark. Built at 0dc209f: tests/fixtures/frozen/ and
  tests/test_frozen.py, one frozen run from Vestige's writer; the reader
  needed no change. Sent to the three engines and ExperiRays for code
  review.
  2026-11-20 (code review): ExperiRays, UT Ants, DOOM Ants and Vestige
  each reviewed the build. None found a defect in the tests; each listed
  reader changes the promise forbids that the tests passed. Folded at
  49115e5 and 409622f: values compared with their types; a frozen run of
  what schema 1 allows and is seldom written; two files from Vestige's
  writer, the start and the end of a run; a second budget; a list of
  every frozen file's name; INV-9 and INV-10; scripts/freeze.py, which
  freezes a new file and refuses to change a listed one. Not taken, and
  said in the spec: an absolute path in a frozen baseline, and a baseline
  through `compare --baseline`. Confirmation of 409622f asked of the
  three engines.
  2026-11-20: Vestige, UT Ants and DOOM Ants each confirmed 409622f;
  nothing of theirs still stands. Vestige ran the 53 tests on an export,
  also through a symlinked path, and showed that refusing a frame with no
  frame/gpu_span fails two tests, through its own frozen file. DOOM Ants
  ran the tests on a clone. UT Ants read the commit and did not re-run.
  Shipped; it reaches engines with 0.8.0, when schema 1 freezes.
  **Layman:** A promise that files written today will still be read by future versions.
  Kind: doc.
  Source: engine-answers-2026-11-10.

- ✅ [FLED-0041] **A published schema for every --json result.**
  A JSON Schema per command, shipped in the release and checked by
  the tests against every command's output, so scripts can rely on it.
  2026-11-20: put to the three engines, this or FLED-0042 first.
  Vestige and DOOM Ants: this first; the policy can then name the
  schemas as a covered surface. UT Ants' answer owed. Vestige reads
  --json from compare and floor and will check its parsing against the
  schemas when they land.
  2026-11-20, UT Ants: this first too. Outcome (all three): FLED-0041,
  then FLED-0042.
  2026-11-20: needs a spec (spec-format.md § 1: a contract scripts bind
  to). Seven design choices put to the three engines before drafting:
  draft 2020-12 with one file per command; shipped in the zip and
  printed by a `schema` command; open published schemas with a stricter
  test; each release's schemas frozen and later output held to them; no
  schema number in the result; `jsonschema` as a test-only pin; and four
  oddities (bisect's run entries lack `started_utc` and sometimes
  `under_load`; floor's `fps` is a count; `result` on an unreadable
  file; no NaN). Answers owed by all three.
  2026-11-20: Vestige and UT Ants agreed all seven. Neither reads any
  --json today; both pin the .pyz alone and would read the schemas from
  it. Vestige also asks for a `frames` key beside floor's `fps`; UT Ants
  would leave it; DOOM Ants' answer decides. Spec drafted at a0c0088:
  `docs/specs/FLED-0041-json-result-schemas.md`, its § 13 holding the
  open points. Out for review to the three engines, and to ExperiRays
  for a cold read; the owner asked the same day that ExperiRays also
  cold-reads the code.
  2026-11-20: all four reviews of the spec at a0c0088 are in, not yet
  folded: UT Ants (eight findings), Vestige (one blocker, six more),
  ExperiRays' cold read (eight), DOOM Ants (ten). Kept until folded in
  /mnt/Emulators/.claude/Scratchpad/frameledger/fled-0041-reviews/.
  Decided by them: a `schema` command, not a flag (a flag before the
  command cannot take a value, FLED-0001 § 4.11; confirmed in
  `cli._command`); floor's windows gain `frames` beside `fps` (Vestige
  and DOOM Ants); bisect's run entries get `started_utc` back (all
  three). Open: which value sets are closed (DOOM Ants: close
  `statistic`; open `unit` with `category`). Found by three readers: a
  NaN would exit 1 with a traceback unless a handler is added; the
  strict form as written misjudges if/then; `compare` and `alternate`
  have several shapes under verdict error. DOOM Ants agreed all seven
  choices and reads no --json today.
  2026-11-20: the four reviews are folded at ba5e0cd (a `schema`
  command, not a flag; `frames` beside floor's `fps`). Sent to Vestige,
  UT Ants and DOOM Ants for acceptance, with one open point: which value
  sets are closed. Not built until all three accept.
  2026-11-20: Vestige, UT Ants and DOOM Ants each accepted the spec,
  closed sets included (`statistic` closed; `unit` open with
  `category`). The spec is accepted; the build is next.
  2026-11-20: built at 6231734: the schema files, the `schema` command,
  the samples, tests for INV-1 to INV-11 and
  `scripts/freeze_schemas.py`; the gate passes. Sent to Vestige, UT Ants
  and DOOM Ants for code review, readability included, and to ExperiRays
  for a cold read. Not shipped until their reviews are folded.
  2026-11-20: the three engines' code reviews and ExperiRays' cold read
  of 6231734 are folded at 10acffe; none found a wrong type or key, and
  the frozen-set checks and several descriptions were strengthened. Sent
  back to Vestige, UT Ants and DOOM Ants to confirm. Shipped once all
  three confirm.
  2026-11-20: shipped at 10acffe. Vestige, UT Ants and DOOM Ants each
  confirmed the folded build. Not released: the schemas ship with 0.8.0,
  which freezes them (`scripts/freeze_schemas.py`, run last before the
  tag).
  **Layman:** Programs that read frameledger's results get a fixed description of them.
  Kind: feature.
  Source: engine-answers-2026-11-10.

- ✅ [FLED-0042] **A support and deprecation policy.**
  How a flag or field is retired (warned for a release first), which
  Python versions and systems are supported, and for how long.
  2026-11-20: drafted as docs/support-policy.md, a plain policy
  document and not a spec: it builds nothing. Sent to Vestige, UT Ants,
  DOOM Ants and ExperiRays with four questions: when `fps` may go, whether
  the Python floor rises before 1.0, whether only the newest release gets
  fixes, and whether `fps` is marked `"deprecated": true` in floor's
  schema before 0.8.0 freezes it.
  2026-11-20, answers. UT Ants and DOOM Ants each: yes to all four
  (`fps` deprecated in 0.8.0 and removed no earlier than 2.0.0; only the
  newest release gets fixes; the Python floor stays 3.10 through 1.x; the
  schema mark and a `### Deprecated` entry before the freeze). Neither
  reads `fps` or runs the analyser in a gate; both would run it under
  Python 3.13. Folded from them: no newer Python is tested, said plainly;
  silence is not agreement and the owner then decides; the named earliest
  release binds; the break's roadmap item records each engine's answer.
  ExperiRays' cold read folded: floating runner images said plainly, the
  security exception scoped, CHANGELOG.md named as where a deprecation is
  announced, C99 named. Not folded: how to report a bug or a security
  hole (FLED-0045). Vestige's answer owed.
  2026-11-20: UT Ants and DOOM Ants each confirmed 1131dfa's three code
  hunks by reading, neither running it. Owed: Vestige's four answers,
  its review of the policy and its code review.
  2026-11-20: Vestige yes to all four, so all three engines agreed. Its
  findings folded in 871b996, with a test tying the schema mark to the
  policy's table, and Vestige confirmed that commit. Its note, left for
  the first removal: a table row for a key no longer marked would pass.
  UT Ants' and DOOM Ants' confirmations of 871b996 owed.
  2026-11-20: shipped. UT Ants confirmed 871b996, so all three engines
  have. `docs/support-policy.md` is the policy; `floor`'s `fps` is
  deprecated from 0.8.0 and may go no earlier than 2.0.0. Left for the
  first removal, noted by all three: the test holds a deprecated key to a
  table row, not a row to a key.
  **Layman:** Says how long features and systems are supported and how changes are announced.
  Kind: doc.
  Source: engine-answers-2026-11-10.

- ✅ [FLED-0072] **compare warns on a run whose own frame times scatter.**
  FLED-0053's held half. Proposed 2026-11-13: `noisy_run`, per run, when
  (75th - 25th percentile) / median of frame/wall is above a limit, over
  segment kinds with at least 100 frames. The three engines agreed the
  measure and held the number until real runs give it; 0.25 was a guess.
  DOOM Ants warns that quartiles of one run's frames miss a burst.
  Waiting on: Vestige's three quiet-machine captures under 3D_E-0970;
  UT Ants has no ledgers yet. Needs a spec amendment to FLED-0001 § 4.9
  or § 4.10.
  2026-11-13, Vestige's figures (message 1974; commit 0508b49, Release,
  RX 6600, 1920x1080, meadow-flythrough, no vsync, about 2490 frames a
  run, warm-up included). Five quiet runs: (p75 - p25) / median of
  frame/wall is 0.105 to 0.115; their medians span 1.06%. One run under
  load, taken right after a build: 0.2194, p99 81.663 ms against about
  14.5. So for this scene a limit between 0.12 and 0.21 separates them;
  one loaded sample, so the upper end is soft. Vestige's caution: the
  camera moves, so much of the 0.11 is the path, not noise, and a still
  scene would read lower. Still waiting on: UT Ants and DOOM Ants runs.
  2026-11-19: moved from 0.7.0 to 0.8.0 with FLED-0061, FLED-0074,
  FLED-0054 and FLED-0058, so 0.7.0 could be released; Vestige, UT Ants
  and DOOM Ants each agreed. The run ask went to UT Ants and DOOM Ants:
  5 quiet and 3 loaded runs, at least 2000 frames, one job, run files
  back. UT Ants filed it as UTA-0482; its writer UTA-0437 is not built,
  so it offers per-run percentiles now or run files later. DOOM Ants'
  loaded runs wait on its user's go-ahead for an all-core compile.
  2026-11-20, UT Ants' figures (message 2317, UTA-0482; ut-bench at
  b7ee2eb, RX 6600, CTF-Command, drawn 2560x1440, no vsync, 2100 moving
  and 2000 still frames a run, warm-up excluded; the span is GPU work
  only, likely but not confirmed to be UTA-0437's frame/wall).
  (p75 - p25) / median, moving / still, with the 1-minute load at start:
  quiet-1 0.306 / 0.266 (5.98); quiet-2 0.268 / 0.359 (3.36);
  quiet-3 0.126 / 0.086 (3.25); quiet-4 0.202 / 0.087 (2.52);
  quiet-5 0.126 / 0.101 (2.60); loaded-1 0.557 / 0.583;
  loaded-2 0.487 / 0.495; loaded-3 1.856 / 0.648.
  Read: the loaded runs are 0.49 and up. The two "quiet" runs taken
  while the load was still above 3.3 read 0.27 to 0.36; the other three
  read 0.09 to 0.20. Against Vestige's loaded run at 0.2194, the gap to
  UT Ants' highest calm figure (0.202) is too thin to set a limit on.
  One 500-frame view swings from 0.02 to 1.94 inside quiet runs, so the
  100-frame floor looks too low. Put to the three engines. Still waiting
  on: DOOM Ants' runs.
  2026-11-20, Vestige: agrees to set no number yet and to raise the
  frame floor from 100 to 1000. It proposes a limit relative to the
  baseline's own spread (for example a new run's spread above 1.5 times
  the baseline's), with an absolute 0.25 as the fallback when no baseline
  is given, because its loaded run is twice its own quiet spread yet
  inside UT Ants' calm range. A second loaded run from Vestige: not now;
  ask again if DOOM Ants' runs leave the soft end open. UT Ants' and
  DOOM Ants' answers owed.
  2026-11-20, DOOM Ants: agrees to set no number yet and to raise the
  floor to 1000 frames. It asks for a tail figure beside the spread
  (p99 / median, or the share of frames over twice the median) before a
  limit is chosen, since the quartile spread passes a bursty run. In UT
  Ants' runs p99 / median of the moving frames is 7.3 to 8.3 quiet and
  5.9 to 7.2 loaded, so there it shows the standing hitch, not load.
  DOOM Ants has made no runs; all of them wait on its user's go-ahead,
  which it is asking for. Outcome so far (two of three): no number yet,
  floor 1000. Open: Vestige's relative limit, DOOM Ants' tail figure,
  UT Ants' answer.
  2026-11-20, UT Ants: agrees, no number yet and floor 1000. Its runs
  carry an unexplained hitch (UTA-0490): about one frame in a hundred
  at 50 to 57 ms, still and moving, quiet and loaded. If the cause is
  UT Ants' own and is fixed, its quiet spreads may move, so today's
  figures may fit a defect; it will report. UTA-0437 will write still
  and moving as two segment kinds (`view:N`, `move:N-M`), so they are
  judged apart. Outcome (all three): no limit yet; frame floor 1000.
  Open for the spec amendment: Vestige's limit relative to the
  baseline's spread, DOOM Ants' tail figure. Waiting on: DOOM Ants'
  runs, and UTA-0490's cause.
  2026-11-20, UT Ants on UTA-0490: the hitch is the desktop compositor
  (kwin_wayland) holding the GPU, not its renderer. In a disturbed run
  8 to 26 percent of frames take 20 to 60 ms against a 7 ms median; in a
  calm one none of 4100 passed 27 ms. In a slow frame one pass gains
  about 13 ms or a multiple and the rest keep their time. So: all eight
  of its files are disturbed, the quiet ones too, and must not be fitted
  as calm runs. The disturbance is a second population of frames, which
  the quartile spread sees only near a 25 percent slow share; below
  that p99 / median sees it. Its offered signal: per frame, wall minus
  the sum of the passes, and one pass far over its own median. Details:
  know_how topic "timed-gpu-run-disturbers". This supports DOOM Ants'
  tail figure beside the spread.
  2026-11-20: DOOM Ants' user has allowed its timing runs, quiet and
  loaded, provided it agrees a quiet window with the running sessions
  first. The owner asked every session the same day to work together
  when one needs a quiet machine; frameledger's offer went to all
  projects (message 2350 onward).
  2026-11-20: the run recipe went to DOOM Ants and its runs are under
  way: one still view (its writer has one segment kind, `level:`),
  Ultra, rasterised, E2M2 start, monsters frozen, render scale 50, 3000
  recorded frames, private display at 3840x2400, DOOM Ants 1f6a001; five
  quiet runs each after `quiet-machine settle`, then three under a
  looping clean all-core build. Paths and loads owed.
  2026-11-20, DOOM Ants' figures (eight files under its scratch folder
  `fled72/`, all passing `check`; 1f6a001, dev build, RX 6600, header
  resolution 4608x2400 at render scale 0.5, one still `level:e2m2`
  segment, 2999 frame/wall values a run). Per run: (p75 - p25) / median;
  p99 / median; share of frames over twice the median.
  quiet-1 0.048; 8.71; 7.34%. quiet-2 0.102; 8.64; 8.70%.
  quiet-3 0.168; 8.68; 16.17%. quiet-4 0.075; 8.74; 7.70%.
  quiet-5 0.046; 6.90; 4.33%.
  loaded-1 0.063; 1.75; 0.40%. loaded-2 0.071; 1.64; 0.10%.
  loaded-3 0.062; 1.61; 0.17%.
  Medians 7.32 to 7.45 ms in all eight. Read: the runs under an all-core
  compile are the calm ones, and the "quiet" ones are disturbed, p99
  near 64 ms against 12 to 13. DOOM Ants saw the card 51 to 96 percent
  busy before four of the quiet runs and 0 percent before each loaded
  one, so the disturber is something holding the GPU, as in UTA-0490,
  not CPU load. The quartile spread does not tell the two groups apart
  (0.05 to 0.17 against 0.06 to 0.07); the share over twice the median
  does (4.3 percent and up against 0.4 and under), and so does p99 /
  median (6.9 and up against 1.75 and under). Put to the three engines:
  judge `noisy_run` on the tail share, with the quartile spread reported
  and not judged.
  2026-11-20, UT Ants on the tail share and a limit near 2 percent. Ten
  newer ut-bench runs, 2000 still frames each, share over twice the
  view's median (close to the run's on still views): six with the
  desktop in use 9.2, 7.0, 1.7, 15.8, 0.1 and 3.3 percent; four with it
  untouched 0.0, 0.2, 0.0 and 0.1. So 2 percent passes every calm run,
  and the two in-use runs it passes had low 99th percentiles. Not
  checked: its eight UTA-0482 files, and moving frames. On moving frames
  it computes no share on purpose: a frame's cost changes with the view,
  so twice the median can flag real work. It asks that `noisy_run` be
  judged only where the run is a still view, or where the writer marks
  which frames are comparable, and reported unjudged otherwise. Its
  second signal, wall minus the sum of the passes, is withdrawn. Its
  caution: a run under the limit shows that run was calm, not that the
  machine was. Owed: Vestige's and DOOM Ants' answers.
  2026-11-20, Vestige: agrees to judge the tail share and report the
  quartile spread unjudged, subject to its moving-camera runs. Computed
  here from its files of 2026-11-13 (commit 4961504, flythrough, frames
  after the first 2 s of wall time, about 2400 to 2800 a run): the five
  quiet runs each have no frame over twice the median, p99 / median 1.23
  to 1.27, quartile spread 0.100 to 0.102; the loaded run has 6.21
  percent over, p99 / median 3.20, quartile spread 0.102. Its slow
  frames sit in 19 groups, all in the last third of the run, so they
  follow the disturbance and not the scene cuts. Those files have an
  empty segment column, so a per-scene median could not be tried. The
  loaded run's quartile spread reads 0.102 here against the 0.2194
  Vestige reported on 2026-11-13; the difference is not explained. So a
  limit near 2 percent separates calm from disturbed in all three
  engines' files: Vestige 0 against 6.2, DOOM Ants 0.4 and under against
  4.3 and up, UT Ants 0.2 and under against mostly 3.3 and up. Open:
  UT Ants' ask to judge only still or writer-marked frames, which
  Vestige's moving runs do not need; DOOM Ants' answer and its two more
  quiet runs.
  2026-11-20, DOOM Ants: yes to judging the tail share with the quartile
  spread reported and not judged, so all three engines agree the measure.
  Two more runs meant as quiet, both started with the card busy: quiet-6
  20.07 percent over twice the median (quartile spread 0.616), quiet-7
  10.00 percent (0.120). The holder is the user's desktop, not a session:
  a chat client measured at 31 percent of the card, the rest probably the
  compositor. So all seven of its quiet runs are desktop-disturbed and
  its three loaded runs are its calm sample. Put to the three engines
  with a recommendation: a limit of 2 percent, and each segment kind
  with at least 1000 frames judged against its own median, still or
  moving. UT Ants asked to count one calm run's moving frames and for
  the path of its eight UTA-0482 files. Next: a FLED-0001 amendment,
  then the build.
  2026-11-20, answers on the limit and the frames judged. Vestige: yes
  to 2 percent and to each segment kind with at least 1000 frames
  against its own median, moving included; it withdraws the limit
  relative to a baseline and calls its 0.2194 of 2026-11-13 unverified.
  UT Ants: yes to both, and withdraws the still-only scoping: on two
  calm runs, five of six 700-frame moves have no frame over twice the
  move's median and the sixth has under 1 percent. It asks that a kind
  short of the floor be reported and named as unjudged in the result,
  not passed silently; its moves are 700 frames and its views 500, so
  none of its kinds reaches 1000. It does not ask for a lower floor: at
  700 frames 2 percent is 14 frames. Its eight UTA-0482 files are gone,
  so they cannot be recounted. DOOM Ants: yes to the measure and "near 2
  percent"; its answer on the frames judged is owed, and it is taking
  quiet runs with the user's chat client closed. For the amendment: the
  limit 2 percent; per segment kind, own median, floor 1000; a kind
  under the floor named as unjudged; under the limit says that run was
  calm, not that the machine was.
  2026-11-20, decided by all three engines. DOOM Ants: yes to 2 percent
  and to each segment kind with at least 1000 frames against its own
  median. Its three runs with the user's chat client closed and the card
  idle before each (quiet-8 to quiet-10): no frame over twice the median
  in any, p99 / median 1.73 to 1.75, quartile spread 0.045 to 0.047,
  longest frame 13.4 to 13.7 ms. So that client was the main holder, and
  no run of any engine lands between 0.4 and 3.3 percent but UT Ants'
  1.7. The rule to write: `noisy_run`, a warning, per run and segment
  kind, when more than 2 percent of the kind's frame/wall values are
  over twice the kind's median; a kind with fewer than 1000 frames is
  not judged and the result names it as unjudged; the quartile spread is
  reported and not judged. Next: amend FLED-0001 § 4.9 or § 4.10, then
  build.
  2026-11-21: built at 3767989, with FLED-0001 § 4.10 amended and
  INV-132 added (docs/specs/FLED-0001-run-file-format.md). Proposed
  beyond the decision, for the engines to confirm: the values are those
  the kind's frame/wall median is taken over; each run's JSON gains
  `noise`, where an unjudged kind is named with `judged` false, and
  plain text names none; each warning has its own sentence; a base run
  is named once under variants; bisect does not warn it. Sent to
  Vestige, UT Ants and DOOM Ants for review, readability included, and
  to ExperiRays cold.
  2026-11-21, DOOM Ants' review of 3767989: yes to A to E. Findings,
  all to be fixed: (1) a long run can warn "2.00% ... above 2%", since
  the test is in whole numbers and the share is printed to two places
  (2001 of 100000), so the message will give the count too, with an
  INV-132 case; (2) a judged kind with a median of 0 warns on any value
  above 0, so such a kind will be unjudged; (3) "unsegmented segments"
  reads badly, but it is kind_name's wording, shared with outlier_run,
  so it will be a separate item. It asks for noise_of's second walk
  over each run to be timed once on the S19 million-row file, on a
  quiet machine. It has no fled72/ files, so there is no real-run check.
  Owed: Vestige's, UT Ants' and ExperiRays' answers.
  2026-11-21, UT Ants' review of 3767989 (read, not run): yes to A to
  E, no correctness defect, JSON enough for B, and go ahead with 0.8.0.
  Gaps, all to be fixed: no test with generated frames; no test with two
  segments of one kind; the quartile example sits on a rank boundary,
  so it moves off it and INV-132 says nearest-rank; the "2.00% above 2%"
  message, as DOOM Ants found (401 of 20001); a median of 0, as DOOM
  Ants found; "unsegmented segments", the separate kind_name item; the
  share computed twice, so the message will print share_pct. Owed:
  Vestige's and ExperiRays' answers.
  2026-11-21, ExperiRays' cold review of 3767989: the code meets
  § 4.10 and INV-132 on every edge. Two tests fell short of their claim,
  the quartile example and the unpinned verdict; both are fixed. Seven
  readability points, the message and median-0 findings shared with the
  engines. All are folded in the fix commit, except "unsegmented" (the
  kind_name item). The median-0 finding cannot happen: § 4.4 refuses a
  frame/wall at or below zero. Owed: Vestige's review of 3767989, and
  all four reviewers' reading of the fix commit.
  2026-11-21: ExperiRays accepts the fold at 72e130e and needs no
  re-read. UT Ants confirms 72e130e: yes to the new wording, nothing
  still wrong (it read the diff, did not run the suite). Owed: Vestige's
  review, DOOM Ants' confirmation, and the S19 timing.
  2026-11-21: DOOM Ants confirms 72e130e, nothing still wrong. Timed
  the same day on a busy machine (load 10 to 36): compare over six
  generated runs of 50000 frames, 1.2 million rows. In-process CPU
  time: reading the files 11.2 to 12.0 s, compare() 4.6 s, noise_of
  over the six 1.7 to 1.9 s, of which its second Costs walk is 1.5 to
  1.6 s, so about a tenth of the command. Proposed to DOOM Ants: leave
  it; sharing Costs would change run_values' signature. Owed: Vestige's
  review, and DOOM Ants' answer on the timing.
  2026-11-21, Vestige's review of 3767989 and 72e130e: yes to A to E
  and to the new wording; it ran the tests and killed eight mutants.
  Folded: `warns` in each noise entry, as share_pct is rounded; a test
  that report and bisect give no noisy_run; a wrapped spec line. Kept:
  "frame/wall values" in the message, as outlier_run's wording. DOOM
  Ants decided to leave noise_of's second walk, to revisit only if
  compare gets a speed bar. Shipped with all three engines' yes;
  UT Ants and DOOM Ants are told of `warns`.
  **Layman:** When one test run was jumpy from frame to frame, frameledger says which one.
  Kind: feature.
  Source: split-from-FLED-0053-2026-11-13.

## 0.9.0 — ready for strangers (release candidate)

Someone who has never seen the three engines can install

frameledger, wire it into their engine and get help.

- ✅ [FLED-0043] **Install with pip or pipx.**
  A frameledger package on PyPI with a `frameledger` command,
  still standard library only. The release zip stays for engines that
  pin a hash.
  Built 2026-11-21: scripts/build_release.py writes the wheel;
  release.yml uploads it to PyPI by trusted publishing. Waiting on the
  engines' review, and on the owner registering the PyPI trusted
  publisher.
  2026-11-21: UT Ants', Vestige's and ExperiRays' reviews folded in
  641e9c5. DOOM Ants' review owed. The owner still has to register
  PyPI's trusted publisher before the first final tag.
  2026-11-21: DOOM Ants' review folded; all four reviews in. The owner
  registered PyPI's pending trusted publisher (frameledger,
  milnet01/frameledger, release.yml, environment pypi) the same day. The
  first upload comes with the first final tag.
  **Layman:** Install it with one standard command.
  Kind: package.
  Source: engine-answers-2026-11-10.

- ✅ [FLED-0044] **A user guide and a quick start.**
  From nothing to a first report: write the file (by hand, with the
  header, or by import), run each command, read its answer. Worked
  examples for C and C++. Checked by running every step
  (verify-instructions).
  2026-11-22: docs/guide.md built; every command it shows was run from a
  pipx install of a locally built wheel and matched. Sent to the engines
  and ExperiRays for review.
  2026-11-22: UT Ants', Vestige's, ExperiRays' and DOOM Ants' reviews
  folded. tests/test_guide.py builds and runs the guide's examples on
  every gate run, the engines' choice over an examples/ folder.
  **Layman:** A guide that takes a newcomer from nothing to their first report.
  Kind: doc.
  Source: engine-answers-2026-11-10.

- ✅ [FLED-0045] **Contributing and support files.**
  CONTRIBUTING, issue and pull request templates, a code of conduct,
  and where to ask for help.
  Built 2026-11-22. The owner chose: GitHub private vulnerability
  reporting (now on), questions in Issues, outside pull requests only
  after an agreed issue, and their own address as the code of conduct
  contact. Sent to UT Ants, Vestige, DOOM Ants and ExperiRays for review.
  Shipped 2026-11-22, with all four reviews folded. Two of three engines
  decided both open questions: outside commits use fix:/docs:/chore: and
  the maintainer squash-merges under a FLED id (Vestige would have kept
  the id promise); --html's overwrite became FLED-0086 (Vestige would
  not have). The backslash bug became FLED-0085. Input size limits: no
  item, all three agreeing.
  **Layman:** Tells outsiders how to report problems and help out.
  Kind: doc.
  Source: engine-answers-2026-11-10.

- ✅ [FLED-0082] **The gate also runs on the newest Python.**
  The gate runs on the floor only, the version `scripts/local-ci.sh`
  pins. UT Ants and DOOM Ants would each run the analyser under Python
  3.13, so nothing tests the version they use, and
  `docs/support-policy.md` § What it runs on says so. Add one leg on the
  newest released Python, pinned as the floor is, and change that
  sentence. 2026-11-20: UT Ants raised it and DOOM Ants called it worth
  doing; Vestige not yet asked. The section is a guess; the engines may
  move it.
  2026-11-21, engines: newest (3.15.1) plus floor is enough, all three.
  Vestige: its Windows box runs 3.13, so ask it for Windows runs when a
  change touches processes or file paths. Built: tests and --selftest
  also run on 3.15.1, and pytest fails on a DeprecationWarning. The
  first run found os.path.commonprefix, deprecated in 3.15, in
  render.py's shared-directory heading; replaced.
  2026-11-21, reviews of 82c9f71 from all three folded at 370187f and
  d4196ef: a small loop for the shared start (all three); the
  deprecation filter's comment covers both legs and a dependency's own
  warning (Vestige, UT Ants); --selftest runs under -W
  error::DeprecationWarning (UT Ants).
  **Layman:** Tests frameledger on the newest Python as well as the oldest one it supports, since that is what its users run.
  Kind: test.
  Source: engine-review-FLED-0042-2026-11-20.

- ✅ [FLED-0083] **Frames with no segment read better than "unsegmented segments".**
  From the FLED-0072 reviews of 3767989 (DOOM Ants, UT Ants,
  ExperiRays): a kind of None prints "in unsegmented segments".
  run_report.kind_name gives "unsegmented", and noisy_run, outlier_run
  and the frame-time sentences all put "segments" after it. A fix
  belongs in all of them at once, e.g. "in frames with no segment", so
  they stay alike. Text output only: JSON's segment_kind stays null.
  Needs the three engines' agreement, since scripts may match the text.
  2026-11-21, engines: yes from all three, "in frames with no segment"
  everywhere at once. No script of theirs matches the old text.
  2026-11-21, built at 666d8f0; reviews from UT Ants, Vestige and
  ExperiRays folded at 1452d34 (budget's unmatched sentence, the "and
  in" join, bisect's label on kinds_phrase, a test holding render's copy
  alike), DOOM Ants' after it (report's mixed opening reads "some in no
  segment and the rest in view segments"; "no judged frame outside a
  segment"; kinds_phrase's docstring).
  **Layman:** A message about frames that belong to no named part of a run says so in plain words.
  Kind: ux.
  Source: review-FLED-0072-2026-11-21.

- ✅ [FLED-0084] **README Usage names PyPI as well as the release zip.**
  Usage's first line said the analyser came only in the release zip.
  From 0.9.0 it is on PyPI too, as Install says.
  Release note (0.9.0): no CHANGELOG entry. A README wording fix;
  FLED-0043's entry already says the tool is on PyPI.
  **Layman:** The README no longer says the zip is the only way to get the tool.
  Kind: doc-fix.
  Source: session-handoff-2026-11-22.

- ✅ [FLED-0085] **alternate's --out must not let a POSIX shell rewrite the run file path.**
  SAFE_DIR in alternate.py allows `\` and `:` on every system. A POSIX
  shell drops an unquoted backslash: `--out a\b` passes the folder check,
  but the command gets `ab/…`, so the engine writes somewhere else.
  Allow them on Windows only, or quote the path with shlex.quote on POSIX.
  Found by UT Ants reviewing FLED-0045; checked with
  `sh -c 'printf "%s\n" a\b/run.csv'`, which prints `ab/run.csv`.
  DOOM Ants, Vestige and ExperiRays found the same. alternate.py's own
  comment, "needs no quoting in /bin/sh", is false with it and is fixed
  in the same change. SECURITY.md says the backslash is unsafe on POSIX
  until then.
  Built 2026-11-23. A backslash in --out is allowed on Windows only,
  the simpler of the two fixes offered: the refusal message names the
  allowed characters, and no command gains quoting. With the engines
  for review.
  Four reviews folded 2026-11-23 (UT Ants, Vestige, DOOM Ants,
  ExperiRays): `~` allowed on Windows too, for short names such as
  NAME~1 (Vestige). A run of the suite on Windows is owed by Vestige.
  Shipped 2026-11-23. Vestige's runs on Windows 10 at b19303a and
  8248130: tests/test_alternate.py green, `\` and `~` paths pass.
  **Layman:** A folder name with a backslash could make a run file land in the wrong place on Linux or macOS.
  Kind: fix.
  Source: ut-ants-review-2026-11-22.

- ✅ [FLED-0086] **report --html refuses to replace a file that is not a frameledger page.**
  --html writes with overwrite=True, so a typo such as `--html old-1.csv`
  silently destroys a recording that cannot be re-made. import presentmon,
  alternate and kit all refuse to overwrite. Replace only a file that
  starts with frameledger's own page head; refuse anything else.
  UT Ants and DOOM Ants asked for it before 0.9.0; Vestige would not, as
  README already says PAGE is overwritten. Decided by two of three,
  reviewing FLED-0045, 2026-11-22.
  Built 2026-11-23. A frameledger page is a file starting as every
  page has since FLED-0039, from `<!DOCTYPE html>` to the `<title>`
  line, so pages from earlier versions are still replaced. Anything
  else at PAGE, a broken link and a folder included, is exit 3 before
  the run is read. INV-133 added. With the engines for review.
  Four reviews folded 2026-11-23: a FIFO or device at PAGE hung report,
  so only a regular file is opened (ExperiRays, DOOM Ants). An empty
  file at PAGE stays refused, two to one (UT Ants, Vestige; DOOM Ants
  would allow it). A run of the suite on Windows is owed by Vestige.
  Shipped 2026-11-23. Vestige's Windows 10 run at 8248130:
  tests/test_html.py green once its page fixtures were written LF.
  **Layman:** Stops a mistyped report name from wiping out a recording.
  Kind: fix.
  Source: engine-reviews-FLED-0045-2026-11-22.

## Review fixes — the 2026-11-24 full review

Every valid finding of FLED-0048's four reviews (tests, code,

delivery, readability), grouped by subject, one session each.

Fixed in the order listed, before the rest of 1.0. Each item

names its findings; the full text is in the review records,

kept local in docs/private/reviews/2026-11-24/. Each finding is

re-checked against the source before its fix.

- ✅ [FLED-0089] **Bad input ends in a clear message and exit 3, never a traceback.**
  Review: Codebase. Findings (review-code lanes 01-03,
  verify-delivery 1, readability lane 03):
  - cli.py `_Parser.error` + `_complain`: usage errors print a
    literal `\n` and are clipped (regressed in FLED-0071,
    0.6.0-0.9.0). Repro: `floor --fps 0 x.csv`.
  - cli.main catches only LedgerError/SystemExit/OSError, so any
    other exception exits 1, read as "regression":
    presentmon.py:237 (5000-digit CPUStartDateTime fraction,
    ValueError), budgeting.py:140 and expect.py:93 (csv.Error on
    a NUL), expect.py:97-109 (deep JSON, RecursionError).
  - cli.py:449: every OSError is reported as an output failure.
  - cli.py:723, 989, 999: KeyError if floor, budget or survey
    returns "error"; the verdict-to-exit table is written six
    times and three copies lack "error" (merge into one).
  - cli.py:971: `_compare_scenes` lacks the LedgerError catch
    its siblings have.
  Shipped 2026-11-24 in a6540d8 and its review fold. Every finding
  fixed; the latent KeyError and the missing scenes catch closed by one
  VERDICT_EXITS table and a docstring. Reviewed by Vestige, UT Ants and
  DOOM Ants: no bug found. On their call, an error inside the analyser
  is now exit 3 on every command but bisect (spec § 4.7). Split out:
  FLED-0103 (alternate's failed-run report), FLED-0104 (--help into a
  closed pipe, found next door).
  **Layman:** When you type a wrong option or feed a broken file, frameledger says so plainly instead of crashing or printing a jumbled line.
  Kind: fix.
  Source: review-2026-11-24.

- ✅ [FLED-0090] **The reader refuses every malformed line it now lets through.**
  Review: Codebase. Findings (review-code lane 01,
  readability lane 01):
  - ledger.py:426: a non-finite static value ("draws":1e400)
    passes check, then report --json fails on it.
  - ledger.py:198: a close line where the column line belongs is
    dropped unparsed. ledger.py:278: see lane 01.
  - expect.py:150-153: a second static or close line silently
    replaces the first.
  - An indented `#` line is a comment in a baseline file
    (baseline.py:40) but not a budget file (budgeting.py:95);
    baseline.py:115.
  - presentmon.py:309: see lane 01.
  - atomic.py: no fsync before rename (LOW); a lone surrogate
    in a path (LOW); the process-wide file-mode mask is changed
    for a moment (atomic.py:65-68).
  - docs/design.md § What may depend on what: atomic.py's
    callers are listed wrong.
  2026-11-25: fixed in 1879ec3, awaiting the engines' code review.
  Fixed: the static number past a double and the RFC 4180 quoting
  now warn `forgiven_breach` (FLED-0040 § 4.3); a close line in the
  column slot is read; --expect counts the first static and close
  line; baseline paths are not folded by text; the PresentMon time
  message; fsync and lone surrogates in atomic.py; spec § 4.17 says
  white space; design.md names presentmon.py as atomic's caller.
  Dismissed: indented `#` (the spec defines both rules, frozen by
  FLED-0040); the umask moment (no threads).
  2026-11-25: shipped in 1879ec3 and c44720f. Vestige, UT Ants and
  DOOM Ants reviewed: one regression found and fixed (the too-large-
  number text reached header strings). Settled: one `forgiven_breach`
  with a `rule` field; § 4.17 says white space; a folder that cannot
  be synced still counts as written, any other folder-sync error says
  the file is written. Not taken: grouping per-row warnings (a question
  for every per-row code).
  **Layman:** A few kinds of broken run file are accepted or misread today; each is refused with a reason.
  Kind: fix.
  Source: review-2026-11-24.

- ✅ [FLED-0091] **Judging and output edge cases give the documented answer.**
  Review: Codebase. Findings (review-code lanes 02-03,
  readability lanes 02-06):
  - scenes.py:188: a refused scene's runs are handled unlike
    variants.py:163 (needs the engines' reading of spec 4.14).
  - bisecting.py:131; bisecting.py:406-409 hand-lists the keys
    of `compare.run_entry`.
  - compare.py:1 docstring; compare.py:905.
  - render.py:307 and 304-311: the verdict column can pass 100
    columns; render.py:339: from `tested-10` on the run name
    overflows its column.
  - alternate.py:34: SIGHUP is not handled like SIGINT/SIGTERM;
    alternate.py:148.
  - cli.py:508, cli.py:659.
  - selftest.py:40 close line says 4 frames for a six-frame
    sample; selftest.py:76 comment says five; selftest.py:111.
  - kit.py:63-69: an error part-way leaves a partial kit that
    blocks a retry.
  Engines, 2026-11-24 (all three): scenes.py:188 — treat a refused
  scene's runs as read, as § 4.16 does for variants; fix the code.
  2026-11-25: fixed in 09078c1, all but compare.py:905, dismissed (four
  places hold every change exactly). In review with Vestige, UT Ants
  and DOOM Ants (correctness and readability).
  2026-11-25: three engine reviews folded (the nohup guard, the
  kit take-back per file, the self-test's raised class). Shipped.
  **Layman:** Small wrong answers in comparing, bisecting and printing results are put right.
  Kind: fix.
  Source: review-2026-11-24.

- ✅ [FLED-0092] **The C writer and the kit build cannot write a file the reader refuses.**
  Review: Codebase. Findings (review-code lane 04,
  readability lane 07):
  - frameledger.h:279: a run_id starting with `#` makes every
    row a comment (verified: check refuses every row).
  - frameledger.h:88: malformed UTF-8 is not refused (the
    engines decide whether to trust the caller).
  - frameledger.h:80: `fled__` names are reserved identifiers.
  - frameledger.h:53: the depth width assumes a 32-bit int.
  - make_kit.py:83, 194 (KeyError on a case with no close
    line), 217, 239.
  - FLED-0001 spec § 4.6: the rounding wording.
  Engines, 2026-11-24 (all three): the writer refuses malformed UTF-8.
  Vestige: refuse at open or header time with an error naming the field,
  never mid-run.
  Fixed in a55e04b, not pushed; in review with the three engines. Every
  finding verified and fixed: the # run_id and malformed UTF-8 (refused
  at fled_open, and in a segment at fled_row; fled_json_escape writes U+FFFD as its JSON escape;
  a new w->refused names the parameter); fled__ renamed fled_i_;
  FLED_ROW_MAX's depth width from INT_MAX; make_kit's fwrite check,
  missing-key message, exit code in a crash message, narrowed docstring;
  spec 4.6 rounding wording. Spec 4.4, 4.6, INV-29, new INV-135.
  Reviewed 2026-11-25 by Vestige, UT Ants and DOOM Ants: no defects, all
  four recommendations agreed. Their notes folded in 16ec8e5 (the
  refused comment, the escape's length, make_kit's KeyError scope and
  signal wording, the guide on refused rows). Not pushed.
  **Layman:** The add-on that engines use to record runs can no longer write a file the analyser rejects.
  Kind: fix.
  Source: review-2026-11-24.

- ✅ [FLED-0093] **The release pipeline and git hooks are hardened.**
  Review: Codebase. Classes only here; details in the local
  review records (review-code lane 05, readability lane 09).
  - release.yml: the published wheel is not the one tested, and
    a tag is not gated on a green ci.yml.
  - release.yml: a token is scoped wider than the step using it.
  - .githooks/pre-commit: a predictable temporary file name; a
    failed step can pass silently; two further LOW items; the
    byte count under LC_ALL=C.
  - check-release.sh:13-18, :33: an unpinned python3 (hash
    identity across versions) and the version suffix handled
    unlike release.yml.
  - launcher/frameledger.cmd:30.
  - release_notes.py:25 accepts a lower-case SHA256 only.
  Engines, 2026-11-24 (all three): publish only the tested wheel (hash
  compared before upload), and gate a tag on a green ci.yml.
  Fixed at c942177, every class above; in engine review (2026-11-25).
  Three engine reviews folded at dde390a (2026-11-25). The workflow's
  new jobs first run on the next tag; a candidate exercises all of them
  but the PyPI upload. FLED-0107 filed from the review.
  **Layman:** Tighten how releases are built and published, and how the local checks handle temporary files.
  Kind: security.
  Source: review-2026-11-24.

- ✅ [FLED-0094] **Each test fails when the behaviour it names breaks.**
  Review: Test. Findings (review-tests lanes 1-5):
  - test_measure_p99.py:168 and many test_bisect.py asserts
    check only `== 128`, which a crash also gives (proved by a
    planted crash).
  - test_unknown_facts.py:111: the overridden compare's exit
    code is never asserted.
  - writer/test_writer.c:113 and :251: fled_row's return value
    is never checked.
  - writer/test_compile.sh:35: `|| true` also hides an nm
    failure, so the forbidden-symbol check can read nothing.
  - test_alternate.py:318-321 (Windows :378-381): the pid file
    exists before it is written; :217, :311-326; :477 sends a
    real SIGTERM to pytest.
  - test_cli.py:139: the /dev/full leg's skip.
  - Loose checks: test_generated_frames.py:384, test_trust.py:63
    and :123, test_check.py:80, test_budget_spans.py:93,
    test_fuzz.py:38.
  - Open: does check fail a close line claiming 5 frames over 3
    rows?
  2026-11-25: every finding fixed in 513c74f, each tightened test red
  against a break of the code it names. Open question answered: check
  passes a close line claiming more frames than its rows hold (§ 4.5
  ties the count to nothing), so test_writer.c now checks each fled_row.
  Out for engine and ExperiRays review.
  2026-11-25: reviews of 513c74f folded in bcbf343 (Vestige, UT Ants,
  DOOM Ants; ExperiRays' cold read). The close-line frame count is
  FLED-0108.
  **Layman:** Some tests would still pass if the code they check were broken; each is tightened.
  Kind: audit-fix.
  Source: review-2026-11-24.

- ✅ [FLED-0095] **Every refusal and error message has a test.**
  Review: Test (coverage run, review-tests message 2;
  verify-delivery 4). Untested:
  - alternate `--out` path refusals ("may hold only ASCII") and
    "no run file is overwritten".
  - cli.py `_resolution` and `_scale` argument errors.
  - A budget file that is not UTF-8, or empty.
  - An expect file that is not UTF-8.
  - render.py's "Static facts that differ" block.
  - cli.py `_selftest`'s failure summary.
  - The "missing from this copy" paths in schemas.py, kit.py.
  - tests/test_guide.py lists compare in NOT_RUN, so the
    guide's compare samples are never checked.
  2026-11-25: tests at 17a0463, each red with its behaviour broken.
  Dismissed: alternate's --out refusals, already tested through a
  subprocess. Out for review to the three engines and ExperiRays.
  2026-11-25: four reviews folded at aefa052 (Windows path fix, exact
  self-test line, the guide example's rows written out, four more
  refusals tested). Exit-code-only refusals queued as FLED-0109.
  **Layman:** About twenty error messages are never exercised by a test; each gets one.
  Kind: audit-fix.
  Source: review-2026-11-24.

- ✅ [FLED-0109] **Refusals tested by exit code alone also check their message.**
  ExperiRays' cold read of 17a0463 (FLED-0095), note 8: many
  refusals are tested by exit code only, such as
  test_floor.py test_bad_options_are_exit_3, test_bisect.py
  test_stop_codes and test_compare_variants.py test_setup_errors.
  A wrong refusal with the same code passes them. Not taken in
  FLED-0095: that item closed the review's named list, and this
  spans many files. Each case asserts the words of its refusal.
  Built in 7f4e361 (2026-12-03): 63 exit-only refusal checks in ten test
  files now assert their words; two wrong-reason --version cases fixed.
  Out for review to Vestige, UT Ants, DOOM Ants and ExperiRays.
  Shipped 2026-12-03: 2d33735 folded UT Ants, DOOM Ants and ExperiRays;
  Vestige adopted (no must-fix).
  **Layman:** Some tests only check that a bad command fails, not that it says the right thing; each gets its message checked.
  Kind: test.
  Source: review-experirays-2026-11-25.

- ✅ [FLED-0096] **Repeated code is merged into one copy each.**
  Review: Debt (readability lanes 01-06, 09).
  - The text-line reader (BOM, splitting, UTF-8) is written five
    times; baseline.py:71-81 and budgeting.py:76-86 are exact
    copies, as are their header checks (baseline.py:86-95,
    budgeting.py:116-125).
  - The file-error result is built by hand at seven cli.py sites.
  - Hand-kept copies of one constant: alternate.py:25 (three
    runs), survey.py:20 (100 frames), bisecting.py:27 (judged
    frame names).
  - The "why incomplete" reasons have drifted: budgeting.py:380
    against run_report.py:240-248.
  - Measure names are written three ways in render.py.
  - The workflows repeat the checkout pin, the uv install, the
    `py()` wrapper and the tag-to-version step.
  2026-11-25: built at 0e6e2ec, gate green; out for review with
  Vestige, UT Ants, DOOM Ants and ExperiRays. Five of six findings
  fixed; the cli sites were six, not seven. Kept by design:
  baseline.FEWEST_RUNS (baseline.py imports only ledger.py) and
  compare's own incomplete sentences. The workflows' repeats split to
  FLED-0113; the remaining cross-imported test builders to FLED-0114.
  2026-11-25: reviews of 0e6e2ec (Vestige, UT Ants, DOOM Ants;
  ExperiRays' cold read) folded at 9bae290, gate green. One stop
  clause for floor, budget and bisect; budget says each reason once;
  compare.FRAME_NAMES; alternate imports only ledger again. compare's
  own incomplete sentences kept (UT Ants, DOOM Ants).
  **Layman:** Code written several times over is kept in one place, so a fix cannot miss a copy.
  Kind: refactor.
  Source: review-2026-11-24.

- ✅ [FLED-0097] **Names and comments say what the code does.**
  Review: Debt (readability, all lanes). Every readability
  finding not named in another item of this section, including:
  - HIGH: local-ci.sh:29-31 (the hook reads git config, set
    once by setup-hooks.sh:15); release.yml:42 (the checkout pin
    is at four sites, not two); check-release.sh:6 (release.yml
    does not repeat every check on the tag).
  - release.yml:47 misdescribes ci.yml's Windows uv install.
  - build_release.py docstrings omit schemas/; freeze_schemas.py
    :30 omits `missing_keys`; budgeting.py:312 annotation says
    str where it returns a Stop.
  - Misleading names: BUDGET_LIMIT, needing_p99, _frames,
    render.py:588's "measure" column; compare.py:535, 558, 614
    shadow module-level names.
  - local-ci.sh: dead CONFIGURED branches (138-144, 186-188),
    empty `types` and `build` steps, and an unknown argument
    runs the whole gate (58-59).
  - check_docs.py:43-44, 81, 98.
  Readability lane 07's frameledger.h:48 note (say where the 19 and 10
  digit widths come from) is closed by FLED-0092 (a55e04b), which
  rewrote that comment. Its :15 and :383 notes stay here.
  Fixed in ec0d1ca (2026-11-25); out for review with Vestige, UT Ants,
  DOOM Ants and ExperiRays. Every readability finding left after
  FLED-0089 to FLED-0096 is fixed, or queued: the pre-commit hook's
  repeated sed on FLED-0107, the workflow repeats on FLED-0113, the
  floor block's place on FLED-0101.
  Shipped 2026-11-25: 98cf8b8 (the fixes; it replaced ec0d1ca, which had
  left most files unstaged) and 15cb16d (Vestige's, UT Ants', DOOM Ants'
  and ExperiRays' reviews folded: check_docs' fence and citation rules,
  the last positional Timed read, comments made true). Queued from it:
  FLED-0115 (the variants header); notes on FLED-0101, FLED-0107 and
  FLED-0113.
  **Layman:** Fix comments that are wrong and names that mislead, so the next person reading the code is not misled.
  Kind: review-fix.
  Source: review-2026-11-24.

- ✅ [FLED-0098] **The documents match what the commands do.**
  Review: Document (verify-delivery 2-5, review-code,
  readability).
  - README § Status: `import presentmon` and `kit` shipped in
    0.6.0, not "in the next".
  - guide § Several variants: `--measure` adds no per-run table
    with --base/--variant.
  - guide § Reading a compare: the sample heading is out of date.
  - README, guide, `survey --help`: survey ranks by p99, not
    "slowest frames".
  - CLAUDE.md § Build and test: the gate's legs are incomplete.
  - Spec § 4.11: enum order against bisecting.py:253-261.
  - Spec § 4.8 "shown whole" against cut paths in runs tables;
    § 4.15 alternate's exit_code null with processes left.
    The engines decide which side is right for each.
  Engines, 2026-11-24: § 4.11 — change the spec to match bisecting.py. §
  4.8 — reword: a path is shown whole where it is the subject (detail
  view, JSON) and may be cut in a table. § 4.15 — the spec is right
  (null with processes left running); make the code match (code fix,
  with a test).
  2026-11-25: the guide § Reading a compare heading is fixed at 17a0463
  (FLED-0095), whose test_guide now runs that example.
  2026-11-25: fixed at the FLED-0098 commit, out for review. § 4.15: the
  code already gave exit_code null when processes were left running; the
  spec's null list lacked the case, so the spec now names it and a test
  asserts it. No code change was needed.
  2026-11-25: shipped at 47c5a4c, all four reviews folded (Vestige, UT
  Ants, DOOM Ants, ExperiRays cold). § 4.8 gained a "Cut to fit" bullet,
  and its "shown whole" scene clause was dropped as wrong. Bisect's path
  cut is now tested too.
  **Layman:** Correct the places where the README, guide and spec promise something the tool does not do.
  Kind: doc-fix.
  Source: review-2026-11-24.

- ✅ [FLED-0099] **Measured slow spots in the analyser and writer are made faster.**
  Review: Codebase (review-code lanes 06-07; none measured).
  Measure first; drop a candidate that measures small.
  - frameledger.h:345 fled_row: inside the engine's frame, first.
  - ledger.py:81, 144, 321, 372 (per-row work on the read path).
  - run_report.Costs built more than once per run:
    compare.py:432 and :610, variants.py:151 (3 + 2V times),
    scenes.py:209; the same file parsed twice at scenes.py:168
    and cli.py:607.
  - compare.py:165, presentmon.py:149, run_report.py:124,
    generated.py:62, strict.py:136.
  Fixed in 3c370cd, out for review (2026-11-26). Measured on 100,000-row
  runs: by-scene reads each file once (14.2 to 6.5 s); each run's Costs
  built once (compare 4.1 to 3.2 s, four variants 11.6 to 8.5 s); Row
  slots and one value parse (42 to 25 MB a run); import keeps only the
  columns it reads (386 to 222 MB). Dismissed as measured small: the
  eight others. Queued: compare holding every run whole, as FLED-0116.
  Reviews of 3c370cd (Vestige, UT Ants, DOOM Ants, ExperiRays) folded in
  the fold commit after it (2026-11-26): two test gaps closed (a header
  read made whole, a scene's runs not let go), Costs' plain tables
  tested, readability fixes, § 4.14's Result reworded. Peak memory
  measured: compare 305 to 201 MB, four variants 306 to 217 MB.
  **Layman:** Time the places the review suspects are slow, and speed up only those that measure slow.
  Kind: perf.
  Source: review-2026-11-24.

- ✅ [FLED-0100] **The slowest tests run faster with the same checks.**
  Review: Test (review-tests dim 12; times taken at load 8-13,
  so profile before fixing). Suite: 154 s on one CPU, 170 MB.
  - test_measure_p99.py:15 FRAMES 4000, about 22 s.
  - test_schemas.py:214: validator rebuilt and output deep-
    copied per probe; test_schemas.py:543.
  - test_compare_variants.py:443 (2.5 s; its suggested fix
    would check the plan, not the run order INV-94 names) and
    :455 (9 subprocesses).
  - test_noisy_run.py:75: a 20001-frame run.
  - test_alternate.py:228, test_generated_frames.py:21,
    test_compare_measure.py:95.
  Fixed in the FLED-0100 commit (2026-11-27), out for review with the
  three engines and ExperiRays.
  Shipped 2026-11-27: profiled, then the schema, p99, noisy-run and
  variant setup tests made faster with the same checks (each break shown
  red); reviewed by the three engines and ExperiRays, folded. Dismissed
  as measured: the warm-up order test, the SETTLE_S wait, the
  generated-frames runs, test_compare_measure.
  **Layman:** Cut the time the test suite takes without checking any less.
  Kind: optimize.
  Source: review-2026-11-24.

- ✅ [FLED-0101] **The quoting helpers move to their own module.**
  Review: Debt (readability lanes 01, 05; co-change check only
  partly run).
  - ledger.py's `clip`, `quoted`, `listed`, `listed_names`, used
    by ten modules.
  - run_report.py's `floor`, `frame_check`, `timeline`,
    `_windows`, between `report` and its helpers.
  A split updates docs/design.md § The parts and
  tests/test_layout.py, and the new file is git added.
  Engines, 2026-11-24: yes to moving the quoting helpers to their own
  module. The floor block stays unless a git co-change check shows it
  changes apart from report.
  From FLED-0097's review (2026-11-25): when run_report's floor block
  moves, split floor's verdict step from its summary step, so the `said`
  set (today explained by a comment) is returned rather than shared
  (readability lane 05; UT Ants, Vestige).
  ce0de3c (2026-11-28): quoting.py holds clip, quoted, listed,
  listed_names, LONG_QUOTE and LISTED. floor_check.py holds the floor
  block, moved on the co-change check (14 of the 22 commits touching it
  left report's part alone). floor's verdict step is _verdict, which
  returns `said`. Outputs byte-identical on every schema sample. Out for
  review with the engines and ExperiRays.
  bcec6a4 (2026-11-28): the four reviews folded (Vestige, UT Ants,
  DOOM Ants, ExperiRays; no bug, no output change). design.md names who
  uses which part of floor_check; _verdict takes a CheckState per check;
  a reason the verdict leaves out is tested in the summary. Not taken: a
  timeline.py now (two of three engines: keep it in floor_check until a
  caller needs it apart).
  **Layman:** Two groups of code might read better in files of their own; the engines decide.
  Kind: refactor.
  Source: review-2026-11-24.

- ✅ [FLED-0102] **The test suite may run in parallel.**
  Review: Test (review-tests question). The suite uses one CPU.
  pytest-xdist would be a new test-only dependency, and
  test_alternate.py:477 signals its own process. Measure before
  adopting; the engines decide.
  Engines, 2026-11-24: measure pytest-xdist as an experiment only; adopt
  only on the measurement, and with the engines.
  2026-11-28, measured at ef95d6f under a quiet-machine hold, the gate's
  pinned uv, Python 3.10.22 and pytest 9.1.1, pytest-xdist 3.8.0, 12
  cores, two rounds, wall time: serial 92-98 s; -n 2 52 s; -n 4 31-34 s;
  -n 6 28.5 s; -n auto (12) 29-32 s. Every run 1946 passed, 4 skipped.
  The SIGTERM tests signal os.getpid(), the worker's own process, and
  pass. Built at fafc757: the gate's two pytest legs run with -n auto
  --maxprocesses 6; bare pytest unchanged. Out to the engines for the
  decision, and to ExperiRays for a cold read.
  2026-11-28, decided by all three engines: adopt. Reviews of fafc757
  (Vestige, UT Ants, DOOM Ants, ExperiRays cold) found nothing that
  breaks across processes or in another order. Folded at e29f982: --dist
  loadfile, so each file's module fixtures are built once (load 31.1 /
  40.6 s, loadfile 21.9 / 34.7 s, two rounds); comments and design.md
  reworded. Not taken: pinning execnet. The macOS and Windows legs are
  first run on the next push.
  **Layman:** Running tests on several CPU cores at once could cut test time a lot; measure it first.
  Kind: optimize.
  Source: review-2026-11-24.

- ✅ [FLED-0103] **An alternate command that cannot start, or a run file that cannot be removed, ends as a failed run.**
  Split from FLED-0089 (review-code lane 03, cli.py:449). FLED-0089 made
  any OSError name its own cause, exit 3. Still open: alternate.py:127's
  Popen (fork failing; CreateProcess failing) and alternate.py:111's
  os.remove (WinError 32 while a left-behind engine holds the file,
  FLED-0066's case) end alternate with that message alone: no `stopped`
  result and no "new-2 failed: ..." sentence. Not fixed in FLED-0089:
  § 4.15 lists when a run fails, and a command that cannot start is not
  there, so this needs a spec amendment the engines review. Hazard: if
  the file cannot be removed, § 4.15's promise that DIR holds exactly
  the runs in `stopped.finished` breaks; the sentence must say so.
  Engines, 2026-11-24 (FLED-0089 review): all three agree a command that
  cannot start is a failed run, with the § 4.15 amendment. UT Ants'
  conditions: the stopped report carries the OS cause (such as "B: No
  such file or directory"), and an alternate where one side never
  started gives no pass or fail verdict.
  2026-11-29: fixed in the FLED-0103 commit, spec § 4.15 and INV-80
  amended; out for review to Vestige, UT Ants, DOOM Ants and
  ExperiRays. A command that cannot start ends "the command could not
  be started (CAUSE)", exit_code null, no verdict; a failed run's file
  that cannot be deleted is named in the reason as still there.
  Reviews folded 2026-11-29 (all four said adopt): the cause names
  the file the system names; standard error's descriptor taken before
  the start; a taskkill that cannot run ends cmd.exe alone and says so;
  127 and 126 (9009 on Windows) read as the shell's. A `stopped` key for
  an undeleted file is filed as considered.
  **Layman:** When frameledger cannot start an engine run, or cannot clean up after a failed one, it says which run and keeps the usual failed-run report.
  Kind: fix.
  Source: review-2026-11-24 lane 03, queued by FLED-0089.

- ✅ [FLED-0104] **--help into a closed pipe exits 120, and 120 under bisect reads as bad.**
  Found next door during FLED-0089, present at eb40de0 too. argparse's
  --help buffers its text; the flush at exit fails on a closed pipe, so
  Python exits 120, outside main's handlers. `frameledger check --help`
  and `frameledger bisect --help` with standard output a pipe whose
  reader is gone both exit 120. INV-42 wants 128 from a bisect command
  line, and INV-52 says a failed write never reads as a verdict; git
  bisect run reads 120 as bad. Fix: flush standard output inside the
  SystemExit handlers, through _write, so a failure reaches _failed_write.
  Fixed in a commit "FLED-0104: --help into a closed pipe fails the
  write, not exit 120" (2026-11-29): both SystemExit handlers flush
  standard output, and a failure is a failed write, exit 3 or 128 under
  bisect. Out for review with the engines and ExperiRays.
  Shipped 2026-11-29 in c27205a and its fold. --help's text now goes
  through _write (_Parser.print_help), so a failed write is caught
  whether standard output is buffered or not: exit 3, or 128 under
  bisect. Reviewed by Vestige, UT Ants, DOOM Ants and ExperiRays. A
  closed standard error is queued as FLED-0118.
  **Layman:** Asking a bisect run for help with its output cut off must stop the bisect, not mark the commit bad.
  Kind: fix.
  Source: FLED-0089 sweep, 2026-11-24.

- ✅ [FLED-0105] **A warning given once per row is grouped, so a repeated fault cannot bury the rest.**
  UT Ants, reviewing FLED-0090 (2026-11-25): forgiven_breach
  (row_quoting), unknown_frame_name and negative_value each warn
  once per offending row, so a long capture with one repeated fault
  can bury the useful warnings in a report. Low priority: it has not
  bitten an engine yet. Decide with the engines whether to group per
  code with a count, or list the first rows and count the rest, and
  what the JSON warnings list holds; check FLED-0041 for whether that
  is an addition.
  Decided by Vestige, UT Ants and DOOM Ants (2026-11-29): one entry per
  file, code and rule, the first one's, with `count` (absent means 1),
  in every command's warnings and check's text list. Built in 3d7a547;
  out for review.
  Reviews of 3d7a547 by Vestige, UT Ants, DOOM Ants and ExperiRays
  folded in d1a5e2f: every grouped code, and the scenes and
  variants call sites, now tested; summaries one sentence per code and
  rule; § 4.8 says which first. Not taken: "minimum" in the schemas (the
  walkers refuse it).
  **Layman:** A long run with the same fault on many rows gives one warning with a count, not thousands of copies.
  Kind: enhancement.
  Source: ut-ants-review-2026-11-25.

- ✅ [FLED-0106] **A dead standard error after a hangup never turns exit 3 into Python's 1.**
  UT Ants, reviewing FLED-0091 (2026-11-25), low priority. Verified by
  read:
  - cli.py: _complain, _print_fault and bisect's "frameledger:
    stopped" print write to standard error unguarded, inside except
    blocks. After a hangup each raises EIO out of main: exit 1.
    _failed_write already guards its own print; one guarded stderr
    helper would serve them all.
  - alternate.py run_all: the "alternate: running X" progress print
    raises EIO when the terminal went before the SIGHUP handler ran.
    It comes before that run's command starts, so nothing is left
    running, but no stopped result is given and the exit is 1. Guard
    it: a dead stderr means no progress lines.
  7a9c8c0 (2026-11-29): standard_error.say prints a line on standard
  error and, when it cannot be written, points the descriptor at the
  null device, so later lines and the exit flush cannot fail. Every
  stderr line goes through it, alternate's progress line too. INV-52
  amended. Out for review with Vestige, UT Ants, DOOM Ants and
  ExperiRays.
  Reviewed by Vestige, UT Ants, DOOM Ants and ExperiRays (2026-11-29);
  all adopt. Folded in the next commit after 7a9c8c0: opening or putting
  the null device in place can fail too, and is caught; a closed stream;
  a descriptor the null device took is kept; _failed_write shares
  standard_error.to_null, which also removes an older leak.
  **Layman:** If the terminal is gone, frameledger still ends with its own error code instead of a generic crash code.
  Kind: fix.
  Source: ut-ants-review-2026-11-25.

- ✅ [FLED-0107] **The pre-commit hook is the skeleton's current one.**
  .githooks/pre-commit is an older copy of
  ~/.claude/skeleton/files/.githooks/pre-commit, which checks links
  against the index, skips fenced code and follows renames. Two gaps
  the newer hook closes: a failing `git diff` in the staged-name loop
  passes the hook silently, and a renamed .md is not checked
  (--diff-filter=ACM). Keep tests/test_hooks.py passing.
  Engines, 2026-11-25 (all three): file it apart from FLED-0093.
  ExperiRays' cold read (2026-11-25) found the same unchecked git diff
  in the staged-name loop, and the survivor check's git diff pipelines
  likewise (no pipefail, stderr to /dev/null). Both belong here.
  FLED-0097 (2026-11-25) queues readability lane 09's pre-commit finding
  here: the survivor check repeats its strip-and-trim sed on the added
  lines and pipes into a nested while. Not fixed in FLED-0097: these are
  the lines this item replaces with the skeleton's hook, so a tidy now
  would be thrown away. Check the new hook does not repeat it.
  c202528 (2026-11-29): the skeleton's hook adopted. It closes the
  rename gap and the repeated sed; it does not close the git-failure
  gaps (measured: a failing git diff, show or grep passes it too), so
  every index read goes through g(), which fails the hook at the end.
  Out for review.
  7d140d8 (2026-11-29): reviews of c202528 folded (Vestige, UT Ants,
  DOOM Ants, ExperiRays). No reader stops git short, so SIGPIPE no
  longer blocks a good commit; the user's git settings no longer change
  what is read; a copy in a renamed file is diffed with its old name;
  outside a work tree the hook fails. The link check stays index-based
  beside scripts/check_docs.py, which reads the working tree at the
  gate.
  **Layman:** Bring this project's document check up to date with the shared starter version.
  Kind: chore.
  Source: review-2026-11-25-FLED-0093.

- ✅ [FLED-0108] **check warns when the close line's frame count disagrees with the rows.**
  From FLED-0094's open question: check passes a close line claiming
  2000 frames over 2 frames of rows, and § 4.5 ties the count to nothing.
  Engines (Vestige, UT Ants, DOOM Ants, 2026-11-25): its own item, a
  warning, never a refusal (FLED-0040's stability promise; a writer may
  one day sample rows). Warn only where the rows carry a per-frame measure
  such as frame/wall, and only when rows_dropped does not explain the gap.
  § 4.5 to say what the count means. Vestige: a short count thins the
  windows floor reads, and only check can see rows the engine never wrote.
  2026-11-25, our cold read of ExperiRays d680e37: ExperiRays writes the
  close count as the recorded frames only, its warm-up frames left out
  (frames.count() - warmup), though their rows are not written either.
  When § 4.5 says what the count means, it should settle whether frames
  never written as rows, such as a warm-up, are counted.
  2026-12-07: the engines agreed both points (frames counts the frames
  the file has rows for; warn only with frame/wall rows and no dropped
  rows, either direction). Built in c58cece; sent to the engines and
  ExperiRays for review.
  2026-12-07 reviews of c58cece so far. UT Ants: no bug; clearer wording
  at ledger.py's docstring and message and § 4.5 ('how many frame
  numbers'), give the frame/wall condition's reason; add a hole case (a
  span count would pass); a hole should warn frame_missing alone. DOOM
  Ants: keep both warnings on a hole; kit at 5 right; full review to
  follow. ExperiRays: no defect; dropped rows explain only a count too
  high, so a too-low count could still warn under drops; a frame whose
  every row breaks a rule is not counted, so say whether § 4.5 counts
  it; a one-frame run is never checked; the test leans on unstated facts
  of schema-1.csv; test_floor and test_strict order the codes
  differently; include/frameledger.h's fled_close comment still says the
  engine's frame count. Vestige decides the hole question (asked,
  message 2979).
  2026-12-07: Vestige approved and, with DOOM Ants, kept both warnings
  on a hole (UT Ants preferred frame_missing alone). Every review
  folded: the method is check_frame_count (DOOM Ants); dropped rows
  excuse a count too high, never one too low (ExperiRays); a hole case
  (UT Ants); § 4.5 says how the count is taken, why a file with no
  frame/wall is not judged, and that a one-frame run is not; the writer
  header says what frames counts (ExperiRays).
  **Layman:** A run file that says it holds more frames than it does is flagged, since that usually means the engine lost rows.
  Kind: enhancement.
  Source: engines-review-2026-11-25-FLED-0094.

- ✅ [FLED-0113] **The workflows' repeated steps are written once.**
  Split from FLED-0096 (the workflows bullet), as it can be proven
  only by a push and a release-candidate tag, not by the local gate.
  Repeated: the checkout pin (ci.yml, and three times in release.yml),
  the uv install (four jobs), the py() wrapper and tag-to-version
  step (release.yml's check and release-files jobs). A third copy of
  py() and of the build-and-notes step is in scripts/check-release.sh,
  whose header says release.yml makes "the same check". One shape: a
  script holding the build, the notes check and py(), which both
  release jobs and check-release.sh call.
  From FLED-0097's review (2026-11-25): the uv install also differs:
  release.yml uses pip on Windows, pipx elsewhere; ci.yml uses pipx on
  every system, Windows included, so pipx on Windows runners is already
  proven on each push (DOOM Ants). Unify on pipx here; the tag proves
  only the release job's environment (Vestige, UT Ants). No reason for
  the pip path is recorded (FLED-0007, 1ef1cba).
  Built in 37a0fec (2026-12-03): scripts/release-build.sh and
  .github/actions/install-uv; proven locally on v0.9.0; release.yml's
  first real run is the next release-candidate tag. Out for review.
  Shipped 2026-12-03: f1261d7 folded the reviews; Vestige adopted. Its
  dry-run point: the owner chose to push without an rc tag (2026-12-03),
  so release.yml's first run is the next release.
  **Layman:** The release and test setup steps are kept in one place, so a change cannot miss a copy.
  Kind: refactor.
  Source: review-2026-11-24.

- ✅ [FLED-0114] **Builders that several test files share live in helper modules.**
  Settled in FLED-0096 for test_compare.py's builders, now in
  tests/compare_runs.py. The rule: a builder two or more test files
  use lives in a helper module, never a test module. Still imported
  from test modules: test_alternate's Bench, analyser, without_added
  and command_line; test_compare_scenes' Files and by_scene;
  test_compare_variants' VariantBench and variant; test_budget's,
  test_trust's, test_presentmon's, test_noisy_run's, test_bisect's,
  test_compare_load's, test_compare_measure's, test_baseline's,
  test_release's and test_cli's builders.
  Built in 0583091 (2026-12-03): 13 helper modules; no test module
  imports another. Out for review.
  Shipped 2026-12-03: daa992f folded the reviews; all four adopted.
  **Layman:** Test code used by many test files is kept in its own shared file, not borrowed from another test file.
  Kind: refactor.
  Source: engine-answers-2026-11-25.

- ✅ [FLED-0115] **The variants table names its verdict column for what it holds.**
  compare --variants' text table heads the rank measure's own verdict
  (§ 4.16) "measure" (render._variants_body). FLED-0097 kept the header
  and added a comment, since a rename changes output and
  test_compare_variants pins it. Rename it (UT Ants: "rank verdict";
  Vestige: "measure verdict") with a CHANGELOG line, in a release that
  already changes output (all three engines, 2026-11-25).
  Built in 21c9ed2 (2026-12-03): option A — "measure" kept, the title
  says it is the rank measure's verdict. Out for review.
  Shipped 2026-12-03 (21c9ed2, fold dec6e64). Not renamed: "rank
  verdict" made the header 102 columns, past § 4.16's 100, so the
  engines chose to keep "measure" and have the table's title say it is
  the rank measure's verdict. This also answers FLED-0097's review note
  on render.py's variants "measure" column; the scenes table's "measure"
  holds a name, as § 4.16 now says.
  **Layman:** A column in one results table is labelled "measure" but shows a pass/fail verdict; relabel it when the output next changes anyway.
  Kind: ux.
  Source: review-2026-11-25-FLED-0097.

- 📋 [FLED-0116] **Compare holds a summary of each run, not the run whole.**
  Review: review-code lane 06, compare.py `compare()`: every Run of
  both sets stays whole for the whole compare, though after reading
  it needs only each run's header, notices, counts, noise and values.
  Queued from FLED-0099, not fixed there: the change reshapes
  compare()'s interface and its callers (variants, scenes, bisect),
  so it needs a decision. Measured 2026-11-26 after FLED-0099:
  about 33 MB held per 100,000-row run, so a 3-against-3 compare of
  such runs peaks near 200 MB. Ask the engines their rows per run
  and runs per compare before building it.
  The owner, 2026-12-03: leave it queued. Vestige (about 350 MB) and
  DOOM Ants (about 200 MB) measured their runs and called it low
  priority.
  **Layman:** A compare of many long runs needs less memory, if the engines say their runs are long enough to need it.
  Kind: perf.
  Source: review-2026-11-24.

- 💭 [FLED-0117] **alternate's `stopped` result could name a failed run's file that could not be deleted.**
  From FLED-0103's review (2026-11-29). When a failed run's file
  cannot be deleted, § 4.15 says so only in `stopped.reason`; DIR then
  holds a file `stopped.finished` does not name. All four reviewers
  (Vestige, UT Ants, DOOM Ants, ExperiRays) said the sentence is enough
  now: no consumer parses `stopped` for leftover files, and a reader
  trusting `finished` is safe. A key is a FLED-0041 schema change; add
  it when a consumer needs to clean up DIR from a script.
  **Layman:** If a tool ever needs to tidy up after a failed comparison run, the machine-readable result could list a file frameledger could not delete.
  Kind: enhancement.
  Source: review-2026-11-29 FLED-0103, all four reviewers.

- ✅ [FLED-0118] **A closed standard error exits 120, and 120 under bisect reads as bad.**
  Found by DOOM Ants and Vestige reviewing FLED-0104; older than it.
  With standard error a pipe whose reader is gone, `check --bogus` and
  `bisect --bogus` both exit 120 (checked 2026-11-29): _complain,
  _print_fault and the bisect "stopped" line print to standard error
  with nothing catching a failure. It matters for `2>&1 | head` under
  git bisect run, which reads 120 as bad. Not fixed in FLED-0104: a
  different stream, and the fix (what to do when the error report itself
  cannot be written) is a decision of its own. FLED-0103's fold left the
  alternate progress print's case alone for the same reason.
  Closed with FLED-0106 in 7a9c8c0 (2026-11-29), the same root cause:
  with standard error a closed pipe, check --bogus and bisect --bogus
  now exit 3 and 128 (measured 120 and 120 before);
  tests/test_cli.py::test_standard_error_on_a_closed_pipe (renamed in the review fold). Out for review
  with FLED-0106.
  Shipped with FLED-0106 and its review fold (2026-11-29).
  **Layman:** A bisect run whose error output is cut off must stop the bisect, not mark the commit bad.
  Kind: fix.
  Source: FLED-0104 review (DOOM Ants, Vestige), 2026-11-29.

- ✅ [FLED-0119] **The gpu_load warning fires above 10 % at the start, not 20 %.**
  Vestige 3D_E-1022 (2026-11-29): two runs failed the floor with
  gpu_busy_pct.start 12 % and 99 %; seven clean runs on the same binary
  read 0-3 %. trust.py's gpu_load warns only above GPU_BUSY_LIMIT = 20,
  so the 12 % run had no warning (the 99 % one did, as floor's first
  line). Vestige: lower the warning to 10; a warning costs nothing.
  Leave compare's --max-gpu-busy at 20: it reads gpu_busy_pct.peak and
  marks a run under load, and one idle-desktop sample read 21 %.
  Ask UT Ants and DOOM Ants before building; the spec's figure for the
  warning changes with it.
  Built in 3859269 (2026-12-03): gpu_load warns above 10 at the start;
  compare's --max-gpu-busy stays 20, pinned at 20. Out for review to
  Vestige, UT Ants, DOOM Ants and ExperiRays.
  Shipped 2026-12-03: 3859269, reviews folded in f6880fc (all four
  adopt).
  Vestige, 2026-12-03: --max-gpu-busy stays 20 until its idle-desktop
  peak log says otherwise; a false under-load is only inconclusive.
  **Layman:** frameledger warns sooner when another program was already using the graphics card as a run began.
  Kind: enhancement.
  Source: vestige-request-2026-11-29.

- ✅ [FLED-0120] **An --fps beyond decimal range says the range, not Python's error name.**
  Found in FLED-0109's survey (2026-12-03): floor --fps 1e-999999
  prints "--fps is out of range (Overflow)" (cli.py _frame_time_us),
  naming a decimal exception class where the neighbouring refusal says
  "gives a frame time of … ms, outside 0.001 to 1000000000 ms". It is
  exit 3 and no traceback, so nothing breaks; the words are the defect.
  Ask the engines whether to say the range instead.
  **Layman:** an impossible frame rate gets a plain message instead of a programming term.
  Kind: fix.
  Source: fled-0109-survey-2026-12-03.

- ✅ [FLED-0121] **Skips tested by exit code 125 alone also check their reason.**
  ExperiRays' cold read of 7f4e361 (FLED-0109), Q2: skips checked by
  exit 125 alone, so a skip for another reason passes:
  test_bisect.py's --segment view:3, --skip-straddle and three broken
  runs cases, and test_generated_frames.py's bisect of an all-generated
  run. Not taken in FLED-0109, which closed refusals (exit 3 and 128).
  Each case asserts its skip_reason or its summary's words.
  **Layman:** some tests only check that a bisect step was skipped, not why; each gets its reason checked.
  Kind: test.
  Source: review-experirays-2026-12-03-FLED-0109.

- ✅ [FLED-0122] **The run-text builders the tests share are one where they are near copies.**
  DOOM Ants' review of FLED-0114 (0583091): bisect_runs.run_text and
  budget_runs.run_text are near copies; budget's allows a None frame (a
  hole) and writes run_id "r" rather than the header's. One run_text
  with holes and the header's run_id would serve both; look at
  scene_files' and noisy_runs' run_text at the same time. Not taken in
  FLED-0114, which moved code whole so the move could be checked line
  by line.
  ExperiRays (cold read of 0583091): the shared builders reuse names for
  different things (run_text in six helpers, run in trust_runs and
  bisect_runs, rows, HEADER), and test_markdown's write_runs is a near
  copy of baseline_runs.write_runs. Take both with the merge.
  Vestige (review of FLED-0114): load_script is in four test files;
  three copies are identical (test_make_kit, test_frozen, test_schemas),
  test_release's differs. Take it with the merge.
  **Layman:** two nearly identical pieces of test code that write sample run files become one.
  Kind: refactor.
  Source: review-doom-ants-2026-12-03-FLED-0114.

- ✅ [FLED-0123] **An --fps at decimal's far extremes is refused in true words.**
  DOOM Ants' review of 40faf3d (FLED-0120), reproduced 2026-12-05:
  floor --fps 1e1000030 prints "gives a frame time of 0.000e-1000023
  ms", as 1000/N underflows to zero; and --fps
  1E-99999999999999999999999 is refused as "is not a number", though it
  is one. Both exit 3, so only the words are wrong.
  **Layman:** Two absurd frame rates get messages that say what is wrong, instead of a zero frame time or "not a number".
  Kind: fix.
  Source: review-doom-ants-2026-12-05-FLED-0120.

- ✅ [FLED-0124] **The gate runs the tests on at most 4 processes.**
  claude-config, 2026-12-07: the machine's shared rule (coding.md § 6, Share the machine) caps workers at 4, since RAM keeps running low. scripts/local-ci.sh ran pytest on up to 6 (-n auto --maxprocesses 6), chosen by FLED-0102 because more were no faster on the 12-CPU machine.
  **Layman:** The checks use fewer processor cores at once, so other work on the computer keeps enough memory.
  Kind: chore.
  Source: claude-config-2026-12-07.

- ✅ [FLED-0125] **check --expect on a file with a line that is not UTF-8 gives exit 1, not 3.**
  Found folding FLED-0074 (ExperiRays's review of e24fc49). Under
  --expect, expect.py's _read decodes FILE with text_lines, which
  raises at the first line that is not UTF-8, so check stops with exit
  3, "line N: the line is not UTF-8 text". Plain check lists the line as
  an encoding breach, exit 1, and § 4.19 says a FILE that breaches is
  exit 1 with its differences still named. FLED-0074 fixed only the
  gzip case. Shown 2026-12-07 with a gzipped file before that fix.
  **Layman:** Comparing a damaged run file with the expected one reports the damage, instead of stopping with an error.
  2026-12-07: built in 638d585: under --expect, a FILE line that is not
  UTF-8 is exit 1, listed as a breach with the differences still named,
  the line compared with each such byte as U+FFFD. The expected file's
  stays exit 3. Sent to the engines and ExperiRays for review.
  2026-12-07: reviews of 638d585 folded; shipped. Vestige, UT Ants and
  DOOM Ants approved; ExperiRays found the U+FFFD wording wrong (one per
  invalid byte sequence, not per byte) and the header, static and close
  lines untested.
  Kind: fix.
  Source: experirays-review-2026-12-07-FLED-0074.

- ✅ [FLED-0126] **The entry documents answer a newcomer's questions.**
  review-readme (2026-12-07, three lanes, read at c09ca64) over README.md, docs/guide.md, CONTRIBUTING.md, SECURITY.md and docs/support-policy.md: 27 places a stranger must ask (6 assumed knowledge, 3 order, 11 undefined or two-way terms, 7 missing). Record kept local in docs/private/reviews/2026-12-07/review-readme/. Three are the engines' to decide: whether the README says what the three engines are and that frameledger needs none of them; a private security channel without a GitHub account; a reply timeline in SECURITY.md. The lanes' suspected stale claims (versioning-overrides.md on FLED-0015, README on releases up to 0.7.0, README and CONTRIBUTING on what gates a push) are checked and fixed here too.
  2026-12-07: the engines decided the three policy findings (all three
  engines public, so linked; the form needs a GitHub account, no other
  channel; no reply time promised). All 27 fixed, with one stale claim
  (versioning-overrides.md on FLED-0015); out for review.
  2026-12-07: reviews of 7f2c080 by Vestige, UT Ants and DOOM Ants
  folded: nothing untrue; ten clarity points taken. Not taken: package
  names and locale steps for distributions other than Ubuntu, and a
  PresentMon command line (Vestige, low): neither can be checked here,
  so the text names only what CI runs and which PresentMon release is
  read. ExperiRays' cold read is asked for in its inbox; the item ships
  once it is folded.
  2026-12-10: ExperiRays' cold read of 7f2c080 folded: nothing
  untrue. Taken: links for § marks and discovery S7 in
  versioning-overrides.md, ROADMAP.md linked from CONTRIBUTING.md, the
  clone steps before the compiler list, Get-FileHash given its file, the
  guide's FLED_VERSION sentence and PresentMon paragraph rewrapped. Not
  taken: the "Inside 0.x" bullet only points to its section. Shipped.
  **Layman:** Someone new to frameledger should be able to read its front-page documents without getting stuck on an unexplained word or a missing step.
  Kind: doc.
  Source: review-readme-2026-12-07.

- ✅ [FLED-0127] **A stranger's install and first report, run step by step.**
  review-readme read the steps but ran none. Run verify-instructions over README.md's Install and Usage and docs/guide.md's path to a first report, in a clean environment, after FLED-0126; queue what fails.
  2026-12-07: run at 7f2c080 against release 0.9.0, in ubuntu:24.04 and
  fedora containers. Both install routes ended in `frameledger: command
  not found` (pipx's ~/.local/bin not on PATH; ~/.local/bin missing for
  the zip's link), and a venv needs python3-venv on Debian and Ubuntu.
  Fixed in README.md and the guide's step 1, with a curl line for the
  zip and a note that only check, report and --selftest answer on the
  quick-start run.csv; each fixed route re-run green in a fresh
  ubuntu:24.04 container. Guide outputs matched byte for byte. Windows
  and macOS steps could not be run here. Out for review.
  2026-12-07: reviews of 427e7d5 by Vestige, UT Ants and DOOM Ants
  folded. Fixed: the zip was fetched as frameledger.zip but unpacked by
  its versioned name (DOOM Ants); sudo on each package install, with
  Fedora and macOS routes for pipx; pipx ensurepath in the install
  block; PATH set with export and kept in ~/.zshrc or ~/.bashrc, which
  also covers macOS, instead of logging in again; a venv works only
  while active. Both routes re-run green as a non-root user in fresh
  ubuntu:24.04 and fedora containers; macOS and Windows not run here.
  ExperiRays' cold read is asked for in its inbox; the item ships once
  it is folded.
  2026-12-10: ExperiRays' cold read of 427e7d5: its six points were
  already fixed by the engines' fold. The Windows steps ran on the
  Windows 10 test PC against 0.9.0: the zip's hash matched, Expand-Archive,
  PATH and frameledger.cmd gave check and report as the guide
  shows; a venv and pipx installed and ran it. Added: pipx on Windows is
  py -m pip install --user pipx, run as py -m pipx, and a venv's
  Windows activate line. macOS not run. Shipped.
  **Layman:** Actually follow the install instructions on a clean machine, the way a newcomer would, to prove they work.
  Kind: audit-fix.
  Source: review-readme-2026-12-07.

## 1.0.0 — fully working

Every sign in docs/discovery.md met, measured and reviewed.

- ✅ [FLED-0046] **A million-row survey finishes in under a minute.**
  Measure S19 on the owner's machine and keep a benchmark in the
  gate so it stays true.
  Measured 2026-11-24, busy machine (load 5), nice 19, Python 3.10:
  survey --fps 60 over ten generated runs, 1000030 rows in all, 5.9 s
  wall, 92 MB peak. Refute: regenerate and time survey. Asked the three
  engines how the gate should keep it true (one million-row test under
  60 s, 100k under 6 s, or a growth-ratio check). Owed: their answers,
  and a quiet-machine timing.
  2026-11-24: the three engines chose A, a million-row survey test in
  the gate failing above 60 s. Built as tests/test_speed.py, marked
  slow; 6.2 s here under load; the failure message gives the time
  (Vestige). The growth-ratio check DOOM Ants offered is left out, as
  Vestige and UT Ants would add it only if a runner proves too slow. No
  quiet-machine timing: the busy figure is an upper bound and already
  ten times inside S19. Sent to the engines and ExperiRays for review.
  2026-11-24: four reviews of 6104019 folded (no bug found); runs now
  shaped like each engine's writer; 5.7 s here under load; gate green on
  3.10 and 3.15.1.
  **Layman:** Checking a very large batch of test runs takes less than a minute.
  Kind: perf.
  Source: engine-answers-2026-11-10.

- ✅ [FLED-0047] **The reader is fuzzed with broken files.**
  Random and mangled run files, generated with the standard library,
  never crash the reader: each gives a format breach or LedgerError.
  2026-11-23: built as tests/test_fuzz.py. 4000 seeded cases from
  the fixtures, read by ledger.read_bytes and then strict.warnings,
  found no crash. Five planted crashes (deep JSON, long numbers, row
  field count, close fields, non-UTF-8) were each caught. Sent to the
  engines for review.
  2026-11-23: shipped at e57d584. Four reviews folded (Vestige,
  DOOM Ants, UT Ants, ExperiRays). ExperiRays found two reader crashes,
  a static line nested deep and a quoted field past csv's limit; both
  are now breaches, and the fuzz reaches both. Gate green on 3.10 and
  3.15.1. FLED-0088 filed for floor's time on huge walls.
  **Layman:** Feed the tool thousands of broken files to make sure none of them crash it.
  Kind: test.
  Source: engine-answers-2026-11-10.

- ✅ [FLED-0048] **Full code, test, security and README reviews before 1.0.**
  review-code, review-tests, review-readability and review-readme
  over the whole project, with every finding closed or recorded.
  2026-11-24: review-tests, review-code (with performance),
  verify-delivery and review-readability ran over the whole tree. No
  CRITICAL or HIGH bug; 1807 tests pass. Every finding is queued in §
  Review fixes as FLED-0089 to FLED-0102; records are kept local in
  docs/private/reviews/2026-11-24/. review-readme has not run yet. This
  item ships when those items close and review-readme has run.
  2026-12-07: review-readme ran over README.md and the four files it
  sends a newcomer to first (three lanes); its findings are FLED-0126,
  and running the steps is FLED-0127. This item ships when those close.
  2026-12-10: FLED-0126 and FLED-0127 shipped, so review-readme has
  run and its findings are closed. Every finding is shipped but
  FLED-0116, queued by the owner (2026-12-03). Shipped.
  **Layman:** A full independent check of the whole tool before calling it finished.
  Kind: audit-fix.
  Source: engine-answers-2026-11-10.

- 📋 [FLED-0014] **Each engine finds and fixes a bottleneck with it.**
  Vestige (3D_E-0786), UT Ants (UTA-0437) and DOOM Ants each write run
  files, and each finds a bottleneck from a report and fixes it. UT
  Ants' c80d41d/d9009b1 pair is a ready known-slowdown case. At least
  one engine writes from the spec alone. Claims S1, and S7 in use.
  Status 2026-11-05. DOOM Ants: writer is DOOM-0502 (shipped
  2026-10-30, header pinned at v0.2.0); consumer is DOOM-0431 (bench
  harness, parked). Used for per-pass A/Bs of two features, but read
  with a private script, not compare (see FLED-0026). No bottleneck
  found and fixed from a report yet. UT Ants: UTA-0437 not started;
  the c80d41d/d9009b1 pair not yet run.
  Vestige 2026-11-05: 3D_E-0786 shipped 2026-10-31 (--frame-log,
  header v0.1.0). check and report used on a real run; no bottleneck
  found and fixed yet; GPU contention has blocked interleaved run
  sets. Its writer leaves `inputs` empty, so compare would refuse its
  runs; Vestige is filing that on its own roadmap. No frameledger
  finding.
  2026-11-10: moved from 0.3.0 to 1.0.0. It waits on the engines' use,
  not on code, so it gates 1.0 rather than 0.3.0. Engines' status:
  nothing in frameledger blocks any of them. Vestige is blocked by
  other GPU users (FLED-0030); UT Ants' writer UTA-0437 sits in its
  own 1.0.0; DOOM Ants uses it with a private script (FLED-0031).
  2026-12-10, the engines' answers. Vestige: met. 3D_E-0795
  (2026-11-13) found single-frame stutters on the meadow flythrough
  from frame logs and fixed them (b3cadfe): longest frame 15.3-16.2 ms
  to 12.5-13.5 ms on an RX 6600; floor and compare --baseline are its
  gates (3D_E-0970). DOOM Ants: not met. The writer works but pins
  header 0.7.0 (DOOM-0654 moves it); no bottleneck found from a report
  yet; next is a report on a heavy map. UT Ants: not met. Its writer
  UTA-0437 is not built and sits behind its own 0.2.0. All three:
  nothing in frameledger is in their way. Ordering is each engine
  owner's choice.
  **Layman:** The real test: each game finds something slow with this tool and fixes it.
  Kind: investigate.
  Source: design-2026-10-24.
  Blocked-by: FLED-0007.

- 🚧 [FLED-0015] **A version anyone can use.**
  Offer frameledger to engines other than the three it serves. Not
  started before the three engines' requirements are met. What "anyone
  can use" needs (install, documentation, a stable format promise,
  support) is to be decided then.
  2026-11-10: planned for 1.0. The engines' answers and the owner's request
  split it into the 0.6.0 to 0.9.0 items; it is met when they ship
  and a stranger's engine is analysed (S7).
  2026-12-10: the 0.6.0 to 0.9.0 items have shipped. S7 is being run two
  ways: a fresh helper that has not read the analyser's code writes a
  Go writer from docs/specs/FLED-0001-run-file-format.md alone and
  proves it with the 0.9.0 kit; and ExperiRays, an engine outside the
  three, is asked to write a run from its renderer the same way.
  2026-12-10: S7 run. A fresh helper with only the spec and an analyser
  built from 95f6416 wrote a Go writer: all 22 kit cases
  passed check --expect on its first run, each --strict warning the
  case's own (re-run and rebuilt here). It read about a tenth of the
  spec. Eight gaps it had to guess are FLED-0128. ExperiRays declined to
  be the outside engine: it already writes with frameledger's header.
  Whether this run meets "a stranger's engine is analysed" is asked of
  the engines.
  2026-12-10: the three engines decided the Go writer's run meets S7.
  A real outside engine's run is moved after 1.0 as FLED-0129. Still
  open: FLED-0014 (Blocked-by).
  **Layman:** A version of frameledger that any game developer can pick up and use, not only our three engines.
  Kind: feature.
  Source: user-request-2026-10-24.
  Blocked-by: FLED-0014, FLED-0036, FLED-0037, FLED-0038, FLED-0040, FLED-0041, FLED-0042, FLED-0043, FLED-0044, FLED-0045.

- ✅ [FLED-0087] **The test suite runs clean on Windows.**
  Vestige ran the suite at b19303a on a Windows 10 box, 2026-11-23.
  Test-only defects, each read against the code:
  - test_baseline.py test_bad_baseline_files expects `C:\runs\kept-1.csv`
    refused on every system, but on Windows it is absolute, and
    baseline._resolve rightly says "which is not a file".
  - tests/schema_samples.py Bench.command uses shlex.join; cmd.exe reads
    no single quotes, so every alternate sample stops. Use
    subprocess.list2cmdline on Windows, as test_alternate.py does.
  - test_markdown.py test_line_starts_are_escaped and test_plain_text.py
    test_path_text_cannot_forge_a_line make names Windows cannot hold.
  - test_presentmon.py test_refusals: two parametrize ids are whole rows,
    past Windows' 32767-character environment limit; give short ids.
  Not checked: the box has no git or C compiler, so build_release.py and
  the guide's C examples could not run there. CI runs ubuntu and macos
  only; whether to add Windows is for the engines.
  Decided 2026-11-23: it does not hold up 0.9.0 (UT Ants, DOOM Ants,
  Vestige; every fault is in a test, none in frameledger). The owner
  chose a windows-latest job in ci.yml on every push, added once this
  item makes the suite green there; that job also has git, so it covers
  the build_release and kit tests Vestige's box cannot run. Re-checked
  by Vestige at 8248130: only this item's failures remain.
  Built 2026-11-23 on branch fled-0087-windows (draft PR #2), with the
  windows-latest job in ci.yml. The first Windows CI run found four more
  test faults Vestige's box could not reach (WSL's bash in System32, a
  CRLF checkout of two release files and a fixture); the second, the kit
  driver's text-mode stdout. The third run, at ed12fd9, passed every
  gate step on all three systems. With the engines for review.
  Shipped 2026-11-23. Reviewed by Vestige, UT Ants and DOOM Ants, with
  ExperiRays' cold read; no defect found; folded at 16c1341, where every
  gate step passed on ubuntu, macos and windows-latest (Windows: 1775
  passed, 19 skipped; writer and kit run natively with mingw-w64 GCC).
  ci.yml now runs windows-latest on every push.
  **Layman:** Some tests fail on Windows because of how the tests are written, not because frameledger is wrong there.
  Kind: test.
  Source: vestige-windows-run-2026-11-23.

- ✅ [FLED-0088] **A run of huge frame walls makes floor step through millions of windows.**
  Measured 2026-11-23: small-run.csv with each frame/wall at
  999999999.999 conforms; `floor --fps 60` judged 999999 one-second
  windows in 4.4 s, and `report` took 0.15 s. Time grows with the run's
  length in seconds, not its frame count, so thousands of such frames
  would run for hours. ExperiRays raised the window loop reviewing
  FLED-0047 without measuring it. Decide with the engines: cap the
  windows, step past empty stretches, or refuse such a run.
  Decided 2026-11-24 by Vestige, UT Ants and DOOM Ants: refuse, at 24 h.
  Built: past 24 h after the warm-up the window check is inconclusive
  without stepping its seconds (§ 4.7, INV-134); the frame check still
  runs. Sent to the engines and ExperiRays for review.
  2026-11-24: four reviews of ca48830 (Vestige, UT Ants, DOOM Ants,
  ExperiRays), no bug found; readability points and two test gaps
  folded; gate green on 3.10 and 3.15.1.
  **Layman:** A file claiming each frame took days makes the tool count every second of those days, so a broken file can keep it busy for hours.
  Kind: perf.
  Source: review-fled-0047-2026-11-23.

- ✅ [FLED-0128] **The spec says what a stranger's writer had to guess.**
  A Go writer built from docs/specs/FLED-0001-run-file-format.md alone
  (FLED-0015's S7 run, 2026-12-10) passed every kit case, but had to
  guess eight things the spec leaves out; the analyser and kit confirmed
  each guess. Say in the spec: (1) a segment splits at its first colon,
  neither part empty; (2) which characters a segment may hold, at least
  no CR or LF; (3) the characters of ext.<engine>, and that its 32 bytes
  include `ext.`; (4) whether run_id's 64 is a format rule or the C
  writer's (the analyser takes 65); (5) zero is written 0.000, never
  -0.000; (6) a writer writes numbers plainly, no leading zeros or
  needless quotes, as --expect compares text; (7) a writer puts the
  header JSON on one line, whatever the kit's spacing; (8) § 4.19 says
  run_id comes from the header, and lists the format warning codes a
  case may expect. Each is the engines' to decide.
  2026-12-10: the three engines decided each point. Take 1, 3, 5 to 8
  as written; 6 says in the spec that --expect compares text, and 5
  gets a kit case if none covers it (DOOM Ants: C printf writes
  -0.000). Points 2 and 4 stay inside schema 1 (FLED-0040 forbids a
  new refusal): the spec says a writer MUST NOT write a control
  character in a segment or a run_id over 64 bytes, 64 being the
  format's limit; the analyser warns on each, --strict fails on the
  warning, and the kit gains a case for each. No schema 2.
  2026-12-10: built. Spec § 4.2, § 4.4, § 4.8 and § 4.19 amended, with
  INV-137. A control character in a segment and a run_id over 64 bytes
  warn forgiven_breach (rules segment_control, run_id_length), FLED-0040
  § 4.3's route for a rule earlier releases let pass. No kit case added:
  the kit shows only what a correct writer writes, and longest-fields
  (a 64-byte run_id) and negative (0.000) already cover the run_id
  limit and zero. Gate
  green; the Go writer still passes. Out for review.
  2026-12-10: reviews of 9c58844 by Vestige, UT Ants, DOOM Ants and
  ExperiRays folded. All kept forgiven_breach with a rule and no kit
  case. Fixed: a line feed in a segment ends the row, a breach
  (ExperiRays); a row that breaches gets that breach alone, as for
  row_quoting (Vestige, ExperiRays); the segment is quoted with its
  backslashes doubled (UT Ants); § 4.6 no longer promises fled_open
  refuses U+0080 to U+009F (Vestige), now FLED-0130; § 4.4 says check
  does not judge plain writing, --expect does (ExperiRays); more edge
  tests, comments and wording (all four). Shipped.
  **Layman:** Fill eight small gaps in the file-format rules that a newcomer writing their own recorder had to guess at.
  Kind: doc.
  Source: s7-go-writer-2026-12-10.

- ✅ [FLED-0130] **The C writer refuses every control character the spec forbids.**
  frameledger.h's fled_i_is_line_safe refuses bytes below 0x20 and DEL,
  but takes U+0080 to U+009F, which FLED-0128 made forbidden in a
  segment; § 4.6 promised fled_open refused every control character.
  The three engines (2026-12-10) chose to refuse them in the C writer,
  not narrow the spec, for segment, run_id and header JSON. Check the
  decoded pair C2 80 to C2 9F, never bytes 0x80 to 0x9F alone, which
  are continuation bytes of valid text (UT Ants); a segment holding
  € (E2 82 AC) is the test. Then restore § 4.6's wording.
  2026-12-10: DOOM Ants writes only ASCII segments, so the change cannot
  affect it. It asks for no change notice when this ships; its code
  review is still asked, as for every change.
  2026-12-10: built. fled_i_is_line_safe refuses U+0080 to U+009F (C2 80
  to C2 9F) in run_id, header and static JSON and a segment;
  fled_json_escape escapes them as \u0080 to \u009F, so INV-29 still
  holds. Tests: test_control_characters (U+0080, NEL, U+009F refused;
  the euro sign and U+00A0 taken), test_escape_opens; seen red, then
  green. § 4.6 says fled_open refuses a control character again; INV-135
  amended. Gate green. Out for review.
  2026-12-10: Vestige, UT Ants, DOOM Ants and ExperiRays reviewed
  37a1e66. All approve; no correctness finding. Folded: fled_i_is_c1's
  comment says its length must come from fled_i_utf8_length (all four);
  the escape picks the low byte by length (UT Ants, DOOM Ants); § 4.6
  names the range and says fled_json_escape escapes U+0080 to U+009F
  (ExperiRays); U+00C0 and U+1F3AE tests, U+00C0 seen red under a
  mutated check (ExperiRays); wording. Shipped.
  **Layman:** Make frameledger's own recorder refuse the same hidden characters the file rules now forbid.
  Kind: fix.
  Source: engine-answers-2026-12-10.

- ✅ [FLED-0056] **report gives a 0.1% low and lows as the mean of the slowest frames.**
  Today report gives p99 and a 1% low from p99. Add a 0.1% low, and
  the x% low as the mean of the slowest x% of frames, a common
  industry definition. A 0.1% figure needs at least 1000 frames, so it
  needs a too-few-frames warning like § 4.9's. Rare hitches such as
  shader compiles hide below p99. Seen in MangoHud's summary:
  https://github.com/flightlessmango/MangoHud
  Needs the engines' agreement and a spec amendment.
  2026-11-10, engines: later from all three.
  2026-11-17: moved from 0.5.0, which shipped without it, to After 1.0;
  no engine needs it now (owner).
  2026-12-15: DOOM Ants needs it for DOOM-0359 (1500-frame runs), so the
  2026-11-17 reason no longer holds. Vestige, UT Ants and DOOM Ants
  agreed: moved to 1.0.0. Labels name both lows, "1% low (p99)" and "1%
  low (mean of slowest 1%)" (Vestige). The three review the § 4.8/§ 4.9
  amendment.
  Spec: docs/specs/FLED-0001-run-file-format.md § 4.8 lows, § 4.9
  too_few_for_low, INV-138 and INV-139 (amend-0056).
  2026-12-15: built; the code goes to the three engines and ExperiRays
  for review.
  2026-12-15: shipped in 3f2ae25 and its review fold; Vestige, UT Ants
  and DOOM Ants approved the code, ExperiRays cold-read it. Released
  with 1.0.0.
  **Layman:** Shows how bad the rarest stutters are, not only the usual slow frames.
  Kind: feature.
  Source: competitor-research-2026-11-10.

- ✅ [FLED-0139] **report prints a pass's share as -0.0%.**
  A gpu_remainder of about -0.0001 ms (rounding in the GPU sum) prints
  its share as "-0.0%" in report's GPU pass table (render.py, the
  share cell). Found on DOOM Ants' first FLED-0132 files, 2026-12-15
  (d0752/new2.fl). A share that rounds to zero should print 0.0%.
  Shipped 2026-12-23: a share that rounds to zero prints as 0.0% and is
  0.0 in the JSON.
  **Layman:** A timing table can show a meaningless minus sign on a share that is zero.
  Kind: fix.
  Source: doom-ants-files-2026-12-15.

- ✅ [FLED-0140] **Read big runs faster and in less memory.**
  Measured 2026-12-17 (load average 2.7, so rough): 50,000-frame runs, 8.8 MB each. report 1.7 s, 136 MB; compare of three against three 9.4 s, 524 MB peak. cProfile: about 80% of compare's time is reading rows (ledger._read_row, _field_problem's per-field regex). Memory is one object per row, about ten times the file size. Kept exact: every check a row passes today, and every verdict. Refute: rerun perf numbers on an idle machine.
  2026-12-22: planned; measured, and nothing it waits on.
  2026-12-23: shipped. A row whose kind and segment an earlier row proved
  is checked on its frame and value alone; any row with something to say
  about it still goes through every rule. Lines are read one at a time.
  Old and new readers gave the same rows, breaches and warnings on every
  broken or altered file tried, and the same command output byte for byte.
  Counted in instructions, since the machine was busy: check does under
  half the work it did and compare about half; compare's peak memory is
  about a quarter lower. What compare still holds is FLED-0116.
  **Layman:** Long runs load in a fraction of the time and memory, with the same answers.
  Kind: perf.
  Source: frameledger-2026-12-17.

- ✅ [FLED-0141] **Pin real engine runs' answers in the tests.**
  Real engine run files (DOOM Ants' d0752 set, Vestige's and UT Ants' bench runs), kept as test fixtures with their verdicts and report figures pinned, so a change that moves a real answer fails a test. Each engine says which files it can share and that they hold nothing private. Property-based tests (Hypothesis) on the judging math too: median, spread, floor and verdict.
  2026-12-23: planned, smaller than first written. Vestige allows
  tests/fixtures/perf_compare/*.csv from its public repository (MIT, keep
  the credit; read baseline.txt and the headers before calling one an
  unedited real run) and nothing from its private runs. UT Ants has none;
  DOOM Ants' would need the owner's word. The property tests need no
  engine's files.
  2026-12-23: built. tests/test_real_runs.py pins compare, report and
  floor on Vestige's public fixtures, copied unchanged with their
  licence. tests/test_judging_properties.py checks median, percentile,
  spread, floor and both verdicts over random runs, without Hypothesis:
  the fuzz tests' way of drawing cases was enough.
  **Layman:** Tests check frameledger's answers on the engines' own run files, so a wrong number cannot slip in.
  Kind: test.
  Source: frameledger-2026-12-17.

- 🚧 [FLED-0163] **Fix the review findings that could change, hide or lose a verdict.**
  floor on shown intervals passed a run whose last intervals were
  unknown; the percent floor of a centre below 0 was negative; one scene
  or variant that could not be compared hid another's slowdown; a run
  given twice counted twice; a Python too old exited 1. With the smaller
  findings in the same code. Built on branch review-fixes, 2026-12-24;
  its own review-code comes before the push.
  **Layman:** Fixes cases where a bad run could pass, or a good one could be called slower.
  Kind: review-fix.
  Source: review-code-2026-12-23 (whole codebase at fbeb6ff).
  Priority: 1 — A stuttering run could pass, and a tiny change could be called slower.

- 🚧 [FLED-0164] **frameledger_gpu.h reads the run's own GPU work as another program's in some cases.**
  Slow scans at the start, one client holding every place, or no file
  descriptor left; and own_root 0 hid a child process's work. The
  launchers' exit 127 and 9009, which git bisect run can read as a bad
  commit, are fixed beside it. Built on branch review-gpu, 2026-12-24.
  **Layman:** The helper that watches other programs' graphics use no longer mistakes the game's own work for theirs.
  Kind: review-fix.
  Source: review-code-2026-12-23 (whole codebase at fbeb6ff).
  Priority: 1 — It makes compare refuse to judge a run nothing disturbed.

- 🚧 [FLED-0165] **Fix the review's remaining small findings.**
  Import of odd PresentMon captures, check --expect, the reader's
  warnings, tables past 100 columns, alternate's run ends, and the freeze
  and document scripts.
  **Layman:** Tidies up small mistakes: odd input files, wording and tables.
  Kind: review-fix.
  Source: review-code-2026-12-23 (whole codebase at fbeb6ff).
  Priority: 3 — Edge cases, wording and tracebacks; no verdict depends on them.

- 📋 [FLED-0166] **Settle the review findings that need a Windows machine or GitHub.**
  On Windows: does alternate run a taskkill.exe from the current
  directory, or a stop refused by taskkill read as clean (alternate.py);
  does frameledger.cmd run a py.bat from the current directory, and does
  it fall back when py is there with no Python 3. On GitHub: do three
  quick pushes to main cancel a waiting run (ci.yml), and what does a tag
  moved during a release do (release.yml). The release job holding
  id-token: write also installs uv through repository code. An import to
  a file system without hard links can overwrite a file made at that
  moment (atomic.py).
  2026-12-24: the two taskkill points and the overwrite without hard links
  are fixed on branch review-fixes; GitHub's Windows run is their first
  real test. The py.bat point and the rest stay open.
  **Layman:** A few possible problems can only be checked on Windows or on GitHub itself.
  Kind: investigate.
  Source: review-code-2026-12-23 (whole codebase at fbeb6ff).
  Priority: 4 — Each needs an unusual setup to bite; none is proven.

- 📋 [FLED-0167] **import presentmon needs far more memory than the capture's size.**
  Measured 2026-12-23: 209 MiB at 100,000 rows (7.7 MB) and 396 MiB at
  200,000. An hour at 240 fps would need about 1.5 GB, extrapolated. The
  parsed rows probably dominate, so streaming the file alone may not be
  enough.
  **Layman:** Importing a very long recording uses a lot of memory.
  Kind: optimize.
  Source: review-code-2026-12-23 (whole codebase at fbeb6ff).
  Priority: 4 — About 1.8 KB a row; an ordinary capture fits easily.

- 🚧 [FLED-0168] **bisect and budget say when a run was taken under load.**
  Today a tested run with load.peak 0.95 is judged bad with no mention of
  the load; compare refuses to judge one. Recommended: a warning, no
  change of verdict. Also decide whether bisect warns facts_unknown for a
  reference run, as § 4.18.1 says of every command, where § 4.11 limits
  warnings to tested runs. Asked of the three engines, 2026-12-24.
  **Layman:** Warns when other programs were busy during a test run, so a good version is not blamed.
  Kind: enhancement.
  Source: review-code-2026-12-23 (whole codebase at fbeb6ff).
  Priority: 3 — A loaded run can mark a good commit bad with nothing said.

- 🚧 [FLED-0169] **Tests for 51 rules a fault could break with every test green.**
  Mostly one-sided cases: a short run, a clock tick or a short set tried
  only among the old runs; a slower scene never beside an inconclusive
  one; --max-load never given with --by-scene or --variant; nothing below
  zero. Not reviewed yet: the C writer's tests, shown, schemas, explain,
  report, HTML, release and hook tests.
  **Layman:** Adds checks so that a future mistake in the judging code cannot slip through unseen.
  Kind: test.
  Source: review-tests-2026-12-23 (partial, at fbeb6ff).
  Priority: 2 — 24 of them guard a verdict; 49 of 50 planted faults went unseen by the likeliest tests.

- 💭 [FLED-0170] **bisect can skip a commit whose runs were taken under load.**
  An opt-in flag that exits 125 for a loaded tested run. It needs
  compare's --max-load and --max-gpu-busy too: DOOM Ants' machine is
  nearly always past the defaults. FLED-0168 gives the warning first.
  **Layman:** Lets an automatic search for a slow change skip test runs that other programs disturbed.
  Kind: enhancement.
  Source: vestige and doom-ants, 2026-12-24.
  Priority: 4 — Vestige and DOOM Ants would welcome it; neither waits on it.

- 🚧 [FLED-0171] **floor passes a run missing a generated frame after its last application frame.**
  With frames 0 to 400, 400 generated and 399 absent, the last
  application frame loses its frame/wall and, as the last, is let off.
  § 4.7 calls a hole in the numbers inconclusive; § 4.20 gives the
  generated frames no say. Recommended: § 4.7 wins, exit 2. To ask the
  three engines with the next batch of questions.
  Built on review-fixes, exit 2, agreed by all three engines 2026-12-24.
  Done once pushed.
  **Layman:** A recording with a gap at its very end should be reported as unsure, not as a pass.
  Kind: fix.
  Source: review-code-2026-12-24.
  Priority: 3 — A rare false pass, and the run already warns frame_missing.

- 📋 [FLED-0172] **Read the whole codebase for how easily a stranger could change it.**
  review-readability, not started. It uses much of the weekly allowance.
  Recommended: yes, once this week's fixes are pushed.
  Waiting-on: user (run the readability review, or leave it?,
  2026-12-24).
  **Layman:** A check of how easy the code is to follow and change, once you say so.
  Kind: investigate.
  Source: claude-config, 2026-12-24.
  Priority: 4 — It finds no wrong verdict; the bug and test reviews are done.

## After 1.0 — plugins and more

After frameledger does what Vestige, UT Ants and DOOM Ants need (the owner, 2026-10-24: build it for our own requirements first).

- 💭 [FLED-0049] **Plugins for importers and report sections.**
  Let an engine add its own importer or report section without
  changing frameledger. Decided after 1.0, from what users ask for.
  **Layman:** Others can add their own features without changing frameledger itself.
  Kind: feature.
  Source: engine-answers-2026-11-10.

- 💭 [FLED-0050] **Writers for more languages.**
  Rust, C# and others, each built from the spec and proved with the
  writer kit. Decided after 1.0, from who asks.
  2026-12-07: docs/research/engine-integration.md names Unity (C#) and
  Godot (GDScript) as the likely first users, if one asks (DOOM Ants).
  **Layman:** Ready-made writers for games built in other programming languages.
  Kind: feature.
  Source: engine-answers-2026-11-10.

- 💭 [FLED-0051] **Trends across many commits.**
  Show how a measure moved across a range of commits, from runs the
  engine keeps. The analyser stays stateless.
  2026-12-23, competitor research: Apache Otava finds lasting shifts in a
  noisy history (https://github.com/apache/otava). The same idea here would
  name the commit where a measure moved and stayed, not only draw the line.
  **Layman:** See how a game's speed changed over many versions.
  Kind: feature.
  Source: engine-answers-2026-11-10.

- 💭 [FLED-0027] **compare can judge an ext row's frame-to-frame jump at p99.**
  DOOM Ants logs ext.doom/view_lag per frame (camera time minus
  clock, in tics). It needs the p99 of its frame-to-frame change, not
  its median, so it wrote a private script. compare judges no ext rows
  (spec § 4.10). Considered until a second engine asks or DOOM Ants
  says it blocks real work.
  2026-11-10: moved after 1.0. DOOM Ants says it does not block it; UT
  Ants writes no ext rows; still considered.
  **Layman:** Let the comparison check how much an engine's own measurement jumps between frames, not only its typical value.
  Kind: feature.
  Source: doom-ants-feedback-2026-11-09.

- 💭 [FLED-0062] **compare shows a rank-based effect size beside its verdict.**
  A rank-based effect size such as Cliff's delta, which Mozilla's
  PerfCompare shows:
  https://firefox-source-docs.mozilla.org/testing/perfdocs/perfcompare.html
  Shown only, never deciding: at three runs a side, the smallest
  two-sided Mann-Whitney p is 0.1. The spread-and-floor rule (§ 4.10)
  stays the verdict.
  2026-11-10, engines: later from all three, after 1.0 as planned.
  **Layman:** Adds a figure for how strongly the new build differs, alongside the existing verdict.
  Kind: feature.
  Source: competitor-research-2026-11-10.

- ✅ [FLED-0057] **Time-weighted figures: the share of time spent in slow frames.**
  The share of the run's time spent in frames over budget, and a
  percentile weighted by time rather than by frame count. A count-based
  p99 understates long frames, since a slow frame fills more of the
  player's time. Seen in CapFrameX's metrics:
  https://www.capframex.com/blog/post/Explanation%20of%20different%20performance%20metrics
  Sits beside floor and budget. Needs the engines' agreement.
  2026-11-10, engines: later from all three.
  2026-11-17: moved from 0.5.0, which shipped without it, to After 1.0;
  no engine needs it now (owner).
  2026-12-23, competitor research: GameBench shows one plain figure of this
  kind, the share of the session within 20 percent of the median FPS
  (https://docs.gamebench.net/docs/web-dashboard/session-detail/summary/).
  2026-12-23: planned; DOOM Ants would use it for DOOM-0359's uneven
  pacing. Vestige and UT Ants did not ask for it.
  2026-12-23, scope cut: floor --fps N gives the share of the run's time
  spent in frames over budget; it decides no verdict. All three want it.
  The time-weighted 99th percentile is left out: only Vestige would read
  it, and UT Ants fears a second p99 beside the first would mislead.
  2026-12-23: built, to FLED-0001 § 4.7 (INV-182): time_over_budget_pct
  in floor's result, and the share in its Frames: sentence. "Over
  budget" is --budget-ms, which is 1000/N by default. review-code gave
  four low findings, all fixed.
  **Layman:** Measures how much of the playing time felt slow, which counts long stutters fairly.
  Kind: feature.
  Source: competitor-research-2026-11-10.

- 💭 [FLED-0066] **On Windows, alternate ends processes a command left detached.**
  FLED-0063's taskkill /T finds only processes whose parent still
  runs, so cmd's `start`, or a launcher that spawns and exits, leaves
  processes behind (§ 4.15 says so). UT Ants' review of 299499a: a
  Job Object with JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE catches every
  descendant that does not break away, and would also let Windows check
  for leftovers after a command exits, as Linux does. Not needed by any
  engine yet; considered until one is.
  2026-11-17: moved from 0.5.0, which shipped without it, to After 1.0;
  no engine needs it now (owner).
  **Layman:** On Windows, stopping a test run also stops programs the game's script started and walked away from.
  Kind: feature.
  Source: engine-review-2026-11-11.

- 💭 [FLED-0079] **The picture report can draw frame/gpu_span over frame/wall.**
  An option on FLED-0039's page to draw gpu_span as a second line
  beside wall. UT Ants' frame work is GPU-bound at a 60 fps target, so
  it would earn its place; FLED-0039 draws wall alone to stay legible.
  UT Ants, 2026-11-17: file it, don't build it now. Builds on FLED-0039.
  **Layman:** On the graph page, also draw how long the graphics card took each frame, for games limited by the graphics card.
  Kind: feature.
  Source: ut-ants-answer-2026-11-17.

- 💭 [FLED-0061] **The picture report can show two sets' frame-time curves.**
  Percentile curves of old and new runs on one graph. Shows whether a
  regression is a shifted median or a fatter tail. Log viewers for
  MangoHud and Tracy's comparison mode do this. S26 covers one run
  only, so the engines must agree to widen S26 first; otherwise after
  1.0. Builds on FLED-0039.
  2026-11-10, engines: later from all three.
  **Layman:** A picture of old against new frame times, showing whether a build got slower overall or only in its worst moments.
  Kind: feature.
  Source: competitor-research-2026-11-10.

- ✅ [FLED-0074] **Read a gzip-compressed run file.**
  Vestige, 2026-11-13: `check run.csv.gz` reads the gzip bytes as a run
  with no close line ("unfinished") rather than refusing it as not a run
  file. Five of its runs are 29 MB, 2.2 MB gzipped, so a baseline's runs
  are too big to commit. Two parts: say plainly that a .gz is not a run
  file, and perhaps read one. Low priority by Vestige's word. Not
  checked here: the message `check` gives.
  2026-11-21, engines: moved after 1.0, all three. Vestige: add a plain
  refusal only if the header check does not already say a .gz is not a
  run file.
  2026-12-07: planned for the plain refusal only, Vestige's condition
  being met: `check` on a gzipped run reports "the line is not UTF-8
  text" and "the engine crashed or was killed", never that the file is
  gzip. Reading a .gz stays after 1.0.
  2026-12-07: built in e24fc49: check gives a gzip file one breach,
  "the file is gzip-compressed, not a run file: decompress it first",
  and nothing else. Sent to the engines and ExperiRays for review.
  2026-12-07, reviews of e24fc49: approved by Vestige, UT Ants and
  DOOM Ants; keep rule header; add no other format until a writer
  makes one. The message names gunzip, or 7-Zip on Windows (DOOM
  Ants, Vestige; UT Ants asked for Windows). ExperiRays: check --expect
  still gave exit 3 on a gzip file, now fixed; § 4.1 names the rule
  and says only gzip is recognised. e24fc49's message overstates the
  old output: the "not UTF-8" breach came only on lines that failed to
  decode. Folded; shipped.
  **Layman:** Keep run files compressed, so a set of reference runs is small enough to store beside the code.
  Kind: feature.
  Source: vestige-2026-11-13.

- ✅ [FLED-0054] **A noisy compare says how many more runs would settle it.**
  On exit 2 for a noisy `frame/wall`, estimate the runs a side that
  would settle it; the run helper could keep alternating up to a cap.
  Chromium's bisect returned "need more data" and grew its sample:
  https://codereview.chromium.org/1702013004
  Needs FLED-0029, the engines' agreement and a spec amendment.
  2026-11-10, engines: yes (DOOM Ants), later (UT Ants, Vestige).
  2026-11-17: moved from 0.5.0, which shipped without it, to 0.7.0 as an
  idea; the owner chose it because one engine said yes. Put to the three
  engines: plan it or not.
  2026-11-17, DOOM Ants: still yes; it would use it in 0.7.0, nothing
  blocks on it. UT Ants: keep it an idea, still later. Vestige's answer
  owed.
  2026-11-17, Vestige: keep as idea; it would use it, but no gate
  depends on it. Outcome: stays an idea (two of three).
  2026-12-23: planned. All three engines now say yes: their runs share a
  busy machine or drift. compare already gives each measure's spread and
  smallest change (FLED-0149), which an estimate can start from.
  2026-12-23, design settled with all three engines. The premise was
  false: a compare calls a change above the runs' range, and a range
  only widens with more runs, so more runs make noisy likelier (a real 3
  sd slowdown is called 74% of the time at 3 runs a set, 1% at 30). (1)
  The advice to re-run with more runs is corrected. (2) --settle, off by
  default, looks again at each noisy measure by ranks, tightened by how
  many are noisy, and only there estimates the runs a side. The text
  says to pick the number first and take fresh sets, since adding runs
  until it settles raises false calls (1.5% for 5, 8, 12). The run
  helper does not keep adding runs, for the same reason.
  2026-12-23: built, to FLED-0001 § 4.26 (INV-176 to INV-179).
  review-code gave 15 findings, all fixed: above all, a change outside
  its own range, as when runs fall into two groups, stays noisy, where
  it could have been called unchanged; and the text says fresh sets of
  the runs named may settle it, since near the floor they often do not.
  **Layman:** Instead of just 'can't tell', frameledger suggests how many more test runs to do.
  Kind: feature.
  Source: competitor-research-2026-11-10.

- ✅ [FLED-0058] **report counts hitches against the local median.**
  Count frames longer than k times the rolling median of nearby frames,
  per segment kind. One number for judder that pacing (S14) and the
  worst-10 list do not give. A common practice; no authoritative
  source for the multiplier was found, so k is the engines' call.
  2026-11-10, engines: yes (Vestige, for 3D_E-0795's frame-time gate),
  later (DOOM Ants, UT Ants).
  2026-11-17: moved from 0.5.0, which shipped without it, to 0.7.0 as an
  idea; the owner chose it because one engine said yes. Put to the three
  engines: plan it or not.
  2026-11-17, DOOM Ants: plan it for Vestige; it would use it for
  DOOM-0359, no date pressure; k as Vestige's gate sets it. UT Ants:
  plan it for 0.7.0 if Vestige's gate still needs it, with k set per
  call, not fixed; it will review the spec amendment. Vestige's answer
  owed.
  2026-11-17, Vestige: keep as idea. 3D_E-0795's gate shipped on floor's
  absolute limit (floor --fps 60), so it no longer needs a relative
  count; wanted later for stutter below 16.667 ms at higher refresh
  rates. Outcome: stays an idea, since the other two answers were
  conditional on Vestige's gate. When planned: k set per call (UT Ants).
  2026-12-15: planned. DOOM Ants now yes for DOOM-0359; Vestige yes as a
  report and compare figure, never in floor's verdict unless named; UT
  Ants' answer stands, k set per call. Order: after FLED-0056 and
  FLED-0132's design. Release not chosen.
  2026-12-23, competitor research: a published multiplier now exists.
  GameBench counts a jank when a frame is over twice the mean of the three
  before it and over about 83 ms; a big jank, over about 125 ms
  (https://docs.gamebench.net/docs/studio-pro-desktop/fps-janks/). Its
  fixed limits suit 24 FPS video, not a 60 fps game; explain already uses
  1.5 times the local median (FLED-0134).
  Built 2026-12-23: report counts hitches per segment kind, 1.5 times
  the neighbours' median as explain does, with --hitch-over and, for
  short frames, --hitch-min-ms (DOOM Ants); it names the worst (Vestige).
  Not in compare: all three engines agreed.
  **Layman:** Counts sudden stutters: frames much slower than the frames around them.
  Kind: feature.
  Source: competitor-research-2026-11-10.

- ✅ [FLED-0110] **How frameledger would work with Unreal Engine, and what it adds there.**
  The owner's question: how would frameledger integrate with Unreal
  Engine, and does it offer anything Unreal Engine does not already
  provide? To answer: what Unreal's own profiling and CSV tools record
  and compare, where the writer header or an importer would sit, and
  which frameledger checks (compare's noise rules, budgets, bisect,
  alternate) have no Unreal equivalent. Unverified until researched.
  2026-12-07: planned. Research only; nothing blocks it (the owner
  asked, 2026-11-25).
  2026-12-07: researched with FLED-0110 to FLED-0112 in one note,
  docs/research/engine-integration.md. Sent to the engines and
  ExperiRays for review.
  2026-12-07: reviewed by Vestige, UT Ants, DOOM Ants and ExperiRays;
  folded. The short answer is scoped to engines with their own profiler,
  and names Unity's Performance Benchmark Reporter and PerfReportTool as
  the nearest verdicts. None of the connections is filed as an idea: two
  of three engines said wait until someone using that engine asks.
  **Layman:** Find out whether Unreal Engine users would gain anything from frameledger, and how they would connect the two.
  Kind: research.
  Source: user-request-2026-11-25.

- ✅ [FLED-0111] **How frameledger would work with Unity, and what it adds there.**
  The owner's question: how would frameledger integrate with Unity,
  and does it offer anything Unity does not already provide? To
  answer: what Unity's Profiler and its performance-testing tools
  record and compare, how a C# project would write a run file (the
  writer is C; FLED-0050 covers other languages), and which
  frameledger checks have no Unity equivalent. Unverified until
  researched.
  2026-12-07: planned. Research only; nothing blocks it (the owner
  asked, 2026-11-25).
  2026-12-07: researched with FLED-0110 to FLED-0112 in one note,
  docs/research/engine-integration.md. Sent to the engines and
  ExperiRays for review.
  2026-12-07: reviewed by Vestige, UT Ants, DOOM Ants and ExperiRays;
  folded. The short answer is scoped to engines with their own profiler,
  and names Unity's Performance Benchmark Reporter and PerfReportTool as
  the nearest verdicts. None of the connections is filed as an idea: two
  of three engines said wait until someone using that engine asks.
  **Layman:** Find out whether Unity users would gain anything from frameledger, and how they would connect the two.
  Kind: research.
  Source: user-request-2026-11-25.

- ✅ [FLED-0112] **How frameledger would work with other engines.**
  The owner's question: how would frameledger integrate with other
  engines? To answer: which engines matter (for example Godot, and
  in-house engines like the three it serves now), whether each can
  call the C writer, use an importer (as PresentMon's, FLED-0049's
  plugins) or needs a writer in its own language (FLED-0050), and
  what each already has for frame-time comparison.
  2026-12-07: planned. Research only; nothing blocks it (the owner
  asked, 2026-11-25).
  2026-12-07: researched with FLED-0110 to FLED-0112 in one note,
  docs/research/engine-integration.md. Sent to the engines and
  ExperiRays for review.
  2026-12-07: reviewed by Vestige, UT Ants, DOOM Ants and ExperiRays;
  folded. The short answer is scoped to engines with their own profiler,
  and names Unity's Performance Benchmark Reporter and PerfReportTool as
  the nearest verdicts. None of the connections is filed as an idea: two
  of three engines said wait until someone using that engine asks.
  **Layman:** Find out which other game engines frameledger could serve, and what each would need to connect.
  Kind: research.
  Source: user-request-2026-11-25.

- 💭 [FLED-0129] **A real outside engine's run, analysed.**
  Moved from FLED-0015 by the three engines (2026-12-10): S7 is met by
  a writer from the spec alone, and 1.0 does not wait for an outside
  engine. Done when an engine outside Vestige, UT Ants and DOOM Ants
  writes a run and frameledger analyses it.
  **Layman:** See frameledger used by a game made by someone other than its three first users.
  Kind: feature.
  Source: engine-answers-2026-12-10.

- ✅ [FLED-0131] **An engine names which extra keys make two ledgers comparable.**
  frameledger reads a header's extra only as an object, so compare sets two ledgers side by side whatever their extra says. ExperiRays' first case: EXRAY-0010 § 4.5's extra.timing is raised whenever a change moves wall, cpu_span or gpu_span for the same work, and its rows must not be compared across two timings. Asked by ExperiRays (2026-12-14), for Vestige, UT Ants and DOOM Ants to decide whether frameledger should check this and how an engine names such keys.
  2026-12-23: planned. All three engines say yes, for quality settings
  and the render view. render_scale already blocks a compare (§ 4.2).
  2026-12-23, DOOM Ants: no longer needed for it, since render_scale, tier
  and ray_tracing already block a compare (§ 4.2). ExperiRays'
  extra.timing case stands.
  2026-12-23, agreed by the three engines and ExperiRays: an optional
  header field must_match lists extra keys, as ["extra.timing"]. Every
  key any run names must match in every run, absent matching only
  absent, or the compare refuses, printing the values; --override
  extra.timing=REASON allows it. No schema change. ExperiRays will write
  it once the reader accepts it.
  2026-12-23: built, to FLED-0001 § 4.2 (INV-180 and INV-181). A
  header's must_match names extra keys; a key any compared run names is
  held in every run, across all the steps or variants of a command.
  Schema stays 1, and include/frameledger.h needs no change, since the
  caller writes the header's JSON. A cold reader's four findings were
  fixed: 1 matched "1"; a number past a double, or deep nesting, ended
  in a traceback; steps and variants missed a key only a later file
  named; --override's help did not say extra.KEY.
  **Layman:** An engine can tell frameledger when two runs were timed differently, so it never compares them by mistake.
  Kind: feature.
  Source: experirays-2026-12-14.

- ✅ [FLED-0132] **A writer can record when each frame reached the screen.**
  An optional frame row, frame/shown_interval: the ms between the
  previous shown frame reaching the screen and this one reaching it,
  as the writer's API reports it. Under pacing, frame/wall (the CPU
  loop) hides the 2-3-2 refresh stutter the player sees. DOOM Ants
  needs it for DOOM-0359; it writes the row now as an unknown frame
  name, with the unknown_frame_name warning.
  Design agreed 2026-12-15 by DOOM Ants, Vestige and UT Ants:
  - A header field names the source and clock (present_wait,
    present_timing, glx_oml, presentmon or none); compare refuses or
    warns when two files' sources differ. The spec names the clock and
    says present_wait wakes the CPU later than scanout.
  - No row on the first frame shown; event/not_shown marks a frame
    never shown, only where the source can see that (FIFO, not
    MAILBOX). Once the header names a source, every frame but the
    first shown has one or the other (a § 4.4 rule check enforces). With no source, report
    says "no shown data", never "all dropped".
  - A trust warning when the shown intervals and frame/wall disagree
    over the same frames, beyond a frame or two of queue depth.
  - report shows its lows and pacing beside wall's; floor and compare
    use it only when it is named.
  - § 4.4 says in one sentence how it differs from frame/present_wait,
    the CPU time blocked handing a frame over.
  Writers: DOOM Ants now (VK_KHR_present_wait, RADV); Vestige after its
  Vulkan backend; UT Ants not soon. A § 4.4 and FLED-0040 amendment,
  reviewed by the three engines. Order: after FLED-0056, before
  FLED-0058. Release not chosen.
  Spec: docs/specs/FLED-0001-run-file-format.md § 4.2 shown_clock, § 4.4
  shown frames, § 4.7 floor --measure, § 4.8 shown_pacing and
  shown_lows, § 4.9 shown_wall_mismatch, § 4.10, INV-140 to INV-144;
  docs/specs/FLED-0040-format-stability-promise.md § 4.8 (amend-0132).
  Shipped 2026-12-15: built in 4b415fa; reviews by DOOM Ants, Vestige,
  UT Ants and ExperiRays' cold reads folded in 9b09777 and b0e0b8d; all
  four cleared b0e0b8d.
  **Layman:** Records the stutter the player actually sees on screen, which the game's own loop time can hide.
  Kind: feature.
  Source: doom-ants-2026-12-15.

- ✅ [FLED-0133] **Other programs' GPU time during a run, in the header, warned on.**
  Vestige, 2026-12-15: the header's gpu_busy_pct counts the run's own
  GPU use, so another program's GPU work mid-run is invisible; it
  spoiled DOOM-0359's timing and Vestige's before. The kit or writer
  samples other processes' GPU engine time (drm-engine-gfx deltas over
  /proc/*/fdinfo, every pid but the run's; works on amdgpu) and writes
  it to the header, e.g. other_gpu_ms {total, peak_per_s} and the top
  process names. floor and compare then warn or refuse, as they do
  for load. Needs a spec: a new header field and a new warning.
  Rank 2026-12-15: 3rd, before FLED-0135, which shares its sampler. DOOM
  Ants: sample through the run (fdinfo deltas per second, say), not only
  at start and end, since contention comes in bursts; record the busiest
  other process's name.
  2026-12-17: the spec already had gpu_busy_pct.peak (other programs
  only), so the gap was a sampler. Built as include/frameledger_gpu.h,
  an optional Linux helper (device busy percent less the run's own
  share; the busiest other process), plus the optional header field
  gpu_busiest_other, which compare names. Spec: FLED-0001 § 4.2, §
  4.6.1, § 4.10, INV-150 to INV-153. Design agreed by Vestige, UT Ants
  and DOOM Ants; DOOM asked for the costly read to be split off
  (fled_gpu_close). One cold lane on the spec, one on the code, both
  folded.
  Shipped 2026-12-17 at 4d6fce2: Vestige, UT Ants and DOOM Ants found
  nothing it breaks. UT Ants' note (a DRM client opened mid-run counts
  as another program's) added to § 4.6.1 with the flip.
  **Layman:** A timing spoiled by another program using the graphics card says so, instead of looking like a slowdown.
  Kind: feature.
  Source: vestige-2026-12-15.

- ✅ [FLED-0134] **Explain a slow frame: the rows that grew most, and its events.**
  Vestige, 2026-12-15: finding why a frame was slow took gdb and
  strace. For each slow frame, the rows that grew most against the
  median of nearby frames ("gpu/shadows +6.1 ms, cpu/upload +2.0 ms")
  and any event rows on it. With it, a documented event-name
  convention for hitch causes (shader built, buffer reallocated,
  texture uploaded, asset loaded), so engines name them the same.
  Rank 2026-12-15: 5th.
  2026-12-17: built as the explain command (FLED-0001 § 4.23, INV-158 to
  INV-162; its schema per FLED-0041). Design agreed by Vestige and DOOM
  Ants: 1.5 times the median of up to 60 neighbours, the top 10, rows
  grown from 0.100 ms with an "of which" child, events on the frame and
  the one before, and recommended event names in § 4.4. UT Ants asked by
  inbox. review-code on the built code, folded.
  2026-12-22: all three engines clear on the built command; Vestige and
  DOOM Ants ran it on real runs. UT Ants' note folded: with no depth-0
  row grown, the text says the rows do not show where the time went.
  Follow-ups: FLED-0142, FLED-0143, FLED-0144.
  **Layman:** Each slow frame names what took longer than usual, such as shadows or an upload, so finding the cause needs no debugger.
  Kind: feature.
  Source: vestige-2026-12-15.

- ✅ [FLED-0135] **A quiet-card gate before a timed run.**
  Vestige, 2026-12-15: today Vestige reads
  /sys/class/drm/card1/device/gpu_busy_percent once a second for 15 s
  by hand. `frameledger quiet [--seconds 15] [--max-gpu-busy N]` exits
  0 only when the card is quiet, and otherwise names the processes
  using the GPU (the same fdinfo sampling as the other-GPU-time item).
  Rank 2026-12-15: 4th, after FLED-0133 (DOOM Ants, Vestige). UT Ants
  needs it least: quiet-machine and the gpu-timed lock already gate its
  runs.
  2026-12-17: built as the quiet command (FLED-0001 § 4.22, INV-154 to
  INV-157; its schema per FLED-0041). Design agreed by Vestige, UT Ants
  and DOOM Ants: 15 s and 10 % by default, --wait-s, every device by
  drm-pdev or --device, each window's percent in --json, processes named
  on a near miss (DOOM Ants). One cold lane on the built change, folded.
  Shipped 2026-12-17 at 4110e5d: Vestige, UT Ants and DOOM Ants found
  nothing it breaks. UT Ants and Vestige asked that a suspended card's
  busy file not be read, since the read can wake it; done with the flip.
  **Layman:** One command waits until the graphics card is idle before a timing run, and names any program keeping it busy.
  Kind: feature.
  Source: vestige-2026-12-15.

- ✅ [FLED-0136] **floor judged per segment kind.**
  Vestige, 2026-12-15: a flythrough has segments, and one heavy room
  can fail while the run's other windows hide it. floor already takes
  --kind and --segment to judge one; this item is one verdict per kind
  in a single call. Check first whether --kind per call already
  answers it.
  Rank 2026-12-15: last and low (Vestige): floor --kind already judges
  one kind per call, so it can be scripted today. Fold into FLED-0134 if
  that report goes per segment.
  2026-12-22: planned; the user named it next. First step is the check
  above: does floor --kind per call already answer it.
  2026-12-22, checked: floor has no --kind and no --segment, so the two
  notes above saying it does are wrong. Asked Vestige what is still
  needed.
  2026-12-22, design agreed by Vestige: each window names the segments
  it covers, in the text on failing windows only, in JSON on all. No new
  flag and no verdict per segment: any failing window already fails the
  run, and the single-frame check catches a room shorter than a window.
  Vestige would use it once its flythrough logs write segments.
  Shipped 2026-12-22: windows gain segments; no verdict changes. FLED-0001
  § 4.7 (docs/specs/FLED-0001-run-file-format.md), INV-163.
  **Layman:** One heavy room failing its frame rate is caught, even when the rest of the run hides it.
  Kind: feature.
  Source: vestige-2026-12-15.

- ✅ [FLED-0137] **Non-frame workloads: one row per run of a phase, compared.**
  UT Ants, 2026-12-15: a bake A/B (old/new/old/new, best of N per
  phase: name, shadow-mask...) is timed and tabled by hand. Encode
  it as segment kind = phase, one frame per run of it, frame/wall =
  the phase's time; compare judges each phase's median and alternate
  runs the builds in turn. First prove the encoding with a real file;
  then add what is missing: a min (best of N) statistic, and docs.
  Rank 2026-12-15 (all three engines): 1st. UT Ants would use it now for
  bake A/B; best of N is the figure they compare on.
  2026-12-15: encoding proved with real files (works; a noisy phase
  passed, no best of N). Plan agreed by Vestige, UT Ants and DOOM Ants,
  ExperiRays' cold read folded: :min for --measure and bisect
  --statistic min, each run's median beside its min,
  min_far_below_median; step 3 judges every kind when none has 100
  frames, and frame/wall's min when only it is kept; budget files keep
  median and p99. Two breaking changes, agreed by each engine 2026-12-15
  to ship in 1.0.0 (support-policy.md): statistic gains min (Vestige
  yes, UT Ants yes, DOOM Ants yes), and an all-short compare goes
  inconclusive on noise (Vestige yes, UT Ants yes, DOOM Ants yes).
  Built; out for review.
  2026-12-15: built in 3fb1afa; the code reviews of Vestige, UT Ants,
  DOOM Ants and ExperiRays' cold read folded in fc57472, and all four
  said no objection. Ships in 1.0.0 with its two agreed breaks.
  **Layman:** Timings that are not frames, such as how long a map bake takes, can be compared between two builds.
  Kind: feature.
  Source: ut-ants-2026-12-15.

- ✅ [FLED-0138] **A worked "A/B a change" example in the guide.**
  UT Ants, 2026-12-15: the workflow they repeat most. Two builds,
  alternated with `alternate`, ending in compare's verdict, written as
  a worked example in docs/guide.md.
  Rank 2026-12-15: 2nd (Vestige, UT Ants; DOOM Ants 3rd).
  Shipped 2026-12-17: guide section "An A/B, worked through"
  (ab_engine.c built twice, alternate --warmup 1, reading the verdict
  and exit code), run by tests/test_guide.py. Folded: one cold review
  lane; Vestige, UT Ants and DOOM Ants notes (quiet machine, same work
  per frame, one A/B per scene).
  **Layman:** The guide walks through testing one change: two builds, run in turn, ending in compare's verdict.
  Kind: doc.
  Source: ut-ants-2026-12-15.

- ✅ [FLED-0142] **explain leaves out or marks warm-up frames.**
  Vestige, 2026-12-22, on real runs: 3 of 3 slow frames in one run were
  frames 0 to 2, start-up, which crowd mid-run hitches out of --top.
  Mark the frames inside a warm-up, or take --warmup-s as floor does.
  Shipped 2026-12-23: explain takes --warmup-s, 2 by default, as Vestige, UT Ants and
  DOOM Ants agreed. FLED-0001 § 4.23, INV-165.
  **Layman:** Slow frames while a game is still starting no longer hide the stutters that happen during play.
  Kind: enhancement.
  Source: vestige-2026-12-22.

- ✅ [FLED-0143] **explain names the frame before's GPU work when fence_wait grew.**
  DOOM Ants, 2026-12-22: with frames_in_flight 2 a fence_wait pays for
  the GPU work of the frame before, but explain names only the slow
  frame's own GPU rows. In its d0642/b6/time/start-base-3.csv, frame
  854's fence_wait of 81.317 ms matches frame 853's gpu_span of 81.648;
  854's own is 46.200. Name the frame before's grown gpu rows, or its
  gpu_span.
  Shipped 2026-12-23: gpu_before. UT Ants waits for the second frame before, not the
  first, so it looks as far back as frames_in_flight; Vestige asked for present_wait
  too. FLED-0001 § 4.23, INV-166.
  **Layman:** When a frame was slow because it waited for the previous one, the report says which earlier work it waited for.
  Kind: enhancement.
  Source: doom-ants-2026-12-22.

- ✅ [FLED-0144] **explain says how much of a slow frame no row accounts for.**
  DOOM Ants, 2026-12-22, widening UT Ants' note: an ExperiRays frame is
  115 ms over and its rows name about 9 ms; the rest lies outside
  cpu_span and nothing says so. FLED-0134 says it only when no depth-0
  row grew. Settle first what counts as accounted for: cpu and gpu rows
  overlap in time, so their growths cannot simply be summed.
  Shipped 2026-12-23: outside_ms, the excess outside cpu_span and the waits. GPU growth
  is not taken off (DOOM Ants). FLED-0001 § 4.23, INV-167.
  **Layman:** The report says when most of a slow frame is time the game did not measure, so nobody blames the wrong part.
  Kind: enhancement.
  Source: doom-ants-2026-12-22.

- ✅ [FLED-0145] **The report page's graph is unreadable when the browser forces dark mode.**
  Found 2026-12-22 taking v0.9.0's page with Chrome's forced dark mode
  (WebContentsForceDark): the page turns dark, but the graph's axis
  labels, segment names and line stay dark on dark. Give the page its own
  dark colours, or opt out with color-scheme.
  Shipped 2026-12-22: the page has its own dark colours on screen, and
  opts out of a browser's own darkening. FLED-0001 § 4.21
  (docs/specs/FLED-0001-run-file-format.md), INV-164. Seen in Chrome,
  forced dark and not, and in Firefox set to dark.
  **Layman:** People who make every web page dark can still read the graph and its labels.
  Kind: fix.
  Source: frameledger-2026-12-22.

- ✅ [FLED-0146] **The report page's graph is cut off when printed.**
  Found 2026-12-22 printing the page from Chrome for FLED-0145: the graph
  is 75rem wide in a box that scrolls sideways, so A4 paper holds only its
  left part and shows a scroll bar. Fit it to the paper under
  @media print.
  Shipped 2026-12-23: the page prints landscape, with the graph shrunk to
  the paper's width. FLED-0001 § 4.21
  (docs/specs/FLED-0001-run-file-format.md), INV-130. Seen printed from
  Chrome and Firefox. A table wider than the paper is still cut off.
  **Layman:** Printing a report shows the whole graph, not just its left side.
  Kind: fix.
  Source: frameledger-2026-12-22.

- ✅ [FLED-0147] **A name holding control characters can widen a text table past 100 columns.**
  Found 2026-12-22 by the review of FLED-0136: the text cuts a cell to its
  width, then writes each control character as an escape such as \x01,
  which is longer. floor's windows table is fixed (FLED-0136); the other
  cells cut by render._fitter are not. FLED-0001 § 4.8 allows 100.
  Shipped 2026-12-23: a cell is cut as shown, escapes counted. FLED-0001
  § 4.8 (docs/specs/FLED-0001-run-file-format.md), INV-110.
  **Layman:** Reports with odd characters in a name still fit the screen.
  Kind: fix.
  Source: frameledger-2026-12-22.

- ✅ [FLED-0148] **explain says what the slow frames have in common.**
  explain names what grew on each slow frame, one frame at a time.
  Add a closing count over every slow frame judged, not only the ten
  shown: "gpu/shadows grew most on 31 of 40; event/asset_load was on 12".
  One pass behind most hitches is then seen without reading each line.
  Builds on FLED-0134.
  2026-12-23, the engines, next after FLED-0149: time no row explains gets
  a line of its own (Vestige); say when nothing dominates, since another
  program on the GPU makes every GPU pass grow (DOOM Ants); count per scene
  as well as overall (UT Ants).
  2026-12-23: a frame held by a wait is counted by the GPU work before it
  too, since on DOOM Ants' runs most slow frames wait. FLED-0001 § 4.23,
  INV-169.
  **Layman:** Instead of reading ten slow frames one by one, you are told which part of the game causes most of the stutters.
  Kind: feature.
  Source: claude-suggestion-2026-12-23.

- ✅ [FLED-0149] **compare says the smallest change it could have seen.**
  A pass means "no change larger than the runs' own scatter", but the
  result does not give that size. Print it per measure, worked out by
  § 4.10's own rule: "a slowdown under 0.4 ms would not show in these
  runs". It never decides a verdict. FLED-0054 is the other half: how many
  more runs a noisy compare needs.
  2026-12-23: chosen first by UT Ants and DOOM Ants. It is the floor on an
  unchanged measure and the spread on a noisy one, so the text shows the
  spread beside it. FLED-0001 § 4.10, INV-168.
  **Layman:** When a comparison says nothing got slower, it also says how small a slowdown it could have missed.
  Kind: feature.
  Source: claude-suggestion-2026-12-23.

- 📋 [FLED-0150] **Warn when a memory measure climbs through the whole run.**
  A leak shows as a mem row that keeps rising, which a median hides.
  report or check --strict could compare the row's level across the run's
  stretches and warn when each is above the last by more than --min-mb.
  Loading and streaming also raise memory, so the rule and its limits need
  the engines' real runs before it is planned.
  2026-12-23: planned; Vestige would use it on long runs. UT Ants and DOOM
  Ants did not ask for it. Its limits are to be tried on a long real run
  before the rule is fixed.
  2026-12-23: waits on a real long run. UT Ants and DOOM Ants write no
  mem rows. Vestige will make a healthy one of 10 minutes walking one
  route several times, when the machine is free. Its advice: compare
  memory lap against lap, leave out the first quarter or honour
  --warmup-s, and say 'kept climbing', never 'leak'.
  **Layman:** Spots a possible memory leak: memory use that keeps growing while the game runs.
  Kind: feature.
  Source: claude-suggestion-2026-12-23.

- 💭 [FLED-0151] **Warn when a run gets slower from its start to its end.**
  A machine that heats up slows through a run, and one median hides it.
  Compare the first and last stretches of the same segment, where the
  workload repeats, and warn above the usual floors. The header's throttled
  and temperature fields say it only where an engine writes them. Not
  judged where no segment is seen twice: a changing scene is not a drift.
  2026-12-23, UT Ants: third choice, since its frame times drift between
  runs. Vestige names no segments yet, so it would hear nothing.
  2026-12-23: planned, second in order (all three engines).
  2026-12-23: back to an idea, agreed by the three engines. None of them
  shows a segment twice in one timed run, so it would warn for nobody.
  Pick it up when a real run repeats one: Vestige plans to end its
  flythrough on its first view (3D_E-1428).
  Agreed for then: report only, first against last stretch of a segment,
  100 frames or more each, slower by over 5% and over 0.050 ms. Over
  DOOM Ants' 60 runs, first quarter against last, 5% gave no false
  warning and 3% gave one; nobody has a throttled run to try it on. Say
  "later frames were slower", never heat (UT Ants); say whether GPU time
  slowed too, and with three stretches or more whether it was steady or
  only the last (UT Ants); --help points at --warmup-s, since loading in
  the first stretch hides a slowdown (Vestige). An opt-in flag for one
  still scene could compare quarters (DOOM Ants).
  **Layman:** Notices when the computer slowed down during a test, for example from heat, so the result is not blamed on the game.
  Kind: feature.
  Source: claude-suggestion-2026-12-23.

- 💭 [FLED-0152] **Read a gzip-compressed run file directly.**
  FLED-0074 shipped the plain refusal only and left reading a .gz for
  after 1.0, with no open item to hold it. Vestige's runs were 29 MB, or
  2.2 MB gzipped, so a baseline's runs are too big to commit. The standard
  library reads gzip. A limit on the unpacked size is needed, since a small
  file can unpack to a huge one.
  2026-12-23: stays an idea. It could be built now, but Vestige, which
  asked for it, says it would not use it now, and neither would the others.
  **Layman:** Keep reference runs compressed beside the code and use them without unpacking them first.
  Kind: feature.
  Source: FLED-0074, tracked again 2026-12-23.

- ✅ [FLED-0153] **compare and report can judge only part of a run.**
  floor, budget and explain leave out a warm-up; compare and report take
  every frame. Let them leave out a warm-up or judge a range of time, the
  same range on every run, named in the result. Tracy's users asked for the same in
  its trace compare (https://github.com/wolfpld/tracy/issues/554).
  The default stays every frame, so no verdict changes unasked.
  2026-12-23, Vestige: second choice; its frame rate gate leaves out a 2 s
  warm-up and compare --baseline does not, so the two judge different
  frames of one file. UT Ants: close behind FLED-0151.
  2026-12-23: planned, first in order; the three engines agreed the design.
  --warmup-s S on compare, alternate, bisect and report, default 0. A free
  time range waits until someone needs one. DOOM Ants and Vestige: cut by
  seconds, a replay of fixed length compares different scenery where one
  build is faster, so the help and the guide say so.
  2026-12-23: built as FLED-0001 § 4.24, INV-170. A warm-up that leaves a
  run no frame is refused, exit 3, as a run of only generated frames is.
  **Layman:** Leave the loading screen or the first seconds out of a comparison without editing the files.
  Kind: feature.
  Source: competitor-research-2026-12-23.

- 💭 [FLED-0154] **Export one line per frame as CSV, for a spreadsheet.**
  A run file holds one line per measure; a spreadsheet wants one line per
  frame with a column per measure. Unity's Profile Analyzer exports such
  CSV files
  (https://docs.unity3d.com/Packages/com.unity.performance.profile-analyzer@1.4/manual/export-data.html).
  Leave out generated frames as every command does. Escape any cell a
  spreadsheet would run as a formula.
  **Layman:** Open a run in Excel or LibreOffice with one row per frame, to make your own charts.
  Kind: feature.
  Source: competitor-research-2026-12-23.

- 💭 [FLED-0155] **Export a run for the Perfetto trace viewer.**
  Perfetto opens Chrome JSON traces in a browser
  (https://perfetto.dev/docs/getting-started/other-formats). Write each
  measure as a counter over the run's timeline, with segments and events
  marked. Not as nested pass bars: a run file holds how long a pass took,
  never when it started, so bars would show an invented order.
  **Layman:** Look at a run on a zoomable timeline in a free viewer, with every measure drawn over time.
  Kind: feature.
  Source: competitor-research-2026-12-23.

- 💭 [FLED-0156] **Record power use, and report frames per watt.**
  NVIDIA FrameView logs performance per watt
  (https://www.nvidia.com/en-us/geforce/news/nvidia-frameview-power-and-performance-benchmarking-app-download/).
  An optional header field, or a per-frame row, for the graphics card's
  power, and one figure in report. It is a format change, so the engines
  decide whether they would write it.
  **Layman:** Shows how much electricity the game needs for its speed, which matters on laptops and handhelds.
  Kind: feature.
  Source: competitor-research-2026-12-23.

- 💭 [FLED-0157] **Record the delay from input to screen.**
  PresentMon measures it on Windows
  (https://github.com/GameTechDev/PresentMon/blob/main/README-ConsoleApplication.md).
  A frame can be fast and still feel late, most of all with generated
  frames. Name one optional frame measure for it in the format, imported
  from PresentMon where present, judged only when asked by --measure.
  FLED-0059 dropped the import's display columns, so ask the engines first.
  **Layman:** Measures how long a key press or click takes to show on screen, not only how smooth the picture is.
  Kind: feature.
  Source: competitor-research-2026-12-23.

- ✅ [FLED-0158] **Show how cost grows as one setting changes.**
  Runs taken at several values of one setting, such as light count or
  render scale, in one table and one line graph: each value's median, and
  the cost per step. hyperfine varies one parameter this way
  (https://github.com/sharkdp/hyperfine). compare --variant judges each
  value against a base but does not order them by number.
  2026-12-23, DOOM Ants: third choice, for render scale; runs with a dynamic
  scale should be refused or marked, since theirs moves mid-run.
  2026-12-23: planned, third in order (all three engines).
  2026-12-23, design agreed by the three engines:
  --varies NAME with --step VALUE, three or more, on compare and on
  alternate. alternate comes in the first version: every engine's machine
  is shared, so drift is the main risk; steps run forwards, then
  backwards. A NAME that is a header field is checked in every run, as a
  number, and may differ; any other NAME is a label. --override lets
  scene and inputs differ too, and the result names them (Vestige). Each
  step gives its change from the step before, the cost per 1 more, and
  its change from the first step. No fitted line. Never exit 1.
  --measure repeats, as now. Say when a run is held by vsync (UT Ants).
  --help says render scale costs by its square (UT Ants, DOOM Ants) and
  that a cost per 1 more holds only between its two steps (Vestige).
  DOOM Ants: no field for a moving scale is needed; its runs never have one.
  2026-12-23: built as FLED-0001 § 4.25, INV-171 to INV-175, in
  docs/specs/FLED-0001-run-file-format.md. The line graph is left to an
  item of its own: UT Ants ranked it below the alternate form, and the
  table answers the question.
  **Layman:** See how much slower the game gets with each extra light, or with each step up in resolution.
  Kind: feature.
  Source: competitor-research-2026-12-23.

- 💭 [FLED-0159] **compare --by-scene gives one overall figure across the scenes.**
  The geometric mean of each scene's new-over-old ratio, as benchstat
  prints (https://pkg.go.dev/golang.org/x/perf/cmd/benchstat). Shown only,
  never deciding: a mean can hide one badly slower scene, so each scene's
  own verdict stands. Unjudged scenes are named as left out.
  **Layman:** One number for how much faster or slower a build is over all tested levels together.
  Kind: feature.
  Source: competitor-research-2026-12-23.

- 💭 [FLED-0160] **compare --varies draws its steps as a line graph.**
  FLED-0158 gives a table a measure. A graph would show at a glance where
  a cost jumps: the setting's values along the bottom, each step's centre
  as a point, its runs' spread as a bar, and a graph a measure, since ms
  and MB share no axis. report's page (FLED-0001 § 4.21) already draws SVG
  by hand, with its colours, text sizes and print rules. Ask the engines
  first whether the table is enough.
  2026-12-23: Vestige, UT Ants and DOOM Ants each say FLED-0158's table
  is enough. None had run it yet. Build this only if one of them asks.
  **Layman:** A picture of how much slower the game gets with each step up in a setting.
  Kind: feature.
  Source: split from FLED-0158, 2026-12-23.

- ✅ [FLED-0161] **compare can pair old and new runs and judge the differences within pairs.**
  An opt-in that pairs each old run with one new run, by scene or by the
  order given, and judges the differences within pairs, with a count of
  pairs slower and faster. It answers "is the build slower over these
  maps", not "is this map slower", and must say so.
  DOOM Ants' usual shape is one run a map a build, over 68 maps.
  --by-scene refuses it, since each scene needs 3 runs a side; overriding
  scene and inputs pools the maps, so the difference between maps becomes
  the spread. In 10 runs against 10 of one build, ten settings run once
  in each set, --settle asked for about 93 runs a set, while the two runs
  of a pair differed by 0.06 to 1.6 ms.
  FLED-0159 is another question: it shows one figure and judges nothing.
  Settle first with the engines: how a pair is named, the fewest pairs,
  and how the rank method of FLED-0054 carries over.
  Priority from DOOM Ants: normal; nothing waits on it.
  Built 2026-12-23: compare --pair-by scene|order, judged by counting
  signs over 8 pairs or more. A pair left out, or a measure only one build
  has in 8 pairs or more, makes the answer inconclusive.
  **Layman:** Tells you whether a new build is slower over many levels, even when each level was only run once.
  Kind: feature.
  Source: doom-ants-2026-12-23.

- ✅ [FLED-0162] **compare --settle puts a run that stands apart before its advice to take more runs.**
  "fresh sets of about 93 runs each may settle it" reads as a plan. Where
  outlier_run warns that one run stands apart, that warning is the more
  useful line and could come first (compare.py, noisy_advice and
  _outlier_notice). DOOM Ants saw it on 10 runs against 10 of one build,
  where one setting was really faster.
  Built 2026-12-23: under --settle the reason names a run that stands
  apart, in the measure it is about, before what would settle it. No
  verdict changes.
  **Layman:** When one odd run is what makes the result unclear, that is said first, instead of asking for dozens more runs.
  Kind: ux.
  Source: doom-ants-2026-12-23.
