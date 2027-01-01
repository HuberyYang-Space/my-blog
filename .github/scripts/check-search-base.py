"""发布后才能更新搜索快照。回退或上传中断时，旧快照不得用于另一个版本。"""
import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from zipfile import ZipFile

LEGACY = {'b662209dce445f31cb938781c46d732a9840a970da38e96f9817486f2eee5bed', 'd8eb77a3712f10885213b30da828a830858ab8014f765f9cc945af08483ff536'}


def require(ok):
    if not ok:
        raise ValueError('快照与在役版本不符，暂停搜索通知')


def stamp():
    snapshot = json.loads(Path('.output/search/snapshot.json').read_bytes())
    with ZipFile('site.zip') as archive:
        digest = hashlib.sha256(archive.read('index.html')).hexdigest()
    snapshot['publication'] = dict(index=digest, run=os.environ['GITHUB_RUN_ID'], ref=os.environ['GITHUB_SHA'])
    with Path('snapshot.json').open('x') as target:
        json.dump(snapshot, target)


def check(snapshot, index, fetch):
    if 'publication' not in snapshot:
        require(index in LEGACY)
        return
    data = snapshot['publication']
    require(re.fullmatch('[1-9][0-9]{0,19}', data['run']) and re.fullmatch('[0-9a-f]{40}', data['ref']))
    require(data['index'] == index)
    run = fetch(data['run'])
    require(run['path'] == '.github/workflows/deploy.yml' and run['event'] == 'push')
    require(run['head_branch'] == 'main' and run['head_sha'] == data['ref'])
    require(run['status'] == 'completed' and run['conclusion'] == 'success' and run['run_attempt'] == 1)


def confirm():
    def fetch(run):
        return json.loads(subprocess.check_output([
            'gh', 'api', 'repos/HuberyYang-Studio/my-blog/actions/runs/' + run], timeout=20))

    page = subprocess.check_output([
        'curl', '-q', '--silent', '--fail', '--proto', '=https', '--max-time', '15',
        '--max-filesize', '1048576', 'https://blog.huberyyang.site/'],
        env={'PATH': '/usr/bin:/bin'}, timeout=20)
    snapshot = json.loads(Path('.search/snapshot.json').read_bytes())
    check(snapshot, hashlib.sha256(page).hexdigest(), fetch)


if __name__ == '__main__':
    if sys.argv[1:] == ['stamp']:
        stamp()
    elif not sys.argv[1:]:
        confirm()
    else:
        sys.exit(1)
