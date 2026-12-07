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

    CONFIG_SECTIONS: tuple[str, ...] = ("visualizer", "analysis")

    # nhãn nhận diện loại bảng, dùng làm key của _charts_by_table
    TABLE_ORDER: str = "order"  # bảng gom theo đơn hàng
    TABLE_CATEGORY: str = "category"  # bảng gom theo (đơn, ngành hàng)

    # danh sách biểu đồ của từng loại bảng: nhãn bảng -> [(tên file không đuôi, hàm vẽ nhận df trả Figure)]
    _charts_by_table: dict[str, list[tuple[str, Callable[[pd.DataFrame], Figure]]]]

    # -- thuộc tính nạp từ config (section visualizer), được nạp vào bằng apply_config
    _file_format: str  # đuôi file xuất biểu đồ (png)
    _figure_size: tuple[float, float]  # [rộng, cao], đơn vị inch
    _dpi: int
    _palette: list[str]  # bảng màu
    _top_n_categories: int  # số ngành chi tiêu cao nhất được đưa vào boxplot và histogram theo ngành
    _hist_bins: int  # số bin của histogram

    # -- thuộc tính nạp từ config (section analysis), dùng để nhận biết bảng và lấy cột
    _col_category: str  # tên cột ngành hàng
    _col_time: str  # tên cột thời điểm đặt hàng
    _col_net_aov: str  # tên cột Net AOV (có trong bảng theo đơn)
    _col_spend: str  # tên cột category spend (có trong bảng theo đơn x ngành)

    def __init__(self) -> None:
        """Khởi tạo các thuộc tính cấu hình về giá trị rỗng, _is_configured về False và dựng _charts_by_table
        (mỗi biểu đồ là một cặp tên file, hàm vẽ). Cấu hình được đưa vào sau, qua apply_config do DataPipeline gọi."""
        # biểu đồ dùng chung một hàm nhưng khác tham số (log, aggfunc) thì bọc bằng lambda:
        #   ("net_aov_phan_bo_log", lambda df: self._plot_net_aov_distribution(df, log=True))
        #
        # TABLE_ORDER:
        #   net_aov_phan_bo, net_aov_phan_bo_log, net_aov_ecdf, net_aov_violin_thang,
        #   heatmap_so_don_thu_gio, heatmap_trung_vi_thu_gio, net_aov_hist_thang, doanh_thu_thang
        # TABLE_CATEGORY:
        #   top_nganh_boxplot, category_spend_ecdf_3_nganh, category_spend_hist_nganh
        raise NotImplementedError

    def apply_config(self, config: dict[str, dict[str, Any]]) -> None:
        """Nhận một dict chứa các section mà class cần và gán vào các thuộc tính cấu hình."""
        # check_key(CONFIG_SECTIONS, config)
        # check_key(["file_format", "figure_size", "dpi", "palette", "top_n_categories", "hist_bins"], config["visualizer"])
        # check_key(["col_category", "col_time", "col_net_aov", "col_spend"], config["analysis"])
        # đánh dấu _is_configured = True
        raise NotImplementedError

    def ve_bieu_do(self, df: pd.DataFrame, thu_muc_ra: str | Path) -> list[Path]:
        """API public bắt buộc của đồ án: nhận một trong hai bảng của AOVAnalyzer, nhận biết đó là bảng nào,
        vẽ toàn bộ biểu đồ của bảng đó, lưu png vào thu_muc_ra và trả về danh sách đường dẫn các file đã lưu."""
        # raise ConfigError nếu chưa apply_config
        # loai = self._detect_table_type(df), rồi lặp qua self._charts_by_table[loai]:
        #   fig = ham_ve(df); lưu bằng _save_figure
        raise NotImplementedError

    def _detect_table_type(self, df: pd.DataFrame) -> str:
        """Nhận biết df là bảng gì dựa vào cột: có _col_net_aov thì trả TABLE_ORDER,
        có _col_spend thì trả TABLE_CATEGORY, không khớp loại nào thì raise PipelineError kèm danh sách cột đang có."""
        raise NotImplementedError

    def _add_time_columns(self, df: pd.DataFrame) -> pd.DataFrame:
        """Trả về bản copy của df có thêm các cột tháng, thứ trong tuần và giờ,
        tách từ cột thời điểm đặt hàng (_col_time), dùng cho biểu đồ theo mùa vụ."""
        raise NotImplementedError

    def _save_figure(self, fig: Figure, file_name: str, thu_muc_ra: Path) -> Path:
        """Lưu Figure thành file (tên file + _file_format) vào thu_muc_ra với _dpi đã cấu hình,
        tự tạo thư mục nếu chưa có, đóng figure bằng plt.close rồi trả về đường dẫn file đã lưu."""
        raise NotImplementedError

    # -- biểu đồ của bảng theo đơn (TABLE_ORDER)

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

    # -- biểu đồ của bảng theo (đơn, ngành) (TABLE_CATEGORY)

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
