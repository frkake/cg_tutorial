"""pytest 共通設定 — taichi / pytorch3d の可用性に応じてスキップマーカを登録."""
import pytest

from cg_tutorial.backends import has_cuda, has_pytorch3d, has_taichi


def pytest_collection_modifyitems(config: pytest.Config, items: list[pytest.Item]) -> None:
    skip_taichi = pytest.mark.skip(reason="taichi が利用不可 (uv sync --extra taichi で追加)")
    skip_p3d = pytest.mark.skip(reason="pytorch3d が利用不可 (docs/setup.md 参照)")
    skip_gpu = pytest.mark.skip(reason="CUDA GPU が利用不可")
    for item in items:
        if "taichi" in item.keywords and not has_taichi():
            item.add_marker(skip_taichi)
        if "pytorch3d" in item.keywords and not has_pytorch3d():
            item.add_marker(skip_p3d)
        if "gpu" in item.keywords and not has_cuda():
            item.add_marker(skip_gpu)
