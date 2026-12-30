# CachyWin build of Helium for Windows

Unofficial. `main` mirrors [imputnet/helium-windows](https://github.com/imputnet/helium-windows); this branch (`cachy`) adds only:

- `patches/cachywin/`: three patches (back/forward cache of one page, tabs discarded after 15 minutes at maximum Memory Saver, at most 4
  renderer processes before sharing on PCs with 8 GB of RAM or less);
- `cachywin/`: overlay, patch check and tests;
- `.github/workflows/cachy-*.yml`: daily check, build, release.

Official files are never edited by hand. `cachywin/overlay.sh <tag>` takes an official tag, adds our files and appends `series.add` to
`patches/series`. Builds are x64 only, unsigned, without the internal updater and without a Widevine VMP signature. Runbook: `docs/HELIUM_BUILD.md` in
[windows-linuxporn](https://github.com/daubog44/windows-linuxporn). Problems with these builds are ours: please do not report them to Helium.
