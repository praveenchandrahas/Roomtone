# Packaging and releases

Roomtone is packaged as `roomtone_<version>_all.deb` with the Software-Defined Home Theatre's shared
[packaging kit](https://github.com/praveenchandrahas/Software-Defined-Home-Theatre/tree/main/packaging/kit), like its
sibling projects. The release process is the umbrella's
[release process](https://github.com/praveenchandrahas/Software-Defined-Home-Theatre/blob/main/docs/release-process.md).
The repository also has a `pyproject.toml`, so `pipx install git+https://github.com/praveenchandrahas/Roomtone`
installs `autocal` and `autocal-web` (not published to PyPI).

## What the package holds

Defined in `packaging/deb.sh`, which the kit's `build-deb.sh` sources:

| Path | What |
|---|---|
| `/usr/lib/roomtone/autocal/`, `tools/`, `scripts/` | autocal, the kits, the measurement scripts |
| `/usr/lib/roomtone/gui/theater-ctld`, `web/*.html` | the daemon and its three pages (it finds them at `../web`) |
| `/usr/lib/roomtone/overlay/` | the mpv panel and its installer |
| `/usr/bin/theater-ctld` | a link to the daemon |
| `/usr/bin/autocal` | a launcher that sets `AUTOCAL_RUNS_DIR` (default `~/.local/share/roomtone/runs`), `SET_EQ=/usr/lib/linux-theater-dsp/set-eq.py` and `PYTHONDONTWRITEBYTECODE=1`, then runs `scripts/autocal` |
| `/usr/bin/roomtone-setup` | the per-user setup |
| `/usr/lib/systemd/user/theater-ctld.service` | the user unit |
| `/usr/share/doc/roomtone/` | `measurement.md`, `layouts.md` and autocal's `README.md` from this repository; `examples/` holds the author's microphone calibration file and `data/README.md` |
| `/usr/share/man/man1/` | `autocal.1`, `theater-ctld.1`, `roomtone-setup.1` |

Depends on `python3, python3-yaml, python3-numpy, python3-scipy, linux-theater-dsp (>= 0.1.0), pipewire-bin,
pulseaudio-utils, systemd`; recommends `python3-matplotlib, mpv`; suggests `python3-lupa`. **The package starts
nothing and writes nothing into a home folder**; `roomtone-setup` is the user's choice.

`docs/measurement.md` and `docs/layouts.md` are shipped as files: keep them at those paths, and keep them readable as
plain Markdown.

## Build it locally

```bash
git clone https://github.com/praveenchandrahas/Software-Defined-Home-Theatre ../Software-Defined-Home-Theatre
bash ../Software-Defined-Home-Theatre/packaging/kit/build-deb.sh --repo . --out dist   # dist/roomtone_<VERSION>_all.deb
```

The build is reproducible: file times are clamped to the last commit's time, owners are root, lists are sorted, the
compression is fixed.

The kit's hooks in this repository: `scripts/ci-test.sh` (the whole test suite) and `scripts/ci-smoke.sh` (the
installed package in a throwaway home: a simulated run, the daemon on loopback with a stub `eq`, and
`roomtone-setup --dry-run`). `packaging/deps.txt` names the package it depends on (`linux-theater-dsp v0.1.0`): CI
builds that from its `main`; checking a release downloads that tag.

## Cut a release

1. Set `VERSION` and add a `## [x.y.z] - YYYY-MM-DD` section to `CHANGELOG.md`. Say plainly what is untested.
2. Merge that through a pull request, with CI green.
3. Optionally run the whole release without publishing: `gh workflow run release --ref main -f dry_run=true`.
4. Tag `main` and push the tag:

    ```bash
    git tag -a vX.Y.Z -m "vX.Y.Z" && git push origin vX.Y.Z
    ```

`release.yml` runs CI again, checks that the tag, `VERSION` and the changelog agree, builds the package **twice and
compares** the bytes, writes `SHA256SUMS` and a source tarball, attests provenance, publishes a **pre-release**, and
installs the published `.deb` in a clean `ubuntu:24.04` to smoke-test it. It never publishes a release as *latest*:
promoting one is a manual step, after using it. linux-theater-dsp must be released first when Roomtone needs a newer
version of it.

## Check a release

```bash
gh release download vX.Y.Z -R praveenchandrahas/Roomtone -p 'roomtone_*_all.deb' -p SHA256SUMS
sha256sum -c SHA256SUMS --ignore-missing
gh attestation verify roomtone_X.Y.Z_all.deb -R praveenchandrahas/Roomtone
```

The attestation step is allowed to fail in the workflow; the release notes say whether it worked.
