"""第09章: ライト (PyTorch3D 版).

PyTorch3D は `PointLights`, `DirectionalLights`, `AmbientLights` を標準提供.
本ファイルは生成して `HardPhongShader` に渡すラッパ.

完全なコード: chapters/09_lighting/pytorch3d/lights.py
"""
import torch

try:
    from pytorch3d.renderer import AmbientLights, DirectionalLights, PointLights

    AVAILABLE = True
except ImportError:  # pragma: no cover
    AVAILABLE = False


def make_point_light(position: tuple[float, float, float]):
    if not AVAILABLE:
        raise ImportError("pytorch3d is required")
    return PointLights(location=torch.tensor([list(position)], dtype=torch.float32))


def make_directional_light(direction: tuple[float, float, float]):
    if not AVAILABLE:
        raise ImportError("pytorch3d is required")
    return DirectionalLights(direction=torch.tensor([list(direction)], dtype=torch.float32))


def make_ambient_light():
    if not AVAILABLE:
        raise ImportError("pytorch3d is required")
    return AmbientLights()
