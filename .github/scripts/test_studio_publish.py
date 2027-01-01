"""仅使用临时目录和合成网页，覆盖发布、隔离、故障与回退。"""
import io
import json
import os
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

import studio_publish as site

A, B, C, D, E = (x * 40 for x in 'abcde')
ORIGINAL = {'index.html': b'<head>\n    <meta charset="UTF-8" />\n</head>', 'assets/a.js': b'initial'}
MARKED = {**ORIGINAL, 'index.html': ORIGINAL['index.html'].replace(b'</head>', b'    <meta name="studio-deploy" content="v1" />\n</head>')}


def packet(files):
    data = io.BytesIO()
    with zipfile.ZipFile(data, 'w', compression=zipfile.ZIP_STORED) as z:
        for name, body in files.items():
            z.writestr(name, body)
    data.seek(0)
    return data


class SiteTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name).resolve()
        self.root = root
        self.web = root / 'web'
        self.state = root / 'state'
        self.record = self.state / 'record'
        self.live = root / 'legacy'
        self.releases = self.web / 'releases'
        self.releases.mkdir(parents=True)
        self.state.mkdir()
        self.live.mkdir()
        (self.state / 'lock').touch()
        (self.live / 'assets').mkdir()
        for name, content in ORIGINAL.items():
            (self.live / name).write_bytes(content)
        self.app = site.Site(root, self.live, 'forest', A, site.fingerprint(ORIGINAL), lambda files: None)

    def send(self, mode='verify', seq=1, old=A, parent=D, rev=B, data=ORIGINAL):
        if old == A and mode in ('verify', 'apply'):
            mode = 'seed-' + mode
            data = {'index.html': data['index.html'], 'studio-tree.sha256.txt': site.fingerprint(data).encode()}
        return self.app.request(f'studio-v1 forest {mode} {seq} {old} {parent} {rev}', packet(data))

    def activate(self):
        self.assertEqual(self.send(), 'VERIFIED ' + A)
        self.live.rename(self.releases / A)
        (self.web / 'current').symlink_to('releases/' + A)
        self.live.symlink_to(self.web / 'current')

    def first(self):
        self.activate()
        self.assertEqual(self.send('apply', 2, A, B, C, MARKED), 'DEPLOYED ' + C)

    def assert_clean(self, active, previous):
        self.assertEqual(self.live.resolve(), self.releases / active)
        self.assertEqual({p.name for p in self.releases.iterdir()}, {active, previous})
        self.assertEqual({p.name for p in self.state.iterdir()}, {'lock', 'record'})
        self.assertEqual({p.name for p in self.web.iterdir()}, {'current', 'releases'})

    def test_wrong_command(self):
        for cmd in ['publish', '', 'studio-v1 other status', 'studio-v1 forest status extra',
                    'studio-v1 forest rollback', 'studio-v1 forest status\n', 'studio-v1 forest apply']:
            with self.subTest(cmd=cmd), self.assertRaises(ValueError):
                self.app.request(cmd, None)
        self.assertFalse(self.record.exists())

    def test_delayed_full_packet_after_verification(self):
        self.activate()
        self.app.save(61, 'verify', B, A, None, site.fingerprint(ORIGINAL), None)
        with self.assertRaises(ValueError):
            self.app.request(f'studio-v1 forest apply 65 {A} {B} {C}', packet(MARKED))
        self.assertEqual(self.app.receipt()['run'], 61)
        self.assertEqual(self.live.resolve(), self.releases / A)
        self.assertEqual(site.read_tree(self.live.resolve()), ORIGINAL)

    def test_seed_transfer(self):
        def small(data):
            return {'index.html': data['index.html'], 'studio-tree.sha256.txt': site.fingerprint(data).encode()}
        self.assertEqual(self.send('seed-verify', data=small(ORIGINAL)), 'VERIFIED ' + A)
        self.live.rename(self.releases / A)
        (self.web / 'current').symlink_to('releases/' + A)
        self.live.symlink_to(self.web / 'current')
        self.assertEqual(self.send('seed-verify', 2, A, B, D, small(ORIGINAL)), 'VERIFIED ' + A)
        damaged = small({**MARKED, 'assets/a.js': b'changed'})
        stale = small({**MARKED, 'index.html': b'unexpected'})
        for data in (damaged, stale, dict(small(MARKED), extra=b'x'), MARKED, small(ORIGINAL)):
            with self.assertRaises(ValueError):
                self.send('seed-apply', 3, A, D, C, data)
        with self.assertRaises(ValueError):
            self.send('seed-apply', 3, A, B, C, small(MARKED))
        self.assertEqual(self.app.receipt()['run'], 2)
        self.assertEqual(self.send('seed-apply', 3, A, D, C, small(MARKED)), 'DEPLOYED ' + C)
        self.assertEqual(site.read_tree(self.live.resolve()), MARKED)
        self.assert_clean(C, A)
        for mode in ('seed-apply', 'seed-verify'):
            with self.assertRaises(ValueError):
                self.send(mode, 4, C, C, E, small(MARKED))
        self.assertEqual(self.send('apply', 4, C, C, E, {**MARKED, 'assets/a.js': b'new'}), 'DEPLOYED ' + E)
        self.assert_clean(E, C)

    def test_seed_rejects_unlisted_file(self):
        for data in (ORIGINAL, {**ORIGINAL, 'studio-tree.sha256.txt': site.fingerprint(ORIGINAL).encode()},
                     {'index.html': ORIGINAL['index.html'], 'studio-tree.sha256.txt': b'0' * 64}):
            with self.assertRaises(ValueError):
                self.send('seed-verify', data=data)
        self.assertFalse(self.record.exists())

    def test_first_verify_and_apply(self):
        self.assertEqual(self.app.request('studio-v1 forest status', None), 'CURRENT ' + A)
        with self.assertRaises(ValueError):
            self.send('apply', 1, A, B, C, MARKED)
        with self.assertRaises(ValueError):
            self.send(data=MARKED)
        self.assertFalse(self.record.exists())
        self.activate()
        for key, value in [('assets/a.js', b'change'), ('index.html', MARKED['index.html'] + b'!')]:
            with self.assertRaises(ValueError):
                self.send('apply', 2, A, B, C, {**MARKED, key: value})
        with self.assertRaises(ValueError):
            self.send('apply', 2, A, D, C, MARKED)
        self.assertEqual(self.send('apply', 2, A, B, C, MARKED), 'DEPLOYED ' + C)
        self.assert_clean(C, A)

    def test_no_publish_before_admin_activation(self):
        self.send()
        with self.assertRaises(ValueError):
            self.send('apply', 2, A, B, C, MARKED)
        self.assertFalse(self.live.is_symlink())
        self.assertFalse(list(self.releases.iterdir()))

    def test_missing_receipt_or_stale(self):
        self.first()
        prior = self.record.read_bytes()
        self.record.unlink()
        with self.assertRaises(ValueError):
            self.send('apply', 3, C, C, D, MARKED)
        self.record.write_bytes(prior)
        self.assertEqual(self.send('apply', 4, C, C, D, MARKED), 'UNCHANGED ' + C)
        self.assertEqual(json.loads(self.record.read_bytes())['run'], 4)
        for n in (3, 4):
            with self.assertRaises(ValueError):
                self.send('apply', n, C, C, E, MARKED)
        with self.assertRaises(ValueError):
            self.send('verify', 5, C, D, E, MARKED)
        self.assert_clean(C, A)

    def test_recovery(self):
        self.first()
        def health(files):
            if b'bad' in files['index.html']:
                raise RuntimeError('health')
        self.app.check = health
        with self.assertRaises(RuntimeError):
            self.send('apply', 3, C, C, D, {**MARKED, 'index.html': b'bad'})
        self.assert_clean(C, A)
        self.assertEqual(json.loads(self.record.read_text())['mode'], 'failed')
        with self.assertRaises(ValueError):
            self.send('apply', 3, C, C, D, MARKED)
        self.assertEqual(self.send('apply', 4, C, C, E, {**MARKED, 'index.html': b'new'}), 'DEPLOYED ' + E)
        self.assert_clean(E, C)

    def test_recovery_unproven(self):
        self.first()
        with patch.object(self.app, 'check', side_effect=[None, RuntimeError(), RuntimeError()]):
            with self.assertRaises(RuntimeError):
                self.send('apply', 3, C, C, D, {**MARKED, 'index.html': b'bad'})
        self.assertEqual(json.loads(self.record.read_text())['mode'], 'pending')
        with self.assertRaises(ValueError):
            self.send('apply', 4, C, C, E, MARKED)

    def test_busy_or_link(self):
        import fcntl
        lock = self.state / 'lock'
        with lock.open() as f:
            fcntl.flock(f, fcntl.LOCK_EX)
            with self.assertRaises(BlockingIOError):
                self.send()
        lock.rename(self.root / 'hidden')
        lock.symlink_to(self.root / 'hidden')
        with self.assertRaises((ValueError, OSError)):
            self.send()

    def test_low_space(self):
        self.activate()
        for key in ('f_bavail', 'f_favail'):
            with patch.object(os, 'statvfs') as space:
                vol = space.return_value
                vol.f_bavail, vol.f_frsize, vol.f_favail = 999999, 4096, 99999
                setattr(vol, key, 1)
                with self.assertRaises(ValueError):
                    self.send('apply', 2, A, B, C, MARKED)
                self.assertEqual(json.loads(self.record.read_text())['run'], 1)

    def test_marker_position_and_whitespace(self):
        self.assertTrue(site.first_only(ORIGINAL, MARKED))
        for entry in (ORIGINAL['index.html'] + b'\n' + site.MARK + b'\n',
                      MARKED['index.html'].replace(site.MARK, b' ' + site.MARK)):
            with self.subTest(entry=entry):
                self.assertFalse(site.first_only(ORIGINAL, {**ORIGINAL, 'index.html': entry}))

    def test_damage_on_active_does_not_block_admin_restore(self):
        self.first()
        (self.releases / C / 'index.html').unlink()
        self.app.rollback(C)
        self.assert_clean(A, C)
        self.assertEqual(json.loads(self.record.read_bytes())['mode'], 'reverted')

    def test_damage_on_backup_rejects_admin_restore(self):
        self.first()
        (self.releases / A / 'index.html').write_bytes(b'wrong')
        with self.assertRaises(ValueError):
            self.app.rollback(C)
        self.assert_clean(C, A)

    def test_admin_interrupted_switch(self):
        self.first()
        for path in (self.releases / C / 'assets').iterdir():
            path.unlink()
        self.app.save(2, 'pending', C, A, None, site.fingerprint(ORIGINAL), None)
        self.app.rollback(C)
        self.assert_clean(A, C)

    def test_interrupt_after_pointer_moves(self):
        self.first()
        def interrupt(files):
            if b'changed' in files['index.html']:
                raise InterruptedError('simulated termination')
        self.app.check = interrupt
        with self.assertRaises(InterruptedError):
            self.send('apply', 3, C, C, D, {**MARKED, 'index.html': b'changed'})
        self.assert_clean(C, A)
        self.assertEqual(json.loads(self.record.read_text())['mode'], 'failed')

    def test_health_cannot_skip_index(self):
        for bad in ([], [['/a.js', 'assets/a.js']], [['/', 'other']]):
            with self.assertRaises(ValueError):
                site.health_paths(ORIGINAL, bad)
        files = {**ORIGINAL, 'index.html': b'<script type="module" src="/assets/a.js"></script>'}
        self.assertEqual(site.health_paths(files, [['/', 'index.html']]), [('/', 'index.html'), ('/assets/a.js', 'assets/a.js')])

    def test_required_assets(self):
        checks = [['/', 'index.html']]
        valid = {**ORIGINAL, 'assets/a.css': b'body{}',
                 'index.html': b'<script src="/assets/a.js"></script><link rel="stylesheet" href="/assets/a.css">'}
        self.assertEqual(len(site.health_paths(valid, checks, True)), 3)
        with self.assertRaises(ValueError):
            site.health_paths(ORIGINAL, checks, True)
        for missing in ('assets/a.js', 'assets/a.css'):
            with self.assertRaises(ValueError):
                site.health_paths({k: v for k, v in valid.items() if k != missing}, checks)

    def test_entry_types_and_second_asset(self):
        checks = [['/', 'index.html']]
        sample = b'<script src="/assets/a.js"></script><link rel="stylesheet" href="/assets/a.css">'
        valid = {**ORIGINAL, 'assets/a.css': b'body{}', 'assets/b.mjs': b'export {}'}
        for a, b in [(b'a.js', b'a.css'), (b'a.css', b'a.js')]:
            with self.subTest(path=a), self.assertRaises(ValueError):
                site.health_paths({**valid, 'index.html': sample.replace(a, b)}, checks, True)
        double = sample + b'<script type="module" src="/assets/b.mjs"></script>'
        paths = site.health_paths({**valid, 'index.html': double}, checks, True)
        self.assertIn(('/assets/b.mjs', 'assets/b.mjs'), paths)

    def test_nonregular_zip_entry(self):
        for kind in (0o120777, 0o060666):
            out = io.BytesIO()
            with zipfile.ZipFile(out,'w') as z:
                member = zipfile.ZipInfo('index.html')
                member.external_attr = kind << 16
                z.writestr(member, b'bad')
            out.seek(0)
            with self.assertRaises(ValueError):
                site.unpack(out)

    def test_bad_file(self):
        for name in ('../x', '/root', '.env', 'a.sh', 'p/a.php', 'a//index.html', 'p/../a.js',
                     'x/.git/index.html', 'assets/a.js/../bad', 'a\\b.js', 'studio-run'):
            with self.subTest(name=name), self.assertRaises(ValueError):
                site.unpack(packet({**ORIGINAL, name: b'bad'}))

    def test_hardlink_or_symlink(self):
        for kind in ('hard', 'soft'):
            p = self.live / 'z.js'
            (p.hardlink_to if kind == 'hard' else p.symlink_to)(self.live / 'assets/a.js')
            with self.assertRaises(ValueError):
                site.read_tree(self.live)
            p.unlink()

    def test_drift(self):
        self.first()
        for rev in (A, C):
            p = self.releases / rev / 'index.html'
            old = p.read_bytes()
            p.write_bytes(b'changed')
            with self.assertRaises(ValueError):
                self.send('apply', 3, C, C, D, MARKED)
            p.write_bytes(old)
        (self.web / 'extra').mkdir()
        with self.assertRaises(ValueError):
            self.send('apply', 3, C, C, D, MARKED)

    def test_rotation_and_emergency_stop(self):
        self.first()
        active, prev = C, A
        for i in range(3, 15):
            rev = f'{i:040x}'
            data = {**MARKED, 'index.html': ('page' + str(i)).encode()}
            self.assertEqual(self.send('apply', i, active, active, rev, data), 'DEPLOYED ' + rev)
            active, prev = rev, active
            self.assert_clean(active, prev)
        with self.assertRaises(ValueError):
            self.app.rollback(A)
        self.app.rollback(active)
        self.assert_clean(prev, active)
        with self.assertRaises(ValueError):
            self.send('apply', 15, prev, active, E, MARKED)


if __name__ == '__main__':
    unittest.main()


class BlogTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name).resolve()
        self.legacy = root / 'original'
        self.legacy.mkdir()
        self.public = root / 'web'
        self.releases = self.public / 'releases'
        self.releases.mkdir(parents=True)
        (root / 'state').mkdir()
        (root / 'state/lock').touch()
        self.proof = 'v' * 32
        self.path = self.proof + '.txt'
        self.before = {'index.html': b'<head><meta charset="utf-8"><meta name="baidu-site-verification" content="example"></head>',
                       self.path: self.proof.encode(), '__sitemap__/style.xsl': b'example'}
        for name, body in self.before.items():
            path = self.legacy / name
            path.parent.mkdir(exist_ok=True)
            path.write_bytes(body)
        self.after = {**self.before, 'index.html': self.before['index.html'].replace(
            b'<meta charset="utf-8">', b'<meta charset="utf-8">    ' + site.MARK + b'\n')}
        self.app = site.Site(root, self.legacy, 'blog', A, site.fingerprint(self.before), lambda data: None)

    def seed(self, apply=False):
        return {'index.html': site.MARK + b'\n' if apply else b'preserve',
                'studio-tree.sha256.txt': site.fingerprint(self.after if apply else self.before).encode()}

    def send(self, mode, i, base, parent, target, files):
        return self.app.request(f'studio-v1 blog {mode} {i} {base} {parent} {target}', packet(files))

    def install(self):
        self.assertEqual(self.send('seed-verify', 1, A, D, B, self.seed()), 'VERIFIED ' + A)
        self.legacy.rename(self.releases / A)
        (self.public / 'current').symlink_to('releases/' + A)
        self.legacy.symlink_to(self.public / 'current')
        self.assertEqual(self.send('seed-apply', 2, A, B, C, self.seed(True)), 'DEPLOYED ' + C)
        self.assertEqual(site.read_tree(self.legacy.resolve()), self.after)

    def test_first_and_following_release(self):
        self.install()
        self.assertEqual(len(self.after['index.html']) - len(self.before['index.html']), 47)
        candidate = {k: v for k, v in self.after.items() if k != self.path}
        candidate['index.html'] += b'<body>next</body>'
        self.assertEqual(self.send('apply', 3, C, E, D, candidate), 'DEPLOYED ' + D)
        self.assertEqual(site.read_tree(self.legacy.resolve()), {**candidate, self.path: self.proof.encode()})
        self.assertEqual(set(self.releases.iterdir()), {self.releases / C, self.releases / D})
        self.app.rollback(D)
        self.assertEqual(site.read_tree(self.legacy.resolve()), self.after)

    def test_only_the_pinned_instruction_can_mark(self):
        for changed in ({'index.html': b'bad'}, {'studio-tree.sha256.txt': b'0' * 64}, {'items.css': b'a'}):
            with self.assertRaises(ValueError):
                self.send('seed-verify', 1, A, D, B, {**self.seed(), **changed})
        self.assertFalse(site.first_only(self.before, {**self.after, 'leak.html': b'x'}))
        self.assertFalse(site.first_only(self.before, self.before))
        self.assertTrue(site.first_only(self.before, self.after))
        self.assertEqual(site.read_tree(self.legacy), self.before)

    def test_exact_sitemap_path(self):
        site.valid('__sitemap__/style.xsl')
        for f in ('style.xsl', '__sitemap__/other.xsl', 'x/style.xsl', 'snapshot.json', 'search/snapshot.json'):
            with self.assertRaises(ValueError):
                site.valid(f)

    def test_proof_cannot_be_changed(self):
        self.install()
        for change in ({self.path: b'bad'}, {'foreignproof.txt': b'foreignproof'}, {'@verification.txt': b'bad'},
                       {'index.html': b'<head></head>'}, {'index.html': self.after['index.html'].replace(b'example', b'new')}):
            with self.assertRaises(ValueError):
                self.send('apply', 3, C, E, D, {'index.html': self.after['index.html'], **change})
        self.assertEqual(site.read_tree(self.legacy.resolve()), self.after)
        self.assertEqual(self.app.receipt()['run'], 2)

    def test_proof_cannot_be_missing_or_duplicated(self):
        for name in ('', 'anotherfile.txt'):
            data = {k:v for k,v in self.before.items() if k != self.path}
            if name:
                data.update({self.path: self.proof.encode(), name: b'anotherfile'})
            with self.assertRaises(ValueError):
                site.blog_proof(data)

    def test_reject_removed_marker_and_malformed_head(self):
        self.install()
        with self.assertRaises(ValueError):
            self.send('apply', 3, C, E, D, {'index.html': self.before['index.html']})
        with self.assertRaises(ValueError):
            site.blog_index({'index.html': b'<head></head>'})
