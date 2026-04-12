"""第01章: クォータニオンのテスト."""
import math

import torch

from cg_tutorial.loader import load_chapter_module

quat = load_chapter_module("01_math_basics", "pytorch", "quaternions")


def test_identity_quat_is_identity_matrix() -> None:
    q = quat.identity()
    M = quat.to_matrix(q)
    assert torch.allclose(M, torch.eye(4), atol=1e-6)


def test_axis_angle_y_90deg() -> None:
    q = quat.from_axis_angle(torch.tensor([0.0, 1.0, 0.0]), math.pi / 2)
    M = quat.to_matrix(q)
    p = torch.tensor([1.0, 0.0, 0.0, 1.0])
    out = (M @ p)[:3]
    assert torch.allclose(out, torch.tensor([0.0, 0.0, -1.0]), atol=1e-5)


def test_multiply_is_composition() -> None:
    q1 = quat.from_axis_angle(torch.tensor([0.0, 0.0, 1.0]), math.pi / 4)
    q2 = quat.from_axis_angle(torch.tensor([0.0, 0.0, 1.0]), math.pi / 4)
    q = quat.multiply(q1, q2)
    # total rotation should be 90 deg around Z
    M = quat.to_matrix(q)
    p = torch.tensor([1.0, 0.0, 0.0, 1.0])
    out = (M @ p)[:3]
    assert torch.allclose(out, torch.tensor([0.0, 1.0, 0.0]), atol=1e-5)


def test_slerp_endpoints() -> None:
    q0 = quat.identity()
    q1 = quat.from_axis_angle(torch.tensor([1.0, 0.0, 0.0]), math.pi / 2)
    assert torch.allclose(quat.slerp(q0, q1, 0.0), q0, atol=1e-6)
    assert torch.allclose(quat.slerp(q0, q1, 1.0), q1, atol=1e-6)


def test_slerp_midpoint_normalized() -> None:
    q0 = quat.identity()
    q1 = quat.from_axis_angle(torch.tensor([0.0, 1.0, 0.0]), math.pi / 2)
    qm = quat.slerp(q0, q1, 0.5)
    assert math.isclose(qm.norm().item(), 1.0, rel_tol=1e-5)
