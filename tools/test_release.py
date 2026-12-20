"""Offline checks for packaging and the GitHub draft handshake."""
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
import zipfile

import release


class ReleaseTests(unittest.TestCase):
    def setUp(self):
        output = patch("release.print")
        output.start()
        self.addCleanup(output.stop)
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.tag = 'v' + release.version()
        self.path = Path(directory.name) / f'AutoDelve-{self.tag}.zip'

    def test_rejects_modified_or_extra_files(self):
        files = {name: source.read_bytes() for name, source in release.FILES.items()}
        files[release.DLL] = b'MZtest'
        for change in ({}, {'AutoDelve/LICENSE': b'wrong'}, {'config.json': b'{}'},
                       {release.DLL: b''}):
            with self.subTest(entries=list(change)):
                with zipfile.ZipFile(self.path, 'w') as archive:
                    for name, data in {**files, **change}.items():
                        archive.writestr(name, data)
                if change:
                    with self.assertRaises(SystemExit):
                        release.verify(self.path)
                else:
                    release.verify(self.path)

    @patch('release.subprocess.check_output', side_effect=[b'', 'local', 'remote'])
    def test_refuses_divergent_main(self, output):
        with self.assertRaisesRegex(SystemExit, 'differs'):
            release.draft_commit()

    def test_automatic_release_version_gate(self):
        for version, tag in [('2.0.1', 'v2.0.1'), ('2.0.2', 'v2.0.3'),
                             ('2.0.2', 'v2.0.2-beta'), ('2.0.2', '2.0.2')]:
            with self.subTest(tag=tag), patch('release.version', return_value=version):
                with self.assertRaises(SystemExit):
                    release.check_tag(tag)
        with patch('release.version', return_value='2.0.10'):
            release.check_tag('v2.0.10')

    @patch('release.version', return_value='2.0.2')
    @patch('release.draft_commit', return_value='commit')
    @patch('release.build')
    @patch('release.draft')
    @patch('release.subprocess.run')
    def test_only_push_after_verified_draft(self, run, draft, build, commit, version):
        tag = 'v2.0.2'
        release.prepare_release(self.path, tag)
        run.assert_not_called()
        draft.side_effect = SystemExit('verification failed')
        with self.assertRaises(SystemExit):
            release.prepare_release(self.path, tag, publish=True)
        run.assert_not_called()
        draft.side_effect = None
        release.prepare_release(self.path, tag, publish=True)
        run.assert_called_once_with(['git', 'push', 'origin', 'commit:refs/tags/v2.0.2'], check=True)

    @patch('release.time.sleep')
    @patch('release.subprocess.run')
    def test_upload_once_and_wait_for_verification(self, run, sleep):
        self.path.write_bytes(b'package')
        digest = hashlib.sha256(self.path.read_bytes()).hexdigest()
        pending = f'Pending package verification. <!-- commit {digest} -->'
        responses = iter([pending, pending, f'SHA-256 {digest}'])

        def github(command, **kwargs):
            if command[1:3] == ['release', 'view']:
                body = next(responses)
                return release.subprocess.CompletedProcess(command, 0, json.dumps(
                    {'isDraft': True, 'body': body, 'url': 'draft-url'}))

        run.side_effect = github
        release.draft(self.path, self.tag, 'commit')
        commands = [call.args[0][1:3] for call in run.call_args_list]
        self.assertEqual(commands.count(['release', 'upload']), 1)
        self.assertEqual(commands.count(['release', 'view']), 3)

    @patch('release.time.sleep')
    @patch('release.subprocess.run')
    def test_never_upload_to_unrelated_draft(self, run, sleep):
        self.path.write_bytes(b'package')
        run.return_value.returncode = 0
        run.return_value.stdout = '{"isDraft":true,"body":"another build"}'
        with self.assertRaisesRegex(SystemExit, 'unrelated'):
            release.draft(self.path, self.tag, 'commit')
        self.assertFalse(any('upload' in call.args[0] for call in run.call_args_list))


if __name__ == '__main__':
    unittest.main()
