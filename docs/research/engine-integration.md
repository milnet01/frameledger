# How frameledger would work with other engines

Answers FLED-0110 (Unreal Engine), FLED-0111 (Unity) and FLED-0112
(other engines). The owner asked, for each: how would frameledger
connect to it, and what does frameledger add that the engine does not
already provide?

Researched 2026-12-07 from each engine's public documentation. Each
claim links the page it was read at. **Unconfirmed** marks a claim no
page settled. Engine versions move, so read this as a dated snapshot.

## The short answer

Every engine studied already records more per frame than frameledger
does, and has a profiler that shows *why* a frame was slow. None of
the tools read gives what frameledger gives: a pass-or-fail verdict
that a build got slower, judged over several runs of each build with
noise rules, usable in CI and in `git bisect run`. Engines and
profilers compare two captures by eye, or print differences without a
verdict.

So frameledger's place in each engine is the same: the profiler finds
the cause, frameledger says whether a change made things worse.

The cheapest connection differs by engine:

| Engine | Cheapest connection | Why |
|---|---|---|
| Unreal Engine | An importer for the CSV Profiler's file | The engine already writes a per-frame CSV, and its own test runner collects it |
| Unity | A writer in C# (FLED-0050) | Unity games ship to many platforms; one C# file avoids building the C writer for each |
| Godot | The C writer, called from a GDExtension | GDExtension loads native libraries with a C interface |
| Other C or C++ engines | The C writer, included directly | What the three engines it serves do now |
| Bevy (Rust) | The C writer through Rust's C interface, or a Rust writer (FLED-0050) | Rust calls C functions directly |

None of these is needed by Vestige, UT Ants or DOOM Ants. Each would be
built only when someone using that engine asks.

## Unreal Engine (FLED-0110)

### What it already records and compares

- **CSV Profiler.** Writes one row per frame and one column per stat,
  started with `csvprofile start`, to `Saved/Profiling/CSV`. GPU
  stats are off unless `-csvGpuStats` is given. Games add their own
  stats with `CSV_CUSTOM_STAT` and `CSV_SCOPED_TIMING_STAT`.
  [CSV Profiler, 4.27](https://dev.epicgames.com/documentation/en-us/unreal-engine/csv-profiler?application_version=4.27)
  (the 5.x page did not render). The exact column names for frame,
  game-thread, render-thread and GPU time are **unconfirmed**.
- **CsvToSVG.** Draws those CSV files as graphs, with a budget line. No
  statistics.
  [CsvToSVG, 4.27](https://dev.epicgames.com/documentation/en-us/unreal-engine/csvtosvg-tool?application_version=4.27)
- **PerfReportTool.** Turns CSV files into HTML reports and summary
  tables. Forum posts list flags for difference rows
  (`-addDiffRows`) and a regression threshold in standard deviations
  (`-regressionStdDevThreshold`, default 2). No official page was
  found, so how it judges a regression is **unconfirmed**.
  [Forum thread](https://forums.unrealengine.com/t/perfreporttool-question/482161)
- **Unreal Insights.** Records `.utrace` files for deep timeline
  analysis, and can export timers to CSV from the command line.
  [Timers and counters](https://dev.epicgames.com/documentation/en-us/unreal-engine/using-the-timers-and-counters-tabs-in-unreal-insights-for-unreal-engine)
- **Gauntlet.** Epic's test runner. A community write-up shows it
  capturing CSV Profiler files and passing them to PerfReportTool; it
  describes no build-to-build comparison.
  [Write-up, UE4](https://horugame.com/gauntlet-automated-testing-and-performance-metrics-in-ue4/)

### How frameledger would connect

- **Importer (recommended).** `import unreal-csv`, like
  `import presentmon`: read the CSV Profiler's file and write a run
  file. Frame time, GPU time and the timer columns would map to
  frameledger's frame, GPU span and passes once the real column names
  are checked against a capture.
- **Native writer.** An Unreal plugin is C++ and can include the
  header, calling it from `FCoreDelegates::OnEndFrame`
  ([API](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Core/FCoreDelegates)).
  It would duplicate what the CSV Profiler already records, so it adds
  little over the importer.

### What frameledger adds

The multi-run comparison with noise rules, `bisect`, `alternate`,
`floor`, `budget` and `survey`. PerfReportTool's regression
columns are the nearest match; whether they compare several runs of
each build is **unconfirmed**. Unreal has far more detail per frame,
and its own graphs and reports.

## Unity (FLED-0111)

### What it already records and compares

- **Profiler.** Records to a `.raw` file from the command line
  (`-profiler-log-file`) or from script, in development builds.
  [Command-line arguments](https://docs.unity.com/en-us/engine/6000.6/manual/analysis/profiler/command-line-arguments).
  No public description of the file's layout was found.
- **Profile Analyzer.** Compares two captures marker by marker, and
  exports CSV: per-frame times for one capture, or for two side by
  side.
  [Export data reference](https://docs.unity3d.com/Packages/com.unity.performance.profile-analyzer@1.4/manual/export-data-reference.html).
  Whether the export can be run without the editor window is
  **unconfirmed**.
- **Performance Testing Extension.** Measures frames and markers inside
  Unity's test runner, with warm-up and repeat counts, and writes its
  results with the test results.
  [Measure.Frames](https://docs.unity3d.com/Packages/com.unity.test-framework.performance@3.0/manual/measure-frames.html).
  No build-to-build comparison was found in its pages.
- **FrameTimingManager.** Gives each frame's CPU, main-thread,
  render-thread and GPU time in milliseconds, a few frames late.
  [FrameTiming](https://docs.unity.com/en-us/engine/current/script-reference/unityengine/frametiming)
- **Memory Profiler.** Compares two memory snapshots; it has no
  per-frame series.
  [Comparison](https://docs.unity3d.com/Packages/com.unity.memoryprofiler@1.1/manual/snapshots-comparison.html)

### How frameledger would connect

- **A C# writer (recommended; FLED-0050).** One C# file, built from the
  run-file spec and proved with `kit`. It reads FrameTimingManager
  each frame. It runs on every platform Unity builds for, with no
  native library.
- **The C writer through a native plugin.** Unity calls C functions
  from C# with `DllImport`, but the library must be built for each
  platform, and the editor cannot unload it once loaded.
  [Native plug-ins](https://docs.unity.com/en-us/engine/6000.3/manual/programming-environment/plug-ins/native/overview)
- **Importer of Profile Analyzer's frame-time CSV.** Possible, but it
  holds frame time and garbage-collector allocation only, and a person
  must export it by hand unless the export can be scripted.

### What frameledger adds

The same verdicts as for Unreal: Unity's tools compare two captures by
eye and give no pass-or-fail for CI or `git bisect run`. Unity has a
full profiler and memory snapshots, which frameledger does not try to be.

## Other engines and tools (FLED-0112)

### Engines

- **Godot 4.** The `Performance` singleton reports process and physics
  time and memory, and the rendering server measures each viewport's
  CPU and GPU render time.
  [Performance](https://docs.godotengine.org/en/stable/classes/class_performance.html).
  A GDExtension written in C can call the writer from the
  `RenderingServer.frame_post_draw` signal.
  [GDExtension C example](https://docs.godotengine.org/en/4.4/tutorials/scripting/gdextension/gdextension_c_example.html).
  Godot's profiler is in the editor; no export or comparison was found
  (**unconfirmed**).
- **O3DE.** C++, so a gem can include the header. Its CPU profiler
  saves JSON; the layout and any GPU export are **unconfirmed**, since
  its pages did not load.
- **Bevy.** Rust. Its diagnostics give frame time, and it traces to
  Tracy or Chrome's trace format.
  [Profiling](https://raw.githubusercontent.com/bevyengine/bevy/main/docs/profiling.md).
  Rust calls the C writer directly, or a Rust writer (FLED-0050) would
  serve it.
- **In-house C and C++ engines.** Include the header, as Vestige, UT
  Ants and DOOM Ants do.
- **Closed engines** (Source 2, id Tech) were not researched: only
  their owners can add a writer.

### Tools frameledger overlaps with

- **Tracy.** A profiler. Its `csvexport` prints frame statistics
  (`-F`, from 0.15.0), and a Compare window sets two traces side by
  side. [NEWS](https://raw.githubusercontent.com/wolfpld/tracy/master/NEWS)
- **PresentMon.** Records when frames reach the screen, on Windows.
  frameledger already imports it.
  [Console app](https://github.com/GameTechDev/PresentMon/blob/main/README-ConsoleApplication.md)
- **CapFrameX.** Compares captured runs and can pool several runs; it
  gives a table of differences, not a verdict.
  [CapFrameX](https://github.com/CXWorld/CapFrameX)
- **Superluminal and Optick.** Profilers; no comparison or export was
  found in their documentation.

## Open questions

- Unreal: the CSV Profiler's column names in 5.x, and how
  PerfReportTool judges a regression. Settled by one real capture and
  PerfReportTool's source, which needs an Epic-linked account.
- Unity: whether Profile Analyzer's export can run from a script, and
  the Performance Testing Extension's result format on Unity 6.
- Godot: whether GPU render time works on its OpenGL renderer.
