from pathlib import Path
from typing import Any

import pandas as pd

from .config_loader import Configurable
from .exceptions import ConfigError


class DataLoader(Configurable):
    """Đọc các file csv thô trong thư mục raw/ và hợp nhất thành một DataFrame."""

    CONFIG_SECTIONS: tuple[str, ...] = ("data_loader", "paths")
    _last_shape: tuple[int, int] | None # cache lại số dòng và số cột của bảng vừa được xử lý

    # -- thuộc tính nạp từ config
    _encoding: str # bảng mã khi đọc file csv, lấy từ section data_loader, được nạp vào bằng apply_config
    _paths: dict[str, Path] # các đường dẫn thư mục, được nạp vào bằng apply_config

    def __init__(self) -> None:
        """Khởi tạo _config và _last_shape về None,
        cấu hình được đưa vào sau, qua apply_config do DataPipeline gọi."""
        super().__init__()
        self._last_shape = None
        self._config = None
        self._encoding = ""
        self._paths = {}
        self._is_configured = False

    def apply_config(self, config: dict[str, dict[str, Any]]) -> None:
        """Nhận một dict chứa các section mà class cần và gán nó vào các thuộc tính cần thiết"""
        # note: tham số config của hàm này là dictionary chứa các config đã phù hợp với class này
        # check xem có đủ các key raw_dir, encoding hay không bằng hàm check_key của Configurable
        # nếu đủ key (hàm check_key không raise exception) thì gán vào các thuộc tính nhận từ config tương ứng ở trên
        # với raw_dir là config đường dẫn thì bỏ vào trong _paths
        self.check_key(["raw_dir", "encoding"], config)
        self._config = config
        self._encoding = str(config["data_loader"]["encoding"])
        self._paths = {"raw_dir": Path(config["paths"]["raw_dir"])}
        self._is_configured = True


    def nap_du_lieu(self, duong_dan: str | Path) -> pd.DataFrame:
        """API public, nhận vào đường dẫn thư mục raw/ mà trả về một dataframe sẵn sàng cho bước làm sạch"""
        # ghép đường dẫn tương đối tới thư mục raw vào các file csv
        # đọc từng file csv
        # merge bảng
        # trả về dataframe hoàn chỉnh
        self._last_shape = None # reset trước khi nạp dữ liệu mới
        if not self.is_configured:
            raise ConfigError("DataLoader is not configured. Please call apply_config first.")
        duong_dan = Path(duong_dan)
        if not duong_dan.is_absolute(): 
            duong_dan = self._paths["raw_dir"] / duong_dan
        DATASET_FILES = [
            "olist_orders_dataset.csv",
            "olist_order_items_dataset.csv",
            "olist_products_dataset.csv",
        ]
        file_paths = self._locate_files(duong_dan, DATASET_FILES)
        # Đọc từng file
        df_orders = self._read_csv(file_paths[0], key_columns=["order_id"])
        df_order_items = self._read_csv(file_paths[1], key_columns=["order_id", "product_id"])
        df_products = self._read_csv(file_paths[2], key_columns=["product_id"])
        # Merge bảng
        merged_df = df_orders
        merged_df = self._merge_tables(
            first_df=merged_df,
            second_df=df_order_items,
            on="order_id"
        )
        merged_df = self._merge_tables(
            first_df=merged_df,
            second_df=df_products,
            on="product_id"
        )
        self._last_shape = merged_df.shape
        return merged_df

    @property
    def row_count(self) -> int | None:
        """trả về số hàng của bảng đang cache hiện tại"""
        if self._last_shape is not None:
            return self._last_shape[0]
        return None

    @property
    def col_count(self) -> int | None:
        """trả về số cột của bảng đang cache hiện tại"""
        if self._last_shape is not None:
            return self._last_shape[1]
        return None

    def _locate_files(self, thu_muc: Path, file_names: list[str]) -> list[Path]:
        """hàm nhận vào đường dẫn thư mục raw/ và tên file csv để ghép đường dẫn, 
        check valid và trả về list đường dẫn trỏ đến file csv"""
        if not thu_muc.exists():
            raise ConfigError(f"Folder {thu_muc} does not exist.")
        if not thu_muc.is_dir():
            raise ConfigError(f"Path {thu_muc} is not a directory.")
        duong_dan_file = []
        for file_name in file_names:
            file_path = thu_muc / file_name
            if not file_path.is_file():
                raise ConfigError(f"File {file_path} does not exist.")
            duong_dan_file.append(file_path)
        return duong_dan_file


    def _read_csv(
        self,
        file_path: Path,
        key_columns: list[str] | None = None,
    ) -> pd.DataFrame:
        """hàm đọc một file csv và trả về dataframe"""
        if not file_path.exists():
            raise ConfigError(f"File {file_path} does not exist.")
        df = pd.read_csv(file_path, encoding=self._encoding)
        if key_columns is not None:
            for col in key_columns:
                if col not in df.columns:
                    raise ConfigError(f"Column {col} does not exist in file {file_path}.")
        return df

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
        if on not in first_df.columns or on not in second_df.columns:
            raise ConfigError(f"Column {on} does not exist in both DataFrames.")
        merged_df = pd.merge(first_df, second_df, on=on, how=how, validate=validate)
        return merged_df

    def __repr__(self) -> str:
        """Trả về chuỗi mô tả loader, gồm shape của lần nạp gần nhất (hoặc 'chưa nạp') và đường dẫn file trong _config."""
        shape = self._last_shape if self._last_shape is not None else "not loaded"
        raw_dir = self._paths.get("raw_dir", "not configured")
        return f"DataLoader(shape={shape}, raw_dir={raw_dir})"