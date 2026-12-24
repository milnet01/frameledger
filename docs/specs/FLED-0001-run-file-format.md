<!-- ants-spec-format: 1 -->
# FLED-0001 — Define the run file, the writer's interface and the 0.1.0 commands

**Status:** accepted (2026-10-24); § 4.9 and INV-23 to INV-27
(FLED-0005) agreed by the three engines 2026-10-26 at a3eea64;
§ 4.10 and INV-30 to INV-38 (FLED-0008) agreed by the three engines
2026-10-26 at f7dd566, with `scene` added; their code review
settled the § 4.10 edges and INV-38. § 4.11 and INV-39 to INV-53
(FLED-0009) agreed by the three engines 2026-10-26 at d68c994, with
`tested_straddle` and `--skip-straddle` added from their answers; their
code review settled `--tested`, the stops and INV-52 to INV-53, and
they confirmed it at 32b87ac. § 4.12 and INV-54 to INV-63
(FLED-0010) agreed by the three engines 2026-10-29 at f766388; their
code review settled the resolved depths and the exit-3 stops, and they
confirmed it at e3984fe, with eb47707's depth-set fix. INV-64 and
§ 4.4's digit limit (FLED-0022) reviewed by the three engines at
f5e476b, and confirmed at 0c5b57d. § 4.10's `mem` measures with INV-65
to INV-67 (FLED-0018) agreed by the three engines 2026-10-31 at
3be4465, and confirmed at 0ebcf7d. FLED-0023's limits on `--warmup-s`
and the smallest changes confirmed by the three engines at 8cef832.
§ 4.8's `pacing` with INV-68 (FLED-0011) agreed by the three engines
2026-11-04 at 8f3eae8, with the `wall change (pairs)` label. § 4.11's
depth skip and `skip_reason` with INV-46 amended (FLED-0020) agreed by
the three engines 2026-11-04 at 139c66c, and their code review
confirmed it at d2ff396. § 4.13 `survey` with INV-69 to INV-72
(FLED-0012) agreed by the three engines 2026-11-04 at 991a9de, with
their wording changes. § 4.17 a saved baseline with INV-98 to INV-101
(FLED-0035) designed with the three engines 2026-11-12, and their code
reviews of e5f2758 settled its paths, duplicates and warnings. § 4.2's
real-date rule for `started_utc` with INV-102 (FLED-0070) agreed by
the three engines 2026-11-13 before it was built; their code reviews
of 736b210 added the limit on fraction digits. § 4.2's `sanitizers`
and § 4.9's `sanitizer_build` with INV-103 (FLED-0016) asked for by
Vestige 2026-10-26; the three engines' code reviews of 8e9a970 added
the refusal of an empty name and the cut of a long one. § 4.2's
machine-state fields, § 4.9's `on_battery` and `throttled` and § 4.10's
setting and temperature warnings with INV-104 to INV-107 (FLED-0055)
agreed by the three engines 2026-11-13 before they were built; their
code reviews of 4a67c02 settled that values are compared whole and a
list's order does not count. § 4.13's shared directory in the table
heading with INV-108 (FLED-0025) asked for by DOOM Ants 2026-11-04;
its code review of 8f04c58 added that `./` names nothing. § 4.10's
`outlier_run` with INV-109 (FLED-0053) agreed by the three engines
2026-11-13 before it was built; Vestige's code review of 1b8756b
added that a set of two names no run, and DOOM Ants' that each
named run has its sentence and a base run is named once. § 4.8's
cleaned plain text with INV-110 (FLED-0071) found by DOOM Ants
2026-11-13 and agreed by the three engines before it was built.
§ 4.18, § 4.18.1 and § 4.19 with INV-111 to INV-118 (FLED-0036,
FLED-0037) agreed by the three engines 2026-11-15 before they were
built; their reviews put the strict codes' thresholds in whole
thousandths.
§ 4.20, § 4.10's `:median` and `:p99` and § 4.11's `--statistic p99`
with INV-119 to INV-124 (FLED-0075, FLED-0076) agreed by the three
engines 2026-11-17 before they were built; their reviews added that a
`too_few` entry is shown, a kind's segments are pooled, and leading
generated frames are counted.
§ 4.12's frame spans with INV-125 (FLED-0077) agreed by the three
engines 2026-11-17 before they were built; their reviews added that a
span has no depth to match and that its frame count is the frames
holding it.
§ 4.21 with INV-126 to INV-130 (FLED-0039) agreed by the three
engines 2026-11-17 at 68e0868 before it was built; their code reviews
added the budget sentence under the graph, marker numbers clear of
band labels, a lone frame as a dot and an empty PAGE refused, and they
accepted it at df82ab4, with 551f2ae's INV-130 wording.
§ 4.21's band cap and band list with INV-131 (FLED-0080, FLED-0081)
agreed by the three engines 2026-11-19 before they were built; their
code reviews reworded the two sentences under the graph, and they
accepted it at 3ffb2c5.
§ 4.10's `noisy_run` with INV-132 (FLED-0072) decided by the three
engines 2026-11-20 from their own runs, before it was built.
**Kind:** doc.
**Source:** ROADMAP FLED-0001 (design-2026-10-24; requirements from the Vestige, UT Ants and DOOM Ants sessions).
**Blocker for:** FLED-0002, FLED-0006.

What an engine writes after a benchmark run, and what the analyser
promises to say about it, written down once so all three engines and
any later engine produce the same file.

## 1. Goal

A run file has one written definition. An engine can write one from
this document alone (S7), with or without the optional C header. The
analyser's 0.1.0 commands (`check`, `report`, `floor`), 0.2.0's
`compare`, `bisect` and `budget`, its exit codes and the outer shape of its JSON
result are fixed, so engines can script against them before the analyser exists.

## 2. Problem

Nothing exists yet: `src/` is empty and `include/` does not exist. Each engine
measures differently today
([discovery](../discovery.md) § The problem). Without one contract:

1. Each engine would invent its own columns, units and header fields,
   and the analyser could not compare them.
2. Details the engines raised — GPU rows arriving frames late, frames
   with no GPU result, dropped rows, a run that never closed, numbers
   written under a comma-decimal locale — would each be settled
   differently by each writer.
3. Engines' scripts and CI gates bind to the command names, exit codes
   and JSON fields. Changing them after adoption breaks three projects.

## 3. Scope decisions (agreed with the user)

The owner delegated decisions to the three engine sessions on
2026-10-24. Each choice below was made by them, recorded in
[discovery answers](../reviews/2026-10-24-discovery-customer-answers.md)
and [design answers](../reviews/2026-10-24-design-customer-answers.md),
unless marked *proposed here*, which the engines' review of this spec
settles.

- One CSV file per run, with a JSON header line, an optional static
  line, and rows; Vestige's draft with UT Ants' amendments (the brief,
  all three engines).
- GPU rows count against the frame that submitted the work, and rows
  may come in any order (Vestige, DOOM Ants).
- A frame with no GPU result is written by leaving its row out, and
  counted as missing (Vestige).
- Microsecond resolution: three decimal places of milliseconds (DOOM
  Ants).
- Several named inputs, each with a content hash (UT Ants).
- Static statistics are carried as exact text, not as floating point
  (UT Ants).
- The writer takes a buffer from the engine, never allocates, drops and
  counts rows when full, states the largest row, and formats numbers
  without the locale (DOOM Ants, Vestige, design).
- Exit ladder 0/1/2/3, and bisect codes 0/1/125/128 (Vestige, UT Ants,
  design).
- *Proposed here:* the row column `ms` becomes `value`, because `mem`
  rows carry MB and `event` rows carry counts. A column named `ms`
  holding megabytes would mislead every writer.
- *Proposed here:* camera cuts and simulation tics are `event` rows,
  not new columns.
- *Proposed here:* a close line ends every finished run, carrying the
  drop count.
- *Proposed here:* the writer does no file I/O at all. It fills the
  engine's buffer; the engine writes the bytes out.
- Trust warnings for a Debug build, a software renderer, too few
  frames, load above a threshold, settling below the header's need,
  and a camera cut inside a measured stretch (the brief; Vestige, UT
  Ants, DOOM Ants). For FLED-0005, agreed by the three engines
  2026-10-26: they warn and never change a verdict (§ 4.9); `load` is a
  share of the machine, so one threshold fits every CPU count; loads
  are sampled before the engine loads anything (Vestige, UT Ants);
  settling compares two header fields (UT Ants); a cut sits on the
  frame that starts its segment (DOOM Ants).
- For FLED-0008, agreed by the three engines 2026-10-26: `compare`
  judges each measure by its own spread and a minimum change (§ 4.10);
  interleaved labelled sets of at least three runs (UT Ants, DOOM
  Ants); per-field overrides named in one first sentence (S5; DOOM
  Ants); `vsync` and `scene` block a compare (DOOM Ants; all three
  for `scene`); a short segment kind
  cannot make it inconclusive (Vestige); a static-line diff (UT Ants).
- For FLED-0009, reviewed by the three engines 2026-10-26: `bisect`
  judges one measure against a threshold or the midpoint of good and
  bad reference runs (§ 4.11); on a bisect command line every outcome
  but good, bad and skip is 128 (DOOM Ants); three runs a reference set,
  which must not straddle its midpoint (Vestige, DOOM Ants); one
  segment can be judged alone (UT Ants); a `mem` measure has a floor in
  MB (Vestige); tested runs straddling the line warn, and skip only
  with `--skip-straddle` (UT Ants, DOOM Ants; Vestige would skip).
- For FLED-0010: `budget` judges each pass's median
  or p99 over the run against a limit in a budget file (§ 4.12), never
  a single frame (DOOM Ants, DOOM-0502); a CSV file, as the run file
  is; `*` judges every kind apart (S2); a budget nothing matches is
  inconclusive, never a pass. Reviewed by the three engines
  2026-10-29: `match` ties a budget file to its settings and a named
  kind replaces `*` (UT Ants); *proposed here*, `--warmup-s` with default
  0, between Vestige's floor-style 2 and UT Ants' and DOOM Ants' none; `over_ms` (DOOM
  Ants, UT Ants).
- For FLED-0029: `alternate` runs old and new in turn and compares as
  § 4.10 (§ 4.15; all three engines); a placeholder gives each run its
  own file (DOOM Ants, Vestige). Reviewed by the three engines
  2026-11-10, agreeing: the name `alternate`; the placeholder `{run}`;
  five runs a side by default; the platform shell; the engine's output
  on standard error; a failed run stops the rest. From the review:
  pairs alternate which side goes first, so steady drift cancels (UT
  Ants, Vestige); `--warmup` discards untimed runs, default 0 (UT Ants
  and Vestige for, DOOM Ants not needing them); a failed run's file is
  deleted (DOOM Ants).
- For FLED-0030: a run may record peak CPU and GPU load; a compare
  using a run taken under load names it and is inconclusive, exit 2;
  the limits are set here and a flag changes them; two sides whose
  load or GPU clock differ are warned of (S22; Vestige, UT Ants, DOOM
  Ants). *Proposed here:* a peak counts other programs only, not the
  run's own work; `--max-load 0.25` and `--max-gpu-busy 20`; a `start`
  never makes a run under load; the difference limits 0.1, 10 points
  and 5%; the clock compared at `end`; `report` and `floor` unchanged.
  Reviewed by the three engines 2026-11-10, agreeing to each; from the
  review: the run's own work may include processes the writer counts
  with it, and a peak is clamped (DOOM Ants); a writer seeing only
  some programs gives their peak (UT Ants); the `end` clock is read
  before the GPU is released (Vestige). `--max-gpu-busy` stays 20:
  UT Ants guessed 10 for itself, unmeasured, and may pass it.
- For FLED-0031: `--measure` keeps only the named measures, and a
  table gives each run's value of each on one row, so DOOM Ants'
  private script is no longer needed (DOOM Ants). *Proposed here:*
  `bisect`'s `CATEGORY/NAME` form; every depth, kind and statistic of
  a name kept; a name no run has is exit 3; the table in text only,
  and not under `--by-scene`. Reviewed by the three engines
  2026-11-11, agreeing to each; from the review: a compare whose kept
  measures are all unmatched is inconclusive, and names match case
  included (UT Ants); a further table repeats the run column, and a
  scene whose kept measures are all unmatched is inconclusive
  (Vestige).
- For FLED-0075, agreed by the three engines 2026-11-17: an import
  keeps frames a driver or SDK generated and marks them; `floor`,
  `compare` and `survey` judge the application's frames by default,
  and a flag counts every frame (§ 4.20). Frame generation can pass a
  floor on presented frames while input latency fails it (Vestige),
  and a generated frame counted as rendered hides the engine's own
  cost (UT Ants). *Proposed here:* the mark is the row
  `event/generated`, which any writer may use; the FrameType names are
  counted in the import's summary rather than kept per row, since a
  row's value is a number; an application frame's `frame/wall` runs to
  the next application frame; `report`, `budget`, `alternate` and
  `bisect` follow the same default, so one file gives one answer.
- For FLED-0076, agreed by the three engines 2026-11-17, from
  ExperiRays' request: `--measure CATEGORY/NAME:p99` judges a
  measure's 99th percentile, only when asked; it is over the frames the
  measure appears in, and that count is printed; the verdict is
  `frame/wall`'s; under 1000 frames per run holding it is
  inconclusive, exit 2 (§ 4.10). *Proposed here:* `:median` too; a
  `:p99` entry in a segment kind too short is skipped and named, and
  the compare is inconclusive only when no entry of it is judged;
  `bisect --statistic p99` on any measure but `mem`, a short tested run
  skipping and a short reference stopping (§ 4.11).
- For FLED-0077, agreed by the three engines 2026-11-17: `budget`
  judges `frame/cpu_span` and `frame/gpu_span`, by median or p99 as a
  pass, and never `frame/wall`, which `floor` judges (§ 4.12).
  Vestige and ExperiRays would use it; DOOM Ants does not need it.
  *Proposed here:* the category is `frame`; a depth on a `frame` line
  is exit 3; every other pass rule, `*` and named kinds included, holds
  for a span.

## 4. Design

### 4.1 The file

UTF-8 text. Lines end in LF or CRLF; a reader treats them the same.
Numbers use `.` as the decimal point, never `,`, whatever the writer's
locale. A writer puts no byte-order mark at the start of the file; a
reader skips one, since an editor on Windows may add it (FLED-0040).
A gzip-compressed run is not a run file: `check` gives it one breach
saying so, at line 1 under rule `header`, and nothing else, under
`--expect` no differences (FLED-0074). Only gzip is recognised; any
other compressed file reads as lines that are not UTF-8.

```
# frameledger {"schema":1,"run_id":"...",...}        line 1: header, required
# frameledger-static {"pipelines":[...],...}          line 2: static, optional
run_id,segment,frame,category,name,depth,value        column line, required
<rows>                                                any order
# frameledger-close {"rows_dropped":0,"frames":3600}  last line, required in a finished run
```

A line beginning `# frameledger` holds one JSON object after the first
space following the keyword. JSON is on one line. No other line begins
with `#`.

Spaces after the object's closing brace are ignored. So a writer that
learns the header's `end` and `peak` (4.2) only after the last frame
may pad line 1 with spaces when it opens the file, and at close write
the finished header over it at the same length (Vestige, 3D_E-0968;
FLED-0068). The padding goes after the closing brace, never inside a
string. Only spaces are promised, not tabs. The spaces come before the
line's ending, and the length to keep counts that ending: a file
opened in text mode on Windows ends line 1 in CRLF, two bytes (UT
Ants).

### 4.2 The header

Required fields:

| Field | Type | Meaning |
|---|---|---|
| `schema` | integer | `1` for this spec |
| `run_id` | string | unique per run, at most 64 bytes; every row repeats it. A `run_id` over 64 bytes warns `forgiven_breach` in schema 1 (§ 4.8) |
| `engine` | string | `vestige`, `ut-ants`, `doom-ants`, or any other name |
| `tool` | object | `{"name": ..., "version": ...}` — the capture tool |
| `build_type` | string | `debug`, `release`, `relwithdebinfo`, or another word |
| `commit` | string | the engine's commit id |
| `dirty` | boolean | uncommitted changes in the build |
| `device` | string | GPU name |
| `renderer` | string | what the API reports (`GL_RENDERER`, Vulkan device name) |
| `driver` | string | driver name and version |
| `api` | string | `opengl-4.5`, `vulkan-1.3`, … |
| `resolution` | array | `[width, height]` in pixels |
| `render_scale` | number | `1.0` for native |
| `vsync` | boolean | |
| `pipelined` | boolean | does CPU work for frame N+1 overlap GPU work for frame N |
| `display` | string | `onscreen`, `headless` (a private display) or `offscreen` (no display) |
| `scene` | string | what was run |
| `inputs` | array | `[{"name": ..., "hash": "sha256:<hex>" or "md5:<hex>", "bytes": n}]`; `[]` is legal, and `check` warns on it |
| `started_utc` | string | when the run started, in UTC: `YYYY-MM-DDTHH:MM:SS`, an optional point and 1 to 20 fraction digits, then `Z` |

Optional fields, absent meaning unknown: `tier` (string),
`ray_tracing` (boolean), `frames_in_flight` (integer),
`settling_frames` (integer: untimed frames each segment needs drawn
before its first recorded frame), `settled_frames` (integer: the
fewest untimed frames the run drew before any segment's first recorded
frame), `pinned` (object: clocks the run froze),
`gpu_tick_ns` (number), `load` (`{"start": n, "end": n}`, CPU load
as a share of the machine: 0 idle, 1 every logical CPU busy; `peak`
optional), `gpu_busy_pct` (`{"start": n, "end": n}`, `peak`
optional), `gpu_busiest_other` (`{"name": s, "gpu_ms": n}`: the
other program that used the GPU most during the run), `gpu_clock_mhz`
(`{"start": n, "end": n}`), `os` (string), `sanitizers` (array of
strings: each sanitizer the build was compiled with, such as
`"address"`, in the writer's own words, never empty or only spaces;
`[]` says it has none), `cpu_governor` (string), `turbo` (boolean),
`power` (`"mains"` or `"battery"`), `cpu_clock_mhz`
(`{"start": n, "end": n}`), `cpu_temp_c` and `gpu_temp_c`
(`{"start": n, "end": n}`, degrees Celsius, `peak` optional),
`throttled` (boolean), `shown_clock` (string: the source of
`frame/shown_interval`, § 4.4), `present_mode` (string: `fifo`,
`fifo_relaxed`, `mailbox`, `immediate`, or the writer's own word),
`refresh_hz` (number above 0: the display's fixed refresh rate; absent
under a variable one), `unknown` (array: the fields holding a
stand-in, § 4.18.1), `must_match` (array: the `extra` keys two runs
must agree on, below), `extra` (object, the engine's own).

`resolution` is two whole numbers, each 1 or more. `render_scale`
may be any finite number, 0 and negatives included: readers only
compare it.

`resolution` is the size of the image the engine hands on for display,
after any upscaling of its own. A window that stretches that image
does not count, and a run with no display writes the size it would
hand on. `render_scale` times each side, rounded to whole pixels as
the engine chooses, is the size drawn. Both are as at the run's start.
No reader computes the drawn size (FLED-0040; the three engines,
2026-11-20).

`started_utc` names a real date and time: year 0001 to 9999, a month
and day that exist, with 29 February only in a leap year, hour 00 to
23, minute 00 to 59 and second 00 to 59. A second of 60, a leap
second, is refused. Any other value is a header breach, so `compare`
never meets a start it cannot order (DOOM Ants).

A `start` is taken before the engine loads anything or starts GPU
work, so it measures the machine, not the run; an `end` after the
run's last frame. `gpu_busy_pct.start` may be the highest of a few
samples over about half a second, the writer's choice, since one
sample jumps. On Linux, `load` is the one-minute load average divided
by the logical CPU count. It lags, so it is a coarse signal; it counts
tasks waiting on disk; and it can exceed 1, which is legal. On Windows
it is the CPU-busy share at that moment.

A `peak` is the highest share **other programs** used during the run,
from its first frame to its last (S22). The run's own work is left
out: a game keeps the GPU near 100% busy, so a peak that counted it
would mark every run. Samples are about one second long, taken from
the first frame to the last, and the peak is the highest of them.
`load.peak` is the CPU-busy share of every program but the run's, a
share from 0 to 1. `gpu_busy_pct.peak` is the GPU-busy percent of
every program but the run's, from 0 to 100. A sample that works out
below 0 or above the top is clamped to it: a whole-device reading
over a short window, less the run's own share averaged over the
sample, can do either (DOOM Ants).

- **The run's own work** is the writer's process, and any process the
  writer chooses to count with it, such as the compositor a headless
  run starts (DOOM Ants).
- **A writer that can see only some programs** gives the peak of those
  it can see (UT Ants): per-program GPU time may be readable for the
  writer's own user only.
- **A writer that cannot leave its own work out gives no `peak`**:
  absent means unknown, and § 4.10 then judges the run as before.
- **Two ways to measure `gpu_busy_pct.peak` conform**: the device's
  busy percent less the run's own share, or the sum of other programs'
  shares (Vestige). Each is an estimate. The first counts every
  program, root's and other users' included, but a device is busy when
  any of its engines is, which can put it below the run's own share or
  above it (UT Ants). The second sees only programs whose GPU use the
  writer can read. The run's own share may count its gfx and compute
  time, or every engine its files name (Vestige).
- **A windowed run's GPU peak is seldom 0**: the desktop's compositor
  presents the run's frames, and it is another program (Vestige).
- **How to sample is the writer's choice.** A `gpu_clock_mhz.end` is
  read after the last frame and before the run releases the GPU,
  since a GPU drops to its idle clock within moments (Vestige).
  § 4.6.1's helper is one way on Linux.

**`gpu_busiest_other`** names the other process that used the most GPU
time from the run's first frame to its last (FLED-0133). `name` is its
process name as the system gives it, a non-empty string; `gpu_ms` is
its GPU time in that span, in milliseconds, above 0. It is drawn from
the processes whose GPU time the writer can read, which may be fewer
than a `peak` counts: the busiest overall may be one it cannot see. A
process that ended during the run may be missed. Any writer may give
it, on any system. A run in which no other process used the GPU has
none. Keys beside `name` and `gpu_ms` are ignored (FLED-0040 § 4.4).
The field was defined after schema 1's release, so a value of another
shape is not a breach: `check` warns `busiest_other_shape` and every
command reads it as absent.

The machine-state fields say what the machine was set to, since a
governor or a hot machine mimics a regression (FLED-0055):

- **`cpu_governor`** is the writer's own words for the CPU's power
  setting. On Linux it may carry the energy preference beside the
  governor, as `powersave/balance_performance`, since the governor
  alone can mislead (UT Ants). On Windows it may be the power plan's
  name, or be left out (Vestige).
- **`turbo`** is true when turbo or boost is enabled, whatever the CPU
  maker calls it (Vestige).
- **`cpu_clock_mhz`** is one number for the machine: the mean over the
  online cores, since one core's reading swings (Vestige).
- **A temperature's `peak`** is the highest reading from the run's
  first frame to its last. Unlike a load's `peak`, it is the whole
  device's: heat has no share to leave out.
- **`throttled`** is true when the CPU or GPU reported that it was
  slowed for heat or power during the run. A writer with no dependable
  source leaves it out; absent is unknown, never false (the engines).

**Compare-blocking fields**: `resolution`, `render_scale`, `tier`,
`ray_tracing`, `build_type`, `inputs`, `display`, `api`, `device`,
`vsync`, `scene`.
Two runs differing in any of them are not comparable without an
override (§ 4.10). Two empty `inputs` lists are unknown, not
equal.

**`must_match`** adds an engine's own keys to those fields (FLED-0131;
the three engines and ExperiRays, 2026-12-23). Each item names a key of
`extra`, as `"extra.timing"`: `extra.` and the key, 1 to 64 ASCII
letters, digits, points, hyphens or underscores. The key is one of
`extra`'s own; a point in it reaches no deeper.

- **Every key any compared run names is checked in every run**, so an
  older file that names nothing cannot skip the check (ExperiRays, DOOM
  Ants). Under `--variant` and `--varies` that is every file of the
  command; under `--by-scene`, every file of the scene.
- **Values match as § 4.10's do**, numbers by value; `1` and `"1"`
  differ. An absent key matches only an absent one, and `null` counts as
  absent. A value holding a number past a double, or nested too deep to
  walk, cannot be compared, which is exit 3. Under `--by-scene`,
  `--variant` and `--pair-by` it leaves that scene, variant or pair
  unjudged, and the others go on.
- **Name what makes times incomparable**, such as how a span is timed or
  which content was baked (UT Ants). Not what an A/B run sets apart, such
  as a seed or a quality dial (ExperiRays).
- **A value of another shape is not a breach**, since the field was
  defined after schema 1's release: `check` warns `must_match_shape`,
  and the well-formed names in it are still checked.

A budget file's `match` takes no such key.

### 4.3 The static line

A JSON object of per-run facts that are not per frame: pipeline
statistics, draw counts, scene facts. Its shape is the engine's, with
one rule: a statistic value is a JSON **string** of its exact decimal
text (`"17436423623014656123"`), never a JSON number, so no reader
rounds it. The analyser prints the static line's contents beside the
ranking and does not interpret them. An optional top-level `summary`
object holds the facts the engine wants in the text report; the text
prints it whole and leaves the rest to `--json`. Without one, the text
prints the first 20 facts and counts the rest.

A JSON number too large for a double, such as `1e400`, passed before
FLED-0090. So in schema 1 it is the warning `forgiven_breach`, not a
breach (FLED-0040 § 4.3), and every result shows its digits as a JSON
string. A number that fits a double is still a breach. This is the
static line's rule alone: the header and close line read such a number
as before.

### 4.4 Rows

| Column | Rule |
|---|---|
| `run_id` | equals the header's; never begins with `#` (4.1); a quoted one that does warns `forgiven_breach` in schema 1 |
| `segment` | `<kind>:<id>` (`view:3`, `move:3-4`, `leg:2`, `spot:e1m1-a`), or empty. It splits at its first colon, and neither part is empty. It holds no control character, U+0000 to U+001F or U+007F to U+009F. A line feed ends the row, so a segment holding one is a breach; any other warns `forgiven_breach` in schema 1 (§ 4.8), unless the row breaches another rule |
| `frame` | non-negative integer, at most 20 digits; the frame that submitted the work |
| `category` | `frame`, `cpu`, `gpu`, `mem`, `event`, or `ext.<engine>`, `<engine>` made of the characters `name` allows |
| `name` | the pass or measure; ASCII letters, digits and `_ . / -`, at most 64 bytes |
| `depth` | integer from 0, at most 20 digits; 0 is a top-level pass |
| `value` | decimal number, at most 20 digits before the point, exactly three after it, below 1 000 000 000 in size |

Segment kind and id are at most 32 bytes each; category at most 32,
`ext.` included. Fields are quoted only when they hold a comma or a
quote, CSV-style (RFC 4180).

A writer writes each field plainly: no quotes a field does not need,
no leading zero on a whole number, and exactly one digit before the
point of a value below 1 in size (`0.250`). `check` does not judge
this; `check --expect` does, since it compares rows as text (§ 4.19).

A quote RFC 4180 does not allow, in an unquoted field or after a
closing quote, passed before FLED-0090: in schema 1 the row is
read as before, with the warning `forgiven_breach`, unless the row
itself breaches another rule; then it is that breach alone. A breach of
its frame's rules, such as a missing `frame/cpu_span`, is the frame's and
leaves the warning. A quoted row that keeps a carriage return after its
line ending is taken off warns `row_quoting` the same way.

Units by category: `frame`, `cpu`, `gpu` — milliseconds; `mem` —
megabytes; `event` — a count; `ext.<engine>` — the engine's own unit.

**Rounding.** A value is the measured number rounded to the nearest
thousandth, ties away from zero, computed as C99
`llround(value * 1000.0)` on a `double`. So two writers given the same
`double` write the same text. A value that rounds to zero is written
`0.000`, never `-0.000`.

**Negative values** are written as measured, never clamped to zero: a
clamp hides a clock fault. `check` and every report warn on each
negative `cpu`, `gpu` or `frame` value, in the opening sentences. A
`frame/wall` of zero or less is a breach: the timeline cannot be built
from it.

**Frame rows.** Each frame has `frame/cpu_span`, `frame/gpu_span` and
`frame/wall`. `frame/cpu_span` is the frame's CPU work, excluding time
spent waiting on the GPU (fence and present waits). `frame/wall` is
real elapsed time from this frame's start to the next frame's start,
never a fixed simulation step; so the last frame of a run has no
`frame/wall` row, and that is not a breach. Optional:
`frame/fence_wait`, `frame/present_wait`, `frame/shown_interval`
(below). A frame whose GPU result never arrived has no
`frame/gpu_span` row.

**A phase workload** times work that is not frames, such as a map
bake (FLED-0137). Each segment kind is a phase and each frame one
repeat of it. There a frame's `frame/wall` is the repeat's own time,
without the time between phases, and `frame/cpu_span` repeats it for
a phase run on the CPU. The analyser reads such a file as any other;
§ 4.10's `:min` judges the best repeat.

**Shown frames** (FLED-0132). `frame/shown_interval` is the time from
the previous shown frame reaching the screen to this frame reaching it,
as the header's `shown_clock` source reports it. Under pacing,
`frame/wall`, the CPU loop, can hold steady while the screen shows
frames for 2, 3, then 2 refreshes; this row shows that. It is not
`frame/present_wait`, the CPU time blocked handing a frame over. A
frame reaches the screen when scanout of it starts; under a mode that
tears, its first part, so an interval can be shorter than a refresh.

- **`shown_clock`** names the source:
  - `present_wait`: `vkWaitForPresentKHR` (VK_KHR_present_wait)
    returning. The driver completes it on the window system's
    present-complete event: just after scanout on a direct flip, and
    under a compositor perhaps a refresh before the compositor's own
    scanout. The CPU wakes later still, so each interval carries that
    jitter.
  - `present_timing`: the first-pixel-out time VK_EXT_present_timing
    reports for each present. A writer reading another stage writes
    `present_timing:<stage>`, the stage in its own words, so two
    stages are two sources.
  - `glx_oml`: the UST `glXWaitForSbcOML` returns for each swap's SBC.
  - `presentmon`: PresentMon's display times.
  - `none`: the writer has no source and writes no shown rows.

  Another word, the writer's own, is allowed. Absent is unknown.
- **The first shown frame has no row**, even when a frame drawn
  before recording began was shown, so every file starts its shown
  times at one frame. It is the lowest frame with neither row.
- **`event/not_displayed`** marks a frame never shown, its value
  `1.000`, the name § 4.18's import writes. Any other value warns
  `shown_rows`, and the frame is still read as not shown. A writer
  writes it only
  where its source reports a discarded present: `presentmon` does, and
  `present_timing` where the driver reports it. `present_wait` never
  does. Under FIFO or FIFO_RELAXED no frame is dropped, so it misses
  none. Under MAILBOX or IMMEDIATE a replaced frame reads as shown, so
  a `present_wait` writer there writes `shown_clock` `none`.
- **A source reports a frame some frames late**, so its shown row may
  follow later frames' rows (§ 4.1).
- **Every frame is accounted for.** Once `shown_clock` names a source
  other than `none`, every frame has `frame/shown_interval` or
  `event/not_displayed`, except the first shown frame and the frames
  **in flight**: those above the highest frame holding either row,
  still queued when the run ended. `check` and every report warn
  `shown_rows`, never a breach (FLED-0040 § 4.4), on a frame breaking
  this; on a lowest `frame/shown_interval` with no frame below it
  lacking both rows, so no first shown frame, whatever `shown_clock`
  says; on a frame holding both,
  whatever `shown_clock` says; on a frame holding either under
  `shown_clock` `none`; on a `frame/shown_interval` of zero or less;
  and on a `shown_clock` that is not a string, which is then read as
  absent.
- **A frame with neither row is never read as not shown.** Only
  `event/not_displayed` says a frame was dropped.
- **Generated frames** (§ 4.20). By default an application frame's
  interval is its own plus that of each generated frame between it and
  the shown application frame before it, so it runs from that frame
  reaching the screen. A generated frame carrying `event/not_displayed`
  adds nothing, even holding an interval too. If one other than the
  first shown frame has neither row, or a frame number between them is
  missing, the application frame has no interval. The first
  application frame keeps its own interval, and the first shown frame
  may be a generated one. `--all-frames` reads each as written.

**Frame numbers** run without holes. A number missing between two
present ones is a hole: not a breach, but `check` and every report warn
`frame_missing`, naming the frames.

**Events.** `event/cut` on a frame where the camera jumped or a level
loaded; `event/tic` on a frame where the simulation stepped, its value
the number of steps (`2.000` when it caught up two); `event/generated`
on a frame the application did not render, such as one made by a
driver's or an SDK's frame generation, its value `1.000`, any other
value a breach (§ 4.20); `event/not_displayed` on a frame never shown
(above). One row per frame
and event name. Other event names are allowed. A planned cut sits on
the first frame of its new segment, not a frame before or after, or
§ 4.9 warns `cut_in_stretch`.

**Event names for a hitch's cause** are recommended, never checked by
`check`: each row's value is how many that frame had.
`event/shader_compile`, `event/pipeline_compile` (a pipeline-state
cache miss is one), `event/buffer_realloc`, `event/texture_upload`,
`event/asset_load` and `event/gc`. So engines name the same cause the
same way. An engine's own name, such as `event/fog_bake`, stays
allowed, and `explain` (§ 4.23) shows it as it shows these.

**Remainders** are the analyser's: per frame, `cpu_remainder` is
`frame/cpu_span` minus the sum of the `cpu` depth-0 rows, and
`gpu_remainder` likewise for `gpu`. No other category, `ext` included,
is ever subtracted. Writers never write them.

### 4.5 The close line

```
# frameledger-close {"rows_dropped": <integer>, "frames": <integer>}
```

Written once, last, when the run ends. A file without it is an
unfinished run: the engine crashed or was killed.

`frames` counts the frames the file has rows for. A frame the engine
runs but writes no rows for, such as a warm-up, is not counted. `check`
warns `frame_count`, never a breach, when the count differs from how
many frame numbers the rows name (INV-136). A row that breaks a rule is
not read, so a frame whose every row does is not counted. Dropped rows
can take whole frames, so they excuse a count too high, never one too
low. A file with no `frame/wall` row is not judged, since its rows need
not cover every frame; so neither is a one-frame run, whose only frame
is the last and has no `frame/wall` (§ 4.4).

### 4.6 The writer: `include/frameledger.h`

```c
#define FLED_SCHEMA         1
#define FLED_VERSION        /* this release's version, a string such as "0.5.0" */
#define FLED_NAME_MAX       64   /* name */
#define FLED_PART_MAX       32   /* category; segment kind; segment id */
#define FLED_RUN_ID_MAX     64
#define FLED_ROW_MAX        /* largest row in bytes, computed from the above */
#define FLED_CLOSE_MAX      /* largest close line in bytes */

typedef struct fled_writer {
    const char *refused;  /* after FLED_BAD_ARG, the parameter refused */
    /* other fields visible, contents private */
} fled_writer;

/* Every function is `static inline`; the declarations sit inside
   #ifdef __cplusplus extern "C" { ... } guards. */

enum { FLED_OK = 0, FLED_DROPPED = 1, FLED_BAD_ARG = 2 };

int    fled_open (fled_writer *w, char *buf, size_t cap,
                  const char *run_id, const char *header_json,
                  const char *static_json /* or NULL */);
int    fled_row  (fled_writer *w, const char *segment, long long frame,
                  const char *category, const char *name, int depth,
                  double value);
size_t fled_pending (const fled_writer *w, const char **bytes);
void   fled_consume (fled_writer *w, size_t n);
int    fled_close (fled_writer *w, long long frames);
size_t fled_json_escape (char *dst, size_t cap, const char *src);
```

- `fled_open` writes the header, static and column lines into `buf`.
  `header_json` and `static_json` are complete JSON objects the engine
  built; `fled_json_escape` helps build them, and `fled_open` takes
  whatever it returns: a control character, U+0080 to U+009F
  included, comes out as `\u00XX`, and a byte that does not begin a
  well-formed UTF-8 character as `\ufffd`. `fled_open` returns
  `FLED_BAD_ARG`, writing nothing, when `cap` cannot hold those lines
  plus `FLED_CLOSE_MAX`, for a `run_id` beginning with `#`, and for a
  `run_id` or JSON text that is not UTF-8 or holds a control
  character, U+0000 to U+001F or U+007F to U+009F. A refused writer has
  nothing pending. Adding N times `FLED_ROW_MAX`
  guarantees N rows; rows take their true size, so typical rows fit
  about ten times as many.
- `fled_row` appends one row, or returns `FLED_DROPPED` and adds one to
  the drop count when fewer than `FLED_ROW_MAX` bytes remain. It
  returns `FLED_BAD_ARG`, and writes nothing, for a name over its
  limit, a character outside 4.4's set, a segment that is not UTF-8 or
  holds a control character, or a value that is not finite or rounds to 1 000 000 000 or more in size.
- After any call returns `FLED_BAD_ARG`, `w->refused` names the
  parameter it refused, such as `"header_json"` or `"segment"`, or `"w"`
  for a writer not open. So an engine can say which field to mend; a
  header refused at `fled_open` is found before the run starts.
- `fled_pending` and `fled_consume` hand the filled bytes to the engine,
  which writes them out when it chooses; the writer does no file I/O.
  `fled_consume(n)` moves the unconsumed bytes to the buffer's start,
  so the space is reused: an engine can flush between levels instead
  of sizing the buffer for the whole run.
- `fled_close` appends the close line. It is never dropped: `fled_open`
  keeps room for it.
- No allocation, no file I/O, no `printf` family, no locale. It may
  call `memmove`, `memcpy`, `strlen`, `memchr`, `memcmp`, `strcmp` and
  `llround`. One thread: the caller's; one writer may be used from C and C++ files of the same
  program. Compiles as C99 and as C++17.
- `FLED_VERSION` is a string literal: the version of the release the
  header shipped in, as that release's `frameledger --version` prints
  it. A copy vendored into an engine so says which release it came
  from. It is not `FLED_SCHEMA`, which moves only when the run-file
  format breaks (4.2). A header taken from `main` between releases
  carries the last release's version and may differ from that
  release's header, so vendor the header from a release tag (DOOM
  Ants).

#### 4.6.1 The GPU helper: `include/frameledger_gpu.h`

```c
typedef struct fled_gpu { /* contents private */ } fled_gpu;

enum { FLED_GPU_PEAK = 1, FLED_GPU_BUSIEST = 2 };

int  fled_gpu_start  (fled_gpu *g, long long now_ns, long own_root /* 0: this process */);
int  fled_gpu_tick   (fled_gpu *g, long long now_ns);
void fled_gpu_close  (fled_gpu *g, long long now_ns);
int  fled_gpu_finish (fled_gpu *g, long long now_ns, double *peak_pct,
                      char *busiest, size_t busiest_cap, double *busiest_ms);
```

An optional second header, which needs nothing from `frameledger.h`.
It measures `gpu_busy_pct.peak` by the device less the run's own share,
and `gpu_busiest_other` (§ 4.2), on Linux with a DRM driver that gives
`drm-engine-gfx` in `/proc/PID/fdinfo` and the device's
`gpu_busy_percent`: amdgpu does. It is a header of its own so
`frameledger.h` keeps its promise of no file I/O. Elsewhere, or with
`FLED_GPU_STUB` defined before the include, each function gives no
reading. `now_ns` is any steady clock in nanoseconds.

No two calls on one `fled_gpu` may overlap; apart from that, any
call may come from any thread.

- **GPU time** is a client's `drm-engine-gfx` plus its
  `drm-engine-compute`, in nanoseconds: the engines the device's busy
  percent counts. amdgpu leaves out an engine line whose time is still
  0, so a missing line reads as 0. A client is one `drm-client-id` on
  one device, however many open files or processes hold it; a file
  naming no `drm-client-id` and `drm-pdev` is none.
- **`fled_gpu_start`** goes immediately before the first timed frame.
  The run's own work is `own_root` and every process under it, at any
  depth, when the call is made; or this process alone for 0. A run
  under a compositor it starts passes its run script's pid, so the
  compositor counts as its own (DOOM Ants): an engine's direct parent
  need not be the compositor. The run's own clients are those open at
  this call, known from then on by their ids. A process or client of
  the run's that starts later counts as another program's, for the
  peak and the busiest alike: so does a DRM client the engine opens
  mid-run, such as a second device or one reopened after a device loss
  (UT Ants). Call it with the run's GPU work finished,
  as after loading: work still running then counts against the first
  window. The device is the one the run's own client is
  on, by `drm-pdev`, never by card number (DOOM Ants). Where its
  clients are on several devices, it is the one where they have the
  most GPU time, the lowest `drm-pdev` on a tie. Only that device's
  clients count, for the peak and the busiest alike. It returns 1 when
  readings can be taken. With no client of the run's, or no busy file
  for its device, it returns 0 and the other calls do nothing.
- **`fled_gpu_tick`** is the cheap call, for any rate and any thread,
  a frame thread included. It reads the busy percent at most once in
  100 ms; most calls only compare the clock. A failed read is skipped,
  never an error. It returns 1 when the window is due to close: it has
  a reading and began 1 s or more ago. It also returns 1 until a close
  has begun the first window: `fled_gpu_start`'s scans take time, which
  belongs to no window.
- **`fled_gpu_close`** is the costly call, made after a tick returns 1;
  at any other time it does nothing. The first begins the first window.
  With no file descriptor left to read the run's own clients, it leaves
  the window open for the next. It reads the run's own clients'
  files, up to about 2 ms (below), so it goes on a thread of the
  engine's own, or between timed frames, never inside one: there it
  shows as a slow frame once a second (UT Ants, DOOM Ants). The
  window's share is the unweighted mean of its readings, less 100
  times the run's own GPU time in the window divided by the window's
  length, which runs from its beginning to this call. The run's own
  time is each own client's growth since the last close. A client
  that has closed adds nothing, and a time that reads lower than
  before adds nothing, so a file number reused by another client can
  never make the share negative. It is clamped to
  0..100, the highest is kept, and the next window begins here. Tick
  about every 100 ms and close when due, so windows stay near 1 s, as
  § 4.2 asks.
- **`fled_gpu_finish`** goes after the last timed frame. The window
  still open then is dropped. It reads every client again. The busiest
  other process is the one whose GPU time grew most since the start,
  summed over its clients, each matched to its time at the start by
  its id alone, whichever process holds it now. A client new since
  then counts its whole time. Its name comes from
  `/proc/PID/comm`, cut to `busiest_cap - 1` bytes and ended with a NUL.
  It returns `FLED_GPU_PEAK` when it set `*peak_pct` (a
  `fled_gpu_close` closed a window) and `FLED_GPU_BUSIEST` when it set `*busiest` and
  `*busiest_ms` (another process's GPU time grew). It writes no output
  whose bit it leaves clear. Write each field only when its bit is
  set, never a 0 for no reading (DOOM Ants).
- **Why the scans stay outside timed frames:** measured on 2026-12-17
  on a machine with 585 processes and 7300 open files, one scan of
  `/proc` took 26 to 105 ms. A busy-percent read took 0.016 ms on
  average and 4 ms at most over 20 000 reads, 5 of them over 1 ms
  (Vestige, UT Ants). `fled_gpu_close` reads the run's own clients'
  files: measured on the same day as part of a tick, every 2 ms for
  3.5 s, the slowest took 1.2 to 2 ms in two runs, against a program
  with four such files.
- **Capacity:** `FLED_GPU_OWN_MAX` clients of the run's own and
  `FLED_GPU_CLIENT_MAX` others. With more of its own, or with a file of
  the first scan it had no descriptor to read, `fled_gpu_start` returns
  0: a client left out would count as another program's. Past the
  others, the rest are left out, as are any the second scan had no
  descriptor for. Once the start's list is full, a client missing from it is left
  out at the finish too, since its time at the start is unknown.
- C99 and C++17, every function `static inline`, as `frameledger.h`.
  It allocates nothing itself; the C library's `opendir` may. Its file
  I/O is reading `/proc` and `/sys`; the macros `FLED_GPU_PROC` and
  `FLED_GPU_SYS` name their roots, for tests. `tests/writer/test_compile.sh`
  builds it under each writer toolchain; MSVC is not tested. The
  release archive holds it beside `frameledger.h`.

### 4.7 The 0.1.0 commands

Run as `python3 -I frameledger.pyz <command> …`; on Windows `python -I`
or `py -I`. The release's launcher, `frameledger` on Linux and
`frameledger.cmd` on Windows, runs the same as `frameledger <command> …`
and exits with the analyser's code. Every command takes `--json`, printing the JSON result
instead of text, and `--markdown`, printing the text as Markdown
(§ 4.8). Given both, it is a bad argument. An error inside the
analyser exits 3 on every command but `bisect` (§ 4.11), its traceback
on standard error: exit 1 would read as a regression (FLED-0089).
An interrupt (Ctrl-C) is one sentence on standard error, exit 3, or
128 under `bisect`.

| Command | Does | Exit |
|---|---|---|
| `check FILE…` | says whether each file meets this spec | 0 all conform; 1 any breach; 3 unreadable |
| `report FILE [--html PAGE [--fps N]] [--hitch-over K] [--hitch-min-ms M] [--warmup-s S] [--all-frames]` | cost ranking per pass and segment kind, bound-by share, worst frames; a page with a graph (§ 4.21) | 0; 3 file error, or PAGE refused or not written |
| `floor FILE --fps N [--warmup-s S] [--budget-ms B] [--no-windows] [--no-frames] [--allow-frames K] [--all-frames] [--measure frame/wall\|frame/shown_interval]` | S8's two checks | 0 pass; 1 fail; 2 inconclusive; 3 error |
| `--selftest` | the analyser's own checks on built-in samples | 0 pass; 1 fail |
| `--version` | prints the version | 0 |
| `schema COMMAND` | prints the JSON Schema of `COMMAND`'s `--json` result, as bytes; it prints no result itself, and `--json` and `--markdown` change nothing ([FLED-0041](FLED-0041-json-result-schemas.md) § 4.2) | 0; 3 a missing or unknown `COMMAND` |

`floor` defaults: `--warmup-s 2`, `--budget-ms` = 1000/`--fps`
rounded up to three places (16.667 at 60, 6.945 at 144),
`--allow-frames 0`.

- **The timeline** is built by summing `frame/wall` from the first
  frame, in integer microseconds (each value is an exact number of
  them), never in floating point.
- **Windows** are half-open, `[start, start + 1 s)`. The first starts
  when the warm-up ends; a new one starts after each full second and at
  the end of every frame carrying `event/cut`. A frame belongs to the
  window holding its end. A cut frame, often a level load, also closes
  the window open when it starts. So no window overlaps it, and it is
  judged by the budget alone.
- **A window's frame rate** is the frames that end in it divided by one
  second, and is reported as `frames`, and as `fps`, its older name.
  Their mean `frame/wall` is reported
  as `mean_ms`, or null when no frame ends in the window.
- **A window's segments** are those of the frames that end in it
  (§ 4.8), reported as `segments`: each once, in the order first met,
  `""` for frames with no segment, and an empty list when no frame
  ends in the window. The text's windows table, which lists the windows
  that fail, names them: `-` for frames with no segment, `none` for a
  window no frame ends in. A list too long for § 4.8's width is cut,
  and a line says `--json` holds the rest. They change no verdict
  (FLED-0136, agreed with Vestige 2026-12-22).
- **A window passes** when the mean `frame/wall` of the frames ending
  in it is at most 1000/`--fps` ms rounded up to three places (16.667
  at 60, 6.945 at 144, 16.684 at 59.94), whatever `--budget-ms` is. Up,
  because a display locked to N records walls either side of 1000/N.
  A window with no frame ending in it fails. So a steady 16.667 ms run
  passes at 60, though a window starting just before a frame ends holds
  only 59 frames.
- **The window check alone misses a single hitch** among fast frames:
  one 500 ms frame among 4 ms ones leaves its window's mean below
  16.667 ms. The frame check catches it, so `--no-frames` loses it.
- **A window shorter than one second** — cut short by an `event/cut`
  or by the end of the run — is skipped and counted, never judged.
- **A frame fails the budget** when its `frame/wall` is greater than
  the budget. Frames ending before the warm-up are not judged.
- **The time over budget** (FLED-0057, the three engines, 2026-12-23) is
  the percent of the judged frames' time that the frames over the budget
  took: a few long frames can fill much of the time. It is reported as
  `time_over_budget_pct` and in the `Frames:` sentence, and decides no
  verdict. A cut frame counts as any other. It is null with
  `--no-frames`, and where no frame was judged. With frames
  missing it speaks for the judged frames alone. The text says "under
  0.01%" or "over 99.99%" where two places would give 0 or 100 falsely.
- **Inconclusive.** Dropped rows, no close line, a hole in the frame
  numbers, or a frame other than the last with no `frame/wall` make the
  window check inconclusive: a missing frame moves every later one into
  the wrong window. So does having no full window, and a run going on
  more than 24 h after the warm-up: the check steps through every second,
  and no real capture is that long. The frame check is
  inconclusive on the same grounds, or when no frame ends after the
  warm-up, but more frames over the budget than `--allow-frames` fail
  it regardless: each such frame's own `frame/wall` is real. The
  summary says which applied.
- **Exit 3** besides a file error: `--no-windows` with `--no-frames`;
  a `--budget-ms` outside 0.001 to 999999999.999 ms or with more than
  three decimal places; a `--warmup-s` of 1000000000 s or more
  (FLED-0023); and a `--fps` whose 1000/`--fps` ms is below
  0.001, or is 1000000000 or more once rounded up to three places,
  unless `--budget-ms` is given and the window check is off.
- **`--measure frame/shown_interval`** judges what reached the screen
  (FLED-0132, § 4.4); `frame/wall`, the default, judges as above. Any
  other value is exit 3. Under it, the budget and window rules above
  read `frame/shown_interval` where they read `frame/wall`, and these
  rules replace the timeline and the missing-wall rule above:
  - each interval is first rounded to the nearest whole number n of
    refresh periods, half up, at least one, and read as n × 1000/
    `refresh_hz` ms in whole microseconds, rounded half up once. A
    source's
    wake jitter would otherwise fail a frame held one refresh: 17.2 ms
    against 16.667. So a file without `refresh_hz` is inconclusive,
    its summary naming the field, and so is one whose refresh period
    is 1000000000 ms or more;
  - the timeline sums those intervals from the first shown frame, which
    ends at 0, so a frame ends when it reaches the screen, and the
    warm-up counts from that 0;
  - a frame carrying `event/not_displayed` ends in no window and is not
    judged by the budget; when it carries a cut, the next shown frame
    is read as carrying the cut;
  - a frame with neither row, other than the first shown frame and the
    frames in flight (§ 4.4), makes both checks inconclusive, as a
    hole does; so do no first shown frame, and an interval of zero or
    less;
  - a file with no `frame/shown_interval` is inconclusive, its summary
    saying "no shown data";
  - `result` holds `measure`, the name judged, and `mean_ms` and
    `wall_ms` hold shown intervals as judged, rounded to whole
    refreshes. Without the flag `measure` is `frame/wall`.

### 4.8 Text and JSON results

Text opens with plain sentences — every override and its reason,
dropped rows, an unfinished run, and the verdict — then tables no wider
than 100 columns. No meaning is carried by colour.

```json
{
  "frameledger": "0.1.0",
  "command": "floor",
  "verdict": "pass | fail | inconclusive | error | none | good | bad | skip | stop",
  "exit_code": 0,
  "summary": ["<the opening sentences, in order>"],
  "overrides": [{"field": "...", "reason": "..."}],
  "warnings": [{"code": "...", "message": "..."}],
  "result": { }
}
```

`result` is the command's own. For `floor`:
`{"windows": [{"start_s", "frames", "fps", "mean_ms", "pass",
"segments"}], "windows_skipped",
"slow_frames": [{"frame", "segment", "wall_ms", "top_pass"}],
"frames_over_budget", "time_over_budget_pct", "allowed",
"rows_dropped", "finished", "measure"}`. For `report`:
`{"passes": [{"category", "name", "segment_kind", "depth", "median_ms",
"p99_ms", "share", "frames"}], "frame_times": [{"name", "segment_kind",
"median_ms", "p99_ms", "frames"}], "pacing": [{"segment_kind",
"median_ms", "p99_ms", "pairs"}], "shown_pacing": [{"segment_kind",
"median_ms", "p99_ms", "pairs"}], "lows": [{"segment_kind", "frames",
"p99_fps", "p99_ms", "p999_fps", "p999_ms", "slowest_1pct_mean_fps",
"slowest_1pct_mean_ms", "slowest_1pct_frames", "slowest_0_1pct_mean_fps",
"slowest_0_1pct_mean_ms", "slowest_0_1pct_frames"}], "shown_lows": [ the
keys of "lows" ],
"hitches": {"over", "min_ms", "kinds": [{"segment_kind", "frames",
"too_few_neighbours", "hitches", "per_1000", "time_pct", "worst":
{"frame", "wall_ms", "median_ms", "extra_ms", "times_median"}}]},
"bound_by": {"cpu", "gpu", "applies"},
"worst_frames": [{"frame", "segment", "wall_ms", "top_pass"}],
"missing_gpu_frames", "static", "shown_clock"}`. For `check`: `{"files": [{"path",
"breaches": [{"line", "rule", "message"}]}]}`. For `compare`: § 4.10.
For `bisect`, whose verdicts are the last four: § 4.11. For `budget`:
§ 4.12. Each key's type, and whether it is always written and may be
null, is in the command's schema
([FLED-0041](FLED-0041-json-result-schemas.md)). A `forgiven_breach`
warning also holds `rule`, the rule the file breaks: `static_number`
(§ 4.3), `row_quoting` or `segment_control` (§ 4.4), `run_id_length`
(§ 4.2), or `run_id_hash` (§ 4.4). No other warning holds it.
A warning a file may give on each of many rows or frames —
`negative_value`, `unknown_frame_name`, `forgiven_breach` for
`row_quoting` or `segment_control`, `frame_missing`, `cpu_span_missing`, `wall_missing`
and `shown_rows` —
is listed once per file, code and rule: the first one's, its message
ending "(N more like it)", with `count`, how many there are. The first
is the earliest line's, or for a warning given per frame, the lowest
frame's. `count` is left out when it is 1, and absent means 1
(FLED-0105, agreed with the three engines 2026-11-29). So one repeated
fault cannot bury a rarer warning. A summary gives one sentence per
code and rule, counting every warning of them, but one per run for
`outlier_run` and `noisy_run` (§ 4.10), and one per segment kind and
set of lows for `too_few_for_low` (§ 4.9).

Percentiles are nearest-rank, counted in integers: the 99th of n
values is the ⌈99·n/100⌉-th smallest, the 99.9th the ⌈999·n/1000⌉-th.
In floating point ⌈99.9·n/100⌉ is one rank high at n = 41000.

The `report` result, agreed with the three engines for FLED-0003:

- **A frame's segment** is its `frame/cpu_span` row's, or else its
  first row's. Everything below is per segment kind; `segment_kind` is
  null for frames with no segment.
- **`passes`** holds the `cpu` and `gpu` rows of every depth, plus
  `cpu_remainder` and `gpu_remainder` as depth-0 entries. A pass counts
  only in frames that have its category's span. `frames` counts the
  frames it appears in; its median and 99th percentile are over those
  frames, since a pass absent from a frame did not run. `share` is its
  total time over its span's total time, from 0 to 1, rounded to four
  places. Entries are ranked by segment kind, then category, then total
  time, most first; ties by median, then name.
- **`frame_times`** holds each `frame` row name per segment kind.
  `frame/gpu_span` figures leave out frames without one; those are
  counted in `missing_gpu_frames`.
- **`pacing`** is the frame-to-frame change in `frame/wall` (S14),
  so a run that holds its frame rate but judders shows it: frames
  alternating 12 ms and 16 ms pass `floor` at 60, with a change of
  4 ms. A pair is frame N and frame N−1, both with a `frame/wall`, in
  the same segment, neither carrying `event/cut`; so no pair spans a
  hole, a segment change or a load. Its change is the absolute
  difference of the two walls. Per segment kind of the pair's segment,
  in `frame_times`' order: the median and 99th percentile change, and
  `pairs`, their count. A kind with no pair has no entry. There is no
  warm-up unless `--warmup-s` (§ 4.24) and no verdict (FLED-0011, agreed with the three engines
  2026-11-04). The text gives it as a `wall change (pairs)` row under
  `wall` in the frame-times table, its frames column holding `pairs`.
- **`lows`** are frame rates of the slowest frames, per segment kind,
  over the same `frame/wall` values as the kind's `wall` entry in
  `frame_times`; `frames` is how many. So they hold the application's
  frames unless `--all-frames` (§ 4.20), with no warm-up unless `--warmup-s`, and keep a
  frame after `event/cut`: one load frame can set a 0.1% low. Each is
  1000 divided by a time in ms, which is above zero (§ 4.4), and that
  time is the key of the same stem ending `_ms`. Its name in the text
  says how it is taken, so no two are quoted as one. In the text's
  order:
  - `p99_fps`, **1% low (p99)**: from the 99th-percentile wall.
  - `slowest_1pct_mean_fps`, **1% low (mean of slowest 1%)**: from the
    mean wall of the slowest ⌈frames/100⌉ frames, that count in
    `slowest_1pct_frames`.
  - `p999_fps`, **0.1% low (p99.9)**: from the 99.9th-percentile wall.
  - `slowest_0_1pct_mean_fps`, **0.1% low (mean of slowest 0.1%)**:
    likewise over the slowest ⌈frames/1000⌉, in
    `slowest_0_1pct_frames`.

  A mean is of the walls, then made a rate, never a mean of rates. A
  kind with no `frame/wall` has no entry, and kinds are in
  `frame_times`' order. The text gives a `Lows in` table after each
  kind's frame times, its title ending as theirs does (`view
  segments`, `frames with no segment`), with columns `low`, `FPS`,
  `ms` and `frames`: one row per low, by the names above, and the
  frames it rests on, 1 for a percentile. FPS and ms are given to
  three places, in the text and in JSON. No other command gives or
  judges a low.
- **`hitches`** counts the frames much slower than those around them, a
  stutter no median or low names (FLED-0058, agreed with the three engines
  2026-12-23). A frame's neighbours are `explain`'s (§ 4.23): 10 at least,
  of its own segment, never one with `event/cut`. A hitch is over
  `--hitch-over` K times their median `frame/wall`, 1.5 unless given, and
  at least `--hitch-min-ms` M more than it, 0 unless given: at 2 ms a
  frame, 1.5 times is 1 ms, which nobody sees (DOOM Ants). So by default
  they are the frames `explain` calls slow in the same frames; under
  `--warmup-s` they may part near the warm-up's end or a frame with no
  `frame/wall`, which `report` then leaves out before neighbours are picked. Per segment
  kind, never added together (UT Ants): `frames` judged, those with
  `too_few_neighbours`, `hitches`, how many `per_1000` judged, and
  `time_pct`, their percent of the judged frames' time, both to two
  places and null with none judged. `worst` is the hitch most ms over its
  median, the first of equals, null without one, so that `explain
  --frame` can take it (Vestige). The text gives one table, a
  row a kind, before the worst frames, and a line for each kind's worst. It has no verdict, and `compare` does not judge it: one
  run's count is small, and jumps from run to run.
- **Shown frames** (FLED-0132, § 4.4). An interval of zero or less is
  in no shown figure here or under `compare`: § 4.4 warns it. `frame_times`
  gives `frame/shown_interval` its median and 99th percentile, as any
  `frame` row name. `shown_clock` is the header's, or null when it
  is absent or not a string. Beside `pacing` and `lows`, over every frame with a
  `frame/shown_interval`, with a `frame/wall` or not:
  - `shown_pacing` is `pacing` over `frame/shown_interval`. A pair is
    a frame and the nearest earlier frame with a
    `frame/shown_interval`, every frame between them carrying
    `event/not_displayed`, both in the same segment, neither carrying
    `event/cut`. The text gives it as a `shown_interval change
    (pairs)` row under `shown_interval` in the frame-times table.
  - `shown_lows` are `lows` over the kind's `frame/shown_interval`
    values, with the same keys and names. The text gives them in a
    `Shown lows in` table after the kind's `Lows in` table.

  A kind with no `frame/shown_interval` has no entry in either. When
  `shown_clock` names a source or a frame holds the row, the text
  says "no shown data" for such a kind in place of its `Shown lows in`
  table, never
  that its frames were dropped. Otherwise the text is as before.
- **`bound_by`** is over frames with both spans: GPU-bound when
  `gpu_span` is greater than `cpu_span`, otherwise CPU-bound. With
  `pipelined` false, `cpu` and `gpu` are null and `applies` false.
- **`worst_frames`** are the 10 longest `frame/wall`, longest first,
  ties by frame number. `top_pass` is `category/name` of the frame's
  largest depth-0 `cpu` or `gpu` cost, remainders included.
- **`static`** is the static line exactly as written, or null.
- **`mem`, `event` and `ext.<engine>` rows** are not reported in 0.1.0.
- **No file path and no line number** appear in the summary, warnings
  or result, so INV-3 and INV-4 hold; warnings name the frame. A file
  `report` cannot read, or one with any breach, gives verdict `error`,
  exit 3, an empty `result`, and a summary naming the path and the
  first breach's line.
- **Opening sentences**: dropped rows, an unfinished run, one sentence
  per other kind of warning (the file's, then § 4.9's in its table
  order), frames without a GPU result; then the frame
  count, the costliest depth-0 pass per segment kind by total time, and
  the bound-by share or that it does not apply.

**Markdown** (`--markdown`, FLED-0032) is the text, made to paste into
a commit body, a roadmap note or a pull request. It is GitHub-flavoured
Markdown that also reads as a table unrendered. The verdict and exit
code are the text's.

- **Sentences.** The opening sentences come first, as a list, one
  sentence an item opening `- `. So each stays on its own line,
  rendered or not; a paragraph's lines would join when rendered. A
  result whose text is its sentences alone, an error among them, is
  that list.
- **Tables.** Each text table is a pipe table, under its title line,
  with a blank line before and after. Its header row is the text's;
  number columns align right. Cells are padded with spaces so the
  columns line up unrendered.
- **Lists given without a header** become tables with one: `check`'s
  breaches `line | breach | rule`, its warnings `warning | code`;
  `--selftest`'s checks `result | check`; a runs list `run | path`,
  and `bisect`'s `run | <unit> | path`; `compare`'s unmatched measures
  `measure | only in` and its differing static facts `fact | values`;
  `report`'s static facts `fact | value`.
- **No width limit.** Nothing is cut short, and the per-run table of
  § 4.10 is one table. The row limits stay: 10 frames over budget, 20
  static facts, 20 unchanged measures a unit, then the text's line saying how many more the JSON
  holds.
- **Depth.** A nested pass or measure is indented by two no-break
  spaces (U+00A0) per level, which Markdown keeps.
- **Escapes.** In sentences and cells, a backslash goes before each
  `\`, `` ` ``, `*`, `~`, `&`, `<`, `[`, `]`, `|` and `$`, and before each
  `_` not between two letters or digits. So a path, a segment id or a
  static value cannot format the output or split a cell, and a pass
  name such as `shadow_map` is unchanged. A Windows path's backslashes
  are doubled unrendered. A line break, or any other character plain
  text shows as an escape (below), becomes a space, so it cannot end a
  row or a sentence's item, or reorder a sentence as rendered
  (FLED-0073; Vestige, DOOM Ants). A space and not the escape: the
  escape's backslash would need escaping again, and `--json` holds
  what was there.
- **Line starts.** A sentence can open with a path, a run name or an
  error. So a sentence opening `>`, or one to six `#`, a `-` or a `+`
  then a space or the line's end, gets a backslash before it. One opening with digits
  then `.` or `)`, then a space or the line's end, gets one before
  that `.` or `)`. Otherwise it would render as a heading, a quotation
  or a list. `100.0% of frames` and `-c.csv` are neither, so they are
  left as they are. Leading spaces become no-break spaces, so they
  cannot make a list or a code block either. A cell never opens a
  line.
- **GitHub's own links and emoji** — `@name`, `#123`, a commit hash,
  `:smile:` — are not escaped. A value holding one may link it in a
  pull request, or show an emoji. Escaping `:` would mark every path
  and segment.

**Plain text shows what a terminal would obey** (FLED-0071, DOOM
Ants). A header value, a path or a static value is text from outside,
and a line break in one printed a second line that could read
"Warning: …". So every line of the plain text is cleaned where the
lines are joined. Only a table's cell or row is cleaned sooner, before
it is cut to its width:

- **Shown as an escape:** Unicode's control characters (U+0000 to
  U+001F, U+007F to U+009F), the line and paragraph separators U+2028
  and U+2029, and the marks that set text direction, U+061C, U+200E,
  U+200F, U+202A to U+202E and U+2066 to U+2069, which can show a
  line's letters in another order than written (Vestige, UT Ants).
  Also the invisible characters no script needs: U+200B, U+2060 to
  U+2064 and U+FEFF. The joiners U+200C and U+200D print as written,
  since Persian and emoji are written with them. A line
  break is `\n`, a return `\r`, a tab `\t`; any other is `\x1b` or
  `\u202e`, by its code. Every other character prints as written, so
  a name in another alphabet is unchanged.
- **A backslash is doubled only in a quoted header string**: a
  `sanitizers` name, the `renderer` or `device` of
  `software_renderer`, the `driver`, `os` or `commit` of § 4.17's
  warnings, a header key of `unknown_field`. There
  the typed characters `\` and `n` show as `\\n`, apart from a line
  break's `\n`. The values § 4.10's setting warnings give as JSON are
  already so.
- **A path keeps its backslashes single**, so a Windows path can be
  copied as shown. The cost: in a path, a line break reads as the
  typed characters `\` and `n` do. `--json` tells them apart; it is
  exact.
- **A quoted list names its first five entries**, then "and N more",
  N being the count left out. So does a list inside a value given as
  JSON.
- **A quoted value is cut**, keeping both its ends around `...`, since
  two renderers or drivers mostly differ at the end (Vestige). A
  `sanitizers` name, a header key and a row's or a budget file's field
  are cut to 20 characters. Cut to 60: a `renderer`, `device`,
  `driver`, `os` or `commit`; each string of a value in a refusal
  (§ 4.2) or a budget file's mismatch; a scene's name in a sentence of
  § 4.14; a baseline file's line that is no path. Values are compared
  whole and only shown cut. The cut counts characters before they are
  shown as escapes, so a value of nothing but control characters is up
  to six times as wide. `--json`'s `message` is cut the same way.
- **Shown whole:** a path in a sentence and in `--json`, since it is
  what a reader looks the run up by (Vestige, UT Ants).
- **Cut to fit:** in plain text, a line of the runs table of `compare`,
  `alternate` or `bisect` is cut at 100 columns, path included, with
  `...` at its right. § 4.13's file column and § 4.14's scene column
  are cut from the left, as those sections say.
- **`check` adds no breach**: its text is cleaned and cut as any
  other. A refusal could not reach a path, and each new quoted field
  would need its own rule.
- **`--json` and Markdown** carry the sentences uncleaned. JSON
  escapes a control character itself, and Markdown makes it a space,
  above.
- **Standard error** is cleaned the same way, and a setup error is cut
  to 500 characters: it can quote a line of a baseline file, not only
  the command line (Vestige, UT Ants).

A table's cell is cut as it is shown, its escapes counted, so an escape
takes no row past 100 columns (FLED-0147). The title over a table is
shown whole, as a sentence is, and `check`'s tables cut nothing, so
those can be wider.

### 4.9 Trust warnings

`report` and `floor` warn on a run whose numbers should not be trusted
(S5). FLED-0005 builds this.

| Code | Warns when |
|---|---|
| `debug_build` | `build_type` is `debug`, in any case |
| `sanitizer_build` | `sanitizers` names one or more |
| `software_renderer` | `renderer` or `device` holds, in any case, `llvmpipe`, `lavapipe`, `softpipe`, `swrast`, `swiftshader`, `software rasterizer`, `gdi generic` or `microsoft basic render driver` |
| `cpu_load` | `load.start` is above 0.5 |
| `gpu_load` | `gpu_busy_pct.start` is above 10 |
| `on_battery` | `power` is `battery` |
| `throttled` | `throttled` is true |
| `settling_short` | `settled_frames` is below `settling_frames` |
| `too_few_frames` | fewer than 100 frames are measured: for `report`, frames with a `frame/wall`; for `floor`, frames ending after the warm-up |
| `cut_in_stretch` | an `event/cut` sits on a frame whose nearest earlier frame has the same segment; `floor` counts only frames ending after the warm-up |
| `too_few_for_low` | `report` only, once per segment kind with `lows`, and once per kind with `shown_lows`: the kind has fewer than 1000 of those frames. The message names the kind, which lows, its frames, and how many frames each mean rests on |
| `shown_wall_mismatch` | once per run, over every frame, generated included: the walls' sum from the first shown frame (§ 4.4) to the frame before the highest with a `frame/shown_interval`, and the shown intervals' sum over the frames after the first shown frame up to that highest one, differ by more than 6 times those walls' median, either way. `report`, and `floor` under `--measure frame/shown_interval` |

- **A warning never changes a verdict or an exit code.** A Debug run
  that holds the floor passes, and says it was a Debug run.
- **An absent optional field gives no warning**: absent means unknown.
  `settling_short` needs both its fields.
- **An empty `sanitizers` gives no warning.** It says the build has
  none. `build_type` cannot say so: a Release build may carry a
  sanitizer (Vestige). The message quotes every name the list holds,
  a long one cut short.
- **Each message names what it judged**, and the threshold where there
  is one: `load.start` 0.62, above 0.5.
- **`check` gives none of these.** It judges the file, not the run.
- **Why 100 frames:** below that, the nearest-rank 99th percentile is
  the slowest frame, so the 1% low (p99) is one frame's time.
- **Why 1000 frames for `too_few_for_low`:** below that, both 0.1%
  lows are the slowest frame's time. At 1000 the mean still rests on
  one frame, since 0.1% of 1000 frames is one, and that gives no
  warning: the count says so.
- **Why `shown_wall_mismatch`:** the two sums span the same frames, one
  from screen to screen and one from start to start. They differ by the
  change in queue delay, which can grow by the swap chain's depth and
  more as a run's queue fills. More is a source on the wrong
  clock, or rows lost. It is not judged when a frame in the range has
  no `frame/wall`, a frame number in it is missing, or there is no
  first shown frame: `wall_missing`, `frame_missing` and `shown_rows`
  already say so.
- **Why only `start` loads:** an `end` includes the run's own work.
- **A governor, a clock or a temperature gives no warning alone.** No
  one value of them is wrong; § 4.10 warns when two sides differ.
- **A frame's segment** is as § 4.8 defines it. A cut on frame 0, or
  where the segment changes, starts a stretch and gives no warning. A
  missing frame is skipped, not taken as a change, since dropped rows
  can take a whole frame. A `cut_in_stretch` warning names the frame,
  one entry per cut.
- **Missing timings are already counted, never zeroed**: `gpu_missing`
  (INV-5), `wall_missing`, `frame_missing`, `cpu_span_missing`,
  `rows_dropped` and `unfinished`. FLED-0005 adds none.

### 4.10 Comparing labelled sets of runs

FLED-0008 builds this (S4, S5's refusal half, S16). Reviewed by the
three engines 2026-10-26; their changes are folded in.

```
compare --old FILE… --new FILE… [--by-scene] [--override FIELD=REASON]… [--min-ms M] [--min-mb M] [--min-pct P] [--settle] [--max-load L] [--max-gpu-busy P] [--measure CATEGORY/NAME[:median|:p99|:min]]… [--warmup-s S] [--all-frames]
```

`--by-scene` judges each scene apart, § 4.14. `--base` and
`--variant` judge named variants against one base, § 4.16.
`--baseline FILE` names the old runs in a file, § 4.17. Without
them, this section holds.

Exit 0 pass, 1 a measure got slower or larger, 2 inconclusive, 3 error
or refused. Defaults: `--min-ms 0.050`, `--min-mb 1.000`, `--min-pct 3`,
`--max-load 0.25`, `--max-gpu-busy 20`. Each is 0 or more and below
1000000000, or exit 3 (FLED-0023). `--max-load` is at most 1 and
`--max-gpu-busy` at most 100, their peaks' tops, or exit 3: no peak
exceeds its top, so a limit above it never fires, as when 25 is
given for 25% (DOOM Ants). A limit at its top turns the check off
(Vestige).

- **Runs are named by set and order**: `old-1`, `old-2`, … and
  `new-1`, …, in the order given. Warnings and sentences use these
  names, never the path.
- **Each set needs at least three runs**, or exit 3 (DOOM Ants). One
  run has no spread, and two give too many false changes (below).
  Interleave them as § 4.15 does: old-1, new-1, new-2, old-2, …, so a
  steady drift cancels.
- **A file that cannot be read, or breaks the format**, gives exit 3,
  as under `report`.

**One file, one run.** A file given twice in one set, under any
spelling of its path, is exit 3, naming it: one run counted twice
narrows the spread. So is a flag that lists runs given twice. A set
may hold the other set's files.

**Refusals.** Every run is held against every other, within a set and
across the two, on § 4.2's compare-blocking fields and the keys their
`must_match` names. `inputs` match when
they hold the same `name` and `hash` pairs, in any order; two empty
lists are unknown, not equal, so they refuse. An absent optional field
(`tier`, `ray_tracing`) matches only another absent one. Numbers match
by value: `render_scale` `1` matches `1.0`. Any mismatch
gives verdict `error`, exit 3, and a sentence naming each field with
the runs' values and the `--override` that would allow it. It follows
the overrides sentence, when there is one.

- **`--override FIELD=REASON`** allows one field to differ. `FIELD`
  must be a compare-blocking field, or `extra.KEY` in § 4.2's shape,
  and `REASON` must not be empty, or exit 3; so does a field given twice. Each override goes into `overrides`. The first sentence is
  one sentence naming every override with its reason (S5), whatever
  else the compare says.
- **An override for a field that does not differ**, or for a key no
  run's `must_match` names, gives the warning `override_unused`, and is
  still named.

**Taken under load** (S22). A run is taken under load when its
`load.peak` is above `--max-load`, or its `gpu_busy_pct.peak` is above
`--max-gpu-busy`: above, not at. Other programs then shared the
machine during the run, so its times cannot be trusted. `--max-load`
is a share from 0 to 1, as `load.peak` is; `--max-gpu-busy` is a
percent, as `gpu_busy_pct.peak` is. The defaults: a quarter of the
CPU, and 20 percent of the GPU. That is not § 4.9's `gpu_load` limit:
a peak is a run's busiest moment, and an idle desktop's has read 21
(Vestige's machine, 2026-11-29). A shared machine may need higher limits: DOOM Ants passes `--max-load 0.6`. A `start` never
makes a run under load; it stays § 4.9's warning.

**Measures.** Each run gives one value per measure and segment kind
(§ 4.8's segment kind):

- `frame/wall` median and 99th percentile;
- `frame/cpu_span` and `frame/gpu_span` median;
- each `cpu` and `gpu` pass, every depth, remainders included: its
  median over the frames it appears in, as `report` gives it;
- each `mem` name, every depth: its median over the frames it appears
  in, in MB, as § 4.11 gives it.

`frame/shown_interval` is judged only when named, below.
`frame/fence_wait` and `frame/present_wait` are not judged: a wait
moves when the work around it moves. `event` and `ext` rows are not
judged.

A measure is judged only when every run of both sets has it. One
missing from some runs goes into `unmatched`, naming the runs that have
it, and judges nothing.

**Naming measures** (FLED-0031). `--measure CATEGORY/NAME` keeps only
the named measures; give it once per measure. Without it, every
measure above is judged.

- It splits at its first `/`, as under § 4.11: `frame/wall`,
  `frame/cpu_span`, `frame/gpu_span`, `frame/shown_interval`, a `cpu`
  or `gpu` pass, or a `mem` name. Any other category, any other `frame` name (such as
  `frame/fence_wait`), an empty name, or a measure given twice, is
  exit 3, naming it.
- A name matches exactly, case included: `gpu/TAAU` does not keep
  `gpu/taau` (UT Ants).
- It keeps the name at every depth and in every segment kind, with
  each statistic judged: `frame/wall` keeps its median and its 99th
  percentile. A suffix keeps one statistic, below.
- **`frame/shown_interval`** keeps its median and 99th percentile, as
  `frame/wall` does (FLED-0132). Named, `shown_clock` is a
  compare-blocking field for that compare: runs whose sources differ are
  refused, and `--override shown_clock=REASON` lets them through. Not
  named, `shown_clock` is not compared. Every mode taking `--measure`
  takes it so but `bisect`, which refuses it (§ 4.11).

**A measure's 99th percentile** (FLED-0076). `--measure
CATEGORY/NAME:p99` judges the measure's 99th percentile,
`:median` its median alone, and `:min` its minimum, below. A bare name keeps what it kept before, so
no verdict changes unless asked (UT Ants).

- A run's value is the nearest-rank 99th percentile over the frames
  the measure appears in, in the entry's segment kind and at its depth,
  as `report`'s `p99_ms` is.
- `:p99` or `:min` on a `mem` name is exit 3, naming it: FLED-0076 asks for
  frame measures and passes, and a `mem` measure is judged by its
  median. So is any other suffix, such as `:p95`. Names hold no `:` (§ 4.4), so the
  suffix is never part of a name.
- `gpu/X` and `gpu/X:p99` are two measures, so both may be given.
  `frame/wall` with `frame/wall:p99` gives one statistic twice, exit 3.
- **Too few frames.** A `:p99` entry is not judged when any run holds
  its measure in fewer than 1000 frames of that segment kind at that
  depth. A kind's frames are all its segments' together, so twenty
  60-frame views make 1200 (UT Ants). Its verdict is `too_few`; its
  centres, change and spread are still given. Below 1000 frames, the nearest-rank 99th percentile is
  one of a run's ten slowest frames, so one hitch moves it, and a
  longer run cures it (Vestige, DOOM Ants). This holds for
  `frame/wall:p99` too; the 99th percentile a bare `frame/wall` keeps
  has no minimum, as before, so no default verdict changes. The
  difference is on purpose (Vestige).
- **The frames counted** are printed beside each `:p99` entry, as the
  fewest any run holds, and in each run's values below. JSON gives
  them for every measure, as `old_frames` and `new_frames`.
- **A judged `:p99` entry's verdict** is the table's below, as for
  `frame/wall`'s 99th percentile. A `noisy` one is reported and does
  not make the compare inconclusive (UT Ants, Vestige, DOOM Ants).
- A named measure that no run has is exit 3, naming it, so a misspelt
  name never passes by judging nothing. One that only some runs have
  goes into `unmatched`, as above.
- Only kept measures are judged, ranked, counted and listed in
  `unmatched`. So step 3 makes the compare inconclusive for a noisy
  `frame/wall` only when `frame/wall` is kept, and whenever every kept
  measure is unmatched (Vestige). Refusals, warnings, dropped rows, load and the static diff
  are unchanged.

**A measure's minimum** (FLED-0137). `--measure CATEGORY/NAME:min`
judges the measure's smallest value, the best of a phase's repeats
(§ 4.4).

- A run's value is the smallest over the frames the measure appears
  in, in the entry's segment kind and at its depth. It needs no
  fewest frames.
- `frame/wall:min` and a bare `frame/wall` are two measures, so both
  may be given.
- A `:min` entry gives each run's median of the measure beside its
  min, so a min far below it is seen: in JSON as `old_medians` and
  `new_medians`, and in each run's values as `12.000 (median 12.240)`
  (Vestige).
- Where `frame/wall:min` is kept and its median is not, step 3 and
  `outlier_run` judge the min in place of the median. Any other `:min`
  entry, a pass's included, is reported and does not make the compare
  inconclusive.
- `:min` of `frame/shown_interval` on a paced run is a whole number
  of refreshes, so it says little (DOOM Ants).

**Judging a measure.** Arithmetic is exact, in fractions; JSON gives
values in the measure's unit, ms or MB, rounded to four places, half
away from zero.

- A set's **centre** is the median of its runs' values: the middle
  one, or the mean of the two middle ones.
- The **spread** is the larger of the two sets' ranges (highest run
  value minus lowest).
- The **change** is the new centre minus the old.
- The **floor** is the larger of `--min-ms` and `--min-pct` percent of
  the old centre's size, since a remainder can be below 0. For a `gpu` pass, `gpu_remainder` and
  `frame/gpu_span` it is at least the largest `gpu_tick_ns` among the
  runs. For a `mem` measure `--min-mb` stands in for `--min-ms`, and
  `gpu_tick_ns` does not apply. As under § 4.11, the percent usually
  decides on `mem`.

| Verdict | When |
|---|---|
| `slower` | the change is above the spread and at least the floor |
| `faster` | minus the change is above the spread and at least the floor |
| `noisy` | neither, and the spread is above 0 and at least the floor |
| `unchanged` | otherwise |

A `mem` measure has no speed, so its `slower` is `larger` and its
`faster` is `smaller`.

**The smallest change it would have called** (FLED-0149, asked for by
UT Ants and DOOM Ants) is the larger of the spread and the floor. A
change equal to the spread is not called; one above it and equal to the
floor is. By the table it is always the floor on an `unchanged` measure
and the spread on a `noisy` one, § 4.26's second look apart. So the text gives an `unchanged`
measure's spread beside it: a spread far under the floor means a lower
floor would find smaller changes. It decides no verdict. It is read from
these runs' own scatter, so it is no promise: a real slowdown of about
that size may be called in one compare and missed in the next. A
`too_few` entry has none. The text rounds it up to three places, so a
change left uncalled never prints as large.

So each measure is judged by its own spread (S16): a pass that moved
is found even when `frame/wall` is `noisy`. The floor stops a pass
whose runs happen not to overlap from counting as a change: between
two sets from one build, about one measure in five would, at two runs
a set.

**How often two sets from one build fail.** Simulated 2026-10-26: 25
measures, each with normal run-to-run noise, the default floor; refute
by simulating it. The noise is its standard deviation as a share of
the measure.

| Runs a set | Noise 1% | Noise 2% |
|---|---|---|
| 2 | 2.5% | 68% |
| 3 | 1.2% | 35% |
| 5 | 0% | 3% |

An engine whose measures vary by more than about 1% between runs
gives more runs a set, or a higher `--min-pct`.

**Many scenes multiply that rate** (Vestige). Each row above is one
compare of 25 measures. If scenes vary independently, the chance that
at least one of N scenes fails is 1 − (1 − p)^N. At 3 runs a set and
1% noise, that is 11% for 10 scenes and 52% for 60. No correction is
made. So § 4.14 counts the scenes and measures it judged, and a reader
weighs one `slower` among them.

**The command's verdict**, first match wins:

1. `inconclusive` (exit 2) when any run has dropped rows, no close
   line or a warm-up with no sure end (§ 4.24), or was taken under load, whatever the measures say (design:
   "nor a compare that uses them"). The first sentences name each such
   run with its drop count, or with each peak above its limit:
   "new-2 was taken under load: load.peak 0.41, above 0.25." Where
   `gpu_busy_pct.peak` is above its limit and the run names
   `gpu_busiest_other`, the sentence ends by naming it, quoted as a
   header string (§ 4.8), its `gpu_ms` printed as the peaks are: "new-2 was taken
   under load: gpu_busy_pct.peak 35, above 20; the busiest other
   program was kwin_wayland, 4120 ms of GPU time." `--json` gives it no
   field of its own; its `summary` holds the sentence.
2. `fail` (exit 1) when any measure is `slower` or `larger`.
3. `inconclusive` (exit 2) when the `frame/wall` median, or its min
   as above, is `noisy` in
   any segment kind with at least 100 frames with a `frame/wall` in
   every run (§ 4.9's `too_few_frames` bound). More runs a set do not
   help, since a range only widens as runs are added: steadier runs do,
   or `--settle` (§ 4.26). A shorter kind, such as a loading stretch, is noisy almost
   every time; the summary names the kinds this step skipped
   (Vestige). When every kind is that short, as in a phase workload
   (§ 4.4), none is skipped, and the summary says so (FLED-0137). The
   spread is the runs', so a kind of one frame a run still has one. It is also inconclusive when nothing was judged, every
   measure being in `unmatched`, with `--measure` or without it; with
   it, the summary names the kept measures (UT Ants). A compare never
   passes by judging nothing (ExperiRays). And it is inconclusive when
   a `:p99` measure has no entry judged, each being `too_few` or
   unmatched. The summary says which: a `too_few` one is cured by a
   longer run, an unmatched one, missing from some run, is not
   (FLED-0076; DOOM Ants, UT Ants, ExperiRays). A `too_few` entry beside a judged
   one, as in a short loading kind, is named in the summary with its
   fewest frames, and does not make the compare inconclusive, as a
   short kind does not for `frame/wall`.
4. `pass` (exit 0) otherwise. A `faster` or `smaller` measure is
   reported, and does not change the verdict. A `noisy` `mem` measure
   is reported too, and only `frame/wall` makes step 3 inconclusive.

**Warnings** (`warnings`, one sentence per code):

- § 4.9's, for each run, its message opening with the run's name.
  `measured` is the run's frames with a `frame/wall`.
- `not_interleaved` — every run of one set started (`started_utc`)
  before every run of the other, so drift over time reads as a change.
- `mixed_build` — a set's runs differ in `commit` or `dirty`.
- `override_unused`, above.
- `outlier_run` — one run stands apart from the rest of its set
  (FLED-0053). It is judged on the `frame/wall` statistic step 3
  judges alone, in each
  segment kind where that measure is `noisy`, since only it can make
  a compare inconclusive. A kind step 3 skips is judged too,
  so there the warning can come with a `pass` (DOOM Ants). A set's highest or lowest run is named when
  the set's range is at least the floor and dropping the run cuts the
  range by more than half. So no more than one run of a set is named,
  and never an end that two runs share. The message gives the run, its
  value and the range of the set's other runs, and says to re-run it.
  So each named run has its own sentence, where another warning has
  one per code, and under § 4.16 a base run is named once, not once
  per variant (DOOM Ants).
  The rule is the same for any number of runs: a set is often three,
  where quartiles say nothing. In a noisy set of three it names the
  end further from the middle run, unless the middle is exactly
  half-way.
- `noisy_run` — one run's own frame times scatter (FLED-0072). It is
  judged per run and segment kind, over the same `frame/wall` values
  as the kind's `frame/wall` median: the kind's segments pooled, and
  the application's frames unless `--all-frames`. A kind with at
  least 1000 values warns when more than 2 percent of them are over
  twice the kind's median. That is decided on the counts, never on a
  rounded share. The message names the run and the kind, gives both
  counts, the share in percent to two places, the median and the
  limit, and says to re-run it. The counts show a run just over the
  limit is over, where its share rounds to 2.00%. Each warning has its
  own sentence, and under § 4.16 a base run's is given once. A kind with fewer than 1000
  values is not judged, and its `noise` entry says so. The tail share
  is judged because a desktop holding the GPU adds a second group of
  slow frames, which the quartile spread misses until it is about a
  quarter of them (the three engines). The quartile spread is in the
  result and is not judged. A run under the limit was calm; that does
  not show the machine is (UT Ants).
- `min_far_below_median` — a run's value of a `:min` entry is under
  half its own median of the measure there, that median being above 0, as when a repeat skipped
  its work (Vestige, FLED-0137). Each run and kind has its own
  sentence, and under § 4.16 a base run's is given once.
- `load_differs` — the two sets' medians of `load.start` differ by more
  than 0.1.
- `gpu_busy_differs` — the two sets' medians of `gpu_busy_pct.start`
  differ by more than 10.
- `gpu_clock_differs` — the two sets' medians of `gpu_clock_mhz.end`
  differ by more than 5% of the old one. `end`, because a `start`
  is often the idle clock; the clock after the run's last frame shows
  the boost or throttling it ran at. An old median of 0, as from a driver
  reporting 0 MHz, warns on any other new median: one side's clock
  was not read, which is worth naming.

- `cpu_clock_differs` — the same for `cpu_clock_mhz.end`.
- `cpu_temp_differs` and `gpu_temp_differs` — the two sets' medians of
  `cpu_temp_c` or `gpu_temp_c` differ by more than 10 degrees. They
  are medians of `peak` when every run has one, and of `end`
  otherwise: a short run ends cooler than it ran (the engines).
- `governor_differs`, `turbo_differs`, `power_differs` and
  `sanitizers_differs` — the values of `cpu_governor`, `turbo`, `power`
  or `sanitizers` found among the old runs are not those found among
  the new. The same mix on both sides is no difference, and nor is
  the order of a `sanitizers` list. Values are compared whole; the
  message gives each side's as JSON, a long string cut short.

Each warning from `load_differs` on needs its field in every run; a
run without it gives none. Each message on medians gives both and the
limit, and names the key it judged. So two sides measured on
differently loaded, clocked, heated or set machines are named, even
when no run was under load. None of them refuses the compare: a
difference in a setting is a reason to look, and may be the thing
under test.

**Static-line diff** (UT Ants). The static line is flattened to dotted
keys (`pipelines.opaque.vs_invocations`); an array is one value. Each
key whose value is not the same in every run is listed with every
run's value, exactly as written; absent is null. The text prints the
first 20 and counts the rest.

**Opening sentences**, in order: one sentence naming every override
and its reason; with `--measure`, one naming the kept measures in the
order given ("Judging only gpu/trace and frame/gpu_span."); a refusal; each run's dropped rows, missing close
line or load; one per kind of warning; the verdict sentence, naming the slower
measure with the largest change in milliseconds, ties by percent (or
why it is inconclusive); the `larger` `mem` measure with the largest
change in MB, ties by percent, which is the verdict sentence when no
measure is `slower`; the segment kinds step 3 skipped, when
`frame/wall` is judged (DOOM Ants); the `frame/wall`
median per segment kind, old centre against new, and, where it is
`unchanged` or `noisy` and the figure is above 0, the smallest change
that would have been called. A refusal ends the
compare after its warning sentences; a file that cannot be read still
opens with the overrides. Then a table of every ms measure not `unchanged`, one of
every such `mem` measure in MB, a count of those that are and a table of
them, in ms and then in MB, each with its spread and smallest change, the
first 20 of each table and a count of the rest, with
`--measure` each run's values (below), then the static diff.

**Each run's values** (FLED-0031). With `--measure`, a table gives one
row per run, in the order old-1, old-2, …, new-1, …, and one column
per kept measure that was judged. Each cell is the run's value, as in
`old` and `new`, to three places. A `:p99` cell adds the run's frames
holding the measure: `12.345 (4210)`. A `too_few` entry has a column
too. It is listed in the table of measures not `unchanged`, its
verdict shown with the fewest frames any run holds, "too few, 412
frames", so a skipped entry is seen, never absent (Vestige). A column is headed
`category/name`, then ` p99` for a 99th percentile, the segment kind
when the judged named measures span more than one (UT Ants), and the depth when the name has more
than one. Columns that do not fit in 100 characters go into a further
table, which repeats the run column. A header too wide for one table
is cut to fit, as a measure's name is (Vestige). The JSON adds nothing for it: `old` and `new` hold the same values.

**Result:**

```json
{
  "runs": [{"name", "set", "path", "run_id", "commit", "dirty", "started_utc",
            "rows_dropped", "finished", "under_load",
            "noise": [{"segment_kind", "frames", "median", "over_twice", "share_pct",
                       "quartile_spread", "judged", "warns"}]}],
  "min_ms", "min_mb", "min_pct", "max_load", "max_gpu_busy", "named_measures",
  "measures": [{"segment_kind", "category", "name", "depth", "statistic", "unit",
                "old": [], "new": [], "old_frames": [], "new_frames": [],
                "old_medians": [], "new_medians": [],
                "old_centre", "new_centre",
                "change", "change_pct", "spread", "floor", "smallest_change",
                "verdict", "suffixed"}],
  "unmatched": [{"segment_kind", "category", "name", "depth", "statistic", "unit",
                 "present_in": []}],
  "static_diff": [{"key", "values": {}}],
  "refused": [{"field", "values": {}}]
}
```

`under_load` lists each peak above its limit, `load.peak` and then
`gpu_busy_pct.peak`, and is empty for a run not under load.
`noise` has one entry per segment kind holding a `frame/wall`, in kind
order, as `noisy_run` judges it: `frames` values, their `median` in
ms, `over_twice` of them over twice it, `share_pct` that count over
`frames` in percent to two places, `quartile_spread` the 75th
percentile less the 25th over the median, by nearest rank (§ 4.8), to
three places, `judged` false under 1000 frames, and `warns` true where
`noisy_run` warns. `share_pct` is for display: a script deciding
`share_pct > 2` misses a run that shows 2.0 and warns, so it reads
`warns` (Vestige). A median is never 0, since every `frame/wall` is
above zero (§ 4.4).
`named_measures` lists `--measure`'s names in the order given, a
suffix included, and is empty without it. A measure's `suffixed` is
true when a `--measure` named its statistic with a suffix (DOOM Ants). `old_frames` and
`new_frames` give each run's frames holding the measure, in run order.
`verdict` is the table's, or `too_few`. `smallest_change` is the larger
of `spread` and `floor`, or null when `verdict` is `too_few`.
`old_medians` and `new_medians`, on a `min` entry only, give each run's
median of the measure, in run order.
`statistic` is `median`, `p99` or `min`; `unit` is `ms` or `MB`, as under
§ 4.11; `old` and `new` list the runs' values in run order; `change_pct` is the change over the old centre's size,
in percent to two places, or null when the old centre is 0; `values`
maps run names to values. Measures are ranked by segment kind, then
`frame` measures in § 4.8's `frame_times` order, then `cpu`, then
`gpu`, then `mem`, each by old centre, largest first. A refused compare gives only
`runs` and `refused`; one refused for a named measure no run has gives
only `runs` and `named_measures` (Vestige).

### 4.11 Bisect verdicts

FLED-0009 builds this (S17). Reviewed by the three engines 2026-10-26;
their changes are folded in.

```
bisect --tested FILE… --measure CATEGORY/NAME (--kind KIND | --segment KIND:ID | --unsegmented)
       [--statistic median|p99|min] [--depth D] [--override FIELD=REASON]… [--skip-straddle] [--warmup-s S] [--all-frames]
       (--bad-above X | --good FILE… --bad FILE… [--min-ms M | --min-mb M] [--min-pct P])
bisect --dry-run VALUE   with the same measure and mode flags, and no --tested
```

`--tested FILE…` are the runs of the commit under test, named
`tested-1`, … in the order given; the references are `good-1`, … and
`bad-1`, …. Every list of files follows its own flag, so a file cannot
join the wrong set: a bare file after `--bad b1 b2 b3` would otherwise
be a fourth bad run (UT Ants). Warnings and sentences use these names,
never the path.

**Exit codes** are `git bisect run`'s (docs/design.md § Exit codes):
0 good, 1 bad, 125 skip this commit, 128 stop the bisect. `git bisect
run` reads 0 as good and every code from 1 to 127 except 125 as bad.
So on a bisect command line, one whose first argument not starting
with `-` is `bisect`, every other outcome is 128 (DOOM Ants). The
options before the command take no value, so that first argument is
always the command.

- a bad argument;
- `--help`, `-h` and `--version`, which exit 0 elsewhere, and
  `--selftest`, which is not a bisect;
- an error anywhere in the analyser, from reading the arguments to
  printing the result, which would otherwise exit 1;
- a write to standard output that fails, such as a pipe closed early
  or a full disk, which Python would end with 120 (UT Ants, DOOM Ants).

A bad argument or an error inside the analyser is reported on standard
error alone; standard output holds nothing, with or without `--json`.
A standard output closed before the start is not a failed write: no
one asked for the sentences, so they are dropped, and the exit code is
the verdict's (DOOM Ants).

A Python older than 3.10 is one sentence on standard error, exit 3, and
128 on a bisect command line.

Not covered: a failure before the analyser's own code runs, such as a
missing `python3` or a broken archive. A shell exits 127
when it cannot find `python3`, which reads as bad; the Linux launcher
exits 128 there, and both launchers do for a missing analyser. Running the dry run
below by hand first shows these.

A script builds, runs the benchmark, then calls `bisect`. A build that
fails skips. The run files are deleted first, so a benchmark that
writes nothing skips too, rather than leaving the last commit's files
to be judged. Three tested runs, as here, give a steadier value; one is
allowed.

```
git bisect run sh -c 'make || exit 125; rm -f t1.csv t2.csv t3.csv; for i in 1 2 3; do ./bench --out t$i.csv; done; python3 -I frameledger.pyz bisect --tested t1.csv t2.csv t3.csv --measure gpu/opaque --kind view --good g1.csv g2.csv g3.csv --bad b1.csv b2.csv b3.csv'
```

**The measure** is one of § 4.10's, or a `mem` row (Vestige):

- `--measure` splits at its first `/`: `frame/wall`, `frame/cpu_span`,
  `frame/gpu_span`, a `cpu` or `gpu` pass (remainders included), or a
  `mem` name such as `mem/gpu_mb`. Any other category, any other frame
  measure, `frame/shown_interval` included, is 128.
- **Which frames**, exactly one of: `--kind KIND`, the frames of that
  segment kind (S2); `--segment KIND:ID`, the frames of that one
  segment, so a slowdown in one camera view is not pooled away (UT
  Ants); `--unsegmented`, frames with no segment. A frame's segment is
  § 4.8's. A `KIND` holding `:`, or a `--segment` without both parts,
  is 128, since it would skip every commit (Vestige, DOOM Ants). So is
  an empty `KIND`.
- `--statistic` is `median`, the default, `p99` or `min`, as § 4.10's
  `:median`, `:p99` and `:min` judge them (FLED-0076, FLED-0137).
  `p99` or `min` on a `mem` measure is 128.
- `--depth D` picks the measure's depth; on a frame measure, which has
  no depth to pick, it is 128 (Vestige, UT Ants). Without it, the
  references must have the name at one and the same depth, or 128,
  naming each run's depths: a name at two depths in one run, in
  different frames, or at another depth in another reference (Vestige,
  DOOM Ants). A tested commit whose runs have it at another depth from
  the references, at two depths, or at different depths from each
  other, skips (125): one restructured commit must not end the search
  (FLED-0020, UT Ants). A pass is never judged against itself at
  another depth either way.
- **A run's value** is § 4.10's: the measure's median, or its 99th
  percentile, over the chosen frames that have it. A `mem`
  measure's value is the median of its rows in the chosen frames. That
  median is `report`'s nearest rank, the lower middle of an even count,
  not a set's centre below.
  Values and thresholds are in the measure's unit: ms, or MB for `mem`.
- **The tested value** is the tested runs' centre, as § 4.10 defines
  it.
- **Arithmetic is exact**, in fractions, as § 4.10's. Sentences and
  JSON give values exactly too, every one a finite decimal, and
  sentences print at least three places, so "10.0005 ms, above 10.000
  ms" shows why it is bad.

**The runs must match.** Every run, tested and reference, is held
against every other on § 4.10's compare-blocking fields, as its
refusals are, in both modes; a file given twice in one set is 128, as
there; and one run alone is held against nothing: tested runs of one commit that differ in
`scene` would be judged silently otherwise (DOOM Ants). A mismatch is
128, and the sentence names each field, the runs' values and the
`--override` that would allow it. `--override` and its
`override_unused` warning are § 4.10's.

**Threshold mode.** `--bad-above X`: bad when the tested value is above
`X`, good when it is `X` or less. `X` has at most three decimal places
and is below 1000000000. `--min-ms`, `--min-mb` and `--min-pct` are 128
here, since none of them would change anything.

**Reference mode.** `--good FILE…` and `--bad FILE…`: runs of a
known-good and a known-bad commit. Bad when the tested value is above
the **midpoint** of the good and bad centres, good when it is at the
midpoint or below. Before any tested run is read, each of these is 128:

- a reference set of fewer than three runs: one run has no spread, as
  under § 4.10, and one noisy reference would move the midpoint for
  every commit (Vestige, DOOM Ants);
- a reference with dropped rows, no close line, a warm-up with no sure
  end (§ 4.24), a breach, or that cannot be read ("a broken reference file", docs/design.md), named as
  `good-2` and with its reason, not its path;
- a reference without the measure;
- under `--statistic p99`, a reference holding the measure in fewer
  than 1000 of the chosen frames, as § 4.10's `too_few`;
- a bad centre that is not **slower** than the good one, as § 4.10
  judges a measure, with the good runs as old: above the spread and at
  least the floor. A bad centre below the good one is reported as
  references the wrong way round; one equal to it or above it but not
  slower, as references that do not separate;
- a reference on the wrong side of the midpoint: a good run above it,
  or a bad run at it or below (Vestige). Otherwise a good run could
  itself be judged bad, and nothing later in the bisect would show it.

**The floor** is § 4.10's: the larger of `--min-ms` (default 0.050) and
`--min-pct` (default 3) percent of the good centre, and for a `gpu`
pass, `gpu_remainder` and `frame/gpu_span` at least the largest
`gpu_tick_ns` among the references. For a `mem` measure, `--min-mb`
(default 1.000, as Vestige's `perf_gate.py`) stands in for `--min-ms`,
and `gpu_tick_ns` does not apply. `--min-mb` on a ms measure, or
`--min-ms` on a `mem` one, is 128: a floor in the wrong unit would
silently do nothing. So is any of the three outside § 4.10's range. On `mem` the percent usually decides: 3 percent of
500 MB is 15 MB, so `--min-mb 1` matters only with a lower `--min-pct`.

**Tested runs on both sides of the line.** With two or more tested
runs, they straddle when one run's value is above the line (`X` or the
midpoint) and another's is at it or below. By default the centre still
decides, and the warning `tested_straddle` names each run's value, so a
verdict near the line leaves a trace in the bisect log. More tested
runs straddle more often, so a default skip would punish the steadier
setup, and a gradual slowdown would end in a range rather than a
commit (UT Ants, DOOM Ants). `--skip-straddle` skips (125) instead, for
an engine that prefers a visible skip to a silent wrong turn
(Vestige). One tested run cannot straddle. `--skip-straddle` with
`--dry-run` is 128, since a dry run has no tested runs.

**Skip (125).** Each of these makes the tested commit untestable,
whatever its value: a tested file that is missing, cannot be read or
breaks the format (UT Ants); a tested run with dropped rows, no close
line or a warm-up with no sure end (§ 4.24; docs/design.md: "nor a compare that uses them"); a tested run
without the measure in the chosen frames; tested runs at another
depth, as above; and under `--statistic p99`, a tested run holding it
in fewer than 1000 of them, since a longer run cures it (FLED-0076).
The depth is settled before the frames are counted, since they are
counted at it, so a commit both short and at two depths skips as
`depth` (Vestige). An empty file, the commonest remains of a crashed
benchmark, is one that breaks the format. Each
such run has its own sentence naming it and why. For a missing
measure it also names the segment kinds the run has, or with
`--segment` its segments, so a wrong `--kind` shows on the first skip.
For a depth it names the measure, each tested run's depths and the
references', and says `--depth D` judges such commits, so a range
crossing a re-nested pass shows the way through (DOOM Ants, UT Ants).

**Dry run.** `--dry-run VALUE` judges `VALUE` as the tested value, in
the measure's unit, with at most three decimal places, and reads no
tested file. With references, every reference check above runs, and
an override no reference needs warns `override_unused`. It
exits with the code the value would get: 0, 1, or 128 when a check
fails. Its verdict sentence opens "Dry run:", so a `--dry-run` left in
a bisect script shows why every commit gets one answer (DOOM Ants). Run
it by hand with a value from each side before `git bisect run`: it is
the guard against an inverted verdict.

**Warnings**: § 4.9's for each tested run, its message opening with the
run's name; `override_unused`; `dirty_build`, for a tested run with
`dirty` true, which may not be the commit under test (Vestige);
`under_load`, for a tested run above § 4.10's default `--max-load` or
`--max-gpu-busy`, giving each peak and its limit (a skip instead would
stop a bisect on a busy machine: the three engines); and
`tested_straddle`, above. A warning never changes the exit code.

**Opening sentences**, in order: one naming every override and its
reason; why the bisect stops, then "The bisect stops (exit 128)."; each
tested run's dropped rows or missing
close line, or why it skips; one per kind of warning; the verdict
sentence. That sentence gives the tested value, the threshold or the
midpoint with both references' centres, and the exit code: "gpu/opaque
median in view segments is 12.300 ms, above the midpoint of 11.150 ms
between the good runs' 10.000 ms and the bad runs' 12.300 ms: bad
(exit 1)."

**Result.** The verdict is `good`, `bad`, `skip` or `stop`.

```json
{
  "measure": {"segment_kind", "segment", "category", "name", "depth", "statistic", "unit"},
  "dry_run": false,
  "runs": [{"name", "set", "path", "run_id", "commit", "dirty", "started_utc",
            "rows_dropped", "finished", "under_load", "value"}],
  "value", "bad_above",
  "references": {"good_centre", "bad_centre", "spread", "floor"},
  "refused": [{"field", "values": {}}],
  "skip_reason": "unreadable | incomplete | missing | depth | short | straddle"
}
```

`segment` is the `--segment` given, or null; `segment_kind` is its
kind, or `--kind`'s, or null for `--unsegmented`. `set` is `tested`,
`good` or `bad`. A run is listed as § 4.10 lists one; a run that could
not be read, or that breaks the format, has a short entry: its `name`,
`set` and `path`, and null for the rest. `unit` is `ms` or `MB`. `value` is the tested value, or
the dry run's `VALUE`; null on `skip` and `stop`. A run's own `value` is
null when it has none. `bad_above` is `X` or the midpoint. `references`
is null in threshold mode. `skip_reason` names the first skip class
that applied, in the order listed under Skip (125), with `straddle`
last; null unless the verdict is `skip`. git bisect runs one commit at a
time, so a caller counting depth skips apart from missing measures
counts this field (Vestige).

### 4.12 Pass budgets

FLED-0010 builds this (S12). Reviewed by the three engines 2026-10-29;
their changes are folded in. FLED-0077 adds a frame's CPU and GPU
spans.

```
budget FILE --budgets BUDGETS [--warmup-s S] [--all-frames]
```

Exit codes are § 4.7's ladder: 0 every budget holds; 1 a pass is over
budget; 2 inconclusive; 3 an error in either file.

**The budget file** is UTF-8 CSV, as § 4.1's: LF or CRLF, `.` as the
decimal point, fields quoted CSV-style. A blank line is skipped
(Vestige). A byte-order mark at its start is skipped, and a writer
puts none (FLED-0040).

```
# frameledger-budget {"schema":1,"match":{"tier":"high"}}   line 1, required
category,name,kind,depth,statistic,limit_ms           column line, required
gpu,ssao,view,0,p99,2.000                             one budget per line
cpu,cpu_remainder,*,,median,1.500
frame,gpu_span,*,,p99,16.667
# any later line beginning # is a comment
```

| Column | Rule |
|---|---|
| `category` | `cpu` or `gpu` for a pass; `frame` for a frame span |
| `name` | a pass name, as § 4.4's, `cpu_remainder` and `gpu_remainder` included; under `frame`, `cpu_span` or `gpu_span` |
| `kind` | a segment kind; `*` for every kind in the run, frames with no segment included, each judged apart; empty for frames with no segment |
| `depth` | an integer from 0, at most nine digits, or empty; empty under `frame` |
| `statistic` | `median` or `p99` |
| `limit_ms` | 0.001 to 999999999.999, at most three places |

- **A budget's value is `report`'s figure**: the pass's median or 99th
  percentile over the frames of its kind that have it, as § 4.8
  defines `passes`, less any warm-up. A frame without its category's
  span is left out, never counted as 0 (INV-5). Values and limits are exact thousandths.
- **A pass is over budget** when its value is greater than the limit.
  Equal holds. A single frame never breaches: the statistic is over
  the run (DOOM Ants, DOOM-0502).
- **A pass budget is not a frame-time budget.** With frames in
  flight, two frames' passes overlap, so a frame's pass limits need not
  add up to its frame time. `floor` judges frame time (DOOM Ants).
- **A frame span's budget** (FLED-0077). `frame,cpu_span` and
  `frame,gpu_span` judge a frame's whole CPU or GPU span: its median or
  99th percentile over the frames of its kind that have it, as § 4.8's
  `frame_times` gives them, less any warm-up. Every rule here holds for
  a span as for a pass, generated frames left out unless
  `--all-frames` (§ 4.20). A `gpu_span` p99 limit of 16.667 says whether
  the GPU alone fits a 60 FPS frame, which `floor`'s `frame/wall`
  cannot separate (Vestige). A span is not frame time either: `floor`
  judges that. So `frame,wall` is exit 3, naming `floor`, as is any
  other `frame` name, and a depth on a `frame` line (Vestige, UT Ants,
  DOOM Ants).
- **A span has no depth.** A `frame` line matches the run's
  `frame/cpu_span` or `frame/gpu_span` rows whatever depth they carry,
  so the empty-depth rule below has nothing to resolve (Vestige, DOOM
  Ants). `frames` counts the frames holding the span, which for
  `gpu_span` can be fewer than hold `cpu_span`, and
  `budget_few_frames` counts the same (Vestige). The sentence names a
  span as `report` does: "frame/gpu_span p99 in view segments is
  17.100 ms, over its 16.667 ms budget." (DOOM Ants)
- **`*` takes every kind**, a warm-up kind too. A run with one names
  its kinds instead of using `*` (DOOM Ants).
- **A named kind replaces `*`** for that kind, on a line with the same
  `category`, `name` and `statistic`, at the same depth once an empty
  depth is resolved (UT Ants, Vestige). `gpu,ssao,*,,p99,2.000` with
  `gpu,ssao,view,0,p99,3.000` judges view at 3.000 and every other kind
  at 2.000, when `ssao` is at depth 0. A named line resolves its depth
  in its own kind; a `*` line in the kinds it still judges. Named lines
  at two depths of one kind each take their own depth (DOOM Ants, UT
  Ants). Two lines that resolve to one pass, kind, depth and statistic
  are exit 3, naming both.
- **`match`**, optional, names § 4.2's compare-blocking fields and the
  values the budgets were set for (UT Ants). The run's values must
  match as § 4.10's refusals match runs: numbers by value, `inputs` as
  `name` and `hash` pairs in any order. There is no tolerance: copy
  each value as the run's header writes it, since `0.667` does not
  match `0.6667` (UT Ants). A field the run leaves out does not match. A mismatch is exit 3, naming each field with both values.
- **`--warmup-s S`**, default 0, leaves out frames ending before S
  seconds, on § 4.7's timeline, as `floor` does (Vestige). At 0 every
  value is `report`'s (UT Ants, DOOM Ants); at 2 the frames judged are
  `floor`'s. Above 0, a hole in the frame numbers or a frame other
  than the last with no `frame/wall` makes the verdict inconclusive:
  the frames after it cannot be placed. A pass over budget still
  fails, as under § 4.7: past a hole the ends come too early, so a frame
  placed after the warm-up truly ended after it. When no frame ends
  after the warm-up, one sentence says so in place of one per unmatched
  budget: the run is too short, not the file wrong (UT Ants). A
  negative `S`, or one of 1000000000 or more, is exit 3, as under
  § 4.7.
- **An empty `depth`** needs the name at one depth in the frames
  judged, as § 4.11's `--depth`; at two it is exit 3, naming the pass
  and both depths (Vestige).
- **A budget nothing matches** is never a pass: a renamed pass would
  otherwise hold its budget forever. A `kind` not in the run, a pass
  or span in no frame of its kind, or a `*` line's in no frame at all,
  such as `frame,gpu_span` on a capture without `MsGPUBusy`, is listed
  in `unmatched` and named in a sentence. It makes the verdict
  inconclusive; it is not a warning. The pass is in none of those
  frames, so a re-run gives the same: the fix is in the budget file or
  the engine (Vestige).
- **Dropped rows or no close line** make the verdict inconclusive: the
  frames judged may be missing their costliest rows.
- **A pass over budget fails regardless** of either, as § 4.7's frame
  check does: its value is over the frames that were measured.
- **`budget_few_frames`** warns when a `p99` budget is judged over
  fewer than 100 frames: below that, the nearest-rank 99th percentile
  is the slowest frame. § 4.9's warnings are given too, and § 4.11's
  `under_load`. A warning never changes a verdict.
- **Exit 3** for the budget file: no header or a `schema` other than
  1, a `match` key that is not a compare-blocking field or a value
  breaking § 4.2's rule for that field (Vestige), a different
  column line, a value breaking its column's rule, a `frame` line
  naming anything but `cpu_span` or `gpu_span` or giving a depth, no
  budget line, or
  two lines with the same `category`, `name`, `kind`, `depth` and `statistic`. The
  summary names the budget file's line. For the run file, as
  `report`'s.

**Text** opens with § 4.8's warning sentences, then one sentence per
pass over budget, most milliseconds over first, then one per unmatched
budget:
"gpu/ssao p99 in view segments is 2.310 ms, over its 2.000 ms
budget." Then the verdict, and a table of every
budget judged.

**Result.** The verdict is `pass`, `fail`, `inconclusive` or `error`.

```json
{
  "budgets": [{"line", "category", "name", "segment_kind", "depth",
               "statistic", "limit_ms", "value_ms", "over_ms", "frames", "over"}],
  "unmatched": [{"line", "category", "name", "segment_kind", "depth", "statistic"}],
  "warmup_s", "rows_dropped", "finished"
}
```

`over_ms` is `value_ms` minus `limit_ms`, exactly; negative when the
budget holds (DOOM Ants, UT Ants). The sentences rank by it.
`category` is `frame` for a span, whose `depth` is null.
`segment_kind` in `unmatched` is the line's `kind`: `*`, a kind, or
null for an empty one.

`budgets` holds one entry per budget line and kind judged, in the
file's order, then § 4.8's kind order. `line` is the budget file's
line. A `*` line gives one entry per kind the pass appears in, except
a kind a named line replaces.

### 4.13 Surveying many runs

FLED-0012 builds this (S9, S19). The design was agreed with the three
engines 2026-11-04.

```
survey FILE… (--fps N | --budget-ms B) [--warmup-s S] [--allow-frames K] [--all-frames]
```

Exit 0 when every run is judged and none is flagged; 1 when a run is
flagged; 2 when none is flagged but a run is unjudged or its frame
check is inconclusive, so a crashed map never reads as clean (DOOM
Ants, UT Ants, Vestige); 3 for a bad flag. Defaults and limits are
`floor`'s, § 4.7: `--warmup-s 2`, `--allow-frames 0`, the budget
`--budget-ms` or 1000/`--fps` rounded up to three places, and the same
exit-3 bounds on each.

- **Each run is judged on its own**, in the order given. A file that
  cannot be read or breaks the format is listed as unjudged, with the
  reason and its first breach's line, and the survey goes on: one
  crashed benchmark must not hide the other maps.
- **The frames judged are `floor`'s**: those ending at or after the
  warm-up on § 4.7's timeline. A frame carrying `event/cut` is judged,
  as under § 4.7. So survey and `floor` give one answer on one file
  (Vestige, DOOM Ants).
- **The flag is `floor`'s single-frame check**, § 4.7, exactly: a run
  is flagged when more of its judged frames are over the budget than
  `--allow-frames`. It is inconclusive, unless flagged, on § 4.7's
  grounds: dropped rows, no close line, a hole, a frame other than the
  last with no `frame/wall`, or no frame after the warm-up. **The
  per-second window check is not run**, and the text says so, so a run
  not flagged is never read as one that passes `floor` (Vestige).
- **A flagged run names its slowest frame over the budget**: its
  frame number, segment, `frame/wall`, and `top_pass` as § 4.8's
  `worst_frames` gives it. That is S9's costliest pass. It points at
  the frame that set the flag, whichever kind holds it (Vestige).
- **The rank** is over segment kinds with at least 100 judged frames,
  as § 4.10's fewest; a shorter kind would rank on one hitch, since its
  nearest-rank 99th percentile is its slowest frame (Vestige). For each
  kind, `frame/wall`'s median and 99th percentile over its judged
  frames. A run's worst kind has the highest 99th percentile, ties by
  median, then name; its worst segment is that kind's segment with the
  highest 99th percentile, ties by median, then segment compared as
  text, so `view:10` before `view:2` (UT Ants).
  Runs rank by their worst kind's 99th percentile, slowest first, ties
  by its median, then the order given. A run with no kind of 100
  judged frames, or unjudged, has no rank and is listed after the
  ranked runs, in the order given. Every kind is listed with its
  figures, ranked or not.
- **The rank and the flag answer different questions** (UT Ants). A
  run can rank first and pass, its frames slow but under the budget,
  or be flagged by one frame with a low 99th percentile, or by a kind
  too short to rank.
- **§ 4.9's warnings** are given per run, each message opening with
  the run's path.
- **Each file is read once, and let go before the next**, so memory
  grows with the largest file, not with the survey. A million-row file
  took 10.3 s and peaked at 636 MB (2026-11-04, at a load average of
  11; refute by timing `survey` on a generated million-row file), inside
  S19's minute.

**Text** opens with one sentence per flagged run, in rank order, those
with no rank after the ranked in the order given (UT Ants), then one
per inconclusive or unjudged run, then each run's warnings, then
the verdict:
"maps/e1m2.csv is flagged: 3 frames after the 2 s warm-up are over the
16.667 ms budget, the slowest frame 812 in view:3 at 41.200 ms (top
pass gpu/opaque); floor's per-second check was not run." Then a table
of every run: rank, file, worst segment, median, p99, frames over
budget and verdict, within 100 columns. A file name too long for its
column is cut from the left, keeping its end, and opens with `…` to
show the cut (Vestige). Where two or more files are all in one
directory, the heading names it once, "Runs, slowest first, each file
in runs/:", and each row shows the path after it, so the column is not
spent on what every row shares (DOOM Ants). The directory is read from
the paths as given, up to their last shared `/` or `\`; a lone `/` or
`./` is not one. The sentences above the table and `--json` keep whole paths.

**Result.** The verdict is `fail` when a run is flagged;
`inconclusive` when none is but a run is unjudged or inconclusive;
`pass` when every run is judged and none is flagged, which is not
`floor`'s pass, since the window check is not run (UT Ants); or
`error` for a bad flag. They are exits 1, 2, 0 and 3.

```json
{
  "runs": [{"path", "run_id", "verdict", "reason", "rank",
            "worst_kind", "worst_segment", "median_ms", "p99_ms",
            "frames_over_budget", "slowest_over",
            "kinds": [{"segment_kind", "median_ms", "p99_ms", "frames", "ranked"}],
            "warnings": [{"code", "message"}]}],
  "budget_ms", "warmup_s", "allowed"
}
```

A run's `verdict` is `flagged`, `clean`, `inconclusive` or
`unjudged`. `reason` says why a run is inconclusive or unjudged, and
is null otherwise. `rank` counts from 1, or is null. `median_ms` and
`p99_ms` are the worst kind's; with no rank, they and `worst_kind` and
`worst_segment` are null. `slowest_over` is `{"frame", "segment",
"wall_ms", "top_pass"}`, or null when no judged frame is over the
budget. `runs` is in rank order, then the unranked in the order given.
The path is in the result and the text, since a survey names its
files; a run's own figures still name no line number.

### 4.14 Comparing surveys

FLED-0013 builds this (S15). The design was agreed with the three
engines 2026-11-04.

```
compare --by-scene --old FILE… --new FILE… [--override FIELD=REASON]… [--min-ms M] [--min-mb M] [--min-pct P] [--max-load L] [--max-gpu-busy P] [--measure CATEGORY/NAME[:median|:p99]]… [--warmup-s S] [--all-frames]
```

The flags are § 4.10's, with its defaults and bounds.

- **A scene is the header's `scene` field**, matched exactly as text.
  `scene` is required (§ 4.2), so a file without it breaks the format.
  A file that cannot be read, breaks the format, or has an empty
  `scene` is listed as unread with its reason, and the rest go on.
- **Each scene is judged as § 4.10 judges one compare**: its old runs
  against its new, with the same names, refusals, measures, judging,
  verdict and warnings, `not_interleaved` included. `scene` cannot
  refuse, since it is the same in every run of a scene. Every other
  compare-blocking field still refuses, and each `--override` applies
  to every scene.
- **A scene is unjudged, and the others go on** (all three engines),
  when it has no old runs or no new runs, naming the side it lacks
  ("e2m2: no new runs"; DOOM Ants), when a side has fewer than three
  runs, when it refuses, or when its runs hold a `must_match` value no
  two can be compared on (§ 4.2). One broken map must not hide a slowdown on
  another. The scenes need not be the same in both sets: a subset
  judged before a release leaves the others unjudged (DOOM Ants).
- **A scene's runs are read when it is judged, and let go after**, so
  memory grows with the largest scene, not with the survey.
- **A failing scene names its verdict measure**: § 4.10's measure
  named in the verdict sentence, the slower one with the largest
  change in ms, or else the larger `mem` one in MB. Within that
  measure's segment kind, it also names the segment whose centre
  changed most, new minus old, ties by segment compared as text (UT
  Ants). A segment's value in a run is the measure taken over that
  segment's frames alone. Its centre on each side is § 4.10's, over the
  runs that have the segment, and a segment missing from every run of
  one side is not named. This points at where to look. It judges
  nothing.
- **Failing scenes are ranked**: those with a slower measure first, by
  its change in ms, largest first, then those with only a larger
  `mem` measure, by its change in MB; ties by percent, then scene name.
- **`override_unused`** is given once, when the field differs in no
  scene.
- **`--measure`** keeps the same measures in every scene. A named
  measure is exit 3 only when no scene's runs have it (step 2). A scene
  whose kept measures are all unmatched is inconclusive, as § 4.10's
  step 3 makes a compare (Vestige). A scene none of whose runs has
  any named measure is unjudged, "none of its runs has a named
  measure", and the command's step 4 passes over it: naming
  `gpu/water` must not make every scene without water inconclusive
  (Vestige). The text gives no per-run table; each scene's `compare`
  holds the values.

**The command's verdict**, first match wins:

1. `error` (exit 3) for a bad flag, as § 4.10.
2. `error` (exit 3) when no scene could be judged: every scene is
   unjudged, or every file is unread. It is almost always a mistake in
   the setup, such as a wrong folder or a GPU differing in every file
   (UT Ants). The opening sentence says so plainly: "No scene could be
   judged:", then each scene's reason and each unread file's (DOOM
   Ants, Vestige). It is also `error`, checked first, when a named
   measure is in no scene's runs, a refused scene's runs included, as
   § 4.16 counts a refused variant's. Then the text is only the overrides
   sentence and § 4.10's sentence naming it, and the result is only
   `named_measures`, every name given, as for a plain compare (UT Ants,
   DOOM Ants). When some file or some scene's runs went unread, the
   sentence says "No run read has" (DOOM Ants). A scene unjudged for
   lacking runs still has its names counted.
3. `fail` (exit 1) when any scene fails.
4. `inconclusive` (exit 2) when any scene is inconclusive or unjudged,
   or any file is unread. A scene unjudged for having none of the
   named measures does not count here.
5. `pass` (exit 0) otherwise.

So a scene that is inconclusive under § 4.10, for dropped rows, say,
counts as judged.

**Text** opens with the overrides sentence, as § 4.10; then one
sentence per failing scene, in rank order: "e1m2 is slower: the
gpu/opaque median in view rose from 3.100 to 3.512 ms, most in
view:3." Then one per inconclusive scene with § 4.10's reason, each run
taken under load in § 4.10's words, one per
unjudged scene with its reason, one per unread file with its path and
reason, and each scene's warnings, opening with the scene's name.
Then one sentence counting what was judged: "Judged 8 scenes and 412
measures; with this many, a slower measure can be chance (§ 4.10)."
Then a table of every scene: rank, scene, verdict, measure, change and
segment, within 100 columns, cut as § 4.13 cuts a file name.

**Result.**

```json
{
  "scenes": [{"scene", "verdict", "reason", "rank",
              "measure", "segment", "compare"}],
  "unread": [{"path", "set", "reason"}],
  "judged": {"scenes", "measures"},
  "min_ms", "min_mb", "min_pct", "overrides"
}
```

A scene's `verdict` is `fail`, `inconclusive`, `pass` or `unjudged`.
`reason` says why a scene is inconclusive or unjudged, and is null
otherwise. `rank` counts from 1 over failing scenes, or is null.
`measure` is the verdict measure's entry from `compare`'s `measures`,
or null. `segment` is the segment named, or null. `compare` is
§ 4.10's result for the scene, or null when the scene is unjudged for
lacking runs or for a file whose scene changed after it was first read; a
refused scene's is § 4.10's refused result, and a scene with none of
the named measures has its full result.
`judged.scenes` counts the scenes not unjudged; `judged.measures` sums
the measures each of them judged. `scenes` lists failing scenes in
rank order, then the others by scene name. `set` is `old` or `new`.

### 4.15 Alternating runs

FLED-0029 builds this (S21). The engine still times each frame and
writes each run file; this command only starts the engine's command
for each run, in turn, and then compares what they wrote.

```
alternate --old CMD --new CMD --out DIR [--runs N] [--warmup W] [--override FIELD=REASON]… [--min-ms M] [--min-mb M] [--min-pct P] [--max-load L] [--max-gpu-busy P] [--measure CATEGORY/NAME[:median|:p99]]… [--warmup-s S] [--all-frames]
```

The compare flags are § 4.10's, with its defaults and bounds.
`--base` and `--variant` run named variants, § 4.16. `--baseline`
takes the place of `--old`, § 4.17.
A `--measure` name is checked for its form before any command starts,
but whether a run has it only after every run has finished: names come
from the runs (Vestige). The run files stay, for `compare` to re-read.
`--runs` is the number of runs a side: default 5, from 3 to 100, or
exit 3. Five, because § 4.10's table gives 3% false changes at five
runs a set and 35% at three, both at 2% noise.

- **`{run}` is the placeholder.** Each `CMD` must hold it at least
  once, or exit 3. Before each run, every `{run}` in that side's
  command is replaced by the run's own file: `DIR/old-1.csv`,
  `DIR/new-1.csv`, `DIR/new-2.csv`, …, as an absolute path. So no run
  overwrites another (DOOM Ants, Vestige). The command writes its run
  file there, for example `--frame-log={run}`.
- **Runs go in pairs, each pair one run a side**: old first in odd
  pairs, new first in even ones. So the order is old-1, new-1, new-2,
  old-2, old-3, new-3, …, each command finishing before the next
  starts. A steady drift over time then cancels over every two pairs;
  in plain alternation each new run would come one step after its old
  partner, and the drift would read as a change (UT Ants, Vestige).
- **`--warmup W` runs W untimed runs a side first**, default 0, from 0
  to 10, or exit 3. They alternate, old first: `old-warmup-1`,
  `new-warmup-1`, …, each into its own file. They fail as any run does
  and are never compared. One a side takes a cold cache's cost off
  the first compared runs (UT Ants, Vestige).
- **Each command runs through the platform's shell**: `/bin/sh` on
  Linux and macOS, `cmd.exe` on Windows, in the current directory. Its
  standard output and standard error go to this command's standard
  error, so `--json` output is never mixed with the engine's. Before
  each run, one line on standard error names it, counting warm-ups:
  "alternate: running new-2 (3 of 10)".
- **`DIR` must exist, and its absolute path may hold only ASCII
  letters, digits, and `.` `_` `-` `/` `:`, and on Windows `\` and
  `~`**, or exit 3. `/bin/sh` reads a backslash as an escape and a
  leading `~` as home, so only Windows allows them; the filled path then
  needs no quoting in either shell. A space is refused;
  pick a folder without one. This limits `DIR` only; the rest of a
  command may hold anything its shell accepts (UT Ants).
- **No run file is ever overwritten.** If any of the run files,
  warm-ups included, already exists in `DIR`, exit 3 before any
  command starts, naming the file.
- **Setup errors run nothing.** Every exit 3 above is found before the
  first command starts.

**A run that fails stops the rest**, exit 3, verdict `error`, and
nothing is compared. A run fails when its command cannot be started
(the system will not start its shell, as when it is out of processes),
exits with a code other than 0, is killed by a signal, or exits 0 and
leaves no file at its path. Setup has already made sure no file was
there before. On Linux and macOS a run also fails when its command exits 0 but a
process it started is still running 2 seconds later, since that
process would overlap the next run (UT Ants). On Linux a group holding
only ended processes nobody has collected has ended. The 2 seconds let a
headless display finish tearing down (DOOM Ants).
Stopping `alternate` with SIGINT (Ctrl-C), SIGTERM (`kill`,
`timeout`, a service manager) or, on Linux and macOS, SIGHUP (a closed
terminal or a dropped SSH session) fails the running command the same
way (DOOM Ants). So does a stop that arrives as the command exits, the
last run's included. A signal already ignored stays ignored: under
`nohup`, a closed terminal leaves the runs going (Vestige, UT Ants).

- **On Linux and macOS each command runs in its own process group**, so
  a stop reaches every process it started, the engine behind a wrapper
  script or a `cd … &&` included. `alternate` passes the stop signal
  on to that group, since the terminal's Ctrl-C reaches only
  `alternate`'s own.
- **On Windows each command runs in its own console process group**
  (FLED-0063), so the console's Ctrl-C reaches only `alternate`.
  Ctrl-C and Ctrl-Break stop it, as SIGINT does. It passes a stop on
  as a Ctrl-Break to the command's group; the kill below is
  `taskkill /T /F`, which ends `cmd.exe` and every process it started
  (Vestige). When `taskkill` cannot be run, as when it is not
  there or the system is out of processes, only `cmd.exe` is ended, and
  the reason ends "; taskkill could not be run (CAUSE), so only cmd.exe
  was ended, and what it started may still be running". When it runs
  but ends with an error, as for a process running as administrator,
  the reason ends "; taskkill ended with code CODE, so what the command
  started may still be running"; code 128, nothing found to end, is no
  error. `taskkill` is the one in the system's folder. Both reach a process only while `cmd.exe` still runs, so
  on Windows a process left behind by a command that has exited is
  neither checked for nor ended. A windowed engine never receives a
  Ctrl-Break, and none can be sent when `alternate` has no console (a
  service, a scheduled task); then a stop waits out the 10 seconds
  below and kills (UT Ants). An engine on Windows sees a stop as
  Ctrl-Break, never Ctrl-C, and Ctrl-Break's default ends it at once.
  So an engine that writes its close line on Ctrl-C handles Ctrl-Break
  the same way (`SIGBREAK`, or `CTRL_BREAK_EVENT` in
  `SetConsoleCtrlHandler`), or its stopped runs have no close line
  (Vestige).
- **A failed command's processes are ended before its file is
  deleted.** Any left are sent SIGTERM, or the stop signal, and given
  10 seconds; then they are killed. A second stop signal kills them at
  once. So nothing writes the file after it is deleted. A process that
  still has not ended 10 seconds after being killed, as one stuck in a
  GPU driver can, is not waited for: the reason ends "; process group
  N did not end after being killed" (UT Ants). The kill is SIGKILL on
  Linux and macOS, `taskkill /T /F` on Windows (DOOM Ants).
- **A stop is only recorded when it arrives**, and each wait checks for
  one, so a stop cannot land between two steps (DOOM Ants).
- **Then its file, if it left one, is deleted**; a directory there is
  left alone. So the run files left in `DIR` are exactly the runs in
  `stopped.finished`, unless one cannot be deleted, and a reader can
  compare them by hand. A file that cannot be deleted, as on Windows while a process left behind
  still holds it, stays beside them, and the reason ends "; its file
  … could not be deleted (CAUSE) and is still there", CAUSE being the
  system's. To run again, give a new `DIR`, or remove its run files.

The text then opens with § 4.10's overrides sentence, when
`--override` is given; next a sentence naming the run and the reason,
"new-2 failed: the command exited with code 4.", "new-2 failed: the
command was killed by signal 11 (SIGSEGV).", "new-2 failed: the
command exited with code 139, as the shell reports a command killed by
signal 11 (SIGSEGV).", "new-2 failed: the command exited with code
127, as the shell reports a command it could not find.", "new-2
failed: the command left processes running.", "new-2 failed: alternate
was stopped by SIGTERM while it ran.", "new-2 failed: the command could
not be started (Resource temporarily unavailable)." or "new-2 failed:
the command wrote no file at /…/new-2.csv."; then its filled command,
"Its command was: …". The cause in "could not be started" ends with
the file the system names, such as a missing `/bin/sh`. The shell's own
words for a command it could not run go to standard error with the
engine's output, never into the reason, so the reason reads the codes
a shell gives for one beside the code: 127, "it could not find", and
126, "it found but could not run", on Linux and macOS; 9009, "it could
not find", on Windows. An engine may exit with one of these itself,
which is why the reading is "as the shell reports".

**Once every run has finished**, the files are compared as
`compare --old DIR/old-1.csv … --new DIR/new-1.csv …` compares them,
§ 4.10: the same names, refusals, measures, judging, verdict, exit
code, text and warnings. A file that breaks the format is § 4.10's
exit 3.

**Result.** § 4.10's result, with three keys added. For a run of
`--runs 3` stopped at new-2:

```json
{
  "commands": {"old": "./old/engine --frame-log={run}",
               "new": "./new/engine --frame-log={run}"},
  "out": "/home/me/ab",
  "warmup": 0,
  "stopped": {"run": "new-2",
              "command": "./new/engine --frame-log=/home/me/ab/new-2.csv",
              "reason": "the command exited with code 4",
              "exit_code": 4,
              "finished": ["old-1", "new-1"]}
}
```

`commands` holds the two commands as given, placeholder and all.
`out` is `DIR` as an absolute path. `warmup` is `--warmup`. `stopped`
is null when every run finished. When a run failed, `command` is its
filled command; `exit_code` is its command's code, or null when it
could not be started, wrote no file, was killed by a signal or was
stopped, and null, though
the command exited 0, when it left processes running; `finished` names
the runs before it, warm-ups included, in the order they ran. The result then holds only
`commands`, `out`, `warmup` and `stopped`.

### 4.16 Variants against one base

FLED-0034 builds this (S23). One base, such as the full frame, and
named variants, such as the frame with each effect switched off in
turn. Each variant is judged against the base as § 4.10 judges new
against old (UT Ants' UTA-0436, each effect's cost).

```
compare --base FILE… --variant NAME FILE… [--variant NAME FILE…]… [--override FIELD=REASON]… [--min-ms M] [--min-mb M] [--min-pct P] [--max-load L] [--max-gpu-busy P] [--measure CATEGORY/NAME[:median|:p99]]… [--warmup-s S] [--all-frames]
alternate --base CMD --variant NAME CMD [--variant NAME CMD]… --out DIR [--runs N] [--warmup W] [the same compare flags]
```

The compare flags are § 4.10's, with its defaults and bounds.

**Setup.** Each of these is exit 3, verdict `error`, before any file is
read or any command starts:

- `--base` with `--old`, `--new` or `--by-scene`; `--base` without
  `--variant`; `--variant` without `--base`.
- A variant name that is not lowercase ASCII letters, digits and `_`,
  starting with a letter, at most 32 characters; the names `base`,
  `old` and `new`; a name given twice. So a name is safe in a file
  name on every platform, and `a-1.csv` cannot be both variant `a`'s
  first run and another variant's file.
- Under `compare`, fewer than three files for the base or any
  variant, as § 4.10.
- Under `alternate`, every § 4.15 setup error, for every side's
  command and files (DOOM Ants).

**Runs are named by side and order**: `base-1`, `base-2`, … and
`<name>-1`, …, in the order given. Within each variant's compare the
base is § 4.10's old set and the variant its new set, under these
names.

**Each variant is judged as § 4.10 judges one compare**: the base runs
against that variant's runs, with the same refusals, measures,
judging, verdict and warnings. Each `--override` applies to every
variant. `override_unused` is given once, when the field differs in no
variant. The base runs are read once and kept; each variant's runs are
read when it is judged and let go after.

- **A file that cannot be read, or breaks the format**, is exit 3, as
  § 4.10: the files were named one by one, so a bad one is a mistake
  in the command. Under `alternate` the tool named the files, and a
  long session must not be lost to one broken variant build: a
  variant file that cannot be read, or breaks the format, makes that
  variant unjudged, naming the file and its reason, with `compare`
  null, and the others go on. Such a base file is still exit 3 (DOOM
  Ants).
- **A variant that refuses, or that § 4.2's rule for `must_match`
  values cannot compare, is unjudged, and the others go on**, as a
  scene does under § 4.14. Its reason names each field, as § 4.10's
  refusal sentence does.
- **`--measure`** keeps the same measures in every variant. A named
  measure is exit 3 only when no run has it, a refused variant's runs
  included (DOOM Ants). A variant none of whose
  own runs has any named measure is unjudged, "none of its runs has a
  named measure", and step 4 below passes over it, as § 4.14. This
  holds even when the base runs have the measure (Vestige).
- **An effect's own pass is gone when the effect is off.** So
  `--measure gpu/bloom` leaves `no_bloom` unjudged, with no cost. To
  rank effects switched off, name a measure every side keeps, such as
  `frame/wall` or `frame/gpu_span`, or give no `--measure` (Vestige).

**The rank measure** is the first `--measure` name, or `frame/wall`
without one, its median, or the statistic its suffix names (FLED-0076). A pass may appear at more than one depth
(§ 4.4: 0 is a top-level pass, 1 a pass inside one); the rank measure
takes the smallest depth at which the base runs have it (UT Ants).
Its segment kind is the one with the most frames carrying it at that
depth, over the base runs together (UT Ants: depth first, so 3 `load`
frames at depth 0 are chosen over 3000 `view` frames at depth 1); ties
by kind compared as text, frames with no
segment counting as the kind `""`. A variant's **rank entry** is that
measure's entry in its compare's `measures`, or none when the variant
is unjudged or the measure is in its `unmatched`.

**Variants are ranked** by their rank entry's change, lowest first, so
the variant that saved the most time ranks 1: with each effect
switched off in turn, the costliest effect comes first. Ties by name.
A variant with no rank entry is not ranked. The rank orders; it judges
nothing. A change that is `noisy` or `unchanged` still ranks, and the
table shows its verdict beside it.

**The command's verdict**, first match wins:

1. `error` (exit 3) for a setup error or a file as above.
2. `error` (exit 3) when a named measure is in no run of any side,
   base included, worded as § 4.14's step 2 (DOOM Ants).
3. `error` (exit 3) when no variant could be judged, every one
   unjudged. The opening sentence says "No variant could be judged:",
   then each variant's reason.
4. `fail` (exit 1) when any variant fails.
5. `inconclusive` (exit 2) when any variant is inconclusive or
   unjudged. A variant unjudged for having none of the named measures
   does not count here.
6. `pass` (exit 0) otherwise.

**Text** opens with the overrides sentence and, with `--measure`, the
kept measures, as § 4.10. Then one sentence per failing variant, by
name, § 4.10's verdict sentence opening with the variant's name:
"no_bloom is slower: the gpu/opaque median in view rose from 3.100 to
3.512 ms." Then one per inconclusive variant with § 4.10's reason, one
per unjudged variant with its reason. Then § 4.10's sentence for each
run taken under load, the base's first: "a-3 was taken under load:
load.peak 0.9, above 0.25." A loaded base run makes every variant
inconclusive, and this names it once (Vestige). A base run's § 4.9 warnings are
given once, opening with the run's name, not once per variant; so is
the warning that the base runs are not one build (UT Ants, DOOM
Ants). Then each variant's warnings, the variants by name. A run's
opens with the run's name, `no_bloom-1`; one about a whole set opens
with the variant's name and calls the sets "the base runs" and "the
no_bloom runs". A variant unjudged for having none of the named
measures still gives its warnings (Vestige). Then one sentence
naming the rank measure: "Ranked by the frame/wall median in view;
base 16.400 ms." When no base run has it, the sentence is "Nothing is
ranked: no base run has gpu/x.", and every rank cell is `-`, as an
empty cell is in every table (Vestige). When only some base runs have
it, the measure is in every variant's `unmatched`, so no variant has a
rank entry, and the sentence is "Nothing is ranked: not every base run
has the gpu/x median in view." (Vestige). Then one counting what was judged, as § 4.14: "Judged 4
variants and 96 measures; with this many, a slower measure can be
chance, and a base that ran unusually fast or slow moves every variant
together." Every variant shares the base runs, so their verdicts are
not independent: re-run the base before believing several slower
variants at once (Vestige). Then a table of every variant: rank, variant,
verdict, the rank measure's centre, its change in ms or MB and in
percent, and its own verdict (`faster`, `noisy`, …), headed
"measure", within 100 columns. Other tables' "measure" column holds a
measure's name; this one holds a verdict, so the title says so:
`Variants, the largest saving first; "measure" is the rank measure's
verdict:` (UT Ants). Each variant's `compare` holds its full measures; the text
gives no per-measure table.

**Result.**

```json
{
  "variants": [{"name", "verdict", "reason", "rank", "measure", "compare"}],
  "rank_measure": {"segment_kind", "category", "name", "depth", "statistic"},
  "judged": {"variants", "measures"},
  "min_ms", "min_mb", "min_pct", "max_load", "max_gpu_busy",
  "named_measures", "overrides"
}
```

A variant's `verdict` is `fail`, `inconclusive`, `pass` or `unjudged`.
`reason` says why it is inconclusive or unjudged, and is null
otherwise. `rank` counts from 1, or is null. `measure` is its rank
entry, or null. `compare` is § 4.10's result for the variant; a
refused variant's is § 4.10's refused result. `rank_measure` is null
when no base run has the rank measure. `judged.variants` counts the
variants not unjudged; `judged.measures` sums the measures each of
them judged. `variants` lists ranked variants in rank order, then the
others by name.

**`alternate` with variants** runs the base's command and each
variant's as § 4.15 runs old and new: the same placeholder, shell,
failures, stops and files, with files named `DIR/base-1.csv`,
`DIR/<name>-1.csv`, `DIR/base-warmup-1.csv`, ….

- **Runs go in rounds, each round one run a side.** Odd rounds run
  the base, then each variant in the order given; even rounds run the
  reverse. So with variants `a` and `b` the order is base-1, a-1, b-1,
  b-2, a-2, base-2, base-3, …. A steady drift then cancels over every
  two rounds, for every side; with one variant this is § 4.15's order
  (UT Ants: so drift is not read as an effect's cost).
- **Two limits of that order** (DOOM Ants). Drift cancels exactly only
  over an even `--runs`: an odd one ends on a forward round, so each
  side's last run is later the further down the list it is. The first
  and last sides are then one slot fewer than the count of sides
  apart, so the more variants, the larger the bias (UT Ants). And the
  first and last sides run twice in a row at each round's turn, so a
  warm cache favours them; a middle variant never does. Give an even
  `--runs` when drift matters, and judge an end side's small gain
  with this in mind.
- **Warm-ups** run W rounds first, each the base and then each variant
  in order.
- **Once every run has finished**, the files are compared as
  `compare --base … --variant NAME …` compares them, above. The result
  is that compare's, with § 4.15's `out`, `warmup` and `stopped`, and
  `commands` mapping `base` and each variant's name to its command.

### 4.17 A saved baseline

FLED-0035 builds this (S24). A baseline file names a set of reference
runs, and stands in for the old runs of a compare. The engine keeps
the file and the runs it names; the analyser keeps nothing. Agreed by
the three engines 2026-11-12.

```
compare --baseline FILE --new FILE… [--by-scene] [the compare flags]
compare --baseline FILE --variant NAME FILE… [--variant NAME FILE…]… [the compare flags]
alternate --baseline FILE --new CMD --out DIR [--runs N] [--warmup W] [the compare flags]
alternate --baseline FILE --variant NAME CMD [--variant NAME CMD]… --out DIR [--runs N] [--warmup W] [the compare flags]
```

`--baseline FILE` takes the place of `--old`, or of `--base` when
`--variant` is given. `bisect` does not take it: § 4.11 has its own
reference files.

**The baseline file** is UTF-8 text, LF or CRLF, as § 4.12's budget
file. A byte-order mark at its start is skipped.

```
# frameledger-baseline {"schema":1}      line 1, required
runs/meadow-1.csv                        one run file per line
runs/meadow-2.csv
runs/meadow-3.csv
# any later line beginning # is a comment
```

- **Line 1** is the keyword and one JSON object whose `schema` is the
  integer 1. Its other keys are ignored.
- **Each later line is one run file's path**, as written, with white
  space at both ends removed (spaces, tabs, and the rest Python's
  `str.strip()` removes) and no quoting. A blank line is skipped, and
  so is a comment line, whose first character after any white space is
  `#` (Vestige). A comment line can say what the runs were taken at, such as
  "# scale 50, shot-0069" (DOOM Ants).
- **A relative path starts at the folder that holds the baseline
  file**, not at the current directory. So the file and its runs can
  be committed together, and found from anywhere (UT Ants, DOOM Ants).
  In a relative path `/` and `\` both separate folders, on every
  platform, so one file serves Linux and Windows. A `..` is followed
  as the system follows it, so after a link to a folder it names the
  target's parent (FLED-0090). When the baseline file is itself a link,
  relative paths start at the link's folder, not the target's.
- **A path that opens with a slash or a drive letter must be absolute
  on the system reading it**, or the file is refused: `\runs\a.csv`
  or `C:\runs\a.csv` on Linux, `/runs/a.csv` or `C:a.csv` on Windows
  (UT Ants). A later part that opens with a drive letter,
  `runs/C:a.csv`, is refused too (DOOM Ants). Joined to the folder, it
  would name a file the line never wrote (Vestige).
- **A path may climb out with `..`, or be absolute.** Run files of
  every frame are large to commit. A baseline whose runs sit outside
  the repository serves the one machine that holds them (Vestige).
- **The file names runs and nothing else**: no limits, no measure
  list, no hash of a run. `--min-ms` and `--measure` stay flags, so one
  baseline serves several gates (DOOM Ants).

**Setup.** Each of these is exit 3, before any run file is read or
any command starts:

- `--baseline` with `--old` or `--base`; `--baseline` with neither
  `--new` nor `--variant`.
- A baseline file that cannot be read; a line that is not UTF-8; a
  line 1 that is not the keyword and a JSON object, one nested too
  deep to read included (UT Ants); a `schema` other than 1.
- Fewer than three run files listed, as § 4.10's sets.
- Two lines that name one file, naming both lines. A symbolic
  or hard link to the file, and on Windows another letter case, is the
  same file: one run counted twice would narrow the spread (Vestige,
  UT Ants).
- A path that opens with a slash or a drive letter and is not
  absolute, above.
- A listed path that is not a file, naming the path and its line. So a
  moved run file is never read as a regression (Vestige).

**The listed runs are the old runs**, `old-1`, `old-2`, … in the
file's order, or `base-1`, … with `--variant`. From there the compare
is § 4.10's, § 4.14's with `--by-scene`, or § 4.16's with `--variant`:
the same refusals, runs taken under load, measures, judging, verdict,
exit code and warnings. A listed file that cannot be read, or breaks
the format, is treated as that file given after `--old` or `--base`.
A baseline taken on another `device` or `api` is refused as any old
run is, and needs its `--override` (Vestige).

**Text.** One sentence follows the overrides sentence, or comes first
without one: "The old runs are the baseline /home/me/perf/meadow.txt."
With `--variant` it says "The base runs". It is there on a refusal
and on an error too.

**Warnings**, with `--baseline` only. None changes a verdict or an
exit code.

- `baseline_not_interleaved` — every baseline run started before
  every new run. It is given in place of § 4.10's `not_interleaved`,
  and names the baseline's `commit`, the UTC day its oldest run
  started, and how long that was before the first new run started:
  "the old runs are a baseline of commit 6012f70, started 2026-11-03
  (UTC), 9 days before the first new run; nothing ran in turn with
  them, so a drift on the machine since then reads as a change". The time is in
  whole days, or whole hours under one day, or whole minutes under one
  hour, rounded down; under one minute it reads "less than a minute". Several commits are each named, and a `dirty`
  one is marked "(dirty)". A stored baseline cannot alternate with the
  new runs, so the reader is told every time (all three engines). When
  the baseline runs did not all start first, § 4.10's own rule decides
  `not_interleaved` as ever.
- `baseline_driver_differs` — the baseline runs' `driver` values are
  not the new runs' (UT Ants: two kept results were not baselines at
  all, because the driver had moved). It names both sides' values, each
  in double quotes.
- `baseline_os_differs` — the same for `os`. It needs `os` in every
  run.

Under § 4.14 and § 4.16 each is a set warning, opening with its
scene's or variant's name as `not_interleaved` does. So each variant
has its own, with its own age: its first run started at its own time.

**Result.** Every `compare` and `alternate` result that is not empty
gains `baseline`: the baseline file's absolute path, or null without
`--baseline`. It is the command's own key: a scene's or variant's
`compare` does not hold it.

**`alternate` with a baseline** runs only the new command: `new-1` to
`new-N` one after another, after `new-warmup-1` to `new-warmup-W`.
With `--variant` it runs § 4.16's reversing rounds over the variants
alone. `--runs` counts the runs of each side it runs; the baseline
has the runs it lists. `commands` holds no `old` or `base`. Then the
files are compared as `compare --baseline` compares them. Nothing
alternates with the baseline, so machine drift is not cancelled, and
`baseline_not_interleaved` says so.

**The analyser never writes a baseline file.** To take or renew one,
keep the run files of a session, such as `alternate`'s `DIR/new-1.csv`
to `DIR/new-N.csv`, and list them.

### 4.18 Importing a PresentMon capture

FLED-0036 builds this (S25). It turns a capture from PresentMon, a
free Windows tool that times every frame a game presents, into a run
file. So an engine with no writer gets frame times and pacing. None of
the three engines needs it. Designed with the three engines
2026-11-14.

```
import presentmon CAPTURE -o RUN [--process NAME] [--pid PID] [--swapchain ADDR]
       [--engine NAME] [--started UTC] [--presentmon-version V] [the fact flags]
```

**It writes a run file**, which every command then reads as any other.
No other command reads a capture: one reader, in one place (all three
engines).

**What it reads.** PresentMon 2's CSV with its default metrics. The
capture is UTF-8 CSV, LF or CRLF, a byte-order mark at its start
skipped, with a column line first. A line with no field, or one blank
field, is skipped; a quote never closed, or text after a closing quote,
is exit 3, and so is a row whose fields are all empty. Columns are found by name, so their
order and any extra columns do not matter. It needs `Application`,
`ProcessID`, `SwapChainAddress`, `MsBetweenPresents` and `MsCPUBusy`.
`MsGPUBusy`, `DisplayedTime`, `PresentRuntime`, `SyncInterval`,
`FrameType` and a start column are read when present. The start column is the first
present of `CPUStartQPC`, `CPUStartQPCTime`, `CPUStartTime` and
`CPUStartDateTime`, the names PresentMon gives it under `--qpc_time`,
`--qpc_time_ms`, by default and under `--date_time`.

**PresentMon 1, or 2 with `--v1_metrics`, is refused**, exit 3. It is
told apart by its columns: `msBetweenPresents` or `TimeInSeconds`
present, `MsCPUBusy` absent. The sentence says which it saw and why it
cannot be read: "the capture has PresentMon 1's columns
(msBetweenPresents, TimeInSeconds) and no MsCPUBusy column, so no frame
has the frame/cpu_span a run needs; capture again with PresentMon 2's
default metrics" (Vestige, UT Ants). A capture with neither set is
refused, naming the needed columns it lacks.

**One process and one swap chain.** A capture can hold several
processes, each with several swap chains. A swap chain is the set of
screen buffers a program presents into.

- `--process NAME` keeps the rows whose `Application` is `NAME`, in
  any case. `--pid PID` keeps those whose `ProcessID` is `PID`. Both
  may be given.
- `--swapchain ADDR` keeps one swap chain's rows, `ADDR` matching
  `SwapChainAddress` as written, in any case (Vestige).
- **Several left is exit 3.** The sentence lists each, with its frame
  count, most frames first, so the user can pick without opening the
  file: "the capture holds 2 processes: game.exe (pid 4120, 18000
  frames), obs64.exe (pid 990, 5400 frames); pick one with --process
  or --pid" (UT Ants). Swap chains are listed the same way, with
  `--swapchain`.
- A flag that matches no row is exit 3.

**Frames are the kept rows in file order**, numbered from 0.
`MsBetweenPresents` counts from the previous present, so present
order is what pairs a row with the one before it, and the file holds
presents in that order. A re-sort could pair the wrong two frames
(DOOM Ants). **A start value lower than the row before it is warned
as `start_out_of_order`**, naming both lines, and the rows stay in file
order. A start that does not read is left out of that check, and the
summary counts them. PresentMon's documentation does not say its rows are in start
order, so a refusal could leave a real capture with no way through.
Tick and second values compare as numbers. `CPUStartDateTime`
values compare as times after conversion to UTC, never as text. Without a start column, order is not checked,
and the summary says so.

| Row | From |
|---|---|
| `frame/cpu_span` | `MsCPUBusy` |
| `frame/gpu_span` | `MsGPUBusy`; absent when the column is, or the value is not a number |
| `frame/wall` | the **next** row's `MsBetweenPresents`, so the last frame has none, as § 4.4 says |
| `event/not_displayed` | `1.000`, on a frame whose `DisplayedTime` is `NA` |
| `event/generated` | `1.000`, on a frame whose `FrameType` is anything but `Application` |

- **Values are rounded from their decimal text**, half away from zero,
  to the nearest thousandth: Python's `decimal` rounding
  `ROUND_HALF_UP`. No float is between. So `1.0005` is `1.001` and
  `-1.0005` is `-1.001`. A tie in the text can come out one thousandth
  from what a writer makes of the nearest `double`: `0.5005` imports
  as `0.501`, where § 4.4's `llround` gives `0.500`, since
  `0.5005 * 1000.0` is `500.49999999999994` (DOOM Ants).
- **A frame whose `MsCPUBusy` is not a number is exit 3**, naming the
  capture's line, since every frame needs a `frame/cpu_span`.
- **A `MsBetweenPresents` of zero or less, or not a number, gives the
  frame before it no `frame/wall`.** § 4.4 warns `wall_missing` on it,
  so nothing is guessed.
- **A value of 1 000 000 000 ms or more** is exit 3, naming the line:
  § 4.4 cannot hold it.
- **`MsGPUBusy`, not `MsGPUTime`.** `MsGPUTime` runs from the frame's
  first GPU work to its last, idle gaps included, so it is not § 4.4's
  span (Vestige).
- **These are PresentMon's measures, not quite § 4.4's.**
  `frame/wall` is the time between two presents, not between two frame
  starts. `MsCPUBusy` may include waits that `frame/cpu_span` leaves
  out. `MsGPUBusy` is PresentMon's view of the GPU queue, not the
  engine's own timestamps, so it can disagree with an engine-written
  `frame/gpu_span` for the same frames (UT Ants, DOOM Ants).
- **No passes, segments or `mem` rows.** PresentMon cannot see inside a
  frame. Every row's segment is empty.
- Without a `DisplayedTime` column, no frame is marked, and the
  import's summary says so.
- **Generated frames** (FLED-0075). PresentMon writes `FrameType`
  only under `--track_frame_type`. Its values are `Application`,
  `Intel XeSS-FG`, `AMD AFMF`, `AMD FSR-FG` and `Unknown`
  (`FrameTypeToString` in PresentMon's `PresentMon/CsvOutput.cpp`, read
  2026-11-17). A frame is generated when its `FrameType` is anything
  but `Application`, matched as written, so a name PresentMon adds
  later is generated too. Each generated frame keeps every row the
  table gives it. PresentMon writes `MsCPUBusy` as 0 where a frame has
  none, so a generated frame's `frame/cpu_span` is often `0.000`.
- **Without a `FrameType` column, no frame is marked generated**, and
  the summary says every frame is read as the application's. A capture
  of a game using frame generation without `--track_frame_type` mixes
  the two, and nothing in the capture shows it.

**The header.**

| Field | Value |
|---|---|
| `run_id` | `presentmon-` and the first 16 hex digits of the capture's SHA-256, so one capture imported twice gives one id |
| `engine` | `--engine`, or the kept rows' `Application` |
| `tool` | `{"name": "PresentMon", "version": V}`, `V` from `--presentmon-version`, or `"unknown"` |
| `api` | `PresentRuntime`, lower-cased, when every kept row has one value, not empty or `NA`; otherwise a stand-in |
| `vsync` | true when every kept row's `SyncInterval` is above 0, false when every one is 0; otherwise, or with no `SyncInterval` column, a stand-in |
| `started_utc` | `--started`, or the first frame's `CPUStartDateTime` when it reads as `YYYY-MM-DDTHH:MM:SS` (month, day and hour may be one digit), an optional fraction, then `Z` or a UTC offset (its minutes at most 59); turned to UTC, the fraction kept to at most 20 digits as § 4.2 allows |
| `inputs` | `[]`, which § 4.2 warns on |
| `unknown` | every field that holds a stand-in |

Each other required field has a flag: `--commit`, `--dirty` or
`--clean`, `--build-type`, `--device`, `--renderer`, `--driver`,
`--resolution WxH`, `--render-scale`, `--pipelined` or
`--not-pipelined`, `--display`, `--scene`. Optional ones: `--tier`,
`--os`. Each value is checked as § 4.2 checks its field; a bad one is
exit 3.

- **A fact not known is written as a stand-in and listed in
  `unknown`.** A string is `"unknown"`. `dirty` is true, since a clean
  build cannot be vouched for. `resolution` is `[1, 1]`, `render_scale`
  `0`, `pipelined` false, `display` `"onscreen"` and `vsync` false.
  `[0, 0]` is not used: § 4.2 refuses it.
- **No `--started` and no `CPUStartDateTime` of that shape is exit 3.**
  PresentMon's documentation does not say what zone
  `CPUStartDateTime` is in, and a file's own time is not the run's.
- **`check --strict` on an imported run always exits 1**: it warns
  `inputs_empty`, `no_segments`, and `facts_unknown` unless every fact
  flag was given. That is expected, not a fault.

**A run whose `tool.name` is `PresentMon`** has one more opening
sentence in `report`, before the costliest-pass sentence, which it
replaces: "The run was imported from PresentMon, so it has no passes;
its CPU and GPU spans are PresentMon's MsCPUBusy and MsGPUBusy, not the
engine's own timings." Its pass tables leave out the remainders, the
part of each span its passes do not cover (§ 4.4): with no passes,
they are the whole span, and its worst frames name no top pass, for
the same reason. `budget` and `compare` still measure a
remainder on an imported run, where it equals the span.

**Output.** `-o RUN` names the file written. It is exit 3, before
anything is written, when `RUN` exists, so a run is never overwritten.
The summary names what was kept: "Wrote 18000 frames of game.exe (pid
4120, swap chain 0x1f2e3d) to run.csv; 1210 were not displayed." A
capture with generated frames adds their count by `FrameType`, most
first: "9000 were generated (AMD AFMF 9000)." The
JSON result's `import` holds `path`, `process`, `pid`, `swapchain`,
`frames`, `not_displayed`, `generated` and `unknown`. `generated` maps
each `FrameType` other than `Application` to its frame count; it is
empty when none is, and null without a `FrameType` column. Exit 0 when written; 3 on any
refusal or file error, with nothing written. The file is written to
a temporary name beside `RUN` and linked into place, so a failure
leaves no half file and a file made at `RUN` meanwhile is kept. It
gets the mode any new file gets under the user's umask.

#### 4.18.1 Facts a run does not know

**`unknown`** is an optional header field of every run, from any
writer: an array naming the fields that hold a stand-in, a value
written only because the field is required. An engine that cannot read
its driver may list `driver`. Four names are easily confused:

- the field `unknown` lists what a run does not know;
- the string `"unknown"` is the stand-in for a string field;
- the warning `unknown_field` (§ 4.8) is a header field this format
  does not define;
- the warning `says_unknown` (§ 4.19) is a string field holding
  `"unknown"` that the field `unknown` does not list.

**It may list only these**: `commit`, `dirty`, `build_type`, `device`,
`renderer`, `driver`, `api`, `resolution`, `render_scale`, `vsync`,
`pipelined`, `display`, `scene`. Any other name, or one name twice, is
a header breach. An optional field needs no listing: absent already
means unknown (§ 4.2, § 4.9).

**A field that `unknown` lists is unknown to every reader, never its
stand-in** (Vestige, DOOM Ants). Every command that reads a run file
warns `facts_unknown` once per file, naming each listed field: "the
header does not know its commit, device and resolution; each holds a
stand-in". It is a format warning, as `inputs_empty` is, so `check`,
`report`, `floor`, `budget`, `survey`, `compare` in every mode,
`alternate` and `bisect` all give it. Where a result shows a listed
field, it shows null in JSON and "unknown" in text. Each reader:

| Reader | A listed field |
|---|---|
| § 4.9 trust warnings | `debug_build` is not judged on a listed `build_type`, nor `software_renderer` on a listed `renderer` or `device`; `facts_unknown` says so, naming the warning not judged |
| § 4.10 `compare`, and § 4.14 to § 4.17 | a compare-blocking field listed in any run counts as differing, so the compare is refused as for a difference. `--override FIELD=REASON` lets it through as it lets a difference through; the field stays listed and `facts_unknown` stays. A listed `commit` or `dirty` matches no other run's, so each such run is a build of its own, and `mixed_build` says the build is not known rather than that it differs; a listed `dirty` is shown as "dirty unknown" |
| § 4.11 `bisect` | a listed `commit` or `dirty` gives the warning a dirty run gives, saying the value is unknown rather than dirty |
| § 4.12 budgets | a `match` naming a listed field does not match |
| § 4.14 `compare --by-scene` | a listed `scene` puts the run in no scene, its reason "the header does not know its scene" |
| § 4.17 baselines | a listed `driver` counts as differing for `baseline_driver_differs`; a listed `dirty` is marked "(dirty unknown)", never "(dirty)" |
| § 4.8 `report` | a listed `pipelined` gives no CPU-bound or GPU-bound share, and the sentence says pipelining is unknown |
| § 4.19 `check --strict` | `span_over_wall` judges a listed `pipelined` as pipelined |

`survey` (§ 4.13) and `floor` read no other header fact, so they give
`facts_unknown` and nothing more.

### 4.19 A kit proves a stranger's writer

FLED-0037 builds this (S7). Someone writing this format from the spec
alone, in their own language, can show their writer is right. Designed
with the three engines 2026-11-14.

```
kit DIR
check --expect EXPECTED FILE
check --strict FILE…
```

**`kit DIR`** writes the kit into `DIR`, from inside the analyser, so
every release carries it. `DIR` is made when missing. It is exit 3,
writing nothing, when `DIR` holds anything. A write that fails part-way
is exit 3 too, and removes the files it wrote, and `DIR` when it made
it, so a second try is not refused. The kit is:

- `README.txt`, saying how to use it, in plain words.
- For each case, `NAME.json`, what an engine measured, and `NAME.csv`,
  the run file a correct writer makes from it.

**A case's JSON** is one object:

```
{"catches": "...",         the mistake the case catches, in words
 "warns": ["frame_missing"],   the warning codes NAME.csv gives under check --strict
 "header": {...},          the § 4.2 header to write, as given
 "static": {...},          the § 4.3 static line; absent for none
 "frames": [{"frame": 0, "segment": "view:1",
             "rows": [{"category": "cpu", "name": "scene", "depth": 0,
                       "value": 5.2505, "arrives": 2, "dropped": false}]}],
 "close": {"frames": 3}}   the close line's frame count; null: the run ends with no close line
```

A writer ignores `catches` and `warns`. `warns` holds the format's own
warnings too, such as § 4.9's `frame_missing`, `rows_dropped` and
`unfinished`, § 4.4's `negative_value` and § 4.18.1's `facts_unknown`.
Each part becomes one step of
a writer, shown here as `include/frameledger.h`'s calls (§ 4.6):

| Part | Becomes |
|---|---|
| `header`, `static` | `fled_open`, with the header and the static line as JSON text, in any key order and spacing, each written on one line (§ 4.1); no `static`, no static line |
| each row | `fled_row(segment, frame, category, name, depth, value)`, its `run_id` the header's, `segment` and `frame` from the row's frame entry, in the order the rows arrive: by `arrives`, then as listed |
| `arrives` | optional: the frame during which the value became known, such as a GPU time read back a frame or more late. The row still belongs to its own frame (DOOM Ants). Absent, it is the row's own frame |
| `dropped: true` | a row the writer could not keep, as when `fled_row` returns `FLED_DROPPED` on a full buffer. It is not written, and it counts in the close line's `rows_dropped` |
| `close` | `fled_close(frames)`, after every row; null, no call |

- **`value` is a JSON number to be read as a C `double`** and rounded
  as § 4.4 says. The cases' values are chosen so that a `double` and
  the decimal text round alike. `5.2505` is one: `llround` gives
  `5.251`, where `printf("%.3f")` gives `5.250`.
- **`frame` is a JSON integer to be read exactly**, never through a
  `double`, which loses digits past 15. The largest the writer API
  takes is `9223372036854775807`, 19 digits, since `fled_row` takes a
  `long long`.
- **`frame/wall` rows are given as measured**, as any row, so a writer
  that computes them differently fails the case.
- **A row that arrives after the last frame** is written before the
  close line: a finished run's close line follows every row it will
  write. A writer that cannot wait for such rows counts them in
  `rows_dropped` instead, which is legal. For that writer, the case
  marks them `dropped` (README.txt says so).

**The cases** each catch one mistake a writer can make. Among them:

- rounding: ties at half a thousandth, either sign, and the largest
  value § 4.4 allows;
- quoting: a segment id holding a comma or a quote;
- every length at its limit: name, category, segment kind and id,
  `run_id`;
- frame numbers of 19 digits, and a hole in them;
- negative values, written as measured;
- a `gpu_span` larger than the frame's `frame/wall` on some frames of
  a pipelined run, its total under the run's total wall. A writer that
  clamps one to the other fails (UT Ants). The case holds no
  `span_over_wall`, as the table below judges;
- a hitch among steady frames (UT Ants);
- GPU rows that arrive late, and ones that arrive after the last frame
  (DOOM Ants);
- dropped rows; a run with no close line;
- the static line with a `summary`, and a run without one;
- every optional header field, and none.

**`check --expect EXPECTED FILE`** compares one run file with the
expected one. `FILE` must first meet the format, as plain `check`
judges it. Then the two files match when:

- **the header and the static line hold equal JSON values.** Key
  order and spacing are the writer's. A number is equal to another of
  the same value, so `1` and `1.0` match. `true` and `false` equal only
  themselves, never `1` or `0`. A header, static or close line nested
  more than 100 arrays or objects deep is compared as its text, since
  walking it would recurse too deep (FLED-0089). Only the expected
  file's first header, static and close line count; a later one is
  compared as a row line (FLED-0090). A number past a double, `NaN` or
  `Infinity` is kept as its text.
- **the rows are the same multiset of row lines**, each compared as
  text, without its line ending (Vestige, DOOM Ants). Row order is free
  (§ 4.1). So a repeated row, a missing one of two identical rows, an
  extra digit, or a field quoted that need not be all differ. § 4.4's
  values have exactly three decimals, so text is the exact comparison.
- **the close lines hold equal JSON values, or both files lack one.**

The summary names the first difference: a header or static key and
both values, or a row line with how many times each file holds it.
JSON `expect` holds `matches` and `differences`: up to 20 entries, each
`{"where", "expected", "found"}`. Exit 0 when the file conforms and
matches; 1 when it breaches or differs; 3 when either file cannot be
read. A `FILE` line that is not UTF-8 is a breach, so exit 1; it is
compared with each invalid byte sequence read as U+FFFD, as a header,
static, close or row line alike (FLED-0125). Such a line in the
expected file is exit 3. `--expect` takes exactly one `FILE`; more
is exit 3.

**`check --strict`** adds warnings on what is legal but unwise. Each
has a code. **With `--strict`, any warning exits 1**, the format's own
warnings included, such as `frame_missing` on a hole with no dropped
rows (UT Ants), `inputs_empty` and `unknown_field`. Without `--strict`,
the warnings below are not given.

**How they count.** Every value is compared in whole thousandths, as
written. *Walls* are the frames that have a `frame/wall`. A *median* is
the lower middle of the sorted values: the one at index (n − 1) // 2,
counting from 0. *Over* is strictly greater. A *slow frame* has a wall
over 1.5 times the median of all walls, cut frames included. *Whole
milliseconds* means a value that is a multiple of 1000 thousandths.

| Code | Warns when |
|---|---|
| `wall_fixed` | there are 10 or more walls, and every one is the same value: a fixed simulation step, not real time (UT Ants) |
| `wall_stepped` | there are 10 or more walls of 2 or more values, `vsync` is false and not listed in `unknown`, the smallest wall *s* is 1 ms or more, and for each wall *w*, *w* mod *s* is 1 or less or *s* − (*w* mod *s*) is 1 or less: a clock that ticks, such as 35 Hz tics (DOOM Ants). A margin that grew with the step count would let every wall fit once the smallest is short. A stray short wall stops the warning, which misses a ticking clock rather than accusing a real one |
| `wall_ceiling` | the largest wall is held by 3 or more frames and by 1% or more of the walls, is at least twice the median wall, and some wall is not whole milliseconds: a clamped clock (Vestige). A run whose walls are all whole milliseconds is skipped, as a clock that counts them, since its missed-vsync frames all land on one value (DOOM Ants) |
| `wall_periodic` | leaving out each frame holding an `event/cut` and each segment's first frame, there are 5 or more slow frames; the median gap in frame numbers between one and the next is 3 or more; and 5 times the gaps within 1 of it is 4 times all gaps or more. The leaving out chooses only which frames count as slow, never the median wall: the writer's own flush (DOOM Ants) |
| `span_over_wall` | in a run whose `pipelined` is false and not listed in `unknown`, a frame's `cpu_span` is over its wall by more than 1%: 100 × (span − wall) > wall; in any run, the same holds for the `gpu_span` total against the wall total, over the frames with both a wall and a `gpu_span`; in a run whose `pipelined` is true or listed, the same for the `cpu_span` total. Either is the wrong clock or wrong units (all three engines). Per frame, a GPU-bound run's `gpu_span` is over its wall on about half its frames, since the GPU runs behind the CPU whether or not the engine pipelines, so only the total is judged (Vestige) |
| `gpu_span_flat` | there are 10 or more `frame/gpu_span` rows, and every one is the same value, zero included: a timestamp query never read back (UT Ants) |
| `no_gpu_span` | no frame has a `frame/gpu_span` |
| `passes_over_span` | on a frame, the `cpu` depth-0 rows sum to more than `frame/cpu_span`, or the `gpu` ones to more than `frame/gpu_span`, where 2 × (sum − span) > N + 1 in thousandths, N being the rows summed. Each row and the span are rounded on their own, so a correct writer's sum can be over by that much (Vestige) |
| `depth_gap` | a frame holds a `cpu` or `gpu` row at a depth above 0 and none of that category one depth above it |
| `no_segments` | no row has a segment |
| `whole_second_start` | `started_utc` has no fraction, so two runs started in one second cannot be ordered |
| `no_machine_state` | none of `load`, `gpu_busy_pct`, `gpu_clock_mhz`, `cpu_governor`, `turbo`, `power`, `cpu_clock_mhz`, `cpu_temp_c`, `gpu_temp_c` and `throttled` is given |
| `says_unknown` | a top-level string field of § 4.2 is `unknown` in any case, and the field `unknown` does not list it (UT Ants). `tool`'s `version` is not judged, so an import without `--presentmon-version` does not give it |

- **Each message names the frames or field it judged**, up to five
  frames, and the threshold where there is one.
- **Frames that do not start at 0 give no warning.** A writer may
  number from the engine's own frame count, after its settling frames
  (DOOM Ants).
- **`--strict` and `--expect` may be given together.**

### 4.20 Generated frames

FLED-0075 builds this. A frame carrying `event/generated` (§ 4.4) was
not rendered by the application: a driver or an SDK made it between
two rendered frames. It reaches the screen, but the engine did no work
for it. Designed with the three engines
2026-11-17.

```
report, explain, floor, budget, survey, compare, alternate, bisect: [--all-frames]
```

**By default, every command that judges or reports frame times reads
the application's frames**: every frame without `event/generated`.
So `floor` at 60 asks whether the game rendered 60 frames a second,
not whether 60 reached the screen (Vestige, UT Ants, DOOM Ants).

- **A generated frame's rows are not read**: its spans, passes,
  `mem` rows, events and segment are left out.
- **An application frame's `frame/wall`** is its own plus that of each
  generated frame after it, up to the next application frame. So it
  runs from its start to the next application frame's start, and
  § 4.7's timeline keeps its length. A window's `fps` is the rate the
  application rendered.
- **If any of those walls is missing, the application frame has
  none.** § 4.4 already warns on the frame that lacks it, and § 4.7's
  inconclusive rule then holds, so nothing is guessed. So has it when
  a frame number is missing after it, before the next application
  frame: the missing frame may have been generated (Vestige, DOOM
  Ants, ExperiRays). The last
  application frame is the run's last frame for that rule.
- **Generated frames before the first application frame** belong to
  none. Their walls still move the timeline, so the warm-up runs from
  the run's first frame, as § 4.7 says. They are counted with the
  rest in the sentence below (Vestige, UT Ants).
- **Holes are found over every frame number**, generated or not, as
  § 4.4 says. One after the last application frame makes a run
  inconclusive under § 4.7 too: the missing frame may have been the
  application's (Vestige, UT Ants, DOOM Ants). On the shown timeline
  a hole past the last frame shown is in flight, as § 4.7 says.
- **A run whose every frame is generated** has no application frame
  to judge. It is a file error, as an unreadable file is, and the
  sentence names `--all-frames`: exit 3 where the command has it;
  `survey` and `compare --by-scene` list the run unjudged or unread;
  `bisect` skips on a tested run, `skip_reason` `unreadable`, and
  stops on a reference.

**`--all-frames`** reads every frame as written, generated ones
included. On a run with no `event/generated`, both readings are the
same, and nothing below is said.

**What is said.** For each run holding generated frames, one sentence,
with the run's name where the command names runs. These sentences open
the summary: only the sentences naming any overrides, the warm-up a
command over many runs left out (§ 4.24), the steps (§ 4.25), then the
measures judged, come before them. One reads: "new-2:
9000 of 18000 frames were generated, not rendered by the application,
and are left out; --all-frames counts them." Under `--all-frames` it
ends "and are counted, as --all-frames asks." In JSON, each run's
entry, or the result for a one-run command, gains `generated_frames`,
the count, and the result gains `all_frames`, true or false.

**`check` is unchanged**: it checks the format, so it reads every
frame. `kit` and `import` take no `--all-frames`.

### 4.21 The picture report

FLED-0039 builds this. `report` can also write one web page showing
the run as a graph. Designed with the three engines 2026-11-17.

```
report FILE [--html PAGE [--fps N]] [--hitch-over K] [--hitch-min-ms M] [--warmup-s S] [--all-frames]
```

**The page is written beside the usual output.** On success, standard
output is byte for byte what `report` prints without `--html`: text,
`--json` or `--markdown`. Nothing in the JSON names the page.

- **PAGE is replaced only when it is an earlier page**: a file that
  starts as every page does, from `<!DOCTYPE html>` to the `<title>`
  line. Anything else at PAGE, such as a run file, an empty file, a
  folder, a FIFO, or a link to anything but a page, is exit 3 before
  FILE is read, naming PAGE. Only a regular file is opened to check it,
  since reading a FIFO waits for a writer (ExperiRays). A mistyped PAGE
  must not destroy a recording (UT Ants, DOOM Ants). PAGE is checked
  once, before FILE is read, so a file put there while the report runs
  is replaced.
- **It is written whole or not at all.** The page is built, written to
  a new file in PAGE's directory and renamed over PAGE, all before
  anything is printed (Vestige, DOOM Ants). A report that ends in exit
  3, or a page that cannot be written, leaves PAGE as it was: the same
  file, or still absent. A page that cannot be written is exit 3, an
  error naming PAGE, reported as § 4.11's errors are: on standard
  error alone. One exit 3 comes too late for that: when printing then
  fails, the new page stays (UT Ants).
- **The page is a new file.** It has the permissions any new file
  gets, whatever PAGE had (UT Ants). A PAGE that is a link to an
  earlier page is replaced by the page; the page it pointed at is
  untouched (Vestige).
- **Exit 3, before anything is read:** PAGE being FILE, judged by
  device and inode, so through a link or any spelling of the path
  (Vestige); an empty PAGE (UT Ants); `--fps` without `--html`, or
  given twice (DOOM Ants); a `--fps` whose 1000/N ms § 4.7 refuses for
  `floor`'s window check.
- **The page is self-contained.** Nothing runs and nothing is
  fetched: no `<script>`, `<object>`, `<embed>` or `<iframe>`, no
  attribute starting `on`, no `@import`, and every `url(`, `href` and
  `src` points inside the page, starting `#` (UT Ants, Vestige, DOOM
  Ants). It opens from disk with no network.

**What the page holds, in order:**

1. The opening sentences, as the text gives them, § 4.20's included.
2. The graph, and under it the sentences and lists the graph needs.
3. The text's tables, each an HTML table under its title, number
   columns aligned right. A table wider than the window scrolls
   sideways in its own box.

**The page's text is the plain text's**, cleaned as § 4.8 says, then
escaped for HTML: `&`, `<`, `>`, `"` and `'` become `&amp;`, `&lt;`,
`&gt;`, `&quot;` and `&#39;`. So a segment, a static value or a header
string cannot add markup to the page.

**The graph** draws `frame/wall` in ms against the run's timeline in s
(§ 4.7). Both axes name their unit. The time axis runs from 0 s to
the last drawn frame's end. The ms axis runs from 0 to 1.1 times the
larger of the slowest wall drawn and the budget line (DOOM Ants). Each
frame is a point at its end, joined by a line; a frame drawn alone is
a dot (UT Ants). § 4.20 decides which
frames are read: by default an application frame with its generated
frames' walls added, and every frame under `--all-frames`.

- **The graph stops where the timeline does**: before the first frame,
  other than the last, with no `frame/wall`, or the first hole in the
  frame numbers (§ 6). Nothing after it is guessed. A sentence under
  the graph says where: "The graph stops after frame 69: the timeline
  cannot be built past frame 70." When that is the run's first frame,
  "There is no graph: the timeline cannot be built past frame 0." takes
  the graph's place (DOOM Ants). A worst frame past the stop has no
  marker; the table still lists it.
- **Segments are bands** behind the line. A band covers a stretch of
  drawn frames sharing a segment, from its first frame's start to its
  last one's end, and is labelled with the segment as written
  (`view:3`). Frames with no segment have no band. A frame's segment
  is § 4.8's. Neighbouring bands are filled with different SVG
  patterns, not only different shades (UT Ants, Vestige).
- **A run of more than 1200 bands draws none**, and no band label (UT
  Ants, DOOM Ants). A sentence under the graph says so: "The graph has
  200000 segment bands, more than the 1200 it can draw, so it draws
  none." The bands counted are the graph's, so none is from past where
  it stops.
- **Band labels sit above the plot**, never over the line (DOOM Ants),
  in the page's monospace font at its text size. A band narrower than
  0.7 em per character of its label, plus 1 em, is not labelled.
- **Every band is listed under the graph**, labelled or not and drawn
  or not, so each segment's name is on the page as text outside the
  graph (Vestige). The list is headed "Segments, in run order:". An
  entry gives the segment as written, with the band's start and end in
  s: "load:1, from 1.668 s to 1.684 s". The list holds the run's first
  100 bands. After it, a run of more bands says how many are not
  listed, in a sentence a screen reader can read alone: "1101 more
  segments are not listed.", or "1 more segment is not listed."
  (Vestige, UT Ants). A run with no band has no list.
- **The worst frames are numbered markers**: `worst_frames`' entries,
  numbered as the worst-frames table lists them, each at its frame's
  own point. A number is text no smaller than the page's text (UT
  Ants). Numbers on one line within 0.5 em of each other, by the same
  0.7 em per character, are stacked upward, so a cluster of slow
  frames stays readable (DOOM Ants) and 1 beside 7 never reads as 17
  (UT Ants). A stack that rises above the plot ends under the band
  labels. A sentence under the graph says what the markers are: "Each
  numbered marker is one of the worst frames, numbered in the order
  the worst-frames table below lists them." (Vestige).
- **`--fps N` adds one budget line** at 1000/N ms rounded up to three
  places, as `floor`'s window check uses (§ 4.7). It is dashed and
  labelled in text, with N as typed: "60 fps budget: 16.667 ms",
  "59.94 fps budget: 16.684 ms". The label is under the plot, on a
  row of its own beside a piece of the dashed line, never over the
  data. A sentence under the graph repeats it, since a screen reader
  or a search of the page skips the graph's own text: "The dashed line
  is the 60 fps budget: 16.667 ms." (UT Ants, Vestige). Without `--fps`
  there is none.
- **Long runs are drawn in columns.** The graph draws at most 1200
  columns (UT Ants). With N frames drawn, counted after the stop above
  and not by frame number, and N over 1200, column i, from 0, holds
  the drawn frames from position ⌊i·N/1200⌋ up to, not including,
  ⌊(i+1)·N/1200⌋. Each column is a bar from its fastest to its slowest
  wall, across the time its frames span; columns are not joined. So
  one slow frame stays as tall as it was. Whenever columns are drawn,
  a sentence under the graph says so: "6000 frames are drawn as 1200
  columns; each shows its fastest and slowest frame." (Vestige). Each
  marker stays at its own frame's end and wall.
- **Nothing is said by colour alone, or by hovering.** Every label is
  SVG text, not a picture of text. The data line is solid, the budget
  line dashed, and the markers are shapes, so they read apart in
  greyscale (Vestige). The graph has no `<title>` element and no
  `title` attribute, so no fact is in a tooltip (DOOM Ants).
- **The graph has `role="img"`** and a label of one sentence giving
  the median wall of the frames drawn and the slowest of them: "Frame
  time against time: median wall 16.000 ms; slowest frame 100.000 ms,
  frame 50, at 0.900 s." (Vestige).
- **A run with no frame to draw**, none with a `frame/wall`, has the
  sentence "No frame has a wall, so there is no graph." in the graph's
  place.

**The page is for normal vision first** (the owner, 2026-11-17),
replacing the 20 px default the engines had agreed.

- **By default**, text is the browser's own size. The data line, the
  budget line and the markers' outlines are at least 0.125rem wide,
  2 px at the usual 16 px default (UT Ants, DOOM Ants). Contrast is at
  least 4.5:1 for text, and 3:1 for the line, the budget line and the
  markers, against the background and against every band fill; band
  edges are at least 3:1 against the background (WCAG 2.2 AA; DOOM
  Ants). Grid lines may be lighter, since they carry no data.
- **Sizes are in `em` or `rem`, never `px`.** The graph is 75rem wide,
  1200 px at the usual default, over a view box 1200 units wide, so 1
  unit is 1/16 rem. Inside the graph, lengths are in those units, and
  grow with it (UT Ants, Vestige). So the browser's zoom grows the
  graph and its labels together, and which bands are labelled never
  changes. The graph sits in its own box, which scrolls sideways in a
  narrower window; the sentences wrap and never scroll (Vestige).
- **A "Larger text and lines" switch** is first on the page. It works
  without script. Turned on, the page's root text is 1.25rem, 20 px at
  the usual default, so the graph and everything in it grows by 1.25
  too. Every contrast named above is then at least 7:1, and grid lines
  at least 3:1. The same applies under `prefers-contrast: more`.
- **The page has dark colours of its own**, used on screen under
  `prefers-color-scheme: dark` and never in print, at the same contrasts, the switch and
  `prefers-contrast: more` included. Each set names its scheme with
  `color-scheme: only`, so a browser that darkens pages itself leaves
  the page alone: one left the graph's labels dark on dark. Where the
  browser darkens pages but asks for light, the page stays light
  (FLED-0145).
- **In print the graph fits the paper**, which cannot scroll: the page
  is landscape, and a graph wider than the paper shrinks to its width,
  keeping its shape. Its labels and lines shrink with it, below the
  sizes this section gives for the screen, and the switch grows only the
  sentences and tables. A table wider than the paper is cut off
  (FLED-0146).

### 4.22 A quiet GPU before a run

FLED-0135 builds this. The design was agreed with the three engines
2026-12-17: a run started while another program keeps the GPU busy
measures that program too.

```
quiet [--seconds S] [--max-gpu-busy N] [--wait-s T] [--device PDEV]
```

Exit 0 when the GPU was quiet; 1 when it was not; 3 for a bad flag, or
when no device is found. Defaults: `--seconds 15`,
`--max-gpu-busy 10`, `--wait-s 0`. It reads what § 4.6.1's helper
reads, on Linux with a driver giving `gpu_busy_percent` and
`drm-engine-gfx` (amdgpu does).

- **The devices** are those with a
  `/sys/bus/pci/devices/PDEV/gpu_busy_percent` file, each judged and
  named by its `drm-pdev` (`0000:30:00.0`), never a card number.
  `--device PDEV` judges that one alone. No such device, or a
  `--device` naming none, is exit 3, its message saying which. A run
  file records no device, so the command cannot pick the run's own; a
  desktop on another GPU fails the call until `--device` leaves it out
  (Vestige). A device the kernel has powered down
  (`power/runtime_status` is `suspended`) reads as 0, and its busy
  file is not read: amdgpu refuses that read, or on some kernels wakes
  the device for it (UT Ants, Vestige), and the device is idle.
- **Readings and windows.** Each device's busy percent is read every
  100 ms from the start, by a schedule fixed at the start: reading k is
  due k × 100 ms after it, and a late reading is taken at once and
  keeps its place. Window w holds readings 10w to 10w + 9: one second,
  as `gpu_busy_pct.peak`'s windows (§ 4.2). A window's percent is the
  mean of its readings that succeeded, and null when none did. A failed
  read is skipped.
- **Quiet.** A device is quiet over a window whose percent is at most
  `--max-gpu-busy`; a null window is not quiet. The GPU was quiet when,
  for S windows in a row, every device was. Without `--wait-s` the call
  reads S windows and judges those. With `--wait-s T` it goes on for up
  to T more windows and stops at the first S quiet windows in a row; the
  result says how many seconds it waited. 15 s, since bursts about
  10 s apart spoiled DOOM Ants' runs.
- **The processes.** One scan of `/proc` before the first reading and
  one after the last, as § 4.6.1's `fled_gpu_finish` reads them: a
  client is a `drm-client-id` on a `drm-pdev`, matched between the
  scans by both, whichever process holds it; its GPU time is
  `drm-engine-gfx` plus `drm-engine-compute`, a missing line 0. A
  process's growth is the sum over the clients it holds at the end of
  each one's growth since the start, a client new since then counting
  its whole time; one that shrank counts 0. Each device lists the
  processes whose growth on it is above 0, highest first, with their
  `/proc/PID/comm` name and the growth in ms. A process that ended
  before the last scan is not listed. The scans are outside any timed
  run, so their cost (§ 4.6.1) does not matter here.
- **What the text names.** A device that was not quiet is named, with
  how many of the judged windows were above the limit, how many had no
  reading, and the highest; then its processes, at most five, the rest
  counted. A quiet device's processes are named too when one of its
  judged windows was above half the limit, so a near miss shows (DOOM
  Ants). Processes whose files cannot be read, other users' or root's,
  are counted; the count is named only for a device above the limit
  where no process that can be read grew, since the GPU time may be
  theirs. When a window was above the limit, the text ends with the
  advice below.
- **A desktop's own load.** A compositor's effects can keep an idle
  desktop at 8 to 14 % (UT Ants, with a screen magnifier); `--help`
  and the guide say `--max-gpu-busy` may need raising there. 10 is the
  limit of the `gpu_load` warning (§ 4.9), so a run started after a
  pass does not carry it.
- **Bounds:** `--seconds` a whole number from 1 to 3600, `--wait-s`
  a whole number from 0 to 86400, `--max-gpu-busy` a number from 0 to
  100; anything else is exit 3. An interrupt (Ctrl-C) while it reads is
  exit 3 with nothing printed on standard output.
- **`result`** holds `seconds`, `max_gpu_busy`, `wait_s`,
  `waited_s` (0 without a wait), `unreadable_processes`, and
  `devices`: for each, its `pdev`, `quiet` (a boolean), `windows`
  (every window's percent in order, the judged ones last, one place
  rounded half up, null when no reading succeeded), `highest_pct` (of the judged
  windows) and `processes` (each `pid`, `name`, `gpu_ms`, three
  places). The JSON lists every process, whatever the text names
  (UT Ants, DOOM Ants: a steady floor or a spike tells a compositor
  from a burst).

### 4.23 Explaining a slow frame

FLED-0134 builds this. The design was agreed with Vestige and DOOM
Ants 2026-12-17: finding why a frame was slow took a debugger.

```
explain RUN [--top N | --frame K] [--warmup-s S] [--all-frames]
```

It judges nothing. Exit 0 once the file is read, with a slow frame or
none; 3 when it cannot be read or breaks the format, with § 4.8's error
result, as `report`'s; 3 for a bad flag, with nothing on standard
output. It reads frames as § 4.20 says: by default, the application's.

- **Neighbours.** A frame's neighbours are the frames with a
  `frame/wall` among the 30 frames before it and the 30 after it that
  the run as read holds, a hole in the numbers skipped, in its segment (`ledger.frame_segment`), leaving out the frame
  itself and any frame holding `event/cut`. Near the run's or a
  segment's edge there are fewer. A frame with a `frame/wall` and fewer
  than 10 neighbours is not judged; `too_few_neighbours` counts it,
  whatever `--top` or `--frame` asks.
- **Slow.** A frame is slow when its `frame/wall` is over 1.5 times the
  median of its neighbours' walls; exactly 1.5 times is not. Its excess
  is its wall less that median. Every median here is exact, in
  thousandths, and of an even count the lower middle (`stats.median`).
  A frame holding `event/cut` is judged as any other.
- **Which frames.** Without `--frame`, the `--top N` slow frames by
  excess, largest first, a tie to the lower frame number;
  `slow_frames` counts every slow frame. A slow frame that ends inside
  the first `--warmup-s` seconds, placed in time as § 4.7 places it, is
  not among them: start-up frames crowd out the hitches in play
  (Vestige). Past a stop in the timeline, such as a missing frame, a
  frame's place is too early by an unknown time, so it is ranked.
  `slow_in_warmup` counts those, and the text says how many
  it left out. A frame inside the warm-up is still a neighbour. `--frame K` explains frame K
  whatever its time; with fewer than 10 neighbours the text says so and
  nothing is explained.
- **The rows compared** on a frame: each `cpu` and `gpu` row at any
  depth, where the frame has that category's span (INV-5);
  `cpu_remainder` and `gpu_remainder`, worked out per frame (§ 4.4),
  kept on an imported run (§ 4.18), where with no passes each is the
  whole span and shows whether the CPU or GPU work grew;
  `frame/fence_wait` and `frame/present_wait`; and each `ext` row.
  Never `mem`, `event` or the other `frame` rows. A row's growth is
  its value on the frame less the median of its value over the
  neighbours, a neighbour without the row counting 0: a pass run on a
  timer shows its whole time. A `cpu` or `gpu` row's median is over
  the neighbours with that category's span, since a missing GPU result
  is never 0 ms (INV-5); with no such neighbour the row is not compared.
- **Listed rows.** A row is listed when it grew by 0.100 ms or more. An
  `ext` row is listed when it grew at all, in its own unit, in a list
  of its own, never ranked with the ms rows. Each list runs largest
  growth first, a tie by category, then name.
- **A row's parent** is the nearest earlier row on the frame, in file
  order, of its category and at a depth one less; with none, it has no
  parent. Remainders and waits are at depth 0 with no parent, whatever
  depth a wait is written at.
- **The GPU work before.** A frame whose `frame/fence_wait` or
  `frame/present_wait` is listed may have waited for the GPU work of an
  earlier frame (DOOM Ants). So `explain` looks at the frames before it,
  as many as the header's `frames_in_flight`, at most 3, and 2 when it
  is absent or below 1. Which of them an engine waits for depends on where
  in the frame it waits: DOOM Ants' waits for the one before, UT Ants'
  for the second before. A generated frame left out (§ 4.20) is not
  counted, and a hole in the numbers ends the walk. Each is
  set against its own neighbours, 10 or more, and is named when its
  `frame/gpu_span` grew by 0.100 ms or more, with its listed `gpu` rows.
  It is a fact beside the wait, not the wait's proven cause.
- **Time outside the rows.** `outside_ms` is the excess less what each of
  `frame/cpu_span` and the waits the frame records grew, one that shrank
  counting 0. These run one after another, so their growths add up.
  Medians of parts do not add up to the wall's median, so it is never
  more than the frame's own wall less those rows, nor below 0.
  `frame/gpu_span` is not taken off: GPU work overlaps them, and holds a
  frame up through a wait (DOOM Ants). Time lost inside `cpu_span` shows
  as the `cpu` row it fell in, or as `cpu/cpu_remainder`; a driver's
  wait inside an ordinary call is such time (Vestige). It is null when
  it cannot be known:
  - the frame, or every neighbour, has no `frame/cpu_span`;
  - the frame lacks a wait row a neighbour has, and rows were dropped or
    the run did not finish;
  - its wall holds that of a generated frame left out (§ 4.20), whose
    waits are not read.
- **Events.** Every `event` row on the frame, and on the frame numbered
  one less when the run as read holds it, each its name and value, in
  file order: `event/cut`, `event/tic`, `event/not_displayed` and an
  engine's own names alike (§ 4.4).
- **The text.** The opening sentences say how many of the frames judged
  were slow, and how many had too few neighbours. Then one line per
  frame explained: its number, segment and wall, its neighbours' median
  and their count; then up to five depth-0 rows (`cpu` and `gpu` rows,
  remainders and waits), largest growth first, each as
  `gpu/shadows +6.100`. A depth-0 row is followed by the deepest row
  under it holding more than half its growth, as
  `(of which gpu/cascade3 +5.800)`: from the depth-0 row, step each
  time to the child that grew most, while that child grew by more than
  half the depth-0 row's growth. So no millisecond is counted twice
  (Vestige, DOOM Ants). With no depth-0 row listed, the line says none
  compared grew by 0.100 ms, and, where the excess is 0.100 ms or more,
  that no single row shows where it went (UT Ants). Then `outside_ms`,
  from 0.100 ms, as "at least", naming the waits the frame records or
  saying it records none, since an engine that writes no wait row may
  have waited, as on a PresentMon import; then each earlier frame named for its
  GPU work, nearest first, as
  `frame 853, 1 before, gpu_span +35.448 (gpu/shadows +30.100)`, with the
  depth-0 row that grew most, and "application frame" where a generated
  frame left out lies between. Then the frame's events, those of the frame
  before, and how many more listed rows `--json` holds. Milliseconds
  have three places.
- **What the slow frames have in common** (FLED-0148). Without
  `--frame`, every slow frame past the warm-up is counted once, whatever
  `--top`, under the cause holding over half its excess, and at least
  0.100 ms. `cpu` work, the waits and `outside_ms` run one after another,
  so at most one of them does. GPU work overlaps them, and holds a frame
  up only through a wait. So:
  - where the engine records its waits, the cause is the frame's `cpu`
    work, the wait that grew most, or `outside_ms`; never a `gpu` row
    (Vestige);
  - where it does not, it is the frame's `cpu` work, then its `gpu` work,
    then `outside_ms`. A `cpu_remainder` yields to `gpu` work, since the
    unrecorded wait may lie in it, as on a PresentMon import;
  - with none of these it is counted as no single row.

  A frame's waits are recorded when it has a wait row, or when a neighbour
  has one and the frame's cannot be among dropped rows.
- **A category's work** is its passes together where they grew in step,
  since a program sharing the GPU slows them all (DOOM Ants), as a drop
  in the CPU's clock does. The passes are the depth-0 rows whose median
  is 0.100 ms or more, the remainder apart. Two or more are in step when:
  - all grew, the least rate of growth over median at least half the
    greatest;
  - a tenth or more of their growth is outside the one that grew most;
  - together they grew by no less than any one depth-0 row.

  Otherwise it is the depth-0 row that grew most, the remainder included.
- **A frame under a wait** is also counted by the GPU work it may have
  waited for: of the earlier frames named for theirs, that of the one
  whose `frame/gpu_span` grew most, a tie to the nearest. Where the
  header's `pipelined` is false, and not listed in `unknown`, it is the
  frame's own. It is counted under that frame's `gpu` work holding over
  half that growth, or no single row; and as none long enough when the
  `gpu_span` grew by half the wait's growth or less, or none grew.
- The counts are given over all those frames and per segment. Each
  `event` name on one of them is counted once a frame, beside its
  count over every frame judged past the warm-up, slow or not: an event
  on most of those says little. From two slow frames, the text closes
  with them:
  - up to five causes, the most frames first, then always the counts of
    no single row and none long enough;
  - that no one cause holds most of them, when none is on over half
    (DOOM Ants), `gpu` work counted both by itself and under a wait;
  - up to five segments, unless one segment holds every frame judged (UT
    Ants);
  - up to five events.
- **Bounds:** `--top` a whole number from 1 to 1000, default 10;
  `--frame` a whole number; `--warmup-s` as `floor`'s, default 2. Both together, or a `--frame` naming a
  frame the run does not hold, one with no `frame/wall`, or a generated
  one without `--all-frames`, is exit 3, its message saying which; an
  application frame whose wall § 4.20's reading leaves unknown is named
  as that, with `--all-frames` as the way to read it.
- **`result`** holds `path`, `top` (null with `--frame`), `frame`
  (null without it), `warmup_s`, `slow_frames`, `slow_in_warmup`,
  `too_few_neighbours`, § 4.20's
  `generated_frames` and `all_frames`, `frames` and `common`. Each frame holds
  `frame`, `segment`, `wall_ms`, `median_ms`, `neighbours`,
  `excess_ms`, `outside_ms`, `rows` and `ext_rows` (each `category`,
  `name`, `depth`, `parent`, the parent's name or null, `value`,
  `median` and `growth`), `gpu_before` (each `frame`, `frames_before`,
  `gpu_span`, `median`, `growth` and `rows`), and `events` and `events_before` (each `name` and
  `value`). `common`, null with `--frame`, holds `slow_frames`,
  `judged_frames`, `causes`, `segments` (each `segment`, both counts and
  its `causes`) and `events` (each `name` and both counts). A cause holds
  `kind` (`row`, `passes`, `outside` or `none`), `category` and `name`,
  null where the kind has none, `frames`, and `waited_for`, the same four
  keys per GPU work a wait may have been for, its `kind` `row`, `passes`,
  `none` or `absent`; empty but on a wait.
  `warnings` is empty: `report` gives the run's warnings.

### 4.24 Leaving out a warm-up

FLED-0153 builds this. `floor`, `survey`, `budget` and `explain`
leave out a warm-up by rules of their own. Without one in `compare`,
it and `floor` judge different frames of one file (Vestige). Agreed
with the three engines 2026-12-23.

```
report, compare, alternate, bisect: [--warmup-s S]
```

`S` is 0 by default, so no figure or verdict changes unasked. A
negative `S`, or one of 1000000000 or more, is exit 3, as under § 4.7.
Above 0:

- **Frames ending before `S` seconds are left out**, on § 4.7's
  timeline; one ending at `S` is kept, as under `floor`. A frame with
  no `frame/wall` is left out too, since its end is unknown, as under
  § 4.12. The run's last frame is one.
- **Every figure is over the frames kept**, § 4.9's count of frames
  measured and § 4.10's `noise` included. `pacing` makes no pair with a
  frame left out. A cut on a frame kept is still judged against the
  nearest earlier frame, left out or not; one on a frame left out is not
  judged.
- **What the file says of itself stays**: its notices, § 4.20's counts
  and `shown_wall_mismatch`.
- **The same `S` holds for every run**, `bisect`'s references and a
  baseline's runs included.
- **A timeline that stops inside the warm-up**, at a missing frame
  number or a frame with no `frame/wall`, leaves the warm-up's end
  unsure, so too many frames may be left out. `compare` and `alternate`
  are then inconclusive, the reason naming the run and the frame. `bisect`
  skips on a tested run, `skip_reason` `incomplete`, and stops on a
  reference. `report` says so. A stop after the warm-up changes nothing:
  which frames the warm-up holds is known.
- **A run with no frame left** has nothing to judge, whatever stopped
  its timeline. It is a file error, as a run of only generated frames is
  (§ 4.20). The sentence names the warm-up, and why the run was cut
  short where the file shows it: no close line, dropped rows or a stop.

**What it cannot see.** It cuts by time. On a replay of a fixed number
of frames, a faster build has played further by `S`, so the two sets
keep different parts of the scene (DOOM Ants, Vestige). `--help` and
the guide say so.

**What is said.** `report` gives how many frames were left out, after
§ 4.20's sentence, and how many its figures are over. The others say
"The first 2 s of every run are left out, as --warmup-s asks.", after
any overrides and baseline, unless no run was read. So a `--measure`
name found only in the warm-up is not taken for a misspelt one. In JSON the result gains `warmup_s`, 0
without the flag, wherever it is not empty. A scene's or a variant's own
compare does not repeat it.

`alternate`'s `--warmup W` is another thing: whole runs thrown away
(§ 4.15).

### 4.25 Cost as one setting changes

FLED-0158 builds this. Runs taken at several values of one setting,
such as render scale or the number of lights, and what each step up
cost. Agreed with the three engines 2026-12-23.

```
compare --varies NAME --step VALUE FILE… --step VALUE FILE… --step VALUE FILE… [--step …]… [the § 4.10 flags]
alternate --varies NAME --step VALUE CMD --step VALUE CMD --step VALUE CMD [--step …]… --out DIR [--runs N] [--warmup W] [the § 4.10 flags]
```

**Setup.** Each of these is exit 3 before any file is read or any
command starts:

- `--varies` with `--old`, `--new`, `--base`, `--variant`,
  `--baseline` or `--by-scene`; `--step` without `--varies`.
- A `NAME` outside § 4.16's rule for a variant's name.
- Fewer than three steps, two being one compare, or a value given
  twice: `0.5` and `0.50` are one value.
- A `VALUE` that is not a number, is below 0, is 1000000000 or more, or
  has more than nine decimal places.
- Under `compare`, fewer than three files in a step. Under `alternate`,
  every § 4.15 setup error, for each step's command.

**`NAME` is a header field, or a label.** When the runs' headers hold a
field of that name:

- Every run must hold its step's `VALUE` there, compared as numbers, so
  `0.500` matches `0.5` (DOOM Ants), and rounded to the nine places a
  `VALUE` can have, so `0.6666666666666666` matches `0.666666667`. One
  that differs, is listed in `unknown`, or is absent from only some runs
  is exit 3, naming the run.
- A field that is not a number, such as `resolution`, is exit 3: give
  the setting a label, and let the field differ with `--override`.
- A compare-blocking field may then differ with no `--override`. It is
  listed in `overrides` all the same.

Otherwise `NAME` is a label, such as `lights`. Nothing can check its
values, and the text says so. A label's steps may differ in other
fields too, such as `scene` and `inputs` where each count is a scene of
its own: each needs its `--override`, and is named (Vestige).

**Steps are judged in number order**, whatever order they are given in.
Each is § 4.10's compare with the step before as the old set, unchanged,
and its runs are named by the step: `render_scale_0.5-1`. Without
`--measure`, only the `frame/wall` median is judged. Each step gives:

- its centre, and its own runs' spread;
- the change from the step before, with § 4.10's verdict on it;
- **the cost per 1 more**: that change divided by the difference in
  `VALUE`, to six significant figures. It holds between those two steps
  and says nothing past them; `--help` says so (Vestige). No line is
  fitted: render scale's cost follows its square (UT Ants, DOOM Ants);
- the change from the first step, which is not judged. It is null from the
  first refused step on: those runs were not comparable.

**Exit codes.** 0 when every step was judged, 2 when one was not, 3 for a
refusal. Never 1: a setting that costs more is an answer, not a failure.
A step is not judged when its compare is inconclusive; and, past what a
compare asks, when any judged measure is `noisy` or `too_few`, or is not
in every run of the two steps. In a kind § 4.10 counts as short, such a
measure is passed over where a longer kind has it too, and the text names
the kind. A step that refuses makes the verdict `error`; the others keep
their figures and reasons. A `--measure` name no run has is exit 3, as
under § 4.10, and so is no `frame/wall` in any run without the flag.

**`vsync_on`** warns, when `frame/wall` is judged, that a run has
`vsync` on: the display may then hold the frame time still, and a cost
read as nothing (UT Ants). No header field says a run had a frame cap.
A warning about a step in two compares is given once, and
`not_interleaved` names its two steps.

**`alternate`** runs the steps forwards, then backwards, as § 4.15 orders
its sides, so a slow drift does not land on the last step. Under
`compare`, steps taken as blocks give `not_interleaved`.

**The result** holds `varies`, `in_header`, `steps` (`name`, `value`,
`reason`, null when judged, and `compare`, null for the first),
`stepped_measures` (a measure's fields, and in its own `steps` each
`value`, `centre`, `spread`, `from_previous` and `from_first`),
`measures_asked` (`--measure`'s names) and § 4.16's floors, limits and
`all_frames`. A figure no compare gives is null. The text gives one table a
measure, and its opening sentences name five measures at most.

### 4.26 A second look at a noisy measure

FLED-0054 builds this. § 4.10 calls a change above the runs' range, and
a range only widens as runs are added, so more runs make `noisy`
likelier. Agreed with the three engines 2026-12-23; off by default, so no
gate changes its answer unasked.

```
compare, alternate: [--settle]
```

With it, each compare, a scene's, a variant's or a step's included, looks
again at every measure § 4.10's table leaves `noisy`. Every other verdict
stands. For one measure:

- **The differences** are each new run's value less each old run's.
- **The range** is what is left when, from each end, as many are dropped
  as chance could put there: the exact Mann-Whitney count, in integers,
  at 1 in 200 an end. It holds the change with 99% confidence.
- **The confidence is shared** over the noisy measures of that compare:
  with *k* of them, 1 in 200·*k* an end (UT Ants). Scenes, variants and
  steps are not corrected for, as under § 4.10.

| Verdict | When |
|---|---|
| `slower` | the range is above 0, and the change is at least the floor |
| `faster` | the range is below 0, and minus the change is at least the floor |
| `unchanged` | the range is inside the floor on both sides |
| `noisy` | otherwise; or too few runs for a range; or a change outside its range |

The change is a difference of medians, so it can lie outside the range
where the runs fall into groups, such as two clock speeds. More runs
would not mend that, and the reason says so.

The verdict stands wherever § 4.10's would, in the exit code too. A mem
measure's words are § 4.10's. The change, spread, floor and
`smallest_change` stay the first look's, so the text gives no smallest
change for a measure looked at again. `outlier_run` stays too, but its
advice is to steady the runs: re-running one alone breaks a set. Where
it names a run in the segment kind the reason is about, the reason says
that run stands apart, and to find out why, before what would settle the
measure, since a number of runs reads as a plan (DOOM Ants, FLED-0162).

**The fewest runs** a set that give a range are 5 for one noisy measure,
6 for two, 7 for five and 8 for twenty. Fewer decide nothing, and the
reason says how many are needed, or to name fewer measures (Vestige).
Every noisy measure of a compare counts, shown or not, so `--varies`
gains from `--measure frame/wall:median`. Unequal sets can give a range
with fewer in one: 3 runs against 20 do.

**The runs needed**, for a measure still `noisy`: *n*·(half the range ÷
the gap)²·7/4, rounded up and at least one more than *n*, the larger
set's runs. The gap is from the change to 0, or to the floor for a
change under it. The 7/4 settles it about 4 times in 5, not half the
time, were the change seen the real one. The reason gives it, or says it
is over 100, `alternate`'s most.

**How well it works.** Simulated 2026-12-23 for one measure, normal
noise with a standard deviation of 3%, the default 3% floor; refute by
simulating it. How often each look calls a real slowdown `slower`:

| Runs a set | 6%, first look | 6%, second | 9%, first look | 9%, second |
|---|---|---|---|---|
| 5 | 23% | 41% | 58% | 81% |
| 8 | 7% | 75% | 39% | 99% |
| 12 | 1% | 95% | 20% | 100% |
| 20 | 0% | 100% | 5% | 100% |

- With no change, 5 runs or more a set are called `slower` or `faster`
  under 1% of the time, where both sets scatter alike. Where they do
  not, it can be more: 6% for 5 scattered runs against 20 steady ones, as
  a baseline file can give, and 2% for 12 against 12 at 8% and 1% noise.
- **Adding runs until a verdict comes breaks that**: looking at 5, 8 and
  12 runs calls a false change 1.5% of the time, and at 3, 5, 7 and so
  on to 29, 6.8%. So the text says to pick the number first and take
  fresh sets (the three engines), and `alternate` does not add runs.
- Fresh sets of the runs needed, estimated from 5 noisy runs a set,
  settled 81% of the time with no real change, 82% at 4.5% and 94% at
  6%. Near the floor they seldom do: 23% at 2% and 42% at 3%. So the
  reason says they may settle it, not that they will.

It assumes sets run in turn; `not_interleaved` warns where they were
not (DOOM Ants).

**What is said.** One opening sentence says what the second look is,
after any overrides. A `slower` or `larger` it finds is worded by its
range, not by the spread. A plain compare's text lists every measure
looked at in a table; a scene's, a variant's and a step's ranges are in
`--json`. More than 100 runs a set is exit 3, since the counting grows
with their cube; `alternate` refuses such a baseline before any run.

**The result**: such a measure gains `second_look`: `low` and `high`,
the range, null with too few runs; `looks`, *k*; `fewest_runs`; and
`runs_needed`, null when settled, without a range, with no gap, or with
the change outside its range.

### 4.27 One answer from pairs of runs

FLED-0161 builds this. A build run once on each of many scenes gives no
scene the three runs a side § 4.14 asks for, and pooling the scenes makes
the difference between them the spread. Each scene's own difference still
says which way it went. Agreed with the three engines 2026-12-23.

```
compare --pair-by scene|order --old FILE… --new FILE… [the § 4.10 flags but --settle]
```

**Setup.** `--pair-by` with `--by-scene`, `--settle`, `--baseline`,
`--base`, `--variant` or `--varies` is exit 3. A pair is one old run and
one new run:

- **`scene`** pairs the runs of one header `scene`. Two runs of a scene on
  one side is exit 3, naming both: which to take is not ours to pick.
- **`order`** pairs the first old run with the first new one, and so on,
  for repeats of one scene. Sides of unlike length are exit 3, and so is a
  file given twice under either: one measurement is not two pairs, nor a
  build compared with itself.

**A pair is left out** when a side has no run, a run cannot be read, breaks
the format, has no `frame/wall` or changed scene since it was first read, the two runs refuse
under § 4.10, either is incomplete, or either was taken under load. Each is
named with its reason. An `--override` applies to every pair.

**The judging** is by signs. For each measure, over the pairs whose runs
both hold it:

- **The change** is the middle of the pairs' differences, new less old; of
  an even number, the mean of the two middle ones.
- **The percent** is the middle of each pair's own change in percent of its
  old run, not the change over some middle frame time (DOOM Ants, Vestige).
  From 0 to something is more than any percent, and is null in the result;
  so is a middle between one such rise and one such fall.
- **The range**, of each, is what is left when, from each end, as many are
  dropped as chance could put there: the exact binomial count, in integers,
  at 1 in 200 an end. It holds the middle change with 99% confidence.
- **The confidence is shared** over the measures that enough pairs hold for
  one measure alone to be judged: with *k* of them, 1 in 200·*k* an end.

Counting asks only that the pairs are independent. § 4.26's ranks would
also ask that differences scatter evenly round their middle, which scenes of
2 ms and 20 ms do not promise. A segment kind is a measure of its own, as
under § 4.10.

| Verdict | When |
|---|---|
| `too_few` | too few pairs for a range |
| `slower` | the range is above 0, and the change reaches both floors |
| `faster` | the range is below 0, and the change reaches both floors |
| `unchanged` | the range is inside either floor on both sides, or is 0 to 0 |
| `noisy` | otherwise |

The floors are `--min-ms`, or `--min-mb` for a mem measure, and never finer
than the GPU clock's tick for a GPU one; and `--min-pct` against the
percent. A mem measure's words are § 4.10's. **A pair whose runs are equal**
goes neither way: it stays among the pairs, so it can hold a range at 0, and
the text says how many there were (DOOM Ants, Vestige).

**The fewest pairs** are 8 for one measure, 9 for two and 10 for three. So
only the `frame/wall` median is judged unless `--measure` names others.
§ 4.10's 1000 frames for a `:p99` are not asked for: a value that is one
slow frame makes its pair's sign chance, and the count allows for chance.

**How well it works.** Worked out 2026-12-23 for one measure and normal
noise; refute by working the binomial out again. *Noise* is the standard
deviation of one pair's difference, and the slowdown reaches the floors:

| Pairs | May go the other way | Slowdown of 0.5 noise | of 1 | of 2 |
|---|---|---|---|---|
| 8 | 0 | 5% | 25% | 83% |
| 20 | 3 | 9% | 61% | 99.9% |
| 68 | 22 | 66% | 99.98% | 100% |

With no change, `slower` or `faster` is said under 1% of the time.

**The command's verdict**, first match wins:

1. `error` (exit 3) for a `--measure` name no run read has, as § 4.14, or
   when no pair could be judged.
2. `inconclusive` (exit 2) when a pair was left out or a file belongs to no
   scene that can be told, whatever the figures say: a broken scene must not
   vanish into an answer (the three engines). The figures are still given,
   marked as not the verdict (DOOM Ants).
3. `fail` (exit 1) when a measure is `slower` or `larger`.
4. `inconclusive` (exit 2) when a measure asked for is `too_few` in every
   segment kind, or in no pair; when 8 pairs or more hold a kind or a depth of
   one, but too few to judge it hold it in both runs, as where one build
   renamed it; or when any is `noisy`. Any other `too_few` kind beside a
   judged one is passed over, and named.
5. `pass` (exit 0) otherwise.

**Warnings.** Each run's own, and § 4.10's on what differs between two
sets, open with the pair's name. `mixed_build` and `not_interleaved` are
over all the pairs judged. **`same_side_first`** warns that one build started first
in every pair: running in turn does not cancel what running second does, and
signs cannot see it (DOOM Ants). `--help` says to swap. `noisy_run` and
`outlier_run` are not given. § 4.24's sentence on the warm-up is given once a
pair is judged.

**The text** gives each measure's change, both ranges, the pairs each way,
the pairs only one run holds the measure in, and the floors (UT Ants); that
it judges the scenes together, not any one; that a `noisy` measure whose whole
range is one side of 0 changed, but not clearly by enough; and a table of the ten pairs
that moved most in percent, unjudged.

**The result** holds `pair_by`; `pairs` (`name`, `old`, `new`, `first`, the
side that started first, and `reason`, null when judged); `unread`, as
§ 4.14's; `pair_measures` (a measure's fields, `verdict`, `pairs`,
`fewest_pairs`, `one_sided`, `rose`, `fell`, `equal`, `change`, `low`,
`high`, `change_pct`, `low_pct`, `high_pct`, `floor` and `differences`, each
pair's `pair`, `old`, `new`, `change` and `change_pct`); `one_run_only`, the
measures asked for that no pair holds in both runs (a measure's fields, and
how many `old` and `new` runs do); `measures_asked`; and
§ 4.16's floors, limits and `all_frames`. `alternate` does not take
`--pair-by`: no engine needs it.

## 5. Invariants

Each clause names its fixture under `tests/fixtures/` and the one rule that fixture
breaks.

- **INV-1** — A file whose first line is not a `# frameledger` header
  fails `check` with exit 1 and fails `report` and `floor` with exit 3.
  *Test:* `tests/test_check.py::test_missing_header`, fixture
  `no-header.csv` (valid in every other way).
  *Breaks when:* the reader skips blank or unknown lines looking for a
  header further down.

- **INV-2** — A file with `schema` greater than the analyser's fails
  with exit 3 and a message naming both versions; a file with an older
  supported schema is read.
  *Test:* `tests/test_check.py::test_schema_versions`, fixtures
  `schema-99.csv` and `schema-1.csv`.
  *Breaks when:* the reader ignores `schema`.

- **INV-3** — The same rows with LF and with CRLF line endings give
  byte-identical `report --json` output.
  *Test:* `tests/test_ledger.py::test_crlf_equals_lf`, fixture
  `small-run.csv` and its CRLF copy made by the test.
  *Breaks when:* `\r` stays on the last field and `value` fails to
  parse, or a name gains a trailing `\r`.

- **INV-4** — Rows are joined on `(run_id, frame)` whatever their
  order: a file with each frame's GPU rows written two frames late gives
  the same `report --json` as the file in frame order.
  *Test:* `tests/test_ledger.py::test_late_gpu_rows`, fixtures
  `in-order.csv` and `gpu-late.csv` (same rows, reordered).
  *Breaks when:* the reader assigns rows to the most recent frame seen.

- **INV-5** — A frame with no `frame/gpu_span` row is counted in
  `missing_gpu_frames` and left out of GPU statistics; it is never
  counted as 0 ms.
  *Test:* `tests/test_report.py::test_missing_gpu_span`, fixture
  `gpu-missing.csv` (one frame lacks the row; every other gpu_span is
  10.000).
  *Breaks when:* a missing value defaults to zero, which drags the GPU
  median below 10.000.

- **INV-6** — A `value` written with a comma decimal point or with
  other than three decimal places is a `check` breach naming the line.
  *Test:* `tests/test_check.py::test_value_format`, fixture
  `comma-decimal.csv`, whose bad values are a quoted `"1,250"` (so the
  column count is right) and `1.25`.
  *Breaks when:* the reader parses `value` with `float()` alone, which
  accepts `1.25`, or swaps a comma for a point before parsing.

- **INV-7** — `floor` returns inconclusive (exit 2) when the close line
  is missing or `rows_dropped` is above zero, even if every window and
  frame passes, and says why in the first summary sentence. A frame
  over the budget still fails it (exit 1).
  *Test:* `tests/test_floor.py::test_unfinished_and_dropped`, fixtures
  `passing-run.csv`, the same without its close line, and the same
  with `rows_dropped` 3; `tests/test_floor.py::test_frame_failure_stands_under_drops`,
  `fast-with-one-spike.csv` with `rows_dropped` 1.
  *Breaks when:* `floor` judges only the rows it has, or lets a drop
  excuse a slow frame.

- **INV-8** — A window passes when the mean `frame/wall` of the frames
  ending in it is at most 1000/`--fps` ms rounded up to three places: 58
  frames of 16.000 ms and one of 71.000 ms end inside one window, a
  mean of 16.932 ms, so it fails `--fps 60`, although the mean of the
  per-frame rates is above 61. Frames of exactly 16.667 ms pass, even
  in a window holding only 59 of them. Frames locked to 144 Hz or
  59.94 Hz, their walls either side of 1000/N, pass at that rate. A
  frame ending exactly on a window's end belongs to the next window.
  *Test:* `tests/test_floor.py::test_window_rate`, fixtures
  `one-hitch.csv` (that second, just after the warm-up, followed by
  full 60 FPS seconds) and `edge-frame.csv` (59 frames of 16.100 ms,
  then one of 51.100 ms ending exactly at the window's end, which would
  raise the mean to 16.683 ms if counted);
  `tests/test_floor.py::test_steady_frame_time_passes`,
  `exact-budget.csv` with `--warmup-s 1.98339`, each with `--no-frames`
  so only the window check can fail;
  `tests/test_floor.py::test_vsync_rates_pass`, walls built from
  display ticks rounded to whole microseconds.
  *Breaks when:* the window is judged by the mean of 1000/wall or by
  counting its frames against N, or the timeline is summed in floating
  point, or windows are closed at both ends, or 1000/N is rounded to
  the nearest.

- **INV-9** — One frame over `--budget-ms` fails `floor` (exit 1) even
  when every window passes; `--no-frames` turns that check off;
  `--allow-frames 1` tolerates exactly one; a 16.667 ms frame passes the
  default 60 FPS budget.
  *Test:* `tests/test_floor.py::test_single_frame_budget`, fixtures
  `fast-with-one-spike.csv` (120 FPS windows, one 30.000 ms frame) and
  `exact-budget.csv` (every frame 16.667).
  *Breaks when:* only windows are judged, or the allowance is
  off by one.

- **INV-10** — With `pipelined` false, `report` sets
  `bound_by.applies` to false and its summary says the CPU/GPU share
  does not apply.
  *Test:* `tests/test_report.py::test_bound_by_not_pipelined`, fixtures
  `pipelined.csv` and the same with `pipelined` false.
  *Breaks when:* the share is printed from `gpu_span > cpu_span`
  regardless.

- **INV-11** — The remainder is the span minus the sum of that
  category's depth-0 rows; depth-1 rows are not subtracted.
  *Test:* `tests/test_report.py::test_remainder`, fixture
  `nested.csv` (gpu_span 10.000; depth-0 rows 4.000 and 3.000; a
  depth-1 row 2.000 under the first) → `gpu_remainder` 3.000.
  *Breaks when:* every depth is subtracted, giving 1.000.

- **INV-12** — Static statistic values come out of `report --json`
  as the exact strings written.
  *Test:* `tests/test_report.py::test_static_exact`, fixture
  `static-hash.csv` holding `"17436423623014656123"`.
  *Breaks when:* the value is converted to a float on reading.

- **INV-13** — The text report's opening sentences equal the JSON
  `summary` array, in order.
  *Test:* `tests/test_render.py::test_text_matches_json`, over every
  fixture.
  *Breaks when:* text and JSON are built separately.

- **INV-14** — The writer header compiles with no warnings as C99 and
  as C++17 under GCC, Clang and mingw-w64 at
  `-Wall -Wextra -Wpedantic -Werror`, and its object file references no
  allocation, file I/O or `printf`-family symbol.
  *Test:* `tests/writer/test_compile.sh`, which also builds one C file
  and one C++ file into one program sharing a writer, and runs `nm -u`
  on each object. On macOS it builds and runs with Apple's Clang alone
  (FLED-0038); on Windows, with mingw-w64's own GCC alone (FLED-0087).
  *Breaks when:* the header calls `malloc`, `fopen` or `snprintf`, uses
  syntax one language rejects, defines a function not `static inline`,
  or lacks the `extern "C"` guards.

- **INV-15** — With a buffer that fills, `fled_row` returns
  `FLED_DROPPED`, and the close line's `rows_dropped` equals the number
  of such returns.
  *Test:* `tests/writer/test_writer.c::test_drops`, a buffer sized for
  the header plus ten rows, fed twenty.
  *Breaks when:* the close line is not reserved and itself gets
  dropped, or drops are not counted.

- **INV-16** — Writer output passes `check`, with `setlocale(LC_ALL,
  "de_DE.UTF-8")` in force.
  *Test:* `tests/writer/test_writer.c::test_output_conforms`, piped to
  `check`.
  *Breaks when:* the writer formats numbers through the locale.

- **INV-17** — `fled_row` rejects a name over `FLED_NAME_MAX` bytes
  with `FLED_BAD_ARG` and writes nothing, so no row exceeds
  `FLED_ROW_MAX`.
  *Test:* `tests/writer/test_writer.c::test_name_limit`, a 65-byte name.
  *Breaks when:* the name is truncated or written whole.

- **INV-18** — `floor` starts a new window at the end of every frame
  carrying `event/cut` and closes the one open when it starts, so that
  frame is in no window, and skips, and
  counts in `windows_skipped`, every window shorter than one second;
  with no full window the window check is inconclusive.
  *Test:* `tests/test_floor.py::test_cuts_and_partial_windows`,
  fixtures `cut-mid-second.csv` (a 0.5 s stretch of 20 FPS frames
  between two cuts, the rest at 60 FPS) and `short-views.csv` (every
  view under one second); `tests/test_floor.py::test_cut_frame_is_left_out_of_windows`
  (a 400 ms cut frame), `tests/test_floor.py::test_long_cut_frame_overlaps_no_window`
  (a 3000 ms one) and `tests/test_floor.py::test_cut_on_a_window_boundary`.
  *Breaks when:* windows ignore cuts, so the slow stretch drags a mixed
  window below 60, a cut frame is counted in a window, a cut frame
  longer than a second leaves windows no frame ends in, or a partial
  window is judged.

- **INV-19** — The writer rounds to thousandths with ties away from
  zero: `0.0625` is written `0.063` and `-0.0625` is written `-0.063`.
  *Test:* `tests/writer/test_writer.c::test_rounding` (both values are
  exact in binary, so the tie is real).
  *Breaks when:* the writer truncates, or rounds ties to even.

- **INV-20** — `fled_row` returns `FLED_BAD_ARG` and writes nothing for
  NaN, infinity and 1e9.
  *Test:* `tests/writer/test_writer.c::test_bad_values`.
  *Breaks when:* the value is formatted without a range check, writing
  an over-long row or `nan`.

- **INV-21** — A negative `gpu` value is read, kept, and named in the
  opening sentences of `check` and `report`; a `frame/wall` of zero or
  less is a `check` breach; the last frame's missing `frame/wall` is
  neither.
  *Test:* `tests/test_check.py::test_negative_and_last_wall`, fixture
  `negative-gpu.csv` (one gpu row of -0.004, a run whose last frame has
  no wall) and `zero-wall.csv`.
  *Breaks when:* negatives are clamped or rejected, or the last frame
  is reported as missing its wall.

- **INV-22** — `fled_consume` frees space: a buffer sized for ten rows
  takes thirty when the engine consumes after every ten, with no drops.
  *Test:* `tests/writer/test_writer.c::test_consume_reuses`.
  *Breaks when:* consumed bytes are only marked, not reclaimed.

- **INV-23** — A run that differs from `passing-run.csv` in one header
  field gives that field's § 4.9 warning under `report` and `floor`,
  with the same verdict and exit code, and its message names the value:
  `build_type` `"Debug"`, `renderer` `"LLVMpipe (LLVM 19)"`, `device`
  `"GDI Generic"`, `load.start` 0.51, `gpu_busy_pct.start` 11.
  `load.start` 0.5 and `gpu_busy_pct.start` 10 give none.
  *Test:* `tests/test_trust.py::test_header_warnings`, runs built from
  `passing-run.csv`'s rows with the header changed by the test.
  *Breaks when:* a match is case-sensitive, a threshold is `≥` rather
  than `>`, or a warning turns the pass into another verdict.

- **INV-24** — `report` warns `too_few_frames` on 99 frames with a
  `frame/wall` and not on 100; `floor` warns on 99 frames ending after
  the warm-up and not on 100, however many end inside it.
  *Test:* `tests/test_trust.py::test_too_few_frames`, runs of 16 ms
  frames built by the test.
  *Breaks when:* `floor` counts the warm-up's frames, or the bound is
  `≤`.

- **INV-25** — `report` and `floor` warn `settling_short` when
  `settled_frames` is 3 and `settling_frames` 4, and not when both are
  4 or either is absent.
  *Test:* `tests/test_trust.py::test_settling`, runs built from
  `passing-run.csv`'s rows with the header changed by the test.
  *Breaks when:* the bound is `≤`, one command skips it, or an absent
  field reads as zero.

- **INV-26** — An `event/cut` on a frame whose nearest earlier frame
  has the same segment gives `cut_in_stretch` naming that frame, also
  across a missing frame; a cut where the segment changes, or on frame
  0, gives none; under `floor`, a mid-segment cut on a frame ending
  inside the warm-up gives none.
  *Test:* `tests/test_trust.py::test_cut_in_stretch`, runs built by the
  test, and `cut-mid-second.csv`, whose cuts all change segment.
  *Breaks when:* every cut warns, so `cut-mid-second.csv` does, a
  warm-up cut warns under `floor`, or a cut after a missing frame goes
  unjudged.

- **INV-27** — A run with no optional header field gives no § 4.9
  warning, and `check` gives none of them on any run.
  *Test:* `tests/test_trust.py::test_absent_fields_and_check`,
  `passing-run.csv` and its Debug copy from INV-23.
  *Breaks when:* an absent field reads as a value that warns, or
  `check` reports a trust warning.

- **INV-28** — A refused `fled_open` leaves the writer with nothing
  pending, whatever its memory held before, and refuses rows.
  *Test:* `tests/writer/test_writer.c::test_failed_open`, a writer
  filled with `0xa5` and a 16-byte buffer.
  *Breaks when:* `fled_open` returns before resetting the writer, so
  `fled_pending` hands back a stale pointer and length.

- **INV-29** — `fled_open` takes any header `fled_json_escape` built:
  DEL and control characters come out as `\u00XX`, and a byte that does
  not begin a well-formed UTF-8 character as `\ufffd`.
  *Test:* `tests/writer/test_writer.c::test_escape_opens`,
  `tests/writer/test_writer.c::test_escape_mends_utf8`.
  *Breaks when:* the escape passes a byte `fled_open` refuses.

- **INV-30** — Two sets from one build report no difference, and a
  known slowdown is reported (S4). Each run's frames are all alike:
  `frame/wall` 16.000, `frame/cpu_span` 8.000, `frame/gpu_span`
  12.000, `cpu/sim` 5.000, and a `gpu/opaque` pass. Opaque in old runs
  10.000, 10.010 and 10.020, in new runs 10.010, 10.020 and 10.030:
  every measure `unchanged`, verdict `pass`, exit 0. New runs 11.000,
  11.010 and 11.020: `gpu/opaque` `slower`, change 1.000 ms,
  `gpu_remainder` `faster`, every other measure `unchanged`; verdict
  `fail`, exit 1, and the verdict sentence names `gpu/opaque`.
  With two slower measures, the sentence names the larger change in ms,
  and of two equal in ms, the larger in percent.
  *Test:* `tests/test_compare.py::test_same_build_and_known_slowdown`,
  runs built by the test; `tests/test_compare.py::test_largest_slower_measure_is_named`.
  *Breaks when:* the compare judges one run against one run, or never
  finds a change, or a measure the runs do not move is judged changed,
  or the wrong slower measure is named.

- **INV-31** — A pass is judged by its own spread, not the frame
  total's (S16). `frame/wall` per run: old 24.900, 28.000 and 32.600,
  new 25.900, 29.000 and 33.600, so its median is `noisy` (change
  1.000, spread 7.700, floor 0.840). `gpu/opaque`: old 18.200, 18.250
  and 18.300, new 19.500, 19.550 and 19.600, so it is `slower`. Verdict `fail`, exit 1. Without the
  opaque change the verdict is `inconclusive`, exit 2. Without it, and
  with every run holding 99 frames, the one kind is short, so none is
  skipped (FLED-0137): `inconclusive` again, and the summary says every
  kind is short. INV-147 holds a short kind skipped beside a long one.
  The spread is the wider set's range, whichever set that is. A kind
  missing from a run counts 0 frames there.
  *Test:* `tests/test_compare.py::test_pass_judged_by_own_spread`,
  `tests/test_compare.py::test_spread_is_the_wider_set`,
  `tests/test_compare.py::test_short_kind_missing_from_the_first_run`.
  *Breaks when:* every measure is judged against `frame/wall`'s spread,
  so opaque is missed; or the spread is ignored, so `frame/wall` reads
  `slower`; or a short segment kind makes the compare inconclusive; or
  one set's range stands for both.

- **INV-32** — A change beyond the spread but under the floor is
  `unchanged`. Every old run's `gpu/opaque` is 10.000 and every new
  run's 10.040, a change of 0.040 ms, under the default floor of
  0.300. With `--min-ms 0.010 --min-pct 0` it is `slower`. With
  `gpu_tick_ns` 100000 (0.100 ms) in one run's header and those flags,
  it is `unchanged` again, and so is a 0.040 ms change in
  `frame/gpu_span`.
  At a floor of 0.100: a change equal to the spread is `noisy`, a change
  equal to the floor is `slower`, a spread equal to the floor is
  `noisy`. At a floor of 0, identical sets pass.
  *Test:* `tests/test_compare.py::test_floor`, `tests/test_compare.py::test_verdict_edges`,
  `tests/test_compare.py::test_zero_floor`.
  *Breaks when:* the floor is not applied, or `gpu_tick_ns` is ignored
  or left off `frame/gpu_span`, or a bound is strict where the table
  says "at least", or runs that do not vary read `noisy`.

- **INV-33** — Runs differing in a compare-blocking field are refused,
  and an override with a reason allows it (S5). `new-2` with
  `resolution` `[2560,1440]`: verdict `error`, exit 3, `refused` names
  `resolution` with every run's value. With `--override
  "resolution=upscaler test"`: compared, `overrides` holds the field
  and reason, and the first sentence names both. With the same
  override and a matching `new-2`, the first sentence still names it,
  with the warning `override_unused`. With a valid override and a
  second field differing, the first sentence is the override's and the
  second the refusal's. Two runs whose `inputs` are both `[]` are
  refused, and so are two differing only in `vsync`, or only in
  `scene`. `--override pipelined=x` and `--override resolution=` exit
  3.
  `render_scale` `1` against `1.0` compares; inputs listed in another
  order compare; a `tier` in one run only refuses. The overrides
  sentence stays first beside an incomplete run, a refusal with its
  warning sentences, and an unreadable file; a field overridden twice
  exits 3.
  *Test:* `tests/test_compare.py::test_refusal_and_override`,
  `tests/test_compare.py::test_header_matching`, `tests/test_compare.py::test_equal_numbers_match`,
  `tests/test_compare.py::test_overrides_stay_first`.
  *Breaks when:* a field is not compared, an override is silent or
  not first, empty inputs count as equal, or numbers match as text.

- **INV-34** — A run with dropped rows, or with no close line, makes
  the compare `inconclusive`, exit 2, even with a `slower` measure, and
  the first sentence after any overrides sentence names the run and
  its drop count.
  *Test:* `tests/test_compare.py::test_incomplete_run`, INV-30's
  slowdown sets with `rows_dropped` 3 in `new-1`, then with `old-2`'s
  close line removed.
  *Breaks when:* a `slower` measure wins over the incomplete run.

- **INV-35** — `not_interleaved` warns when every old run started
  before every new run, and not for old, new, old, new; it changes no
  verdict.
  It fires whichever set ran first. `mixed_build` warns when a set's
  runs differ in `commit`.
  *Test:* `tests/test_compare.py::test_interleaving`, INV-30's
  same-build sets with `started_utc` set by the test;
  `tests/test_compare.py::test_set_warnings`.
  *Breaks when:* the order given on the command line is judged instead
  of `started_utc`, or the warning changes the exit code.

- **INV-36** — A set of two runs exits 3. A measure present in only
  some runs goes into `unmatched` and is not judged.
  *Test:* `tests/test_compare.py::test_runs_and_unmatched`.
  *Breaks when:* one run's spread is taken as zero, or a missing
  measure is taken as zero.

- **INV-37** — The static diff lists each dotted key whose value
  differs between runs, with each run's exact string, and no key that
  is the same in all.
  *Test:* `tests/test_compare.py::test_static_diff`, runs whose static
  lines differ in one nested statistic.
  *Breaks when:* values are converted to numbers, or equal keys are
  listed.

- **INV-38** — A set of four runs has the mean of its two middle runs
  as its centre, and JSON rounds half away from zero: old runs all
  10.000, new runs 9.999, 10.000, 9.999 and 10.000 give a new centre of
  9.9995, a change of -0.0005 ms and a `change_pct` of -0.01, not 0.
  *Test:* `tests/test_compare.py::test_even_sets_and_rounding`.
  *Breaks when:* the centre is the lower middle, or rounding is half
  to even or toward zero.

- **INV-39** — Threshold mode: a value equal to `X` is good, and the
  tested value is the exact centre. One tested run whose `view` frames
  all have `gpu/opaque` 10.000: `--bad-above 10.000` exits 0,
  `--bad-above 9.999` exits 1. Four tested runs at 9.000, 9.000, 11.000
  and 11.000 have a tested value of 10.000: `--bad-above 9.999` exits 1
  and `--bad-above 10.000` exits 0. Runs at 9.000, 9.000, 11.000 and
  15.000 (centre 10.000, mean 11.000) exit 0 at `--bad-above 10.000`.
  Runs at 10.000 and 10.001 (centre 10.0005) exit 1 at `--bad-above
  10.000`, and the verdict sentence shows 10.0005.
  *Test:* `tests/test_bisect.py::test_threshold_edges`,
  `tests/test_bisect.py::test_tested_centre`,
  `tests/test_bisect.py::test_exact_comparison`,
  `tests/test_bisect.py::test_equal_sentence`,
  `tests/test_bisect.py::test_five_place_midpoint`, runs built by the test.
  *Breaks when:* a value at `X` reads bad, or one tested run stands for
  all, or the centre is the lower middle, the upper middle or the mean,
  or values are rounded before they are compared.

- **INV-40** — Reference mode judges against the midpoint of the
  centres, and stops on references that do not separate. Good runs'
  `gpu/opaque` 10.000, 10.000 and 10.000; bad runs' 12.000, 12.000 and
  12.000; midpoint 11.000. A tested 11.000 exits 0 and 11.001 exits 1.
  Good runs at 9.900, 10.000 and 10.600 (centre 10.000, mean 10.167)
  against the same bad runs: a tested 11.001 exits 1. With the default
  floor of 0.300, good runs all 10.000: bad runs at 10.200, 10.300 and
  10.400 separate (change 0.300, spread 0.200); at 10.200, 10.299 and
  10.400 they stop with 128 (change under the floor); at 10.500, 11.000
  and 11.500 they stop (change equal to the spread); at 10.501, 11.000
  and 11.500 they separate. The good set's range counts: good runs at
  9.500, 10.000 and 10.500 against bad runs all 11.000 stop (change
  equal to the spread), and at 9.501, 10.000 and 10.500 separate. Good
  runs all 12.000 and bad all 10.000 stop as the wrong way round; good
  and bad all 10.000 stop as not separating.
  *Test:* `tests/test_bisect.py::test_reference_midpoint`,
  `tests/test_bisect.py::test_references_separate`,
  `tests/test_bisect.py::test_good_range_counts`,
  `tests/test_bisect.py::test_inverted_and_equal_references`.
  *Breaks when:* the tested value is judged against one reference, or
  the midpoint uses means or pools the runs, or the separation check is
  missing, or its bounds are off by one thousandth, or the spread is
  one set's range, or equal centres read as the wrong way round.

- **INV-41** — A tested commit that cannot be judged skips with 125,
  however far its value is over `X`. Against `--bad-above 10.000`, a
  tested run with `gpu/opaque` 20.000 skips when it has `rows_dropped`
  1, when its close line is removed, when one of its rows is malformed,
  and when its path does not exist; so does an empty file, a header
  alone, and a header missing `dirty`, with no traceback. With three
  tested runs and only `tested-2` broken, it still skips, and with
  `tested-1` and `tested-3` broken, each has its own sentence. A tested
  run without `gpu/opaque` skips, and the sentence names the kinds it
  has (`view`); with `--segment view:9`, the segments (`view:1`).
  *Test:* `tests/test_bisect.py::test_skip`,
  `tests/test_bisect.py::test_skip_names_the_kinds`,
  `tests/test_bisect.py::test_skip_any_tested_run`,
  `tests/test_bisect.py::test_skip_broken_headers`.
  *Breaks when:* an incomplete or broken tested run is judged bad, or
  any of these exits 3 or 128, or only the first tested run is checked.

- **INV-42** — Every other outcome of a bisect command line exits 128,
  never 0 from help or 1, 2 or 3 from an error, and standard error holds
  no traceback but for an error inside the analyser: `--help`, `-h`,
  `--version` and `--selftest`; `--bad-above abc`; `--bad-above
  1.0001`; `--bad-above 1000000000`; `--dry-run 1.0001`; neither mode;
  both modes; `--min-ms 1`, `--min-mb 1` or `--min-pct 1` with
  `--bad-above`; `--min-mb 1` on `gpu/opaque`; `--statistic p99` on
  `mem/heap`; `--measure event/cut`; `--measure frame/fence_wait`;
  `--depth 1` on `frame/wall`; `--kind view:1`; `--segment view:`;
  none of `--kind`, `--segment` and `--unsegmented`, or two of them;
  no `--tested` and no `--dry-run`; a bare file; `--json` given before
  `bisect` with a bad argument after it; a reference set of two runs; a
  reference with `rows_dropped` 1, with no close line, with a breach,
  or without the measure; a reference path that does not exist, named
  `good-1` and not by its path; good runs differing in `resolution`; a
  tested run differing from the references in `scene`; an exception
  raised while reading a run; and one raised while rendering the
  result. With `--override "resolution=upscaler test"`, the
  `resolution` case is judged. `check bisect`, a check of a file named
  `bisect`, is not a bisect command line.
  *Test:* `tests/test_bisect.py::test_stop_codes`,
  `tests/test_bisect.py::test_stop_before_the_command`,
  `tests/test_bisect.py::test_stop_on_an_internal_error`, the exceptions
  patched in by the test; `tests/test_bisect.py::test_reference_refusal`,
  `tests/test_bisect.py::test_broken_references`.
  *Breaks when:* any case exits 0, or with the ladder's 2 or 3, or a
  Python traceback's 1, which `git bisect run` would read as good or
  bad; or a stop reads as a crash.

- **INV-43** — The dry run judges a value and reads no tested file.
  `--dry-run 10.001 --bad-above 10.000` exits 1 and `--dry-run 10.000
  --bad-above 10.000` exits 0; each verdict sentence opens "Dry run:".
  `--dry-run` with a `FILE` is 128. With INV-40's wrong-way-round
  references, the dry run stops with 128.
  *Test:* `tests/test_bisect.py::test_dry_run`.
  *Breaks when:* the dry run always exits 0, or skips the reference
  checks, or reads like a real verdict.

- **INV-44** — A `mem` measure is the median of its rows in the chosen
  frames, in MB, with `--min-mb` for its floor and no tick floor. A
  tested run whose `view` frames have `mem/gpu_mb` 100.000, 500.000 and
  900.000, and whose two `load` frames have 9000.000: with `--kind
  view`, `--bad-above 500.000` exits 0 and `--bad-above 499.999` exits
  1, and the result's `unit` is `MB`. With `--min-pct 0` and three runs
  a set: good runs at 500.000 and bad at 500.999 stop with 128; bad at
  501.000 separate, and still do with `gpu_tick_ns` 5000000 in a good
  run's header. `--min-ms 5` on `mem/gpu_mb` is 128.
  *Test:* `tests/test_bisect.py::test_mem_measure`.
  *Breaks when:* the rows are not filtered by kind, or a `mem` floor
  uses `--min-ms` or the tick, or a wrong-unit floor is ignored.

- **INV-45** — A warning never changes the exit code. A tested run with
  `build_type` `debug` and `dirty` true, and `gpu/opaque` 11.000,
  against `--bad-above 10.000` exits 1, with `debug_build` and
  `dirty_build` each opening `tested-1:`.
  *Test:* `tests/test_bisect.py::test_warning_keeps_code`.
  *Breaks when:* a trust warning turns bad into skip, or a dirty tested
  run gives no warning.

- **INV-46** — Without `--depth`, a measure is judged at one depth
  only, and the references have it at one depth (amended by FLED-0020).
  A tested run with `gpu/blur` at depth 0 (2.000) in some frames and at
  depth 1 (5.000) in the others, since one frame cannot hold both:
  `--measure gpu/blur --bad-above 4.000` alone skips with 125, naming
  depths 0 and 1 and `--depth`, `skip_reason` `depth`; with `--depth 1`
  it exits 1, and with `--depth 0` it exits 0; with `--depth 2` it
  skips, `skip_reason` `missing`. References with `gpu/blur` at depth 0
  and a tested run with it at depth 1 only skip with 125, naming both;
  good runs at depth 0 and bad runs at depth 1 stop with 128. A tested
  run without `gpu/blur`, beside one at another depth, gives
  `skip_reason` `missing`. With `--bad-above` and no references, a
  tested run with `gpu/blur` at depth 1 only is judged at depth 1
  (UT Ants).
  *Test:* `tests/test_bisect.py::test_depth`,
  `tests/test_bisect.py::test_one_depth_across_runs`.
  *Breaks when:* one depth is picked silently, in one run or between
  runs; a tested run's depth stops the bisect; references at two depths
  are judged; or `--depth` is ignored.

- **INV-47** — References that straddle their own midpoint stop the
  bisect (Vestige). Good runs at 10.000, 10.000 and 10.900, bad at
  11.000, 11.200 and 11.300: they separate (change 1.200, spread 0.900)
  but the midpoint is 10.600, so they stop with 128, naming `good-3`.
  Good runs all 10.000 and bad at 11.000, 12.000 and 12.500: the
  midpoint is 11.000, so `bad-1` at it stops; with `bad-1` at 11.001
  they are accepted.
  *Test:* `tests/test_bisect.py::test_references_straddle`.
  *Breaks when:* only the centres are checked, or a bad run at the
  midpoint is accepted.

- **INV-48** — The frames judged are the ones chosen. A run with
  `gpu/opaque` 10.000 in 200 `view:1` frames and 14.000 in 100 `view:2`
  frames: `--segment view:2 --bad-above 12.000` exits 1, `--kind view
  --bad-above 12.000` exits 0, and `--segment view:3` skips with 125.
  With frames of no segment at 8.000 added, `--unsegmented --bad-above
  9.000` exits 0. A run of 1002 `view` frames whose `frame/wall` is
  16.000 in 990 of them and 40.000 in eleven, the last frame having
  none (§ 4.4): `--measure frame/wall
  --statistic p99 --bad-above 30.000` exits 1, and the median exits 0.
  *Test:* `tests/test_bisect.py::test_frames_chosen`.
  *Breaks when:* `--segment` pools its kind, `--unsegmented` takes
  segmented frames, or `--statistic` is ignored.

- **INV-49** — The runs must match in both modes. Threshold mode: three
  tested runs, `tested-2` with `resolution` `[2560,1440]`, stop with
  128; with `--override "resolution=upscaler test"` they are judged,
  and the first sentence names the override. The same override with
  matching runs warns `override_unused`. Reference mode: references
  that match each other and a tested run whose `resolution` differs
  from theirs stop with 128, and are judged with the override.
  *Test:* `tests/test_bisect.py::test_runs_must_match`.
  *Breaks when:* threshold mode skips the check, or an override does
  not reach the tested runs.

- **INV-50** — The reference floor is § 4.10's. Good runs' `gpu/opaque`
  all 10.000 and bad all 10.400 separate at the default floor of 0.300,
  and stop with 128 under `--min-ms 0.500`. The same with
  `gpu_tick_ns` 500000 (0.500 ms) in `good-1`'s header stop; with
  `cpu/sim` in place of `gpu/opaque`, the tick does not apply and they
  separate.
  *Test:* `tests/test_bisect.py::test_reference_floor`.
  *Breaks when:* `--min-ms` cannot raise the floor above the percent,
  or the tick is ignored, or it reaches a `cpu` pass.

- **INV-51** — Tested runs that straddle the line warn, and skip only
  with `--skip-straddle`. Against INV-40's references (midpoint
  11.000), tested runs at 10.900, 11.000 and 11.100 exit 0 on their
  centre of 11.000, with `tested_straddle` naming all three values;
  with `--skip-straddle` they skip with 125. Runs at 11.001, 11.100 and
  11.200 exit 1 with no warning, and so do they with `--skip-straddle`.
  Against `--bad-above 10.000`, runs at 10.000 and 10.001 straddle.
  One tested run never warns. `--skip-straddle` with `--dry-run` is
  128.
  *Test:* `tests/test_bisect.py::test_tested_straddle`.
  *Breaks when:* a run at the line counts as above it, or the straddle
  changes the code without the flag, or the flag skips runs on one side.

- **INV-52** — A failed write never reads as a verdict. A bisect whose
  standard output is a pipe closed before it writes, or `/dev/full`,
  exits 128; `check` in the same case exits 3. Standard error that
  cannot be written, after a hangup, on `/dev/full` or into a pipe whose
  reader is gone, changes no exit code: what it would say is dropped,
  and `alternate`'s runs go on.
  *Test:* `tests/test_cli.py::test_failed_write_closed_pipe`,
  `tests/test_cli.py::test_failed_write_dev_full`,
  `tests/test_cli.py::test_a_dead_standard_error_keeps_the_exit_code`,
  `tests/test_cli.py::test_a_dead_standard_error_after_a_failed_write`,
  `tests/test_cli.py::test_a_failed_write_is_said_when_standard_output_cannot_be_pointed_away`,
  `tests/test_cli.py::test_a_closed_standard_error`,
  `tests/test_cli.py::test_no_standard_error_is_not_standard_output`,
  `tests/test_cli.py::test_no_null_device_keeps_the_exit_code`,
  `tests/test_cli.py::test_a_descriptor_that_cannot_be_replaced_keeps_the_exit_code`,
  `tests/test_cli.py::test_no_descriptor_is_left_open`,
  `tests/test_cli.py::test_a_descriptor_the_null_device_took_is_kept`,
  `tests/test_cli.py::test_standard_error_on_a_full_disk`,
  `tests/test_cli.py::test_standard_error_on_a_closed_pipe`,
  `tests/test_alternate.py::test_a_dead_standard_error_leaves_the_runs_going` and
  `tests/test_alternate.py::test_standard_error_on_a_full_disk_during_alternate`.
  *Breaks when:* Python's exit 120 on a failed flush, or 1 from a
  failed line on standard error, reaches `git bisect run`, which reads
  it as bad.

- **INV-53** — Every file list follows its own flag. `--tested t1.csv
  --good g1 g2 g3 --bad b1 b2 b3 t2.csv` judges `t2.csv` as `bad-4`,
  as written, and `bisect t1.csv …` with a bare file stops with 128.
  No sentence holds a path.
  *Test:* `tests/test_bisect.py::test_file_lists`.
  *Breaks when:* a positional file list returns, or a sentence names a
  path.

- **INV-54** — At `--warmup-s 0`, a budget's value is `report`'s
  figure, compared exactly. In a run whose `gpu/ssao` in view frames has `report`'s
  median 1.500 and p99 2.310, a median limit of 1.500 holds and a p99
  limit of 2.309 fails with exit 1. Its `value_ms` equals `report`'s
  `p99_ms`.
  *Test:* `tests/test_budget.py::test_value_is_reports`.
  *Breaks when:* equal counts as over, or the value is over other
  frames than `report`'s, such as GPU rows in frames with no
  `frame/gpu_span`.

- **INV-55** — Every pass over budget is named. Two over and one under
  give exit 1, a sentence for each of the two, most over first, and
  none for the third.
  *Test:* `tests/test_budget.py::test_every_breach_named`.
  *Breaks when:* the check stops at the first breach.

- **INV-56** — `*` judges each kind apart. A pass at 1.000 ms in 60
  view frames and 3.000 ms in 40 move frames, against a `*` median
  limit of 2.000, fails in move only. Pooled, its median is 1.000 and
  it would hold. Add a `warmup` kind at 5.000 ms and the `*` line fails
  there too; `view` and `move` lines in its place leave `warmup`
  unjudged, with no entry.
  *Test:* `tests/test_budget.py::test_each_kind_apart`.
  *Breaks when:* the kinds are pooled.

- **INV-57** — A budget nothing matches is never a pass. A budget for
  a pass not in the run gives exit 2 and names it. With a breach
  beside it, the exit is 1 and it is still named.
  *Test:* `tests/test_budget.py::test_unmatched`.
  *Breaks when:* an unmatched budget is skipped, or holds.

- **INV-58** — Dropped rows and a missing close line make holding
  budgets inconclusive, and leave a breach failing. With either, every
  budget holding gives exit 2; one over gives exit 1.
  *Test:* `tests/test_budget.py::test_dropped_and_unfinished`.
  *Breaks when:* a run missing rows passes, or its breach is hidden.

- **INV-59** — A bad budget file exits 3 and names its line. Each
  alone: no header; `schema` 2; another column line; `statistic` `p95`;
  `limit_ms` `2.0005`; `category` `frame`; a repeated line; an empty
  `depth` for a pass at two depths, named with both; a `match` key
  `fps`; `match` `inputs` of `"abc"`; a `limit_ms` or `depth` of
  5000 digits (Vestige); a header `schema` of 5000 digits (UT Ants); no budget line. A blank line between two budgets is skipped.
  *Test:* `tests/test_budget.py::test_bad_budget_files`.
  *Breaks when:* a bad line is skipped or read as a budget, a blank
  line stops the file, or a bad value crashes to exit 1.

- **INV-60** — A `p99` budget over 99 frames warns `budget_few_frames`
  and keeps its verdict and exit code; over exactly 100 frames it
  does not warn.
  *Test:* `tests/test_budget.py::test_few_frames_warns`.
  *Breaks when:* the warning changes the verdict, or fires at 100.

- **INV-61** — A budget file holds only for the settings it names. With
  `"match":{"tier":"high","render_scale":1}`, a run with `tier` `high`
  and `render_scale` `1.0` is judged; one with `tier` `low`, or with no
  `tier`, exits 3 naming `tier` and both values.
  *Test:* `tests/test_budget.py::test_match`.
  *Breaks when:* `match` is ignored, numbers match as text, or an
  absent field matches.

- **INV-62** — A named kind replaces `*` for that kind. `gpu/ssao` at
  2.500 ms in view and 1.500 ms in move, against `*` p99 2.000 and
  `view` p99 3.000, holds with exit 0: one entry each, view at 3.000 and
  move at 2.000. Without the `view` line, it fails in view. A `view`
  line at depth 0 replaces a `*` line with an empty depth there. A pass
  at depths 0 and 1 in view only, with a `view` line at depth 1, leaves
  the `*` line judging move at depth 0, not exit 3. `view` lines at
  depths 0 and 1 both take view from a `*` line at either depth. A
  `view` line with an empty depth and one at depth 0, for a pass at
  depth 0, exit 3 naming both lines.
  *Test:* `tests/test_budget.py::test_named_kind_replaces_star`.
  *Breaks when:* the stricter line wins, both judge view, depths
  compare as written, or one named line's depth hides another's.

- **INV-63** — `--warmup-s` leaves out the frames `floor` leaves out.
  A run of 200 frames, each with a 10.000 ms `frame/wall`, has
  `gpu/x` at 5.000 ms in its first 20 frames and 1.000 ms after. A p99
  limit of 2.000 fails at the default, and holds at `--warmup-s 0.5`,
  with `warmup_s` 0.5. The same run with a hole at frame 100 is
  inconclusive at `--warmup-s 0.5`, and still fails at 0. With
  `gpu/x` at 5.000 ms from frame 150 on, it fails at 0.5. At
  `--warmup-s 3`, longer than the run, no frame is judged: the budget
  is unmatched, exit 2 (Vestige), in one sentence naming the warm-up,
  with none telling the reader to fix the budget file (UT Ants).
  *Test:* `tests/test_budget.py::test_warmup`.
  *Breaks when:* warm-up frames are judged, the default leaves any
  out, a hole is ignored above 0, or hides a breach.

- **INV-64** — A `frame`, `depth` or value's whole part of 20 digits
  is read; leading zeros count. At 21 digits, and at 5000, it is a
  breach naming the line and rule, quoting the field cut short: `check`
  exits 1 and `report` exits 3. A long `run_id`, `segment`, `category`
  or `name` that breaks its rule is quoted cut short too (DOOM Ants).
  *Test:* `tests/test_check.py::test_twenty_digits_are_read`,
  `tests/test_check.py::test_too_many_digits_is_a_breach`,
  `tests/test_check.py::test_a_long_field_is_quoted_short`,
  `tests/test_check.py::test_too_many_digits_stops_a_report`.
  *Breaks when:* a long number ends in a traceback, a legal one is a
  breach, or the message repeats the whole field.

- **INV-65** — A `mem` measure is judged by its own spread and floor,
  in MB. Every run has one `mem/gpu_mb` value in every frame, and frames
  otherwise alike. Old runs all 500.000. New runs all 515.000, exactly 3
  percent: `larger`, change 15.000, `unit` `MB`, exit 1. New runs all
  514.999: `unchanged`, exit 0. New runs all 485.000: `smaller`, exit 0.
  Old runs 500.000, 510.000 and 520.000, new runs 525.000, 530.000 and
  535.000: change equal to the spread, `noisy`, exit 0. Old runs all
  0.000, new runs all 5.000: `larger`, `change_pct` null, floor 1.000
  (DOOM Ants). One name at depths 0 and 1, in different frames, is two
  measures: only depth 1 growing gives depth 1 `larger` and depth 0
  `unchanged` (DOOM Ants).
  *Test:* `tests/test_compare_mem.py::test_mem_judged`,
  `tests/test_compare_mem.py::test_mem_each_depth_apart`.
  *Breaks when:* `mem` is not judged, a change at the floor is missed,
  a smaller or noisy `mem` measure fails or stops the compare, or a
  `mem` measure reads `slower`.

- **INV-66** — `--min-mb` is a `mem` measure's floor and nothing else's.
  Old runs all 10.000. New runs all 10.999: `unchanged`, under the
  default 1.000 floor. New runs all 11.000: `larger`. The same with
  `--min-mb 2`: `unchanged`. The same with `--min-ms 2`, or a
  `gpu_tick_ns` of 5000000: still `larger`. `--min-mb 5` leaves a
  `gpu/opaque` change of 1.000 ms `slower`. Old 10.000, new 11.000 with
  `--min-pct 20`: `unchanged`, the percent deciding (DOOM Ants).
  `--min-mb -1` exits 3.
  *Test:* `tests/test_compare_mem.py::test_mem_floor`.
  *Breaks when:* a floor in the other unit, or the GPU tick, decides a
  `mem` measure, or `--min-mb` decides a ms one.

- **INV-67** — Memory is reported in its own unit. With only a `mem`
  measure larger, the verdict sentence names it, in MB, with no "ms". With
  `gpu/opaque` 1.000 ms slower and `mem/gpu_mb` 20.000 MB larger, the
  verdict sentence names `gpu/opaque` and the next names `mem/gpu_mb`.
  Of two larger, the larger change in MB is named. `mem` ranks after
  `gpu` in `measures`, and the text puts it in a table headed in MB. A
  `mem` name in only some runs goes into `unmatched`, `unit` `MB`, and
  judges nothing, and the text lists it too. An `event` or `ext` row
  that moves judges nothing.
  *Test:* `tests/test_compare_mem.py::test_mem_sentences`,
  `tests/test_compare_mem.py::test_mem_unmatched_and_unjudged`.
  *Breaks when:* MB and ms are compared with each other, a `mem` figure
  is labelled ms, or an unjudged category is judged.
- **INV-68** — `pacing` is the change between neighbouring frames'
  walls, never across a break. Walls alternating 10.000 and 23.000 ms
  give a median and p99 change of 13.000; a steady 16.667 ms run gives
  0.000. With a 500 ms frame carrying `event/cut`, a hole, or a change
  from `view:1` to `view:2` among steady frames, the change stays
  0.000 and `pairs` falls by the pairs that break removes. A kind with
  no pair has no entry, and the text's `wall change (pairs)` row
  matches the JSON.
  *Test:* `tests/test_pacing.py::test_pacing_figure`,
  `tests/test_pacing.py::test_pacing_pairs`.
  *Breaks when:* a pair spans a cut, a hole or a segment change, or the
  figure is a spread of the walls rather than of their changes.
- **INV-69** — A survey flag is `floor`'s single-frame check. For each
  fixture in `tests/fixtures/` that `floor` reads, `survey FILE --fps 60`
  flags the run exactly when `floor FILE --fps 60 --no-windows` fails,
  with the same count over budget, and is inconclusive exactly when it
  is. `one-hitch.csv` is flagged with 1 frame over, and not flagged with
  `--allow-frames 1`. With `--warmup-s 0` a slow first frame flags a run
  that the default warm-up leaves clean.
  *Test:* `tests/test_survey.py::test_flag_is_floors`.
  *Breaks when:* the flag uses another frame set or statistic than
  `floor`'s frame check, so the two commands disagree on one file.
- **INV-70** — Runs rank by their worst eligible kind's p99. Of three
  runs given with `view` p99s of 20.000, 30.000 and 25.000 ms, the
  second ranks 1, the third 2 and the first 3, and `runs` lists them in
  that order (Vestige); a `load` kind of 50 frames at 90.000 ms in the first is listed
  with `ranked` false and changes nothing. With `view:1` at 18.000 and
  `view:2` at 30.000 ms, `worst_segment` is `view:2`. A run with no kind
  of 100 frames has `rank` null and comes last.
  *Test:* `tests/test_survey.py::test_rank`.
  *Breaks when:* a short kind sets a rank, the worst segment is not
  named, or the order is not the 99th percentile's.
- **INV-71** — A broken file never hides the others. With an empty
  file, a file with a breach, and two clean runs, the two are judged and
  ranked, the two broken ones are `unjudged` with their reasons, and the
  exit is 2. Add a flagged run and it is 1. With every run clean it is
  0.
  *Test:* `tests/test_survey.py::test_unjudged_files`.
  *Breaks when:* one broken file stops the survey, or a survey with an
  unjudged run exits 0.
- **INV-72** — A flag names the frame that set it. A run whose ranked
  `view` frames are all under the budget and whose 40-frame `load` kind
  holds one 80.000 ms frame is flagged, and `slowest_over` names that
  frame, its `load` segment and its top pass; the text names it too and
  says floor's per-second check was not run. The text table holds
  every run within 100 columns.
  *Test:* `tests/test_survey.py::test_flag_names_its_frame`.
  *Breaks when:* the flag points at the ranked kind instead of the
  frame, or the text omits that the window check was not run.
- **INV-73** — Each scene is judged as one compare. With scenes `a`
  and `b`, three runs a side each, given interleaved in one list, each
  scene's `compare` equals `compare --old` and `--new` over that
  scene's files alone, but for § 4.17's `baseline`, and `a`, its old runs all started before its
  new, carries `not_interleaved`. Scene `b`'s runs differ in `scene`
  from `a`'s and refuse nothing.
  *Test:* `tests/test_compare_scenes.py::test_scene_is_one_compare`.
  *Breaks when:* runs of two scenes are judged together, a scene's
  judging differs from `compare`'s, or `scene` refuses.
- **INV-74** — An unjudged scene never hides the others. With scene
  `a` clean at three a side, `b` with no new runs, `c` with two old
  runs, `d` whose new runs differ in `device`, and an empty file: `a`
  passes; `b`'s reason names the missing new side, `c`'s the old
  side's too few runs, `d`'s the `device` field; the file is unread;
  the exit is 2. Make `a` slower and it is 1.
  *Test:* `tests/test_compare_scenes.py::test_unjudged_scenes`.
  *Breaks when:* one unjudged scene or unread file stops the
  command, or a command with one exits 0.
- **INV-75** — No scene judged is an error. With scenes `b`, `c` and
  `d` of INV-74 alone, the exit is 3 and the first sentence after the
  overrides opens "No scene could be judged:" and names each reason. A
  set of only unread files is exit 3 too.
  *Test:* `tests/test_compare_scenes.py::test_nothing_judged`.
  *Breaks when:* a command that judged nothing exits 2 or 0.
- **INV-76** — A failing scene names its measure and segment, and
  failing scenes rank by change. Scene `a` whose `gpu/opaque` median
  rose 0.400 ms, and `b` whose rose 0.900 ms, rank `b` 1 and `a` 2.
  Within `b`'s `view` kind, `view:1` rose 0.100 ms and `view:2` 1.700
  ms, so `segment` is `view:2`. A scene with only a larger `mem`
  measure ranks after both.
  *Test:* `tests/test_compare_scenes.py::test_rank_and_segment`.
  *Breaks when:* scenes rank by another figure, a `mem`-only scene
  ranks among the slower ones, or the segment is not the one that
  changed most.
- **INV-77** — The count judged is given. In INV-74's fixture,
  `judged.scenes` is 1 and `judged.measures` equals the length of
  `a`'s `compare.measures`; the text gives both in its count sentence.
  *Test:* `tests/test_compare_scenes.py::test_judged_count`.
  *Breaks when:* unjudged scenes are counted, or the count is missing
  from the text.
- **INV-78** — Runs alternate, each into its own file, and are judged
  as `compare`. Fixture `alternate/fake_engine.py SIDE SOURCE LOG {run}`
  copies the run file `SOURCE` to its last argument and appends `SIDE`
  to the order log `LOG`. With `--runs 3`, the log reads old, new, new, old, old,
  new; `DIR` holds `old-1.csv` to `old-3.csv` and `new-1.csv` to
  `new-3.csv`; and the result, without `commands`, `out`, `warmup`
  and `stopped`, equals `compare --old` and `--new` over those files,
  with the same exit. With `--warmup 1` too, the log opens old, new
  before the same six, `DIR` also holds `old-warmup-1.csv` and
  `new-warmup-1.csv`, and the result still equals the compare of the
  six. Without `--json`, the text equals `compare`'s text over the
  same files, tables included.
  *Test:* `tests/test_alternate.py::test_alternates_and_compares`,
  `tests/test_alternate.py::test_text_is_compares`.
  *Breaks when:* all old runs go first, the order is plain
  alternation, two runs share a file, a warm-up is compared, the
  judging differs from `compare`'s, or the text stops at the opening
  sentences. The order log alone isolates the first two; the file
  list alone, the third.
- **INV-79** — A setup error runs nothing. Each alone gives exit 3 with
  an empty order log: a command without `{run}`; `--runs 2`;
  `--runs 101`; `--warmup 11`; a `DIR` that does not exist; a `DIR`
  holding a space; on Linux and macOS, a `DIR` holding a backslash; a
  `DIR` already holding `new-2.csv`, which is left
  byte for byte as it was; with `--warmup 1`, a `DIR` already holding
  `new-warmup-1.csv`. Each case's fixture is otherwise INV-78's.
  *Test:* `tests/test_alternate.py::test_setup_errors_run_nothing`.
  *Breaks when:* any check runs after the first command, or an
  existing run file is overwritten.
- **INV-80** — A failing run stops the rest, and only finished runs'
  files remain. INV-78's fixture, with new-2's command writing its
  file and then exiting 4: exit 3, the first sentence names new-2 and
  code 4, and without `--json` the text is that sentence and the
  command's alone; the order log ends at new-2, `stopped.finished` is old-1,
  new-1, their files remain, and `new-2.csv` is gone. With new-2's
  command exiting 0 and writing nothing, the reason names the missing
  path and `exit_code` is null. With `exec` before the command and
  new-2's engine killing itself with SIGKILL, the reason is "the
  command was killed by signal 9 (SIGKILL)" and `exit_code` is null.
  On Linux and macOS, with new-2's command `cd . && …` writing its file and
  then waiting: SIGINT to `alternate`'s whole process group, SIGINT to
  `alternate` alone, SIGTERM to `alternate` alone and SIGHUP to
  `alternate` alone each give exit
  3, `exit_code` null, the signal named in the reason,
  `stopped.finished` old-1, new-1, no `new-2.csv`, and the engine's
  process ended.
  With the shell still running after the engine (`…; exit $?`), the
  reason is "the command exited with code 137, as the shell reports a
  command killed by signal 9 (SIGKILL)" and `exit_code` is 137. On
  Linux and macOS, new-2's command exiting 0 with a child sleeping 30 seconds:
  the reason is "the command left processes running", `exit_code` is
  null, and the child has ended; with a child sleeping 0.3 seconds, every run finishes. A SIGTERM delivered while new-2's command is being started
  still ends it, and one delivered as the last run's command exits
  fails that run. With SIGHUP ignored, as `nohup` leaves it, a SIGHUP
  during a run stops nothing. A process group that refuses a signal is waited for
  as one still ending: macOS refuses one to a group whose processes
  have ended and are not yet collected (FLED-0038). One that refuses
  through both waits is reported as a group that did not end. With
  new-2's command refused by the system as it starts: the reason is
  "the command could not be started (CAUSE)", `exit_code` is null,
  and `stopped.finished` is old-1, new-1; with no shell, the cause
  ends with the shell's path. With no standard error at all, as after
  `2>&-`, the engine's output goes to the null device and the runs go
  on. With `alternate`'s own standard error
  having no file descriptor, the error is `alternate`'s, never a run
  that could not be started. With a failed run's file refused
  deletion: the reason ends by naming the file as still there, and
  the file remains. Exit codes 127 and 126 on Linux and macOS, and 9009
  on Windows, are read as the shell's, and only there.
  *Test:* `tests/test_alternate.py::test_failed_run_stops`,
  `tests/test_alternate.py::test_stopped_text_is_its_sentences`,
  `tests/test_alternate.py::test_killed_command_names_its_signal`,
  `tests/test_alternate.py::test_left_processes_fail_the_run`,
  `tests/test_alternate.py::test_brief_leftover_is_waited_for`,
  `tests/test_alternate.py::test_stop_while_starting`,
  `tests/test_alternate.py::test_a_stop_as_the_last_run_exits_fails_it`,
  `tests/test_alternate.py::test_an_ignored_hangup_stays_ignored`,
  `tests/test_alternate.py::test_interrupted_run_stops`,
  `tests/test_alternate.py::test_a_group_that_refuses_a_signal_is_waited_for`,
  `tests/test_alternate.py::test_a_group_that_always_refuses_is_reported`,
  `tests/test_alternate.py::test_a_command_that_cannot_start_fails_its_run`,
  `tests/test_alternate.py::test_a_file_that_cannot_be_deleted_is_named`,
  `tests/test_alternate.py::test_a_standard_error_with_no_descriptor_is_not_the_commands_fault`,
  `tests/test_alternate.py::test_no_standard_error_leaves_the_runs_going`,
  `tests/test_alternate.py::test_a_group_of_zombies_has_ended`,
  `tests/test_alternate.py::test_a_folder_at_the_runs_path_is_no_run_file`,
  `tests/test_alternate.py::test_a_shells_could_not_run_code_is_read`, and
  `tests/test_alternate.py::test_macos_refuses_a_signal_to_an_ended_group`,
  which asks macOS itself and runs only there. Nothing here
  tests a process that survives SIGKILL.
  *Breaks when:* later runs start, the finished runs are compared,
  their files are removed, the failed run's file is kept, its text
  gains compare's body, a stop
  signal is not a stop, or the engine behind the shell outlives it.
  The compound command keeps the shell between `alternate` and the
  engine, so only a stop reaching the whole group ends the engine.
- **INV-81** — The engine's output never reaches standard output. With
  INV-78's fixture also printing `engine says hi` on its standard
  output, `alternate --json` prints one JSON object and nothing else on
  standard output, and `engine says hi` appears on standard error.
  *Test:* `tests/test_alternate.py::test_engine_output_to_stderr`.
  *Breaks when:* the command inherits standard output.
- **INV-82** — A `peak` is a number. A header whose `load` is
  `{"start": 0.1, "end": 0.2, "peak": 0.3}` passes `check`; with
  `"peak": "high"` it is a breach naming `load`, and likewise for
  `gpu_busy_pct`.
  *Test:* `tests/test_compare_load.py::test_peak_is_a_number`.
  *Breaks when:* a peak that is not a number passes, or a numeric one
  is refused. Only the `peak` key differs between the two headers.
- **INV-83** — A run taken under load makes a compare inconclusive.
  Fixture: three old and three new runs, the new `frame/wall` median
  2 ms slower in every run, so the compare alone fails, exit 1. Each
  case changes only new-2's header. `load.peak` 0.30: exit 2, the
  first sentence names new-2 and `load.peak`, and new-2's
  `under_load` is `["load.peak"]`. `load.peak` 0.25: exit 1. 0.30
  with `--max-load 0.5`: exit 1. `gpu_busy_pct.peak` 21: exit 2,
  `under_load` `["gpu_busy_pct.peak"]`; 20: exit 1. `load.start` 0.9
  and no peak: exit 1. Peaks of 1 and 100 with `--max-load 1
  --max-gpu-busy 100`: exit 1. `--max-load` -1, 1.01 or 25, or
  `--max-gpu-busy` 100.5, gives exit 3.
  *Test:* `tests/test_compare_load.py::test_under_load_inconclusive`, and
  `tests/test_compare_load.py::test_load_limit_bounds` for the bound.
  *Breaks when:* a peak at or below its limit, or a `start`, makes the
  run under load; the flag is ignored; or the slower-times verdict
  (exit 1) is given instead of inconclusive. The fixture fails without the load, so only this rule can
  turn exit 1 into 2.
- **INV-84** — Sides measured under different load or GPU clock are
  warned of, and the verdict is unchanged. Fixture: three old and
  three new runs with equal times, exit 0, no peaks. Old `load.start`
  0.05 in each: new 0.20 gives `load_differs`, new 0.15 gives none.
  Old `gpu_busy_pct.start` 2: new 13 gives `gpu_busy_differs`, 12
  none. Old `gpu_clock_mhz.end` 2000: new 1880 gives
  `gpu_clock_differs`, 1900 none; with new-1 lacking `gpu_clock_mhz`,
  none. Every case exits 0.
  *Test:* `tests/test_compare_load.py::test_side_differs_warnings`.
  *Breaks when:* a limit is crossed at or below it, a run lacking the
  field still warns, or a warning changes the exit.
- **INV-85** — `--measure` judges only the named measures. Fixture:
  three old and three new runs, 120 frames each; `gpu/a` 2 ms slower
  in every new run; `gpu/b` the same in all; `frame/wall` `noisy`
  and `cpu/c` in old-1 only. Without the flag: exit 1. `--measure
  gpu/b`: exit 0, every entry of `measures` is `gpu/b`, `unmatched`
  is empty, `named_measures` is `["gpu/b"]`, and the sentence after
  the overrides names it. `--measure gpu/a`: exit 1. `--measure
  frame/wall`: exit 2. `--measure cpu/c`: exit 2, `cpu/c` in
  `unmatched` and named in the summary. `--measure gpu/b --measure
  cpu/c`: exit 0, since a partly unmatched list still judges `gpu/b`.
  `--measure gpu/z`, `gpu/B`, `event/x`,
  `frame/fence_wait`, `gpu/`, or `gpu/b` twice: exit 3, naming it;
  for `gpu/z`, the JSON still gives `runs` and `named_measures`. In
  text, `--measure gpu/z --measure gpu/y`, plain or under
  `--by-scene`, prints only "No run has gpu/z or gpu/y, so they cannot
  be judged; a name matches exactly, case included." Under
  `--by-scene`, `named_measures` lists every name given, and with an
  unread file beside the scenes the sentence opens "No run read has".
  A name only a scene of two old runs has is in no refusal: that scene
  is unjudged. With a 10-frame kind, `--measure gpu/b` gives no sentence on
  kinds too short for step 3.
  Under `--by-scene`, with scene atrium's runs holding `gpu/w` and
  hall's not, `--measure gpu/w`: exit 0 when atrium's `gpu/w` is
  unchanged, exit 1 when 2 ms slower; hall is unjudged, and one scene
  is judged.
  *Test:* `tests/test_compare_measure.py::test_measure_keeps_named`,
  `tests/test_compare_measure.py::test_measure_refused`,
  `tests/test_compare_measure.py::test_absent_refusal_keeps_runs`,
  `tests/test_compare_measure.py::test_absent_text`,
  `tests/test_compare_measure.py::test_by_scene_leaves_out_scenes_without_named`,
  `tests/test_compare_measure.py::test_by_scene_absent_json_and_unread` and
  `tests/test_compare_measure.py::test_short_kind_sentence_needs_frame_wall`.
  *Breaks when:* an unnamed measure is judged or decides the verdict,
  `frame/wall` makes the compare inconclusive when not named, a name
  no run has gives a verdict, a compare judging nothing passes, or a
  scene with none of the names makes `--by-scene` inconclusive.
- **INV-86** — The per-run table gives each run's value. With INV-85's
  fixture and `--measure gpu/b --measure frame/wall`, the text has one
  row per run in run order, as § 4.10, each cell equal to the JSON's
  `old` or `new` value to three places. With twelve more passes named,
  one with a 64-byte name, in runs with a second segment kind whose
  name is 32 bytes, the columns spill into further tables. Each opens
  with the run column, a header is cut, and no table line is over 100
  characters. Without `--measure`, and under `--by-scene`, there is no
  such table.
  *Test:* `tests/test_compare_measure.py::test_per_run_table`.
  *Breaks when:* a run or a judged kept measure is missing, a cell
  differs from the JSON, a further table lacks the run column, or a
  table line is wider than 100.
- **INV-87** — Markdown says what the text says. Over every fixture's
  `check`, `report` and `floor` at 60, `--selftest`, a `bisect` of
  three good runs, and INV-85's `compare` with and without `--measure
  gpu/b --measure frame/wall`: the opening list's items, unescaped,
  equal the JSON `summary`, in order; each pipe table has the text
  table's rows, in order, under § 4.8's header for a list without one;
  the exit code is the text's. Every line of a table has the same
  length, a U+00A0 counting as one, so its pipes line up; a number
  column's separator ends `:`. With INV-86's twelve further passes,
  the per-run table is one table, with a line over 100 characters and
  the 64-byte name whole. A `floor` with 11 frames over budget lists
  10, and a `report` with 21 static facts lists 20; each then gives
  the text's line saying 1 more is in the JSON.
  *Test:* `tests/test_markdown.py::test_markdown_matches_text`,
  `tests/test_markdown.py::test_tables_line_up`,
  `tests/test_markdown.py::test_no_width_limit`,
  `tests/test_markdown.py::test_row_limits_stay`.
  *Breaks when:* Markdown is built from anything but the result; a row
  is dropped, added or reordered; a header is missing; a table is not
  padded or a number column not right-aligned; a table is cut or split
  at 100 columns; or a row limit is lost.
- **INV-88** — Engine text cannot break the Markdown. Fixture: a run
  whose static line holds ``"note": "a|b *c* _d_ <e> [f]g &amp; ~~i~~ `k` $x$ \\j"``,
  a fact `"lines": "a\nb\r\nc"`, a pass `shadow_map`, and a pass at
  depth 1. In `report --markdown`, the `lines` row's cells are `lines`
  and `a b c`, and the `note` row is exactly
  ``| note | a\|b \*c\* \_d\_ \<e> \[f\]g \&amp; \~\~i\~\~ \`k\` \$x\$ \\j |``
  padded to its column; `shadow_map` is unchanged; and the nested
  pass's cell opens with two U+00A0. A `check` of breaching files
  named `# a.csv`, `> b.csv`, `- c.csv`, `+ d.csv`, `1. e.csv` and
  `1) f.csv`, run from their folder, opens sentences `- \# a.csv`,
  `- \> b.csv`, `- \- c.csv`, `- \+ d.csv`, `- 1\. e.csv` and
  `- 1\) f.csv`; one named `100.0.csv` is unescaped, and one named
  `a` and `b.csv` with a line break between opens `- a b.csv`. One
  named ` - c.csv` opens `-`, a space, a no-break space, `- c.csv`;
  one named `    x.csv`, four no-break spaces before `x.csv`.
  `--markdown --json` is exit 3, and under `bisect` exit 128, its
  stop.
  *Test:* `tests/test_markdown.py::test_engine_text_is_escaped`,
  `tests/test_markdown.py::test_line_starts_are_escaped`,
  `tests/test_markdown.py::test_markdown_and_json_refused`.
  *Breaks when:* an escape is missing, so a cell splits, a value
  formats, a line break ends a row or item, or a sentence becomes a
  heading, quotation or list; the
  depth indent is stripped; or both flags are accepted.
- **INV-89** — Each variant is judged as one compare. With three base
  runs and variants `a` and `b` of three runs each, `b` slower in
  `gpu/x`, each variant's `compare` equals `compare --old` over the base
  files and `--new` over that variant's, but for § 4.17's `baseline`
  and for run names: `base-1` in place of `old-1`, `a-1` in place of
  `new-1`. `a` passes, `b` fails,
  and the exit is 1.
  *Test:* `tests/test_compare_variants.py::test_variant_is_one_compare`.
  *Breaks when:* two variants' runs are judged together, a variant's
  judging differs from `compare`'s, or the runs keep `old` and `new`
  names. Only `b`'s runs carry the slower `gpu/x`, so judging them
  with `a`'s moves `a`'s verdict.
- **INV-90** — A setup error reads nothing. Each alone gives exit 3,
  with INV-89's files otherwise: `--base` with `--old`; `--base` with
  `--by-scene`; `--base` without `--variant`; `--variant` without
  `--base`; the names `base`, `New`, `a-b`, `9a`, and one of 33
  letters; `a` given twice; a variant of two files; a base of two
  files.
  *Test:* `tests/test_compare_variants.py::test_setup_errors`.
  *Breaks when:* any of these reaches judging, or a name that is
  unsafe in a file name is accepted.
- **INV-91** — An unjudged variant never hides the others. With `a`
  clean and `b`'s runs differing from the base in `device`: `a`
  passes, `b` is unjudged and its reason names `device`, and the exit
  is 2. Make `a` slower and it is 1. With `b` alone, the exit is 3 and
  the first sentence after the overrides opens "No variant could be
  judged:" and names `device`.
  With the base and `a` lacking `gpu/x`, `b` refused and holding it,
  and `--measure gpu/x --measure cpu/sim`: the exit is 2, `a` passing
  on `cpu/sim`, since a run has `gpu/x` (DOOM Ants). Under `compare` a
  variant file that breaks the format is exit 3. One inconclusive
  variant makes the exit 2. With every variant lacking the named
  measure the base has, the exit is 3.
  *Test:* `tests/test_compare_variants.py::test_refused_variant`,
  `tests/test_compare_variants.py::test_named_measure_only_a_refused_variant_has`,
  `tests/test_compare_variants.py::test_compare_bad_variant_file`,
  `tests/test_compare_variants.py::test_inconclusive_variant`,
  `tests/test_compare_variants.py::test_every_variant_lacks_the_named_measure`.
  *Breaks when:* one refused variant stops the command, a command with
  one exits 0, or a command that judged nothing exits 2; or a refused
  variant's runs are not looked at for a named measure, so step 2
  refuses a name a run has.
- **INV-92** — Variants rank by the rank measure's change, lowest
  first. Base runs with 300 `view` frames and 20 `load` frames;
  variant `a`'s `frame/wall` median in `view` falls 1.200 ms, `b`'s
  0.300 ms, and `c`'s rises 0.500 ms, while in `load` `b`'s falls most.
  `rank_measure` is `frame/wall` median in `view`; `a` ranks 1, `b` 2,
  `c` 3, and `variants` lists them so. With `--measure gpu/x`, where
  `c`'s `gpu/x` falls most, `c` ranks 1. A variant `d` refused on
  `device` has `rank` null and comes last. Under `--measure gpu/x`, a
  variant `e` whose runs lack `gpu/x`, which every base run has, is
  unjudged with "none of its runs has a named measure", has `rank`
  null, and leaves the exit as it is without `e` (Vestige).
  With `gpu/x` at depth 0 in `view:1` and at depth 1 in the longer
  `view:2`, `a` saving most at depth 0 and `b` at depth 1:
  `rank_measure.depth` is 0 and `a` ranks 1. With it at depth 0 in 20
  `load` frames and at depth 1 in 300 `view` frames, the kind is
  `load`; with as many `load` frames as `view`, also `load` (UT Ants).
  Two variants with the same change rank by name. With `gpu/x` in two
  of three base runs, the text says "Nothing is ranked: not every base
  run has the gpu/x median in view." (Vestige).
  *Test:* `tests/test_compare_variants.py::test_rank`,
  `tests/test_compare_variants.py::test_rank_measure_is_the_top_level_pass`,
  `tests/test_compare_variants.py::test_rank_measure_kind_is_chosen_at_that_depth`,
  `tests/test_compare_variants.py::test_rank_ties_go_by_name`,
  `tests/test_compare_variants.py::test_rank_measure_in_some_base_runs`.
  *Breaks when:* variants rank by another kind, by verdict, by size of
  change rather than its sign, or ignore `--measure`; or a variant
  lacking a named measure the base has is judged inconclusive or
  counted in step 4. The `load` kind isolates the kind choice; `c`,
  both slowest and failing, isolates the sign; `e` isolates "its own
  runs". Or the rank measure takes the deepest depth, or a tie between
  kinds goes to the later one as text.
- **INV-93** — The count judged is given, and base warnings once. In
  INV-91's fixture with a base run carrying a § 4.9 warning,
  `judged.variants` is 1 and `judged.measures` equals the length of
  `a`'s `compare.measures`; the text gives both in its count sentence,
  and the base run's warning appears once. With base runs of two
  commits and variants `a` and `b`, `b`'s runs of two commits too,
  `mixed_build` is given twice: "the base runs differ…" and "b: the b
  runs differ…" (UT Ants, DOOM Ants). `override_unused` is given once
  when the field differs in no variant, and not when it differs in one.
  A variant's run with `load.peak` 0.9 is named with its peak, and a
  base run so loaded once, before it. A variant left out for lacking
  the named measure keeps its run's `settling_short` (Vestige).
  *Test:* `tests/test_compare_variants.py::test_judged_count`,
  `tests/test_compare_variants.py::test_run_under_load_is_named`,
  `tests/test_compare_variants.py::test_left_out_variant_keeps_its_warnings`,
  `tests/test_compare_variants.py::test_set_warnings_name_the_sides`,
  `tests/test_compare_variants.py::test_override_unused_is_said_once`.
  *Breaks when:* unjudged variants are counted, the count is missing
  from the text, or a warning about the base alone repeats per
  variant; or a variant is inconclusive for load and no sentence names
  the run.
- **INV-94** — `alternate` runs every side in reversing rounds, and
  judges as `compare`. INV-78's fixture with `--base` and variants `a`
  and `b`, `--runs 3`: the log reads base, a, b, b, a, base, base, a,
  b; `DIR` holds `base-1.csv` to `base-3.csv`, `a-1.csv` to `a-3.csv`
  and `b-1.csv` to `b-3.csv`; and the result, without `commands`,
  `out`, `warmup` and `stopped`, equals `compare --base` and
  `--variant` over those files, with the same exit. With `--warmup 1`
  the log opens base, a, b. With `--old` and `--base` both, or a
  variant command without `{run}`, the exit is 3 and the log is empty.
  With `b-2.csv` written empty, every run still runs, `b` is unjudged
  with a reason naming `b-2`, `a` is judged, and the exit is 2 when
  `a` passes; with
  `base-2.csv` empty instead, the exit is 3 (DOOM Ants).
  *Test:* `tests/test_compare_variants.py::test_alternate_variants`,
  and beside it `test_alternate_variants_warm_up_in_order`,
  `test_alternate_variants_setup_errors` and
  `test_alternate_variants_bad_file`.
  *Breaks when:* the rounds do not reverse, a side's runs share a
  file, the judging differs from `compare`'s, a setup error runs a
  command, or one bad variant file loses the other variants. The
  order log alone isolates the first.
- **INV-95** — On Windows a stop ends the engine behind `cmd.exe`.
  INV-80's interrupted fixture, `cd . && ` before each command so
  `cmd.exe` stays between the analyser and the engine, with the
  analyser in its own console process group and sent Ctrl-Break during
  new-2: exit 3, the reason names SIGBREAK, `stopped.finished` is
  old-1, new-1, only their files remain, and the engine has ended. It
  holds for an engine that ends on Ctrl-Break, and for one that ignores
  it, which only `taskkill /T /F` ends. The first makes `alternate`
  exit in under the 10 seconds a stopped command is given, so the
  Ctrl-Break passed on ended it, not the kill; the second takes at
  least those 10 seconds (DOOM Ants), and under 30, well before the
  fixture's engine would end by itself. Neither reason says a group
  did not end (Vestige).
  On any system, the Windows branch called directly with a stand-in
  `cmd.exe` sends Ctrl-Break for a SIGINT or SIGTERM stop and taskkill
  only for the kill; with no console, a stop sends nothing and raises
  nothing. With SIGKILL absent, as on Windows, the kill is none of the
  stop signals (UT Ants). With `taskkill` not found, or refused by the
  system, the kill ends `cmd.exe` alone and the reason says what it
  started may still be running.
  *Test:* `tests/test_alternate.py::test_windows_stop_ends_the_tree`,
  run on Windows only; `tests/test_alternate.py::test_windows_stop_is_never_a_kill`,
  `tests/test_alternate.py::test_windows_kill_without_taskkill_ends_cmd`,
  `tests/test_alternate.py::test_a_windows_kill_that_failed_is_said`,
  `tests/test_alternate.py::test_windows_kill_is_no_stop_signal`.
  *Breaks when:* the stop is not passed on, so the engine that ends
  on Ctrl-Break lasts until the kill; or the kill ends `cmd.exe`
  alone, so the engine that ignores Ctrl-Break outlives `alternate`.
  Or a SIGTERM stop kills at once, or a stop with no console crashes.
  A command that shares the analyser's group fails the test and ends
  the test run with it: on Vestige's Windows 10 box the Ctrl-Break
  passed on then reached pytest itself.

- **INV-96** — The header names its release. `FLED_VERSION` in
  `include/frameledger.h` is one string literal, equal to `VERSION` in
  `src/frameledger/cli.py`, which `--version` prints. The release bump
  changes both (`.claude/bump.json`).
  *Test:* `tests/test_release.py::test_header_names_the_release`.
  *Breaks when:* a release bumps the analyser's version and leaves the
  header's, so a copied header names an older release; or the macro is
  removed or defined twice.

- **INV-97** — Spaces after a `# frameledger` line's closing brace are
  ignored. `schema-1.csv` with 200 spaces added to its header and close
  lines, its lines ending in LF and again in CRLF: `check` exits 0 with no breach and no warning, and the header
  and close read are those of the file unpadded.
  *Test:* `tests/test_check.py::test_header_may_be_padded`.
  *Breaks when:* the reader refuses, or warns on, a header line that
  ends in spaces, so a header rewritten in place at a fixed length
  stops reading.

- **INV-98** — A baseline's runs are the old runs. With three old runs
  and three new, the new `gpu/opaque` 1 ms slower, and a baseline file
  beside the old runs naming them by relative path: `compare
  --baseline` run from another directory gives the result, summary and
  exit code of `compare --old` over the same files in the baseline's
  order, old-2 listed first, but for `baseline` and the baseline
  sentence; the sets' starts interleave, so no warning differs. A path written with `\`, a path with spaces around it, a
  blank line, a comment line, an indented comment line and a line 1
  with a second key are all read, and so is the file saved with a
  byte-order mark and CRLF. With an `--override`, the baseline
  sentence follows the overrides sentence. It comes first when the new
  runs' `device` refuses the compare, and when a listed run breaks the
  format. With `--by-scene`, and with
  `--variant` in place of `--new`, the same holds against `--old
  --by-scene` and against `--base`.
  *Test:* `tests/test_baseline.py::test_baseline_is_the_old_runs`, and
  beside it `test_by_scene_and_variants`.
  *Breaks when:* a path resolves from the current directory, the
  listed order is not the runs' order, or a baseline is judged by any
  rule `--old` is not.

- **INV-99** — A bad baseline reads no run and starts no command. Each
  alone gives exit 3: an empty file; a line 1 without the keyword; a
  line 1 whose JSON is broken; `schema` 2; a line that is not UTF-8;
  two runs listed; one file listed twice, once as `a.csv` and once as
  `./a.csv`, the sentence naming both lines; a file and a hard link to
  it; a file and a symbolic link to it; `\a.csv`, `C:\runs\a.csv` and
  `runs/C:a.csv`, none absolute on both Linux and Windows; a listed
  path that is a folder; a line 1 of
  200,000 nested brackets; `--baseline`, `--variant` and `--new`
  together, the sentence naming no `--base`; a listed
  path that does not exist, the sentence naming the path and its line; a baseline
  file that does not exist; `--baseline` with `--old`; with `--base`;
  with neither `--new` nor `--variant`. `bisect --baseline` is exit
  128.
  *Test:* `tests/test_baseline.py::test_bad_baseline_files`, and beside
  it `test_flag_setup_errors` and `test_smallest_set_is_compares`.
  *Breaks when:* a bad line is skipped or read as a path, a missing
  run file surfaces as a compare result, or a comment is read as a
  path. The new runs in the fixture are broken files, so reading any
  of them changes the sentence.

- **INV-100** — A baseline's warnings name what it is. Baseline runs
  of commit `abc123` started 2026-10-17 and new runs started
  2026-10-26: the compare warns `baseline_not_interleaved`, its
  message holding "commit abc123", "started 2026-10-17 (UTC)" and
  "9 days",
  and does not warn `not_interleaved`; the verdict and exit code are
  those of `--old`. Started 5 hours before, it says "5 hours"; 40
  minutes before, "40 minutes"; a day and a minute before, "1 day";
  under a minute before, "less than a minute"; with one baseline run `dirty`,
  "abc123 (dirty)". New runs that all started before the baseline's
  warn `not_interleaved` and not `baseline_not_interleaved`. A baseline
  whose newest run started with the first new run gives neither. A new
  `driver` warns `baseline_driver_differs`, naming both values; a new
  `os` warns `baseline_os_differs`, and not when one run has no `os`.
  The same sets under `--old` give none of the three codes.
  *Test:* `tests/test_baseline.py::test_baseline_warnings`.
  *Breaks when:* a baseline compare warns as a plain one, the age is
  measured from any run but the oldest, a warning changes the verdict,
  or a plain compare gains a baseline warning.

- **INV-101** — `alternate` with a baseline runs only the new side.
  INV-78's fixture with `--baseline` naming three kept old runs,
  `--runs 3 --warmup 1`: the log reads new four times; `DIR` holds
  `new-1.csv` to `new-3.csv` and `new-warmup-1.csv` and no `old` file;
  `commands` has `new` alone; and the result, without `commands`,
  `out`, `warmup` and `stopped`, equals `compare --baseline` over
  those files, with the same exit. With `--variant a` and `--variant
  b` the log reads a, b, b, a, a, b. With a baseline naming a missing
  file, or with `--old` beside `--baseline`, the exit is 3 and the log
  is empty.
  *Test:* `tests/test_baseline.py::test_alternate_baseline`, and beside
  it `test_alternate_baseline_variants` and
  `test_alternate_bad_baseline_runs_nothing`.
  *Breaks when:* the old command is asked for or run, the judging
  differs from `compare --baseline`'s, or a bad baseline is found only
  after the new runs have been paid for.

- **INV-102** — `started_utc` names a real date and time.
  `schema-1.csv` with its `started_utc` set to each of month 13,
  month 00, day 00, 30 February, 29 February 2025, hour 24, minute 60,
  second 60, year 0000, and 21 and 5000 fraction digits: `check` exits 1 with one `header` breach on
  line 1 naming `started_utc`; `compare` with that run among its old
  runs, and again among its new, exits 3; and so does `report`. With
  29 February 2024, year 0001, the last second of year 9999, and 20
  fraction digits, `check` exits 0 with no breach.
  *Test:* `tests/test_check.py::test_started_utc_is_a_real_time`, and
  beside it `test_real_started_utc_is_read`.
  *Breaks when:* `check` tests only the digits' shape, so a date that
  does not exist reaches `compare` and ends it in a traceback with
  exit 1, the code for a regression; a real date is refused; or the
  fraction's length is left to Python's own limit on digits, which
  moves with its settings (DOOM Ants).

- **INV-103** — `passing-run.csv` with `sanitizers` set to `"address"`
  and `"undefined"` gives `sanitizer_build` alone under `report` and
  `floor`, quoting both names, with the same verdict and exit code.
  With `[]` it gives no § 4.9 warning. With `build_type` `"Debug"` and
  `sanitizers` holding `"thread"` it gives `debug_build` then
  `sanitizer_build`. A name of 5000 characters is quoted cut short,
  in a message under 200 characters. `check` gives no warning for the
  field, and exits
  1 with one `header` breach when `sanitizers` is a string, or a list
  holding a number, an empty string or one of two spaces.
  *Test:* `tests/test_trust.py::test_sanitizer_build`, and
  `tests/test_check.py::test_header_breaches`.
  *Breaks when:* a Release build with a sanitizer gives no warning, an
  empty list warns, or a list that is not all strings is read, or an
  empty name is, which warns of a sanitizer it cannot name (Vestige).

- **INV-104** — Each machine-state field is read in its § 4.2 shape and
  refused in another: `check` exits 0 on `cpu_governor`
  `"powersave/balance_performance"`, `turbo` false, `power`
  `"battery"`, a `cpu_clock_mhz` with `start` and `end`, a `cpu_temp_c`
  with a `peak`, a `gpu_temp_c` without one, and `throttled` true; and
  exits 1 with one `header` breach naming the field on `cpu_governor`
  1, `turbo` `"on"`, `power` `"ac"`, a `cpu_clock_mhz` with no `end`, a
  `cpu_temp_c` whose `peak` is `"hot"`, `gpu_temp_c` 55 and `throttled`
  `"no"`. A `gpu_clock_mhz.end` of 1 followed by 400 zeros, a whole
  number too large for a float, is one `header` breach too.
  *Test:* `tests/test_machine_state.py::test_field_shapes`, and
  `tests/test_check.py::test_header_breaches`.
  *Breaks when:* a field is read in any shape, so a later command meets
  a value it cannot compare, or a huge whole number ends `check` in a
  traceback (DOOM Ants).

- **INV-105** — `passing-run.csv` with `power` `"battery"` gives
  `on_battery` under `report` and `floor`, with `throttled` true gives
  `throttled`, and with both gives both in that order, each with the
  same verdict and exit code. `power` `"mains"` with `throttled` false
  gives no § 4.9 warning, and nor do a governor, a turbo flag, a CPU
  clock and both temperatures together. `check` gives none.
  *Test:* `tests/test_machine_state.py::test_battery_and_throttled_runs`.
  *Breaks when:* a battery or throttled run goes unnamed, `throttled`
  false warns, or a governor or temperature warns on one run alone.

- **INV-106** — Three old runs and three new, alike but for one header
  field: `cpu_governor` `"performance"` against `"powersave"` gives
  `governor_differs`, `turbo` true against false `turbo_differs`,
  `power` `"mains"` against `"battery"` `power_differs`, and
  `sanitizers` `[]` against `["address", "undefined"]`
  `sanitizers_differs`, each alone among the difference warnings,
  quoting both values, with exit 0. One new run differing is enough.
  The same value on both sides, the same mix on both sides, or a new
  run lacking the field, gives none. A governor of 5000 characters is
  quoted cut short, in a message under 200 characters. `sanitizers`
  holding `"address"` then `"undefined"` against the two in the other
  order gives none; two governors of 31 characters differing in the
  last give `governor_differs`.
  *Test:* `tests/test_machine_state.py::test_side_values_differ`, and
  beside it `test_side_values_are_shown_short` and
  `test_side_values_are_compared_whole`.
  *Breaks when:* a differing setting goes unnamed, a run lacking the
  field reads as differing, sides holding the same mix warn, the cut
  text is what is compared (Vestige), or the warning changes the exit.

- **INV-107** — With old `cpu_clock_mhz.end` 3000, new 2840 gives
  `cpu_clock_differs` and 2850 none; -3000 on both sides gives none.
  With old `cpu_temp_c.end` 60 and
  no `peak`, new 71 gives `cpu_temp_differs` naming `cpu_temp_c.end`
  and 70 none. With a `peak` in every run, old 65, a new `peak` of 76
  with the same `end` warns naming `cpu_temp_c.peak`, and a new `peak`
  of 75 with an `end` of 71 gives none. With a `peak` in only two new
  runs, of 76, and every `end` 60, there is none. The same holds for
  `gpu_temp_c` and `gpu_temp_differs`. A new run lacking the field
  gives none. Every case exits 0.
  *Test:* `tests/test_machine_state.py::test_cpu_clock_differs`, and
  beside it `test_temperature_differs`.
  *Breaks when:* a limit is crossed at or below it, `end` is judged
  though every run has a `peak`, a `peak` is judged that some run
  lacks, a clock below zero differs from itself (DOOM Ants), or a
  warning changes the exit.

- **INV-108** — `survey`'s table names a shared directory once. Over
  `runs/a.csv`, `runs/b.csv` and `runs/deep/c.csv`, the text and the
  Markdown heading read "Runs, slowest first, each file in runs/:" and
  the rows show `a.csv`, `b.csv` and `deep/c.csv`. Over `runs/a.csv`
  with `runs-old/d.csv`, with `e.csv`, or alone, or over `./e.csv`
  with `./runs/a.csv`, the heading is "Runs,
  slowest first:" and each row shows its path whole. `--json` gives
  `runs/a.csv` whole.
  *Test:* `tests/test_survey.py::test_table_names_a_shared_directory_once`.
  *Breaks when:* shared letters are taken for a shared directory, so
  `runs-old/d.csv` is shown as `-old/d.csv`; one file loses its
  directory; or `--json` loses it.

- **INV-109** — `compare` names a run that stands apart. With the
  runs' `frame/wall` medians 16.0, 16.0 and 16.2 ms old and 16.0, 16.1
  and 20.0 new, the one `outlier_run` warning reads "new-3 stands
  apart from the other new runs: its frame/wall median in view
  segments is 20.000 ms and theirs lie from 16.000 to 16.100 ms;
  re-run it", with exit 2. The old runs' range is under the floor, so
  old-3 is not named. New medians of 12.0, 16.0 and 16.1 name new-1.
  Old 16.0, 16.1 and 20.0 against new 16.0, 19.9 and 20.0 name old-3,
  then new-1. New medians of 16.0, 18.0 and 20.0, or of 16.0, 16.0,
  20.0 and 20.0, name none, with exit 2. Old 16.0, 16.1 and 16.2
  against new 26.0, 26.1 and 30.0 is `slower`, exit 1, and names none.
  A `noisy` `gpu/opaque` beside a steady `frame/wall` names none, with
  exit 0. Two runs alone, of 16.0 and 20.0, name neither; no command
  judges a set of two, so the test asks `_outlier` itself.
  New medians of 16.0, 16.0 and 16.48, a range of exactly the floor,
  name new-3. Runs holding the same frames in `spot` and `view`
  segments name new-3 in `spot`, then in `view`. With base medians of
  16.0, 16.1 and 20.0 and two variants of 16.0, 16.05 and 16.1, the
  one `outlier_run` warning opens "base-3 stands apart from the other
  base runs", and one summary sentence says it.
  *Test:* `tests/test_compare.py::test_outlier_run`, and for the base
  run `tests/test_compare_variants.py::test_base_outlier_is_named_once`.
  *Breaks when:* a run is named where `frame/wall` is not `noisy`, or
  for another measure; a set narrower than the floor names one; a run
  is named when dropping it leaves half the range or more; the
  lowest run is never named; a set of two names its lower run
  (Vestige); a range at the floor names none; the text hides a second
  named run; or a base run is named once per variant (DOOM Ants).

- **INV-110** — Plain text shows what a terminal would obey. Under
  `report`, a `sanitizers` name holding a line break then "Warning:
  fake" gives one warning line, quoting it with `\n`; the same name
  with the typed characters `\` and `n` is quoted with `\\n`. Names
  holding U+001B, U+0000 and U+202E show `\x1b`, `\x00` and `\u202e`;
  a Cyrillic name prints as written. 5000 names give the first five
  and "and 4995 more", in a line under 200 characters; six give five
  and "and 1 more"; five give all five. A `renderer` of `llvmpipe`, a
  line break and 50000 more characters gives one line under 200.
  `--json`'s message holds the line break itself, and Markdown has
  the name on one line. Under `survey`, a directory holding a line
  break and U+001B is named in the heading with `\n` and `\x1b`, and
  no line opens "Warning: fake"; `--json` gives the paths exactly. A
  file named `C:\new.csv` is shown with one backslash. In Markdown a
  file named `my_runs*|.csv` has `*` and `|` escaped (Vestige). A
  missing file under that directory is named the same way.
  One character of each listed range is shown as an escape, and the
  joiners print as written. Each header field that may hold any
  string, and an undefined header key, holding a forged line, U+001B,
  a typed `\n` and 50000 characters, leaves every line of `report`,
  `check` and a `compare` under 700 characters with no line opening
  "Warning: fake". § 4.17's warnings quote a `driver` with a typed
  `\n` as `\\n`, and a long `driver` or `commit` with both its ends.
  A baseline file's line of that kind gives one line on standard
  error, under 700 characters, with no control character. So does a
  budget file's long field, and a long `scene` the budgets were not set
  for. Under `--by-scene`, a long scene name is cut in each sentence
  and whole in `--json`. In Markdown each listed character
  becomes a space, and a joiner prints as written. With 30 U+0001 in a
  segment, a scene and a static key, no table row of `report`,
  `floor`, `survey` or `compare`, by scene or not, is over 100
  columns.
  *Test:* `tests/test_plain_text.py::test_header_text_cannot_forge_or_flood_a_line`,
  and beside it `test_path_text_cannot_forge_a_line`,
  `test_each_kind_of_unprinted_character_is_shown`,
  `test_joining_characters_print_as_written`,
  `test_no_header_string_forges_or_floods`,
  `test_baseline_warnings_quote_header_strings`,
  `test_a_baseline_file_cannot_forge_or_flood_standard_error`,
  `test_a_budget_file_cannot_flood_a_line`,
  `test_a_scene_name_cannot_flood_a_sentence`,
  `test_no_table_row_is_widened_by_an_escape` and
  `test_markdown_makes_each_unprinted_character_a_space`.
  *Breaks when:* text from a run file or a path starts a line of its
  own, reaches the terminal as a control or direction character, or
  fills a line without limit; a typed `\n` reads as a line break in a
  header string; a Windows path is doubled; or `--json` loses the
  exact value.

- **INV-111** — A PresentMon capture becomes a run. A capture of one
  process and swap chain, with `MsGPUTime` unlike `MsGPUBusy` on every
  row, a `DisplayedTime` of `NA` on one frame, an `MsCPUBusy` of
  `1.0005` and one of `-1.0005`, and extra columns between the needed
  ones: `import presentmon` writes a file that `check` passes. Its
  frames are the rows in file order; each frame's `frame/wall` is the
  next row's `MsBetweenPresents`, and the last has none;
  `frame/gpu_span` is `MsGPUBusy`; the `NA` frame alone has
  `event/not_displayed`; the two values are `1.001` and `-1.001`.
  `report`, `floor --fps 60` and `survey --fps 60` read the file and
  exit 0. A `MsBetweenPresents` of 0 leaves the frame before it with no
  `frame/wall`, and `check` warns `wall_missing`. A `CPUStartTime`
  lower than the row before it warns `start_out_of_order`, naming both
  lines, and the rows stay in file order; `CPUStartDateTime` values of
  `11:59:00+02:00` then `10:00:00Z`, back as text and forward as
  times, give no warning. A capture with a byte-order mark and CRLF
  line ends reads as one without.
  *Test:* `tests/test_presentmon.py::test_capture_becomes_a_run`, and
  beside it `test_commands_read_an_import`, `test_zero_between_presents`,
  `test_start_order` and `test_a_bom_and_crlf_are_read`.
  *Breaks when:* a wall comes from its own row, `MsGPUTime` is read,
  values pass through a float, or rows are re-sorted.

- **INV-112** — A capture the import cannot read writes nothing. Each
  alone is exit 3, and `RUN` is not created: PresentMon 1's columns,
  the sentence naming `msBetweenPresents` and `MsCPUBusy`; a column
  line with neither set; two processes, the sentence listing both with
  their frame counts, the larger first; a `--process` that matches
  nothing; two swap chains left after `--process`, listed with
  `--swapchain` named; an `MsCPUBusy` of `NA`, naming its line; an
  `MsBetweenPresents` of `1000000000`; an `MsCPUBusy` of `1e30`, or of
  `1_000`; no `--started` and a `CPUStartDateTime` without a zone, or
  no `CPUStartDateTime` column; a `--resolution` of `0x1080`; a `--pid`
  or `--swapchain` that matches nothing; an empty file, a column line
  alone, a row with too few fields, and a field longer than Python's
  `csv` allows. A `RUN` that exists is exit 3
  and keeps its bytes, and so does one made while the import runs. With `--process
  game.exe`, with `--pid 4120`, and with `--swapchain` picking one of
  two, the import exits 0.
  *Test:* `tests/test_presentmon.py::test_refusals`, and beside it
  `test_an_existing_run_is_kept`, `test_a_run_made_during_the_import_is_kept`
  and `test_picking_a_process_and_swap_chain`.
  *Breaks when:* a refusal leaves a file, several processes are merged,
  or a missing start is filled from the file's own time.

- **INV-113** — An imported header lists what it does not know.
  Imported with no fact flags, the header's `unknown` lists `commit`,
  `dirty`, `build_type`, `device`, `renderer`, `driver`, `resolution`,
  `render_scale`, `pipelined`, `display` and `scene`, and each holds
  § 4.18's stand-in. Rows with two `PresentRuntime` values add `api`,
  and so do a capture with no `PresentRuntime` column and rows whose
  `PresentRuntime` is `NA`; rows with
  `SyncInterval` 0 and 1 add `vsync`, and so does a capture with no
  `SyncInterval` column. With every fact flag given, and one runtime
  and one sync interval, the header has no `unknown`. One capture
  imported twice gives one `run_id`.
  *Test:* `tests/test_presentmon.py::test_header`.
  *Breaks when:* a stand-in is written without being listed, a given
  fact is listed, or `run_id` depends on anything but the capture's
  bytes.

- **INV-114** — A field that `unknown` lists is never read as its
  stand-in. The runs are writer-made, so the rule is tested apart from
  the import: each is a copy of `tests/fixtures/passing-run.csv` with
  `resolution` `[1, 1]`, `commit`, `dirty` and `build_type` `debug`
  listed in `unknown`, against the same copy with nothing listed.
  `check`, `report`, `floor`, `survey`, `budget`, `bisect`, `compare`
  and `compare --baseline` each warn `facts_unknown` on the listed
  copy, naming each field, and not on the other. Three listed copies
  against three unlisted ones are refused by `compare` as a
  `resolution` difference, and compared with `--override
  resolution=...`; three unlisted against three unlisted compare. The
  listed `build_type` gives no `debug_build`, and `facts_unknown` says
  it was not judged. A budget whose `match` names `resolution` does
  not match a listed copy. `compare --json` shows a listed `commit` and
  `dirty` as null in its runs. A set whose runs list `commit`, or
  `dirty`, warns `mixed_build`, saying they do not all say their build. A listed `pipelined` gives no CPU-bound share, and the
  sentence says pipelining is unknown. A listed `scene` puts the run
  in no scene under `compare --by-scene`, with its reason. A listed
  `dirty` is marked "(dirty unknown)" in `baseline_not_interleaved`,
  and `bisect`'s dirty warning names each listed value, and still says
  a known dirty build had uncommitted changes. A listed `driver` warns
  `baseline_driver_differs`. A listed `renderer` or `device` of
  `llvmpipe` gives no `software_renderer`. When every run lists
  `resolution`, the refusal says it is unknown in every run. A header
  whose `unknown` holds `schema`, `engine`, `tier`, or `device` twice
  is a header breach.
  *Test:* `tests/test_unknown_facts.py`.
  *Breaks when:* any reader compares, matches or shows a listed field's
  stand-in, a command leaves out `facts_unknown`, or a bad `unknown` is
  accepted.

- **INV-115** — `report` says a run came from PresentMon. On an
  imported run, the opening sentences hold "imported from PresentMon,
  so it has no passes" in place of the costliest-pass sentence, and the
  pass tables hold no remainder. The same rows under a `tool.name` of
  `bench` are reported as before.
  *Test:* `tests/test_presentmon.py::test_report_says_imported`.
  *Breaks when:* the sentence keys on anything but `tool.name`, or an
  engine-written run loses its remainders.

- **INV-116** — The kit's expected files are what the shipped writer
  makes. `kit DIR` into a missing directory writes `README.txt` and,
  for each case, a `NAME.json` and a `NAME.csv`. Under `check
  --strict`, each `NAME.csv` gives exactly the warning codes its
  `warns` lists, and it matches itself under `check --expect`. Each
  case's JSON, turned into calls on `include/frameledger.h` by § 4.19's
  table and built, writes a file that `check --expect NAME.csv`
  matches. The driver sizes the buffer to hold the opening lines, the
  close line and one row. Before each kept row it hands on the pending
  bytes but keeps the opening lines' length of them pending, and before
  a dropped row hands on nothing, so the dropped row's `fled_row` meets
  a full buffer and returns `FLED_DROPPED`. So a dropped row must follow
  a kept one. `kit` into a directory holding one file is exit 3 and
  writes nothing. Run from the release `.pyz`,
  `kit` writes the same files as from the tree. The C leg needs a C
  compiler. Without one, `tests/writer/test_kit.sh` fails, saying
  which checks did not run, as `tests/writer/test_compile.sh` does.
  *Test:* `tests/test_kit.py::test_kit_is_written`, beside it
  `test_kit_refuses_a_full_directory` and `test_kit_from_the_release`,
  and `tests/writer/test_kit.sh`.
  *Breaks when:* an expected file disagrees with the shipped writer, a
  case's `warns` is not what `check --strict` gives, or the kit is
  missing from the release.

- **INV-117** — `check --expect` matches content, not layout. An
  expected file and a copy with its header keys reordered, its JSON
  spaced, its rows shuffled, its lines ended in CRLF and a `1.0` in
  place of a `1` match, exit 0. Each alone is exit 1, its difference
  named in the summary: one row written twice; one of two identical
  rows missing; one value `5.251` for `5.250`; a field quoted that
  holds no comma or quote; a header value changed; a `true` in place
  of a `1`; the close line
  missing. Two `FILE`s, or an expected file that does not exist, is
  exit 3.
  *Test:* `tests/test_kit.py::test_expect`.
  *Breaks when:* rows are compared as a set or by parsed number, or
  key order counts.

- **INV-118** — `check --strict` names what is legal but unwise. A
  clean fixture gives no warning of any kind under `--strict` and exits
  0. It has segments, a fraction in `started_utc`, machine-state
  fields, inputs, and walls that vary. For each § 4.19 code, that
  fixture with the one mistake added warns that code and no other, and
  exits 1 under `--strict`. Without `--strict` it gives none of them
  and exits 0. At each threshold, one step short gives no warning:
  9 equal walls for `wall_fixed` and `gpu_span_flat`; a ceiling on 2
  frames for `wall_ceiling`; 4 slow frames, and a median gap of 2,
  for `wall_periodic`; a slow frame on every `event/cut` gives none.
  Walls that are all whole milliseconds give no `wall_ceiling`.
  Walls of 28.571 and 57.143 ms warn `wall_stepped`; the same with one
  0.050 ms wall, or with `vsync` listed in `unknown`, do not. A
  `cpu_span` 1% over its wall in a run not pipelined gives no
  `span_over_wall`, and one just over 1% does. `gpu_span` over its wall
  on half the frames, its total under the walls', gives none whether
  `pipelined` is true, false or listed in `unknown`. In a run of 100
  frames whose other `cpu_span`s are half their walls, a `cpu_span`
  over its wall on one frame by 5% warns when `pipelined` is false,
  and not when it is listed. Three depth-0 rows over their span by 2
  thousandths give no `passes_over_span`, and by 3 they do. A run
  numbered from frame 1000 gives no warning. A plain `frame_missing`
  hole exits 1 under `--strict`.
  *Test:* `tests/test_strict.py`.
  *Breaks when:* a code fires on a run without its mistake, a
  threshold is off by one, `--strict` leaves a warning at exit 0, or a
  strict code shows without the flag.

- **INV-119** — An import marks generated frames. A capture whose
  `FrameType` alternates `Application` and `AMD AFMF` imports with
  `event/generated` `1.000` on each `AMD AFMF` frame and on no
  `Application` frame. Its summary says how many were generated, and
  `import.generated` is `{"AMD AFMF": N}`. A `FrameType` of `Something
  New` is marked too. The same capture without the `FrameType` column
  marks no frame, `generated` is null, and the summary says every frame
  is read as the application's.
  *Test:* `tests/test_generated_frames.py::test_import_marks_generated_frames`.
  *Breaks when:* a value other than `Application` is read as the
  application's, a generated row is dropped, or a missing column passes
  in silence.

- **INV-120** — By default, the application's frames are judged. A run
  rendering every 16.666 ms, with a generated frame half-way, has walls
  of 8.333 ms throughout, `frame/cpu_span` 5.000 on its application
  frames and 0.000 on its generated ones. `floor --fps 100` fails its
  window check, since the application renders 60 a second, and `survey
  --budget-ms 10` flags it. With `--all-frames`, both pass. Three such
  runs against three without `event/generated` but the same rows judge
  `frame/cpu_span`'s median 5.000 on one side and a lower one on the
  other; with `--all-frames` both sides agree. Each command's opening
  sentences say how many frames were generated and left out, and JSON
  gives `generated_frames` and `all_frames`. The fixture without
  `event/generated` gives the `--all-frames` answers either way, so
  only the mark changes them.
  Ten generated frames of 100 ms before the first application frame
  start the timeline a second late, so a 50 ms first application frame
  is judged after a 1 s warm-up; with one of their walls missing,
  `floor` is inconclusive. Pacing pairs application frames across the
  generated frame between them, and a generated frame's segment and
  events are not read. `compare --by-scene` and `--variant` say the
  same sentences and give `all_frames`.
  *Test:* `tests/test_generated_frames.py::test_application_frames_are_judged`,
  `tests/test_generated_frames.py::test_all_frames_counts_every_frame`,
  `tests/test_generated_frames.py::test_generated_frames_before_the_first`,
  `tests/test_generated_frames.py::test_generated_rows_are_not_read`,
  `tests/test_generated_frames.py::test_all_frames_by_scene_and_by_variant`.
  *Breaks when:* a generated frame is counted by default, its wall is
  dropped rather than added to the application frame before it, which
  would keep 8.333 ms walls and pass `floor`, the walls before the
  first application frame are dropped, or `--all-frames` still leaves
  it out.

- **INV-121** — A generated frame's missing wall is not guessed, and
  the mark is `1.000`. An application frame followed by a generated
  frame with no `frame/wall`, not the run's last, has no `frame/wall`
  of its own, so `floor`'s window check is inconclusive. An
  `event/generated` of `2.000` is a `check` breach naming its line. A
  run of 300 frames, every one generated, is exit 3 under `floor`,
  `report`, `budget` and `compare`, naming `--all-frames`; unjudged
  under `survey`; unread under `compare --by-scene`; a skip as a
  tested `bisect` run and a stop as a reference. With `--all-frames`,
  `floor` judges it. Application frame 0, generated 1, frame 2
  missing, generated 3 and application frame 4: frame 0 has no wall.
  Frames 0 to 400 with 400 generated and 399 missing: `floor` is
  inconclusive, naming frame 399.
  *Test:* `tests/test_generated_frames.py::test_a_missing_generated_wall`,
  `tests/test_generated_frames.py::test_the_mark_is_one`,
  `tests/test_generated_frames.py::test_no_application_frame`,
  `tests/test_generated_frames.py::test_every_command_refuses_no_application_frame`,
  `tests/test_generated_frames.py::test_a_hole_among_generated_frames`,
  `tests/test_generated_frames.py::test_a_hole_after_the_last_application_frame`.
  *Breaks when:* the application frame keeps its own wall alone, or a
  wall summed across a missing frame, a hole after the last application
  frame passes, any value marks a frame, or a run
  with no application frame is judged over nothing.

- **INV-122** — `:p99` judges a measure's 99th percentile. Old and new
  sets of three runs hold `gpu/X` on every other frame of 4000, so 2000
  frames each, with equal medians and the new runs' slowest 2% twice
  the old runs'. `--measure gpu/X` passes, exit 0, and so does
  `gpu/X:median`; `--measure gpu/X:p99` fails, exit 1, printing 2000
  frames beside it, and JSON's `old_frames` and `new_frames` are 2000
  for each run. `gpu/X` with `gpu/X:p99` is allowed, and only the
  `:p99` entry is `suffixed`. `frame/gpu_span:p99` is judged and ranked
  after `frame/cpu_span`'s median. `mem/m:p99`, `gpu/X:p95`, `gpu/X:`,
  `gpu/X:P99`, `frame/wall` with `frame/wall:p99`, `gpu/X` with
  `gpu/X:median`, and `gpu` are exit 3, each named as typed. With
  `--variant`, `gpu/X:p99` ranks the variants by its 99th percentile.
  *Test:* `tests/test_measure_p99.py::test_p99_of_a_pass`,
  `tests/test_measure_p99.py::test_suffix_refusals`,
  `tests/test_measure_p99.py::test_variants_rank_by_the_suffix`.
  *Breaks when:* the suffix is ignored, the percentile counts frames
  without the pass, or a bare name changes what it judges.

- **INV-123** — Under 1000 frames, a `:p99` is `too_few`. INV-122's
  sets with one run holding `gpu/X` in 999 frames give `too_few`, exit
  2, and the summary names the entry with 999 frames; at 1000 the entry
  is judged. Beside a long segment kind, a 50-frame kind's `:p99` entry
  is `too_few`, named, and the verdict is the long kind's, `pass` when
  it is unchanged. Twenty 120-frame segments holding `gpu/X` in 1200
  frames are judged. A bare `frame/wall` over 999 frames still judges
  its 99th percentile. A `:p99` one run lacks is inconclusive without
  "a longer run" in the summary. With no `--measure`, a compare whose
  every measure is unmatched is inconclusive.
  *Test:* `tests/test_measure_p99.py::test_too_few_frames`,
  `tests/test_measure_p99.py::test_nothing_judged_never_passes`.
  *Breaks when:* the bound is off by one, a short kind beside a long
  one makes the compare inconclusive, segments are counted apart, a
  bare `frame/wall` gains the bound, or a compare judging nothing
  passes.

- **INV-124** — `bisect` judges any measure's 99th percentile. With
  INV-122's runs as tested runs, `--measure gpu/X --statistic p99
  --bad-above T`, `T` between the old and new 99th percentiles, exits
  1, and the median exits 0. `--statistic p99` on a `mem` measure is
  128. A tested run holding `gpu/X` in 999 of the chosen frames skips,
  125, `skip_reason` `short`; a reference with 999 stops, 128. A
  tested run with 999 at another depth skips as `depth`.
  *Test:* `tests/test_measure_p99.py::test_bisect_p99`.
  *Breaks when:* `p99` on a pass is still 128, or a short run is judged.

- **INV-125** — `budget` judges a frame's CPU and GPU spans. A run of
  200 `view` frames whose `frame/gpu_span` is 10.000 ms but 20.000 ms
  on its three slowest, and 50 `load` frames at 30.000 ms, every row
  at depth 0, has a view p99 of 20.000 and a view median of 10.000.
  `frame,gpu_span,view,,p99,16.667` is over, exit 1;
  `frame,gpu_span,view,,median,16.667` and
  `frame,gpu_span,view,,p99,20.000` hold, exit 0; each value is
  `report`'s `frame_times` figure. `frame,gpu_span,*,,p99,20.000` with
  `frame,gpu_span,load,,p99,40.000` holds: the named line replaces `*`
  for load, and its entry, over 50 frames, warns `budget_few_frames`.
  `frame,cpu_span` is judged the same way. `frame,wall`,
  `frame,fence_wait` and `frame,gpu_span` with depth `0` are exit 3,
  each naming its line, and `frame,wall`'s summary names `floor`. The
  same run without `frame/gpu_span` lists the `gpu_span` line in
  `unmatched`, exit 2, as does a `view` line, its entry's category
  `frame` and depth null. Without `frame/gpu_span` on 50 view frames,
  `frames` is 150; on 100, 100 frames do not warn and 99 do. Span
  rows at depths 0 and 3 are one span. A 1 s warm-up leaves the three
  slow frames out, so the view p99 holds at 10.000.
  *Test:* `tests/test_budget_spans.py::test_frame_span_budgets`,
  `tests/test_budget_spans.py::test_frame_span_refusals`,
  `tests/test_budget_spans.py::test_frames_holding_the_span`,
  `tests/test_budget_spans.py::test_a_span_has_no_depth`,
  `tests/test_budget_spans.py::test_a_span_after_the_warm_up`.
  *Breaks when:* a `frame` line is refused, `frame/wall` is judged, a
  span's value is not `report`'s, a span's depth is compared with the
  line's, or a span no frame has passes.

- **INV-126** — `report --html PAGE` writes a page beside the usual
  output. On success, standard output is byte for byte `report`'s
  without `--html`, as text, `--json` and `--markdown`. The page holds
  the opening sentences before its graph and the tables after. It
  holds no `<script`, `<object`, `<embed`, `<iframe`, `@import` or
  attribute starting `on`, and every `url(`, `href=` and `src=` in it
  starts `#`. A second run replaces it. With PAGE holding an earlier page:
  `--fps 60` without `--html`, `--fps 60 --fps 30` and `--fps 2000000`
  each exit 3 with nothing on standard output; a FILE with a breach
  exits 3 with `report`'s error output; PAGE in a missing directory
  exits 3 naming PAGE on standard error alone; a write to the new file
  that the test makes fail part way exits 3; a FILE with a breach,
  given `--fps 2000000` or an empty PAGE, exits 3 with nothing on
  standard output. Each leaves PAGE the same
  file, by inode, holding that page, and no new file beside it. PAGE
  naming FILE through a symbolic link, as `dir/../FILE`, and as a hard
  link each exit 3 and leave FILE unchanged. PAGE as a link to an
  earlier page becomes the page, a file of its own, and that page is
  unchanged.
  With PAGE at mode 0600, a umask of 022 and standard output a closed
  pipe, the exit is 3, PAGE holds the new page and, on Linux and macOS,
  its mode is 0644.
  *Test:* `tests/test_html.py::test_page_beside_the_output`,
  `tests/test_html.py::test_the_page_is_a_new_file`,
  `tests/test_html.py::test_page_refusals`,
  `tests/test_html.py::test_page_is_never_file`.
  *Breaks when:* `--html` changes standard output, the page fetches or
  runs anything, a refused or failed report touches or removes PAGE,
  or FILE is overwritten.

- **INV-127** — The graph draws the run. A run of 100 frames with
  16.000 ms walls, frame 50's 100.000 ms, frames 0 to 29 in `menu:1`,
  30 to 98 in `view:1` and 99 in `load:1`, has axes naming s and ms,
  the ms axis up to 110.000. `menu:1` and `view:1` are band labels in
  SVG text above the plot, their bands filled with different patterns;
  `load:1` has a band and no label. Under "Segments, in run order:"
  the list is `menu:1` from 0.000 s to 0.480 s, `view:1` from 0.480 s
  to 1.668 s and `load:1` from 1.668 s to 1.684 s. A band just wider
  than its label's 0.7 em per character plus 1 em is labelled, and one
  just narrower is not; each is listed. Marker 1 is at frame 50's
  point, markers 1 to 10 follow `worst_frames`, no number is smaller
  than the page's text, and the numbers of markers 2 to 10, on frames
  0 to 8, do not overlap. With frames 495 to 504 of 1000 at 30.000 ms
  under one `view:1` band, no two numbers on one line are within 0.5
  em and none touches the band's label. The graph's label is "Frame time against
  time: median wall 16.000 ms; slowest frame 100.000 ms, frame 50, at
  0.900 s." It has no `<title>` element or `title` attribute. `--fps
  60` adds a dashed line labelled "60 fps budget: 16.667 ms" under the
  plot, and the sentence "The dashed line is the 60 fps budget: 16.667
  ms." under the graph, `--fps
  59.94` one labelled "59.94 fps budget: 16.684 ms", and `--fps 5`
  takes the ms axis up to 220.000; without `--fps` no budget line is
  drawn. Removing frame 70's `frame/wall` draws frames 0 to 69 and
  says "The graph stops after frame 69: the timeline cannot be built
  past frame 70."; removing frame 70 instead says the same; removing
  frame 0's says "There is no graph: the timeline cannot be built past
  frame 0." Frames 0 to 2 marked `event/generated`, with frame 1
  or its `frame/wall` removed, say the same of frame 1. With frame 0
  the fastest and frame 1's `frame/wall` removed, frame 0 is drawn as
  a dot. Marking frame 61 `event/generated` draws frame 60 at
  32.000 ms and no point for frame 61; with `--all-frames`, both are
  drawn at 16.000 ms. The run with no `frame/wall` row says "No frame
  has a wall, so there is no graph." and draws none.
  *Test:* `tests/test_html.py::test_graph_of_a_run`,
  `tests/test_html.py::test_band_labels`,
  `tests/test_html.py::test_markers`,
  `tests/test_html.py::test_budget_line`,
  `tests/test_html.py::test_a_missing_wall_stops_the_graph`,
  `tests/test_html.py::test_generated_frames_on_the_graph`,
  `tests/test_html.py::test_no_graph_without_walls`.
  *Breaks when:* bands differ only in colour, a label sits over the
  plot, a band is missing from the list, marker numbers
  shrink or overlap, a fact is in a tooltip, frames past a missing
  wall are drawn, or the graph reads frames § 4.20 leaves out.

- **INV-128** — A long run keeps its slow frames. 6000 frames at
  16.000 ms, frame 3001's 200.000 ms, draw 1200 columns; column 600
  holds frames 3000 to 3004 and reaches from 16.000 to 200.000 ms.
  The sentence "6000 frames are drawn as 1200 columns; each shows its
  fastest and slowest frame." is under the graph, and marker 1 is at
  frame 3001's point. 1200 frames draw 1200 points and no such
  sentence. 1201 frames draw 1200 columns, the last holding two
  frames, and say "1201 frames are drawn as 1200 columns; each shows
  its fastest and slowest frame." 1300 frames with frame 1201's
  `frame/wall` removed draw 1201 frames as 1200 columns, the last
  holding frames 1199 and 1200.
  *Test:* `tests/test_html.py::test_long_runs_in_columns`.
  *Breaks when:* a column averages its frames, so frame 3001 shows as
  52.800 ms, the bound is off by one, columns count frames past the
  stop, or the sentence is missing or said of an unmerged run.

- **INV-129** — Outside text cannot add markup. A run whose static
  line holds `</table><script>x</script> & "q" 'r'` and a value with
  U+202E gives a page holding `&lt;/table&gt;&lt;script&gt;`, `&amp;`,
  `&quot;q&quot;`, `&#39;r&#39;` and `\u202e`, as § 4.8 shows it, and
  no `<script` and no U+202E. A segment `a<b>&"':x</text><script>1`
  is one band's label and one entry of the list, each as written and
  neither adding an element.
  *Test:* `tests/test_html.py::test_outside_text_is_escaped`.
  *Breaks when:* any of `&`, `<`, `>`, `"` or `'` reaches the page
  unescaped, or the page skips § 4.8's cleaning.

- **INV-130** — The page is for normal vision first. By default its
  style sheet leaves the root text at the browser's size. Every length
  with a unit in the style sheet, and the graph's width and height,
  are in `em` or `rem`, the width 75rem over a 1200-unit view box;
  nothing in the page is in `px`. In print alone the graph is at most
  100% of the paper's width, on a landscape page, its shape kept. No label in the graph sets a font
  size of its own, by a style rule or an attribute. The data line, the budget line and the markers'
  outlines are at least 2 units wide. The graph's box scrolls
  sideways. A "Larger text and lines" checkbox with its label is first
  in the page. Its checked state, and `prefers-contrast: more`, each
  set the root text to 1.25rem. Contrast, by WCAG 2.2's formula over
  every colour the page sets, in its style sheet or in SVG attributes:
  by default at least 4.5:1 for text, and 3:1 for the line, the budget
  line and the markers against the background and each band fill, and
  3:1 for band edges against the background; under the switch and
  under `prefers-contrast: more`, at least 7:1 for each, and 3:1 for
  grid lines.
  *Test:* `tests/test_html.py::test_normal_vision_first`,
  `tests/test_html.py::test_larger_text_and_lines`,
  `tests/test_html.py::test_contrast`,
  `tests/test_html.py::test_printed_graph_fits_the_paper`. How the
  printed page looks was seen by hand in Chrome and Firefox, 2026-12-23.
  *Breaks when:* the default text is set larger, the printed graph is
  cut off at the paper's edge, the switch needs
  script or `prefers-contrast: more` changes nothing, a length is in
  `px`, a line is under 2 units, or a colour falls under its contrast,
  one set as an SVG attribute included.

- **INV-131** — A run that changes segment very often keeps a small
  page. 1201 frames at 16.000 ms, alternating between `a:1` and `b:1`,
  are 1201 bands: the graph draws no band and no band label, and "The
  graph has 1201 segment bands, more than the 1200 it can draw, so it
  draws none." is under it. The list holds 100 entries, the first
  "a:1, from 0.000 s to 0.016 s" and the last "b:1, from 1.584 s to
  1.600 s", then "1101 more segments are not listed." 1200 such frames
  draw 1200 bands and say no such sentence; their list ends "1100 more
  segments are not listed." 2400 frames changing segment every second
  frame are drawn as 1200 columns over 1200 bands; 2402 draw no band.
  1300 alternating frames with frame 1201's `frame/wall` removed say
  both sentences of 1201 bands; with frame 1200's removed, 1200 bands
  are drawn. 101 alternating frames list 100 bands, then "1 more
  segment is not listed."; 100 list them all and say nothing after. A
  run with no segment has no list.
  *Test:* `tests/test_html.py::test_band_cap`,
  `tests/test_html.py::test_the_band_list_is_cut`,
  `tests/test_html.py::test_no_band_list_without_segments`.
  *Breaks when:* the cap is off by one or counts frames or columns, a
  capped run still draws bands or labels, bands past the graph's stop
  are counted, the list grows with the run, or the count of bands left
  out is wrong or missing.

- **INV-132** — `compare` names a run whose own frame times scatter.
  A new run of 1000 `frame/wall` values in `view` segments, 979 at
  16.000 ms and 21 at 40.000 ms, gives one `noisy_run` warning: "new-2:
  21 of its 1000 frame/wall values in view segments, 2.10%, are over
  twice their median of 16.000 ms, where more than 2% warns; something
  else may have slowed the run, so re-run it". The compare passes, exit
  0. 21 at exactly 32.000 ms give no warning, and pass, exit 0. 20 at
  40.000 ms, 2.00%, give none, with `warns` false. 21 of 1049 at
  40.000 ms warn, "21 of its 1049 frame/wall values in view segments,
  2.00%", with `share_pct` 2.0 and `warns` true. The 1000-value run's `noise` entry is
  `{"segment_kind": "view", "frames": 1000, "median": 16.0,
  "over_twice": 21, "share_pct": 2.1, "quartile_spread": 0.0, "judged":
  true, "warns": true}`. 250 values at 12.000 ms, 499 at 16.000 and 251 at 24.000 have
  a `quartile_spread` of 0.75: the nearest ranks 250, 500 and 750. A
  `spot` kind of 999 values, 100 of them slow, gives no warning, and
  its entry has `judged` false. 479 calm and 21 slow values in `view:1`
  with 500 calm in `view:2` are one `view` entry of 1000 values, and
  warn. 1000 frames at 16.000 ms, each followed by a generated frame at
  4.000 ms, are 1000 walls of 20.000 ms and give none; with
  `--all-frames` they are 2000 walls with a median of 4.000 ms, and
  "1000 of its 2000" warn. Two runs that warn each have a sentence.
  Under § 4.16 a base run that warns is named once, opening with its
  own name. `report` and `bisect` over the same noisy run give no
  `noisy_run` and no `noise`.
  *Test:* `tests/test_noisy_run.py::test_noisy_run`,
  `tests/test_noisy_run.py::test_short_kind_is_unjudged`,
  `tests/test_noisy_run.py::test_segments_of_a_kind_are_pooled`,
  `tests/test_noisy_run.py::test_generated_frames`,
  `tests/test_noisy_run.py::test_base_run_is_named_once`,
  `tests/test_noisy_run.py::test_only_compare_judges_it`.
  *Breaks when:* the share counts a value at exactly twice the median,
  or warns at exactly 2 percent; the rounded share decides; a kind
  under 1000 values is judged or missing from `noise`; kinds are pooled
  together, or one kind's segments are judged apart; generated frames
  are counted without `--all-frames`; the warning changes a verdict or
  exit; or a base run is named once per variant.

- **INV-133** — `report --html` replaces only an earlier page. With
  FILE breaking the format, PAGE as a run file, an empty file, a file
  starting as a page does but for its `<title>` line, a folder, and, on
  Linux and macOS, a link to a file holding "kept", a link to nothing
  and a FIFO each exit 3 within 10 seconds, with nothing
  on standard output and an error naming PAGE and saying it is not a
  frameledger page. None changes anything in PAGE's folder. A file
  holding only the page's start, from `<!DOCTYPE html>` to the
  `<title>` line, then "old", is replaced by the page, exit 0.
  *Test:* `tests/test_html.py::test_page_replaces_only_a_page`.
  *Breaks when:* a file that is not a page is replaced, the refusal
  comes after FILE is read, the check opens a FIFO, or a page from an
  earlier version, with another style sheet, is refused.
- **INV-134** — `floor`'s window check judges at most 24 h after the
  warm-up. A run whose frame walls go on longer leaves it inconclusive
  without judging any window, and the summary gives the run's length
  after the warm-up in seconds and hours. Only the window check is
  refused: the frame check still judges every frame, and a frame over
  the budget fails the run, as under INV-7. So such a run exits 2 with
  `--no-frames`, and 1 when a frame is over the budget. A run of
  exactly 24 h is judged.
  *Test:* `tests/test_floor.py::test_a_run_past_a_day_is_not_windowed`,
  a run of a thousand 999999999.999 ms frames, with and without
  dropped rows, where stepping the windows fails the test; and runs of
  exactly 24 h and 24 h plus 1 µs.
  *Breaks when:* the window check steps through such a run, or a run of
  exactly 24 h is not judged.
- **INV-135** — The writer cannot write a file the reader refuses for
  its bytes: `fled_open` refuses a `run_id` beginning with `#`, and a
  `run_id`, header or static line that is not UTF-8 or holds a control
  character, U+0000 to U+001F or U+007F to U+009F; `fled_row` refuses
  a segment that is either. Each writes nothing, and `w->refused`
  names the parameter. Well-formed UTF-8 of two, three and four bytes a
  character is taken, the euro sign (E2 82 AC) and U+00A0 included.
  *Test:* `tests/writer/test_writer.c::test_hash_run_id`,
  `tests/writer/test_writer.c::test_utf8`,
  `tests/writer/test_writer.c::test_control_characters`,
  `tests/writer/test_writer.c::test_refused_names_the_parameter`.
  *Breaks when:* a check takes bytes Python's strict UTF-8 decoder
  refuses (an overlong form, a surrogate, a code point past U+10FFFF, a
  cut sequence), takes U+0080 to U+009F, refuses a byte from 0x80 to
  0x9F that continues another character, or a refusal names no
  parameter or the wrong one.
- **INV-136** — `check` warns `frame_count`, naming both numbers, when
  the rows hold `frame/wall` and the close line's `frames` is below how
  many frame numbers the rows name, or above it with `rows_dropped` 0.
  Otherwise it gives no such warning, and never a breach.
  *Test:* `tests/test_check.py::test_frame_count_is_checked_against_the_rows`,
  a count equal, too low, too high, each of those two with rows dropped,
  too high with no `frame/wall`, and a hole with its frame counted and
  not; `tests/test_check.py::test_warnings_do_not_fail`.
  *Breaks when:* a count too high or too low passes unwarned, dropped
  rows excuse a count too low or a file with no `frame/wall` warns, the
  count is taken from the span of frame numbers rather than how many
  there are, or the difference is a breach.
- **INV-137** — `check` warns `forgiven_breach`, never a breach,
  with rule `segment_control` on each row whose segment holds a
  control character, U+0000 to U+001F or U+007F to U+009F, and with
  rule `run_id_length` once, on the header's line, when `run_id` is
  over 64 bytes. A row that breaches another rule gets that breach
  alone, and a line feed ends the row. `check --strict` exits 1 on
  either warning.
  *Test:* `tests/test_check.py::test_a_control_character_in_a_segment_is_forgiven`,
  a tab, NUL, CR, U+001C, U+001E, U+001F, DEL, U+0080, NEL and U+009F,
  each in a segment's kind and its id; `tests/test_check.py::test_a_run_id_over_64_bytes_is_forgiven`,
  65 bytes, 33 characters of two bytes, and 63 bytes and one of two;
  `tests/test_check.py::test_a_run_id_of_64_bytes_is_not_warned`;
  `tests/test_check.py::test_a_segment_without_a_control_character_is_not_warned`;
  `tests/test_check.py::test_a_line_feed_in_a_segment_ends_the_row`;
  `tests/test_check.py::test_a_breached_row_is_not_also_warned_for_its_segment`;
  `tests/test_check.py::test_segment_control_is_counted_once_per_file`.
  *Breaks when:* either is a breach, as releases before FLED-0128 read
  such a file; a control character passes unwarned; a row that
  breaches also warns; or `run_id` is measured in characters, not
  bytes.
- **INV-138** — `report` gives each segment kind holding a
  `frame/wall` the four `lows` of § 4.8, over the same walls as the
  kind's `frame_times` `wall` entry. A mean takes the slowest
  ⌈frames/100⌉ or ⌈frames/1000⌉ walls, and is made a rate after it is
  taken, so a mean low is never above its percentile twin. The text's
  `Lows in <kind> segments` table names each low as § 4.8 does, and
  `report.schema.json` names `lows` (FLED-0041 INV-1 holds the output
  to it).
  *Test:* `tests/test_lows.py::test_lows`, a kind of 1050 frames,
  1035 of 10 ms and 15 slower ones of different lengths, where a count
  rounded down (10 and 1, not 11 and 2), a mean of rates, or a
  percentile that is not nearest-rank gives another number, beside a
  second kind of other walls, which must not move the first's;
  `::test_ranks_are_counted_in_integers`, 41000 frames, where a
  floating-point rank picks the 40960th wall, not the 40959th;
  `::test_a_long_kind_fits`, a kind name of 32 bytes, its table within
  100 columns; `::test_a_mean_low_is_never_above_its_twin`, each mean
  low at or below its percentile twin at eight counts from 1 to 2100
  frames, of walls from 1 to 97 ms.
  *Breaks when:* any of those holds, a kind's lows read another kind's
  walls, two lows share a name in the text, or the schema refuses
  `lows`.
- **INV-139** — `report` warns `too_few_for_low` once for each
  segment kind with `lows` and fewer than 1000 frames, naming the
  kind, its frames, and how many frames each mean rests on, each with
  its own sentence; a kind of 1000 frames or more gives none. It
  changes no verdict or exit code.
  *Test:* `tests/test_lows.py::test_too_few_for_low`, kinds of 999
  and 1000 frames and 50 frames with no segment in one run, two
  warnings and two sentences, and `floor` on the same run.
  *Breaks when:* a kind of 999 frames is not warned, one of 1000 is,
  the warning is given per run, not per kind, or `floor` gives it.
  Amended by FLED-0132: `shown_lows` are warned apart from `lows`, so a
  kind may give two. *Test:* `tests/test_shown.py::test_shown_too_few_for_low`,
  a kind of 1200 walls and 999 intervals: one warning, naming
  `shown_lows`.

- **INV-140** — `check` and `report` warn `shown_rows`, never a
  breach, by § 4.4: once `shown_clock` names a source other than
  `none`, on a frame with neither `frame/shown_interval` nor
  `event/not_displayed`, but not on the first shown frame or the
  frames in flight; with no first shown frame; and, whatever
  `shown_clock` says, on a frame holding both, an
  `event/not_displayed` of another value than `1.000`, and an
  interval of zero or less. With `shown_clock` absent, a frame with
  neither gives none.
  *Test:* `tests/test_shown.py::test_shown_rows`, under `check` and
  `report`, `shown_clock` `presentmon`, walls of 16.667 ms and
  intervals of 16.667 ms, frames 0 to 11: frame 0 with neither; frames
  1 to 4 and 7 with intervals, frame 4's written after frame 7's rows;
  frame 5 with neither; frame 6 `event/not_displayed` alone; frame 8
  with both; frame 9 `event/not_displayed` of `0.000`; frame 10 an
  interval of `0.000`; frame 11 with neither. Then the same rows
  under `none`, where frames 1 to 4 and 6 to 10 warn, and with
  `shown_clock` absent, where frames 8, 9 and 10 alone warn. Then a
  file whose frame 0 has an interval.
  *Breaks when:* frame 0, 6 or 11 is warned, frame 5, 8, 9 or 10 is
  not, a late row is read as missing, the warning is a breach, the
  absent header warns on frame 5, or the last file gives no warning.
- **INV-141** — `report` gives `shown_pacing` and `shown_lows`
  per segment kind holding a `frame/shown_interval`, by § 4.8's
  rules over every frame with an interval, never over walls; a pair
  spans frames carrying `event/not_displayed` and nothing else. Where
  the header names `shown_clock` or a frame holds the row, a kind
  with none says "no shown data" in place of its `Shown lows in`
  table; with neither, the text is as before FLED-0132.
  *Test:* `tests/test_shown.py::test_shown_figures`, refresh 60 Hz:
  a `view` kind of 1200 frames, walls of 25.000 ms, intervals
  alternating 16.667 and 33.333 ms, so both sums agree; one
  `event/not_displayed` frame between two shown ones, the next
  interval holding its time; one frame with neither, `shown_clock`
  absent; and a `move` kind of 50 frames with walls alone.
  `::test_no_shown_data`, the same file with `shown_clock`,
  `refresh_hz`, every `frame/shown_interval` and every
  `event/not_displayed` removed,
  its text equal to the text of that file under the analyser before
  FLED-0132, stored beside it.
  *Breaks when:* the shown pacing or lows equal the walls', a pair
  skips a frame with neither row, `move` gets a shown entry or loses
  "no shown data", the warning `shown_wall_mismatch` is given, or the
  old file's text changes.
- **INV-142** — `report`, and `floor` under
  `--measure frame/shown_interval`, warn `shown_wall_mismatch` once
  per run when § 4.9's two sums differ by more than 6 times those
  walls' median, either way, and not at 6 times; it is not judged when
  a frame in the range has no `frame/wall`, a frame number in it is
  missing, or there is no first shown frame. `floor` without the
  flag never gives it. It changes no verdict or exit code.
  *Test:* `tests/test_shown.py::test_shown_wall_mismatch`, 200
  frames of 10 ms walls and intervals, one interval at frame 150
  raised so the shown sum is 60 ms over (none) and 60.001 ms over
  (warned), and lowered 60.001 ms under (warned); the 10 ms file with
  an extra 60.001 ms on frame 0's wall, outside the shown sum's
  frames (warned); with frame 50's wall removed, with frame 50
  missing, and with frame 0 given an interval (none of the three
  judged); `floor --fps 60` on the warned file with and without the
  flag.
  *Breaks when:* any edge or direction is wrong, the sums cover other
  frames, an unjudged case is judged, or plain `floor` warns.
- **INV-143** — `compare` judges `frame/shown_interval` only when
  `--measure` names it. Named, runs whose `shown_clock` differ, or
  name it in some runs and not others, are refused, exit 3, unless
  `--override shown_clock=REASON`; not named, `shown_clock` is not
  compared. `bisect` refuses it, 128.
  *Test:* `tests/test_shown.py::test_compare_shown`, three old and
  three new runs whose shown intervals are 2 ms slower and walls
  equal: exit 0 without `--measure`; exit 1 with it; a new run on
  `glx_oml` among `present_wait` ones, exit 3 named, exit 1 with
  the override, exit 0 without `--measure`; a new run with
  `shown_clock` absent, exit 3 with it; `compare --by-scene` with it,
  exit 1; `bisect --measure frame/shown_interval`, 128.
  *Breaks when:* the default judges it, a named compare mixes sources
  unrefused, an unnamed one refuses them, a mode taking `--measure`
  refuses it, or `bisect` takes it.
- **INV-144** — `floor --measure frame/shown_interval` judges shown
  intervals, each rounded to whole refresh periods, on a timeline of
  them from the first shown frame, as § 4.7 says; `event/not_displayed`
  frames are in no window and no budget, and a cut on one moves to the
  next shown frame; a frame with neither row outside the first shown
  and in flight is inconclusive; a file with no shown row, or without
  `refresh_hz`, is inconclusive; `result.measure` names the measure.
  *Test:* `tests/test_shown.py::test_floor_shown`, `refresh_hz` 60,
  600 frames of 25.000 ms walls whose intervals alternate 16.667 and
  33.333 ms: `floor --fps 40` passes, under the flag it fails, the
  33.333 ms frames in `slow_frames` and `measure`
  `frame/shown_interval`. A second file, walls of 16.667 ms and
  intervals alternating 16.167 and 17.167 ms: `--fps 60` under the
  flag passes. In it, frame 300 `event/not_displayed` with a 500 ms
  wall and `event/cut`, frame 301's interval 516.667 ms: exit 1, frame
  300 in no window and not in `slow_frames`, frame 301 in
  `slow_frames`, and a window starting at frame 301's end. Then frame 200 with neither, exit 2; no shown row, exit
  2, "no shown data"; no `refresh_hz`, exit 2, naming it, and still
  warning `debug_build` on a Debug build; no first shown frame, exit 2;
  frame 200's interval `0.000`, exit 2; frames 590 to 599 with neither,
  in flight, exit 0; `refresh_hz` 3000000, judged, exit 1.
  *Breaks when:* any of those differs, or `--measure frame/fence_wait`
  is not exit 3.
- **INV-145** — By default an application frame's `frame/shown_interval`
  holds those of the generated frames between it and the shown
  application frame before it, by § 4.4; a generated frame never shown
  adds nothing; an application frame never shown passes its generated
  frames' time to the next; a generated frame with neither row leaves
  the next application frame none, and `floor --measure
  frame/shown_interval` names it; a generated first shown frame starts
  the shown timeline.
  *Test:* `tests/test_shown.py::test_generated_shown`, `refresh_hz` 60,
  600 frames of 16.667 ms walls and intervals, the even ones generated,
  frame 0 the first shown: `floor --fps 30` under the flag passes and
  `report` gives 300 intervals of 33.334 ms and no
  `shown_wall_mismatch`; frame 10 generated and not shown passes; frame
  401 an application frame not shown fails, frame 403 alone slow at
  50.000 ms; frame 30 generated with neither row, exit 2, naming frame
  31. Then: frame 0 an application frame not shown and frame 1 a
  generated first shown frame, passes; frame 1 generated with a 36.0 ms
  interval, 240 frames judged after the warm-up; frame 1 generated
  with neither row, exit 2; frame 400 holding both rows passes; frame
  599 generated and 598 missing, exit 2, naming 598; every
  application frame not shown, no "no shown data".
  *Breaks when:* any of those differs.
- **INV-146** — `compare --measure CATEGORY/NAME:min` judges each
  run's smallest value of the measure in each kind, and gives each
  run's median beside it; every mode taking `--measure` takes it, and
  `bisect` takes `--statistic min`; `:min` on a `mem` name is exit 3,
  `--statistic min` on one is 128, and a budget line's `min` is
  refused.
  *Test:* `tests/test_phases.py::test_min_is_the_best_repeat`, three
  old and three new runs of three phases, five repeats each, the best
  not first in every run, the new shadow-mask phase 10% faster: under
  `frame/wall:min` exit 0, its entry `faster` and `suffixed`, with each
  old run's best repeat and its median, the text naming `frame/wall
  min` and `(median 5100.000)`; without the suffix no `min` entry.
  `tests/test_phases.py::test_min_in_every_mode`: `--by-scene`,
  variants and `--baseline` give the shadow-mask min's old centre,
  5001.000, and `alternate` a `min` entry; with good and bad runs whose
  medians are equal and whose best repeats differ by 10%, `bisect
  --statistic min` is bad on the bad runs and good on the good, where
  the median is not bad. `tests/test_phases.py::test_min_refusals`: the three
  refusals.
  *Breaks when:* a run's value is not its smallest, a mode drops the
  suffix, or a refusal goes.
- **INV-147** — When every segment kind has fewer than 100 frames with
  a `frame/wall` in some run, step 3 skips none of them: a noisy
  `frame/wall` makes the compare inconclusive, and the summary says
  every kind is short. Beside a kind of 100 frames, a short kind is
  still skipped.
  *Test:* `tests/test_phases.py::test_every_kind_short_is_judged`,
  three phases of five repeats, the new lighting phase scaled 0.9, 1.1
  and 1.0: exit 2, and 2 under `--by-scene`; with 150 frames of
  `view:1` added to every run, exit 0, lighting `noisy`, and the
  summary naming the skipped kinds.
  *Breaks when:* an all-short compare passes on noise, or a short kind
  beside a long one is judged.
- **INV-148** — Step 3 and `outlier_run` judge `frame/wall`'s min when `frame/wall:min`
  is kept and its median is not; with both kept, the median; a `:min`
  on a pass never makes the compare inconclusive.
  *Test:* `tests/test_phases.py::test_step_3_follows_the_kept_statistic`,
  new runs whose best lighting repeat scatters and whose medians do
  not: `frame/wall:min` exit 2, and `outlier_run` names new-1;
  `frame/wall` with `frame/wall:min` exit 0, the min `noisy`;
  `cpu/bake:min` exit 0, `noisy`.
  *Breaks when:* any of those differs.
- **INV-149** — Where a `:min` entry is judged, a run whose min is
  under half its own median warns `min_far_below_median`, naming the
  run, both values and the kind; under § 4.16 a base run's is given
  once.
  *Test:* `tests/test_phases.py::test_min_far_below_median_warns`, old-1's
  best lighting repeat 5000 ms against a median of 12240 ms: one
  warning, its message whole; none without `:min`; none at exactly
  half, 6120 ms; with two variants, one.
  *Breaks when:* it is missed, given where no min is judged, or given
  once per variant.
- **INV-150** — A `gpu_busiest_other` whose `name` is a non-empty
  string and whose `gpu_ms` is a number above 0 is read; any other
  value warns `busiest_other_shape` under `check` and is read as
  absent, never a breach.
  *Test:* `tests/test_gpu_other.py::test_busiest_other_shape`: a
  well-formed value, and one with an extra key, give no warning; an
  empty name, a name that is not a string, `gpu_ms` 0, negative, true
  or a string, and a value that is not an object each warn once and
  leave `check` at exit 0.
  *Breaks when:* a malformed value is a breach, passes unwarned, or
  reaches `compare`'s sentence (INV-151's test).
- **INV-151** — `compare`'s under-load sentence names
  `gpu_busiest_other` when `gpu_busy_pct.peak` is above its limit
  and the run has one, and only then.
  *Test:* `tests/test_compare_load.py::test_under_load_names_busiest`:
  peak 35 with `{"name": "kwin_wayland", "gpu_ms": 4120}` gives § 4.10's
  sentence whole; both peaks above with it end on the clause;
  `load.peak` alone above its limit with it gives no busiest clause;
  peak 35 with a malformed one, and without one, give the sentence of
  before.
  *Breaks when:* the name is missing, given for a CPU-only load, or
  given for a run not under load.
- **INV-152** — `fled_gpu`'s peak is the highest closed window of the
  device's mean busy percent less the run's own share, clamped to
  0..100. The run's own share is the GPU time of `own_root`'s
  processes at any depth, each client counted once, on the device
  where they have the most GPU time.
  *Test:* `tests/test_gpu_helper.py::test_peak`, a C program against a
  fake `/proc` and `/sys`: busy 60 with own share 25 gives 35. Only
  the rule gives 35: a client open twice counted twice gives 10, the
  engine (a grandchild of `own_root`) as another program's 60, compute
  time left out 40, and the other device's busy file, which sorts
  first, 75. Own share above busy gives 0.
  `test_device_and_highest_window`: the run's clients have more time on
  the device that sorts second, whose busy file is read; of windows
  of 60 and 20, 60 is kept. `test_own_client_closing`: an own client
  closing, or its file number reused by another client, adds nothing,
  so the peak is 60 and not 100; a client with no engine line yet is
  still the run's own. `test_the_first_window_begins_after_the_scans`,
  `test_zero_is_this_process_alone`,
  `test_many_files_of_one_client_leave_room` and
  `test_no_descriptor_left_at_a_close` hold the rest of § 4.6.1.
  *Breaks when:* own work counts as other, a client counts twice, the
  wrong device is read, or a negative peak is kept.
- **INV-153** — `fled_gpu_finish` names the other process whose GPU
  time grew most, sets only the bits it has readings for, and gives
  neither with no device file, no client of the run's, or under
  `FLED_GPU_STUB`.
  `fled_gpu_tick` reads the busy file at most once in 100 ms and only
  says when a window is due; `fled_gpu_close` closes it.
  *Test:* `tests/test_gpu_helper.py::test_busiest_and_no_reading`: the
  run's own process grows most, and of two others the one grown more
  is named; a process new since the start counts its whole time; no
  other growth sets only `FLED_GPU_PEAK`; under 1 s sets only
  `FLED_GPU_BUSIEST`. An output whose bit is clear keeps the driver's
  sentinel. `test_no_reading`: no busy file, no client of the run's
  and the stub each give 0 from start and finish.
  `test_busy_read_at_most_every_100_ms`: a busy file of 100
  from 50 ms to 99 ms after a read is never read.
  `test_only_close_reads_own_time`: ticks say a window is due from
  1 s and close none; a close after them sets the peak.
  `test_whose_growth`: a child of `own_root` started mid-run is named
  as another program; a client handed to a new process counts only its
  growth, under that process. `test_no_descriptor_left_in_a_starting_scan`:
  a client the start could not read is never named.
  *Breaks when:* a field is set with no reading, the busiest is the
  run's own, the busy file is read on every tick, or a tick closes a
  window.
- **INV-154** — `quiet` judges one-second windows of ten readings
  each, by a schedule fixed at the start, a window's percent the mean
  of its readings that succeeded; it passes only when S windows in a
  row are at most `--max-gpu-busy` on every device, and a null window
  is not quiet.
  *Test:* `tests/test_quiet.py::test_windows_and_verdict`: a fake
  device reading 10 throughout passes at the default; one window of
  readings averaging 10.1 fails, naming that device and window count;
  a window whose ten reads all fail fails; ten 100 % readings spread
  across two windows judge each window by its own readings.
  `test_late_reading_keeps_its_place`: a reading 250 ms late is taken
  at once, and the next keeps its time.
  `test_suspended_device_is_idle`: a suspended device is 0 and its
  busy file never read; another's failed reads are none. `test_sentences`: a window above the limit and
  one with no reading are counted apart, 10.25 shows as 10.3, and a
  limit given as 1e1 as 10.
  *Breaks when:* a window judges its highest reading, readings drift
  off the schedule, or a null window passes.
- **INV-155** — With `--wait-s T`, `quiet` stops at the first S quiet
  windows in a row, reading no more, and `waited_s` is the windows
  read before them; it fails only after S + T windows. Without it, it
  reads exactly S windows.
  *Test:* `tests/test_quiet.py::test_wait`: busy for 4 s then idle,
  `--seconds 3 --wait-s 10` passes after 7 windows with `waited_s`
  4; `--wait-s 2` fails after 5 windows; busy every other second never
  passes; three windows with no reading then quiet ones pass after
  waiting 3.
  *Breaks when:* a wait judges any S windows not in a row, reads past
  the pass, or fails before S + T windows.
- **INV-156** — `quiet` names, per device, each process whose GPU time
  there grew between its two scans, by client id and `drm-pdev`,
  whichever process holds the client at the end, a new client counting
  its whole time and a shrunken one 0, highest first; the text names
  them on a device not quiet, or one with a judged window above half
  the limit; the JSON always.
  *Test:* `tests/test_quiet.py::test_processes`: the process grown
  most is first, a client handed to another process counts under it, a
  client new since the start counts its whole time, one on another
  device is not listed, even with an id a listed one has, and a
  shrunken one is left out. `test_named_when`: a pass whose highest
  window is 6 of 10 names the processes; one at 5 does not.
  *Breaks when:* clients are matched by id alone, by file, or the
  text hides a near miss.
- **INV-157** — `quiet` judges each device with a
  `gpu_busy_percent` file under `/sys/bus/pci/devices`, named by
  `drm-pdev`, or the one `--device` names; with none it is exit 3,
  printing nothing on standard output.
  *Test:* `tests/test_quiet.py::test_devices`: two devices are both
  judged and the busy one named; `--device` judges the other alone and
  passes; no device, and a `--device` naming none, are refused.
  `test_no_device_through_the_cli` and `test_refusals_print_nothing`:
  each is exit 3 with nothing on standard output.
  *Breaks when:* a device is picked by card number, or no device
  passes.

- **INV-158** — `explain` measures a frame against its neighbours:
  the frames with a `frame/wall` among the 30 before and the 30 after
  it, in its segment, none holding `event/cut`. With fewer than 10 it
  is not explained, and `too_few_neighbours` counts it whatever
  `--top` or `--frame` asks.
  *Test:* `tests/test_explain.py::test_neighbours_clipped_at_segment_edge`:
  a frame five into its segment has 35 neighbours, and one ten from the
  end of another 19. `test_cut_frames_are_not_neighbours`: two cut
  frames and one with no wall leave 57, and a cut frame is judged.
  `test_too_few_neighbours`: a segment of 10 frames with a wall is
  counted, with `--top 1` and with `--frame`; one of 11 is explained.
  *Breaks when:* neighbours cross a segment, a cut frame is one, or 10
  is too few.
- **INV-159** — A frame is slow when its wall is strictly over 1.5
  times its neighbours' median, the lower middle of an even count;
  `--top` takes the slow frames by excess, a tie to the lower frame,
  and `slow_frames` counts them all.
  *Test:* `tests/test_explain.py::test_one_and_a_half_times_is_not_slow`:
  24.000 ms against 16 is not slow, exit 0; 24.001 is, its excess
  8.001. `test_even_count_median`: five neighbours at 10 ms and five at
  20 give 10. `test_ties_and_top`: of three slow frames, `--top 2`
  gives the largest, then the lower of two equal.
  *Breaks when:* exactly 1.5 times is slow, the median is the upper
  middle or a mean, or a tie goes to the higher frame.
- **INV-160** — `explain` compares a frame's `cpu` and `gpu` rows at
  any depth, remainders, waits and `ext` rows against their medians
  over the neighbours, a neighbour without the row counting 0 and one
  without the category's span left out; it lists an ms row from 0.100
  ms of growth and an `ext` row, apart, from any; a row's parent is the
  nearest earlier row of its category in file order, a depth up;
  remainders and waits are at depth 0 with no parent.
  *Test:* `tests/test_explain.py::test_missing_row_counts_zero`: a
  pass on every fourth frame shows its whole 3 ms, 0.100 ms of growth
  is listed and 0.099 is not. `test_no_gpu_result_is_not_zero`: half
  the neighbours with no `gpu_span` leave the GPU rows unlisted.
  `test_parent_by_file_order`: each row's parent is the one written
  nearest before it, and a depth-1 row before any depth-0 row has none.
  `test_ext_rows_apart`: an `ext` row grown by 0.05 is listed in
  `ext_rows` alone, and a `gpu` row grown by 0.05 is not.
  `test_waits_are_depth_0`: a `frame/fence_wait` written at depth 1
  is at depth 0 with no parent, and the text names it.
  *Breaks when:* a missing row is skipped, a missing GPU result counts
  0, a parent is found by name or first row, `ext` rows meet the ms
  floor, or a wait keeps its written depth.
- **INV-161** — The text names up to five depth-0 rows per frame, each
  with the deepest row under it holding more than half its growth, the
  events on the frame and on the frame before, and how many more rows
  `--json` holds. With no such row, it says no single row shows where
  the excess went.
  *Test:* `tests/test_explain.py::test_of_which_chain`: 6 ms under
  shadows, 5 of it in cascade3 and 2.8 in cull below it, names cascade3;
  a child holding exactly half is not named.
  `test_text_names_five_depth_0_rows`: of seven, five are named and two
  counted. `test_events_on_frame_and_before`: the frame's events, cut
  included, and the frame before's, never the frame after's or across
  a hole. `test_no_depth_0_row_grew`: a slow frame whose rows are flat,
  and one where only a nested row grew, each give the excess no
  single row shows.
  *Breaks when:* the chain steps on half of the child above, a child at
  exactly half is named, the events come from another frame, or the
  text says no row grew where only a nested one did.
- **INV-162** — `--frame K` explains frame K whatever its time; `--top`
  with `--frame`, a `--top` outside 1 to 1000, and a `--frame` naming
  no frame, one with no wall or a generated one are exit 3 with nothing
  on standard output; a file that cannot be read is `report`'s error
  result.
  *Test:* `tests/test_explain.py::test_frame_and_top_refusals`,
  `test_generated_frame_and_unread_file` and
  `test_frame_explains_a_fast_frame`;
  `test_wall_unknown_under_generated_reading`: an application frame
  whose wall § 4.20 drops is refused naming `--all-frames`, and read
  with it.
  *Breaks when:* `--top` given at its default beside `--frame` is
  taken, `--frame` explains only a slow frame, or a dropped wall is
  called one the file does not write.
- **INV-163** — Each `floor` window names the segments of the frames
  ending in it, once each and in the order first met, whether it passes
  or fails; the text's windows table lists a failing window's only.
  *Test:* `tests/test_floor.py::test_windows_name_their_segments`: a
  segment met twice is named once, a frame ending exactly on a window's
  end is named by the next window, and a window no frame ends in has an
  empty list. `test_failing_windows_segments_in_text`: the failing
  windows' rows name their segments, a long list is cut at 100 columns,
  escaped control characters counted, and a line says so; the passing
  windows' segments are not in the table.
  *Breaks when:* a window names the segment of a frame it does not hold,
  sorts or repeats them, or the windows table names a passing window's.

- **INV-164** — On screen under `prefers-color-scheme: dark` the page sets every
  colour of INV-130 again, on a background of relative luminance under
  0.02, and each meets INV-130's contrasts: by default, under the
  switch and under `prefers-contrast: more`. The root's
  `color-scheme` is `only light`, and `only dark` with the dark
  colours.
  *Test:* `tests/test_html.py::test_dark_colours`. How a browser that
  darkens pages draws it was seen by hand in Chrome with
  `WebContentsForceDark`, 2026-12-22; nothing here checks that.
  *Breaks when:* a colour has no dark value, a dark pair falls under its
  contrast, or a scheme loses its `only`.

- **INV-165** — Without `--frame`, `explain` leaves out each slow frame
  known to end before `--warmup-s`, 2 s by default, `slow_in_warmup`
  counts them and the text says so and which frames follow; `--frame` explains one all the same, and
  each is still a neighbour.
  *Test:* `tests/test_explain.py::test_warmup_leaves_out_start_up_frames`:
  frames 0 and 1 of a run are left out, a later one is not, and
  `--warmup-s 0` ranks all three.
  `test_a_frame_ending_as_the_warmup_does_is_ranked`: a frame ending at
  504 ms is ranked with a warm-up of 0.504 s and not with 0.505.
  `test_a_frame_past_a_hole_is_ranked`,
  `test_the_text_says_which_frames_follow` and
  `test_frame_explains_one_in_the_warmup`.
  *Breaks when:* a frame past a hole is said to be in the warm-up, a frame ending exactly at the warm-up's end is left out,
  `--frame` refuses one, or `slow_frames` leaves them out.
- **INV-166** — On a frame whose `frame/fence_wait` or
  `frame/present_wait` grew by 0.100 ms, `gpu_before` names each of the
  `frames_in_flight` frames before it, at most 3 and 2 when not stated,
  whose `frame/gpu_span` grew by 0.100 ms against its own neighbours.
  *Test:* `tests/test_explain.py::test_gpu_work_of_the_frames_before`: two
  of three grown frames are named, nearest first.
  `test_frames_in_flight_says_how_far_back`: 1, 2, 3, 9, 0, -1 and absent.
  `test_when_earlier_gpu_work_is_named`: a wait grown by 0.099 names
  none, a hole ends the walk, and a frame with no `gpu_span` is passed
  over. `test_earlier_gpu_work_against_its_own_segment`: a menu frame as
  slow as its menu is not named, and a generated frame is not counted.
  `test_an_earlier_frame_needs_ten_neighbours`: 9 names none, 10 does.
  *Breaks when:* the earlier frame is set against the slow frame's
  neighbours, or only the nearest is looked at.
- **INV-167** — `outside_ms` is the excess less the growth of
  `frame/cpu_span` and of each wait it records, no growth below 0;
  never more than the wall less those rows, nor below 0;
  `frame/gpu_span` is not taken off. It is null where a row that would
  settle it is missing or unread, and the text names the waits recorded.
  *Test:* `tests/test_explain.py::test_time_outside_cpu_span_and_the_waits`:
  34 ms over with `cpu_span` 10 up and the waits 4 and 3 gives 17, and a
  `gpu_span` 30 up changes nothing; the text names 0.100 ms, not 0.099.
  `test_outside_is_never_more_than_the_frames_own`: neighbours whose
  medians do not add up give 0, not 8. `test_outside_is_unknown` and
  `test_outside_is_unknown_in_an_unfinished_run`: null, § 4.23's cases.
  `test_the_text_names_the_waits_recorded`: none, either and both.
  *Breaks when:* the text says a wait never recorded is ruled out, GPU growth is taken off as well as the wait for it, a
  `cpu_span` that shrank adds time, or a missing one counts 0.
- **INV-168** — A compare's measure gives as `smallest_change` the larger
  of its spread and its floor, null for a `too_few` one. The text says it
  of an `unchanged` or `noisy` `frame/wall` median, unless it is 0 or `--settle` looked
  again, and
  lists the unchanged measures with it and their spread, 20 a unit. The
  text rounds it up.
  *Test:* `tests/test_compare.py::test_smallest_change`: with a floor of
  0.300 deciding, a change of 0.299 is missed and 0.300 called; with a
  spread of 0.800, 0.800 is missed and 0.801 called.
  `test_smallest_change_of_an_unjudged_p99`,
  `test_wall_sentence_gives_the_smallest_change`,
  `test_a_smallest_change_of_zero_is_not_said`,
  `test_smallest_change_is_shown_rounded_up` and
  `test_unchanged_measures_table`.
  *Breaks when:* it is the floor alone, so a `noisy` measure reads as
  finely judged, a `too_few` entry gives one, or a change left uncalled
  prints as large as it.
- **INV-169** — Without `--frame`, `explain` counts every slow frame past
  the warm-up once, whatever `--top`, under the one cause § 4.23 gives
  it, over all and per segment, a wait by the GPU work it may have been
  for too; and
  each event on them beside its count on every judged frame.
  *Test:* `tests/test_explain.py::test_the_cause_of_a_slow_frame`, a case
  per cause, exactly half among them;
  `test_a_cause_grew_enough_to_be_listed`,
  `test_passes_grown_in_step`, `test_the_text_of_passes_in_step`,
  `test_a_pass_run_now_and_then_is_named_over_passes_in_step`,
  `test_common_counts_every_slow_frame`,
  `test_a_wait_is_counted_by_the_gpu_work_before`,
  `test_a_run_not_pipelined_waits_for_its_own_gpu_work`,
  `test_a_gpu_cause_counts_by_itself_and_under_a_wait`,
  `test_slow_frames_all_in_one_of_two_segments`,
  `test_the_text_says_when_nothing_dominates`,
  `test_no_single_row_is_said_past_five_causes`,
  `test_one_slow_frame_has_nothing_in_common` and
  `test_the_closing_text_is_cut_at_five`.
  *Breaks when:* only the `--top` frames are counted, a wait that did not
  grow leaves a `gpu` row blamed, a small GPU growth is named for a long
  wait, another program's load names one pass,
  or the frames nothing explains are left unsaid.
- **INV-170** — `--warmup-s S` on `report`, `compare`, `alternate` and
  `bisect` leaves out the frames `budget` leaves out, of every run, and
  nothing without the flag.
  *Test:* `tests/test_warmup.py::test_compare_leaves_out_the_warmup`: a
  pass slower only in the first 2 s fails the compare at 0 and passes it
  at 2, where the frame ending at 2 s is kept.
  `test_a_slowdown_after_the_warmup_is_found`,
  `test_a_stop_in_the_warmup_is_inconclusive`,
  `test_a_warmup_longer_than_a_run_is_refused`,
  `test_a_run_cut_short_in_the_warmup_says_so`,
  `test_a_pass_only_in_the_warmup_is_not_a_misspelling`,
  `test_a_warmup_out_of_range_is_refused`,
  `test_report_leaves_out_the_warmup`,
  `test_report_says_a_hole_leaves_the_warmup_unsure`,
  `test_the_graph_keeps_the_runs_times`,
  `test_no_graph_past_a_hole_before_the_first_frame_kept`,
  `test_a_cut_after_a_frame_left_out_for_its_wall`,
  `test_a_cut_on_the_first_frame_kept_still_warns`,
  `test_generated_frames_are_counted_over_the_whole_file`,
  `test_by_scene_leaves_out_the_warmup`,
  `test_variants_leave_out_the_warmup`,
  `test_alternate_leaves_out_the_warmup`,
  `test_bisect_leaves_out_the_warmup`,
  `test_bisect_references_leave_out_the_warmup` and
  `test_a_baselines_runs_leave_out_the_warmup`.
  *Breaks when:* one side keeps its warm-up, a frame past a hole is cut
  unsaid, a run with nothing left passes, or a file's own counts shrink.
- **INV-171** — Each `--step` past the lowest is § 4.10's compare with the
  step before it in number order, and its cost per 1 more is the change
  divided by the difference in value.
  *Test:* `tests/test_stepping.py::test_each_step_is_one_compare_with_the_step_before`,
  the steps given out of order; `test_the_figures_of_each_step`;
  `test_a_cost_per_1_keeps_its_figures_however_small`: 2 ms over
  1036800 pixels; `test_a_cheaper_step_costs_less_than_nothing`,
  `test_a_spread_is_the_steps_own`, `test_a_name_at_two_depths` and
  `test_memory_and_a_minimum_are_stepped_too`.
  *Breaks when:* the steps are judged in the order given, a change is
  divided by the value and not the difference, or a small cost rounds to 0.
- **INV-172** — `--varies` never exits 1; it exits 2, with a reason a
  step, when any step's cost is not known.
  *Test:* `tests/test_stepping.py::test_a_dearer_step_is_not_a_failure`,
  `test_a_step_that_cannot_be_judged_is_inconclusive`: a noisy pass, load,
  a run without the measure; `test_one_measure_of_two_that_is_noisy_is_said`,
  `test_a_noisy_short_kind_is_passed_over`,
  `test_a_pass_only_a_short_kind_has_is_not_passed_over`,
  `test_noise_where_every_kind_is_short`,
  `test_a_measure_one_run_lacks_is_said_beside_one_judged`,
  `test_a_measure_one_step_has_is_no_misspelling`,
  `test_a_99th_percentile_of_too_few_frames`,
  `test_runs_with_no_wall_and_no_measure_named` and
  `test_a_pass_the_first_step_lacks`.
  *Breaks when:* a slower step fails, a noisy pass goes unsaid beside a
  measure that moved, a pass only a loading screen has is passed over, or
  a missing pass counts as 0.
- **INV-173** — A `--varies` name the headers hold is checked in every
  run as a number; one they do not hold is said to be unchecked; any other
  blocking field that differs still refuses.
  *Test:* `tests/test_stepping.py::test_a_header_field_is_checked_as_a_number`,
  `test_a_header_that_disagrees_is_refused`,
  `test_a_long_header_value_can_be_named`,
  `test_a_header_that_does_not_know_the_setting_is_refused`,
  `test_a_label_is_said_to_be_unchecked`,
  `test_other_fields_that_differ_need_an_override`,
  `test_an_override_used_by_one_step_is_not_unused` and
  `test_nothing_is_worked_out_across_a_refused_step`.
  *Breaks when:* a run of another scale is taken at the typed value, or a
  change is given between runs that were refused.
- **INV-174** — `vsync_on` is given where `frame/wall` is judged, and
  each warning once, though a middle step is in two compares.
  *Test:* `tests/test_stepping.py::test_vsync_is_warned_of_where_the_wall_is_judged`,
  `test_a_warning_about_a_shared_step_is_given_once` and
  `test_steps_taken_as_blocks_are_named`.
  *Breaks when:* a held frame time reads as a free setting, unsaid.
- **INV-175** — Each § 4.25 setup error is exit 3 before anything is read
  or run; `alternate` runs the steps forwards in odd rounds and backwards
  in even ones.
  *Test:* `tests/test_stepping.py::test_setup_errors`,
  `test_alternate_runs_the_steps_forwards_then_backwards` and
  `test_alternate_names_the_step_whose_command_has_no_place_for_a_file`.
  *Breaks when:* drift lands on the last step, or runs start before a
  mistake in the command is found.
- **INV-176** — An inconclusive compare never says that more runs would
  settle § 4.10's own verdict.
  *Test:* `tests/test_settle.py::test_more_runs_are_never_advised_without_settle`.
  *Breaks when:* a reader adds runs, and the range only widens.
- **INV-177** — `--settle` looks again at each `noisy` measure and at no
  other, by § 4.26's table: exact counts, the confidence shared.
  *Test:* `tests/test_settle.py::test_the_second_look_judges_a_noisy_measure`:
  one run of ten apart from the rest.
  `test_a_change_under_the_floor_is_never_called`,
  `test_only_a_noisy_measure_is_looked_at_again`,
  `test_memory_is_larger_or_smaller`,
  `test_the_confidence_is_shared_over_the_noisy_measures`,
  `test_the_edges_of_the_table`,
  `test_runs_in_two_groups_are_never_settled`,
  `test_the_counts_are_exact` and
  `test_the_ends_dropped_are_the_published_ones`:
  every order listed out, and the printed table.
  *Breaks when:* a change under the floor is called, five runs decide two
  measures, or a verdict the first look reached moves.
- **INV-178** — A measure still `noisy` says how many runs would settle
  it, that there are too few for a range, or that no practical number
  would; one settled is worded by its range. Neither is given the first
  look's smallest change. A run `outlier_run` names in the reason's own
  segment kind is said before what would settle it.
  *Test:* `tests/test_settle.py::test_a_slowdown_the_second_look_finds_is_worded_by_it`,
  `test_a_measure_still_noisy_says_what_would_settle_it`,
  `test_a_run_that_stands_apart_comes_before_the_runs_needed`,
  `test_a_run_that_stands_apart_is_said_of_its_own_kind`,
  `test_a_failing_steps_noise_names_the_run_that_stands_apart`,
  `test_the_runs_needed`,
  `test_the_runs_needed_count_from_the_larger_set`,
  `test_too_few_runs_for_several_measures_says_name_fewer`,
  `test_what_the_first_look_says_is_not_said_of_the_second`,
  `test_the_table_says_what_a_noisy_measure_needs` and
  `test_the_text_tables_the_second_look`.
  *Breaks when:* a change within the spread is said to be beyond it.
- **INV-179** — `--settle` reaches scenes, variants and steps; one
  sentence says what it assumes; over 100 runs a set is refused.
  *Test:* `tests/test_settle.py::test_the_opening_says_what_settle_does`,
  `test_scenes_and_variants_are_looked_at_again`,
  `test_a_steps_noise_is_settled_or_says_what_would`,
  `test_a_set_past_the_most_runs_is_refused`,
  `test_a_baseline_past_the_most_runs_is_refused_before_any_run` and
  `test_the_help_reads_as_written`.
  *Breaks when:* a mode takes the flag and ignores it.
- **INV-180** — Every command that compares runs refuses when a key any
  run's `must_match` names differs between two of them, giving the
  values; `--override extra.KEY=REASON` lets it through, and warns where
  it let nothing through.
  *Test:* `tests/test_must_match.py::test_a_named_key_that_differs_refuses`:
  named by both sides, by the new alone and by the old alone.
  `test_runs_that_agree_or_name_nothing_are_compared`,
  `test_the_keys_any_run_names_are_all_checked`,
  `test_a_key_only_the_last_step_or_variant_names_is_checked_in_all`,
  `test_a_named_value_that_cannot_be_compared_says_so`,
  `test_an_override_that_let_nothing_through_is_unused` and
  `test_every_command_that_compares_refuses`.
  *Breaks when:* a file from before the field slips past it, or `1` is
  held to differ from `1.0`.
- **INV-181** — A `must_match` of another shape warns
  `must_match_shape`, never a breach, and its good names still count.
  *Test:* `tests/test_must_match.py::test_a_must_match_of_another_shape_warns`
  and `test_the_good_names_beside_a_bad_one_are_still_checked`.
  *Breaks when:* a file an earlier release read is refused.
- **INV-182** — `floor` gives the share of the judged time spent in
  frames over the budget, and no verdict turns on it.
  *Test:* `tests/test_floor.py::test_time_over_budget`: 2 frames of 28, and 640 of
  1056 ms. `test_time_over_budget_at_its_edges`.
  *Breaks when:* frames are counted, not weighed by their time.
- **INV-183** — `--pair-by`'s range drops from each end exactly as many pairs
  as chance could put there: 0 of 8 may go the other way, 3 of 20 and 22 of
  68, and 7 pairs give no range.
  *Test:* `tests/test_pairing.py::test_the_range_drops_what_chance_could_put_there`,
  and `test_a_false_call_is_as_rare_as_said`.
  *Breaks when:* one pair more is dropped, so a false change comes more than 1
  time in 100.
- **INV-184** — Each measure is judged by its range and both floors, the
  percent being the middle of each pair's own; an equal pair goes neither
  way; and the text gives what the verdict rests on, naming no one scene as
  slower.
  *Test:* `tests/test_pairing.py::test_the_verdict`,
  `test_a_change_must_reach_both_floors`,
  `test_the_percent_is_the_middle_of_each_scenes_own`,
  `test_an_equal_pair_goes_neither_way`,
  `test_a_gpu_change_is_no_finer_than_the_clock`,
  `test_percents_with_no_end_both_ways`,
  `test_a_change_too_small_to_count_is_not_called_disagreement`,
  `test_a_change_just_under_the_floor_is_shown_as_under_it`,
  `test_memory_is_larger_not_slower`,
  `test_a_pass_that_was_free_has_no_percent`,
  and `test_the_text_lists_what_moved_most`.
  *Breaks when:* the percent is the middle change over a middle frame time, or
  equal pairs are dropped.
- **INV-185** — `scene` pairs by the header's scene in any order given, and
  refuses a second run of one; `order` pairs as given, and refuses sides of
  unlike length.
  *Test:* `tests/test_pairing.py::test_scenes_pair_by_name_in_any_order`,
  `test_a_scene_run_twice_on_a_side_is_refused`,
  and `test_order_pairs_the_runs_as_given`.
  *Breaks when:* one of two runs is quietly taken, or the longer side cut.
- **INV-186** — A pair left out, for any reason, makes the command
  `inconclusive` even where a measure is `slower`, with the figures given and
  marked; with every pair left out it is exit 3.
  *Test:* `tests/test_pairing.py::test_a_pair_left_out_makes_it_inconclusive`,
  `test_a_file_of_no_scene_makes_it_inconclusive`,
  `test_a_file_that_changes_scene_is_left_out`,
  `test_a_key_one_pair_names_is_held_to_in_all`,
  `test_a_key_that_cannot_be_compared_leaves_its_pair_out`,
  `test_an_override_lets_a_pair_in`,
  and `test_no_pair_compared_is_an_error`.
  *Breaks when:* a scene whose new run crashed is missing from a pass.
- **INV-187** — The measures enough pairs hold share the 99%; a segment kind
  too few hold is passed over only beside one judged, and never where
  enough hold it in one run only; and a name no run has is exit 3.
  *Test:* `tests/test_pairing.py::test_a_name_no_run_has_is_an_error`,
  `test_measures_share_the_99_percent`,
  `test_a_kind_few_scenes_have_is_passed_over`,
  `test_a_kind_one_build_renamed_is_not_passed`,
  `test_a_kind_mostly_in_one_run_is_not_passed`,
  and `test_a_pass_only_one_run_has_is_counted`.
  *Breaks when:* one scene's extra segment kind raises the pairs every other
  measure needs.
- **INV-188** — `same_side_first` warns when one build started first in every
  pair, `not_interleaved` when one ran wholly first, and a pair's own
  warnings open with its name.
  *Test:* `tests/test_pairing.py::test_the_order_of_the_runs_warns`,
  `test_a_min_far_below_the_median_warns`,
  and `test_warnings_name_their_scene_and_builds_are_checked_over_all`.
  *Breaks when:* the builds take turns, always in one order, and nothing is said.
- **INV-189** — `report` counts as hitches the frames over K times their
  neighbours' median and at least M ms more, per segment kind, says apart
  those with too few neighbours, names the worst, and by default agrees with
  `explain`.
  *Test:* `tests/test_hitches.py::test_a_hitch_is_counted_with_the_worst_named`,
  `test_the_worst_has_the_most_extra_time`,
  `test_the_limits_are_set_for_one_call`,
  `test_kinds_are_never_added_together`,
  `test_a_frame_with_too_few_around_it_is_said_apart`,
  `test_a_cut_frame_is_no_neighbour`,
  `test_a_warmup_is_out_of_the_count`,
  `test_report_and_explain_name_the_same_frames`
  and `test_a_limit_that_means_nothing_is_refused`.
  *Breaks when:* a frame nothing could be said of counts as smooth.

## 6. Failure modes

- **A run with no frames**, a header and a close line alone, is judged
  as nothing, as each command's rules for a short run say, and never
  ends in a traceback (ExperiRays). So `floor`, `budget` and `survey`
  are inconclusive, exit 2, never a pass: a log that recorded nothing
  never holds a frame rate or a budget (Vestige). `report` reports it,
  exit 0.
- **A malformed row.** `check` lists it with its line. `report` and
  `floor` stop with exit 3 naming the line; they never skip it, since a
  skipped row hides a frame.
- **Two rows for the same frame, category and name.** A breach; the
  analyser cannot tell which is real.
- **A frame other than the last with no `frame/wall`, or a hole in the
  frame numbers.** The timeline cannot be built past it: `floor` is
  inconclusive unless frames fail the budget (§ 4.7); `report` warns,
  and leaves a frame with no wall out of its wall figures.
- **A header field of the wrong type.** A `check` breach; other
  commands exit 3.
- **A writer whose engine never calls `fled_consume`.** The buffer
  fills and rows are dropped and counted (INV-15). Never silent.
- **An engine killed before `fled_close`.** No close line; INV-7.

## 7. Tests

The analyser's tests live in `tests/`, run by pytest, with fixtures in
`tests/fixtures/`; the writer's in `tests/writer/`, run by the gate
script. Each test is first seen failing against an analyser or writer
without the rule, then passing — per `testing.md`. Who builds each:

- FLED-0002: INV-1, INV-2, INV-3, INV-4, INV-6, INV-21.
- FLED-0003: INV-5, INV-10, INV-11, INV-12, INV-13.
- FLED-0004: INV-7, INV-8, INV-9, INV-18.
- FLED-0005: INV-23, INV-24, INV-25, INV-26, INV-27.
- FLED-0006: INV-14, INV-15, INV-16, INV-17, INV-19, INV-20, INV-22,
  INV-28, INV-29.
- FLED-0008: INV-30 to INV-38.
- FLED-0009: INV-39 to INV-53.
- FLED-0010: INV-54 to INV-63.
- FLED-0022: INV-64.
- FLED-0018: INV-65 to INV-67.
- FLED-0011: INV-68.
- FLED-0020: INV-46 as amended.
- FLED-0012: INV-69 to INV-72.
- FLED-0013: INV-73 to INV-77.
- FLED-0029: INV-78 to INV-81.
- FLED-0030: INV-82 to INV-84.
- FLED-0031: INV-85 and INV-86.
- FLED-0032: INV-87 and INV-88.
- FLED-0034: INV-89 to INV-94.
- FLED-0063: INV-95.
- FLED-0067: INV-96.
- FLED-0068: INV-97.
- FLED-0035: INV-98 to INV-101.
- FLED-0070: INV-102.
- FLED-0016: INV-103.
- FLED-0055: INV-104 to INV-107.
- FLED-0025: INV-108.
- FLED-0053: INV-109.
- FLED-0071 and FLED-0073: INV-110.
- FLED-0036: INV-111 to INV-115.
- FLED-0037: INV-116 to INV-118.
- FLED-0075: INV-119 to INV-121.
- FLED-0076: INV-122 to INV-124.
- FLED-0077: INV-125.
- FLED-0039: INV-126 to INV-130.
- FLED-0080 and FLED-0081: INV-131.
- FLED-0072: INV-132.
- FLED-0086: INV-133.
- FLED-0088: INV-134.
- FLED-0092: INV-135.
- FLED-0108: INV-136.
- FLED-0128: INV-137.
- FLED-0056: INV-138 and INV-139.
- FLED-0132: INV-140 to INV-145, and INV-139 as amended.
- FLED-0137: INV-146 to INV-149.
- FLED-0133: INV-150 to INV-153.
- FLED-0135: INV-154 to INV-157.
- FLED-0134: INV-158 to INV-162.
- FLED-0136: INV-163.
- FLED-0145: INV-164.
- FLED-0149: INV-168.
- FLED-0148: INV-169.
- FLED-0153: INV-170.
- FLED-0158: INV-171 to INV-175.
- FLED-0054: INV-176 to INV-179.
- FLED-0131: INV-180 and INV-181.
- FLED-0057: INV-182.
- FLED-0161: INV-183 to INV-188.
- FLED-0058: INV-189.

MSVC is not tested here. Vestige and UT Ants compile the header with
it on each release they pin.

## 8. Alternatives considered (and rejected)

- **One JSON object per run.** UT Ants' format today. Rejected: a
  survey of about a million rows would be one huge object, and a
  crashed run would leave a truncated, unreadable file.
- **A binary format.** Rejected: not readable by a person or a plain
  CSV tool, and a writer from the spec alone (S7) gets harder.
- **Integer microseconds instead of three-decimal milliseconds.**
  Equal precision; rejected because every engine and every existing
  tool here already speaks milliseconds.
- **Separate columns for events and tics.** Rejected: most frames would
  carry empty cells, and each new event would change the column line.
- **The writer owning a `FILE *`.** Rejected: file I/O in the frame
  loop is what DOOM Ants and Vestige ruled out, and the engine already
  owns its files.
- **A TOML or JSON budget file.** Rejected: TOML needs Python 3.11's
  `tomllib`, above the 3.10 floor; JSON has no comments, and a budget
  without its reason beside it gets loosened. CSV is the run file's
  own form.
- **Fields left out, or null, for what an imported run does not
  know** (DOOM Ants). Rejected: every reader of every required field
  would need a case for it. A stand-in listed in `unknown` keeps the
  format, and § 4.18.1 makes every reader treat it as unknown (Vestige,
  UT Ants). The cost, accepted: an analyser older than § 4.18.1 reads
  the stand-ins as real, warning only `unknown_field` on `unknown`,
  where a left-out field would have been refused loudly (DOOM Ants).
- **`extra.unknown`** in place of `unknown`. Rejected: `extra` is the
  engine's own, and the analyser reads nothing in it.
- **Every command reading a capture directly.** Rejected: a second
  reader in every command (all three engines).
- **Kit files matched byte for byte.** Rejected: header key order and
  spacing are the writer's, and § 4.1 leaves row order free.
- **Budgets as a flag on `report` or `floor`.** Rejected: `report`
  has no failing exit, and `floor` judges frames against a frame rate. A
  budget breach needs its own exit 1.

## 9. Out of scope

- `survey`'s per-run `floor` window verdict, and its `ext.<engine>`
  per-effect table: not yet queued (the three engines, 2026-11-04).
- Warnings on a single run's timing finer than `gpu_tick_ns`;
  `compare` only raises its floor to it (§ 4.10). Not yet queued.
- A page for any command but `report`: not yet queued. Drawing
  `frame/gpu_span` over `frame/wall` is FLED-0079, an idea.
- `alternate`'s prepare command (none of the three engines needs
  one), a time limit per run (UT Ants: low priority), and
  `--by-scene`: not yet queued.
- Variants with `--by-scene`, each variant judged per scene: not yet
  queued (§ 4.16 refuses the pair).
- A `peak` in `report`'s or `floor`'s warnings: not yet queued. Only
  a compare acts on it (FLED-0030).
- PresentMon 1 captures, and PresentMon's other columns as rows,
  such as `MsGPUTime` or the latencies: not yet queued (§ 4.18).
- Other capture tools' files: not yet queued.

## 10. What checks this

| Rule | What catches a breach |
|------|----------------------|
| INV-1 | `tests/test_check.py::test_missing_header` |
| INV-2 | `tests/test_check.py::test_schema_versions` |
| INV-3 | `tests/test_ledger.py::test_crlf_equals_lf` |
| INV-4 | `tests/test_ledger.py::test_late_gpu_rows` |
| INV-5 | `tests/test_report.py::test_missing_gpu_span` |
| INV-6 | `tests/test_check.py::test_value_format` |
| INV-7 | `tests/test_floor.py::test_unfinished_and_dropped`, `tests/test_floor.py::test_frame_failure_stands_under_drops` |
| INV-8 | `tests/test_floor.py::test_window_rate`, `tests/test_floor.py::test_steady_frame_time_passes`, `tests/test_floor.py::test_vsync_rates_pass` |
| INV-9 | `tests/test_floor.py::test_single_frame_budget` |
| INV-10 | `tests/test_report.py::test_bound_by_not_pipelined`, `tests/test_report.py::test_equal_spans_are_cpu_bound` |
| INV-11 | `tests/test_report.py::test_remainder` |
| INV-12 | `tests/test_report.py::test_static_exact` |
| INV-13 | `tests/test_render.py::test_text_matches_json` |
| INV-14 | `tests/writer/test_compile.sh` |
| INV-15 | `tests/writer/test_writer.c::test_drops` |
| INV-16 | `tests/writer/test_writer.c::test_output_conforms` |
| INV-17 | `tests/writer/test_writer.c::test_name_limit` |
| INV-18 | `tests/test_floor.py::test_cuts_and_partial_windows`, `tests/test_floor.py::test_cut_frame_is_left_out_of_windows`, `tests/test_floor.py::test_long_cut_frame_overlaps_no_window`, `tests/test_floor.py::test_cut_on_a_window_boundary` |
| INV-19 | `tests/writer/test_writer.c::test_rounding` |
| INV-20 | `tests/writer/test_writer.c::test_bad_values` |
| INV-21 | `tests/test_check.py::test_negative_and_last_wall` |
| INV-22 | `tests/writer/test_writer.c::test_consume_reuses` |
| INV-23 | `tests/test_trust.py::test_header_warnings` |
| INV-24 | `tests/test_trust.py::test_too_few_frames` |
| INV-25 | `tests/test_trust.py::test_settling` |
| INV-26 | `tests/test_trust.py::test_cut_in_stretch` |
| INV-27 | `tests/test_trust.py::test_absent_fields_and_check` |
| INV-28 | `tests/writer/test_writer.c::test_failed_open` |
| INV-29 | `tests/writer/test_writer.c::test_escape_opens`, `tests/writer/test_writer.c::test_escape_mends_utf8` |
| INV-30 | `tests/test_compare.py::test_same_build_and_known_slowdown`, `tests/test_compare.py::test_largest_slower_measure_is_named` |
| INV-31 | `tests/test_compare.py::test_pass_judged_by_own_spread`, `tests/test_compare.py::test_spread_is_the_wider_set`, `tests/test_compare.py::test_short_kind_missing_from_the_first_run`, `tests/test_compare.py::test_a_kind_of_100_frames_is_judged` |
| INV-32 | `tests/test_compare.py::test_floor`, `tests/test_compare.py::test_verdict_edges`, `tests/test_compare.py::test_zero_floor`, `tests/test_compare.py::test_the_default_floor_on_a_small_pass` |
| INV-33 | `tests/test_compare.py::test_refusal_and_override`, `tests/test_compare.py::test_header_matching`, `tests/test_compare.py::test_equal_numbers_match`, `tests/test_compare.py::test_overrides_stay_first` |
| INV-34 | `tests/test_compare.py::test_incomplete_run` |
| INV-35 | `tests/test_compare.py::test_interleaving`, `tests/test_compare.py::test_set_warnings` |
| INV-36 | `tests/test_compare.py::test_runs_and_unmatched` |
| INV-37 | `tests/test_compare.py::test_static_diff` |
| INV-38 | `tests/test_compare.py::test_even_sets_and_rounding` |
| INV-39 | `tests/test_bisect.py::test_threshold_edges`, `tests/test_bisect.py::test_tested_centre`, `tests/test_bisect.py::test_exact_comparison`, `tests/test_bisect.py::test_equal_sentence`, `tests/test_bisect.py::test_five_place_midpoint` |
| INV-40 | `tests/test_bisect.py::test_reference_midpoint`, `tests/test_bisect.py::test_references_separate`, `tests/test_bisect.py::test_good_range_counts`, `tests/test_bisect.py::test_inverted_and_equal_references` |
| INV-41 | `tests/test_bisect.py::test_skip`, `tests/test_bisect.py::test_skip_names_the_kinds`, `tests/test_bisect.py::test_skip_any_tested_run`, `tests/test_bisect.py::test_skip_broken_headers` |
| INV-42 | `tests/test_bisect.py::test_stop_codes`, `tests/test_bisect.py::test_stop_before_the_command`, `tests/test_bisect.py::test_stop_on_an_internal_error`, `tests/test_bisect.py::test_reference_refusal`, `tests/test_bisect.py::test_broken_references` |
| INV-43 | `tests/test_bisect.py::test_dry_run` |
| INV-44 | `tests/test_bisect.py::test_mem_measure` |
| INV-45 | `tests/test_bisect.py::test_warning_keeps_code` |
| INV-46 | `tests/test_bisect.py::test_depth`, `tests/test_bisect.py::test_one_depth_across_runs` |
| INV-47 | `tests/test_bisect.py::test_references_straddle` |
| INV-48 | `tests/test_bisect.py::test_frames_chosen` |
| INV-49 | `tests/test_bisect.py::test_runs_must_match` |
| INV-50 | `tests/test_bisect.py::test_reference_floor` |
| INV-51 | `tests/test_bisect.py::test_tested_straddle` |
| INV-52 | `tests/test_cli.py::test_failed_write_closed_pipe`, `tests/test_cli.py::test_failed_write_dev_full`, `tests/test_cli.py::test_a_dead_standard_error_keeps_the_exit_code`, `tests/test_cli.py::test_a_dead_standard_error_after_a_failed_write`, `tests/test_cli.py::test_a_failed_write_is_said_when_standard_output_cannot_be_pointed_away`, `tests/test_cli.py::test_a_closed_standard_error`, `tests/test_cli.py::test_no_standard_error_is_not_standard_output`, `tests/test_cli.py::test_no_null_device_keeps_the_exit_code`, `tests/test_cli.py::test_a_descriptor_that_cannot_be_replaced_keeps_the_exit_code`, `tests/test_cli.py::test_no_descriptor_is_left_open`, `tests/test_cli.py::test_a_descriptor_the_null_device_took_is_kept`, `tests/test_cli.py::test_standard_error_on_a_full_disk`, `tests/test_cli.py::test_standard_error_on_a_closed_pipe`, `tests/test_alternate.py::test_a_dead_standard_error_leaves_the_runs_going`, `tests/test_alternate.py::test_standard_error_on_a_full_disk_during_alternate` |
| INV-53 | `tests/test_bisect.py::test_file_lists` |
| INV-54 | `tests/test_budget.py::test_value_is_reports` |
| INV-55 | `tests/test_budget.py::test_every_breach_named` |
| INV-56 | `tests/test_budget.py::test_each_kind_apart` |
| INV-57 | `tests/test_budget.py::test_unmatched` |
| INV-58 | `tests/test_budget.py::test_dropped_and_unfinished` |
| INV-59 | `tests/test_budget.py::test_bad_budget_files` |
| INV-60 | `tests/test_budget.py::test_few_frames_warns` |
| INV-61 | `tests/test_budget.py::test_match` |
| INV-62 | `tests/test_budget.py::test_named_kind_replaces_star` |
| INV-63 | `tests/test_budget.py::test_warmup` |
| INV-64 | `tests/test_check.py::test_twenty_digits_are_read`, `test_too_many_digits_is_a_breach`, `test_too_many_digits_stops_a_report`, `test_a_long_field_is_quoted_short` |
| INV-65 | `tests/test_compare_mem.py::test_mem_judged`, `test_mem_each_depth_apart` |
| INV-66 | `tests/test_compare_mem.py::test_mem_floor` |
| INV-67 | `tests/test_compare_mem.py::test_mem_sentences`, `test_mem_unmatched_and_unjudged` |
| INV-68 | `tests/test_pacing.py::test_pacing_figure`, `test_pacing_pairs` |
| INV-69 | `tests/test_survey.py::test_flag_is_floors` |
| INV-70 | `tests/test_survey.py::test_rank`, `tests/test_survey.py::test_the_rank_is_the_99th_percentiles`, `tests/test_survey.py::test_a_kind_of_100_judged_frames_ranks` |
| INV-71 | `tests/test_survey.py::test_unjudged_files` |
| INV-72 | `tests/test_survey.py::test_flag_names_its_frame` |
| INV-73 | `tests/test_compare_scenes.py::test_scene_is_one_compare`, `tests/test_compare_scenes.py::test_a_load_limit_given_reaches_each_scene` |
| INV-74 | `tests/test_compare_scenes.py::test_unjudged_scenes` |
| INV-75 | `tests/test_compare_scenes.py::test_nothing_judged` |
| INV-76 | `tests/test_compare_scenes.py::test_rank_and_segment` |
| INV-77 | `tests/test_compare_scenes.py::test_judged_count` |
| INV-78 | `tests/test_alternate.py::test_alternates_and_compares`, `tests/test_alternate.py::test_text_is_compares` |
| INV-79 | `tests/test_alternate.py::test_setup_errors_run_nothing` |
| INV-80 | `tests/test_alternate.py::test_failed_run_stops`, `tests/test_alternate.py::test_stopped_text_is_its_sentences`, `tests/test_alternate.py::test_killed_command_names_its_signal`, `tests/test_alternate.py::test_left_processes_fail_the_run`, `tests/test_alternate.py::test_brief_leftover_is_waited_for`, `tests/test_alternate.py::test_stop_while_starting`, `tests/test_alternate.py::test_a_stop_as_the_last_run_exits_fails_it`, `tests/test_alternate.py::test_an_ignored_hangup_stays_ignored`, `tests/test_alternate.py::test_interrupted_run_stops`, `tests/test_alternate.py::test_a_group_that_refuses_a_signal_is_waited_for`, `tests/test_alternate.py::test_a_group_that_always_refuses_is_reported`, `tests/test_alternate.py::test_macos_refuses_a_signal_to_an_ended_group`, `tests/test_alternate.py::test_no_standard_error_leaves_the_runs_going`, `tests/test_alternate.py::test_a_group_of_zombies_has_ended`, `tests/test_alternate.py::test_a_folder_at_the_runs_path_is_no_run_file`, `tests/test_alternate.py::test_a_failed_warmup_stops_the_rest`, `tests/test_alternate.py::test_a_folder_at_the_runs_path_is_left_alone` |
| INV-81 | `tests/test_alternate.py::test_engine_output_to_stderr` |
| INV-82 | `tests/test_compare_load.py::test_peak_is_a_number` |
| INV-83 | `tests/test_compare_load.py::test_under_load_inconclusive`, `tests/test_compare_load.py::test_load_limit_bounds` |
| INV-84 | `tests/test_compare_load.py::test_side_differs_warnings` |
| INV-85 | `tests/test_compare_measure.py::test_measure_keeps_named`, `tests/test_compare_measure.py::test_measure_refused`, `tests/test_compare_measure.py::test_absent_refusal_keeps_runs`, `tests/test_compare_measure.py::test_absent_text`, `tests/test_compare_measure.py::test_by_scene_leaves_out_scenes_without_named`, `tests/test_compare_measure.py::test_by_scene_absent_json_and_unread`, `tests/test_compare_measure.py::test_short_kind_sentence_needs_frame_wall`, `tests/test_compare_measure.py::test_by_scene_a_named_measure_gone_from_one_side_is_inconclusive` |
| INV-86 | `tests/test_compare_measure.py::test_per_run_table` |
| INV-87 | `tests/test_markdown.py::test_markdown_matches_text`, `tests/test_markdown.py::test_tables_line_up`, `tests/test_markdown.py::test_no_width_limit`, `tests/test_markdown.py::test_row_limits_stay` |
| INV-88 | `tests/test_markdown.py::test_engine_text_is_escaped`, `tests/test_markdown.py::test_line_starts_are_escaped`, `tests/test_markdown.py::test_line_starts_are_escaped_with_no_file`, `tests/test_markdown.py::test_markdown_and_json_refused` |
| INV-89 | `tests/test_compare_variants.py::test_variant_is_one_compare`, `tests/test_compare_variants.py::test_a_load_limit_given_reaches_each_variant` |
| INV-90 | `tests/test_compare_variants.py::test_setup_errors` |
| INV-91 | `tests/test_compare_variants.py::test_refused_variant`, `tests/test_compare_variants.py::test_named_measure_only_a_refused_variant_has`, `tests/test_compare_variants.py::test_compare_bad_variant_file`, `tests/test_compare_variants.py::test_inconclusive_variant`, `tests/test_compare_variants.py::test_every_variant_lacks_the_named_measure`, `tests/test_compare_variants.py::test_a_variant_with_a_named_measure_in_some_runs_is_judged` |
| INV-92 | `tests/test_compare_variants.py::test_rank`, `tests/test_compare_variants.py::test_rank_measure_is_the_top_level_pass`, `tests/test_compare_variants.py::test_rank_measure_kind_is_chosen_at_that_depth`, `tests/test_compare_variants.py::test_rank_ties_go_by_name`, `tests/test_compare_variants.py::test_rank_measure_in_some_base_runs` |
| INV-93 | `tests/test_compare_variants.py::test_judged_count`, `tests/test_compare_variants.py::test_set_warnings_name_the_sides`, `tests/test_compare_variants.py::test_override_unused_is_said_once`, `tests/test_compare_variants.py::test_run_under_load_is_named`, `tests/test_compare_variants.py::test_left_out_variant_keeps_its_warnings` |
| INV-94 | `tests/test_compare_variants.py::test_alternate_variants`, `tests/test_compare_variants.py::test_alternate_variants_warm_up_in_order`, `tests/test_compare_variants.py::test_alternate_variants_setup_errors`, `tests/test_compare_variants.py::test_alternate_variants_bad_file` |
| INV-95 | `tests/test_alternate.py::test_windows_stop_ends_the_tree`, on Windows only; `tests/test_alternate.py::test_windows_stop_is_never_a_kill`, `tests/test_alternate.py::test_windows_kill_is_no_stop_signal`, `tests/test_alternate.py::test_a_windows_kill_that_failed_is_said` |
| INV-96 | `tests/test_release.py::test_header_names_the_release` |
| INV-97 | `tests/test_check.py::test_header_may_be_padded` |
| INV-98 | `tests/test_baseline.py::test_baseline_is_the_old_runs`, `tests/test_baseline.py::test_by_scene_and_variants`, `tests/test_baseline.py::test_a_linked_baseline_files_runs_start_at_the_links_folder` |
| INV-99 | `tests/test_baseline.py::test_bad_baseline_files`, `tests/test_baseline.py::test_flag_setup_errors`, `tests/test_baseline.py::test_smallest_set_is_compares` |
| INV-100 | `tests/test_baseline.py::test_baseline_warnings` |
| INV-101 | `tests/test_baseline.py::test_alternate_baseline`, `tests/test_baseline.py::test_alternate_baseline_variants`, `tests/test_baseline.py::test_alternate_bad_baseline_runs_nothing` |
| INV-102 | `tests/test_check.py::test_started_utc_is_a_real_time`, `tests/test_check.py::test_real_started_utc_is_read` |
| INV-103 | `tests/test_trust.py::test_sanitizer_build`, `tests/test_check.py::test_header_breaches` |
| INV-104 | `tests/test_machine_state.py::test_field_shapes`, `tests/test_check.py::test_header_breaches` |
| INV-105 | `tests/test_machine_state.py::test_battery_and_throttled_runs` |
| INV-106 | `tests/test_machine_state.py::test_side_values_differ`, `tests/test_machine_state.py::test_side_values_are_shown_short`, `tests/test_machine_state.py::test_side_values_are_compared_whole` |
| INV-107 | `tests/test_machine_state.py::test_cpu_clock_differs`, `tests/test_machine_state.py::test_temperature_differs` |
| INV-108 | `tests/test_survey.py::test_table_names_a_shared_directory_once` |
| INV-109 | `tests/test_compare.py::test_outlier_run`, `tests/test_compare_variants.py::test_base_outlier_is_named_once` |
| INV-110 | `tests/test_plain_text.py::test_header_text_cannot_forge_or_flood_a_line`, `tests/test_plain_text.py::test_path_text_cannot_forge_a_line` (not on Windows, which cannot name its files), `tests/test_plain_text.py::test_path_text_is_escaped_with_no_file`, `tests/test_plain_text.py::test_a_windows_path_keeps_its_backslashes_single`, `tests/test_plain_text.py::test_each_kind_of_unprinted_character_is_shown`, `tests/test_plain_text.py::test_joining_characters_print_as_written`, `tests/test_plain_text.py::test_no_header_string_forges_or_floods`, `tests/test_plain_text.py::test_baseline_warnings_quote_header_strings`, `tests/test_plain_text.py::test_a_baseline_file_cannot_forge_or_flood_standard_error`, `tests/test_plain_text.py::test_a_budget_file_cannot_flood_a_line`, `tests/test_plain_text.py::test_a_scene_name_cannot_flood_a_sentence`, `tests/test_plain_text.py::test_no_table_row_is_widened_by_an_escape`, `tests/test_plain_text.py::test_markdown_makes_each_unprinted_character_a_space` |
| INV-111 | `tests/test_presentmon.py::test_capture_becomes_a_run`, `tests/test_presentmon.py::test_commands_read_an_import`, `tests/test_presentmon.py::test_zero_between_presents`, `tests/test_presentmon.py::test_start_order`, `tests/test_presentmon.py::test_a_bom_and_crlf_are_read` |
| INV-112 | `tests/test_presentmon.py::test_refusals`, `tests/test_presentmon.py::test_an_existing_run_is_kept`, `tests/test_presentmon.py::test_a_run_made_during_the_import_is_kept`, `tests/test_presentmon.py::test_picking_a_process_and_swap_chain`, `tests/test_atomic.py::test_without_hard_links_a_file_there_is_still_kept` |
| INV-113 | `tests/test_presentmon.py::test_header` |
| INV-114 | `tests/test_unknown_facts.py` |
| INV-115 | `tests/test_presentmon.py::test_report_says_imported` |
| INV-116 | `tests/test_kit.py::test_kit_is_written`, `tests/test_kit.py::test_kit_refuses_a_full_directory`, `tests/test_kit.py::test_kit_from_the_release`, `tests/writer/test_kit.sh` |
| INV-117 | `tests/test_kit.py::test_expect`, `tests/test_kit.py::test_expect_names_counts_and_values`, `tests/test_kit.py::test_a_file_breaking_the_format_never_matches`, `tests/test_kit.py::test_absent_is_not_null` |
| INV-118 | `tests/test_strict.py` |
| INV-119 | `tests/test_generated_frames.py::test_import_marks_generated_frames` |
| INV-120 | `tests/test_generated_frames.py::test_application_frames_are_judged`, `tests/test_generated_frames.py::test_all_frames_counts_every_frame`, `tests/test_generated_frames.py::test_generated_frames_before_the_first`, `tests/test_generated_frames.py::test_generated_rows_are_not_read`, `tests/test_generated_frames.py::test_all_frames_by_scene_and_by_variant`, `tests/test_generated_frames.py::test_every_generated_frames_wall_is_added` |
| INV-121 | `tests/test_generated_frames.py::test_a_missing_generated_wall`, `tests/test_generated_frames.py::test_the_mark_is_one`, `tests/test_generated_frames.py::test_no_application_frame`, `tests/test_generated_frames.py::test_every_command_refuses_no_application_frame`, `tests/test_generated_frames.py::test_a_hole_among_generated_frames`, `tests/test_generated_frames.py::test_a_hole_after_the_last_application_frame` |
| INV-122 | `tests/test_measure_p99.py::test_p99_of_a_pass`, `tests/test_measure_p99.py::test_suffix_refusals`, `tests/test_measure_p99.py::test_variants_rank_by_the_suffix` |
| INV-123 | `tests/test_measure_p99.py::test_too_few_frames`, `tests/test_measure_p99.py::test_nothing_judged_never_passes` |
| INV-124 | `tests/test_measure_p99.py::test_bisect_p99` |
| INV-125 | `tests/test_budget_spans.py::test_frame_span_budgets`, `tests/test_budget_spans.py::test_frame_span_refusals`, `tests/test_budget_spans.py::test_frames_holding_the_span`, `tests/test_budget_spans.py::test_a_span_has_no_depth`, `tests/test_budget_spans.py::test_a_span_after_the_warm_up` |
| INV-126 | `tests/test_html.py::test_page_beside_the_output`, `tests/test_html.py::test_the_page_is_a_new_file`, `tests/test_html.py::test_page_refusals`, `tests/test_html.py::test_page_is_never_file` |
| INV-127 | `tests/test_html.py::test_graph_of_a_run`, `tests/test_html.py::test_band_labels`, `tests/test_html.py::test_markers`, `tests/test_html.py::test_budget_line`, `tests/test_html.py::test_a_missing_wall_stops_the_graph`, `tests/test_html.py::test_generated_frames_on_the_graph`, `tests/test_html.py::test_no_graph_without_walls` |
| INV-128 | `tests/test_html.py::test_long_runs_in_columns` |
| INV-129 | `tests/test_html.py::test_outside_text_is_escaped` |
| INV-130 | `tests/test_html.py::test_normal_vision_first`, `tests/test_html.py::test_larger_text_and_lines`, `tests/test_html.py::test_contrast`, `tests/test_html.py::test_printed_graph_fits_the_paper` |
| INV-131 | `tests/test_html.py::test_band_cap`, `tests/test_html.py::test_the_band_list_is_cut`, `tests/test_html.py::test_no_band_list_without_segments` |
| INV-132 | `tests/test_noisy_run.py::test_noisy_run`, `tests/test_noisy_run.py::test_short_kind_is_unjudged`, `tests/test_noisy_run.py::test_segments_of_a_kind_are_pooled`, `tests/test_noisy_run.py::test_generated_frames`, `tests/test_noisy_run.py::test_base_run_is_named_once`, `tests/test_noisy_run.py::test_only_compare_judges_it` |
| INV-133 | `tests/test_html.py::test_page_replaces_only_a_page` |
| INV-134 | `tests/test_floor.py::test_a_run_past_a_day_is_not_windowed` |
| INV-135 | `tests/writer/test_writer.c::test_hash_run_id`, `tests/writer/test_writer.c::test_utf8`, `tests/writer/test_writer.c::test_control_characters`, `tests/writer/test_writer.c::test_refused_names_the_parameter` |
| INV-136 | `tests/test_check.py::test_frame_count_is_checked_against_the_rows`, `tests/test_check.py::test_warnings_do_not_fail` |
| INV-137 | `tests/test_check.py::test_a_control_character_in_a_segment_is_forgiven`, `tests/test_check.py::test_a_run_id_over_64_bytes_is_forgiven`, `tests/test_check.py::test_a_run_id_of_64_bytes_is_not_warned`, `tests/test_check.py::test_a_segment_without_a_control_character_is_not_warned`, `tests/test_check.py::test_a_line_feed_in_a_segment_ends_the_row`, `tests/test_check.py::test_a_breached_row_is_not_also_warned_for_its_segment`, `tests/test_check.py::test_segment_control_is_counted_once_per_file` |
| INV-138 | `tests/test_lows.py::test_lows`, `tests/test_lows.py::test_a_mean_low_is_never_above_its_twin`, `tests/test_lows.py::test_ranks_are_counted_in_integers`, `tests/test_lows.py::test_a_long_kind_fits` |
| INV-139 | `tests/test_lows.py::test_too_few_for_low`, `tests/test_shown.py::test_shown_too_few_for_low` |
| INV-140 | `tests/test_shown.py::test_shown_rows`, `tests/test_shown.py::test_a_shown_clock_that_is_not_a_string` |
| INV-141 | `tests/test_shown.py::test_shown_figures`, `tests/test_shown.py::test_no_shown_data`, `tests/test_shown.py::test_shown_pacing_is_not_across_a_cut` |
| INV-142 | `tests/test_shown.py::test_shown_wall_mismatch` |
| INV-143 | `tests/test_shown.py::test_compare_shown` |
| INV-144 | `tests/test_shown.py::test_floor_shown` |
| INV-145 | `tests/test_shown.py::test_generated_shown` |
| INV-146 | `tests/test_phases.py::test_min_is_the_best_repeat`, `tests/test_phases.py::test_min_in_every_mode`, `tests/test_phases.py::test_min_refusals` |
| INV-147 | `tests/test_phases.py::test_every_kind_short_is_judged` |
| INV-148 | `tests/test_phases.py::test_step_3_follows_the_kept_statistic` |
| INV-149 | `tests/test_phases.py::test_min_far_below_median_warns` |
| INV-150 | `tests/test_gpu_other.py::test_busiest_other_shape` |
| INV-151 | `tests/test_compare_load.py::test_under_load_names_busiest` |
| INV-152 | `tests/test_gpu_helper.py::test_peak`, `tests/test_gpu_helper.py::test_device_and_highest_window`, `tests/test_gpu_helper.py::test_own_client_closing`, `tests/test_gpu_helper.py::test_the_first_window_begins_after_the_scans`, `tests/test_gpu_helper.py::test_zero_is_this_process_alone`, `tests/test_gpu_helper.py::test_many_files_of_one_client_leave_room`, `tests/test_gpu_helper.py::test_no_descriptor_left_at_a_close`, `tests/test_gpu_helper.py::test_a_windows_peak_is_its_mean`, `tests/test_gpu_helper.py::test_own_time_is_taken_off_one_window_at_a_time`, `tests/test_gpu_helper.py::test_a_client_is_followed_past_a_closed_file` |
| INV-153 | `tests/test_gpu_helper.py::test_busiest_and_no_reading`, `tests/test_gpu_helper.py::test_busy_read_at_most_every_100_ms`, `tests/test_gpu_helper.py::test_only_close_reads_own_time`, `tests/test_gpu_helper.py::test_whose_growth`, `tests/test_gpu_helper.py::test_no_reading`, `tests/test_gpu_helper.py::test_no_descriptor_left_in_a_starting_scan`, `tests/test_gpu_helper.py::test_another_programs_clients_are_summed`, `tests/test_gpu_helper.py::test_more_clients_than_the_start_list_holds` |
| INV-154 | `tests/test_quiet.py::test_windows_and_verdict`, `tests/test_quiet.py::test_late_reading_keeps_its_place`, `tests/test_quiet.py::test_suspended_device_is_idle`, `tests/test_quiet.py::test_sentences`, `tests/test_quiet.py::test_the_commands_own_defaults`, `tests/test_quiet.py::test_a_device_suspended_during_a_read_is_idle`, `tests/test_quiet.py::test_the_busy_file_as_the_machine_reads_it` |
| INV-155 | `tests/test_quiet.py::test_wait`, `tests/test_quiet.py::test_a_wait_goes_on_while_any_device_is_busy` |
| INV-156 | `tests/test_quiet.py::test_processes`, `tests/test_quiet.py::test_named_when` |
| INV-157 | `tests/test_quiet.py::test_devices`, `tests/test_quiet.py::test_no_device_through_the_cli`, `tests/test_quiet.py::test_refusals_print_nothing` |
| INV-158 | `tests/test_explain.py::test_neighbours_clipped_at_segment_edge`, `tests/test_explain.py::test_cut_frames_are_not_neighbours`, `tests/test_explain.py::test_too_few_neighbours` |
| INV-159 | `tests/test_explain.py::test_one_and_a_half_times_is_not_slow`, `tests/test_explain.py::test_even_count_median`, `tests/test_explain.py::test_ties_and_top` |
| INV-160 | `tests/test_explain.py::test_missing_row_counts_zero`, `tests/test_explain.py::test_no_gpu_result_is_not_zero`, `tests/test_explain.py::test_parent_by_file_order`, `tests/test_explain.py::test_ext_rows_apart`, `tests/test_explain.py::test_waits_are_depth_0`, `tests/test_explain.py::test_a_remainder_takes_off_depth_0_rows_only` |
| INV-161 | `tests/test_explain.py::test_of_which_chain`, `tests/test_explain.py::test_text_names_five_depth_0_rows`, `tests/test_explain.py::test_events_on_frame_and_before`, `tests/test_explain.py::test_no_depth_0_row_grew` |
| INV-162 | `tests/test_explain.py::test_frame_and_top_refusals`, `tests/test_explain.py::test_generated_frame_and_unread_file`, `tests/test_explain.py::test_frame_explains_a_fast_frame`, `tests/test_explain.py::test_wall_unknown_under_generated_reading` |
| INV-163 | `tests/test_floor.py::test_windows_name_their_segments`, `tests/test_floor.py::test_failing_windows_segments_in_text` |
| INV-164 | `tests/test_html.py::test_dark_colours`; a browser that darkens pages: **`Partial:`** opened by hand, nothing here |
| INV-165 | `tests/test_explain.py::test_warmup_leaves_out_start_up_frames`, `tests/test_explain.py::test_a_frame_ending_as_the_warmup_does_is_ranked`, `tests/test_explain.py::test_a_frame_past_a_hole_is_ranked`, `tests/test_explain.py::test_the_text_says_which_frames_follow`, `tests/test_explain.py::test_frame_explains_one_in_the_warmup` |
| INV-166 | `tests/test_explain.py::test_gpu_work_of_the_frames_before`, `tests/test_explain.py::test_frames_in_flight_says_how_far_back`, `tests/test_explain.py::test_when_earlier_gpu_work_is_named`, `tests/test_explain.py::test_earlier_gpu_work_against_its_own_segment`, `tests/test_explain.py::test_an_earlier_frame_needs_ten_neighbours` |
| INV-167 | `tests/test_explain.py::test_time_outside_cpu_span_and_the_waits`, `tests/test_explain.py::test_the_text_names_the_waits_recorded`, `tests/test_explain.py::test_outside_is_never_more_than_the_frames_own`, `tests/test_explain.py::test_outside_is_unknown`, `tests/test_explain.py::test_outside_is_unknown_in_an_unfinished_run`, `tests/test_explain.py::test_a_wait_that_shrank_gives_nothing_back` |
| INV-168 | `tests/test_compare.py::test_smallest_change`, `tests/test_compare.py::test_smallest_change_of_an_unjudged_p99`, `tests/test_compare.py::test_wall_sentence_gives_the_smallest_change`, `tests/test_compare.py::test_a_smallest_change_of_zero_is_not_said`, `tests/test_compare.py::test_smallest_change_is_shown_rounded_up`, `tests/test_compare.py::test_unchanged_measures_table` |
| INV-169 | `tests/test_explain.py::test_the_cause_of_a_slow_frame`, `tests/test_explain.py::test_a_cause_grew_enough_to_be_listed`, `tests/test_explain.py::test_passes_grown_in_step`, `tests/test_explain.py::test_the_text_of_passes_in_step`, `tests/test_explain.py::test_a_pass_run_now_and_then_is_named_over_passes_in_step`, `tests/test_explain.py::test_common_counts_every_slow_frame`, `tests/test_explain.py::test_a_wait_is_counted_by_the_gpu_work_before`, `tests/test_explain.py::test_a_run_not_pipelined_waits_for_its_own_gpu_work`, `tests/test_explain.py::test_a_gpu_cause_counts_by_itself_and_under_a_wait`, `tests/test_explain.py::test_slow_frames_all_in_one_of_two_segments`, `tests/test_explain.py::test_the_text_says_when_nothing_dominates`, `tests/test_explain.py::test_no_single_row_is_said_past_five_causes`, `tests/test_explain.py::test_one_slow_frame_has_nothing_in_common`, `tests/test_explain.py::test_the_closing_text_is_cut_at_five`, `tests/test_explain.py::test_a_cause_is_found_where_a_wait_may_be_dropped`, `tests/test_explain.py::test_a_remainder_is_the_cause_of_a_run_with_no_passes` |
| INV-170 | `tests/test_warmup.py::test_compare_leaves_out_the_warmup`, `tests/test_warmup.py::test_a_slowdown_after_the_warmup_is_found`, `tests/test_warmup.py::test_a_stop_in_the_warmup_is_inconclusive`, `tests/test_warmup.py::test_a_warmup_longer_than_a_run_is_refused`, `tests/test_warmup.py::test_a_run_cut_short_in_the_warmup_says_so`, `tests/test_warmup.py::test_a_pass_only_in_the_warmup_is_not_a_misspelling`, `tests/test_warmup.py::test_a_warmup_out_of_range_is_refused`, `tests/test_warmup.py::test_report_leaves_out_the_warmup`, `tests/test_warmup.py::test_report_says_a_hole_leaves_the_warmup_unsure`, `tests/test_warmup.py::test_the_graph_keeps_the_runs_times`, `tests/test_warmup.py::test_no_graph_past_a_hole_before_the_first_frame_kept`, `tests/test_warmup.py::test_a_cut_after_a_frame_left_out_for_its_wall`, `tests/test_warmup.py::test_a_cut_on_the_first_frame_kept_still_warns`, `tests/test_warmup.py::test_generated_frames_are_counted_over_the_whole_file`, `tests/test_warmup.py::test_by_scene_leaves_out_the_warmup`, `tests/test_warmup.py::test_variants_leave_out_the_warmup`, `tests/test_warmup.py::test_alternate_leaves_out_the_warmup`, `tests/test_warmup.py::test_bisect_leaves_out_the_warmup`, `tests/test_warmup.py::test_bisect_references_leave_out_the_warmup`, `tests/test_warmup.py::test_a_baselines_runs_leave_out_the_warmup` |
| INV-171 | `tests/test_stepping.py::test_each_step_is_one_compare_with_the_step_before`, `tests/test_stepping.py::test_the_figures_of_each_step`, `tests/test_stepping.py::test_a_cost_per_1_keeps_its_figures_however_small`, `tests/test_stepping.py::test_a_spread_is_the_steps_own`, `tests/test_stepping.py::test_a_cheaper_step_costs_less_than_nothing`, `tests/test_stepping.py::test_a_name_at_two_depths`, `tests/test_stepping.py::test_memory_and_a_minimum_are_stepped_too` |
| INV-172 | `tests/test_stepping.py::test_a_dearer_step_is_not_a_failure`, `tests/test_stepping.py::test_a_step_that_cannot_be_judged_is_inconclusive`, `tests/test_stepping.py::test_one_measure_of_two_that_is_noisy_is_said`, `tests/test_stepping.py::test_a_noisy_short_kind_is_passed_over`, `tests/test_stepping.py::test_a_pass_the_first_step_lacks`, `tests/test_stepping.py::test_a_pass_only_a_short_kind_has_is_not_passed_over`, `tests/test_stepping.py::test_noise_where_every_kind_is_short`, `tests/test_stepping.py::test_a_measure_one_run_lacks_is_said_beside_one_judged`, `tests/test_stepping.py::test_a_measure_one_step_has_is_no_misspelling`, `tests/test_stepping.py::test_a_99th_percentile_of_too_few_frames`, `tests/test_stepping.py::test_runs_with_no_wall_and_no_measure_named` |
| INV-173 | `tests/test_stepping.py::test_a_header_field_is_checked_as_a_number`, `tests/test_stepping.py::test_a_header_that_disagrees_is_refused`, `tests/test_stepping.py::test_a_label_is_said_to_be_unchecked`, `tests/test_stepping.py::test_other_fields_that_differ_need_an_override`, `tests/test_stepping.py::test_a_long_header_value_can_be_named`, `tests/test_stepping.py::test_a_header_that_does_not_know_the_setting_is_refused`, `tests/test_stepping.py::test_an_override_used_by_one_step_is_not_unused`, `tests/test_stepping.py::test_nothing_is_worked_out_across_a_refused_step`, `tests/test_stepping.py::test_a_field_only_the_later_steps_hold_is_refused` |
| INV-174 | `tests/test_stepping.py::test_vsync_is_warned_of_where_the_wall_is_judged`, `tests/test_stepping.py::test_a_warning_about_a_shared_step_is_given_once`, `tests/test_stepping.py::test_steps_taken_as_blocks_are_named` |
| INV-175 | `tests/test_stepping.py::test_setup_errors`, `tests/test_stepping.py::test_alternate_runs_the_steps_forwards_then_backwards`, `tests/test_stepping.py::test_alternate_names_the_step_whose_command_has_no_place_for_a_file` |
| INV-176 | `tests/test_settle.py::test_more_runs_are_never_advised_without_settle` |
| INV-177 | `tests/test_settle.py::test_the_second_look_judges_a_noisy_measure`, `tests/test_settle.py::test_a_change_under_the_floor_is_never_called`, `tests/test_settle.py::test_only_a_noisy_measure_is_looked_at_again`, `tests/test_settle.py::test_memory_is_larger_or_smaller`, `tests/test_settle.py::test_the_confidence_is_shared_over_the_noisy_measures`, `tests/test_settle.py::test_the_edges_of_the_table`, `tests/test_settle.py::test_runs_in_two_groups_are_never_settled`, `tests/test_settle.py::test_the_counts_are_exact`, `tests/test_settle.py::test_the_ends_dropped_are_the_published_ones` |
| INV-178 | `tests/test_settle.py::test_a_slowdown_the_second_look_finds_is_worded_by_it`, `tests/test_settle.py::test_a_measure_still_noisy_says_what_would_settle_it`, `tests/test_settle.py::test_a_run_that_stands_apart_comes_before_the_runs_needed`, `tests/test_settle.py::test_a_run_that_stands_apart_is_said_of_its_own_kind`, `tests/test_settle.py::test_a_failing_steps_noise_names_the_run_that_stands_apart`, `tests/test_settle.py::test_the_runs_needed`, `tests/test_settle.py::test_the_runs_needed_count_from_the_larger_set`, `tests/test_settle.py::test_too_few_runs_for_several_measures_says_name_fewer`, `tests/test_settle.py::test_what_the_first_look_says_is_not_said_of_the_second`, `tests/test_settle.py::test_the_table_says_what_a_noisy_measure_needs`, `tests/test_settle.py::test_the_text_tables_the_second_look` |
| INV-179 | `tests/test_settle.py::test_the_opening_says_what_settle_does`, `tests/test_settle.py::test_scenes_and_variants_are_looked_at_again`, `tests/test_settle.py::test_a_steps_noise_is_settled_or_says_what_would`, `tests/test_settle.py::test_a_set_past_the_most_runs_is_refused`, `tests/test_settle.py::test_a_baseline_past_the_most_runs_is_refused_before_any_run`, `tests/test_settle.py::test_the_help_reads_as_written` |
| INV-180 | `tests/test_must_match.py::test_a_named_key_that_differs_refuses`, `tests/test_must_match.py::test_runs_that_agree_or_name_nothing_are_compared`, `tests/test_must_match.py::test_the_keys_any_run_names_are_all_checked`, `tests/test_must_match.py::test_a_key_only_the_last_step_or_variant_names_is_checked_in_all`, `tests/test_must_match.py::test_a_named_value_that_cannot_be_compared_says_so`, `tests/test_must_match.py::test_an_override_that_let_nothing_through_is_unused`, `tests/test_must_match.py::test_every_command_that_compares_refuses` |
| INV-181 | `tests/test_must_match.py::test_a_must_match_of_another_shape_warns`, `tests/test_must_match.py::test_the_good_names_beside_a_bad_one_are_still_checked` |
| INV-182 | `tests/test_floor.py::test_time_over_budget`, `tests/test_floor.py::test_time_over_budget_at_its_edges` |
| INV-183 | `tests/test_pairing.py::test_the_range_drops_what_chance_could_put_there`, `tests/test_pairing.py::test_a_false_call_is_as_rare_as_said` |
| INV-184 | `tests/test_pairing.py::test_the_verdict`, `tests/test_pairing.py::test_a_change_must_reach_both_floors`, `tests/test_pairing.py::test_the_percent_is_the_middle_of_each_scenes_own`, `tests/test_pairing.py::test_an_equal_pair_goes_neither_way`, `tests/test_pairing.py::test_a_gpu_change_is_no_finer_than_the_clock`, `tests/test_pairing.py::test_percents_with_no_end_both_ways`, `tests/test_pairing.py::test_a_change_too_small_to_count_is_not_called_disagreement`, `tests/test_pairing.py::test_a_change_just_under_the_floor_is_shown_as_under_it`, `tests/test_pairing.py::test_memory_is_larger_not_slower`, `tests/test_pairing.py::test_a_pass_that_was_free_has_no_percent`, `tests/test_pairing.py::test_the_text_lists_what_moved_most` |
| INV-185 | `tests/test_pairing.py::test_scenes_pair_by_name_in_any_order`, `tests/test_pairing.py::test_a_scene_run_twice_on_a_side_is_refused`, `tests/test_pairing.py::test_order_pairs_the_runs_as_given` |
| INV-186 | `tests/test_pairing.py::test_a_pair_left_out_makes_it_inconclusive`, `tests/test_pairing.py::test_a_file_of_no_scene_makes_it_inconclusive`, `tests/test_pairing.py::test_a_file_that_changes_scene_is_left_out`, `tests/test_pairing.py::test_a_key_one_pair_names_is_held_to_in_all`, `tests/test_pairing.py::test_a_key_that_cannot_be_compared_leaves_its_pair_out`, `tests/test_pairing.py::test_an_override_lets_a_pair_in`, `tests/test_pairing.py::test_no_pair_compared_is_an_error` |
| INV-187 | `tests/test_pairing.py::test_a_name_no_run_has_is_an_error`, `tests/test_pairing.py::test_measures_share_the_99_percent`, `tests/test_pairing.py::test_a_kind_few_scenes_have_is_passed_over`, `tests/test_pairing.py::test_a_pass_only_one_run_has_is_counted`, `tests/test_pairing.py::test_a_kind_one_build_renamed_is_not_passed`, `tests/test_pairing.py::test_a_kind_mostly_in_one_run_is_not_passed` |
| INV-188 | `tests/test_pairing.py::test_the_order_of_the_runs_warns`, `tests/test_pairing.py::test_warnings_name_their_scene_and_builds_are_checked_over_all`, `tests/test_pairing.py::test_a_min_far_below_the_median_warns` |
| INV-189 | `tests/test_hitches.py::test_a_hitch_is_counted_with_the_worst_named`, `tests/test_hitches.py::test_the_worst_has_the_most_extra_time`, `tests/test_hitches.py::test_the_limits_are_set_for_one_call`, `tests/test_hitches.py::test_kinds_are_never_added_together`, `tests/test_hitches.py::test_a_frame_with_too_few_around_it_is_said_apart`, `tests/test_hitches.py::test_a_cut_frame_is_no_neighbour`, `tests/test_hitches.py::test_a_warmup_is_out_of_the_count`, `tests/test_hitches.py::test_report_and_explain_name_the_same_frames`, `tests/test_hitches.py::test_a_limit_that_means_nothing_is_refused` |
| 4.21, how the page looks in a browser: zoom, the switch, greyscale | **`Partial:`** opened by hand in Firefox and Chromium before release; nothing here |
| 6, a run with no frames is judged as nothing, never a traceback | `tests/test_generated_frames.py::test_an_empty_run` |
| 4.10 and 4.11, a file or a flag given twice | `tests/test_compare.py::test_a_file_given_twice_in_one_set_is_refused`, `tests/test_compare.py::test_a_set_given_twice_is_refused`, `tests/test_bisect.py::test_a_run_given_twice_stops` |
| 4.10, the percent floor of a centre below 0 | `tests/test_compare.py::test_a_negative_centre_has_the_same_floor` |
| 4.11, a Python too old | `tests/test_cli.py::test_an_older_python_is_told_so`, `tests/test_cli.py::test_an_older_python_says_so_by_its_exit_code_alone` |
| 4.16, a variant that cannot be compared hides no other | `tests/test_compare_variants.py::test_one_variant_that_cannot_be_compared_hides_no_other` |
| 4.11 and 4.12, `under_load` | `tests/test_bisect.py::test_a_tested_run_under_load_is_named`, `tests/test_budget.py::test_a_run_under_load_warns` |
| 4.18, a file made during an import, with no hard links | `tests/test_atomic.py::test_without_hard_links_a_file_made_meanwhile_is_kept`, `tests/test_atomic.py::test_a_failed_rename_leaves_no_claim` |
| 4.14, a scene that cannot be compared hides no other | `tests/test_compare_scenes.py::test_one_scene_that_cannot_be_compared_hides_no_other`, `tests/test_compare_scenes.py::test_an_unjudged_scene_keeps_the_names_it_has` |
| 4.7, a stop among the last shown frames | `tests/test_shown.py::test_a_stop_among_the_last_shown_frames_is_seen`, `tests/test_shown.py::test_a_first_generated_frame_with_neither_row` |
| 4.20, a generated interval of zero or less | `tests/test_shown.py::test_a_generated_interval_of_zero_stops_the_floor` |
| 4.13, S19 speed | `tests/test_speed.py::test_a_million_row_survey_is_under_a_minute` |
| 4.6, MSVC | **`Partial:`** Vestige's and UT Ants' Windows builds, per pinned release; nothing here |
| 4.16, the variants table, a 32-character name shown whole | `tests/test_compare_variants.py::test_text_table`, `tests/test_compare_variants.py::test_markdown_table` |
| 4.8, tables within 100 columns | `tests/test_render.py::test_text_matches_json`, over `report`'s and `floor`'s text for every fixture |

## 11. Cross-doc impact

- `docs/design.md` — this spec is the format part it names. § 4.19's
  parts are its `strict.py`, `expect.py`, `kit.py` and
  `scripts/make_kit.py`.
- `README.md` — gains Install and Usage once FLED-0007 ships.
- `CHANGELOG.md` — each later amendment of this spec is a format change
  the release notes name (S6).
- `docs/design.md`, `README.md`, `docs/guide.md` and
  `docs/support-policy.md` name `include/frameledger_gpu.h` (§ 4.6.1)
  beside the writer.
- `docs/design.md`, `README.md` and `docs/guide.md` name `quiet`
  (§ 4.22); design.md names its module, `quiet.py`.
- `docs/design.md`, `README.md` and `docs/guide.md` name `explain`
  (§ 4.23), and the guide gives § 4.4's event names; design.md names
  its module, `explain.py`.
- `docs/design.md`, `README.md` and `docs/guide.md` name `--varies`
  (§ 4.25); design.md names its module, `stepping.py`.
- `docs/design.md` and `docs/guide.md` name `--settle` (§ 4.26);
  design.md names its module, `settling.py`.

## 12. Cold-eyes loop log

Rows live in `../reviews/FLED-0001-run-file-format-loop-log.md`.
