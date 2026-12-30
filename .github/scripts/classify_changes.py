"""区分已核准的展示文件、应用输入与待审变更。"""
import re
import subprocess
import sys
from pathlib import Path

DISPLAY = (b'README.md', b'README.zh-CN.md', b'.github/media/cover.png', b'.github/media/cover-small.png',
           b'AGENTS.md', b'.docs/style-and-authoring.md')
INPUTS = ()
DIRECTORIES = (b'app/', b'content/', b'public/', b'server/', b'shared/')


def git(repo, *args):
    return subprocess.check_output(["git", *args], cwd=repo, stderr=subprocess.DEVNULL)


def classify(before, after, repo):
    # 不合并改名，确保移出运行目录的旧路径也参与判断。
    raw = git(repo, "diff", "--raw", "-z", "--no-abbrev", "--no-ext-diff",
              "--no-renames", "--ignore-submodules=none", before, after, "--")
    if not raw or not raw.endswith(b"\0"):
        return "review"
    parts = raw[:-1].split(b"\0")
    if len(parts) % 2:
        return "review"
    kind = "docs"
    for meta, name in zip(parts[::2], parts[1::2]):
        old, new, _, _, status = meta.removeprefix(b":").split()
        if status not in (b"A", b"D", b"M") or {old, new} - {b"100644", b"000000"}:
            return "review"
        if name in DISPLAY:
            continue
        # 搜索通知和快照恢复在带凭据的步骤中直接导入站点配置。
        if name == b"app/config.ts":
            return "review"
        # 应用目录内的依赖、构建配置也必须先复核。
        filename = name.rsplit(b"/", 1)[-1]
        if (filename in (b"package.json", b"package-lock.json", b"pnpm-lock.yaml", b"pnpm-workspace.yaml",
                         b"yarn.lock", b".npmrc") or b".config." in filename
                or filename.startswith((b"tsconfig.", b".env"))):
            return "review"
        if name in INPUTS or name.startswith(DIRECTORIES):
            kind = "app"
        else:
            # 工作流、依赖、构建与部署配置等须另审，不能混入自动发布。
            return "review"
    return kind


def classify_push(before, after, repo):
    if not all(re.fullmatch("[0-9a-f]{40}", ref) and ref != "0" * 40
               for ref in (before, after)):
        return "review"
    try:
        if git(repo, "rev-parse", "--verify", "HEAD").strip().decode() != after:
            return "review"
        git(repo, "merge-base", "--is-ancestor", before, after)
        return classify(before, after, repo)
    except (OSError, ValueError, subprocess.CalledProcessError):
        return "review"


if __name__ == "__main__":
    print(classify_push(sys.argv[1], sys.argv[2], Path.cwd()))
