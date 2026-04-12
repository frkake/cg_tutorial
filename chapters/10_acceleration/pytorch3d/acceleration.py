"""第10章: PyTorch3D の内部加速構造 (解説モジュール).

PyTorch3D は 1 次 API として BVH / KD-tree を公開していないが、`MeshRasterizer`
はレンダリング時に内部でタイル化 + bin ソート (coarse/fine ラスタライザ) を行い、
各ピクセルに近いフェースだけを厳密テストする. これは BVH に相当する空間加速
メカニズムで、ユーザはパラメータ `bin_size` と `max_faces_per_bin` で制御する.

本ファイルはドキュメント + 最小ラッパー. `RasterizationSettings` から
パラメータを作る薄いヘルパを提供するだけで、実際の加速自体は PyTorch3D が
担当する.

参考: https://pytorch3d.readthedocs.io/en/latest/modules/renderer/mesh/rasterizer.html
完全なコード: chapters/10_acceleration/pytorch3d/acceleration.py
"""
from __future__ import annotations

from dataclasses import dataclass

try:
    from pytorch3d.renderer import RasterizationSettings

    AVAILABLE = True
except ImportError:  # pragma: no cover
    AVAILABLE = False


@dataclass
class AccelSettings:
    """PyTorch3D のビンベース加速を制御するパラメータ.

    - `image_size`: 出力解像度. タイル数は image_size / bin_size に比例
    - `bin_size`: 1 ビン (タイル) の辺ピクセル数. None で自動
    - `max_faces_per_bin`: 各ビン内で保持する最大フェース数 (溢れは警告)
    - `blur_radius`: 0 より大でソフトラスタ (微分可能化、第12章で使用)
    """

    image_size: int = 256
    bin_size: int | None = None
    max_faces_per_bin: int | None = None
    blur_radius: float = 0.0

    def to_raster_settings(self) -> "RasterizationSettings":
        if not AVAILABLE:
            raise ImportError("pytorch3d is required for RasterizationSettings")
        return RasterizationSettings(
            image_size=self.image_size,
            blur_radius=self.blur_radius,
            faces_per_pixel=1,
            bin_size=self.bin_size,
            max_faces_per_bin=self.max_faces_per_bin,
        )


def explain() -> str:
    """教材用の短い解説文字列."""
    return (
        "PyTorch3D の MeshRasterizer は coarse ラスタライザで画像をビン (タイル) "
        "に分割し、各ビンに重なるフェース index だけを fine パスで使う. これにより "
        "ピクセルごとの faces_per_pixel 判定は O(F) ではなく O(F_bin) になる. "
        "BVH ではなくスクリーン空間ビン + SoA だが、加速の目的は同じ."
    )
