from pathlib import Path
from typing import Any, Callable

import pandas as pd

from .config_loader import Configurable


# đường dẫn đến thư mục interim sẽ được cấu hình trong file cau_hinh.yaml và sẽ được nạp vào _config thông qua apply_config (do DataPipeline lấy từ ConfigLoader) nên khi viết code không cần quan tâm đến
# trong file yaml cấu hình sẽ có flag save_interim, có thể set giá trị true/false để bật tắt ghi file csv, hàm _export_interim phải có điều kiện check flag này
# khi cần đọc cấu hình trong các hàm bên dưới, dùng self._require_config()["<tên section>"]

class DataPreprocessor(Configurable):
    """Class làm sạch dữ liệu thô: nhận một DataFrame, trả về một DataFrame đã sạch."""

    CONFIG_SECTIONS: tuple[str, ...] = ("preprocess", "paths", "columns")
    _raw: pd.DataFrame | None # dataframe raw
    _current: pd.DataFrame | None # dataframe đang được xử lý
    _step_log: list[dict[str, Any]] # danh sách lưu log mỗi lần chạy một bước làm sạch

    # -- thuộc tính nạp từ config
    _save_interim: bool # flag bật/tắt ghi file csv trung gian, được nạp vào bằng apply_config
    _paths: dict[str, Path] # các đường dẫn thư mục, được nạp vào bằng apply_config

    def __init__(self) -> None:
        """Khởi tạo _config, _raw, _current về None, _step_log về danh sách rỗng.
        Cấu hình được đưa vào sau, qua apply_config do DataPipeline gọi."""
        self._config,self._raw,self._current=None,None,None
        self._step_log=[]

    def apply_config(self, config: dict[str, dict[str, Any]]) -> None:
        """Nhận một dict chứa các section mà class cần và gán nó vào các thuộc tính cần thiết"""
        chosen={}
        for section in CONFIG_SECTIONS:
            if section not in config: raise ConfigError(f"Cau hinh bi thieu section {section}")
            chosen[section] = config[section]
        self._config=chosen
        # Note của tôi: Chỗ này để chiều tối tui về sửa tiếp
        # note: tham số config của hàm này là dictionary chứa các config đã phù hợp với class này
        # check xem có đủ các key external_dir, interim_dir, processed_dir, save_interim hay không bằng hàm check_key của Configurable
        # nếu đủ key (hàm check_key không raise exception) thì gán vào các thuộc tính nhận từ config tương ứng ở trên
        # với external_dir, interim_dir, processed_dir là các config đường dẫn thì gộp vào trong _paths
        raise NotImplementedError

    @property
    def raw_dataframe(self) -> pd.DataFrame | None:
        """thuộc tính read only, bên ngoài có thể gọi vào để xem dataframe raw nhưng không thể sửa"""
        if self.raw is None: raise PipelineError("Chua co bang tho, can lam_sach truoc")
        return self._raw.copy()

    @property
    def step_log(self) -> list[dict[str, Any]]:
        """thuộc tính trả về một bản copy của _step_log"""
        return self._step_log.copy()

    def lam_sach(self, df: pd.DataFrame) -> pd.DataFrame:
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
        # với cột product_category_name, gán nhãn 'unknown' cho các giá trị NaN
        # với giá trị NaN ở cột order_delivered_customer_data, chỉ lọc lấy các dòng có order_status là 'delivered', các dòng khác bỏ
        raise NotImplementedError

    def _normalize_categories(self, df: pd.DataFrame) -> pd.DataFrame:
        """hàm chuẩn hóa tên các danh mục ngành hàng"""
        # danh mục ngành hàng đang ở tiếng Bồ Đào Nha, cần chuyển sang tiếng Anh thông qua bảng product_category_nam_translation.csv ở thư mục external
        raise NotImplementedError

    def _fix_time_logic(self, df: pd.DataFrame) -> pd.DataFrame:
        """hàm sửa các lỗi logic về thời gian"""
        # có vài dòng có thời gian giao cho bên vận chuyển trước thời gian duyệt đơn, bỏ mấy dòng này đi
        # có vài dòng có thời gian khách nhận hàng trước thời gian giao cho bên vận chuyển, mấy dòng này cũng bỏ luôn
        raise NotImplementedError

    def _remove_price_outliers(self, df: pd.DataFrame) -> pd.DataFrame:
        """hàm loại bỏ outlier khỏi cột giá tiền"""
        # có một số sản phẩm có giá tiền quá lớn, có thể loại bỏ outlier bằng IQR
        # nhớ loại bỏ theo ngành hàng (categories) nha, không phải trên toàn tập dữ liệu đâu
        raise NotImplementedError

    def _filter_months(self, df: pd.DataFrame) -> pd.DataFrame:
        """hàm xử lý các tháng có số đơn hàng quá thấp"""
        # có các tháng có số đơn hàng quá thấp (< 200 đơn), cần bỏ luôn các đơn thuộc tháng này để tránh nhiễu
        raise NotImplementedError

    def _filter_categories(self, df: pd.DataFrame) -> pd.DataFrame:
        """hàm xử lý các ngành hàng có số đơn hàng quá thấp"""
        # có một số ngành hàng với số đơn quá ít, gộp danh mục các ngành đó lại thành 'other_categories', kể cả mục 'unknown' ở trên cũng gộp vào đây
        raise NotImplementedError

    def _filter_order_status(self, df: pd.DataFrame) -> pd.DataFrame:
        """hàm lọc các đơn hàng theo trạng thái đơn"""
        # chỉ giữ lại các dòng có order_status là 'delivered', các dòng khác bỏ
        raise NotImplementedError

    def _drop_columns(self, df: pd.DataFrame) -> pd.DataFrame:
        """hàm bỏ các cột không cần thiết cho bài toán"""
        # danh sách các cột cần bỏ
        cols_to_drop = [
            'seller_id', 'freight_value',
            'product_name_lenght', 'product_name_length',
            'product_description_lenght', 'product_description_length',
            'product_photos_qty', 'product_weight_g',
            'product_length_cm', 'product_height_cm', 'product_width_cm',
            'order_approved_at',
            'order_delivered_carrier_date', 'order_delivered_customer_date',
            'order_estimated_delivery_date', 'shipping_limit_date',
        ]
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
        bang_thieu = df.isna()               # bảng True/False: ô nào thiếu thì True
        thieu_moi_cot = bang_thieu.sum()     # đếm số True của TỪNG cột
        tong_thieu = thieu_moi_cot.sum()
        return {
            "so_dong": len(df),
            "so_cot": len(df.columns),
            "so_o_thieu": int(tong_thieu),
        }