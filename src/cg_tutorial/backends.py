"""オプショナルバックエンドの可用性判定 — taichi / pytorch3d 等."""
from __future__ import annotations

import importlib
from functools import cache


@cache
def has_taichi() -> bool:
    try:
        importlib.import_module("taichi")
        return True
    except Exception:
        return False


@cache
def has_pytorch3d() -> bool:
    try:
        importlib.import_module("pytorch3d")
        return True
    except Exception:
        return False


@cache
def has_cuda() -> bool:
    try:
        import torch

        return bool(torch.cuda.is_available())
    except Exception:
        return False
