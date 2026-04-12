"""章別モジュールのローダ.

`chapters/01_math_basics/` のようにディレクトリ名が数字から始まるため、通常の
`import chapters.01_math_basics...` は Python の構文として成立しない.
本ヘルパは `importlib` を使って任意のパスのモジュールを動的に読み込み、
他章と名前衝突しないよう一意の論理名で登録する.

Usage:
    from cg_tutorial.loader import load_chapter_module
    vectors = load_chapter_module("01_math_basics", "pytorch", "vectors")
"""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from types import ModuleType

_ROOT = Path(__file__).resolve().parents[2]


def load_chapter_module(chapter: str, backend: str, module: str) -> ModuleType:
    """`chapters/{chapter}/{backend}/{module}.py` を動的ロードして返す.

    モジュールは `ch{chapter}.{backend}.{module}` という一意な論理名で
    `sys.modules` に登録されるため、他章の同名ファイルと衝突しない.
    """
    key = f"ch{chapter}.{backend}.{module}"
    if key in sys.modules:
        return sys.modules[key]

    path = _ROOT / "chapters" / chapter / backend / f"{module}.py"
    if not path.exists():
        raise FileNotFoundError(f"chapter module not found: {path}")

    spec = importlib.util.spec_from_file_location(key, path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules[key] = mod
    spec.loader.exec_module(mod)
    return mod
