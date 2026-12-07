"""仓库卫生检查：文件齐全、元数据自洽、README 里没有占位符、vendor 记录与副本一致。

这些检查对应 STANDARD.md 里「陌生人 30 秒内能不能把它跑起来」的那几条硬指标。
"""
from __future__ import annotations

import hashlib
import json
import re
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]

try:  # CI 装了 PyYAML；本地没装时相关用例跳过，其它用例照跑
    import yaml
except ImportError:  # pragma: no cover
    yaml = None

PLACEHOLDERS = ("OWNER", "YOURNAME", "your-name", "<你的名字>", "<repo>", "<repo-url>", "TODO", "xxx")
VENDOR_FILES = ("config.ini", "CsmarService.py", "ReportUtil.py", "UrlUtil.py", "__init__.py")


def read(rel: str) -> str:
    return (REPO_ROOT / rel).read_text(encoding="utf-8")


class RootFilesTest(unittest.TestCase):
    def test_required_files_exist(self) -> None:
        for rel in (
            "README.md",
            "README.en.md",
            "LICENSE",
            "NOTICE",
            "CHANGELOG.md",
            "CONTRIBUTING.md",
            "SECURITY.md",
            ".gitignore",
            ".editorconfig",
            "package.json",
            "index.js",
            "cordis.patch.yml",
            "requirements-dev.txt",
            "ruff.toml",
            ".github/workflows/ci.yml",
            ".github/dependabot.yml",
            ".github/PULL_REQUEST_TEMPLATE.md",
            ".github/ISSUE_TEMPLATE/bug_report.yml",
            ".github/ISSUE_TEMPLATE/feature_request.yml",
            ".github/ISSUE_TEMPLATE/config.yml",
        ):
            with self.subTest(file=rel):
                self.assertTrue((REPO_ROOT / rel).is_file(), f"缺少 {rel}")

    def test_no_credentials_tracked(self) -> None:
        for name in ("token.txt", ".env", "state/credentials.json"):
            self.assertFalse((REPO_ROOT / name).exists(), f"{name} 不应出现在仓库里")
        dumped = [p.relative_to(REPO_ROOT).as_posix() for p in REPO_ROOT.rglob("token.txt")]
        self.assertEqual(dumped, [])

    def test_gitignore_blocks_secrets_and_outputs(self) -> None:
        ignored = read(".gitignore")
        for pattern in ("token.txt", ".csmar/", "*.csv", "__pycache__/"):
            self.assertIn(pattern, ignored)


class PackageJsonTest(unittest.TestCase):
    def setUp(self) -> None:
        self.pkg = json.loads(read("package.json"))

    def test_identity_and_version(self) -> None:
        self.assertEqual(self.pkg["name"], "dsh-csmar")
        self.assertEqual(self.pkg["version"], "1.0.0")
        self.assertEqual(self.pkg["license"], "MIT")
        self.assertEqual(self.pkg["type"], "module")
        self.assertEqual(self.pkg["main"], "index.js")

    def test_bundle_patch_is_declared_and_present(self) -> None:
        patch = self.pkg["dsh"]["bundle"]["patch"]
        self.assertEqual(patch, "./cordis.patch.yml")
        self.assertTrue((REPO_ROOT / patch.lstrip("./")).is_file())

    def test_files_field_covers_shipped_content(self) -> None:
        files = set(self.pkg["files"])
        for expected in ("index.js", "cordis.patch.yml", "skills", "vendor", "locale/*.json", "LICENSE"):
            self.assertIn(expected, files)

    def test_exports_point_at_existing_files(self) -> None:
        for key, target in self.pkg["exports"].items():
            if "*" in target:
                continue
            with self.subTest(export=key):
                self.assertTrue((REPO_ROOT / target.lstrip("./")).is_file(), f"{key} -> {target}")


class BundlePatchTest(unittest.TestCase):
    def test_patch_mentions_the_plugin(self) -> None:
        raw = read("cordis.patch.yml")
        self.assertIn("dsh-csmar", raw)
        self.assertIn("insert", raw)

    @unittest.skipIf(yaml is None, "PyYAML 未安装")
    def test_patch_is_valid_yaml(self) -> None:
        parsed = yaml.safe_load(read("cordis.patch.yml"))
        self.assertIsInstance(parsed, list)
        entry = parsed[0]["insert"][0]
        self.assertEqual(entry["id"], "dsh-csmar")
        self.assertEqual(entry["name"], "dsh-csmar")


class SkillTest(unittest.TestCase):
    def setUp(self) -> None:
        self.text = read("skills/csmar-data/SKILL.md")

    def test_frontmatter(self) -> None:
        self.assertTrue(self.text.startswith("---\n"))
        block = self.text.split("---", 2)[1]
        self.assertIn("name: csmar-data", block)
        self.assertIn("description:", block)
        self.assertGreater(len(block.split("description:", 1)[1].strip()), 40)

    def test_every_script_referenced_in_skill_md_exists(self) -> None:
        scripts = REPO_ROOT / "skills" / "csmar-data" / "scripts"
        names = {p.name for p in scripts.glob("*.py")}
        self.assertEqual(
            names,
            {"query.py", "install_sdk.py", "doctor.py", "update_sdk.py"},
        )
        for name in names:
            with self.subTest(script=name):
                self.assertIn(name, self.text, f"SKILL.md 没提到 {name}，等于孤儿文件")

    def test_references_are_present_and_non_empty(self) -> None:
        refs = REPO_ROOT / "skills" / "csmar-data" / "references"
        files = sorted(p.name for p in refs.glob("*.md"))
        self.assertEqual(files, ["api-reference.md", "limits-and-errors.md", "table-codes.md"])
        for name in files:
            with self.subTest(ref=name):
                self.assertGreater(len((refs / name).read_text(encoding="utf-8")), 500)

    def test_limits_are_documented(self) -> None:
        for phrase in ("20 万条", "30 分钟", "Windows", "token.txt"):
            self.assertIn(phrase, self.text)


class VendorTest(unittest.TestCase):
    def setUp(self) -> None:
        self.vendor = REPO_ROOT / "vendor"
        self.source = json.loads((self.vendor / "SOURCE.json").read_text(encoding="utf-8"))

    def test_files_present(self) -> None:
        for name in VENDOR_FILES:
            with self.subTest(file=name):
                self.assertTrue((self.vendor / "csmarapi" / name).is_file())

    def test_notice_and_source_agree_on_version(self) -> None:
        config = (self.vendor / "csmarapi" / "config.ini").read_text(encoding="utf-8")
        match = re.search(r"conf\.version=(\S+)", config)
        self.assertIsNotNone(match)
        self.assertEqual(match.group(1), self.source["version"])
        self.assertIn(self.source["version"], (self.vendor / "NOTICE.md").read_text(encoding="utf-8"))

    def test_source_json_is_well_formed(self) -> None:
        self.assertTrue(self.source["url"].startswith("https://data.csmar.com/"))
        self.assertEqual(len(self.source["sha256"]), 64)
        int(self.source["sha256"], 16)
        self.assertGreater(self.source["bytes"], 10000)

    def test_notice_states_third_party_ownership(self) -> None:
        notice = (self.vendor / "NOTICE.md").read_text(encoding="utf-8")
        self.assertIn("深圳希施玛", notice)
        self.assertIn("不在本插件", notice)
        root_notice = read("NOTICE")
        self.assertIn("vendor/csmarapi/", root_notice)

    def test_vendor_byte_fingerprint_is_stable(self) -> None:
        """记录当前副本的指纹：任何人改动 vendor/ 都会让这条失败。"""
        digest = hashlib.sha256()
        for name in VENDOR_FILES:
            digest.update(name.encode())
            digest.update((self.vendor / "csmarapi" / name).read_bytes())
        # 与官方 csmarapi.rar（32,160 字节）解压结果一致，改动即破坏可复现性
        self.assertEqual(
            digest.hexdigest().upper(),
            "5A9B7A18493AF0D1464DECB61E6E5D8C63481ECCFF617F689A31DA25AC7A3BA8",
        )


class ReadmeTest(unittest.TestCase):
    def test_no_placeholders_left(self) -> None:
        for rel in ("README.md", "README.en.md"):
            text = read(rel)
            for token in PLACEHOLDERS:
                with self.subTest(file=rel, token=token):
                    self.assertNotIn(token, text, f"{rel} 仍有占位符 {token}")

    def test_language_switch_links_are_reciprocal(self) -> None:
        self.assertIn("README.en.md", read("README.md"))
        self.assertIn("README.md", read("README.en.md"))

    def test_clone_url_is_real(self) -> None:
        for rel in ("README.md", "README.en.md"):
            text = read(rel)
            for url in re.findall(r"github\.com/([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+)", text):
                with self.subTest(file=rel, repo=url):
                    self.assertEqual(url[0], "HeIIoAgain")
                    self.assertIn(url[1].split(".git")[0], ("dsh-csmar-api", "dsh-csmar"))

    def test_badges_use_this_repository(self) -> None:
        text = read("README.md")
        self.assertIn("HeIIoAgain/dsh-csmar-api/actions/workflows/ci.yml/badge.svg", text)
        self.assertNotIn("OWNER", text)

    def test_license_scope_is_disclosed(self) -> None:
        text = read("README.md")
        self.assertIn("MIT", text)
        self.assertIn("vendor/NOTICE.md", text)

    def test_readme_documents_name_mismatch(self) -> None:
        text = read("README.md")
        self.assertIn("dsh-csmar-api", text)
        self.assertIn("dsh-csmar", text)


class LicenseTest(unittest.TestCase):
    def test_mit_for_own_code(self) -> None:
        text = read("LICENSE")
        self.assertIn("MIT License", text)
        self.assertIn("2026", text)
        self.assertIn("HeIIoAgain", text)

    def test_third_party_scope_is_disclosed(self) -> None:
        """LICENSE 保持纯 MIT 文本（GitHub 才认得出 MIT），范围声明放 NOTICE 里。"""
        self.assertIn("vendor/csmarapi/", read("NOTICE"))
        self.assertNotIn("vendor/", read("LICENSE"))
        self.assertIn("vendor/csmarapi/", read("README.md"))


class CiTest(unittest.TestCase):
    @unittest.skipIf(yaml is None, "PyYAML 未安装")
    def test_workflow_matrix_and_steps(self) -> None:
        wf = yaml.safe_load(read(".github/workflows/ci.yml"))
        jobs = wf["jobs"]
        self.assertEqual(sorted(jobs), ["node", "python"])
        py = jobs["python"]
        self.assertEqual(py["strategy"]["matrix"]["python-version"], ["3.10", "3.11", "3.12"])
        node = jobs["node"]
        self.assertEqual(node["strategy"]["matrix"]["node-version"], ["20", "22"])
        commands = json.dumps(jobs, ensure_ascii=False)
        self.assertIn("unittest discover", commands)
        self.assertIn("node --test", commands)
        self.assertIn("ruff check", commands)


if __name__ == "__main__":
    unittest.main()
