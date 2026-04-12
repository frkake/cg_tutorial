"""全章のサンプルを一括実行するスクリプト.

各章の `pytorch/` 配下に `demo.py` がある場合、それを実行して出力画像を `outputs/` に書き出す。
"""
from __future__ import annotations

import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def main() -> int:
    chapters = sorted((ROOT / "chapters").glob("*/pytorch/demo.py"))
    failed: list[str] = []
    for demo in chapters:
        chapter_name = demo.parent.parent.name
        print(f"▶ {chapter_name}")
        try:
            subprocess.run(["uv", "run", "python", str(demo)], check=True, cwd=ROOT)
        except subprocess.CalledProcessError:
            failed.append(chapter_name)
            print(f"  ✗ {chapter_name} failed")
    if failed:
        print(f"\n{len(failed)} chapter(s) failed: {failed}")
        return 1
    print(f"\n✓ all {len(chapters)} chapters ran")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
