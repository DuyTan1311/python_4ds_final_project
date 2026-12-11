from pathlib import Path
from typing import Any, Callable

import matplotlib

matplotlib.use("Agg")  # backend chỉ ghi file, không mở cửa sổ; đặt trước khi import pyplot
import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns
from matplotlib.figure import Figure

from .config_loader import Configurable
from .exceptions import ConfigError, PipelineError


class DataVisualizer(Configurable):
    """Vẽ các biểu đồ từ bảng kết quả của AOVAnalyzer và xuất thành file png vào thư mục chỉ định,
    không dùng plt.show(). Class chỉ giao tiếp với DataPipeline, không biết AOVAnalyzer."""

    CONFIG_SECTIONS: tuple[str, ...] = ("visualizer", "analysis", "paths")

    # nhãn nhận diện loại bảng, dùng làm key của _charts_by_table
    TABLE_ORDER: str = "order"  # bảng gom theo đơn hàng
    TABLE_CATEGORY: str = "category"  # bảng gom theo (đơn, ngành hàng)

    # dict danh sách biểu đồ của từng loại bảng: "loại bảng" -> list gồm các tuple ("tên file", hàm vẽ biểu đồ)
    _charts_by_table: dict[str, list[tuple[str, Callable[[pd.DataFrame], Figure]]]]

    # thuộc tính nạp từ config (section visualizer), được nạp vào bằng apply_config
    _file_format: str  # đuôi file xuất biểu đồ (png)
    _figure_size: tuple[float, float]  # [rộng, cao], đơn vị inch
    _dpi: int
    _palette: list[str]  # bảng màu
    _top_n_categories: int  # số ngành chi tiêu cao nhất được đưa vào boxplot và histogram theo ngành
    _hist_bins: int  # số bin của histogram

    # thuộc tính nạp từ config (section analysis), dùng để nhận biết bảng và lấy cột
    _columns: dict[str, str]  # các cột trong có key dạng col_* thì gộp vào đây

    # thuộc tính nạp từ config (section paths)
    _paths: dict[str, Path]  # các đường dẫn thư mục, được nạp vào bằng apply_config

    def __init__(self) -> None:
        """Khởi tạo các thuộc tính cấu hình về giá trị rỗng (_columns, _paths về dict rỗng),
        _is_configured về False và dựng _charts_by_table (mỗi biểu đồ là một cặp tên file, hàm vẽ).
        Cấu hình được đưa vào sau, qua apply_config do DataPipeline gọi."""
        # biểu đồ dùng chung một hàm nhưng khác tham số (log, aggfunc) thì bọc bằng lambda:
        # ("net_aov_phan_bo_log", lambda df: self._plot_net_aov_distribution(df, log=True))
        # TABLE_ORDER:
        #   net_aov_phan_bo, net_aov_phan_bo_log, net_aov_ecdf, net_aov_violin_thang,
        #   heatmap_so_don_thu_gio, heatmap_trung_vi_thu_gio, net_aov_hist_thang, doanh_thu_thang
        # TABLE_CATEGORY:
        #   top_nganh_boxplot, category_spend_ecdf_3_nganh, category_spend_hist_nganh
        self._file_format = ""
        self._figure_size = (0.0, 0.0)
        self._dpi = 0
        self._palette = []
        self._top_n_categories = 0
        self._hist_bins = 0
        self._columns = {}
        self._paths = {}
        self._is_configured = False

        self._charts_by_table = {
            self.TABLE_ORDER: [
                ("net_aov_phan_bo", lambda df: self._plot_net_aov_distribution(df, log=False)),
                ("net_aov_phan_bo_log", lambda df: self._plot_net_aov_distribution(df, log=True)),
                ("net_aov_ecdf", self._plot_net_aov_ecdf),
                ("net_aov_violin_thang", self._plot_monthly_violin),
                ("heatmap_so_don_thu_gio", lambda df: self._plot_weekday_hour_heatmap(df, aggfunc="count")),
                ("heatmap_trung_vi_thu_gio", lambda df: self._plot_weekday_hour_heatmap(df, aggfunc="median")),
                ("net_aov_hist_thang", self._plot_monthly_hist),
                ("doanh_thu_thang", self._plot_monthly_revenue),
            ],
            self.TABLE_CATEGORY: [
                ("top_nganh_boxplot", self._plot_top_category_boxplot),
                ("category_spend_ecdf_3_nganh", self._plot_category_ecdf),
                ("category_spend_hist_nganh", self._plot_category_hist),
            ],
        }

    def apply_config(self, config: dict[str, dict[str, Any]]) -> None:
        """Nhận một dict chứa các section mà class cần và gán vào các thuộc tính cấu hình."""
        # check trước khi apply
        self.check_key(CONFIG_SECTIONS, config)
        self.check_key(["file_format", "figure_size", "dpi", "palette", "top_n_categories", "hist_bins"], config["visualizer"])
        self.check_key(["col_category", "col_time", "col_net_aov", "col_spend"], config["analysis"])
        self.check_key(["figure_dir"], config["paths"])

        visualizer = config["visualizer"]
        analysis = config["analysis"]
        paths = config["paths"]

        # _columns lấy từ các key col_* trong yaml và gộp vào thành một dict
        # các đường dẫn trong section paths thì gộp vào dict _paths
        # đánh dấu _is_configured = True

        self._file_format = visualizer["file_format"]
        self._figure_size = tuple(visualizer["figure_size"])
        self._dpi = visualizer["dpi"]
        self._palette = list(visualizer["palette"])
        self._top_n_categories = visualizer["top_n_categories"]
        self._hist_bins = visualizer["hist_bins"]
        self._columns = {
            key: value for key, value in analysis.items() if key.startswith("col_")
        }
        self._paths = {key: Path(value) for key, value in paths.items()}
        self._is_configured = True

    def ve_bieu_do(self, df: pd.DataFrame, thu_muc_ra: str | Path = None) -> list[Path]:
        """API public bắt buộc của đồ án: nhận một trong hai bảng của AOVAnalyzer, nhận biết đó là bảng nào,
        vẽ toàn bộ biểu đồ của bảng đó, lưu png vào thu_muc_ra và trả về danh sách đường dẫn các file đã lưu."""
        # raise ConfigError nếu chưa apply_config
        # loai = self._detect_table_type(df), rồi lặp qua self._charts_by_table[loai]:
        # fig = ham_ve(df); lưu bằng _save_figure
        raise NotImplementedError

    def _detect_table_type(self, df: pd.DataFrame) -> str:
        """Nhận biết df là bảng gì dựa vào cột: có _columns["col_net_aov"] thì trả TABLE_ORDER,
        có _columns["col_spend"] thì trả TABLE_CATEGORY, không khớp loại nào thì raise PipelineError kèm danh sách cột đang có."""
        if not self._is_configured:
            raise ConfigError("DataVisualizer chưa được nạp cấu hình.")

        if self._columns["col_net_aov"] in df.columns:
            return self.TABLE_ORDER
        if self._columns["col_spend"] in df.columns:
            return self.TABLE_CATEGORY

        raise PipelineError(
            f"Không nhận diện được loại bảng. Các cột đang có: {df.columns.tolist()}"
        )

    def _add_time_columns(self, df: pd.DataFrame) -> pd.DataFrame:
        """Trả về bản copy của df có thêm các cột tháng, thứ trong tuần và giờ,
        tách từ cột thời điểm đặt hàng (_columns["col_time"]) gồm cả ngày tháng năm và giờ trong một ô, dùng cho biểu đồ theo mùa vụ."""
        # ví dụ cột gốc có giá trị 2018-03-14 15:42:07 thì phải tách thành các cột tháng, ngày, giờ, thứ riêng
        if not self._is_configured:
            raise ConfigError("DataVisualizer chưa được nạp cấu hình.")

        time_column = self._columns["col_time"]
        if time_column not in df.columns:
            raise PipelineError(f"Bảng thiếu cột thời điểm đặt hàng: {time_column}")

        result = df.copy()
        purchase_time = pd.to_datetime(result[time_column], errors="coerce")
        result["month"] = purchase_time.dt.to_period("M")
        result["day_of_week"] = purchase_time.dt.dayofweek
        result["hour"] = purchase_time.dt.hour
        return result

    def _save_figure(self, fig: Figure, file_name: str, thu_muc_ra: Path) -> Path:
        """Lưu Figure thành file (tên file + _file_format) vào thu_muc_ra với _dpi đã cấu hình,
        tự tạo thư mục nếu chưa có, đóng figure bằng plt.close rồi trả về đường dẫn file đã lưu."""
        raise NotImplementedError

    # biểu đồ của bảng theo đơn (TABLE_ORDER)

    def _plot_net_aov_distribution(self, df: pd.DataFrame, log: bool) -> Figure:
        """Phân bố Net AOV toàn sàn bằng histogram; log=True thì dùng thang log."""
        raise NotImplementedError

    def _plot_net_aov_ecdf(self, df: pd.DataFrame) -> Figure:
        """ECDF của Net AOV toàn sàn."""
        raise NotImplementedError

    def _plot_monthly_violin(self, df: pd.DataFrame) -> Figure:
        """Violin Net AOV của từng tháng trên cùng một hình."""
        raise NotImplementedError

    def _plot_weekday_hour_heatmap(self, df: pd.DataFrame, aggfunc: str) -> Figure:
        """Heatmap theo thứ trong tuần x giờ; aggfunc là "count" (số đơn) hoặc "median" (trung vị Net AOV)."""
        raise NotImplementedError

    def _plot_monthly_hist(self, df: pd.DataFrame) -> Figure:
        """Histogram phân bố Net AOV theo từng tháng (mỗi tháng một ô con)."""
        raise NotImplementedError

    def _plot_monthly_revenue(self, df: pd.DataFrame) -> Figure:
        """Biểu đồ cột tổng doanh thu (tổng Net AOV) của từng tháng."""
        raise NotImplementedError

    # biểu đồ của bảng theo (đơn, ngành) (TABLE_CATEGORY)

    def _plot_top_category_boxplot(self, df: pd.DataFrame) -> Figure:
        """Boxplot category spend của _top_n_categories ngành có tổng chi tiêu cao nhất."""
        raise NotImplementedError

    def _plot_category_ecdf(self, df: pd.DataFrame) -> Figure:
        """ECDF category spend của 3 ngành đại diện cho nhóm nhiều đơn, số đơn trung bình và ít đơn."""
        # chọn 3 ngành bằng _pick_three_categories
        raise NotImplementedError

    def _plot_category_hist(self, df: pd.DataFrame) -> Figure:
        """Histogram phân bố category spend theo ngành (mỗi ngành một ô con, lấy _top_n_categories ngành chi tiêu cao nhất)."""
        raise NotImplementedError

    def _pick_three_categories(self, df: pd.DataFrame) -> list[str]:
        """Xếp hạng các ngành theo số đơn rồi chọn 3 ngành: nhiều đơn nhất, ở giữa bảng xếp hạng và ít đơn nhất."""
        raise NotImplementedError
