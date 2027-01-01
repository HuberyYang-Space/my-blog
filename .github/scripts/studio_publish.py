#!/usr/bin/python3 -IBS
"""单站静态发布。配置和入口由管理员持有，发布账号只能更新本站状态及网页。"""
import fcntl
import hashlib
import io
import json
import os
import re
import shutil
import signal
import stat
import subprocess
import sys
import tempfile
import zipfile
from contextlib import contextmanager
from html.parser import HTMLParser
from pathlib import Path

SHA = r'[0-9a-f]{40}'
LIMIT = 64 << 20
COUNT = 8192
MARK = b'<meta name="studio-deploy" content="v1" />'
EXT = {'html', 'js', 'mjs', 'css', 'json', 'webmanifest', 'svg', 'png', 'jpg', 'jpeg',
       'gif', 'ico', 'txt', 'webp', 'woff', 'woff2', 'avif', 'xml', 'ttf', 'wasm'}


def need(ok):
    if not ok:
        raise ValueError('发布条件不符')


def valid(name, directory=False):
    parts = name.split('/')
    need(0 < len(name.encode()) <= 512 and len(parts) <= 24)
    need(all(re.fullmatch(r'[\w@~+-][\w@~+.,() -]{0,190}', p) and not p.endswith((' ', '.')) for p in parts))
    if not directory:
        need(name not in ('snapshot.json', 'search/snapshot.json', '@verification.txt'))
        if name == '__sitemap__/style.xsl':
            return
        need('.' in parts[-1] and parts[-1].rsplit('.', 1)[1].lower() in EXT)


ANCHOR = b'<meta charset="utf-8">'


def is_proof(name):
    return name != 'material-icons-license.txt' and bool(re.fullmatch(r'[a-zA-Z0-9-]{8,128}\.txt', name))


def blog_proof(files):
    names = [name for name in files if is_proof(name)]
    need(len(names) == 1)
    name = names[0]
    need(files[name] in (name[:-4].encode(), name[:-4].encode() + b'\n'))
    return name


def blog_index(files):
    page = files['index.html']
    need(MARK not in page and page.count(ANCHOR) == 1)
    need(0 <= page.find(b'<head>') < page.find(ANCHOR) < page.find(b'</head>'))
    return page.replace(ANCHOR, ANCHOR + b'    ' + MARK + b'\n', 1)


def verification(page):
    found = {}

    class Tags(HTMLParser):
        def handle_starttag(self, tag, attrs):
            if tag != 'meta':
                return
            item = dict(attrs)
            name = item.get('name')
            if name in ('baidu-site-verification', 'google-site-verification', 'msvalidate.01', 'studio-deploy'):
                need(name not in found and item.get('content'))
                found[name] = item['content']

    Tags().feed(page.decode())
    need('baidu-site-verification' in found)
    return found


def blog_package(original, incoming):
    # 公开归属文件只在服务器内沿用。候选包不得替换文件或移除首页验证。
    proof = blog_proof(original)
    need(not any(is_proof(name) for name in incoming))
    need(verification(original['index.html']) == verification(incoming['index.html']))
    return {**incoming, proof: original[proof]}


def fingerprint(files):
    # 文件名和正文为同一验证值。只将固定代号和正文摘要纳入整站指纹。
    if any(is_proof(n) for n in files):
        proof = blog_proof(files)
        files = {('@verification.txt' if n == proof else n): data for n, data in files.items()}
    h = hashlib.sha256()
    for name, data in sorted(files.items()):
        h.update(name.encode() + b'\0' + hashlib.sha256(data).digest())
    return h.hexdigest()


def read_tree(root):
    need(root.is_dir() and root.resolve() == root)
    files = {}
    total = 0
    def visit(folder):
        nonlocal total
        for path in folder.iterdir():
            name = path.relative_to(root).as_posix()
            info = path.lstat()
            if stat.S_ISDIR(info.st_mode):
                valid(name, True)
                visit(path)
                continue
            valid(name)
            need(stat.S_ISREG(info.st_mode) and info.st_nlink == 1)
            total += info.st_size
            need(0 < info.st_size and total <= LIMIT and len(files) < COUNT)
            with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), 'rb') as f:
                need(os.path.samestat(info, os.fstat(f.fileno())))
                files[name] = f.read(info.st_size + 1)
                need(len(files[name]) == info.st_size)
    visit(root)
    need('index.html' in files)
    return files


def unpack(stream):
    data = stream.read(LIMIT + (8 << 20) + 1)
    need(0 < len(data) <= LIMIT + (8 << 20))
    files = {}
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        need(len(archive.filelist) <= COUNT)
        total = 0
        for row in archive.infolist():
            name = row.filename
            valid(name)
            need(row.orig_filename == name and name not in files and not row.flag_bits & 1)
            need(stat.S_IFMT(row.external_attr >> 16) in (0, stat.S_IFREG))
            need(row.compress_type == zipfile.ZIP_STORED and row.compress_size == row.file_size)
            total += row.file_size
            need(0 < row.file_size and total <= LIMIT)
            files[name] = archive.read(row)
    need('index.html' in files)
    return files


def replace(path, make):
    with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
        new = Path(tmp) / 'next'
        make(new)
        new.replace(path)
    fd = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def check_room(folder, files):
    usage = os.statvfs(folder)
    block = usage.f_frsize
    dirs = {parent for name in files for parent in Path(name).parents}
    blocks = sum((len(x) + block - 1) // block for x in files.values()) + len(dirs) + 32
    need(usage.f_bavail * block >= blocks * block + (64 << 20))
    need(usage.f_favail >= len(files) + len(dirs) + 128)


@contextmanager
def finish_transaction():
    # 离开受锁事务后再响应可延后的挂断。探活命令本身有独立超时。
    mask = signal.pthread_sigmask(signal.SIG_BLOCK, {signal.SIGHUP, signal.SIGTERM, signal.SIGINT, signal.SIGALRM})
    try:
        yield
    finally:
        signal.pthread_sigmask(signal.SIG_SETMASK, mask)


class Site:
    def __init__(self, root, public, key, initial, tree, check):
        self.web, self.state = root / 'web', root / 'state'
        self.versions = self.web / 'releases'
        self.live = self.web / 'current'
        self.record = self.state / 'record'
        self.public, self.key = public, key
        self.initial, self.tree, self.check = initial, tree, check

    def save(self, run, mode, target, active, previous, tree, backup):
        value = dict(run=run, mode=mode, target=target, active=active, previous=previous, tree=tree, backup=backup)
        def write(p):
            with p.open('x') as f:
                json.dump(value, f, separators=(',', ':'))
                f.flush()
                os.fsync(f.fileno())
        replace(self.record, write)

    def lock(self):
        need(self.state.resolve() == self.state and self.versions.resolve() == self.versions)
        fd = os.open(self.state / 'lock', os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        stream = os.fdopen(fd, 'rb')
        try:
            info = os.fstat(fd)
            need(stat.S_ISREG(info.st_mode) and info.st_nlink == 1)
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BaseException:
            stream.close()
            raise
        return stream

    def receipt(self):
        row = None
        if os.path.lexists(self.record):
            st = self.record.lstat()
            need(stat.S_ISREG(st.st_mode) and st.st_nlink == 1 and 0 < st.st_size <= 1024)
            row = json.loads(self.record.read_bytes())
            need(type(row['run']) is int and row['run'] > 0 and re.fullmatch(SHA, row['target']))
        return row

    def snapshot(self):
        need(set(self.state.iterdir()) <= {self.record, self.state / 'lock'})
        row = self.receipt()
        if row:
            need(row['mode'] in ('verify', 'apply', 'unchanged', 'failed'))
        active = row['active'] if row else self.initial
        previous = row['previous'] if row else None
        need(re.fullmatch(SHA, active))
        need((active == self.initial) == (previous is None))
        if previous:
            need(re.fullmatch(SHA, previous) and previous != active and row['mode'] != 'verify')
        if row:
            if row['mode'] == 'apply':
                need(previous and row['target'] == active)
            else:
                need(row['target'] not in (active, previous))
        switched = self.public.is_symlink()
        if switched:
            need(os.readlink(self.public) == str(self.live))
            need(set(self.web.iterdir()) == {self.live, self.versions})
            need(os.readlink(self.live) == 'releases/' + active)
            expected = {active, previous} if previous else {active}
            need({p.name for p in self.versions.iterdir()} == expected)
            origin = self.versions / active
            if previous:
                need(fingerprint(read_tree(self.versions / previous)) == row['backup'])
        else:
            need(not previous and active == self.initial and set(self.web.iterdir()) == {self.versions})
            need(not list(self.versions.iterdir()))
            origin = self.public
        original = read_tree(origin)
        tree = fingerprint(original)
        if not previous:
            need(tree == self.tree and (not row or row['mode'] in ('verify', 'failed')))
        if row:
            need(row['tree'] == tree)
        return row, active, previous, original, switched

    def point(self, rev):
        replace(self.live, lambda p: p.symlink_to('releases/' + rev))

    def request(self, cmd, stream):
        prefix = 'studio-v1 ' + self.key + ' '
        need(cmd.startswith(prefix))
        if cmd == prefix + 'status':
            with self.lock():
                return 'CURRENT ' + self.snapshot()[1]
        match = re.fullmatch(r'(seed-)?(verify|apply) ([1-9][0-9]{0,17}) ' + ' '.join(['(' + SHA + ')'] * 3),
                             cmd[len(prefix):])
        need(match)
        seed, mode, number, base, parent, target = match.groups()
        run = int(number)
        need(bool(seed) == (base == self.initial))
        files = unpack(stream)
        with self.lock(), finish_transaction():
            row, active, previous, original, switched = self.snapshot()
            need(active == base and target not in (active, previous))
            need(not row or run > row['run'])
            if seed:
                # 首次接入复用同一把锁下读出的文件。整站指纹包含每个路径和内容。
                need(not previous and active == self.initial and set(files) == {'index.html', 'studio-tree.sha256.txt'})
                if self.key == 'blog':
                    blog_proof(original)
                    # Nuxt 每次构建均重新命名资源。首次切换仅接受固定指令和预期整树指纹。
                    need(files['index.html'] == (b'preserve' if mode == 'verify' else MARK + b'\n'))
                    rebuilt = original if mode == 'verify' else {**original, 'index.html': blog_index(original)}
                else:
                    rebuilt = {**original, 'index.html': files['index.html']}
                need(fingerprint(rebuilt).encode() == files['studio-tree.sha256.txt'])
                files = rebuilt
            elif self.key == 'blog':
                files = blog_package(original, files)
            current_tree = fingerprint(original)
            backup = row['backup'] if row else None
            self.check(original)
            if mode == 'verify':
                need(not previous and files == original)
                self.save(run, 'verify', target, active, None, current_tree, None)
                return 'VERIFIED ' + active
            need(switched and row)
            if not previous:
                need(row['mode'] == 'verify' and row['target'] == parent)
                need(first_only(original, files))
            if files == original:
                self.save(run, 'unchanged', target, active, previous, current_tree, backup)
                return 'UNCHANGED ' + active
            check_room(self.versions, files)
            candidate = self.versions / target
            # 若进程突然中断，下一次只能停发，不能把未完成的切换认作成功。
            self.save(run, 'pending', target, active, previous, current_tree, backup)
            try:
                with tempfile.TemporaryDirectory(dir=self.versions) as tmp:
                    out = Path(tmp) / 'site'
                    for name, content in files.items():
                        dest = out / name
                        dest.parent.mkdir(parents=True, exist_ok=True)
                        with dest.open('xb') as f:
                            f.write(content)
                    need(read_tree(out) == files)
                    out.rename(candidate)
                self.point(target)
                self.check(files)
            except BaseException:
                if os.readlink(self.live) == 'releases/' + target:
                    self.point(active)
                need(os.readlink(self.live) == 'releases/' + active)
                self.check(original)
                if candidate.exists():
                    shutil.rmtree(candidate)
                self.save(run, 'failed', target, active, previous, current_tree, backup)
                raise
            if previous:
                shutil.rmtree(self.versions / previous)
            self.save(run, 'apply', target, target, active, fingerprint(files), current_tree)
            return 'DEPLOYED ' + target

    def rollback(self, expected):
        with self.lock(), finish_transaction():
            # 现役文件损坏也能回退。独立核对回执、实际指针及备用版全部内容。
            row = self.receipt()
            need(row and re.fullmatch(SHA, expected))
            need(os.readlink(self.public) == str(self.live))
            need(os.readlink(self.live) == 'releases/' + expected)
            if row['mode'] == 'pending':
                need(row['target'] == expected)
                fallback, want = row['active'], row['tree']
            else:
                need(row['mode'] in ('apply', 'unchanged', 'failed') and row['active'] == expected)
                fallback, want = row['previous'], row['backup']
            need(fallback and re.fullmatch(SHA, fallback) and fallback != expected)
            old = read_tree(self.versions / fallback)
            need(fingerprint(old) == want)
            self.point(fallback)
            try:
                self.check(old)
            except BaseException:
                self.point(expected)
                raise
            # 回退完成后只允许人工复核，不能由后续任务覆盖决定。
            self.save(row['run'], 'reverted', expected, fallback, expected, want, None)


def first_only(original, files):
    if any(is_proof(n) for n in original):
        return files == {**original, 'index.html': blog_index(original)}
    old = original['index.html']
    anchor = b'    <meta charset="UTF-8" />\n'
    if MARK in old or old.count(anchor) != 1 or not 0 <= old.find(b'<head>') < old.find(anchor) < old.find(b'</head>'):
        return False
    entry = old.replace(anchor, anchor + b'    ' + MARK + b'\n', 1)
    return files == {**original, 'index.html': entry}


def health_paths(files, checks, require_entry=False):
    need(checks and ['/', 'index.html'] in checks)
    paths = []
    for path, name in checks:
        need(name in files and re.fullmatch(r'/[a-zA-Z0-9/_-]*', path))
        paths.append((path, name))
    found = {}

    class Assets(HTMLParser):
        def handle_starttag(self, tag, attrs):
            a = dict(attrs)
            if tag == 'script':
                url = a.get('src')
            elif tag == 'link' and a.get('rel') == 'stylesheet':
                url = a.get('href')
            else:
                return
            if not url:
                return
            if require_entry or url.startswith('/') and not url.startswith('//'):
                suffix = r'm?js' if tag == 'script' else 'css'
                need(re.fullmatch(r'/[a-zA-Z0-9._/-]+\.' + suffix, url) and url[1:] in files)
                found[url] = tag

    Assets().feed(files['index.html'].decode())
    if require_entry:
        need(set(found.values()) == {'script', 'link'})
    paths.extend((url, url[1:]) for url in found)
    return paths


def run():
    os.umask(0o022)
    signal.alarm(480)
    control = Path(__file__).resolve().with_suffix('.json')
    need(control.stat().st_uid == 0 and not control.stat().st_mode & 0o022)
    cfg = json.loads(control.read_bytes())
    key = cfg['key']
    need(re.fullmatch(r'[a-z0-9]+', key) and control.stem == key)
    def check(files):
        base = 'https://' + key + '.huberyyang.site'
        paths = health_paths(files, cfg['checks'], key == 'forest')
        if key == 'blog':
            proof = blog_proof(files)
            paths.append(('/' + proof, proof))
        for path, name in paths:
            data = subprocess.check_output([
                '/usr/bin/curl', '-q', '--silent', '--fail', '--noproxy', '*', '--max-time', '8',
                '--proto', '=https', '--max-filesize', str(8 << 20), '--resolve',
                key + '.huberyyang.site:443:127.0.0.1', base + path],
                env={'PATH': '/usr/bin:/bin'}, stdin=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=10)
            need(data == files[name])
    root = Path('/www/.studio-deploy') / key
    site = Site(root, Path(cfg['public']), key, cfg['initial'], cfg['tree'], check)
    if len(sys.argv) == 3 and sys.argv[1] == 'rollback' and os.geteuid() == 0:
        # 管理员发起，实际文件操作仍由本站身份完成。
        os.setgroups([])
        os.setgid(cfg['gid'])
        os.setuid(cfg['uid'])
        site.rollback(sys.argv[2])
        print('ROLLED_BACK')
    else:
        # 此文件也是专用账号的登录程序，只接受服务端强制命令。
        need(sys.argv[1:] == ['-c', 'studio-only'])
        need(os.geteuid() == cfg['uid'] and os.getegid() == cfg['gid'])
        need(set(os.getgroups()) <= {cfg['gid']})
        print(site.request(os.environ.get('SSH_ORIGINAL_COMMAND', ''), sys.stdin.buffer))


if __name__ == '__main__':
    try:
        run()
    except Exception:
        sys.exit('studio release held')
