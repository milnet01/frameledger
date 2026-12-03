#!/usr/bin/env bash
# Builds the release archive into OUTDIR, checks that VERSION's CHANGELOG
# section states its SHA256, writes that section to OUTDIR/notes.md, and
# runs the archive: it must report VERSION and pass its self-test. Its
# standard output is the SHA256 alone; the rest goes to standard error.
# release.yml's check and release-files jobs and check-release.sh all
# build through it, so the three build and check alike.
#
#   release-build.sh OUTDIR NAME [VERSION]  NAME is the tag, or any name
#                                           for an untagged tree; VERSION
#                                           is the tag's when not given
#   release-build.sh --version-of TAG       the version a tag names
#
# A candidate's tag (v0.1.0-rc.1) names the plain triple: the suffix is
# the tag's alone. Every Python runs under the uv and Python the gate pins.
set -Eeuo pipefail
cd "$(dirname "$0")/.."

version_of() {
    local version=${1#v}
    echo "${version%%-*}"
}

usage="usage: release-build.sh OUTDIR NAME [VERSION], or release-build.sh --version-of TAG"
if [[ ${1-} == --version-of ]]; then
    [[ $# == 2 ]] || { echo "$usage" >&2; exit 2; }
    version_of "$2"
    exit 0
fi
[[ $# == 2 || $# == 3 ]] || { echo "$usage" >&2; exit 2; }
outdir=$1
name=$2
version=${3:-$(version_of "$name")}

uv_version=$(./scripts/local-ci.sh --uv-version)
python_version=$(./scripts/local-ci.sh --python-version)
py() {
    uvx "uv@$uv_version" run --quiet --no-project --managed-python --python "$python_version" -- "$@"
}

# The hash is build_release.py's last line. Windows prints CRLF.
sha=$(py python -I scripts/build_release.py "$outdir" "$name" | tail -n 1 | tr -d '\r')
echo "built $outdir/frameledger-$name.zip, SHA256 $sha" >&2
py python -I scripts/release_notes.py "$version" --sha256 "$sha" > "$outdir/notes.md"
reported=$(py python -I "$outdir/frameledger.pyz" --version | tr -d '\r')
echo "$reported" >&2
if [[ $reported != "frameledger $version" ]]; then
    echo "release-build: $name names $version, but the analyser reports '$reported'" >&2
    exit 1
fi
py python -I "$outdir/frameledger.pyz" --selftest >&2
echo "$sha"
