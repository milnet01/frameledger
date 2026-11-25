#!/usr/bin/env bash
# Is the tree ready to tag? The analyser's VERSION has a CHANGELOG section,
# the SHA256 that section states is the archive this tree builds, and the
# result schemas frozen for VERSION are the ones this tree ships.
# cut-release runs it after the bump (.claude/bump.json's post_check).
# On the tag, release.yml repeats only the CHANGELOG section and its hash,
# and checks the analyser's version is the tag's. The frozen schemas are
# checked here alone, and uncommitted files only named. Exit 0 ready, 1 not.
set -Eeuo pipefail
cd "$(dirname "$0")/.."

version=$(sed -n 's/^VERSION = "\(.*\)"$/\1/p' src/frameledger/cli.py)
if [[ -z $version ]]; then
    echo "check-release: no VERSION line found in src/frameledger/cli.py" >&2
    exit 1
fi
# release.yml wants the analyser to report the tag's plain triple, a
# candidate's (v0.1.0-rc.1) too: the suffix is the tag's alone.
if [[ ! $version =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]]; then
    echo "check-release: VERSION is $version; it must be a plain triple, since a candidate's suffix goes on the tag only" >&2
    exit 1
fi
# The pinned uv and Python release.yml builds with, so the hash checked
# here is the one the tag will check.
py() {
    uvx "uv@$(./scripts/local-ci.sh --uv-version)" run --quiet --no-project --managed-python \
        --python "$(./scripts/local-ci.sh --python-version)" -- "$@"
}
outdir=$(mktemp -d)
trap 'rm -rf "$outdir"' EXIT
sha=$(py python -I scripts/build_release.py "$outdir" check | tail -n 1)
py python -I scripts/release_notes.py "$version" --sha256 "$sha" >/dev/null
echo "check-release: $version section states this tree's archive, SHA256 $sha"
# FLED-0041 § 4.7: a release's schemas are frozen as shipped, so later
# releases are held to what scripts really got.
frozen=tests/fixtures/schemas/$version
first_frozen=0.8.0  # tests/test_schemas.py's FIRST_FROZEN: no earlier release owes a frozen set
if [[ $(printf '%s\n' "$first_frozen" "$version" | sort -V | head -n 1) == "$first_frozen" ]]; then
    for schema in src/frameledger/schemas/*.schema.json; do
        if ! cmp -s "$schema" "$frozen/$(basename "$schema")"; then
            echo "check-release: $frozen/$(basename "$schema") is not the tree's; run scripts/freeze_schemas.py" \
                 "as the last change before the tag, and never change a frozen set after it" >&2
            exit 1
        fi
    done
    echo "check-release: $frozen holds this tree's result schemas"
fi
# The archive is built from the working tree, so name any uncommitted file
# that went into the hash. At bump time that is the VERSION edit; anything
# else will not be in the tag, and release.yml will then fail on it.
uncommitted=$(git status --short -- src include launcher LICENSE)
[[ -z $uncommitted ]] || printf 'check-release: built from uncommitted files:\n%s\n' "$uncommitted"
