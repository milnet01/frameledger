#!/usr/bin/env bash
# Is the tree ready to tag? The analyser's VERSION has a CHANGELOG section,
# the SHA256 that section states is the archive this tree builds, and the
# result schemas frozen for VERSION are the ones this tree ships.
# cut-release runs it after the bump (.claude/bump.json's post_check).
# The archive, its section and its self-test are scripts/release-build.sh's,
# which release.yml runs on the tag too. The frozen schemas are checked
# here alone, and uncommitted files only named. Exit 0 ready, 1 not.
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
outdir=$(mktemp -d)
trap 'rm -rf "$outdir"' EXIT
sha=$(./scripts/release-build.sh "$outdir" check "$version")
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
    # keys.json too, and each file's line in SHA256SUMS: a set cut short passes the loop above.
    if command -v sha256sum >/dev/null; then sum=(sha256sum); else sum=(shasum -a 256); fi
    for file in "$frozen"/*.schema.json "$frozen/keys.json"; do
        name=$version/$(basename "$file")
        if [[ ! -f $file ]] ||
            ! grep -qxF "$("${sum[@]}" "$file" | cut -d ' ' -f 1)  $name" tests/fixtures/schemas/SHA256SUMS; then
            echo "check-release: $file is missing, or SHA256SUMS does not hold its hash; the set is not whole, so" \
                 "delete it and run scripts/freeze_schemas.py" >&2
            exit 1
        fi
    done
    echo "check-release: $frozen holds this tree's result schemas"
fi
# The archive is built from the working tree, so name any uncommitted file
# that went into the hash or the checks above. At bump time that is the
# VERSION edit, the CHANGELOG section and the frozen schemas; anything
# else will not be in the tag, and release.yml will then fail on it.
uncommitted=$(git status --short -- src include launcher LICENSE scripts CHANGELOG.md tests/fixtures/schemas)
[[ -z $uncommitted ]] || printf 'check-release: built from uncommitted files:\n%s\n' "$uncommitted"
