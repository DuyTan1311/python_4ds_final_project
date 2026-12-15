import logging
from typing import Any

import pandas as pd
from pathlib import Path

from .config_loader import Configurable
from .exceptions import ConfigError, PipelineError

logger = logging.getLogger(__name__)

class AOVAnalyzer(Configurable):
    """Nhận dataframe đã làm sạch, tính Net AOV theo đơn, category spend theo (đơn, ngành)
    và ngưỡng kích cầu theo từng ngành; cache các bảng sau gom nhóm để DataVisualizer dùng."""

    CONFIG_SECTIONS: tuple[str, ...] = ("analysis", "paths")
    VALID_AGG_VALUE: tuple[str, ...] = ("don", "don_nganh")

    _df: pd.DataFrame | None  # dataframe đã làm sạch, được nạp qua input_cleaned_dataframe
    _order_table: pd.DataFrame | None  # cache: bảng gom theo order_id (order_id, thời điểm mua, net_aov)
    _order_category_table: pd.DataFrame | None  # cache: bảng gom theo (order_id, ngành) (+ cột category_spend)
    _thresholds: dict[str, float]  # cache: ngành hàng -> ngưỡng kích cầu

    # -- thuộc tính nạp từ config (section analysis), được nạp vào bằng apply_config
    _threshold_quantile: float  # phân vị dùng làm ngưỡng kích cầu (0.75)
    _columns: dict[str, str]  # các cột trong có key dạng col_* thì gộp vào đây
    _paths: dict[str, Path]  # NOTE: các đường dẫn thư mục

    _default_threshold_quantile: float = 0.75  # dùng khi yaml để trống threshold_quantile

    def __init__(self) -> None:
        """Khởi tạo _df, _order_table, _order_category_table về None, _thresholds về dict rỗng,
        _is_configured về False. Cấu hình được đưa vào sau, qua apply_config do DataPipeline gọi."""
        self._df = None
        self._order_table = None
        self._order_category_table = None
        self._thresholds = {}
        self._is_configured = False
        self._threshold_quantile = -1.0
        self._columns = {}

    def apply_config(self, config: dict[str, dict[str, Any]]) -> None:
        """Nhận một dict chứa các section mà class cần và gán vào _threshold_quantile
        cùng các thuộc tính tên cột (_col_*) và paths."""

        self.check_key(list(self.CONFIG_SECTIONS), config)
        self.check_key(
            [
                "threshold_quantile",
                "col_order_id",
                "col_category",
                "col_time",
                "col_price",
                "col_net_aov",
                "col_spend"
                ],
                config["analysis"])
        self.check_key(["table_dir"], config["paths"])

        raw_quantile = config["analysis"]["threshold_quantile"]
        if raw_quantile is None:  # yaml để trống thì dùng mặc định
            raw_quantile = self._default_threshold_quantile
            logger.warning("threshold_quantile để trống, dùng mặc định %s", raw_quantile)
        try:
            threshold_quantile = float(raw_quantile)
        except (ValueError, TypeError) as e:
            raise ConfigError("threshold_quantile phải là số") from e
        if not 0 < threshold_quantile < 1:
            raise ConfigError("threshold_quantile phải nằm trong khoảng (0, 1)")
        
        self._threshold_quantile = threshold_quantile
        self._columns = {k: v for k, v in config["analysis"].items() if k.startswith("col_")}
        self._paths = {"table_dir": config["paths"]["table_dir"]}
        self._is_configured = True

    def tra_loi_cau_hoi(self, df: pd.DataFrame) -> dict[str, float]:
        """API public: kiểm tra hai bảng cache và chỉ gom nhóm bảng nào còn thiếu (bảng nào tong_hop đã tính thì dùng lại),
        rồi tính ngưỡng và trả về dict {ngành: ngưỡng kích cầu}, chính là đáp án của đề tài.
        Tham số df là dataframe đã làm sạch theo giao diện đề yêu cầu, dữ liệu tính toán lấy từ _df
        đã nạp qua input_cleaned_dataframe. Sau khi chạy xong, cả hai bảng cache đều có dữ liệu cho DataVisualizer."""
        if not self.is_configured:
            raise ConfigError("AOVAnalyzer chưa được nạp config.")
        if self._order_table is None:
            self.calculate_net_aov()
        if self._order_category_table is None:
            self.calculate_category_spend()
        return self.calculate_threshold(self._order_category_table)

    def tong_hop(self, df: pd.DataFrame, theo: str) -> pd.DataFrame:
        """API public: gom nhóm dữ liệu đã nạp theo tham số theo ("don" hoặc "don_nganh"), trả về dataframe
        thống kê mô tả của bảng sau gom nhóm và xuất bảng đó ra ket_qua/bang/.
        Tham số df là dataframe đã làm sạch theo giao diện đề yêu cầu, dữ liệu tính toán lấy từ _df
        đã nạp qua input_cleaned_dataframe. Quy ước: gọi sau input_cleaned_dataframe và trước tra_loi_cau_hoi."""
        
        if not self.is_configured:
            raise ConfigError("AOVAnalyzer chưa được nạp config.")
        if self._df is None:
            raise PipelineError("AOVAnalyzer chưa được nạp dữ liệu, cần gọi input_cleaned_dataframe trước.")
        if theo not in self.VALID_AGG_VALUE:
            raise PipelineError(
                f"Tham số theo '{theo}' không hợp lệ, chỉ nhận: {', '.join(self.VALID_AGG_VALUE)}"
            )

        # luôn có cột ngưỡng trong bảng mô tả; dùng set để không trùng khi yaml đặt 0.25 hoặc 0.5
        percentiles = sorted({0.25, 0.5, self._threshold_quantile})

        if theo == "don":
            self.calculate_net_aov()
            bang_mo_ta = (
                self._order_table[self._columns["col_net_aov"]]
                .describe(percentiles=percentiles)
                .to_frame()
                .T
            )
        else:  # theo == "don_nganh"
            self.calculate_category_spend()
            bang_mo_ta = (
                self._order_category_table
                .groupby(self._columns["col_category"])[self._columns["col_spend"]]
                .describe(percentiles=percentiles)
            )

        self._export_table(bang_mo_ta, f"thong_ke_{theo}.csv")
        return bang_mo_ta

    def input_cleaned_dataframe(self, df: pd.DataFrame) -> None:
        """Nhận vào dataframe đã làm sạch, kiểm tra đủ các cột cần dùng, gán vào _df
        và reset toàn bộ cache (hai bảng và _thresholds) của lần phân tích trước. 
        Hàm này chỉ do DataPipeline gọi, trước tong_hop và tra_loi_cau_hoi."""
        if not self.is_configured:
            raise ConfigError("AOVAnalyzer chưa được nạp config.")
    
        df_clean = df.copy()
        required_columns = [self._columns["col_order_id"],
                            self._columns["col_category"],
                            self._columns["col_time"],
                            self._columns["col_price"]]
        missing_columns = [col for col in required_columns if col not in df_clean.columns]
        if missing_columns:
            raise PipelineError(f"Các cột bị thiếu: {missing_columns}")

        self._df = df_clean
        self._order_table = None
        self._order_category_table = None
        self._thresholds = {}
        logger.info("Nạp dữ liệu đã làm sạch: %d dòng, %d cột", *df_clean.shape)    

    def calculate_net_aov(self) -> pd.Series:
        """Gom _df theo order_id, thêm cột net_aov (tổng price của đơn) vào bảng gom,
        lưu bảng đó vào _order_table và trả về chính cột net_aov dưới dạng Series (index là order_id)."""
        # bảng gom giữ thêm cột _col_time (lấy giá trị đầu tiên của mỗi đơn) để DataVisualizer vẽ theo thời gian
        # raise lỗi nếu chưa apply_config hoặc chưa input_cleaned_dataframe
        if not self.is_configured:
            raise ConfigError("AOVAnalyzer chưa được nạp config.")
        if self._df is None:
            raise PipelineError("Chưa nạp dataframe đã làm sạch.")
        df_net_aov = (
            self._df
            .groupby(self._columns["col_order_id"], as_index=False).agg(
                {
                    self._columns["col_time"]: "first",
                    self._columns["col_category"]: "nunique",
                    self._columns["col_price"]: "sum"
                }
            ).rename(columns={self._columns["col_price"]: self._columns["col_net_aov"]})
        )
        self._order_table = df_net_aov
        logger.info("Gom theo đơn: vào %d dòng, ra %d đơn", len(self._df), len(df_net_aov))
        return (df_net_aov
                .set_index(self._columns["col_order_id"])
                [self._columns["col_net_aov"]])


    def calculate_category_spend(self) -> pd.Series:
        """Gom _df theo cặp (order_id, ngành hàng), thêm cột category_spend (tổng price của đơn đó trong ngành đó)
        vào bảng gom, lưu bảng đó vào _order_category_table và trả về chính cột category_spend dưới dạng Series."""
        # raise lỗi nếu chưa apply_config hoặc chưa input_cleaned_dataframe
        if not self.is_configured:
            raise ConfigError("AOVAnalyzer chưa được nạp config.")
        if self._df is None:
            raise PipelineError("Chưa nạp dataframe đã làm sạch.")
        df_category_spend = (
            self._df
            .groupby([self._columns["col_order_id"], self._columns["col_category"]], as_index=False).agg(
                {
                    self._columns["col_time"]: "first",
                    self._columns["col_price"]: "sum"
                }
            ).rename(columns={self._columns["col_price"]: self._columns["col_spend"]})
        )
        self._order_category_table = df_category_spend
        logger.info("Gom theo (đơn, ngành): vào %d dòng, ra %d dòng", len(self._df), len(df_category_spend))
        return (df_category_spend
                .set_index([self._columns["col_order_id"], self._columns["col_category"]])
                [self._columns["col_spend"]])

    def calculate_threshold(self, bang_don_nganh: pd.DataFrame) -> dict[str, float]:
        """Nhận bảng gom theo (đơn, ngành), tính phân vị _threshold_quantile của category_spend
        theo từng ngành, lưu vào _thresholds và trả về dict {ngành: ngưỡng}."""
        # raise lỗi nếu chưa apply_config, hoặc bảng thiếu cột _col_category / _col_spend
        # [Bổ sung] nếu thiếu col_order_id thì raise lỗi, vì bảng gom theo (đơn, ngành)
        if not self.is_configured:
            raise ConfigError("AOVAnalyzer chưa được nạp config.")
        
        required_columns = [self._columns["col_category"], self._columns["col_spend"], self._columns["col_order_id"]]
        missing_columns = [col for col in required_columns if col not in bang_don_nganh.columns]
        if missing_columns:
            raise PipelineError(f"Bảng gom theo (đơn, ngành) thiếu cột: {missing_columns}")
        thresholds = (
            bang_don_nganh
            .groupby(self._columns["col_category"])[self._columns["col_spend"]]
            .quantile(self._threshold_quantile)
        )
        self._thresholds = thresholds.to_dict()
        logger.info("Tính ngưỡng kích cầu (phân vị %s) cho %d ngành", self._threshold_quantile, len(self))
        return dict(self._thresholds)

    def _export_table(self, df: pd.DataFrame, file_name: str) -> None:
        """Xuất dataframe sang file csv trong thư mục table_dir lấy từ cấu hình, tên file được truyền vào.
        Giữ index vì bảng mô tả theo ngành có ngành hàng nằm ở index."""
        if not self.is_configured:
            raise ConfigError("AOVAnalyzer chưa được nạp config.")

        thu_muc = Path(self._paths["table_dir"])
        thu_muc.mkdir(parents=True, exist_ok=True)
        df.to_csv(thu_muc / file_name, index=True)
        logger.info("Đã xuất bảng: %s (%d dòng)", thu_muc / file_name, len(df))

    @property
    def order_table(self) -> pd.DataFrame | None:
        """thuộc tính read only, trả về bản copy của bảng gom theo order_id (None nếu chưa tính)"""
        return self._order_table.copy() if self._order_table is not None else None

    @property
    def order_category_table(self) -> pd.DataFrame | None:
        """thuộc tính read only, trả về bản copy của bảng gom theo (đơn, ngành) (None nếu chưa tính)"""
        return self._order_category_table.copy() if self._order_category_table is not None else None

    @property
    def thresholds(self) -> dict[str, float]:
        """thuộc tính read only, trả về bản copy của dict ngưỡng theo ngành"""
        return dict(self._thresholds)

    def __len__(self) -> int:
        """Trả về số ngành hàng đã có ngưỡng kích cầu."""
        return len(self._thresholds)

    def __getitem__(self, nganh: str) -> float:
        """Trả về ngưỡng kích cầu của một ngành, raise KeyError nếu ngành không có trong _thresholds."""
        return self._thresholds[nganh]