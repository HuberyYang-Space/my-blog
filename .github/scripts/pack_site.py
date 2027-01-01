"""只打包按接收端规则核验过的文件，传输前再按相同规则解包比对。"""
import sys
import os
import zipfile
from pathlib import Path

from studio_publish import MARK, blog_index, fingerprint, health_paths, is_proof, need, read_tree, unpack


VERIFY = (260, 9307625, '42a80876f556645bb2002d2c28cbd9684650914420e94fc4fc0f697f832adf76')
APPLY = (260, 9307672, 'b432ecc5c44098546e40640bd18c141be88c86ad49b0dce8a0eda0706548ae5e')


def initial_packet(files):
    return {'index.html': files['index.html'], 'studio-tree.sha256.txt': fingerprint(files).encode()}


def write_packet(dest, files):
    with zipfile.ZipFile(dest, 'x', zipfile.ZIP_STORED) as out:
        for name, data in sorted(files.items()):
            out.writestr(name, data)
    with dest.open('rb') as stream:
        need(unpack(stream) == files)


def pack(root, dest, key, initial=None):
    files = read_tree(root)
    health_paths(files, [['/', 'index.html']], key == 'forest')
    if key == 'blog':
        need(not any(is_proof(n) for n in files))
        flag = Path('app/studio-deploy.html')
        marked = os.path.lexists(flag)
        if marked:
            need(flag.is_file() and not flag.is_symlink() and flag.read_bytes() == MARK + b'\n')
            files['index.html'] = blog_index(files)
        write_packet(dest, files)
        # 首次核对在役版和标识版，后续发布使用上面的完整构建包。
        plan = APPLY if marked else VERIFY
        write_packet(initial, {'index.html': MARK + b'\n' if marked else b'preserve',
                               'studio-tree.sha256.txt': plan[2].encode()})
        print('nuxt-build', len(files), sum(map(len, files.values())), fingerprint(files))
        print('bootstrap only, pinned package assembled on the server')
        print('package', key, *plan)
        return
    write_packet(dest, files)
    if initial is not None:
        write_packet(initial, initial_packet(files))
    print('package', key, len(files), sum(map(len, files.values())), fingerprint(files))


if __name__ == '__main__':
    pack(Path(sys.argv[1]).absolute(), Path(sys.argv[2]), sys.argv[3], Path(sys.argv[4]) if len(sys.argv) == 5 else None)
