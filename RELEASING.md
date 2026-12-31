# Releasing

Finished work is published as MAJOR.MINOR versions: 1.1, 1.2, 1.3, then 2.1, 2.2. There is no 1.0 or x.0.

## What agents should do

1. Keep each finished change on its own branch and pull request.
2. Bump the version on that branch before asking for review.
3. Put the version in the PR title, for example `v1.2 Album Studio`.
4. Do not merge, tag, or create a GitHub Release. The release workflow publishes only after the change lands on `main`.

## Bump the version

Next minor, which is the usual case:

```bash
python3 scripts/bump_version.py --minor --title "Short title" --note "What landed"
```

Start the next major by hand when the owner asks for it:

```bash
python3 scripts/bump_version.py --major --title "Short title" --note "What landed"
```

`--major` turns 1.4 into 2.1. A major bump is never automatic.

## What the release workflow does

When `main` changes, `.github/workflows/release.yml`:

1. Reads `VERSION`.
2. Skips if tag `vMAJOR.MINOR` already exists.
3. Fails if `VERSION` was not bumped above the latest release.
4. Creates the tag and a GitHub Release with notes from that version's `CHANGELOG.md` section.
5. Attaches a source zip and `Install Studio Forge.command`.
