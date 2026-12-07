"""技能脚本的离线测试：不联网、不需要 CSMAR 账号、不需要真实 SDK。

用 `python -m unittest discover -s tests -v` 运行。
"""
from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
import zipfile
from argparse import Namespace
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = REPO_ROOT / "skills" / "csmar-data" / "scripts"


def load_script(filename: str):
    """按路径加载 scripts/ 下的模块（避免与标准库/第三方同名模块冲突）。"""
    path = SCRIPTS / filename
    spec = importlib.util.spec_from_file_location(f"csmar_{path.stem}", path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def run_script(filename: str, *args: str, env: dict | None = None) -> subprocess.CompletedProcess:
    merged = dict(os.environ)
    # 子进程的控制台编码在 Windows 上是 cp936，断言里都是中文，统一成 UTF-8
    merged["PYTHONIOENCODING"] = "utf-8"
    merged["PYTHONUTF8"] = "1"
    merged.update(env or {})
    return subprocess.run(
        [sys.executable, str(SCRIPTS / filename), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=merged,
    )


class CacheKeyTest(unittest.TestCase):
    def setUp(self) -> None:
        self.query = load_script("query.py")

    @staticmethod
    def _args(**kwargs) -> Namespace:
        base = dict(table="T", cols="A,B", cond="", start=None, end=None)
        base.update(kwargs)
        return Namespace(**base)

    def test_column_order_does_not_change_key(self) -> None:
        left = self.query.cache_key(self._args(cols="A,B"), 200000)
        right = self.query.cache_key(self._args(cols="B, A"), 200000)
        self.assertEqual(left, right)

    def test_other_fields_do_change_key(self) -> None:
        base = self.query.cache_key(self._args(), 200000)
        self.assertNotEqual(base, self.query.cache_key(self._args(cond="X=1"), 200000))
        self.assertNotEqual(base, self.query.cache_key(self._args(table="U"), 200000))
        self.assertNotEqual(base, self.query.cache_key(self._args(), 1000))

    def test_key_is_short_hex(self) -> None:
        key = self.query.cache_key(self._args(), 200000)
        self.assertEqual(len(key), 16)
        int(key, 16)


class ParseColsTest(unittest.TestCase):
    def setUp(self) -> None:
        self.query = load_script("query.py")

    def test_trims_and_splits(self) -> None:
        self.assertEqual(self.query.parse_cols(" Symbol , EndDate ,"), ["Symbol", "EndDate"])

    def test_empty_is_fatal(self) -> None:
        with self.assertRaises(SystemExit):
            self.query.parse_cols(" , ")


class CacheTest(unittest.TestCase):
    def setUp(self) -> None:
        self.query = load_script("query.py")
        self.tmp = tempfile.TemporaryDirectory()
        self.query.CACHE_DIR = Path(self.tmp.name)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_missing_cache(self) -> None:
        self.assertIsNone(self.query.read_cache("deadbeef"))

    def test_expired_cache_is_ignored(self) -> None:
        (self.query.CACHE_DIR / "k.json").write_text(
            json.dumps({"ts": time.time() - 4000}), encoding="utf-8"
        )
        (self.query.CACHE_DIR / "k.csv").write_text("a\n1\n", encoding="utf-8")
        self.assertIsNone(self.query.read_cache("k"))

    def test_fresh_cache_is_read(self) -> None:
        (self.query.CACHE_DIR / "k.json").write_text(
            json.dumps({"ts": time.time()}), encoding="utf-8"
        )
        (self.query.CACHE_DIR / "k.csv").write_text("a,b\n1,2\n", encoding="utf-8")
        frame = self.query.read_cache("k")
        self.assertIsNotNone(frame)
        self.assertEqual(list(frame.columns), ["a", "b"])


class TokenTest(unittest.TestCase):
    def setUp(self) -> None:
        self.query = load_script("query.py")
        self.tmp = tempfile.TemporaryDirectory()
        self.query.TOKEN_FILE = Path(self.tmp.name) / "token.txt"

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_absent_token(self) -> None:
        self.assertFalse(self.query.token_ok())

    def test_blank_first_line_is_not_a_token(self) -> None:
        self.query.TOKEN_FILE.write_text("\n0\n0\n", encoding="utf-8")
        self.assertFalse(self.query.token_ok())

    def test_token_present(self) -> None:
        self.query.TOKEN_FILE.write_text("abc\n0\n0\n", encoding="utf-8")
        self.assertTrue(self.query.token_ok())


class PullPaginationTest(unittest.TestCase):
    """用假的 SDK 服务对象验证分页拼接与缓存写盘。"""

    def setUp(self) -> None:
        import pandas as pd

        self.pd = pd
        self.query = load_script("query.py")
        self.tmp = tempfile.TemporaryDirectory()
        self.query.CACHE_DIR = Path(self.tmp.name) / "cache"
        self.query.CACHE_DIR.mkdir()

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def _args(self, **kwargs) -> Namespace:
        base = dict(
            table="STK_TEST",
            cols="Symbol,EndDate",
            cond="EndDate>='2020-12-31'",
            start="2020-01-01",
            end="2024-12-31",
            out=str(Path(self.tmp.name) / "out.csv"),
            page_size=2,
            pages=5,
            head=5,
            no_cache=False,
        )
        base.update(kwargs)
        return Namespace(**base)

    def _service(self, calls: list) -> object:
        pd = self.pd

        class Fake:
            def query_df(self, cols, cond, table, start, end):
                calls.append(cond)
                page = len(calls)
                rows = {1: 2, 2: 2, 3: 1}[page] if page in (1, 2, 3) else 0
                return pd.DataFrame({"Symbol": [f"{page}-{i}" for i in range(rows)]})

        return Fake()

    def test_pages_are_concatenated(self) -> None:
        calls: list[str] = []
        args = self._args()
        self.query.cmd_pull(self._service(calls), args)

        self.assertEqual(len(calls), 3)
        self.assertIn("limit 0,2", calls[0])
        self.assertIn("limit 2,2", calls[1])
        self.assertIn("limit 4,2", calls[2])
        out = self.pd.read_csv(args.out, dtype=str)
        self.assertEqual(len(out), 5)
        self.assertTrue(any(self.query.CACHE_DIR.glob("*.csv")))
        self.assertTrue(any(self.query.CACHE_DIR.glob("*.json")))

    def test_second_call_hits_cache(self) -> None:
        args = self._args()
        self.query.cmd_pull(self._service([]), args)

        class Exploding:
            def query_df(self, *a, **k):
                raise AssertionError("缓存未命中：30 分钟内同条件不应该再查一次")

        self.query.cmd_pull(Exploding(), self._args())

    def test_no_cache_flag_forces_query(self) -> None:
        self.query.cmd_pull(self._service([]), self._args())
        calls: list[str] = []
        self.query.cmd_pull(self._service(calls), self._args(no_cache=True))
        self.assertEqual(len(calls), 3)


class InstallSdkTest(unittest.TestCase):
    def setUp(self) -> None:
        self.installer = load_script("install_sdk.py")
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def _make_archive(self, inner: str, with_service: bool = True) -> Path:
        archive = self.root / "sdk.zip"
        with zipfile.ZipFile(archive, "w") as zf:
            zf.writestr(f"{inner}/config.ini", "conf.version=9.9.9\n")
            if with_service:
                zf.writestr(f"{inner}/CsmarService.py", "# fake\n")
        return archive

    def test_find_csmarapi_digs_through_extra_levels(self) -> None:
        nested = self.root / "CSMAR-PYTHON" / "csmarapi"
        nested.mkdir(parents=True)
        (nested / "CsmarService.py").write_text("# fake\n", encoding="utf-8")
        found = self.installer.find_csmarapi(self.root)
        self.assertIsNotNone(found)
        self.assertEqual(found.name, "csmarapi")

    def test_install_from_nested_zip(self) -> None:
        archive = self._make_archive("CSMAR-PYTHON/csmarapi")
        dest = self.root / "dest"
        result = run_script("install_sdk.py", str(archive), "--dest", str(dest))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertTrue((dest / "csmarapi" / "CsmarService.py").exists())
        self.assertTrue((dest / "csmarapi" / "config.ini").exists())

    def test_zip_slip_is_refused(self) -> None:
        archive = self.root / "evil.zip"
        with zipfile.ZipFile(archive, "w") as zf:
            zf.writestr("../escaped/CsmarService.py", "# nope\n")
        dest = self.root / "dest2"
        result = run_script("install_sdk.py", str(archive), "--dest", str(dest))
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("可疑路径", result.stdout + result.stderr)

    def test_archive_without_sdk_is_refused(self) -> None:
        archive = self._make_archive("docs", with_service=False)
        result = run_script("install_sdk.py", str(archive), "--dest", str(self.root / "dest3"))
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("没找到 csmarapi", result.stdout + result.stderr)

    def test_existing_target_requires_force(self) -> None:
        dest = self.root / "dest4"
        (dest / "csmarapi").mkdir(parents=True)
        archive = self._make_archive("csmarapi")
        result = run_script("install_sdk.py", str(archive), "--dest", str(dest))
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("--force", result.stdout + result.stderr)


class UpdateSdkTest(unittest.TestCase):
    def setUp(self) -> None:
        self.updater = load_script("update_sdk.py")

    def test_source_json_is_read(self) -> None:
        source = self.updater.load_source()
        self.assertEqual(source.get("version"), "1.0.2")
        self.assertTrue(source.get("url", "").endswith(".rar"))
        self.assertEqual(len(source.get("sha256", "")), 64)

    def test_read_version(self) -> None:
        version = self.updater.read_version(REPO_ROOT / "vendor" / "csmarapi")
        self.assertEqual(version, "1.0.2")

    def test_read_version_missing_dir(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            self.assertIsNone(self.updater.read_version(tmp))


class CliContractTest(unittest.TestCase):
    def test_help_without_sdk(self) -> None:
        result = run_script("query.py", "--help")
        self.assertEqual(result.returncode, 0)
        for sub in ("dbs", "tables", "fields", "preview", "count", "pull"):
            self.assertIn(sub, result.stdout)

    def test_missing_sdk_gives_actionable_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            env = {
                "CSMAR_HOME": str(Path(tmp) / "home"),
                "CSMAR_SDK_PATH": "",
                "PYTHONIOENCODING": "utf-8",
            }
            result = run_script("query.py", "dbs", env=env)
        self.assertEqual(result.returncode, 1)
        self.assertIn("没找到 CSMAR SDK", result.stdout + result.stderr)

    def test_doctor_runs_without_sdk(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            result = run_script("doctor.py", env={"CSMAR_HOME": str(Path(tmp) / "home")})
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("CSMAR 环境体检", result.stdout)


class NameOfTest(unittest.TestCase):
    def test_prefers_first_present_key(self) -> None:
        query = load_script("query.py")
        self.assertEqual(query.name_of({"databaseName": "EVA专题"}, "databaseName", "name"), "EVA专题")
        self.assertEqual(query.name_of({"name": "x"}, "databaseName", "name"), "x")
        self.assertEqual(query.name_of("plain"), "plain")


if __name__ == "__main__":
    unittest.main()
