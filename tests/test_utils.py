"""共通ユーティリティのテスト."""
from pathlib import Path

import numpy as np
import torch

from cg_tutorial.render.image import FrameBuffer
from cg_tutorial.utils.image_io import load_image, save_image
from cg_tutorial.utils.timer import Timer, timed


def test_timer_context_manager() -> None:
    with timed("foo") as t:
        sum(i * i for i in range(10_000))
    assert t.elapsed >= 0.0


def test_timer_direct() -> None:
    t = Timer()
    t.start()
    t.stop()
    assert t.elapsed >= 0.0


def test_save_and_load_image_roundtrip(tmp_path: Path) -> None:
    img = np.zeros((8, 8, 3), dtype=np.float32)
    img[:, :, 0] = 1.0
    out = save_image(tmp_path / "red.png", img, gamma=None)
    assert out.exists()
    back = load_image(out)
    assert back.shape == (8, 8, 3)
    assert back[0, 0, 0] > 0.9


def test_save_image_from_torch(tmp_path: Path) -> None:
    tensor = torch.ones(4, 4, 3) * 0.5
    out = save_image(tmp_path / "gray.png", tensor)
    assert out.exists()


def test_framebuffer_clear_and_save(tmp_path: Path) -> None:
    fb = FrameBuffer(16, 16, 3)
    fb.clear((0.2, 0.4, 0.6))
    assert torch.allclose(fb.color[0, 0], torch.tensor([0.2, 0.4, 0.6]))
    assert torch.isinf(fb.depth).all()
    fb.save(tmp_path / "fb.png")
