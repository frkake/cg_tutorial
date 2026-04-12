"""第11章 デモ: プロシージャル雲 + 密度場スライス + 統合レンダラ."""
from __future__ import annotations

import sys
from pathlib import Path

import torch

_HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(_HERE))
from ray_marching import render  # noqa: E402
from volume_renderer import VolumeRenderer  # noqa: E402

from cg_tutorial.utils.image_io import save_image  # noqa: E402


def main() -> None:
    outputs = _HERE.parent / "outputs"

    img = render(128, 128, eye=torch.tensor([0.0, 0.0, 4.0]), samples=64)
    save_image(outputs / "volume.png", img.clamp(0, 1))

    vr = VolumeRenderer(samples=96)
    rendered, _ = vr.render(192, 192, eye=torch.tensor([0.0, 0.0, 4.0]))
    save_image(outputs / "volume_render.png", rendered.clamp(0, 1))

    slice_ = vr.density_slice(resolution=192, axis=2, coord=0.0)
    slice_norm = slice_ / slice_.max().clamp_min(1e-6)
    save_image(outputs / "density_field.png", slice_norm)

    print(f"✓ saved {outputs / 'volume.png'}")
    print(f"✓ saved {outputs / 'volume_render.png'}")
    print(f"✓ saved {outputs / 'density_field.png'}")


if __name__ == "__main__":
    main()
