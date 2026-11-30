from pathlib import Path
from typing import Any, Callable

import pandas as pd

from config_loader import Configurable


# đường dẫn đến thư mục interim sẽ được cấu hình trong file cau_hinh.yaml và sẽ được nạp vào _config thông qua apply_config (do DataPipeline lấy từ ConfigLoader) nên khi viết code không cần quan tâm đến
# trong file yaml cấu hình sẽ có flag save_interim, có thể set giá trị true/false để bật tắt ghi file csv, hàm _export_interim phải có điều kiện check flag này
# khi cần đọc cấu hình trong các hàm bên dưới, dùng self._require_config()["<tên section>"]

class DataPreprocessor(Configurable):
    """Class làm sạch dữ liệu thô: nhận một DataFrame, trả về một DataFrame đã sạch."""

    CONFIG_SECTIONS: tuple[str, ...] = ("preprocess", "paths", "columns")
    _raw: pd.DataFrame | None # dataframe raw
    _current: pd.DataFrame | None # dataframe đang được xử lý
    _step_log: list[dict[str, Any]] # danh sách lưu log mỗi lần chạy một bước làm sạch

    def __init__(self) -> None:
        """Khởi tạo _config, _raw, _current về None, _step_log về danh sách rỗng.
        Cấu hình được đưa vào sau, qua apply_config do DataPipeline gọi."""
        raise NotImplementedError

    def apply_config(self, config: dict[str, dict[str, Any]]) -> None:
        """Nhận các section nằm trong CONFIG_SECTIONS (do DataPipeline lấy từ ConfigLoader) và lưu vào _config."""
        raise NotImplementedError

    @property
    def raw_dataframe(self) -> pd.DataFrame | None:
        """thuộc tính read only, bên ngoài có thể gọi vào để xem dataframe raw nhưng không thể sửa"""
        raise NotImplementedError

    @property
    def step_log(self) -> list[dict[str, Any]]:
        """thuộc tính trả về một bản copy của _step_log"""
        raise NotImplementedError

    def clean_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """API public duy nhất, DataPipeline chỉ cần gọi hàm này để làm sạch toàn bộ dữ liệu thô, 
        clean_data chỉ cần gọi hàm _run_step để có thể đi qua các bước làm sạch, 
        sau bước cuối cùng thì gọi _export_processed để lưu kết quả"""
        # lưu ý: không được dùng _raw để thao tác, ở bước đầu tiên của quy trình làm sạch, luôn phải copy thành một dataframe khác rồi lưu vào _current
        raise NotImplementedError

    
    def _convert_datetime(self, df: pd.DataFrame) -> pd.DataFrame:
        """hàm chuyển cột ngày giờ từ kiểu string sang datetime"""
        raise NotImplementedError

    def _handle_missing_values(self, df: pd.DataFrame) -> pd.DataFrame:
        """hàm xử lý các giá trị NaN"""
        raise NotImplementedError

    def _normalize_categories(self, df: pd.DataFrame) -> pd.DataFrame:
        """hàm chuẩn hóa tên các danh mục ngành hàng"""
        raise NotImplementedError

    def _fix_time_logic(self, df: pd.DataFrame) -> pd.DataFrame:
        """hàm sửa các lỗi logic về thời gian"""
        raise NotImplementedError

    def _fix_freight(self, df: pd.DataFrame) -> pd.DataFrame:
        """hàm xử lý các lỗi về phí ship(freight)"""
        raise NotImplementedError

    def _remove_price_outliers(self, df: pd.DataFrame) -> pd.DataFrame:
        """hàm loại bỏ outlier khỏi cột giá tiền"""
        raise NotImplementedError

    def _filter_months(self, df: pd.DataFrame) -> pd.DataFrame:
        """hàm xử lý các tháng có số đơn hàng quá thấp"""
        raise NotImplementedError

    def _filter_categories(self, df: pd.DataFrame) -> pd.DataFrame:
        """hàm xử lý các ngành hàng có số đơn hàng quá thấp"""
        raise NotImplementedError

    def _run_step(
        self,
        name: str,
        step: Callable[[pd.DataFrame], pd.DataFrame],
        df: pd.DataFrame,
    ) -> pd.DataFrame:
        """hàm thực thi đúng 1 bước làm sạch bất kỳ được truyền vào và ghi log vào _step_log, 
        xuất file csv trung gian ra thư mục interim"""
        raise NotImplementedError

    def _export_interim(self, df: pd.DataFrame, file_name: str) -> None:
        """hàm xuất dataframe trung gian sang thư mục interim dưới dạng file csv, 
        tên file được truyền vào từ tham số đầu vào"""
        raise NotImplementedError

    def _export_processed(self, df: pd.DataFrame, file_name: str) -> None:
        """hàm xuất dataframe đã làm sạch hoàn chỉnh (sau bước cuối cùng) sang thư mục processed dưới dạng file csv, 
        tên file được truyền vào từ tham số đầu vào"""
        raise NotImplementedError

    @staticmethod
    def describe(df: pd.DataFrame) -> dict[str, int]:
        """Trả về thông số của dataframe: số dòng, số cột, số ô NaN (dùng để ghi log trước/sau mỗi bước)."""
        raise NotImplementedError