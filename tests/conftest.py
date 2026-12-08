"""Fixture dùng chung cho các file test."""

from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
import yaml


@pytest.fixture
def base_config() -> dict[str, Any]:
    """Cấu hình giả hợp lệ, mỗi test nhận một bản mới."""
    return {
        "paths": {"raw_dir": "data/raw", "figure_dir": "ket_qua/hinh"},
        "data_loader": {"encoding": "utf-8"},
        "preprocess": {"save_interim": True},
        "visualizer": {"dpi": 150},
    }


@pytest.fixture
def write_yaml(tmp_path: Path) -> Callable[[Any], Path]:
    """Trả về hàm ghi dict (hoặc chuỗi thô) ra file yaml tạm."""

    def _write(content: Any) -> Path:
        path = tmp_path / "cau_hinh.yaml"
        if not isinstance(content, str):
            content = yaml.safe_dump(content, allow_unicode=True)
        path.write_text(content, encoding="utf-8")
        return path

    return _write