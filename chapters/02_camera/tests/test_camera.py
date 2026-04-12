"""第02章: カメラのテスト."""
import math

import torch

from cg_tutorial.loader import load_chapter_module

camera = load_chapter_module("02_camera", "pytorch", "camera")


def test_look_at_identity_case() -> None:
    V = camera.look_at(
        torch.tensor([0.0, 0.0, 3.0]),
        torch.tensor([0.0, 0.0, 0.0]),
        torch.tensor([0.0, 1.0, 0.0]),
    )
    p = torch.tensor([0.0, 0.0, 0.0, 1.0])
    out = V @ p
    assert torch.allclose(out[:3], torch.tensor([0.0, 0.0, -3.0]), atol=1e-5)


def test_perspective_projects_center_to_origin() -> None:
    P = camera.perspective(math.radians(60), 1.0, 0.1, 100.0)
    p = torch.tensor([0.0, 0.0, -1.0, 1.0])  # eye-space, -Z
    clip = P @ p
    ndc = clip[:3] / clip[3]
    assert torch.allclose(ndc[:2], torch.tensor([0.0, 0.0]), atol=1e-5)


def test_ndc_to_pixel_center() -> None:
    px = camera.ndc_to_pixel(torch.tensor([0.0, 0.0]), 100, 100)
    assert torch.allclose(px, torch.tensor([50.0, 50.0]))


def test_camera_project_points() -> None:
    cam = camera.Camera(
        eye=torch.tensor([0.0, 0.0, 3.0]),
        target=torch.tensor([0.0, 0.0, 0.0]),
        up=torch.tensor([0.0, 1.0, 0.0]),
        fov_y=math.radians(60),
        aspect=1.0,
        near=0.1,
        far=100.0,
        width=100,
        height=100,
    )
    pts = torch.tensor([[0.0, 0.0, 0.0]])
    pix, depth = cam.project_points(pts)
    assert torch.allclose(pix[0], torch.tensor([50.0, 50.0]), atol=1e-4)


def test_color_gamma_roundtrip() -> None:
    color = load_chapter_module("02_camera", "pytorch", "color")
    x = torch.tensor([0.1, 0.5, 0.9])
    y = color.srgb_to_linear(color.linear_to_srgb(x))
    assert torch.allclose(x, y, atol=1e-4)
