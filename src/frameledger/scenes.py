"""`compare --by-scene`: two builds' surveys, each scene's old runs judged
against its new (S15).

The rules are docs/specs/FLED-0001-run-file-format.md § 4.14. Each scene
is one compare.compare(), unchanged; this module groups the files by
their header's `scene`, sets aside the scenes that cannot be judged and
the files that cannot be read, names where a failing scene changed most,
ranks the failing scenes, and counts what was judged. One broken map
must not hide a slowdown on another, so nothing here stops the command
but a scene count of zero.
"""

from __future__ import annotations

from collections import defaultdict

import compare
import ledger
import quoting
import run_report
import warmup


def by_scene(old: list[str], new: list[str], overrides: dict[str, str], floors: compare.Floors,
             limits: compare.LoadLimits = compare.DEFAULT_LIMITS,
             named_measures: tuple[str, ...] = (), baseline: bool = False, all_frames: bool = False,
             warmup_us: int = 0) -> dict:
    """{"verdict", "summary", "warnings", "overrides", "result"} for the
    files at `old` and `new`, each scene judged apart. `named_measures` is
    --measure's list, kept in every scene; a name no judged scene has is
    an error. `baseline` says `old` came from a baseline file (§ 4.17).
    `all_frames` counts generated frames (§ 4.20); `warmup_us` is left out
    of every run (§ 4.24)."""
    # Each file keeps its place in the arguments, old then new, so `unread`
    # lists them in that order whichever read set them aside.
    placed_unread, paths = [], {"old": defaultdict(list), "new": defaultdict(list)}
    given = [("old", p) for p in old] + [("new", p) for p in new]
    for place, (label, path) in enumerate(given):
        scene, reason = scene_of(path, all_frames, warmup_us)
        if reason is None:
            paths[label][scene].append((place, path))
        else:
            placed_unread.append((place, {"path": path, "set": label, "reason": reason}))

    scenes, unused, absent, lacking = [], set(overrides), set(named_measures), set()
    some_scene_read = False
    every_scene_read = True  # whether every run's names were seen, for the absent sentence
    for name in sorted(set(paths["old"]) | set(paths["new"])):
        old_runs, old_unread = _read_scene(paths["old"][name], "old", all_frames, warmup_us)
        new_runs, new_unread = _read_scene(paths["new"][name], "new", all_frames, warmup_us)
        placed_unread += old_unread + new_unread
        if not (old_runs or new_runs):  # every file of the scene is unread, so it has no runs to name it
            continue
        entry, scene_unused, scene_absent = _judge(name, old_runs, new_runs, overrides, floors, limits,
                                                   named_measures, baseline, all_frames)
        del old_runs, new_runs  # let go before the next scene is read, so memory grows with one scene (§ 4.14)
        scenes.append(entry)
        if scene_unused is not None:  # the scene's runs were read
            unused &= scene_unused
        if scene_absent is not None:
            absent &= scene_absent
            some_scene_read = True
        else:
            every_scene_read = False
        if entry["reason"] == compare.LACKS_NAMED:
            lacking.add(name)
    unread = [entry for _, entry in sorted(placed_unread, key=lambda placed: placed[0])]
    all_read = every_scene_read and not unread
    if not any(e["compare"] for e in scenes):
        unused = set()  # no scene was read, so no field was seen not to differ

    failing = sorted((e for e in scenes if e["verdict"] == "fail"), key=_rank_key)
    for rank, entry in enumerate(failing, 1):
        entry["rank"] = rank
    scenes = failing + [e for e in scenes if e["verdict"] != "fail"]
    judged = [e for e in scenes if e["verdict"] != "unjudged"]

    override_list = [{"field": f, "reason": r} for f, r in overrides.items()]
    # Both forms are kept: text groups the warnings by scene (`_summary`),
    # and JSON's "warnings" is one flat list.
    scene_notices = [[ledger.Notice.from_entry(w, f"{_named(e)}: ") for w in e.pop("warnings")]
                     for e in scenes]
    said = [f"{_named(e)}: {sentence}" for e in scenes for sentence in e.pop("generated")]
    loaded = [f"{_named(e)}: {sentence}" for e in scenes for sentence in e.pop("loaded")]
    unused_notices = compare.unused_override_notices([f for f in overrides if f in unused], "it differs in no scene")
    notices = [n for group in scene_notices for n in group] + unused_notices
    measures = sum(len(e["compare"]["measures"]) for e in judged)
    # In named_measures' order, and only when some scene's names were seen.
    absent_named = [n for n in named_measures if n in absent] if some_scene_read else []
    if absent_named:  # § 4.14 step 2: refused as a plain compare is, with nothing judged shown
        return {"verdict": "error", "summary": [*compare.overrides_sentences(override_list),
                                                compare.absent_sentence(absent_named, all_read)],
                "warnings": [], "overrides": override_list,
                "result": {"named_measures": list(named_measures)}}
    verdict = _verdict(scenes, unread, lacking) if judged else "error"
    summary = _summary(override_list, said, loaded, scenes, unread, failing, len(judged), measures,
                       [*scene_notices, unused_notices])
    result = {
        "scenes": scenes,
        "unread": unread,
        "judged": {"scenes": len(judged), "measures": measures},
        "min_ms": float(floors.min_ms),
        "min_mb": float(floors.min_mb),
        "min_pct": float(floors.min_pct),
        "overrides": override_list,
        "all_frames": all_frames,
    }
    return {"verdict": verdict, "summary": summary, "warnings": run_report.warning_entries(notices),
            "overrides": override_list, "result": result}


def _named(entry: dict) -> str:
    """A scene's name as a sentence gives it, from a scene's entry or a
    run's header: cut like any header string (§ 4.8). The table and
    --json name each scene whole."""
    return quoting.clip(entry["scene"], quoting.LONG_QUOTE)


def _summary(override_list: list[dict], said: list[str], loaded: list[str], scenes: list[dict],
             unread: list[dict], failing: list[dict], judged_count: int, measures: int,
             notice_groups: list[list[ledger.Notice]]) -> list[str]:
    """§ 4.14's text sentences, in its order. `said` holds § 4.20's
    sentences on generated frames, `loaded` § 4.10's on runs taken under
    load. Each scene's warnings are
    grouped apart, so two scenes with the same warning both say so."""
    summary = compare.overrides_sentences(override_list) + said
    if judged_count:
        summary += [_fail_sentence(e) for e in failing]
        summary += [f"{_named(e)} is inconclusive: {e['reason']}." for e in scenes if e["verdict"] == "inconclusive"]
        summary += loaded
        summary += [f"{_named(e)} is unjudged: {e['reason']}." for e in scenes if e["verdict"] == "unjudged"]
        summary += [f"{u['path']} is unread: {u['reason']}." for u in unread]
    else:
        # A refusal's reason holds semicolons, so each reason is bracketed.
        reasons = [f"{_named(e)} ({e['reason']})" for e in scenes] + [f"{u['path']} ({u['reason']})" for u in unread]
        summary.append(f"No scene could be judged: {', '.join(reasons)}.")
    for group in notice_groups:
        summary += run_report.warning_sentences(group)
    if judged_count:
        summary.append(f"Judged {run_report.counted(judged_count, 'scene')} and "
                       f"{run_report.counted(measures, 'measure')}; with this many, a slower measure can be "
                       "chance (§ 4.10).")
    return summary


def _read_failure(error: ledger.LedgerError) -> str:
    """Why a file could not be read, without its path."""
    return error.reason if error.line is None else f"{error.reason} (line {error.line})"


def scene_of(path: str, all_frames: bool, warmup_us: int) -> tuple[str | None, str | None]:
    """The file's scene, or why it is unread. Only the header line is
    read, so each file is read whole once, when its scene is judged
    (_read_scene), which finds any other breach. A header that gives no
    scene has the whole file read here, for the reason a full read gives."""
    scene = _header_scene(path)
    if scene is not None:
        return scene, None
    run, reason = read_whole(path, all_frames, warmup_us)
    if run is None:
        return None, reason
    if "scene" in run.unknown:
        return None, "the header does not know its scene"
    if run.header["scene"] == "":
        return None, "the header's scene is empty, so the run belongs to no scene"
    return run.header["scene"], None


def _header_scene(path: str) -> str | None:
    """The scene the file's header line names, or None when that line
    alone cannot say: unreadable, not a header, a header that breaks the
    format, or a scene unknown or empty. Only the header's own breaches
    count: a file of one line always breaks "columns" too."""
    try:
        run = ledger.read_header(path)
    except ledger.LedgerError:
        return None
    if run.header is None or any(breach.rule == "header" for breach in run.breaches) or "scene" in run.unknown:
        return None
    return run.header["scene"] or None


def read_whole(path: str, all_frames: bool, warmup_us: int) -> tuple[ledger.Run | None, str | None]:
    """The run at `path`, read whole, or None and why it is unread: it
    cannot be read, breaks the format, or has no frame left after a warm-up."""
    try:
        run = warmup.read(path, all_frames, warmup_us)
        run_report.refuse_breaches(run)
    except ledger.LedgerError as error:
        return None, _read_failure(error)
    return run, None


def _read_scene(placed: list[tuple[int, str]], label: str, all_frames: bool,
                warmup_us: int) -> tuple[list[ledger.Run], list[tuple[int, dict]]]:
    """The runs of one side of a scene, each file read whole, and the
    files set aside as unread, each with its place. The scene goes on
    without them."""
    runs, unread = [], []
    for place, path in placed:
        run, reason = read_whole(path, all_frames, warmup_us)
        if run is None:
            unread.append((place, {"path": path, "set": label, "reason": reason}))
        else:
            runs.append(run)
    return runs, unread


def _judge(name: str, old: list[ledger.Run], new: list[ledger.Run], overrides: dict[str, str], floors: compare.Floors,
           limits: compare.LoadLimits, named_measures: tuple[str, ...], baseline: bool,
           all_frames: bool) -> tuple[dict, set[str] | None, set[str] | None]:
    """One scene's entry; the overridden fields that differed in none of
    its runs, None when its runs were not compared; and the names in
    `named_measures` none of its runs has, for a scene whose runs were
    read, judged or not. None for a scene a file of which has moved to
    another, which says nothing of which names it has."""
    entry = {"scene": name, "verdict": "unjudged", "reason": None, "rank": None, "measure": None,
             "segment": None, "compare": None, "warnings": [], "generated": [], "loaded": []}
    absent_here = set(compare.absent_names(old + new, named_measures))
    moved = next((run for run in old + new if run.header["scene"] != name), None)
    if moved is not None:  # its header line named this scene a moment ago
        entry["reason"] = (f"{moved.path} changed since it was first read: "
                           f"its scene is now {_named(moved.header)!r}")
        return entry, None, None
    missing = [label for label, runs in (("old", old), ("new", new)) if not runs]
    short = [f"the {label} side has {run_report.counted(len(runs), 'run')}"
             for label, runs in (("old", old), ("new", new)) if 0 < len(runs) < compare.FEWEST_RUNS]
    if missing:
        entry["reason"] = f"no {missing[0]} runs"
        return entry, None, absent_here
    if short:
        entry["reason"] = f"{' and '.join(short)}; each side needs at least {compare.FEWEST_RUNS}"
        return entry, None, absent_here

    if floors.settle:  # the command's error, not one scene's
        compare.refuse_too_many_to_settle(max(len(old), len(new)))
    try:
        built = compare.compare(old, new, overrides, floors, limits, named_measures, baseline=baseline,
                                all_frames=all_frames)
    except ledger.LedgerError as error:  # a must_match value that cannot be compared
        entry["reason"] = str(error)
        return entry, None, absent_here
    unused, absent = set(built["unused"]), set(built["absent"])
    entry["generated"] = built["generated"]
    entry["warnings"] = [w for w in built["warnings"] if w["code"] != "override_unused"]
    if named_measures and absent == set(named_measures):  # judges nothing here, by the caller's choice
        entry["compare"], entry["reason"] = built["result"], compare.LACKS_NAMED
        return entry, unused, absent
    entry["compare"] = built["result"]
    if built["verdict"] == "error":  # refused, so its compare looked for no measure; its runs were still read
        entry["reason"] = built["reason"]
        return entry, unused, absent_here
    entry["verdict"], entry["reason"] = built["verdict"], built["reason"]
    for label, runs in (("old", old), ("new", new)):
        entry["loaded"] += compare.load_sentences(compare.named_set(label, label, runs), limits)
    if built["verdict"] == "fail":
        entry["measure"] = compare.worse_measure(built["result"]["measures"])
        entry["segment"] = _segment(entry["measure"], old, new)
    return entry, unused, absent


def _segment(measure: dict, old: list[ledger.Run], new: list[ledger.Run]) -> str | None:
    """Within the measure's segment kind, the segment whose centre rose
    most, new minus old, ties by segment as text (UT Ants). Each side's
    centre is over the runs that have the segment; a segment missing from
    every run of one side is not named. It points; it judges nothing."""
    if measure["segment_kind"] is None:
        return None
    wanted = (measure["category"], measure["name"], measure["depth"], measure["statistic"])
    extra = compare.extra_to_compute([(measure["category"], measure["name"], measure["statistic"])])
    sides = []
    for runs in (old, new):
        values: dict[str, list[int]] = defaultdict(list)
        for run in runs:
            for m, taken in compare.run_values(run, by_segment=True, extra=extra).items():
                if (m.kind and run_report.segment_kind(m.kind) == measure["segment_kind"]
                        and (m.category, m.name, m.depth, m.statistic) == wanted):
                    values[m.kind].append(taken.value)
        sides.append(values)
    changes = [(compare.centre(sides[1][s]) - compare.centre(sides[0][s]), s) for s in sides[0] if s in sides[1]]
    if not changes:
        return None
    return min(changes, key=lambda c: (-c[0], c[1]))[1]


def _rank_key(entry: dict) -> tuple:
    """§ 4.14: a slower measure before a larger mem one, then by change,
    largest first, ties by percent, then scene name."""
    m = entry["measure"]
    return m["verdict"] != "slower", -m["change"], -(m["change_pct"] or 0), entry["scene"]


def _verdict(scenes: list[dict], unread: list[dict], lacking: set[str]) -> str:
    """§ 4.14's steps 3 to 5, once a scene was judged. A scene in
    `lacking` has none of the named measures, so --measure chose to leave
    it out: it is unjudged, and does not make the command inconclusive."""
    verdicts = {e["verdict"] for e in scenes if e["scene"] not in lacking}
    if "fail" in verdicts:
        return "fail"
    if verdicts & {"inconclusive", "unjudged"} or unread:
        return "inconclusive"
    return "pass"


def _fail_sentence(entry: dict) -> str:
    where = f", most in {entry['segment']}" if entry["segment"] else ""
    return compare.rose_sentence(_named(entry), entry["measure"], where)
