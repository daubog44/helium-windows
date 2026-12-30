#!/usr/bin/env python3
"""Fast check (about a minute, no Chromium checkout): do the CachyWin patches still apply?

Downloads only the files our patches touch, applies every Helium patch section for those files in series order with the
same options as the real build, then ours. Stops at the first failure."""
import concurrent.futures as cf
import re
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HC = ROOT / 'helium-chromium'
# What must be in the patched files: a patch can apply and still land in the wrong place
EXPECT = {
    'content/browser/back_forward_cache/back_forward_cache_impl.cc': r'&kBackForwardCacheSize, "cache_size", 1\}',
    'chrome/browser/performance_manager/policies/memory_saver_mode_policy.cc':
        r'kAggressive:\s+if \(base::FeatureList::IsEnabled\(features::kMemorySaverFastDiscard\)\)',
    'content/browser/renderer_host/render_process_host_impl.cc': r'max_count = std::min\(max_count, kLowRamRendererProcessCount\)',
}


def series(folder):
    lines = (folder / 'series').read_text(encoding='utf-8').splitlines()
    return [folder / l.split(' #')[0].strip() for l in lines if l.strip() and not l.startswith('#')]


def sections(patch):
    """(file, text) for every file section of a unified diff"""
    for part in re.split(r'(?m)^(?=--- (?:a/|/dev/null))', patch.read_bytes().decode('utf-8')):
        m = re.search(r'(?m)^\+\+\+ b/(\S+)', part)
        if m:
            yield m[1], part


def main():
    version = (HC / 'chromium_version.txt').read_text(encoding='utf-8').strip()
    ours = [p for p in series(ROOT / 'patches') if p.parent.name == 'cachywin']
    if len(ours) != 3:
        sys.exit(f'expected 3 CachyWin patches in the series, found {len(ours)}')
    targets = {f for p in ours for f, _ in sections(p)}

    with tempfile.TemporaryDirectory() as tmp:
        tree = Path(tmp)

        def fetch(name):
            local = HC / 'chromium' / name
            url = f'https://raw.githubusercontent.com/chromium/chromium/{version}/{name}'
            data = local.read_bytes() if local.is_file() else urllib.request.urlopen(url, timeout=60).read()
            dst = tree / name
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_bytes(data)

        with cf.ThreadPoolExecutor(8) as pool:
            list(pool.map(fetch, targets))
        print(f'Chromium {version}: {len(targets)} files')

        for patch in series(HC / 'patches') + series(ROOT / 'patches'):
            text = ''.join(t for f, t in sections(patch) if f in targets)
            if not text:
                continue
            r = subprocess.run(['patch', '-p1', '--ignore-whitespace', '--no-backup-if-mismatch', '--forward', '-d', tmp],
                               input=text.encode(), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, check=False)
            out = r.stdout.decode(errors='replace')
            mine = patch in ours
            print(f"{'CACHY ' if mine else 'helium'} {patch.name}: {'ok' if r.returncode == 0 else 'FAILED'}")
            if r.returncode or 'fuzz' in out or 'offset' in out:
                print(out)
            if r.returncode:
                sys.exit(f'{patch.name} does not apply to Chromium {version}')
            if mine and 'fuzz' in out:
                print(f'::warning::{patch.name} applied with fuzz on Chromium {version}: refresh it')

        for name, rx in EXPECT.items():
            if not re.search(rx, (tree / name).read_text(encoding='utf-8')):
                sys.exit(f'{name}: patched code not found')
    print('PATCHES_OK')


if __name__ == '__main__':
    main()
