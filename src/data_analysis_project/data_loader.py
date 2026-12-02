from pathlib import Path
from typing import Any

import pandas as pd

from .config_loader import Configurable


class DataLoader(Configurable):
    """Đọc các file csv thô trong thư mục raw/ và hợp nhất thành một DataFrame."""

    CONFIG_SECTIONS: tuple[str, ...] = ("data_loader",)
    _last_shape: tuple[int, int] | None # cache lại số dòng và số cột của bảng vừa được xử lý

    def __init__(self) -> None:
        """Khởi tạo _config và _last_shape về None,
        cấu hình được đưa vào sau, qua apply_config do DataPipeline gọi."""
        raise NotImplementedError

    def apply_config(self, config: dict[str, dict[str, Any]]) -> None:
        """Nhận các section nằm trong CONFIG_SECTIONS (do DataPipeline lấy từ ConfigLoader) và lưu vào _config."""
        raise NotImplementedError

    def nap_du_lieu(self, duong_dan: str | Path) -> pd.DataFrame:
        """API public, nhận vào đường dẫn thư mục raw/ mà trả về một dataframe sẵn sàng cho bước làm sạch"""
        # ghép đường dẫn tương đối tới thư mục raw vào các file csv
        # đọc từng file csv
        # merge bảng
        # trả về dataframe hoàn chỉnh
        raise NotImplementedError

    @property
    def row_count(self) -> int | None:
        """trả về số hàng của bảng đang cache hiện tại"""
        raise NotImplementedError

    @property
    def col_count(self) -> int | None:
        """trả về số cột của bảng đang cache hiện tại"""
        raise NotImplementedError

    def _locate_files(self, thu_muc: Path, file_names: list[str]) -> list[Path]:
        """hàm nhận vào đường dẫn thư mục raw/ và tên file csv để ghép đường dẫn, 
        check valid và trả về list đường dẫn trỏ đến file csv"""
        raise NotImplementedError

    def _read_csv(
        self,
        file_path: Path,
        key_columns: list[str] | None = None,
    ) -> pd.DataFrame:
        """hàm đọc một file csv và trả về dataframe"""
        raise NotImplementedError

    def _merge_tables(
        self,
        *,
        first_df: pd.DataFrame,
        second_df: pd.DataFrame,
        on: str,
        how: str = "inner",
        validate: str | None = None,
    ) -> pd.DataFrame:
        """hàm hợp nhất 2 bảng, raise exception khi cột được ghép không tồn tại ở cả hai bảng"""
        raise NotImplementedError

    def __repr__(self) -> str:
        """Trả về chuỗi mô tả loader, gồm shape của lần nạp gần nhất (hoặc 'chưa nạp') và đường dẫn file trong _config."""
        raise NotImplementedError