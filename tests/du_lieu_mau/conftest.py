# tests/conftest.py
from pathlib import Path

import pytest

from data_analysis_project import DataLoader


# ---------- Lớp 2: ConfigLoader ----------

YAML_GIA = """\
paths:
  raw_dir: data/raw
data_loader:
  encoding: utf-8
"""


@pytest.fixture
def file_yaml_gia(tmp_path: Path) -> Path:
    """Ghi một file yaml hợp lệ vào thư mục tạm, trả về đường dẫn."""
    file_yaml = tmp_path / "cau_hinh.yaml"
    file_yaml.write_text(YAML_GIA, encoding="utf-8")
    return file_yaml


# ---------- Lớp 3: DataLoader ----------

@pytest.fixture
def thu_muc_raw_gia(tmp_path: Path) -> Path:
    """Tạo thư mục raw/ có 3 file csv nhỏ, đúng tên mà nap_du_lieu đã hard-code."""
    raw = tmp_path / "raw"
    raw.mkdir()
    (raw / "olist_orders_dataset.csv").write_text(
        "order_id,order_status\n"
        "o1,delivered\n"
        "o2,delivered\n",
        encoding="utf-8",
    )
    (raw / "olist_order_items_dataset.csv").write_text(
        "order_id,product_id,price\n"
        "o1,p1,10\n"
        "o1,p2,20\n"
        "o2,p1,30\n",
        encoding="utf-8",
    )
    (raw / "olist_products_dataset.csv").write_text(
        "product_id,product_category_name\n"
        "p1,cat_a\n"
        "p2,cat_b\n",
        encoding="utf-8",
    )
    return raw


@pytest.fixture
def config_gia(thu_muc_raw_gia: Path) -> dict:
    """Dict config đúng dạng DataPipeline đưa vào apply_config, viết tay, không qua yaml."""
    return {
        "data_loader": {"encoding": "utf-8"},
        "paths": {"raw_dir": thu_muc_raw_gia},
    }


@pytest.fixture
def loader_da_cau_hinh(config_gia: dict) -> DataLoader:
    """DataLoader thật, đã apply_config hợp lệ."""
    loader = DataLoader()
    loader.apply_config(config_gia)
    return loader