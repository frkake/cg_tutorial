# 第05章: ラスタライズ

```bash
uv run pytest chapters/05_rasterization/tests/
uv run python chapters/05_rasterization/pytorch/demo.py
```

## 構成
- `pytorch/rasterizer.py` — エッジ関数 + 全画素ループ + Z バッファ
- `pytorch/demo.py` — キューブを法線カラーでラスタライズ
