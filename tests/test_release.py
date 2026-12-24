"""The release archive (scripts/build_release.py; docs/design.md § The stack,
and what it rules out): what it holds, that it rebuilds to the same bytes,
that its frameledger.pyz runs, and that its launcher runs it by name; and the
release notes' hash check; check-release.sh; and that the writer header
names the release (INV-96)."""

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest

from release_build import ROOT, SCRIPT, build
from script_modules import load_script
from test_hooks import clean_env


release_notes = load_script("release_notes")
HASH_A = "a" * 64
HASH_B = "b" * 64
CHANGELOG = f"""# Changelog

## [Unreleased]

## [0.2.0]

**Theme:** Candidate.

### Added

- Thing. SHA256 `{HASH_A}`.

## [0.1.0] - 2026-10-26

### Fixed

- Other thing.
"""


def test_archive_holds_the_analyser_header_and_licence(tmp_path):
    archive, sha = build(tmp_path, "v9.9.9")
    assert archive.name == "frameledger-v9.9.9.zip"
    assert sha == hashlib.sha256(archive.read_bytes()).hexdigest()
    with zipfile.ZipFile(archive) as zf:
        assert zf.namelist() == ["LICENSE", "frameledger", "frameledger.cmd", "frameledger.pyz",
                                 "include/frameledger.h", "include/frameledger_gpu.h",
                                 *sorted(f"schemas/{p.name}" for p in (ROOT / "src/frameledger/schemas").iterdir())]
        for header in ("frameledger.h", "frameledger_gpu.h"):
            assert zf.read(f"include/{header}") == (ROOT / "include" / header).read_bytes()


def test_header_names_the_release():
    """A vendored copy of the header says which release it came from."""
    import cli
    header = (ROOT / "include" / "frameledger.h").read_text(encoding="utf-8")
    assert re.findall(r'^#define FLED_VERSION\s+"(.*)"$', header, re.MULTILINE) == [cli.VERSION]
    # The release bump replaces this exact text, spacing included, so a
    # reformatted define fails here and not one release later (UT Ants).
    bumped = {entry["path"]: entry["pattern"]
              for entry in json.loads((ROOT / ".claude" / "bump.json").read_text(encoding="utf-8"))["files"]}
    assert header.count(bumped["include/frameledger.h"].replace("{OLD}", cli.VERSION)) == 1


def test_a_rebuild_under_another_tag_is_the_same_bytes(tmp_path):
    """A candidate's Windows runs are on the bytes the stable release pins."""
    first, first_sha = build(tmp_path / "a", "v0.1.0-rc.1")
    second, second_sha = build(tmp_path / "b", "v0.1.0")
    assert first_sha == second_sha
    assert first.read_bytes() == second.read_bytes()


def test_the_pyz_runs_its_selftest(tmp_path):
    """Isolated, as an engine runs it: the modules import by bare name from the zip."""
    build(tmp_path, "v9.9.9")
    pyz = tmp_path / "frameledger.pyz"
    done = subprocess.run([sys.executable, "-I", str(pyz), "--selftest"], capture_output=True, text=True)
    assert done.returncode == 0, done.stdout + done.stderr
    analyser = ROOT / "src" / "frameledger"
    with zipfile.ZipFile(pyz) as zf:
        # __init__.py is the installed form's alone (FLED-0043).
        assert sorted(zf.namelist()) == sorted([*(p.name for p in analyser.glob("*.py") if p.name != "__init__.py"),
                                                *(f"kit/{p.name}" for p in (analyser / "kit").iterdir()),
                                                *(f"schemas/{p.name}" for p in (analyser / "schemas").iterdir())])


def wheel(outdir, tag):
    """Build under `tag`; return the one wheel written."""
    build(outdir, tag)
    [found] = outdir.glob("*.whl")
    return found


def test_the_wheel_holds_the_pyz_files_under_frameledger(tmp_path):
    """FLED-0043: what pip installs is what the .pyz runs, with __init__.py,
    then the metadata pip needs, last."""
    import cli
    built = wheel(tmp_path, "v9.9.9")
    assert built.name == f"frameledger-{cli.VERSION}-py3-none-any.whl"
    info = f"frameledger-{cli.VERSION}.dist-info"
    with zipfile.ZipFile(tmp_path / "frameledger.pyz") as pyz, zipfile.ZipFile(built) as whl:
        # Sorted by code point, as zip_bytes sorts: upper case before lower,
        # so METADATA and RECORD come before entry_points.txt.
        assert whl.namelist() == [*sorted(f"frameledger/{name}" for name in [*pyz.namelist(), "__init__.py"]),
                                  *(f"{info}/{name}" for name in ("METADATA", "RECORD", "WHEEL",
                                                                  "entry_points.txt", "licenses/LICENSE"))]
        metadata = whl.read(f"{info}/METADATA").decode().splitlines()
        for line in ("Metadata-Version: 2.4", "Name: frameledger", f"Version: {cli.VERSION}",
                     "Requires-Python: >=3.10", "License-Expression: MIT", "License-File: LICENSE"):
            assert line in metadata
        assert whl.read(f"{info}/licenses/LICENSE") == (ROOT / "LICENSE").read_bytes()
        assert whl.read(f"{info}/WHEEL") == (b"Wheel-Version: 1.0\nGenerator: frameledger scripts/build_release.py\n"
                                             b"Root-Is-Purelib: true\nTag: py3-none-any\n")
        assert whl.read(f"{info}/entry_points.txt") == b"[console_scripts]\nframeledger = frameledger:main\n"


def test_the_wheels_record_lists_every_file_with_its_hash_and_size(tmp_path):
    """pip does not check RECORD's hashes, so this does (Vestige, ExperiRays)."""
    import base64
    with zipfile.ZipFile(wheel(tmp_path, "v9.9.9")) as whl:
        [record_name] = [name for name in whl.namelist() if name.endswith(".dist-info/RECORD")]
        rows = [line.split(",") for line in whl.read(record_name).decode().splitlines()]
        assert [row[0] for row in rows] == sorted(set(whl.namelist()) - {record_name}) + [record_name]
        assert rows[-1] == [record_name, "", ""]
        for name, digest, size in rows[:-1]:
            data = whl.read(name)
            expected = base64.urlsafe_b64encode(hashlib.sha256(data).digest()).rstrip(b"=").decode()
            assert (digest, size) == (f"sha256={expected}", str(len(data))), name


def test_every_wheel_entry_is_stored_and_dated_1980(tmp_path):
    """Two builds land in one two-second zip slot, so comparing them cannot
    see a build-time date; the dates are checked here (Vestige, ExperiRays)."""
    with zipfile.ZipFile(wheel(tmp_path, "v9.9.9")) as whl:
        assert {(info.date_time, info.compress_type) for info in whl.infolist()} == {
            ((1980, 1, 1, 0, 0, 0), zipfile.ZIP_STORED)}


def test_a_candidate_wheel_has_its_number_and_a_rebuild_is_the_same_bytes(tmp_path):
    """The wheel's version is cli.VERSION whatever the tag's numbers say
    (release.yml checks they agree); a candidate's tag adds only its rc number."""
    import cli
    candidate = wheel(tmp_path / "rc", "v0.1.0-rc.2")
    assert candidate.name == f"frameledger-{cli.VERSION}rc2-py3-none-any.whl"
    assert wheel(tmp_path / "a", "v0.1.0").read_bytes() == wheel(tmp_path / "b", "v0.1.0").read_bytes()


@pytest.mark.parametrize("tag", ["v0.9.0-rc1", "v0.9.0-beta.1", "v0.9.0-rc.1.1", "v0.9.0-rc.01", "v0.9.0-rc.0"])
def test_a_prerelease_tag_that_is_not_rc_n_stops_the_build(tmp_path, tag):
    """release.yml makes any tag with a hyphen a pre-release, so a wheel built
    from one must be a PyPI pre-release too, or it takes the stable number
    for good (UT Ants, FLED-0043)."""
    done = subprocess.run([sys.executable, "-I", str(SCRIPT), str(tmp_path), tag], capture_output=True, text=True)
    assert done.returncode == 2
    assert tag in done.stderr
    assert not list(tmp_path.iterdir())


def test_importing_the_package_leaves_the_import_path_alone():
    """Only running frameledger puts its folder on the path (UT Ants, FLED-0043)."""
    code = (f"import sys; sys.path.insert(0, {str(ROOT / 'src')!r}); before = list(sys.path); "
            "import frameledger; print(sys.path == before)")
    done = subprocess.run([sys.executable, "-I", "-c", code], capture_output=True, text=True)
    assert done.stdout == "True\n", done.stderr


def test_pip_installs_the_wheel_as_a_frameledger_command(tmp_path):
    """Installed by pip into a fresh environment, with no network: the command
    runs by name and finds its kit and schemas, and `python -m frameledger`
    runs too."""
    import cli
    built = wheel(tmp_path / "dist", "v9.9.9")
    env = tmp_path / "env"
    made = subprocess.run([sys.executable, "-m", "venv", str(env)], capture_output=True, text=True)
    if made.returncode != 0 and "ensurepip" in made.stdout + made.stderr:
        pytest.skip("this Python cannot make a venv with pip (no ensurepip; Debian's python3-venv adds it)")
    assert made.returncode == 0, made.stdout + made.stderr
    # No ".exe" on Windows: CreateProcess adds it to a name that has none.
    bin_dir = env / ("Scripts" if sys.platform == "win32" else "bin")
    python = bin_dir / "python"
    install = subprocess.run([str(python), "-m", "pip", "install", "--quiet", "--no-index", "--no-deps", str(built)],
                             capture_output=True, text=True)
    assert install.returncode == 0, install.stdout + install.stderr
    version = subprocess.run([str(bin_dir / "frameledger"), "--version"], capture_output=True, text=True)
    assert version.stdout == f"frameledger {cli.VERSION}\n", version.stderr
    kit = subprocess.run([str(bin_dir / "frameledger"), "kit", str(tmp_path / "kit")], capture_output=True, text=True)
    assert kit.returncode == 0, kit.stderr
    assert (tmp_path / "kit" / "basic.csv").read_bytes() == (ROOT / "src/frameledger/kit/basic.csv").read_bytes()
    schema = subprocess.run([str(bin_dir / "frameledger"), "schema", "check"], capture_output=True)
    assert schema.stdout == (ROOT / "src/frameledger/schemas/check.schema.json").read_bytes(), schema.stderr
    selftest = subprocess.run([str(python), "-I", "-m", "frameledger", "--selftest"], capture_output=True, text=True)
    assert selftest.returncode == 0, selftest.stdout + selftest.stderr


def test_only_the_linux_launcher_runs_and_the_windows_one_has_crlf(tmp_path):
    archive, _ = build(tmp_path, "v9.9.9")
    with zipfile.ZipFile(archive) as zf:
        modes = {info.filename: info.external_attr >> 16 for info in zf.infolist()}
        cmd = zf.read("frameledger.cmd")
    assert modes.pop("frameledger") == 0o100755
    assert set(modes.values()) == {0o100644}
    assert cmd.count(b"\r\n") == cmd.count(b"\n") > 0


def on_path(tmp_path, launcher):
    """A runner for `frameledger ARGS` from a PATH holding only a symlink to
    `launcher`, as the README puts it, and this Python as python3."""
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    (bin_dir / "frameledger").symlink_to(launcher)
    (bin_dir / "python3").symlink_to(sys.executable)  # this Python, not the machine's
    env = {"PATH": f"{bin_dir}:/usr/bin:/bin"}
    return lambda *args: subprocess.run(["frameledger", *args], capture_output=True, text=True, env=env,
                                        cwd=tmp_path)


@pytest.mark.skipif(sys.platform == "win32", reason="the POSIX launcher")
def test_the_launcher_runs_by_name_through_a_symlink(tmp_path):
    """It finds the .pyz beside the real file, passes each argument whole and
    returns the analyser's exit."""
    archive, _ = build(tmp_path / "dist", "v9.9.9")
    unpacked = tmp_path / "frameledger"
    with zipfile.ZipFile(archive) as zf:
        zf.extractall(unpacked)
    (unpacked / "frameledger").chmod(0o755)  # extractall drops the mode, as python -m zipfile -e does
    run = on_path(tmp_path, Path("..") / "frameledger" / "frameledger")

    version = run("--version")
    assert version.returncode == 0, version.stderr
    assert version.stdout.startswith("frameledger ")
    direct = subprocess.run([sys.executable, "-I", str(unpacked / "frameledger.pyz"), "check", "no such run.csv"],
                            capture_output=True, text=True, cwd=tmp_path)
    launched = run("check", "no such run.csv")
    assert direct.returncode != 0
    assert (launched.returncode, launched.stdout, launched.stderr) == (direct.returncode, direct.stdout,
                                                                       direct.stderr)


@pytest.mark.skipif(sys.platform == "win32", reason="the POSIX launcher")
def test_the_launcher_runs_a_source_checkout(tmp_path):
    """With no .pyz beside it, the launcher in launcher/ runs src/frameledger."""
    run = on_path(tmp_path, ROOT / "launcher" / "frameledger")
    expected = subprocess.run([sys.executable, "-I", str(ROOT / "src" / "frameledger"), "--version"],
                              capture_output=True, text=True, check=True).stdout
    launched = run("--version")
    assert (launched.returncode, launched.stdout) == (0, expected), launched.stderr


@pytest.mark.skipif(sys.platform == "win32", reason="the POSIX launcher")
def test_a_copied_launcher_says_it_cannot_find_the_analyser(tmp_path):
    """A copy, not a link, has no analyser beside it: a plain message and 128,
    which git bisect run cannot read as a verdict."""
    copy = tmp_path / "copied" / "frameledger"
    copy.parent.mkdir()
    copy.write_bytes((ROOT / "launcher" / "frameledger").read_bytes())
    copy.chmod(0o755)
    launched = on_path(tmp_path, copy)("--version")
    assert launched.returncode == 128
    assert launched.stdout == ""
    assert "no frameledger.pyz beside" in launched.stderr and "do not copy it" in launched.stderr


@pytest.mark.skipif(sys.platform == "win32", reason="the POSIX launcher")
def test_the_launcher_without_python_stops_a_bisect(tmp_path):
    for tool in ("dirname", "readlink"):
        (tmp_path / tool).symlink_to(shutil.which(tool))
    launched = subprocess.run([str(ROOT / "launcher" / "frameledger"), "bisect"], capture_output=True, text=True,
                              env={"PATH": str(tmp_path)})
    assert (launched.returncode, launched.stdout) == (128, "")
    assert "no python3 on PATH" in launched.stderr


@pytest.mark.skipif(sys.platform != "win32", reason="the Windows launcher")
def test_a_copied_windows_launcher_names_its_folder_whole(tmp_path):
    """A folder name holding `&` reaches the message whole; cmd runs no part
    of it as a command."""
    folder = tmp_path / "fled & test"
    folder.mkdir()
    copy = folder / "frameledger.cmd"
    copy.write_bytes((ROOT / "launcher" / "frameledger.cmd").read_bytes())
    launched = subprocess.run([str(copy), "--version"], capture_output=True, text=True)
    assert launched.returncode == 128
    assert str(folder) in launched.stderr and "keep the launcher beside it" in launched.stderr


def test_a_crlf_checkout_ships_the_same_windows_launcher(tmp_path):
    """A Windows checkout holds the .cmd with CRLF; the zip gets CRLF once, not CR CR LF."""
    build_release = load_script("build_release")
    lf = b"@echo off\nexit /b 0\n"
    checkout = tmp_path / "frameledger.cmd"
    checkout.write_bytes(lf.replace(b"\n", b"\r\n"))
    assert build_release.crlf(build_release.source_bytes(checkout)) == b"@echo off\r\nexit /b 0\r\n"


def test_notes_are_the_section_dated_or_not():
    candidate = f"**Theme:** Candidate.\n\n### Added\n\n- Thing. SHA256 `{HASH_A}`."
    assert release_notes.section(CHANGELOG, "0.2.0") == candidate
    assert release_notes.section(CHANGELOG, "0.1.0") == "### Fixed\n\n- Other thing."
    assert release_notes.section(CHANGELOG, "0.1") is None
    assert release_notes.section(CHANGELOG, "Unreleased") == ""


def test_notes_must_state_the_built_hash(tmp_path, monkeypatch, capsys):
    changelog = tmp_path / "CHANGELOG.md"
    changelog.write_text(CHANGELOG, encoding="utf-8")
    monkeypatch.setattr(release_notes, "CHANGELOG", changelog)
    assert release_notes.main(["0.2.0", "--sha256", HASH_A]) == 0
    assert capsys.readouterr().out.startswith("**Theme:** Candidate.")
    assert release_notes.main(["0.2.0", "--sha256", HASH_B]) == 1
    err = capsys.readouterr().err
    assert HASH_A in err and HASH_B in err
    assert release_notes.main(["0.1.0", "--sha256", HASH_B]) == 1
    assert "states none" in capsys.readouterr().err
    assert release_notes.main(["Unreleased"]) == 1
    assert release_notes.main(["0.2.0", "--sha", HASH_A]) == 2


def test_an_upper_case_hash_is_still_a_hash(tmp_path, monkeypatch, capsys):
    """Hex in either case is a SHA256: the built one matches in any case,
    and another one is still another one."""
    changelog = tmp_path / "CHANGELOG.md"
    monkeypatch.setattr(release_notes, "CHANGELOG", changelog)
    changelog.write_text(CHANGELOG.replace(HASH_A, HASH_A.upper()), encoding="utf-8")
    assert release_notes.main(["0.2.0", "--sha256", HASH_A]) == 0
    changelog.write_text(CHANGELOG.replace(f"`{HASH_A}`", f"`{HASH_A}`, `{'C' * 64}`"), encoding="utf-8")
    assert release_notes.main(["0.2.0", "--sha256", HASH_A]) == 1
    assert "C" * 64 in capsys.readouterr().err


@pytest.mark.parametrize("nested", ["sub/extra.py", "kit/extra.py", "kit/sub/case.json", "schemas/extra.py",
                                    "schemas/sub/check.schema.json"])
def test_a_module_in_a_subdirectory_stops_the_build(monkeypatch, nested):
    """The .pyz holds the flat analyser and the flat data of kit/ and
    schemas/; a nested module would go missing from it, and neither
    folder holds a module."""
    build_release = load_script("build_release")
    listed = f"cli.py\0kit/README.txt\0{nested}\0".encode()
    monkeypatch.setattr(build_release.subprocess, "run",
                        lambda *args, **kwargs: subprocess.CompletedProcess(args, 0, stdout=listed))
    with pytest.raises(SystemExit, match=nested):
        build_release.tracked_files()


# check-release.sh, run at bump time on POSIX, in a small repository that
# holds what it reads: this tree's scripts, analyser, headers, launchers and
# licence, and a CHANGELOG of one section.
TO_TAG = ["scripts/check-release.sh", "scripts/release-build.sh", "scripts/build_release.py",
          "scripts/release_notes.py", "scripts/local-ci.sh", "include/frameledger.h", "include/frameledger_gpu.h",
          "launcher/frameledger",
          "launcher/frameledger.cmd", "LICENSE"]


def git_env(**extra):
    """test_hooks.clean_env: without git's own variables and the user's settings."""
    return clean_env(**extra)


def in_tree(tree, *command):
    return subprocess.run(list(command), cwd=tree, capture_output=True, text=True, check=True, env=git_env())


def tag_ready(tmp_path, version, edit=None):
    """A repository where check-release.sh passes at VERSION: its CHANGELOG
    section states the archive's hash and its schemas are frozen. `edit(tree)`
    runs before the hash is taken and stays uncommitted."""
    tree = tmp_path / "tree"
    analyser = ROOT / "src" / "frameledger"
    tracked = in_tree(analyser, "git", "ls-files", "-z").stdout.split("\0")
    for name in [*TO_TAG, *(f"src/frameledger/{name}" for name in tracked if name)]:
        (tree / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / name, tree / name)
    cli = tree / "src" / "frameledger" / "cli.py"
    cli.write_text(re.sub(r'^VERSION = ".*"$', f'VERSION = "{version}"', cli.read_text(encoding="utf-8"),
                          count=1, flags=re.M), encoding="utf-8")
    frozen = tree / "tests" / "fixtures" / "schemas" / version
    frozen.mkdir(parents=True)
    for schema in (tree / "src" / "frameledger" / "schemas").glob("*.schema.json"):
        shutil.copy2(schema, frozen / schema.name)
    (frozen / "keys.json").write_text("{}\n", encoding="utf-8")
    (frozen.parent / "SHA256SUMS").write_text("".join(
        f"{hashlib.sha256(path.read_bytes()).hexdigest()}  {version}/{path.name}\n"
        for path in sorted(frozen.iterdir())), encoding="utf-8", newline="\n")
    in_tree(tree, "git", "init", "-q")
    in_tree(tree, "git", "add", "-A")
    in_tree(tree, "git", "-c", "user.name=test", "-c", "user.email=test@example.invalid", "commit", "-q",
            "--no-verify", "-m", "ready")
    if edit:
        edit(tree)
    built = in_tree(tree, sys.executable, "-I", "scripts/build_release.py", str(tmp_path / "out"), "check")
    sha = built.stdout.split()[-1]
    (tree / "CHANGELOG.md").write_text(f"# Changelog\n\n## [{version}]\n\n- The archive. SHA256 `{sha}`.\n",
                                       encoding="utf-8")
    in_tree(tree, "git", "add", "CHANGELOG.md")
    in_tree(tree, "git", "-c", "user.name=test", "-c", "user.email=test@example.invalid", "commit", "-q",
            "--no-verify", "-m", "notes")
    return tree


def check_release(tree, tmp_path, *command):
    """Run check-release.sh, or COMMAND, with a uvx that logs its arguments
    and runs this Python; return the run and the logged calls."""
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir(exist_ok=True)
    uvx = bin_dir / "uvx"
    uvx.write_text('#!/usr/bin/env bash\nprintf \'%s\\n\' "$*" >> "$UVX_LOG"\n'
                   'while [[ $1 != -- ]]; do shift; done\nshift\n[[ $1 == python ]] && shift\n'
                   'exec "$TEST_PYTHON" "$@"\n')
    uvx.chmod(0o755)
    log = tmp_path / "uvx.log"
    command = command or ("scripts/check-release.sh",)
    done = subprocess.run(["bash", *command], cwd=tree, capture_output=True, text=True,
                          env=git_env(PATH=f"{bin_dir}:{os.environ['PATH']}", UVX_LOG=str(log),
                                      TEST_PYTHON=sys.executable))
    return done, log.read_text().splitlines() if log.exists() else []


@pytest.mark.skipif(sys.platform == "win32", reason="local-ci.sh is bash; the pre-push hook runs it on POSIX")
def test_the_gate_refuses_an_argument_it_does_not_know(tmp_path):
    """A mistyped flag, such as --doc for --docs, is exit 2 before any
    check runs; it must not run the whole gate as though nothing was
    asked (FLED-0097). The uvx on PATH only logs, so a check that starts
    is seen."""
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    uvx = bin_dir / "uvx"
    uvx.write_text('#!/usr/bin/env bash\nprintf \'%s\\n\' "$*" >> "$UVX_LOG"\nexit 1\n')
    uvx.chmod(0o755)
    log = tmp_path / "uvx.log"
    done = subprocess.run(["bash", str(ROOT / "scripts" / "local-ci.sh"), "--doc"], capture_output=True,
                          text=True, env={**os.environ, "PATH": f"{bin_dir}:{os.environ['PATH']}",
                                          "UVX_LOG": str(log), "CI": "true"})
    assert done.returncode == 2, done.stderr
    assert "--doc" in done.stderr
    assert not log.exists()


def gate_pin(flag):
    return subprocess.run(["bash", str(ROOT / "scripts" / "local-ci.sh"), flag], capture_output=True, text=True,
                          check=True).stdout.strip()


@pytest.mark.skipif(sys.platform == "win32", reason="check-release.sh runs at bump time, on POSIX")
def test_check_release_builds_under_the_gates_python(tmp_path):
    """The hash it checks is built as release.yml builds it: the pinned uv
    and Python, never whatever python3 is on PATH."""
    done, calls = check_release(tag_ready(tmp_path, "9.9.9"), tmp_path)
    assert done.returncode == 0, done.stderr
    assert len(calls) == 4  # the build, the notes, the archive's --version and --selftest
    for call in calls:
        assert f"uv@{gate_pin('--uv-version')} " in call and f"--python {gate_pin('--python-version')} " in call
    assert "uncommitted" not in done.stdout


@pytest.mark.skipif(sys.platform == "win32", reason="check-release.sh runs at bump time, on POSIX")
def test_check_release_names_an_uncommitted_launcher(tmp_path):
    """A launcher goes into the archive, so an uncommitted edit to one is named."""
    def edit(tree):
        with (tree / "launcher" / "frameledger").open("a", encoding="utf-8") as launcher:
            launcher.write("# edited\n")
    done, _ = check_release(tag_ready(tmp_path, "9.9.9", edit), tmp_path)
    assert done.returncode == 0, done.stderr
    assert "launcher/frameledger" in done.stdout


@pytest.mark.skipif(sys.platform == "win32", reason="check-release.sh runs at bump time, on POSIX")
def test_check_release_names_an_uncommitted_script(tmp_path):
    """build_release.py makes the archive, so an uncommitted edit to it is named."""
    def edit(tree):
        with (tree / "scripts" / "build_release.py").open("a", encoding="utf-8") as script:
            script.write("# edited\n")
    done, _ = check_release(tag_ready(tmp_path, "9.9.9", edit), tmp_path)
    assert done.returncode == 0, done.stderr
    assert "scripts/build_release.py" in done.stdout


@pytest.mark.skipif(sys.platform == "win32", reason="check-release.sh runs at bump time, on POSIX")
@pytest.mark.parametrize("damage", ["no keys.json", "no sums line", "keys.json changed"])
def test_check_release_wants_the_whole_frozen_set(tmp_path, damage):
    tree = tag_ready(tmp_path, "9.9.9")
    schemas = tree / "tests" / "fixtures" / "schemas"
    if damage == "no keys.json":
        (schemas / "9.9.9" / "keys.json").unlink()
    elif damage == "no sums line":
        lines = (schemas / "SHA256SUMS").read_text(encoding="utf-8").splitlines(keepends=True)
        (schemas / "SHA256SUMS").write_text("".join(lines[1:]), encoding="utf-8")
    else:
        (schemas / "9.9.9" / "keys.json").write_text("[]\n", encoding="utf-8")
    done, _ = check_release(tree, tmp_path)
    assert done.returncode == 1
    assert "freeze_schemas.py" in done.stderr


@pytest.mark.skipif(sys.platform == "win32", reason="check-release.sh runs at bump time, on POSIX")
def test_check_release_refuses_a_schema_edited_after_the_freeze(tmp_path):
    def edit(tree):
        with next((tree / "src" / "frameledger" / "schemas").glob("*.schema.json")).open("a") as schema:
            schema.write("\n")
    done, _ = check_release(tag_ready(tmp_path, "9.9.9", edit), tmp_path)
    assert done.returncode == 1
    assert "is not the tree's" in done.stderr


@pytest.mark.skipif(sys.platform == "win32", reason="check-release.sh runs at bump time, on POSIX")
def test_check_release_refuses_a_suffixed_version(tmp_path):
    """release.yml wants the analyser to report the tag's plain triple, a
    candidate's too, so a VERSION with a suffix is refused before the tag."""
    done, _ = check_release(tag_ready(tmp_path, "9.9.9-rc.1"), tmp_path)
    assert done.returncode == 1
    assert "9.9.9-rc.1" in done.stderr


@pytest.mark.skipif(sys.platform == "win32", reason="check-release.sh runs at bump time, on POSIX")
def test_check_release_says_when_cli_py_has_no_version(tmp_path):
    tree = tag_ready(tmp_path, "9.9.9")
    cli = tree / "src" / "frameledger" / "cli.py"
    cli.write_text(re.sub(r"^VERSION = .*$", "", cli.read_text(encoding="utf-8"), flags=re.M), encoding="utf-8")
    done, calls = check_release(tree, tmp_path)
    assert done.returncode == 1
    assert "no VERSION line" in done.stderr
    assert calls == []


@pytest.mark.skipif(sys.platform == "win32", reason="release-build.sh runs in bash, as release.yml runs it")
def test_release_build_writes_the_notes_and_checks_the_version(tmp_path):
    """release-build.sh writes the version's section to OUTDIR/notes.md and
    prints the SHA256 alone; an analyser reporting another version than the
    one named stops it, after a section that states the right hash."""
    tree = tag_ready(tmp_path, "9.9.9")
    done, _ = check_release(tree, tmp_path, "scripts/release-build.sh", str(tmp_path / "good"), "check")
    assert done.returncode == 1 and "has no section" in done.stderr  # "check" names no version
    done, _ = check_release(tree, tmp_path, "scripts/release-build.sh", str(tmp_path / "good"), "v9.9.9-rc.1")
    assert done.returncode == 0, done.stderr
    assert re.fullmatch(r"[0-9a-f]{64}\n", done.stdout)
    assert f"SHA256 `{done.stdout.strip()}`" in (tmp_path / "good" / "notes.md").read_text(encoding="utf-8")
    # The section names 9.9.8 with this tree's hash; the analyser reports 9.9.9.
    changelog = tree / "CHANGELOG.md"
    changelog.write_text(changelog.read_text(encoding="utf-8").replace("[9.9.9]", "[9.9.8]"), encoding="utf-8")
    done, _ = check_release(tree, tmp_path, "scripts/release-build.sh", str(tmp_path / "wrong"), "check", "9.9.8")
    assert done.returncode == 1
    assert "check names 9.9.8, but the analyser reports 'frameledger 9.9.9'" in done.stderr


@pytest.mark.skipif(sys.platform == "win32", reason="release-build.sh runs in bash, as release.yml runs it")
@pytest.mark.parametrize("tag, version", [("v1.2.3", "1.2.3"), ("v1.2.3-rc.1", "1.2.3")])
def test_release_build_names_a_tags_version(tag, version):
    """A candidate's tag names the plain triple: the suffix is the tag's alone."""
    done = subprocess.run(["bash", str(ROOT / "scripts" / "release-build.sh"), "--version-of", tag],
                          capture_output=True, text=True, check=True)
    assert done.stdout == f"{version}\n"


@pytest.mark.skipif(sys.platform == "win32", reason="release-build.sh runs in bash, as release.yml runs it")
@pytest.mark.parametrize("args", [[], ["--version-of"], ["out"]])
def test_release_build_names_its_usage(args):
    done = subprocess.run(["bash", str(ROOT / "scripts" / "release-build.sh"), *args], capture_output=True, text=True)
    assert done.returncode == 2 and "usage: release-build.sh OUTDIR NAME [VERSION]" in done.stderr
