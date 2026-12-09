"""Fixture dùng chung cho các file test."""

from collections.abc import Callable
from pathlib import Path
from typing import Any

import pandas as pd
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


# ---------- Dữ liệu giả cho DataLoader ----------

@pytest.fixture
def make_csv(tmp_path: Path) -> Callable[..., Path]:
    """Trả về hàm tạo file csv giả.

    content là dict {tên cột: danh sách giá trị}, chuỗi thô hoặc bytes.
    """

    def _make(name: str, content: Any, folder: Path | None = None) -> Path:
        folder = tmp_path if folder is None else folder
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / name

        if isinstance(content, bytes):
            path.write_bytes(content)
        elif isinstance(content, str):
            path.write_text(content, encoding="utf-8")
        else:
            pd.DataFrame(content).to_csv(path, index=False, encoding="utf-8")
        return path

    return _make


@pytest.fixture
def fake_tables() -> dict[str, dict[str, list[Any]]]:
    """Nội dung 3 bảng giả. Đơn 00003 cố ý không có sản phẩm nào."""
    return {
        "olist_orders_dataset.csv": {
            "order_id": ["00001", "00002", "00003"],
            "order_status": ["delivered", "delivered", "canceled"],
        },
        "olist_order_items_dataset.csv": {
            "order_id": ["00001", "00001", "00002"],
            "product_id": ["007", "008", "007"],
            "price": [10.5, 20.0, 10.5],
        },
        "olist_products_dataset.csv": {
            "product_id": ["007", "008"],
            "product_category_name": ["đồ chơi", "sách"],
        },
    }


@pytest.fixture
def raw_dir(tmp_path: Path, make_csv, fake_tables) -> Path:
    """Thư mục raw/ giả có đủ 3 file. Bảng ghép đúng sẽ có 3 dòng, 5 cột."""
    folder = tmp_path / "raw"
    for name, content in fake_tables.items():
        make_csv(name, content, folder)
    return folder


@pytest.fixture
def loader_config(raw_dir: Path) -> dict[str, dict[str, Any]]:
    """Cấu hình đầy đủ cho DataLoader, giống kết quả của get_sections."""
    return {
        "data_loader": {"encoding": "utf-8"},
        "paths": {"raw_dir": raw_dir},
    }


@pytest.fixture
def configured_loader(loader_config):
    """DataLoader đã apply_config sẵn."""
    # import bên trong để lỗi ở data_loader.py không làm hỏng test khác
    from data_analysis_project.data_loader import DataLoader

    loader = DataLoader()
    loader.apply_config(loader_config)
    return loader