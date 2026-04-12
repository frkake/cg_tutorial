"""第09章: PyTorch3D 版ライトのテスト."""
import pytest

from cg_tutorial.loader import load_chapter_module


@pytest.mark.pytorch3d
def test_pytorch3d_lights_constructable() -> None:
    m = load_chapter_module("09_lighting", "pytorch3d", "lights")
    pl = m.make_point_light((1.0, 2.0, 3.0))
    dl = m.make_directional_light((-1.0, -1.0, -1.0))
    al = m.make_ambient_light()
    assert pl is not None and dl is not None and al is not None
