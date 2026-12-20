"""Build a player ZIP locally, or verify one without a game installation."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import time
import xml.etree.ElementTree as ET
import zipfile

ROOT = Path(__file__).resolve().parents[1]
MOD = ROOT / 'src/AutoStaircase'
PROJECT = MOD / 'AutoStaircase.csproj'
DLL = 'AutoDelve/AutoStaircase.dll'
FILES = {
    'AutoDelve/manifest.json': MOD / 'manifest.json',
    'AutoDelve/i18n/default.json': MOD / 'i18n/default.json',
    'AutoDelve/i18n/zh.json': MOD / 'i18n/zh.json',
    'AutoDelve/LICENSE': ROOT / 'LICENSE',
    'AutoDelve/THIRD-PARTY-NOTICES.md': ROOT / 'THIRD-PARTY-NOTICES.md',
}


def version():
    manifest = json.loads((MOD / 'manifest.json').read_bytes())
    value = manifest['Version']
    if (not re.fullmatch(r'[0-9]+\.[0-9]+\.[0-9]+', value)
            or ET.parse(PROJECT).findtext('.//Version') != value
            or manifest['Name'] != Path(DLL).parent.name
            or manifest['EntryDll'] != Path(DLL).name):
        raise SystemExit('Check manifest.json and project version.')
    languages = [json.loads(source.read_bytes()) for source in FILES.values()
                 if source.parent == MOD / 'i18n']
    if any(not isinstance(data, dict) or not data for data in languages):
        raise SystemExit('Expected nonempty translation dictionaries.')
    if any(data.keys() != languages[0].keys() for data in languages):
        raise SystemExit('Translation keys differ between languages.')
    return value


def check_tag(tag):
    value = version()
    if tag != 'v' + value or tuple(map(int, value.split('.'))) < (2, 0, 2):
        raise SystemExit('Automatic publishing requires a matching version tag from v2.0.2 onwards.')


def verify(path):
    with zipfile.ZipFile(path) as archive:
        if sorted(archive.namelist()) != sorted([*FILES, DLL]):
            raise SystemExit('Unexpected, missing, or duplicate ZIP entries.')
        for entry, source in FILES.items():
            if archive.read(entry) != source.read_bytes():
                raise SystemExit(f'Package differs from source: {entry}')
        if not archive.read(DLL).startswith(b'MZ'):
            raise SystemExit('Missing or invalid DLL header.')
    print(f'Verified {path}')


def build(path):
    with tempfile.TemporaryDirectory(dir=path.parent) as stage:
        command = ['dotnet', 'build', str(PROJECT), '-c', 'Release', '--output', stage,
                   '-p:EnableModDeploy=false', '-p:EnableModZip=false']
        if os.environ.get('AUTOSTAIRCASE_GAME_PATH'):
            command.append('-p:GamePath=' + os.environ['AUTOSTAIRCASE_GAME_PATH'])
        subprocess.run(command, check=True)
        package = Path(stage) / path.name
        with zipfile.ZipFile(package, 'w', zipfile.ZIP_DEFLATED) as archive:
            archive.write(Path(stage) / Path(DLL).name, DLL)
            for entry, source in FILES.items():
                archive.write(source, entry)
        verify(package)
        package.replace(path)
    print(path)


def draft_commit():
    if subprocess.check_output(['git', 'status', '--porcelain', '--', 'src', 'tests',
            'LICENSE', 'THIRD-PARTY-NOTICES.md', 'Directory.Build.targets', 'tools/release.py',
            'tools/test_release.py', 'tools/AutoStaircase.QuickTest/BenchmarkInventory.cs',
            '.github/workflows/release.yml']):
        raise SystemExit('Commit the release inputs before uploading.')
    commit = subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip()
    remote = subprocess.check_output(['gh', 'api', 'repos/{owner}/{repo}/commits/main',
                                      '--jq', '.sha'], text=True).strip()
    if commit != remote:
        raise SystemExit('Local HEAD differs from GitHub main. No workflow started.')
    return commit


def prepare_release(path, tag, publish=False):
    if publish:
        check_tag(tag)
    commit = draft_commit()
    build(path)
    if draft_commit() != commit:
        raise SystemExit('Source commit changed during the build.')
    draft(path, tag, commit)
    if publish:
        subprocess.run(['git', 'push', 'origin', f'{commit}:refs/tags/{tag}'], check=True)
        print(f'Pushed {tag}. Check GitHub Actions for all three publication results.')


def draft(path, tag, commit):
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    subprocess.run(['gh', 'workflow', 'run', 'release.yml', '--ref', 'main',
                    '-f', f'commit={commit}', '-f', f'sha256={digest}'], check=True)
    print('Waiting for the matching draft on GitHub...', flush=True)
    uploaded = False
    deadline = time.monotonic() + 15 * 60
    while time.monotonic() < deadline:
        time.sleep(5)
        result = subprocess.run(['gh', 'release', 'view', tag, '--json', 'isDraft,body,url'],
                                capture_output=True, text=True)
        if result.returncode:
            continue
        release = json.loads(result.stdout)
        if uploaded and release['isDraft'] and release['body'].strip() == f'SHA-256 {digest}':
            print('Verified draft:', release['url'])
            return
        if not release['isDraft'] or f'<!-- {commit} {digest} -->' not in release['body']:
            raise SystemExit(f'An unrelated release already exists for {tag}.')
        if uploaded:
            continue
        subprocess.run(['gh', 'release', 'upload', tag, str(path)], check=True)
        uploaded = True
        print('Uploaded. Waiting for GitHub verification...', flush=True)
        deadline = time.monotonic() + 8 * 60
    raise SystemExit('Timed out waiting for a verified draft. Check GitHub Actions.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument('--verify', type=Path, help='Verify an existing ZIP')
    modes.add_argument('--draft', action='store_true', help='Build and upload to a GitHub draft')
    modes.add_argument('--publish', action='store_true',
                       help='Prepare a verified draft and push its tag to publish on all three sites')
    modes.add_argument('--check-tag', help='Validate an automatic release tag without publishing')
    modes.add_argument('--tag', action='store_true', help='Print the expected tag')
    args = parser.parse_args()
    tag = 'v' + version()
    if args.tag:
        print(tag)
    elif args.check_tag is not None:
        check_tag(args.check_tag)
    elif args.verify:
        verify(args.verify)
    else:
        os.chdir(ROOT)
        output = ROOT / 'dist' / f'AutoDelve-{tag}.zip'
        output.parent.mkdir(exist_ok=True)
        if args.draft or args.publish:
            prepare_release(output, tag, args.publish)
        else:
            build(output)
