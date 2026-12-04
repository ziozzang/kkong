#!/usr/bin/env python3
"""Build the 2026-12-04 patched OpenResty source archive.

Starts from the reviewed 2026-11-19 archive (nginx 1.31.9 in the fork's
openresty-1.29.2.3 layout), applies the public nginx 1.31.9 -> 1.31.10 delta and
swaps the updated Lua modules from OpenResty 1.31.9.1.
Run from the repository root. Kong's own source patches are applied by Bazel.
"""
import hashlib
import pathlib
import shutil
import subprocess
import sys
import tarfile
import tempfile
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[2]
SOURCES = {
    'nginx-1.31.9.tar.gz': ('https://nginx.org/download/nginx-1.31.9.tar.gz', 'a11c5eeee2e257f4478f0e649f84b0040787d277d2d3e5233952aa6b6dcb80ad'),
    'nginx-1.31.10.tar.gz': ('https://nginx.org/download/nginx-1.31.10.tar.gz', 'a9b690957fca84abdae8a9b52d66b1bb459282d7f01fe4b94b498ed8e977bdb3'),
    'openresty-1.31.9.1.tar.gz': ('https://openresty.org/download/openresty-1.31.9.1.tar.gz', '71d49935bdc186dafc1f4b0a8ba44dba1bf4abc8ca52d4621f2039ec8fdcc95f'),
}
BASE = ROOT / 'vendor/openresty/openresty-1.29.2.3-nginx-1.31.9-sec20261119.tar.gz'

MODULES = {
    'LuaJIT-2.1-20261023': 'LuaJIT-2.1-20261117',
    'ngx_lua-0.10.32rc7': 'ngx_lua-0.10.32rc8',
    'ngx_stream_lua-0.0.20rc3': 'ngx_stream_lua-0.0.20rc4',
    'lua-resty-core-0.1.35rc2': 'lua-resty-core-0.1.35rc3',
    'lua-resty-dns-0.23': 'lua-resty-dns-0.24',
}


def run(*args, **kwargs):
    return subprocess.run(args, check=True, **kwargs)


def main():
    (ROOT / '.work').mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=ROOT / '.work', prefix='repack-') as temp:
        work = pathlib.Path(temp)
        for filename, (url, digest) in SOURCES.items():
            cached = ROOT / '.work/check20261204' / filename
            if cached.exists() and hashlib.sha256(cached.read_bytes()).hexdigest() == digest:
                data = cached.read_bytes()
            else:
                data = urllib.request.urlopen(url, timeout=120).read()
            if hashlib.sha256(data).hexdigest() != digest:
                raise RuntimeError('SHA-256 mismatch: ' + filename)
            archive = work / filename
            archive.write_bytes(data)
            with tarfile.open(archive) as tf:
                tf.extractall(work, filter='data')
        # The base archive must be the committed one (no local edits).
        run('git', '-C', str(ROOT), 'diff', '--quiet', 'HEAD', '--', str(BASE.relative_to(ROOT)))
        with tarfile.open(BASE) as tf:
            tf.extractall(work, filter='data')
        tree = work / 'openresty-1.29.2.3'
        nginx = tree / 'bundle/nginx-1.29.2'
        delta = subprocess.run(['diff', '-ruN', 'nginx-1.31.9', 'nginx-1.31.10'], cwd=work, capture_output=True)
        if delta.returncode != 1:
            raise RuntimeError('Expected nginx source changes')
        header = nginx / 'src/core/nginx.h'
        fork_header = header.read_text()
        header.write_text((work / 'nginx-1.31.9/src/core/nginx.h').read_text())
        run('patch', '--batch', '-p1', '-d', str(nginx), input=delta.stdout)
        header.write_text(fork_header.replace('1031009', '1031010').replace('1.31.9', '1.31.10'))
        for path in tree.rglob('*'):
            if path.suffix in ('.orig', '.rej'):
                raise RuntimeError('Leftover patch file: ' + str(path))
        new = work / 'openresty-1.31.9.1/bundle'
        for old_name, new_name in MODULES.items():
            shutil.rmtree(tree / 'bundle' / old_name)
            shutil.copytree(new / new_name, tree / 'bundle' / new_name)
        configure = tree / 'configure'
        text = configure.read_text()
        for old_name, new_name in MODULES.items():
            text = text.replace(old_name, new_name)
        configure.write_text(text)
        shutil.copyfile(ROOT / 'security/20261204/SECURITY-SOURCES.txt', tree / 'SECURITY-SOURCES.txt')
        for directory in (p for p in tree.rglob('*') if p.is_dir()):
            directory.chmod(0o755)
        tree.chmod(0o755)
        target = pathlib.Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else ROOT / 'vendor/openresty/openresty-1.29.2.3-nginx-1.31.10-sec20261204.tar.gz'
        run('tar', '--sort=name', '--mtime=2026-12-04 00:00:00Z', '--owner=0', '--group=0', '--numeric-owner', '-czf', str(target), '-C', str(work), tree.name)
        print(hashlib.sha256(target.read_bytes()).hexdigest(), target.name)


if __name__ == '__main__':
    main()
