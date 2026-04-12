"""marimo (.py) ノートブックを Jupyter (.ipynb) 形式に変換する.

marimo ノートブックは `chapters/*/notebooks/*.py` に配置されています。
本スクリプトは配布・互換性用に `.ipynb` を生成します。原本は常に marimo 版です。

実行:
    uv run python scripts/convert_notebooks.py                 # 全ノートブックを変換
    uv run python scripts/convert_notebooks.py chapters/01_*   # 特定章のみ
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def convert(path: Path) -> bool:
    """marimo export を使って .ipynb を生成する."""
    out = path.with_suffix(".ipynb")
    try:
        subprocess.run(
            ["uv", "run", "marimo", "export", "ipynb", str(path), "-o", str(out)],
            check=True,
            cwd=ROOT,
        )
        print(f"  ✓ {path} → {out}")
        return True
    except subprocess.CalledProcessError as e:
        print(f"  ✗ {path}: {e}")
        return False


def main(argv: list[str]) -> int:
    patterns = argv or ["chapters/*/notebooks/*.py"]
    count = 0
    ok = 0
    for pattern in patterns:
        for p in sorted(ROOT.glob(pattern)):
            if p.is_file() and p.suffix == ".py":
                count += 1
                if convert(p):
                    ok += 1
    print(f"\nconverted {ok}/{count}")
    return 0 if ok == count else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
