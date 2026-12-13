"""Test cho DataLoader. Mọi dữ liệu đều là dữ liệu giả."""

import re

import pandas as pd
import pytest

from data_analysis_project.data_loader import DataLoader
from data_analysis_project.exceptions import (
    ConfigError,
    DataLoadError,
    DataValidationError,
)


def exact(message: str) -> str:
    """Escape thông báo lỗi để dùng với match (đường dẫn Windows có dấu \\)."""
    return re.escape(message)


# ---------- Cấu hình ----------

def test_load_normally(configured_loader):
    """Cấu hình đủ: nạp và ghép đúng 3 bảng."""
    df = configured_loader.nap_du_lieu()

    assert configured_loader.is_configured
    assert df.shape == (3, 5)
    assert configured_loader.row_count == 3
    assert configured_loader.col_count == 5
    assert set(df["order_id"]) == {"00001", "00002"}


@pytest.mark.parametrize(
    "section, key",
    [
        ("data_loader", None),
        ("paths", None),
        ("data_loader", "encoding"),
        ("paths", "raw_dir"),
    ],
)
def test_missing_config_key(loader_config, section, key):
    """Thiếu một section hoặc key bất kỳ: ConfigError."""
    if key is None:
        del loader_config[section]
    else:
        del loader_config[section][key]
    loader = DataLoader()

    with pytest.raises(ConfigError):
        loader.apply_config(loader_config)

    assert not loader.is_configured


def test_load_without_config(raw_dir):
    """Chưa apply_config: ConfigError."""
    with pytest.raises(ConfigError, match=exact("DataLoader chưa được nạp config.")):
        DataLoader().nap_du_lieu(raw_dir)


@pytest.mark.parametrize("empty", [None, "", [], {}])
def test_empty_encoding_uses_default(loader_config, empty):
    """encoding rỗng: dùng _default_encoding và vẫn chạy bình thường."""
    loader_config["data_loader"]["encoding"] = empty
    loader = DataLoader()
    loader.apply_config(loader_config)

    df = loader.nap_du_lieu()

    assert "đồ chơi" in set(df["product_category_name"])


# ---------- Thư mục và file ----------

def test_raw_dir_not_found(configured_loader, tmp_path):
    """Thư mục raw không tồn tại: DataLoadError."""
    folder = tmp_path / "khong_co"

    with pytest.raises(DataLoadError, match=exact(f"Folder {folder} không tồn tại.")):
        configured_loader.nap_du_lieu(folder)


def test_raw_dir_is_not_directory(configured_loader, make_csv):
    """Đường dẫn raw là một file: DataLoadError."""
    file_path = make_csv("a.csv", "x\n1\n")
    message = f"Đường dẫn {file_path} không phải là thư mục."

    with pytest.raises(DataLoadError, match=exact(message)):
        configured_loader.nap_du_lieu(file_path)


def test_locate_files_missing_two(configured_loader, make_csv, tmp_path):
    """Thiếu 2 file: thông báo nêu cả hai tên."""
    make_csv("a.csv", "x\n1\n")
    message = f"Thiếu file trong thư mục {tmp_path}: b.csv, c.csv"

    with pytest.raises(DataLoadError, match=exact(message)):
        configured_loader._locate_files(tmp_path, ["a.csv", "b.csv", "c.csv"])


def test_read_csv_file_not_found(configured_loader, tmp_path):
    """File không tồn tại: DataLoadError."""
    file_path = tmp_path / "khong_co.csv"
    message = f"Đường dẫn {file_path} không tồn tại."

    with pytest.raises(DataLoadError, match=exact(message)):
        configured_loader._read_csv(file_path)


def test_read_csv_path_is_not_file(configured_loader, tmp_path):
    """Đường dẫn là thư mục: DataLoadError."""
    message = f"Không tìm thấy file {tmp_path}."

    with pytest.raises(DataLoadError, match=exact(message)):
        configured_loader._read_csv(tmp_path)


@pytest.mark.parametrize(
    "content",
    [
        "",                          # file rỗng -> EmptyDataError
        "a,b\n1,2\n3,4,5\n",         # dòng thừa cột -> ParserError
        b"a,b\n\xff\xfe,1\n",        # không phải utf-8 -> UnicodeDecodeError
    ],
    ids=["empty", "bad_row", "bad_encoding"],
)
def test_read_csv_pandas_error(configured_loader, make_csv, content):
    """Lỗi của pandas được bọc thành DataLoadError."""
    file_path = make_csv("hong.csv", content)

    with pytest.raises(DataLoadError, match=exact(f"Không đọc được file {file_path}: ")):
        configured_loader._read_csv(file_path)


def test_read_csv_missing_key_columns(configured_loader, make_csv):
    """Thiếu cột khóa: DataValidationError nêu tên các cột thiếu."""
    file_path = make_csv("a.csv", {"price": [1, 2]})
    message = f"Thiếu cột order_id,product_id trong file {file_path}"

    with pytest.raises(DataValidationError, match=exact(message)):
        configured_loader._read_csv(file_path, key_columns=["order_id", "product_id"])


# ---------- Ghép bảng ----------

@pytest.mark.parametrize(
    "first, second",
    [
        ({"x": ["1"]}, {"order_id": ["1"]}),
        ({"order_id": ["1"]}, {"x": ["1"]}),
    ],
    ids=["missing_in_first", "missing_in_second"],
)
def test_merge_missing_column(configured_loader, first, second):
    """Thiếu cột để ghép ở một trong hai bảng: DataValidationError."""
    message = "Cột order_id không tồn tại ở bảng"

    with pytest.raises(DataValidationError, match=exact(message)):
        configured_loader._merge_tables(
            first_df=pd.DataFrame(first),
            second_df=pd.DataFrame(second),
            on="order_id",
        )


@pytest.mark.parametrize(
    "first_ids, second_ids, validate",
    [
        ([1], ["1"], None),                      # lệch kiểu -> ValueError
        (["1", "1"], ["1"], "one_to_one"),       # khóa trùng -> MergeError
    ],
    ids=["value_error", "merge_error"],
)
def test_merge_pandas_error(configured_loader, first_ids, second_ids, validate):
    """ValueError và MergeError được bọc thành DataValidationError."""
    message = "Không ghép được hai bảng theo cột 'order_id': "

    with pytest.raises(DataValidationError, match=exact(message)):
        configured_loader._merge_tables(
            first_df=pd.DataFrame({"order_id": first_ids}),
            second_df=pd.DataFrame({"order_id": second_ids}),
            on="order_id",
            validate=validate,
        )