# frameledger

<img src="assets/frameledger-icon.svg" width="96" height="96" alt="">

> Finds what slows a game engine's frames: one run-file format and one
> analyser, shared by the [Vestige](https://github.com/milnet01/Vestige),
> [UT Ants](https://github.com/milnet01/UT_Ants) and
> [DOOM Ants](https://github.com/milnet01/DOOM_Ants) engines.

A game draws many still pictures a second, called frames. When some take
too long, the game stutters. frameledger is a command-line tool that
helps find out why. The game engine writes down how long each frame, and
each step of drawing it, took. frameledger reads that file and says
where the time went, whether the game held its frame rate, and whether
a new build got slower than the old one.

It is for people who build games or game engines. An engine must first
be taught to write the file, called a run file; the
[guide](docs/guide.md) shows how. frameledger can also convert a
recording made with
[PresentMon](https://github.com/GameTechDev/PresentMon), a free
frame-timing tool for Windows. That needs no change to the game, but
times whole frames only, not the steps in them.

To get it, with Python 3.10 or newer and
[pipx](https://pipx.pypa.io/), run `pipx install frameledger`.
[Install](#install) has the other ways, and the
[quick start](docs/guide.md#quick-start) leads to a first report. It is
free and open source.

The three engines named above are the maintainer's own. frameledger
needs none of them: any program that writes the run-file format works.

## Status

The run-file format is agreed
([spec](docs/specs/FLED-0001-run-file-format.md)). From 0.8.0 a file
that a release reads is read the same by every later release
([the promise](docs/specs/FLED-0040-format-stability-promise.md)).
These commands are built:

- `check` says whether a run file meets the format.
- `report` says where one run's frame time went, and how evenly its
  frames were paced. `--html PAGE` also writes one web page showing the
  run as a graph, with its slowest frames marked.
- `floor` says whether a run held a set frame rate.
- `compare` says whether a new build's runs got slower than an old
  build's, measure by measure, memory included.
- `bisect` gives `git bisect run` a good, bad or skip verdict for one
  commit's runs.
- `budget` says whether any pass, or a frame's whole CPU or GPU span, went
  over its time budget.
- `alternate` runs an old and a new build in turn, then compares them.
- `survey` ranks many runs by their 99th-percentile frame time, and
  flags those with a frame over the budget you give it, as `--fps N` or
  `--budget-ms B`.
- `import presentmon` turns a PresentMon capture into a run file.
- `kit` writes the files that prove a writer (any code that writes run
  files) made from the spec alone, checked with `check --expect` and
  `check --strict`.

Built since 0.9.0, and in the next release:

- `quiet` says whether the graphics card is idle enough to start a
  timed run, and names the programs keeping it busy. It needs Linux
  and an AMD card.
- `explain` names what took longer than usual on a run's slow
  frames, such as shadows or an upload, and the events on them, then
  what most of those frames have in common.

The [roadmap](ROADMAP.md) lists what comes next.

## Install

From 0.9.0, the analyser is also on PyPI. It needs Python 3.10 or
newer, and installs with [pipx](https://pipx.pypa.io/). If you have no
pipx, install it first: `sudo apt install pipx` on Debian and Ubuntu,
`sudo dnf install pipx` on Fedora, or `brew install pipx` on macOS.
On Windows, `py -m pip install --user pipx` installs it, and each
`pipx` command below runs as `py -m pipx`. Then:

```sh
pipx install frameledger
pipx ensurepath
```

`pipx ensurepath` puts pipx's folder, `~/.local/bin`, on your PATH.
Open a new terminal, and `frameledger --version` checks it worked.

Inside a virtual environment, `python3 -m pip install frameledger` does
the same, while that environment is active. Many Linux systems refuse a
pip install outside one. Make one with `python3 -m venv venv`, and run
`. venv/bin/activate` (`venv\Scripts\activate` on Windows) in each
new terminal. Debian and Ubuntu need
`sudo apt install python3-venv` first.

PyPI has final releases only; candidates are in the release zip. The
package holds the analyser only. The writer header is in the release
zip below, which is also one file with one hash to pin.

### The release zip

Download `frameledger-v<version>.zip` from the
[releases page](https://github.com/milnet01/frameledger/releases), and
check its SHA256 against the one in that release's notes:
`sha256sum` on Linux, `shasum -a 256` on macOS, or
`Get-FileHash <zip file>` in PowerShell on Windows prints it. It
holds:

- `frameledger.pyz` — the analyser. It needs Python 3.10 or newer and
  nothing else.
- `frameledger` and `frameledger.cmd` — launchers that run it by name,
  on Linux and macOS and on Windows.
- `include/frameledger.h` — the optional writer, one header for C and
  C++.
- `include/frameledger_gpu.h` — optional, on Linux: measures other
  programs' GPU use during a run, for the header. Releases up to
  0.9.0 have none.
- `schemas/` — the JSON Schema of each command's `--json` result.
- `LICENSE`.

`frameledger.zip` on the latest release is the same bytes under a name
that does not change, so a Linux or macOS terminal can fetch it with
curl (`sudo apt install curl` on a system without it):

```sh
curl -fLO https://github.com/milnet01/frameledger/releases/latest/download/frameledger.zip
```

The commands below call the zip `frameledger.zip`; use the name you
downloaded.

To unpack it without `unzip`, which minimal Linux images leave out,
use Python itself:

```sh
python3 -m zipfile -e frameledger.zip frameledger
```

On Windows, PowerShell unpacks it:

```powershell
Expand-Archive frameledger.zip frameledger
```

#### Run it by name

Put the launcher on your PATH, and `frameledger report run.csv` works
from any folder.

On Linux or macOS, make the launcher runnable, then link it into a folder on
your PATH. Python's unpacker does not keep the runnable mark, so the
first line is needed after it:

```sh
chmod +x frameledger/frameledger
mkdir -p ~/.local/bin
ln -s "$PWD/frameledger/frameledger" ~/.local/bin/frameledger
export PATH="$HOME/.local/bin:$PATH"
```

The last line puts the folder on PATH in this terminal only. To keep
it, add that line to your shell's startup file: `~/.zshrc` on macOS,
`~/.bashrc` on most Linux systems.

On Windows, add the unpacked folder to your account's PATH from
PowerShell, then open a new terminal:

```powershell
$dir = "C:\tools\frameledger"   # the folder you unpacked into
[Environment]::SetEnvironmentVariable("Path", [Environment]::GetEnvironmentVariable("Path", "User") + ";$dir", "User")
```

The Windows launcher uses the `py` launcher when it is installed, and
`python` otherwise. Exit 9009 means it found no real Python, or no
analyser beside it; the message says which. Ctrl+C stops the analyser,
then `cmd` asks "Terminate batch job (Y/N)?"; either answer is fine.
`cmd` may split an argument holding `&`, `|`, `<`, `>` or `^`, so keep
those characters out of run file names.

Link the launcher rather than copying it: a copy cannot find the
analyser, and says so.

`frameledger --version` checks it worked. A script can also call the
launcher by its path, such as `tools/frameledger/frameledger`, with
nothing on PATH.

A source checkout has the same launcher in `launcher/`. With no
`frameledger.pyz` beside it, it runs `src/frameledger`, so linking
`launcher/frameledger` from a checkout, or putting `launcher` on the
Windows PATH, runs the code in that checkout.

## Usage

Install the analyser from PyPI (from 0.9.0) or from the release zip,
which also holds its launchers (see Install). An engine that keeps
only the header in its own repository must still install it one of
those ways.

Each command reads run files, which an engine writes. The
[guide's quick start](docs/guide.md#quick-start) gives a `run.csv` to
try, and [Making run files](docs/guide.md#making-run-files) says how an
engine writes them. The commands below show each one's form. On that
`run.csv`, `check` and `report` give a full answer; the rest need
longer runs, more runs, or files of your own, which the guide shows.
`--selftest` needs no file.

```sh
frameledger check run.csv
frameledger report run.csv
frameledger report run.csv --html run.html --fps 60
frameledger floor run.csv --fps 60
frameledger compare --old a1.csv a2.csv a3.csv --new b1.csv b2.csv b3.csv
frameledger alternate --old './old/engine --frame-log={run}' --new './new/engine --frame-log={run}' --out ab
frameledger bisect --tested run.csv --measure gpu/opaque --kind view --bad-above 12
frameledger budget run.csv --budgets budgets.csv
frameledger --selftest
```

`bisect` names a measure as `CATEGORY/NAME`, a row's category and
name, such as `gpu/opaque` or `frame/wall`. `--kind` names a segment
kind, the part of a row's `segment` before the colon, such as `view`
([the guide's Rows](docs/guide.md#rows)). `--selftest` runs the
analyser's own checks on samples it carries, and exits 0 when they
pass: run it once after installing, or on a new machine.

Without the launcher, `python3 -I frameledger.pyz` runs the same
commands; on Windows, `py -I frameledger.pyz` or `python -I
frameledger.pyz`. Every command takes `--json`,
and `--markdown` for results to paste into a pull request or a note.
`frameledger schema COMMAND` prints the JSON Schema of that command's
`--json` result, for a script that reads it; the release zip holds
the same files under `schemas/`. Releases up to 0.7.0 have none.
The spec lists the flags and exit codes:
[check, report and floor](docs/specs/FLED-0001-run-file-format.md#47-the-010-commands),
[compare](docs/specs/FLED-0001-run-file-format.md#410-comparing-labelled-sets-of-runs),
[alternate](docs/specs/FLED-0001-run-file-format.md#415-alternating-runs),
[variants against one base](docs/specs/FLED-0001-run-file-format.md#416-variants-against-one-base),
[what a setting costs as it goes up](docs/specs/FLED-0001-run-file-format.md#425-cost-as-one-setting-changes),
[one answer over many scenes](docs/specs/FLED-0001-run-file-format.md#427-one-answer-from-pairs-of-runs),
[a saved baseline](docs/specs/FLED-0001-run-file-format.md#417-a-saved-baseline),
[bisect](docs/specs/FLED-0001-run-file-format.md#411-bisect-verdicts),
[budget](docs/specs/FLED-0001-run-file-format.md#412-pass-budgets) and
[survey](docs/specs/FLED-0001-run-file-format.md#413-surveying-many-runs).

The [guide](docs/guide.md) shows how to read each result, and how to
compare two builds, variants of one build, or a saved baseline, what
a setting costs as it goes up, and two builds over many scenes.

## Working on it

After cloning, run `./scripts/setup-hooks.sh` once. It turns on the
commit checks, which git does not copy with a clone. They do not run
the gate, `./scripts/local-ci.sh`, before a push: run it yourself, as
[CONTRIBUTING.md](CONTRIBUTING.md#build-and-test) says.

To ask for help, report a bug or send a change, see
[CONTRIBUTING.md](CONTRIBUTING.md). Report a security hole as
[SECURITY.md](SECURITY.md) says, never in a public issue.

## Documentation

| | |
|---|---|
| [docs/guide.md](docs/guide.md) | From nothing to a first report, and how to read each result |
| [ROADMAP.md](ROADMAP.md) | What is planned, in progress and shipped |
| [CHANGELOG.md](CHANGELOG.md) | What shipped, when |
| [docs/support-policy.md](docs/support-policy.md) | Which release gets fixes, what it runs on, and how a thing is retired |
| [docs/discovery.md](docs/discovery.md) | What this is for, and how we would know it works |
| [docs/design.md](docs/design.md) | The shape — the parts, and what may touch what |
| [docs/decisions/](docs/decisions/) | Why a close call went the way it did |
| [docs/specs/](docs/specs/) | The contract for one feature, where one was needed |

Paths starting `~/.claude/` point at the author's own workflow standards.
They live on the author's machine and are not published; you can skip them.

## License

[MIT](LICENSE).
