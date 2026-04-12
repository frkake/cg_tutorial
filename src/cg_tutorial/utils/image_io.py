"""画像の読み書き — numpy / torch いずれも扱える."""
from __future__ import annotations

from pathlib import Path
from typing import Union

import imageio.v3 as iio
import numpy as np
import torch

ArrayLike = Union[np.ndarray, torch.Tensor]


def _to_numpy(image: ArrayLike) -> np.ndarray:
    if isinstance(image, torch.Tensor):
        return image.detach().cpu().numpy()
    return np.asarray(image)


def save_image(path: str | Path, image: ArrayLike, *, gamma: float | None = 2.2) -> Path:
    """画像を保存する.

    Args:
        path: 保存先 (拡張子から形式を自動判定 — .png/.jpg は LDR, .hdr/.exr は HDR).
        image: (H, W) / (H, W, 3) / (H, W, 4) の numpy 配列または torch テンソル.
               float の場合は [0, 1] を想定し、gamma 指定時はガンマ補正して uint8 で保存する.
        gamma: LDR 保存時のガンマ値 (None で無効化).

    Returns:
        実際に書き込まれたパス.
    """
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    arr = _to_numpy(image)

    is_hdr = path.suffix.lower() in {".hdr", ".exr"}
    if is_hdr:
        iio.imwrite(path, arr.astype(np.float32))
        return path

    # LDR
    if arr.dtype.kind == "f":
        arr = np.clip(arr, 0.0, 1.0)
        if gamma is not None:
            arr = arr ** (1.0 / gamma)
        arr = (arr * 255.0 + 0.5).astype(np.uint8)
    iio.imwrite(path, arr)
    return path


def load_image(path: str | Path, *, as_float: bool = True) -> np.ndarray:
    """画像を numpy 配列として読み込む."""
    arr = iio.imread(Path(path))
    if as_float and arr.dtype == np.uint8:
        arr = arr.astype(np.float32) / 255.0
    return arr
