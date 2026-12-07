# How frameledger would work with other engines

Answers FLED-0110 (Unreal Engine), FLED-0111 (Unity) and FLED-0112
(other engines), all in [the roadmap](../../ROADMAP.md). The owner
asked, for each: how would frameledger connect to it, and what does
frameledger add that the engine does not already provide?

Researched 2026-12-07 from each engine's public documentation. Each
claim links the page it was read at. **Unconfirmed** marks a claim no
page settled. Engine versions move, so read this as a dated snapshot.

## Words used here

- **Run file:** frameledger's file of one run's frame times
  ([the guide](../guide.md#what-a-run-file-holds)). A frame's **wall**
  time is from one frame's start to the next; its **GPU span** is the
  time the graphics card worked on it; **passes** are named timed
  steps inside a frame, such as a shadow pass.
- **Writer:** code in the game that writes a run file. frameledger
  ships one in C (`frameledger.h`). **Writers in other languages**
  are a considered idea, FLED-0050. `kit` writes the test files that
  prove a new writer correct.
- **Importer:** a frameledger command that turns another tool's file
  into a run file, as `import presentmon` does for PresentMon.
- **The verdicts:** `compare` says whether a new build got slower than
  an old one, from several runs of each; its **noise rules** call a
  change real only when it is larger than the runs' own spread and a
  set floor. `bisect` turns that into the good or bad answer that
  `git bisect run` needs to find the commit that made a game slower.
  `alternate` runs the old and new build in turn, so both see the same
  machine. `floor` says whether a run held a frame rate, `budget`
  whether a step went over its time, and `survey` ranks many runs.
  The [README](../../README.md#status) lists them all.
- **CI:** automatic tests run on every change. A verdict's exit code
  lets CI pass or fail a build.

Vestige, UT Ants and DOOM Ants are the three in-house engines
frameledger was built for.

## The short answer

Unreal and Unity record more per frame than frameledger does, and each
has a profiler, a tool that shows *why* a frame was slow. Their
nearest tools to a verdict, Unreal's PerfReportTool and Unity's
Performance Benchmark Reporter, flag a difference from a baseline; how
either decides is **unconfirmed**, and neither was found pooling
several runs per build under noise rules, or feeding `git bisect run`.

So in an engine with its own profiler, frameledger's place is the
verdict: the profiler finds the cause, frameledger says whether a
change made things worse. In an in-house engine without one,
frameledger is the measurement too. A verdict is only as good as the
frame times it reads: an engine's own figure may lag the frame or
differ from what the screen shows.

The cheapest connection differs by engine:

| Engine | Cheapest connection | Why |
|---|---|---|
| Unreal Engine | An importer for the CSV Profiler's file | Unreal already writes one row per frame, and its test runner collects the files |
| Unity | A writer in C# | One C# file runs wherever Unity builds; the C writer would need a native library built for each platform |
| Godot | A writer in GDScript, or the C writer in a GDExtension | GDScript, like C#, needs no per-platform build; a GDExtension does |
| In-house C or C++ engines | The C writer, included directly | As Vestige, UT Ants and DOOM Ants do |
| Bevy (Rust) | The C writer through Rust bindings, or a writer in Rust | Rust can call C, given a C build step and bindings |

Vestige, UT Ants and DOOM Ants need none of these, and they decide
frameledger's work. Each would be built only when someone using that
engine asks.

## Unreal Engine (FLED-0110)

The Unreal pages read are for 4.27, since the 5.x pages did not
render. Whether each still holds for 5.x is **unconfirmed**.

### What it already records and compares

- **CSV Profiler.** Writes one row per frame and one column per stat,
  started with `csvprofile start`, to `Saved/Profiling/CSV`. GPU
  stats are off unless `-csvGpuStats` is given. Games add their own
  stats with `CSV_CUSTOM_STAT` and `CSV_SCOPED_TIMING_STAT`.
  [CSV Profiler](https://dev.epicgames.com/documentation/en-us/unreal-engine/csv-profiler?application_version=4.27).
  The exact column names for frame, game-thread, render-thread and GPU
  time are **unconfirmed**.
- **CsvToSVG.** Draws those CSV files as graphs, with a budget line.
  [CsvToSVG](https://dev.epicgames.com/documentation/en-us/unreal-engine/csvtosvg-tool?application_version=4.27)
- **PerfReportTool.** Turns CSV files into HTML reports and summary
  tables. Forum posts list flags for difference rows
  (`-addDiffRows`) and a regression threshold in standard deviations
  (`-regressionStdDevThreshold`, default 2). No official page was
  found; its source, CSVTools in the engine tree, needs an Epic-linked
  account.
  [Forum thread](https://forums.unrealengine.com/t/perfreporttool-question/482161)
- **Unreal Insights.** Records `.utrace` files for deep timeline
  analysis, and can export timers to CSV from the command line.
  [Timers and counters](https://dev.epicgames.com/documentation/en-us/unreal-engine/using-the-timers-and-counters-tabs-in-unreal-insights-for-unreal-engine)
- **Gauntlet.** Epic's test runner. A community write-up shows it
  capturing CSV Profiler files and passing them to PerfReportTool.
  [Write-up, UE4](https://horugame.com/gauntlet-automated-testing-and-performance-metrics-in-ue4/).
  An Automated Performance Testing plugin builds on it in recent
  versions; whether it compares builds is **unconfirmed**.
  [Forum thread](https://forums.unrealengine.com/t/automated-performance-testing-plugin/2690779)

### How frameledger would connect

- **Importer (recommended).** `import unreal-csv`, like
  `import presentmon`: read the CSV Profiler's file and write a run
  file. The frame, GPU and timer columns would map to wall, GPU span
  and passes, once the column names are checked against a capture.
  Two cautions for whoever builds it, both **unconfirmed**: the file
  may carry its header at the end, and a run's first frames are slow
  while shaders compile, so those frames must be marked as settling
  ([the guide](../guide.md#the-static-line-and-settling-frames)) or
  they read as a regression.
- **Native writer.** An Unreal plugin is C++ and could include the
  header, calling it from `FCoreDelegates::OnEndFrame`
  ([API](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Core/FCoreDelegates)).
  Untested. It would duplicate what the CSV Profiler records.

### What frameledger adds

Multi-run comparison under noise rules, `bisect`, `alternate`,
`floor`, `budget` and `survey`. Unreal has far more detail per
frame, and its own graphs and reports.

## Unity (FLED-0111)

### What it already records and compares

- **Profiler.** Records to a `.raw` file with `-profiler-log-file`,
  in a player or the Editor
  ([command line](https://docs.unity.com/en-us/engine/6000.6/manual/analysis/profiler/command-line-arguments)),
  or from script
  ([Profiler](https://docs.unity.com/en-us/engine/current/script-reference/unityengine/profiling/profiler)).
  No public description of the file's layout was found. (6000.6 in a
  link is Unity's own version number for Unity 6.)
- **Profile Analyzer.** Compares two captures marker by marker, and
  exports CSV: per-frame times for one capture, or for two side by
  side.
  [Export data reference](https://docs.unity3d.com/Packages/com.unity.performance.profile-analyzer@1.4/manual/export-data-reference.html).
  Whether the export runs without the editor window is **unconfirmed**.
- **Performance Testing Extension.** Measures frames and markers inside
  Unity's test runner, with warm-up and repeat counts.
  [Measure.Frames](https://docs.unity3d.com/Packages/com.unity.test-framework.performance@3.0/manual/measure-frames.html)
- **Performance Benchmark Reporter.** Compares those test results
  against a saved baseline and writes an HTML report. Its pages state
  no rule for a regression and no exit code for CI.
  [Repository](https://github.com/Unity-Technologies/PerformanceBenchmarkReporter)
- **FrameTimingManager.** Gives each frame's CPU, main-thread,
  render-thread and GPU time in milliseconds.
  [FrameTiming](https://docs.unity.com/en-us/engine/current/script-reference/unityengine/frametiming).
  The figures arrive frames late; a release build needs the player
  setting Frame Timing Stats; GPU time is missing on some graphics
  APIs, such as OpenGL on Linux and WebGL.
  [Manual, 2023.2](https://docs.unity3d.com/2023.2/Documentation/Manual/frame-timing-manager.html)
- **ProfilerRecorder.** Reads a named marker's or counter's value each
  frame from script; not every counter exists in a release build.
  [Guide](https://docs.unity3d.com/Packages/com.unity.profiling.core@1.0/manual/profilercounter-guide.html)
- **Memory Profiler.** Compares two memory snapshots; it has no
  per-frame series.
  [Comparison](https://docs.unity3d.com/Packages/com.unity.memoryprofiler@1.1/manual/snapshots-comparison.html)

### How frameledger would connect

- **A writer in C# (recommended).** One C# file, built from the
  run-file spec and proved with `kit`. It would take wall and GPU span
  from FrameTimingManager, matched to the frame they describe, and
  passes from ProfilerRecorder. It needs no native library; where GPU
  time is missing, the run has none.
- **The C writer through a native plugin.** Unity calls C functions
  from C# with `DllImport`, but the library must be built for each
  platform, and the editor cannot unload it once loaded.
  [Native plug-ins](https://docs.unity.com/en-us/engine/6000.3/manual/programming-environment/plug-ins/native/overview)
- **Importer of Profile Analyzer's frame-time CSV.** Possible, but it
  holds frame time and garbage-collector allocation only, and may need
  a person to export it.

### What frameledger adds

Multi-run comparison under noise rules, `bisect` and `alternate`:
the Benchmark Reporter compares against one baseline, with no stated
rule. Unity has a full profiler and memory snapshots, which frameledger
does not try to be.

## Other engines and tools (FLED-0112)

### Engines

- **Godot 4.** The `Performance` singleton reports process and
  physics time, memory and draw calls
  ([Performance](https://docs.godotengine.org/en/stable/classes/class_performance.html)).
  `viewport_set_measure_render_time` turns on each viewport's CPU and
  GPU render time, and `frame_post_draw` fires at the end of a frame
  ([RenderingServer](https://raw.githubusercontent.com/godotengine/godot/master/doc/classes/RenderingServer.xml)).
  Whether GPU time works on the OpenGL renderer is **unconfirmed**. A
  writer in GDScript would read these with no per-platform build. A
  GDExtension, Godot's native library, can call the C writer, but is
  built per platform, usually through the C++ bindings
  ([C example](https://docs.godotengine.org/en/4.4/tutorials/scripting/gdextension/gdextension_c_example.html)).
  Godot's profiler is in the editor; no export or comparison was found
  (**unconfirmed**). Godot adds less over frameledger than Unreal or
  Unity do, so frameledger would serve it as measurement as well as
  verdict.
- **O3DE.** C++, so a gem (O3DE's module) can include the header. Its
  CPU profiler saves JSON; its pages did not load, so the layout, any
  GPU export and any comparison are **unconfirmed**.
- **Bevy.** Rust. `FrameTimeDiagnosticsPlugin` gives frame time
  ([docs.rs](https://docs.rs/bevy/latest/bevy/diagnostic/struct.FrameTimeDiagnosticsPlugin.html)),
  and it traces to Tracy or Chrome's trace format
  ([Profiling](https://raw.githubusercontent.com/bevyengine/bevy/main/docs/profiling.md)).
  It could call the C writer through bindings, or use a writer in Rust.
- **In-house C and C++ engines.** Include the header, as Vestige, UT
  Ants and DOOM Ants do.

Engines whose source is closed to the public, such as Source 2 and id
Tech, were not researched: only their owners could add a writer.

### Tools frameledger overlaps with

- **Tracy**, a profiler. Its `csvexport` prints frame statistics
  (`-F`, from 0.15.0), and its Compare window sets two traces against
  each other (improved in 0.14.0).
  [NEWS](https://raw.githubusercontent.com/wolfpld/tracy/master/NEWS)
- **PresentMon**, a Windows tool that records when each frame reaches
  the screen. frameledger already imports it.
  [Console app](https://github.com/GameTechDev/PresentMon/blob/main/README-ConsoleApplication.md)
- **CapFrameX**, a frame-time capture and analysis tool. It compares
  captured runs and can pool several; it gives differences, not a
  regression verdict.
  [CapFrameX](https://github.com/CXWorld/CapFrameX)
- **Superluminal and Optick**, profilers. No comparison or export was
  found in their documentation.
- **RenderDoc and PIX** capture one frame for debugging; they do not
  track speed across builds, so they were not studied.

## Open questions

None blocks anything; each is settled by whoever builds that
connection, when someone asks for it.

- Unreal: the CSV Profiler's column names and header position in 5.x,
  and how PerfReportTool judges a regression. Settled by one real
  capture and CSVTools' source.
- Unity: whether Profile Analyzer's export runs from a script, and how
  the Benchmark Reporter decides a regression.
- Godot: whether GPU render time works on its OpenGL renderer.
