# The frameledger guide

> **Purpose — so that a newcomer gets from nothing to a first report,
> and can read what each command says.**

A game engine draws each frame in passes, such as shadows or
lighting. frameledger gives the engine one file format for how long
each frame and each pass took, the run file. Its analyser reads run
files and answers: where did the time go, did the run hold its frame
rate, did a new build get slower?

The [spec](specs/FLED-0001-run-file-format.md) is the contract: every
field, flag and exit code. This guide is the way in, and links to the
spec for the rest. Adding frameledger to an engine? Read the quick
start, then [Making run files](#making-run-files).

## Quick start

1. **Install the analyser.** It needs Python 3.10 or newer. From
   0.9.0 it is on PyPI:

   ```sh
   pipx install frameledger
   pipx ensurepath
   ```

   Then open a new terminal. Before 0.9.0, for a release candidate, or on a
   machine without pipx, use the release zip. The README's
   [Install](../README.md#install) section has every way. An engine can
   also keep a release's `frameledger.pyz` in its own repository and
   run it by path, `python3 -I frameledger.pyz check run.csv`. Every
   `frameledger` command in this guide runs the same that way.

2. **Write a run file.** Save this as `run.csv`. It is a run of four
   frames, written by hand. [What a run file holds](#what-a-run-file-holds)
   explains each part.

   ```text
   # frameledger {"schema":1,"run_id":"first","engine":"my-engine","tool":{"name":"by-hand","version":"1"},"build_type":"release","commit":"abc1234","dirty":false,"device":"My GPU","renderer":"My GPU","driver":"1.0","api":"vulkan-1.3","resolution":[1920,1080],"render_scale":1.0,"vsync":false,"pipelined":false,"display":"onscreen","scene":"start-room","inputs":[],"started_utc":"2026-11-22T12:00:00Z"}
   run_id,segment,frame,category,name,depth,value
   first,view:1,0,frame,cpu_span,0,6.000
   first,view:1,0,frame,gpu_span,0,9.000
   first,view:1,0,frame,wall,0,16.700
   first,view:1,0,gpu,shadows,0,3.000
   first,view:1,0,gpu,lighting,0,4.500
   first,view:1,1,frame,cpu_span,0,6.200
   first,view:1,1,frame,gpu_span,0,9.100
   first,view:1,1,frame,wall,0,16.600
   first,view:1,1,gpu,shadows,0,3.100
   first,view:1,1,gpu,lighting,0,4.400
   first,view:1,2,frame,cpu_span,0,6.100
   first,view:1,2,frame,gpu_span,0,14.000
   first,view:1,2,frame,wall,0,33.400
   first,view:1,2,gpu,shadows,0,8.000
   first,view:1,2,gpu,lighting,0,4.600
   first,view:1,3,frame,cpu_span,0,6.000
   first,view:1,3,frame,gpu_span,0,9.000
   first,view:1,3,gpu,shadows,0,3.000
   first,view:1,3,gpu,lighting,0,4.500
   # frameledger-close {"rows_dropped":0,"frames":4}
   ```

3. **Check it:**

   ```text
   $ frameledger check run.csv
   run.csv, line 1: the header lists no inputs, so no compare can tell whether the same content was run.
   The file meets the run-file format.

   Warnings:
     run.csv, line 1: the header lists no inputs, so no compare can tell whether the same content was run (inputs_empty)
   ```

   The file meets the format, so `check` exits 0. It has one warning,
   given twice: first as a sentence, then in the list with its code,
   `inputs_empty`. A warning is not a breach. This one says the header
   names no content, [The header](#the-header) says why that matters.

4. **Report on it:**

   ```text
   $ frameledger report run.csv
   Warning: the header lists no inputs, so no compare can tell whether the same content was run.
   Warning: only 3 frames are measured, fewer than 100, so the 99th percentile is the slowest frame.
   Warning: 3 frames in view segments, fewer than 1000, so both 0.1% lows are the slowest frame's time; the 1% mean rests on 1 frame and the 0.1% mean on 1 frame.
   The run has 4 frames, in view segments.
   In view segments the costliest pass is cpu/cpu_remainder: median 6.000 ms, 100.0% of CPU time.
   The run does not overlap CPU and GPU work (pipelined is false), so the CPU-bound and GPU-bound share does not apply.

   CPU passes in view segments, by time spent:
     pass                                                   median ms        p99 ms   share    frames
     cpu_remainder                                              6.000         6.200  100.0%         4

   GPU passes in view segments, by time spent:
     pass                                                   median ms        p99 ms   share    frames
     lighting                                                   4.500         4.600   43.8%         4
     shadows                                                    3.000         8.000   41.6%         4
     gpu_remainder                                              1.500         1.600   14.6%         4

   Frame times in view segments:
     measure                                                median ms        p99 ms            frames
     cpu_span                                                   6.000         6.200                 4
     gpu_span                                                   9.000        14.000                 4
     wall                                                      16.700        33.400                 3
     wall change (pairs)                                        0.100        16.800                 2

   Lows in view segments:
     low                                                          FPS            ms            frames
     1% low (p99)                                              29.940        33.400                 1
     1% low (mean of slowest 1%)                               29.940        33.400                 1
     0.1% low (p99.9)                                          29.940        33.400                 1
     0.1% low (mean of slowest 0.1%)                           29.940        33.400                 1

   Hitches, frames over 1.5 times the median of the frames around them:
     segments                                     judged  not judged    hitches    in 1000      time
     view                                              0           3          0          -         -

   Worst frames, longest first:
          frame  segment                              wall ms  top pass
              2  view:1                                33.400  gpu/shadows
              0  view:1                                16.700  cpu/cpu_remainder
              1  view:1                                16.600  cpu/cpu_remainder
   ```

   The run has 4 frames, but only 3 have a frame time: the last frame
   has no `wall` row, since nothing follows it. Frame 2 took twice as
   long as the others, and `shadows` is the pass that grew in it.
   [Reading a report](#reading-a-report) explains each column.
   [Segments](#segments) says what `view` segments are, and
   [Rows](#rows) what `cpu_remainder` is.

## What a run file holds

A run file is text, one run of an engine. Its lines, in order:

1. **The header**, `# frameledger` and one line of JSON: what was run,
   on what, and when.
2. **The static line**, `# frameledger-static`, optional: facts about
   the run that are not per frame.
3. **The column line**, `run_id,segment,frame,category,name,depth,value`.
4. **Rows**, one measurement each, in any order.
5. **The close line**, `# frameledger-close`, once the run ends. A file
   without it is an unfinished run: the engine crashed or was killed.

The spec's [§ 4.1](specs/FLED-0001-run-file-format.md#41-the-file)
to [§ 4.5](specs/FLED-0001-run-file-format.md#45-the-close-line) hold
every rule.

### The header

Every field in the quick start's header is required. The spec's
[§ 4.2](specs/FLED-0001-run-file-format.md#42-the-header) says what
each means, and lists the optional ones, absent meaning unknown. A few
need care:

- **`run_id`** is unique to the run, and every row repeats it.
- **`inputs`** lists the content the run loaded, each with a hash, such
  as `{"name":"start-room.map","hash":"sha256:<hex>","bytes":1024}`.
  `compare` uses it to tell whether two runs ran the same content.
  `[]` is legal: `check` warns, and two runs with `[]` are not known
  to match.
- **`dirty`** is true when the build had changes not yet committed.
  **`driver`** is the graphics driver's name and version. The spec
  leaves how to find them to the engine: for instance, `dirty` is
  whether `git status --porcelain` printed anything when the build
  was made.

`compare` will not judge two runs that differ in `resolution`,
`render_scale`, `tier`, `ray_tracing`, `build_type`, `inputs`,
`display`, `api`, `device`, `vsync` or `scene`. It exits 3 instead.
`--override FIELD=REASON` lets one such field differ, once per field.

Your engine can add keys of its own. Put the fact in `extra` and name
it in `must_match`:

```json
"extra": {"timing": 2}, "must_match": ["extra.timing"]
```

`compare` then refuses runs whose `extra.timing` differs, or is missing
from some of them, as when a newer build times a pass another way.
`--override extra.timing=REASON` lets it differ. Name only what makes
times impossible to compare, not a setting you mean to test.

`--by-scene` judges each scene apart, with at least three runs a side
for each.

### Rows

Each row is one number:

| Column | Holds |
|---|---|
| `segment` | the stretch of the run, as `<kind>:<id>`, such as `view:1`; or empty, for a frame in no segment |
| `frame` | the frame's number; a number skipped between two others is warned as `frame_missing` |
| `category` | `frame`, `cpu`, `gpu`, `mem`, `event`, or `ext.<engine>`; `<engine>` may be any name made of the characters a `name` allows, up to 32 bytes for the whole category, and frameledger does not compare it with the header's `engine` |
| `name` | the pass or measure |
| `depth` | 0 for a top-level pass, 1 for a pass inside it, and so on |
| `value` | exactly three decimals: milliseconds for `frame`, `cpu` and `gpu`; megabytes for `mem`; a count for `event`; the engine's own unit for `ext.<engine>` |

A frame has up to three `frame` rows:

- **`cpu_span`**: the frame's CPU work, not counting waits on the GPU.
- **`gpu_span`**: the frame's GPU work. A frame whose GPU result never
  arrived has none.
- **`wall`**: real time from this frame's start to the next frame's
  start. The last frame has none. So a frame's `wall` can be written
  only once the next frame has started.

An engine typically reads a steady clock once, at the top of each
frame's loop: a frame's `wall` is the next reading minus its own. GPU
times come from timestamp queries around each pass, and arrive a
frame or more later. GPU timestamps count ticks: convert them to
milliseconds before writing. The header's optional `gpu_tick_ns`
records the tick's length.

A `cpu` or `gpu` row times one pass. The analyser adds
`cpu_remainder` and `gpu_remainder`, the span's time that no depth-0
pass accounts for. In the quick start, no `cpu` passes are timed, so
all 6 ms of CPU time is remainder.

An `event` row marks something that happened on a frame, its value a
count. For the cause of a hitch, use these names, so every engine
names a cause the same way: `event/shader_compile`,
`event/pipeline_compile` (a pipeline-state cache miss is one),
`event/buffer_realloc`, `event/texture_upload`, `event/asset_load`
and `event/gc`, each valued how many that frame had. Your own names,
such as `event/fog_bake`, are allowed too. `check` checks none of
them; `explain` shows each on a slow frame. The spec's
[§ 4.4](specs/FLED-0001-run-file-format.md#44-rows) lists them.

### Segments

A segment is a stretch of the run, such as one camera view or one
walk between two points. Every report and compare judges each segment
kind apart: the kind is the part of `segment` before the colon. So
give loading, menus and cutscenes kinds of their own, such as
`load:1` or `menu:1`, and their frames do not mix with play.

A frame where the camera jumps or a level loads carries an
`event/cut` row, with value `1.000`, on the first frame of its new
segment. `floor` starts a new one-second window after it, so a load
is judged on its own frame time alone. A frame with an empty
`segment` is in no segment; a PresentMon import writes all its frames
that way.

### The static line and settling frames

The static line is one JSON object of facts about the run, such as
draw counts. Its shape is the engine's, with one rule: a statistic is
a JSON string of its exact digits, `"17436423623014656123"`, never a
JSON number. A top-level `summary` object holds the facts the text
report prints; without one, it prints the first 20 facts. The spec's
[§ 4.3](specs/FLED-0001-run-file-format.md#43-the-static-line) has
the rest.

A freshly loaded view draws slowly at first, while it fills caches.
The header's optional `settling_frames` says how many untimed frames
each segment needs before its first recorded frame. An engine may also
write `settled_frames`, the fewest untimed frames the run drew before
any segment's first recorded frame. When the run drew fewer than
`settling_frames`, the commands that judge a run, such as `report`
and `floor`, warn `settling_short`.

## Making run files

An engine makes run files one of three ways. All three give files
that every command reads the same. For `alternate` to run it, the
engine must also take its run file's path on its command line, such
as `--frame-log=PATH`; the flag's name is the engine's.

### From your own code

Any code that writes the lines above makes a run file. `frameledger
kit DIR` writes the files that prove such a writer, made from the spec
alone: the spec's
[§ 4.19](specs/FLED-0001-run-file-format.md#419-a-kit-proves-a-strangers-writer)
says how to use them.

### With the C header

`include/frameledger.h` is an optional writer for C and C++, in the
release zip. It formats rows into a buffer the engine owns, and does
no file I/O: the engine writes the bytes out when it chooses. It never
allocates, and never touches the locale, so a value is always written
with a `.`. The spec's
[§ 4.6](specs/FLED-0001-run-file-format.md#46-the-writer-includeframeledgerh)
is its contract.

### Other programs' GPU use

A program that uses the graphics card during a run spoils its times.
`include/frameledger_gpu.h`, also in the release zip, measures that
on Linux with an amdgpu card. Call `fled_gpu_start` just before the
first timed frame, `fled_gpu_tick` about every 100 ms, `fled_gpu_close` when a
tick returns 1, and `fled_gpu_finish` after the last. Ticks
are cheap. A close can take 2 ms, so make it on a thread of your own,
or with no spare thread, between timed frames.

```text
fled_gpu gpu;                       /* about 30 KB: make it static */
fled_gpu_start(&gpu, now_ns(), 0);  /* 0: this process is the run */
/* ... on your own thread: */
if (fled_gpu_tick(&gpu, now_ns()))  /* at once, then once a second */
    fled_gpu_close(&gpu, now_ns()); /* up to 2 ms */
int got = fled_gpu_finish(&gpu, now_ns(), &peak, name, sizeof name, &ms);
```

Write `gpu_busy_pct.peak` only when `got & FLED_GPU_PEAK`, and
`gpu_busiest_other` only when `got & FLED_GPU_BUSIEST`. Under a
compositor your run script starts, pass the script's pid instead of
0, so the compositor counts as your run's. `compare` then calls a run
whose peak is above `--max-gpu-busy` inconclusive, and names the
busiest other program. The spec's
[§ 4.6.1](specs/FLED-0001-run-file-format.md#461-the-gpu-helper-includeframeledger_gpuh)
is its contract.

Before a timed run, `frameledger quiet` checks that the card is idle.
It reads the card's busy percent ten times a second for 15 s. It exits
0 when every second averaged 10 % or less. Otherwise it exits 1 and names
the processes whose GPU time grew. `--wait-s 1800` keeps trying for up
to half an hour, until 15 quiet seconds in a row. A desktop whose
compositor effects keep the card a little busy may need
`--max-gpu-busy` raised. With two cards, `--device` picks the one the
run uses. The spec's
[§ 4.22](specs/FLED-0001-run-file-format.md#422-a-quiet-gpu-before-a-run)
is its contract.

What `fled_row` returns matters:

- **`FLED_OK`**: the row was written.
- **`FLED_DROPPED`**: the buffer was full. The row is lost, and counted
  in the close line's `rows_dropped`. A run with dropped rows cannot
  be trusted to be whole, so `floor`, `compare` and `budget` call it
  inconclusive and exit 2.
- **`FLED_BAD_ARG`**: the row breaks the format, such as a name with a
  space or a value too large, and nothing was written. It is not
  counted in `rows_dropped`, so an engine that ignores this return
  loses the row without trace. It is a bug in the engine's call.
  `w.refused` names the parameter refused, such as
  `"name"`; `fled_open` and `fled_close` set it the same way.

Wiring it into an engine:

- **Size the buffer.** The opening lines, plus `FLED_CLOSE_MAX`, plus
  N times `FLED_ROW_MAX`, always holds N rows. Rows are written at
  their true size, typically about 40 bytes, so a buffer holds many
  more. The C example below has a short header and 1500 rows, so
  1 MiB, `1 << 20`, has room to spare.
- **The opening lines** are the header, static and column lines
  `fled_open` writes, a little longer than the JSON passed to it. A
  buffer too small for them and `FLED_CLOSE_MAX` makes `fled_open`
  return `FLED_BAD_ARG`, with `w.refused` set to `"cap"`.
- **Write it out as you go.** A long run cannot fit one buffer. Vestige
  writes the buffer out each time `fled_pending` reaches half of it;
  DOOM Ants writes it out every frame.
- **Use one thread.** The writer is not safe to share between threads.
  GPU times that arrive late on another thread must be handed back to
  the thread that writes rows.
- **Keep the copy in step.** `FLED_VERSION` in the header names the
  release it came from. Copy it into the engine from a release tag.
  Update it when you update the analyser: its `FLED_VERSION` should
  match what `frameledger --version` prints.

#### In C

This program writes a run of 300 frames, with one slow frame, into one
buffer, then writes the buffer out:

```c
/* fake_engine.c: writes one run of 300 frames to the file named by its
   one argument. */
#include <stdio.h>
#include "frameledger.h"

/* Room for the opening lines and all 1500 rows at their largest, so no
   row can be dropped. */
static char buf[1 << 20];
static int failed;

/* Adds one row to view:1, and notes any row the writer refused or dropped. */
static void row(fled_writer *w, long long frame, const char *category, const char *name,
                double ms)
{
    if (fled_row(w, "view:1", frame, category, name, 0, ms) != FLED_OK)
        failed = 1;
}

int main(int argc, char **argv)
{
    const char *header =
        "{\"schema\":1,\"run_id\":\"c-run-1\",\"engine\":\"my-engine\","
        "\"tool\":{\"name\":\"my-engine\",\"version\":\"0.1\"},"
        "\"build_type\":\"release\",\"commit\":\"abc1234\",\"dirty\":false,"
        "\"device\":\"My GPU\",\"renderer\":\"My GPU\",\"driver\":\"1.0\","
        "\"api\":\"vulkan-1.3\",\"resolution\":[1920,1080],\"render_scale\":1.0,"
        "\"vsync\":false,\"pipelined\":false,\"display\":\"onscreen\","
        "\"scene\":\"start-room\",\"inputs\":[],"
        "\"started_utc\":\"2026-11-22T12:00:00Z\"}";
    fled_writer w;
    const char *bytes;
    size_t n;
    FILE *file;
    long long frame;

    if (argc != 2 || fled_open(&w, buf, sizeof buf, "c-run-1", header, NULL) != FLED_OK)
        return 1;
    for (frame = 0; frame < 300; frame++) {
        /* A real engine reads its timers here. Frame 200 is slow. */
        double shadows = frame == 200 ? 20.0 : 3.0;
        double lighting = 4.5;
        row(&w, frame, "frame", "cpu_span", 6.0);
        row(&w, frame, "frame", "gpu_span", shadows + lighting + 1.0);
        if (frame < 299) /* the last frame has no wall */
            row(&w, frame, "frame", "wall", frame == 200 ? 33.3 : 16.6);
        row(&w, frame, "gpu", "shadows", shadows);
        row(&w, frame, "gpu", "lighting", lighting);
    }
    fled_close(&w, 300);

    file = fopen(argv[1], "wb");
    if (file == NULL)
        return 1;
    n = fled_pending(&w, &bytes);
    fwrite(bytes, 1, n, file);
    fled_consume(&w, n);
    return fclose(file) == 0 && !failed ? 0 : 1;
}
```

Build and run it, with the header's folder on the include path. Here
the release zip is unpacked into `frameledger`, as the README's
[release zip](../README.md#the-release-zip) section does:

```text
$ cc -std=c99 -I frameledger/include fake_engine.c -o fake_engine -lm
$ ./fake_engine c-run.csv
$ frameledger check c-run.csv
c-run.csv, line 1: the header lists no inputs, so no compare can tell whether the same content was run.
The file meets the run-file format.

Warnings:
  c-run.csv, line 1: the header lists no inputs, so no compare can tell whether the same content was run (inputs_empty)
```

#### In C++

This one writes the buffer out after every frame, so the buffer does
not grow with the run. It also takes the scene's name from the command
line, so it escapes it for JSON with `fled_json_escape`. A byte in the
name that is not UTF-8, as in a Latin-1 file name, comes out as U+FFFD,
the replacement character, since `fled_open` refuses text that is not
UTF-8:

```cpp
// fake_engine.cpp: writes one run to the file named by its first argument,
// for the scene its second argument names, emptying the buffer each frame.
#include <fstream>
#include <string>
#include "frameledger.h"

int main(int argc, char **argv)
{
    if (argc != 3)
        return 1;
    std::ofstream out(argv[1], std::ios::binary);

    // The scene's name comes from outside, so escape it for JSON. The
    // first call measures; the second writes, with room for the NUL.
    std::string scene(fled_json_escape(nullptr, 0, argv[2]) + 1, '\0');
    fled_json_escape(&scene[0], scene.size(), argv[2]);
    scene.resize(scene.size() - 1);

    std::string header =
        "{\"schema\":1,\"run_id\":\"cpp-run-1\",\"engine\":\"my-engine\","
        "\"tool\":{\"name\":\"my-engine\",\"version\":\"0.1\"},"
        "\"build_type\":\"release\",\"commit\":\"abc1234\",\"dirty\":false,"
        "\"device\":\"My GPU\",\"renderer\":\"My GPU\",\"driver\":\"1.0\","
        "\"api\":\"vulkan-1.3\",\"resolution\":[1920,1080],\"render_scale\":1.0,"
        "\"vsync\":false,\"pipelined\":false,\"display\":\"onscreen\","
        "\"scene\":\"" + scene + "\",\"inputs\":[],"
        "\"started_utc\":\"2026-11-22T12:00:00Z\"}";

    // Room for the opening lines and one frame's five rows at their
    // largest, since the buffer is emptied after every frame.
    static char buf[16 * 1024];
    fled_writer w;
    if (fled_open(&w, buf, sizeof buf, "cpp-run-1", header.c_str(), nullptr) != FLED_OK)
        return 1;

    bool failed = false;
    auto row = [&](long long frame, const char *category, const char *name, double ms) {
        if (fled_row(&w, "view:1", frame, category, name, 0, ms) != FLED_OK)
            failed = true;
    };
    // Writes out whatever the writer holds, and frees its space.
    auto flush = [&] {
        const char *bytes;
        size_t n = fled_pending(&w, &bytes);
        out.write(bytes, static_cast<std::streamsize>(n));
        fled_consume(&w, n);
    };

    for (long long frame = 0; frame < 300; frame++) {
        // A real engine reads its timers here.
        row(frame, "frame", "cpu_span", 6.0);
        row(frame, "frame", "gpu_span", 8.5);
        if (frame < 299) // the last frame has no wall
            row(frame, "frame", "wall", 16.6);
        row(frame, "gpu", "shadows", 3.0);
        row(frame, "gpu", "lighting", 4.5);
        flush();
    }
    fled_close(&w, 300);
    flush();
    return out.good() && !failed ? 0 : 1;
}
```

```text
$ c++ -std=c++17 -I frameledger/include fake_engine.cpp -o fake_engine_cpp
$ ./fake_engine_cpp cpp-run.csv 'start "room"'
$ grep -o '"scene":"[^,]*' cpp-run.csv
"scene":"start \"room\""
```

### From a PresentMon capture

PresentMon is a free Windows tool that times every frame a game
presents. Get it from
[its project page](https://github.com/GameTechDev/PresentMon), whose
documentation gives the command that records a capture to CSV.
frameledger reads the CSV of a PresentMon 2 release with its default
metrics; PresentMon 1, or 2 with `--v1_metrics`, is refused. An
engine with no writer can still get frame times and pacing from it,
but no passes: PresentMon sees only whole frames. Here is a short
capture, saved as `capture.csv`:

```text
Application,ProcessID,SwapChainAddress,PresentRuntime,SyncInterval,MsBetweenPresents,MsCPUBusy,MsGPUBusy,DisplayedTime,CPUStartDateTime
game.exe,4120,0x1A2B3C,DXGI,0,16.6,6.1,9.4,16.6,2026-11-22T12:00:00.000Z
game.exe,4120,0x1A2B3C,DXGI,0,16.6,6.2,9.5,16.6,2026-11-22T12:00:00.016Z
game.exe,4120,0x1A2B3C,DXGI,0,16.7,6.1,9.4,16.7,2026-11-22T12:00:00.033Z
game.exe,4120,0x1A2B3C,DXGI,0,16.6,6.0,9.3,16.6,2026-11-22T12:00:00.049Z
```

```text
$ frameledger import presentmon capture.csv -o imported.csv --commit abc1234 --resolution 1920x1080
Wrote 4 frames of game.exe (pid 4120, swap chain 0x1A2B3C) to imported.csv; 0 were not displayed.
The capture has no FrameType column, so every frame is read as the application's.
The header does not know its dirty, build_type, device, renderer, driver, render_scale, pipelined, display and scene; the fact flags can give them.
```

A capture knows nothing of the build, so the header holds a stand-in
for each fact it lacks, and `check` and every report say which. Flags
such as `--commit` and `--resolution` give them;
`frameledger import presentmon --help` lists them all. A capture
holding several programs is refused until `--process` or `--pid`
picks one. The spec's
[§ 4.18](specs/FLED-0001-run-file-format.md#418-importing-a-presentmon-capture)
holds the rest.

## Reading the answers

Every command opens with its warnings and a summary in sentences.
Then it gives the detail in tables. A warning never changes the exit
code. `--json` prints the result for a script to read, and
`--markdown` prints the text to paste into a pull request.

The exit codes:

| Command | 0 | 1 | 2 | 3 |
|---|---|---|---|---|
| `check` | every file meets the format | a file breaks it | | a file cannot be read |
| `report` | the report was written | | | an error |
| `explain` | the run was read | | | an error, or a bad flag |
| `floor` | the run held the frame rate | it did not | it cannot tell | an error |
| `compare`, `alternate` | nothing got slower or larger | a measure got slower or larger | it cannot tell | an error, or runs it will not compare |
| `budget` | every budget holds | a pass is over budget | it cannot tell | an error |
| `survey` | no run is flagged | a run is flagged | a run could not be judged | a bad flag |
| `import presentmon` | the run file was written | | | a refusal; nothing is written |
| `quiet` | the GPU was quiet | it was not | | no card is found, or a bad flag |

A fault inside frameledger itself is exit 3 too, with its traceback on
standard error, so it never reads as a regression.

`bisect` uses `git bisect run`'s own codes instead: 0 good, 1 bad, 125
skip, 128 stop.

### Reading a check

`check FILE…` says whether each file meets the format. A breach names
the file and line.

### Reading a report

`report FILE` says where one run's frame time went. The quick start
shows one. Read it top down:

- **The opening sentences** give the warnings, the frame count, and
  the costliest pass. When the header's `pipelined` is true, they also
  give the share of frames that were GPU-bound, their `gpu_span`
  longer than their `cpu_span`, and the share that were CPU-bound.
- **The pass tables**, one for CPU and one for GPU, rank the passes by
  total time.
- **`median ms`** is a typical frame's cost.
- **`p99 ms`** is the 99th percentile: 99% of frames are at or under
  it. A pass with a small median and a large `p99 ms` spikes now and
  then, as `shadows` does in the quick start.
- **`share`** is the pass's part of its span's whole time.
- **The frame-times table** gives each `frame` row's median and 99th
  percentile. `wall change (pairs)` is how much `wall` changes from one
  frame to the next. A run can hold its frame rate and still judder;
  this row shows it.
- **The lows table** gives the frame rate of the slowest frames, in
  FPS, with the `wall` time it comes from. `1% low (p99)` is from the
  99th-percentile `wall`; `1% low (mean of slowest 1%)` from the mean
  of the slowest 1% of walls; the two `0.1% low` rows likewise.
  `frames` is how many frames each rests on. Under 1000 frames, both
  0.1% lows are the slowest frame's, and a warning says so.
- **Hitches** are the frames that took over 1.5 times the median of the
  frames around them, the stutters a median hides. The table gives how
  many, how many in 1000 of the frames judged and their share of those
  frames' time, and names the worst one, for `explain --frame` to take
  apart. `not judged` counts frames
  with fewer than 10 neighbours, as [explain](#reading-an-explain) picks
  them. `--hitch-over 2` asks for twice the
  median. Where frames are very short, `--hitch-min-ms 4` leaves out
  those less than 4 ms longer, which nobody sees.
- **Worst frames** lists the longest `wall` times, and names the
  costliest pass in each frame as its `top pass`.

Each table is per segment kind. `--warmup-s 2` leaves out the frames
of the first 2 seconds. `--html PAGE` also writes a web page
of the run as a graph, with its slowest frames marked; `--fps 60` draws
a 60 fps budget line on it. The page is dark where your system asks for
dark.

### Reading an explain

`explain RUN` says what took longer than usual on the run's slow
frames. Each frame is set against its neighbours: up to 30 frames
before it and 30 after, in its segment, leaving out frames with an
`event/cut`. A frame is slow when its `wall` is over 1.5 times its
neighbours' median. The 10 slowest, by how far they are over it, get
one line each. Those in the first 2 seconds are left out, since a game
is often slow while it starts; `--warmup-s` changes that. A line reads
such as:

```
Frame 812 in view:1 took 24.300 ms, against a median of 16.600 ms over 60 neighbours: gpu/shadows +6.100 (of which gpu/cascade3 +5.800), cpu/cpu_remainder +0.900; events: shader_compile 2; 4 more rows in --json.
```

Each `+` figure is how much longer the pass took than its neighbours'
median. "Of which" names the part of that pass that took most of the
extra time, so no time is counted twice. A pass missing from the
neighbours counts as 0 there, so a pass that runs now and then shows
its whole time. `--top N` explains N frames; `--frame K` explains
frame K, slow or not. `--json` lists every row that grew by 0.100 ms
or more, and your `ext` rows apart, in their own unit.

Two more parts appear when they apply:

- **"at least 12.300 ms of the extra time is outside cpu_span and
  fence_wait"**: no row your engine writes accounts for that part of the
  frame. It names the waits the frame records. Where it says "the frame
  records no wait", the time may be a wait for the GPU, so look at the
  `gpu` rows beside it. Lost time inside `cpu_span` shows as the pass
  it fell in, or as `cpu/cpu_remainder`.
- **"GPU work that grew before it: frame 853, 1 before, gpu_span
  +35.448 (gpu/shadows +30.100)"**: the frame waited longer than usual,
  and an earlier frame's GPU work, which it may have waited for, took
  longer too. Set `frames_in_flight` in the header, so `explain` looks
  back as many frames as your engine queues.

After the frames, it says what all the slow ones have in common, not
only the ones shown:

```
Over the 52 slow frames after the warm-up, what held more than half of each one's extra time: frame/fence_wait on 52 (GPU work it may have waited for: gpu/denoise_post on 34, gpu/trace on 14, no single row on 4).
Events on those slow frames: tic on 52, against 1463 of all 1463 judged after the warm-up.
```

Each slow frame is counted once, under the one thing that took over half
its extra time. Here every one waited for the GPU, and in 34 of them
`denoise_post` had just taken longer: look there first. The event counts
compare the slow frames with all of them. `tic` is on every frame here,
so it says nothing; an event on most slow frames and few others is a
clue. More phrases can appear:

- **"gpu passes in step"**, or **"cpu passes in step"**: the passes
  slowed by a like share. Another program may be using the graphics card,
  or the CPU's clock may have dropped.
- **"time outside cpu_span and any wait recorded"**: no row your engine
  writes covers it.
- **"no single row"**: no one row held over half of it, or the run cannot
  show what did.
- **"none long enough"**: the frame waited, but no GPU work before it
  grew by over half as much. Something else may have held it, such as the
  display or another program.
- **"No one cause holds most of them"**: there is no one thing to fix
  first.

If your engine writes no wait rows, a `gpu` pass is counted by itself.
When the run has more than one segment, up to five lines say the same of
each segment with slow frames.

The spec's
[§ 4.23](specs/FLED-0001-run-file-format.md#423-explaining-a-slow-frame)
is its contract.

### Reading a floor

`floor FILE --fps N` says whether a run held a frame rate. It makes
two checks, after a warm-up of 2 seconds by default (`--warmup-s`
changes it):

- **Windows:** in each one-second window, the frames' mean `wall` is
  within the budget of 1000/N ms.
- **Frames:** no single frame's `wall` is over that budget. A window's
  mean can hide one long frame among fast ones; this check catches it.

So `floor` needs a run of more than 3 seconds. The quick start's run
is too short, and `floor` exits 2 on it. The run the [C example](#in-c)
writes has one slow frame, so it fails both checks:

```text
$ frameledger floor c-run.csv --fps 60
Warning: the header lists no inputs, so no compare can tell whether the same content was run.
The run fails the 60 FPS floor: 1 one-second window fell below 60 FPS and 1 frame took longer than 16.667 ms (0 allowed).
Windows: 1 of 2 one-second windows after the 2 s warm-up held 60 FPS; the slowest, at 3.000 s, had 59 frames averaging 16.883 ms.
1 window shorter than one second, cut short by an event/cut or the end of the run, was skipped.
Frames: 1 of 179 after the warm-up took longer than the 16.667 ms budget, filling 1.11% of the judged frames' time; the longest was frame 200, 33.300 ms.

Windows below the frame rate:
     start s    frames     mean ms  segments
       3.000        59      16.883  view:1

Frames over the budget, longest first:
       frame  segment                              wall ms  top pass
         200  view:1                                33.300  gpu/shadows
```

A window below the frame rate names the segments its frames were in, so
you know which view or room to look at. `none` means no frame ended in
that window: one long frame ran through it, and a later window names
its segment. `--json` names them for every window.

`--allow-frames K` lets K frames go over the budget. The spec's
[§ 4.7](specs/FLED-0001-run-file-format.md#47-the-010-commands) lists
the other flags.

## Comparing builds

`compare` says whether a new build's runs got slower than an old
build's, measure by measure.

### Runs fit to compare

A comparison is only as good as its runs:

- **Judge release builds with vsync off.** Vsync holds each frame to
  the display's rate, which hides a change.
- **Give each build at least three runs**, and run them in one sitting.
- **Run on a quiet machine.** A header can record how busy other
  programs kept the CPU and GPU during the run, as `load.peak` and
  `gpu_busy_pct.peak`: the `peak` key of its optional `load` and
  `gpu_busy_pct` objects. The spec's
  [§ 4.2](specs/FLED-0001-run-file-format.md#42-the-header) says how a
  writer samples them. A run above `--max-load`, 0.25 of the CPU by
  default, or `--max-gpu-busy`, 20% of the GPU by default, was taken
  under load. `compare` then exits 2; `bisect` and `budget` judge the
  run and warn, at those defaults.
- **Leave out a slow start.** `--warmup-s 2` leaves the first 2 seconds
  of every run out of `compare`, `alternate` and `bisect`. Without it
  they count every frame, where `floor` leaves out 2 seconds by default.
  It suits runs that last a set time or hold one view. On a replay of a
  fixed number of frames, a faster build has played further after 2
  seconds, so the two builds are judged on different parts of the
  replay. There, have the engine start its log later instead.

### An A/B

Run the two builds in turn: old, new, new, old, old, new. Running all
of one build first and then all of the other would let the machine's
drift over time, such as warming up, look like a change between
builds. `compare` warns `not_interleaved` when the runs' `started_utc`
times show that.

`alternate` runs both builds in that order, then compares them;
[An A/B, worked through](#an-ab-worked-through) runs one end to end. Each
command holds `{run}`, which `alternate` replaces with that run's file,
such as `ab/old-1.csv`:

```sh
mkdir ab
frameledger alternate --old './old/engine --frame-log={run}' --new './new/engine --frame-log={run}' --out ab
```

`--out` names a folder that must already exist. `--runs N` sets the
runs a side, 5 by default. `--warmup W` first runs each build W times
untimed; `--warmup-s S` leaves out the first S seconds of each run. To judge the same files again later:

```sh
frameledger compare --old ab/old-1.csv ab/old-2.csv ab/old-3.csv ab/old-4.csv ab/old-5.csv --new ab/new-1.csv ab/new-2.csv ab/new-3.csv ab/new-4.csv ab/new-5.csv
```

On Windows, stopping `alternate` reaches the engine as Ctrl-Break, not
Ctrl-C. An engine that closes its run file on Ctrl-C must handle
Ctrl-Break the same way, or a stopped run has no close line.

### An A/B, worked through

This walk-through times one change end to end: a new build whose
shadows pass costs 0.8 ms more. `ab_engine.c` is the
[C example](#in-c)'s engine, made fit for an A/B:

```c
/* ab_engine.c: writes one run of 300 frames to the file named by its
   one argument. SHADOWS is the shadows pass's cost in ms: give each
   build its own. */
#include <stdio.h>
#include <string.h>
#include <time.h>
#include "frameledger.h"

#ifndef SHADOWS
#define SHADOWS 3.0
#endif

static char buf[1 << 20];
static int failed;

/* Adds one row to view:1, and notes any row the writer refused or dropped. */
static void row(fled_writer *w, long long frame, const char *category, const char *name,
                double ms)
{
    if (fled_row(w, "view:1", frame, category, name, 0, ms) != FLED_OK)
        failed = 1;
}

int main(int argc, char **argv)
{
    char run_id[64], started[32], header[1024];
    const char *name, *p;
    unsigned seed = 0;
    time_t now = time(NULL);
    fled_writer w;
    const char *bytes;
    size_t n;
    FILE *file;
    long long frame;

    if (argc != 2)
        return 1;
    /* The run is named after its file: ab/old-1.csv is old-1. */
    name = argv[1];
    for (p = argv[1]; *p; p++)
        if (*p == '/' || *p == '\\')
            name = p + 1;
    p = strrchr(name, '.');
    snprintf(run_id, sizeof run_id, "%.*s", p ? (int)(p - name) : (int)strlen(name), name);
    for (p = run_id; *p; p++)
        seed = seed * 31 + (unsigned char)*p;
    strftime(started, sizeof started, "%Y-%m-%dT%H:%M:%SZ", gmtime(&now));
    snprintf(header, sizeof header,
        "{\"schema\":1,\"run_id\":\"%s\",\"engine\":\"my-engine\","
        "\"tool\":{\"name\":\"my-engine\",\"version\":\"0.1\"},"
        "\"build_type\":\"release\",\"commit\":\"abc1234\",\"dirty\":false,"
        "\"device\":\"My GPU\",\"renderer\":\"My GPU\",\"driver\":\"1.0\","
        "\"api\":\"vulkan-1.3\",\"resolution\":[1920,1080],\"render_scale\":1.0,"
        "\"vsync\":false,\"pipelined\":false,\"display\":\"onscreen\","
        "\"scene\":\"start-room\",\"inputs\":[{\"name\":\"start-room.map\",\"bytes\":4096,"
        "\"hash\":\"sha256:abababababababababababababababababababababababababababababababab\"}],"
        "\"started_utc\":\"%s\"}", run_id, started);
    if (fled_open(&w, buf, sizeof buf, run_id, header, NULL) != FLED_OK)
        return 1;
    for (frame = 0; frame < 300; frame++) {
        /* A real engine reads its timers here. This one adds a little
           noise, from the run's name and the frame's number. */
        double noise = (seed % 4) * 0.01 + ((seed + frame * 7) % 5) * 0.02;
        double shadows = SHADOWS + noise;
        double lighting = 4.5;
        row(&w, frame, "frame", "cpu_span", 6.0);
        row(&w, frame, "frame", "gpu_span", shadows + lighting + 1.0);
        if (frame < 299) /* the last frame has no wall */
            row(&w, frame, "frame", "wall", shadows + lighting + 6.0);
        row(&w, frame, "gpu", "shadows", shadows);
        row(&w, frame, "gpu", "lighting", lighting);
    }
    fled_close(&w, 300);

    file = fopen(argv[1], "wb");
    if (file == NULL)
        return 1;
    n = fled_pending(&w, &bytes);
    fwrite(bytes, 1, n, file);
    fled_consume(&w, n);
    return fclose(file) == 0 && !failed ? 0 : 1;
}
```

It differs from the C example in three ways:

- **Each run is named after its file**, so `ab/old-1.csv` holds run
  `old-1`, and the name also varies the noise from run to run.
- **`started_utc` is the time the run started**, so `compare` can tell
  whether the builds ran in turn. This example's runs each take a few
  milliseconds, too short for that; an engine's take seconds.
- **`inputs` names the map**, so `compare` can tell both builds ran the
  same content.

Its `commit` and the map's `hash` are made up. An engine writes its
own build's commit and `dirty` flag, and hashes the files it loaded.

Before timing your own builds, hold everything but the change still:

- **A quiet machine**: no other program busy on the CPU or the GPU.
  [Runs fit to compare](#runs-fit-to-compare) says how `compare`
  checks.
- **The same work per frame on both sides**: a fixed render scale, with
  dynamic scaling, vsync and frame pacing off, and the same assets
  loaded.
- **One A/B per scene**: a change can win in one scene and lose in
  another.

1. **Build it twice**, once before the change and once after. Here
   `-DSHADOWS` stands in for the change; in an engine, the two builds
   are two checkouts, each built as release:

   ```text
   $ cc -std=c99 -I frameledger/include -DSHADOWS=3.0 ab_engine.c -o old_engine -lm
   $ cc -std=c99 -I frameledger/include -DSHADOWS=3.8 ab_engine.c -o new_engine -lm
   ```

2. **Run them in turn.** `--warmup 1` first runs each build once,
   untimed:

   ```text
   $ mkdir ab
   $ frameledger alternate --old './old_engine {run}' --new './new_engine {run}' --out ab --warmup 1
   The new runs are slower: 4 measures got slower; the largest is gpu/shadows median in view segments, up 0.790 ms (+25.8%), beyond the runs' spread of 0.030 ms.
   In view segments the median frame/wall went from 13.560 ms to 14.350 ms (slower).

   Runs:
     old-1     /home/me/game/ab/old-1.csv
     old-2     /home/me/game/ab/old-2.csv
     old-3     /home/me/game/ab/old-3.csv
     old-4     /home/me/game/ab/old-4.csv
     old-5     /home/me/game/ab/old-5.csv
     new-1     /home/me/game/ab/new-1.csv
     new-2     /home/me/game/ab/new-2.csv
     new-3     /home/me/game/ab/new-3.csv
     new-4     /home/me/game/ab/new-4.csv
     new-5     /home/me/game/ab/new-5.csv

   Measures that moved, are too noisy to judge or have too few frames, old and new as the runs' centre:
     measure                                       old ms      new ms      change      spread  verdict
     view: frame/gpu_span                           8.560       9.350      +0.790       0.030  slower
     view: frame/wall                              13.560      14.350      +0.790       0.030  slower
     view: frame/wall p99                          13.600      14.390      +0.790       0.030  slower
     view: gpu/shadows                              3.060       3.850      +0.790       0.030  slower
   4 of 8 measures unchanged.

   Unchanged measures, with the runs' spread and the smallest change that would be called:
     measure                                       old ms      change      spread    smallest
     view: frame/cpu_span                           6.000      +0.000       0.000       0.180
     view: cpu/cpu_remainder                        6.000      +0.000       0.000       0.180
     view: gpu/lighting                             4.500      +0.000       0.000       0.135
     view: gpu/gpu_remainder                        1.000      +0.000       0.000       0.050
   ```

   While it works, `alternate` names each run on standard error, such
   as `alternate: running old-1 (3 of 12)`. The paths under `Runs:`
   are those of the files in your `ab` folder, cut at 100 columns. `ab`
   also holds the two warm-up runs, which are not compared. On Windows,
   `alternate` runs each command in `cmd.exe`, so write
   `.\old_engine {run}`.

3. **Read the verdict.** The first line says the new build is slower.
   All four slower measures rose by the same 0.790 ms, so it names the
   one with the largest change in percent: `gpu/shadows`, +25.8%.
   The second says the whole frame, `frame/wall`, got slower too. The
   first table lists what moved; the second, what did not, such as
   `lighting` and `cpu_span`.
   [Reading a compare](#reading-a-compare) explains each column.

4. **Act on the exit code.** Here it is 1: a measure got slower. Fix
   the change, or accept its cost. Exit 0 means no measure got slower:
   none rose above the runs' spread and by at least the floor, the
   larger of 0.050 ms and 3% of its old time. Exit 2 means the runs
   could not be judged, such as on a busy machine or with a noisy
   `frame/wall`: run again, into a new folder, on a quiet machine,
   with more `--runs`. `alternate` never writes over a run file. Exit
   3 means a command failed or the setup was refused, and the reason
   is printed.

### Several variants against one base

To cost each effect, give the full frame as `--base` and the frame
with each effect off as a named `--variant`:

```sh
frameledger compare --base full1.csv full2.csv full3.csv --variant no_bloom nb1.csv nb2.csv nb3.csv --variant no_fog nf1.csv nf2.csv nf3.csv
frameledger alternate --base './engine --frame-log={run}' --variant no_bloom './engine --no-bloom --frame-log={run}' --out effects
```

Each variant is judged against the base as `compare` judges new
against old. The variants are ranked by how much frame time each
saved. A variant that cannot be judged does not stop the others.

`--measure`, given once per measure, judges only the measures named.
The first one named ranks the variants, in place of `frame/wall`.
Name a measure every variant has: with `--measure gpu/bloom`,
`no_bloom` has no bloom pass, so it is not judged.

Runs are named by the order their files are given: `base-1`,
`base-2`, and so on.

### What a setting costs as it goes up

To see what each step up in one setting costs, such as render scale or
the number of lights, name the setting with `--varies` and give three or
more values, each as a `--step`:

```sh
frameledger alternate --varies lights --step 0 './engine --lights=0 --frame-log={run}' --step 8 './engine --lights=8 --frame-log={run}' --step 16 './engine --lights=16 --frame-log={run}' --measure gpu/lighting --out lights
frameledger compare --varies render_scale --step 0.5 a1.csv a2.csv a3.csv --step 0.75 b1.csv b2.csv b3.csv --step 1 c1.csv c2.csv c3.csv --measure gpu/opaque
```

Prefer `alternate`: it runs the steps forwards, then backwards, so a
machine that slows down as it works does not make the last step look
dear. A table a measure follows:

```
view: gpu/opaque, each render_scale against the one before:
                value   centre ms    spread   change ms   per 1 more  from first  verdict
                  0.5       3.110     0.020           -            -           -  -
                 0.75       5.210     0.020      +2.100         +8.4      +2.100  slower
                    1       9.410     0.020      +4.200        +16.8      +6.300  slower
```

- **`per 1 more`** is the change divided by the difference in value. It
  holds only between those two steps. Render scale's cost grows with its
  square, so there it rises from step to step. A label holding the
  megapixels drawn may read better; the scale then needs
  `--override render_scale=REASON`.
- **A header field is checked.** Every run's header must say the
  `render_scale` its step does. A name of your own, such as `lights`, is
  taken as typed. Where each step is a scene of its own, add
  `--override scene=REASON` and `--override inputs=REASON`.
- **Name the pass the setting works.** Without `--measure` the
  `frame/wall` median is judged, and vsync, a frame cap or a slower
  processor can hide a cost there.
- **Exit 0** means every step was judged, however dear; 2 means one was
  not, such as for noise, or a pass that runs in only one of the two
  steps; 3 means a refusal. It is never 1.

### A saved baseline

To check each new build against runs you kept, list the kept run
files in a baseline file, one path per line under a first line that
names the format:

```
# frameledger-baseline {"schema":1}
runs/meadow-1.csv
runs/meadow-2.csv
runs/meadow-3.csv
```

A relative path starts at the baseline file's own folder. Give the
file as `--baseline` in place of `--old`, or in place of `--base`:

```sh
frameledger compare --baseline perf/meadow.txt --new b1.csv b2.csv b3.csv
frameledger alternate --baseline perf/meadow.txt --new './new/engine --frame-log={run}' --out today
```

`alternate` then runs only the new build. The kept runs are judged as
any old runs are, so a baseline from another GPU or graphics API is
refused: a baseline belongs to one machine. Nothing alternates with a
baseline, so the machine may have drifted since it was taken: compare
warns `baseline_not_interleaved` and says how old the baseline is. It
also warns `baseline_driver_differs` or `baseline_os_differs` when the
driver or the system changed. An A/B in one sitting is the surer
check.

frameledger never writes the baseline file. To renew it, keep a
session's run files and list them. Renew it when those warnings
appear, or when you accept a build's new times as the normal.

### Timing work that is not frames

Work that is not frames, such as a map bake, can be compared too. Give
each phase a segment kind of its own, and write one frame per repeat
of the phase. A whole file, two phases of two repeats each:

```text
# frameledger {"schema":1,"run_id":"bake-1","engine":"my-baker","tool":{"name":"my-baker","version":"1"},"build_type":"release","commit":"abc1234","dirty":false,"device":"My GPU","renderer":"My GPU","driver":"1.0","api":"vulkan-1.3","resolution":[1920,1080],"render_scale":1.0,"vsync":false,"pipelined":false,"display":"offscreen","scene":"deck","inputs":[],"started_utc":"2026-12-15T12:00:00Z"}
run_id,segment,frame,category,name,depth,value
bake-1,shadow-mask:1,0,frame,wall,0,5091.533
bake-1,shadow-mask:1,0,frame,cpu_span,0,5091.533
bake-1,shadow-mask:1,1,frame,wall,0,5007.456
bake-1,shadow-mask:1,1,frame,cpu_span,0,5007.456
bake-1,lighting:1,2,frame,wall,0,12046.405
bake-1,lighting:1,2,frame,cpu_span,0,12046.405
bake-1,lighting:1,3,frame,wall,0,12014.168
bake-1,lighting:1,3,frame,cpu_span,0,12014.168
# frameledger-close {"rows_dropped":0,"frames":4}
```

[What a run file holds](#what-a-run-file-holds) explains each line and
column; the sixth column is the depth, 0 on a `frame` row. For a bake:

- **The header** needs every field the quick start's has. Give the
  frame fields what the bake ran at, such as `vsync` false and
  `display` `offscreen`: `compare` refuses two runs that differ in
  them. List the map in `inputs`.
- **Frame numbers** run on across the phases, one a repeat.
- **`frame/wall`** is the repeat's own time, without the time between
  phases, so the last repeat has one too. No `settling_frames` is
  needed.
- **`frame/cpu_span`** is on every frame, so a phase run on the CPU
  writes the same time there; the repeat is not a mistake.

Compare each phase on its best repeat, running the builds in turn:

```sh
frameledger alternate --old './old/bake --repeats 5 --log={run}' --new './new/bake --repeats 5 --log={run}' --out ab --measure frame/wall:min
```

`--repeats 5` and `--log=` are the bake program's own flags; `{run}`
is `alternate`'s, as in [An A/B](#an-ab). Files already taken compare
the same way, and `bisect` takes the min too:

```sh
frameledger compare --old ab/old-*.csv --new ab/new-*.csv --measure frame/wall:min
frameledger bisect --tested t1.csv t2.csv t3.csv --good g1.csv g2.csv g3.csv --bad b1.csv b2.csv b3.csv --measure frame/wall --kind lighting --statistic min
```

Reading it:

- `:min` judges each run's smallest `frame/wall` in each phase, and
  the set's centre is the median of those. Without `--measure`, the
  `cpu_span` copy is judged as well, and the 99th percentile of five
  repeats is the slowest one.
- With only `frame/wall:min` named, a noisy min makes the compare
  inconclusive, exit 2: `--settle`, below, may settle it. Name bare
  `frame/wall` as well, and its median decides that instead.
- Each run's value shows its median beside its min: a run whose best
  repeat took 5000 ms and whose middle one 5100 ms shows
  `5000.000 (median 5100.000)`. A run whose min is under half its
  median warns `min_far_below_median`: a repeat may have skipped its
  work, so check that run and take it again.
- Each run warns that fewer than 100 frames are measured, so its 99th
  percentile is its slowest frame. That is true of every bake, and
  `:min` does not use the 99th percentile.
- A phase has too few frames to be skipped as a loading stretch is.
  When no segment kind has 100 frames in every run, a noisy phase makes
  the compare inconclusive, by design. Views of a game written as
  `view:1`, `view:2` and so on are one kind, `view`, so twenty
  60-frame views make 1200 frames and are judged as before.
- `:min` of `frame/shown_interval` on a paced run is a whole number of
  refreshes, so it says little.

### Reading a compare

For each measure, compare takes each build's median across its runs,
and judges the change against the spread. The spread is the larger of
the two builds' ranges, highest run minus lowest. Here the new build's
opaque pass got slower:

```text
$ frameledger compare --old a1.csv a2.csv a3.csv --new b1.csv b2.csv b3.csv
The new runs are slower: 4 measures got slower; the largest is gpu/opaque median in view segments, up 0.890 ms (+22.1%), beyond the runs' spread of 0.090 ms.
In view segments the median frame/wall went from 16.020 ms to 16.910 ms (slower).

Runs:
  old-1     a1.csv
  old-2     a2.csv
  old-3     a3.csv
  new-1     b1.csv
  new-2     b2.csv
  new-3     b3.csv

Measures that moved, are too noisy to judge or have too few frames, old and new as the runs' centre:
  measure                                       old ms      new ms      change      spread  verdict
  view: frame/gpu_span                          12.020      12.910      +0.890       0.090  slower
  view: frame/wall                              16.020      16.910      +0.890       0.090  slower
  view: frame/wall p99                          16.020      16.910      +0.890       0.090  slower
  view: gpu/opaque                               4.020       4.910      +0.890       0.090  slower
4 of 8 measures unchanged.

Unchanged measures, with the runs' spread and the smallest change that would be called:
  measure                                       old ms      change      spread    smallest
  view: frame/cpu_span                           8.000      +0.000       0.000       0.240
  view: cpu/sim                                  5.000      +0.000       0.000       0.150
  view: cpu/cpu_remainder                        3.000      +0.000       0.000       0.090
  view: gpu/gpu_remainder                        8.000      +0.000       0.000       0.240
```

These runs are an illustration; the guide does not give their files.

A measure in the table is its median, and `p99` marks its 99th
percentile; `budget`'s table names a measure the same way.

`view` is the segment kind these runs wrote. It judges frame times,
`cpu` and `gpu` passes, and `mem`. It does not judge `event` or
`ext.<engine>` rows.

The first line names the slower measure with the largest change in
ms. Here all four slower measures rose by the same 0.890 ms, so the
one with the largest change in percent is named: `gpu/opaque`, at
+22.1%.

It exits 1 here, because a measure got slower. `--json` lists every
measure with its verdict.

The unchanged measures follow in a table of their own, up to 20 of
them, and memory in another. `smallest` is the smallest change that
would be called: nothing under it is. For an unchanged measure it is
the floor, the larger of `--min-ms` (`--min-mb` for memory) and
`--min-pct` percent of the old value; for a GPU pass, never finer than
the GPU's clock. To find smaller changes, lower those flags. That
helps while `spread`, how far the runs of one build differ, is well
under `smallest`; below the spread a measure turns `noisy`, and
steadier runs or [`--settle`](#when-a-compare-is-too-noisy-to-call)
help. A `-` marks a measure `--settle` judged, which can call smaller
changes than that. A real slowdown of about the smallest size may
still be missed.

### When a compare is too noisy to call

More runs do not settle a `noisy` measure by themselves: the spread is a
range, and a range only widens as runs are added. Steadier runs help:
`frameledger quiet` checks the graphics card first. Or add `--settle` to
`compare` or `alternate`:

```sh
frameledger alternate --old './old-build --frame-log={run}' --new './new-build --frame-log={run}' --measure frame/wall:median --runs 12 --settle --out ab
```

It judges each noisy measure again by how the two builds' runs rank
against each other, which does sharpen with more runs, and gives the
range the change is in. Three things to know:

- **Pick the number of runs first.** Adding runs until a verdict comes
  makes a false one likelier. When a measure is still noisy, the text
  says about how many runs a build may settle it: take that many
  afresh, in a new folder. Where it first names a run that stands apart,
  find out why before taking more. A change close to the smallest one that
  counts may stay noisy even then.
- **It needs at least five runs a build**, and a few more when several
  measures are noisy at once, since they share the 99% confidence. So
  name the measures you care about with `--measure`.
- **Run the builds in turn**, as `alternate` does, and take as many of
  each. A few scattered runs against many steady ones make a false
  verdict likelier.

### One run each over many scenes

`compare` needs three runs a build, and `--by-scene` three runs a build
of every scene. With many scenes, such as every level of a game, one run
a build of each can answer another question: is the new build slower
over all of them?

```sh
frameledger compare --pair-by scene --old old/*.csv --new new/*.csv
```

It pairs the runs by the header's `scene`, takes each scene's change,
and counts how many scenes went each way:

```text
Over 20 scenes the new build is slower: the middle change in frame/wall median in view is +0.384 ms (99% range +0.112 to +0.807), +4.64% (+1.88% to +6.59%); 19 slower, 1 faster. A change counts from 0.050 ms and 3%.
This judges the build over the scenes together, not any one scene.
```

- **It judges the scenes together, never one scene.** The table lists
  those that moved most, as places to look. To judge one of them, run it
  three times or more a build.
- **It needs at least 8 scenes**, and one or two more where it judges
  several measures. Each segment kind counts as one. More scenes find
  smaller changes.
- **Swap which build runs first from scene to scene.** Otherwise what
  running second does, such as meeting a warmer GPU, looks like a
  change. It warns `same_side_first` when one build ran first in
  every scene, and `not_interleaved` when all its runs came before the
  other's.
- **A scene that cannot be compared makes the answer inconclusive**, exit
  2: one whose new run crashed, say. The figures over the other scenes
  are still shown.

To pair repeats of one scene, use `--pair-by order`: the first old run
with the first new one, and so on.

## Checking every build

An engine's automatic checks can run frameledger on each build:

- **`floor FILE --fps N`** on one run says whether the build holds its
  frame rate.
- **`compare --baseline FILE --new …`** says whether it got slower than
  the runs you kept.

Fail the job on any exit but 0. Exit 2 means the run could not be
judged: dropped rows, a loaded machine, or runs too noisy. A job that
passes on 2 lets a bad run hide a regression, so treat 2 as a fail
and run again.

## The other commands

- `bisect` gives `git bisect run` a good, bad or skip verdict for one
  commit's runs
  ([§ 4.11](specs/FLED-0001-run-file-format.md#411-bisect-verdicts)).
- `budget` says whether any pass, or a frame's whole CPU or GPU span,
  went over its time budget
  ([§ 4.12](specs/FLED-0001-run-file-format.md#412-pass-budgets)).
- `survey` ranks many runs by their 99th-percentile frame time
  ([§ 4.13](specs/FLED-0001-run-file-format.md#413-surveying-many-runs)).
- `frameledger schema COMMAND` prints the JSON Schema of that command's
  `--json` result, for a script that reads it.
