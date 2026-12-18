from pathlib import Path
from typing import Any
import logging

import pandas as pd

from .config_loader import Configurable
from .exceptions import ConfigError, DataLoadError, DataValidationError, PipelineError

logger = logging.getLogger(__name__)

class DataLoader(Configurable):
    """Đọc các file csv thô trong thư mục raw/ và hợp nhất thành một DataFrame."""

    CONFIG_SECTIONS: tuple[str, ...] = ("data_loader", "paths")
    _last_shape: tuple[int, int] | None # cache lại số dòng và số cột của bảng vừa được xử lý

    # thuộc tính nạp từ config
    _encoding: str # bảng mã khi đọc file csv, lấy từ section data_loader, được nạp vào bằng apply_config
    _paths: dict[str, Path] # các đường dẫn thư mục, được nạp vào bằng apply_config

    # thuộc tính default để fallback nếu config rỗng
    _default_encoding: str = "utf-8"

    def __init__(self) -> None:
        """Khởi tạo _last_shape về None,
        cấu hình được đưa vào sau, qua apply_config do DataPipeline gọi."""
        self._last_shape = None
        self._encoding = ""
        self._paths = {}
        self._is_configured = False

    def apply_config(self, config: dict[str, dict[str, Any]]) -> None:
        """Nhận một dict chứa các section mà class cần và gán nó vào các thuộc tính cần thiết"""
        # check key theo từng tầng của config
        self.check_key(list(self.CONFIG_SECTIONS), config)
        self.check_key(["encoding"], config["data_loader"])
        self.check_key(["raw_dir"], config["paths"])

        self._encoding = config["data_loader"]["encoding"]
        self._paths = {"raw_dir": config["paths"]["raw_dir"]}
        self._is_configured = True


    def nap_du_lieu(self, duong_dan: str | Path = None) -> pd.DataFrame:
        """API public, nhận vào đường dẫn thư mục raw/ mà trả về một dataframe sẵn sàng cho bước làm sạch"""
        # ghép đường dẫn tương đối tới thư mục raw vào các file csv
        # đọc từng file csv
        # merge bảng
        # trả về dataframe hoàn chỉnh
        self._last_shape = None # reset trước khi nạp dữ liệu mới
        if not self.is_configured:
            raise ConfigError("DataLoader chưa được nạp config.")

        # nếu không truyền đường dẫn thư mục raw thì dùng raw_dir làm mặc định
        thu_muc_raw = Path(duong_dan) if duong_dan is not None else self._paths["raw_dir"]
        
        DATASET_FILES = [
            "olist_orders_dataset.csv",
            "olist_order_items_dataset.csv",
            "olist_products_dataset.csv",
        ]

        file_paths = self._locate_files(thu_muc_raw, DATASET_FILES)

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
        logger.info("Nạp dữ liệu xong: %r", self)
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
            raise DataLoadError(f"Folder {thu_muc} không tồn tại.")
        if not thu_muc.is_dir():
            raise DataLoadError(f"Đường dẫn {thu_muc} không phải là thư mục.")

        duong_dan_file = [thu_muc / file_name for file_name in file_names]

        # gom các file lỗi lại để xuất ra một lần nếu có lỗi
        duong_dan_file = [thu_muc / file_name for file_name in file_names]
        file_thieu = [path.name for path in duong_dan_file if not path.is_file()]
        if file_thieu:
            raise DataLoadError(
                f"Thiếu file trong thư mục {thu_muc}: {', '.join(file_thieu)}"
            )
        return duong_dan_file


    def _read_csv(
        self,
        file_path: Path,
        key_columns: list[str] | None = None,
    ) -> pd.DataFrame:
        """hàm đọc một file csv và trả về dataframe"""
        if not file_path.exists():
            raise DataLoadError(f"Đường dẫn {file_path} không tồn tại.")
        if not file_path.is_file():
            raise DataLoadError(f"Không tìm thấy file {file_path}.")

        # các key_columns sẽ được pandas đọc theo kiểu str nên phải làm cái này để truyền vào tham số dtype của pd.read_csv
        dtype = {col: str for col in key_columns} if key_columns else None

        encoding = self._encoding
        if encoding in self.MISSING_VALUES:
            encoding = self._default_encoding

        try:
            df = pd.read_csv(file_path, encoding=encoding, dtype=dtype)
        except (pd.errors.EmptyDataError, pd.errors.ParserError, UnicodeDecodeError) as e:
            raise DataLoadError(f"Không đọc được file {file_path}: {e}") from e

        # nếu key_columns không rỗng thì gộp các cột bị thiếu (nếu có) để raise lỗi chung 1 lần
        if key_columns:
            cot_thieu = [col for col in key_columns if col not in df.columns]
            if cot_thieu:
                raise DataValidationError(f"Thiếu cột {','.join(cot_thieu)} trong file {file_path}")
        if self.is_empty_table(df):
            raise PipelineError(f"File {file_path} không có dữ liệu.")

        logger.info("Đọc %s: %d dòng, %d cột", file_path.name, *df.shape)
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

        if on not in first_df.columns:
            raise DataValidationError(f"Cột {on} không tồn tại ở bảng {first_df}")
        if on not in second_df.columns:
            raise DataValidationError(f"Cột {on} không tồn tại ở bảng {second_df}")
        
        try:
            merged_df = pd.merge(first_df, second_df, on=on, how=how, validate=validate)
        except (pd.errors.MergeError, ValueError) as e:
            raise DataValidationError(f"Không ghép được hai bảng theo cột '{on}': {e}") from e
        if self.is_empty_table(merged_df):
                    raise PipelineError(f"Merge hai bảng theo cột '{on}' trả về bảng rỗng.")
        
        logger.info(
            "Ghép first_df + second_df theo %s (%s): vào %d và %d dòng, ra %d dòng",
            on, how, len(first_df), len(second_df), len(merged_df),
        )

        # TODO: nhớ tìm hiểu xem phần code viết log này là sao
        if how == "inner":
            eliminate_first = int((~first_df[on].isin(second_df[on])).sum())
            eliminate_second = int((~second_df[on].isin(first_df[on])).sum())
            if eliminate_first:
                logger.info("Loại %d dòng của first_df, lý do: %s không có trong second_df", eliminate_first, on)
            if eliminate_second:
                logger.info("Loại %d dòng của second_df, lý do: %s không có trong first_df", eliminate_second, on)
        
        return merged_df

    def __repr__(self) -> str:
        """Trả về chuỗi mô tả loader, gồm shape của lần nạp gần nhất (hoặc 'chưa nạp') và đường dẫn file trong _config."""
        shape = self._last_shape if self._last_shape is not None else "chưa nạp dữ liệu"
        raw_dir = self._paths.get("raw_dir", "not configured")
        return f"DataLoader(shape={shape}, raw_dir={raw_dir})"