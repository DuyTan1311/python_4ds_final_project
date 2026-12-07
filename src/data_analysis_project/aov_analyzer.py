from typing import Any

import pandas as pd

from .config_loader import Configurable
from .exceptions import ConfigError, PipelineError


class AOVAnalyzer(Configurable):
    """Nhận dataframe đã làm sạch, tính Net AOV theo đơn, category spend theo (đơn, ngành)
    và ngưỡng kích cầu theo từng ngành; cache các bảng sau gom nhóm để DataVisualizer dùng."""

    CONFIG_SECTIONS: tuple[str, ...] = ("analysis",)

    _df: pd.DataFrame | None  # dataframe đã làm sạch, được nạp qua input_cleaned_dataframe
    _order_table: pd.DataFrame | None  # cache: bảng gom theo order_id (order_id, thời điểm mua, net_aov)
    _order_category_table: pd.DataFrame | None  # cache: bảng gom theo (order_id, ngành) (+ cột category_spend)
    _thresholds: dict[str, float]  # cache: ngành hàng -> ngưỡng kích cầu

    # -- thuộc tính nạp từ config (section analysis), được nạp vào bằng apply_config
    _threshold_quantile: float  # phân vị dùng làm ngưỡng kích cầu (0.75)
    _col_order_id: str  # tên cột mã đơn hàng
    _col_category: str  # tên cột ngành hàng
    _col_time: str  # tên cột thời điểm đặt hàng
    _col_price: str  # tên cột giá tiền
    _col_net_aov: str  # tên cột kết quả Net AOV trong bảng gom theo đơn
    _col_spend: str  # tên cột kết quả category spend trong bảng gom theo (đơn, ngành)

    def __init__(self) -> None:
        """Khởi tạo _df, _order_table, _order_category_table về None, _thresholds về dict rỗng,
        _is_configured về False. Cấu hình được đưa vào sau, qua apply_config do DataPipeline gọi."""
        raise NotImplementedError

    def apply_config(self, config: dict[str, dict[str, Any]]) -> None:
        """Nhận một dict chứa các section mà class cần và gán vào _threshold_quantile
        cùng các thuộc tính tên cột (_col_*)."""
        # check_key(CONFIG_SECTIONS, config), rồi check_key các key trong config["analysis"]:
        #   threshold_quantile, col_order_id, col_category, col_time, col_price, col_net_aov, col_spend
        # threshold_quantile phải nằm trong khoảng (0, 1), nếu không thì raise ConfigError
        # đánh dấu _is_configured = True
        raise NotImplementedError

    def tra_loi_cau_hoi(self, df: pd.DataFrame) -> dict[str, float]:
        """API public, DataPipeline chỉ cần gọi hàm này: nhận dataframe đã làm sạch, nạp dữ liệu,
        tính Net AOV và category spend (cache hai bảng gom nhóm cho DataVisualizer),
        rồi trả về dict {ngành: ngưỡng kích cầu}, chính là đáp án của đề tài."""
        # lần lượt gọi: input_cleaned_dataframe(df) -> calculate_net_aov() -> calculate_category_spend()
        # -> calculate_threshold(self._order_category_table)
        # raise ConfigError nếu chưa apply_config
        raise NotImplementedError

    def input_cleaned_dataframe(self, df: pd.DataFrame) -> None:
        """Nhận dataframe đã làm sạch, kiểm tra đủ các cột cần dùng, gán vào _df
        và reset toàn bộ cache (hai bảng và _thresholds) của lần phân tích trước."""
        # các cột bắt buộc: _col_order_id, _col_category, _col_time, _col_price
        # thiếu cột nào thì raise PipelineError, gom các cột thiếu để báo một lần
        # nên lưu bản copy của df, không giữ tham chiếu tới bảng của DataPreprocessor
        raise NotImplementedError

    def calculate_net_aov(self) -> pd.Series:
        """Gom _df theo order_id, lưu bảng đã gom vào _order_table và trả về Series Net AOV
        (tổng price của mỗi đơn, index là order_id)."""
        # bảng gom giữ thêm _col_time (lấy giá trị đầu tiên của mỗi đơn) để DataVisualizer vẽ theo thời gian
        # raise lỗi nếu chưa apply_config hoặc chưa input_cleaned_dataframe
        raise NotImplementedError

    def calculate_category_spend(self) -> pd.Series:
        """Gom _df theo cặp (order_id, ngành hàng), lưu bảng đã gom vào _order_category_table
        và trả về Series category_spend (tổng price của đơn đó trong ngành đó)."""
        # raise lỗi nếu chưa apply_config hoặc chưa input_cleaned_dataframe
        raise NotImplementedError

    def calculate_threshold(self, bang_don_nganh: pd.DataFrame) -> dict[str, float]:
        """Nhận bảng gom theo (đơn, ngành), tính phân vị _threshold_quantile của category_spend
        theo từng ngành, lưu vào _thresholds và trả về dict {ngành: ngưỡng}."""
        # raise lỗi nếu chưa apply_config, hoặc bảng thiếu cột _col_category / _col_spend
        raise NotImplementedError

    @property
    def order_table(self) -> pd.DataFrame | None:
        """thuộc tính read only, trả về bản copy của bảng gom theo order_id (None nếu chưa tính)"""
        raise NotImplementedError

    @property
    def order_category_table(self) -> pd.DataFrame | None:
        """thuộc tính read only, trả về bản copy của bảng gom theo (đơn, ngành) (None nếu chưa tính)"""
        raise NotImplementedError

    @property
    def thresholds(self) -> dict[str, float]:
        """thuộc tính read only, trả về bản copy của dict ngưỡng theo ngành"""
        raise NotImplementedError

    def __len__(self) -> int:
        """Trả về số ngành hàng đã có ngưỡng kích cầu."""
        raise NotImplementedError

    def __getitem__(self, nganh: str) -> float:
        """Trả về ngưỡng kích cầu của một ngành, raise KeyError nếu ngành không có trong _thresholds."""
        raise NotImplementedError
