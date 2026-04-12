"""Taichi ランタイムの初期化ヘルパ.

`ti.init` は **プロセス全体に一度だけ** 呼ぶのが安全. 複数の章を同時にロードしても
一度だけ初期化されるように集約する.
"""
from __future__ import annotations

_initialized = False


def init_taichi(arch: str = "cpu") -> None:
    global _initialized
    if _initialized:
        return
    import taichi as ti

    ti.init(arch=getattr(ti, arch), default_fp=ti.f32)
    _initialized = True
