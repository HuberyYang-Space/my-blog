"""真实 Git 树对照，不建提交，不触碰工程工作树。"""
import subprocess
import tempfile
import unittest
from pathlib import Path

from classify_changes import classify, classify_push


class TestClassification(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.repo = Path(scratch.name)
        self.git("init", "-q")
        self.before = self.tree({"README.md": "old", "app/main.ts": "old"})

    def git(self, *args):
        return subprocess.check_output(["git", *args], cwd=self.repo).decode().strip()

    def tree(self, edits):
        for name, content in edits.items():
            path = self.repo / name
            path.parent.mkdir(exist_ok=True, parents=True)
            if content is None:
                path.unlink()
            else:
                path.write_text(content)
        self.git("add", "-A")
        return self.git("write-tree")

    def check(self, expected, changes):
        self.assertEqual(expected, classify(self.before, self.tree(changes), self.repo))

    def test_docs(self):
        self.check("docs", {"README.md": "en", "README.zh-CN.md": "zh",
                            ".github/media/cover.png": "a", ".github/media/cover-small.png": "b"})

    def test_guides_and_published_posts(self):
        self.check("docs", {"AGENTS.md": "guide", ".docs/style-and-authoring.md": "style"})
        self.check("app", {"content/blog/post.md": "post", "README.md": "new"})

    def test_nested_configuration(self):
        for name in ("app/package.json", "app/sub/pnpm-lock.yaml", "app/.npmrc",
                     "app/tsconfig.app.json", "app/mdc.config.ts", "app/.env.local"):
            with self.subTest(name=name):
                try:
                    self.check("review", {name: "config"})
                finally:
                    (self.repo / name).unlink()

    def test_nested_configuration_overrides_app(self):
        self.check("review", {"app/main.ts": "new", "app/lib/package.json": "config"})

    def test_search_entry_requires_review(self):
        self.check("review", {"app/config.ts": "site"})

    def test_search_entry_overrides_post(self):
        self.check("review", {"app/config.ts": "site", "content/blog/post.md": "post"})

    def test_app(self):
        self.check("app", {"app/main.ts": "new"})

    def test_mixed(self):
        self.check("app", {"README.md": "new", "app/main.ts": "new"})

    def test_rename_from_runtime(self):
        self.check("app", {"app/main.ts": None, "README.zh-CN.md": "old"})

    def test_delete_app(self):
        self.check("app", {"app/main.ts": None})

    def test_non_display_image(self):
        self.check("app", {"app/icon-192.png": "changed"})

    def test_nested_readme_is_runtime(self):
        self.check("app", {"app/README.md": "new"})

    def test_other_image(self):
        self.check("review", {".github/media/other.png": "new"})

    def test_workflow_overrides_app(self):
        self.check("review", {"app/main.ts": "new", ".github/workflows/deploy.yml": "v2"})

    def test_unknown_and_control_chars(self):
        self.check("review", {"README.md\nREADME.zh-CN.md": "new"})

    def test_symlink(self):
        (self.repo / "README.zh-CN.md").symlink_to("app/main.ts")
        self.check("review", {})

    def test_mode_change(self):
        (self.repo / "README.md").chmod(0o755)
        self.check("review", {})

    def test_empty(self):
        self.check("review", {})

    def test_unavailable(self):
        for invalid in ("", "HEAD", "0" * 40, "1" * 40, "--stat", self.before):
            with self.subTest(invalid=invalid):
                self.assertEqual("review", classify_push(invalid, self.before, self.repo))


if __name__ == "__main__":
    unittest.main()
