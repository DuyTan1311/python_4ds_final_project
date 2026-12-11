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

    def ve_bieu_do(self, df: pd.DataFrame, thu_muc_ra: str | Path | None = None) -> list[Path]:
        """API public bắt buộc của đồ án: nhận một trong hai bảng của AOVAnalyzer, nhận biết đó là bảng nào,
        vẽ toàn bộ biểu đồ của bảng đó, lưu theo định dạng cấu hình và trả về danh sách đường dẫn các file đã lưu.
        Nếu không truyền thu_muc_ra thì dùng figure_dir trong cấu hình."""
        if not self._is_configured:
            raise ConfigError("DataVisualizer chưa được nạp cấu hình.")

        loai = self._detect_table_type(df)
        output_dir = self._paths["figure_dir"] if thu_muc_ra is None else Path(thu_muc_ra)
        saved_paths = []

        for file_name, plot_function in self._charts_by_table[loai]:
            fig = plot_function(df)
            file_path = self._save_figure(fig, file_name, output_dir)
            saved_paths.append(file_path)

        return saved_paths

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
        if not self._is_configured:
            raise ConfigError("DataVisualizer chưa được nạp cấu hình.")

        try:
            thu_muc_ra.mkdir(parents=True, exist_ok=True)
            file_path = thu_muc_ra / f"{file_name}.{self._file_format}"
            fig.savefig(
                file_path,
                format=self._file_format,
                dpi=self._dpi,
                bbox_inches="tight",
            )
        finally:
            plt.close(fig)

        return file_path

    # biểu đồ của bảng theo đơn (TABLE_ORDER)

    def _plot_net_aov_distribution(self, df: pd.DataFrame, log: bool) -> Figure:
        """Phân bố Net AOV toàn sàn bằng histogram; log=True thì dùng thang log."""
        if not self._is_configured:
            raise ConfigError("DataVisualizer chưa được nạp cấu hình.")

        values = df[self._columns["col_net_aov"]].dropna()
        if log:
            values = values[values > 0]
        if values.empty:
            raise PipelineError("Không có Net AOV hợp lệ để vẽ histogram.")

        fig, ax = plt.subplots(figsize=self._figure_size, dpi=self._dpi)
        sns.histplot(
            x=values,
            bins=self._hist_bins,
            log_scale=log,
            color=self._palette[0] if self._palette else None,
            ax=ax,
        )
        ax.set_title("Phân bố Net AOV toàn sàn" + (" — thang log" if log else ""))
        ax.set_xlabel("Net AOV (BRL)" + (" — thang log" if log else ""))
        ax.set_ylabel("Số đơn hàng")
        fig.tight_layout()
        return fig

    def _plot_net_aov_ecdf(self, df: pd.DataFrame) -> Figure:
        """ECDF của Net AOV toàn sàn."""
        if not self._is_configured:
            raise ConfigError("DataVisualizer chưa được nạp cấu hình.")

        values = df[self._columns["col_net_aov"]].dropna()
        if values.empty:
            raise PipelineError("Không có Net AOV hợp lệ để vẽ ECDF.")

        fig, ax = plt.subplots(figsize=self._figure_size, dpi=self._dpi)
        sns.ecdfplot(
            x=values,
            color=self._palette[0] if self._palette else None,
            ax=ax,
        )
        ax.set_title("ECDF của Net AOV toàn sàn")
        ax.set_xlabel("Net AOV (BRL)")
        ax.set_ylabel("Tỷ lệ đơn có Net AOV ≤ x")
        ax.set_ylim(0, 1.02)
        ax.grid(alpha=0.3)
        fig.tight_layout()
        return fig

    def _plot_monthly_violin(self, df: pd.DataFrame) -> Figure:
        """Violin Net AOV của từng tháng trên cùng một hình."""
        data = self._add_time_columns(df)
        value_column = self._columns["col_net_aov"]
        data = data.dropna(subset=["month", value_column])
        if data.empty:
            raise PipelineError("Không có dữ liệu hợp lệ để vẽ violin theo tháng.")

        months = sorted(data["month"].unique())
        month_labels = [str(month) for month in months]
        data["month"] = data["month"].astype(str)

        fig, ax = plt.subplots(figsize=self._figure_size, dpi=self._dpi)
        sns.violinplot(
            data=data,
            x="month",
            y=value_column,
            order=month_labels,
            inner="quart",
            cut=0,
            color=self._palette[0] if self._palette else None,
            ax=ax,
        )
        ax.set_title("Phân bố Net AOV theo tháng")
        ax.set_xlabel("Tháng mua hàng")
        ax.set_ylabel("Net AOV (BRL)")
        ax.tick_params(axis="x", labelrotation=60)
        fig.tight_layout()
        return fig

    def _plot_weekday_hour_heatmap(self, df: pd.DataFrame, aggfunc: str) -> Figure:
        """Heatmap theo thứ trong tuần x giờ; aggfunc là "count" (số đơn) hoặc "median" (trung vị Net AOV)."""
        if aggfunc not in ("count", "median"):
            raise PipelineError("aggfunc của heatmap phải là 'count' hoặc 'median'.")

        data = self._add_time_columns(df)
        value_column = self._columns["col_net_aov"]
        data = data.dropna(subset=["day_of_week", "hour", value_column])
        if data.empty:
            raise PipelineError("Không có dữ liệu hợp lệ để vẽ heatmap thứ và giờ.")

        grid = data.pivot_table(
            index="day_of_week",
            columns="hour",
            values=value_column,
            aggfunc=aggfunc,
        ).reindex(index=range(7), columns=range(24))

        if aggfunc == "count":
            grid = grid.fillna(0)
            title = "Số đơn hàng theo thứ và giờ"
            color_label = "Số đơn hàng"
            cmap = "Blues"
        else:
            title = "Trung vị Net AOV theo thứ và giờ"
            color_label = "Trung vị Net AOV (BRL)"
            cmap = "YlOrRd"

        fig, ax = plt.subplots(figsize=self._figure_size, dpi=self._dpi)
        sns.heatmap(
            grid,
            cmap=cmap,
            xticklabels=list(range(24)),
            yticklabels=["Thứ 2", "Thứ 3", "Thứ 4", "Thứ 5", "Thứ 6", "Thứ 7", "CN"],
            cbar_kws={"label": color_label},
            ax=ax,
        )
        ax.set_title(title)
        ax.set_xlabel("Giờ trong ngày")
        ax.set_ylabel("Thứ trong tuần")
        ax.tick_params(axis="y", labelrotation=0)
        fig.tight_layout()
        return fig

    def _plot_monthly_hist(self, df: pd.DataFrame) -> Figure:
        """Histogram phân bố Net AOV theo từng tháng (mỗi tháng một ô con)."""
        data = self._add_time_columns(df)
        value_column = self._columns["col_net_aov"]
        data = data.dropna(subset=["month", value_column])
        if data.empty:
            raise PipelineError("Không có dữ liệu hợp lệ để vẽ histogram theo tháng.")

        months = sorted(data["month"].unique())
        ncols = min(3, len(months))
        nrows = (len(months) + ncols - 1) // ncols
        height = max(self._figure_size[1], nrows * self._figure_size[1] / 2)
        fig, axes = plt.subplots(
            nrows,
            ncols,
            figsize=(self._figure_size[0], height),
            dpi=self._dpi,
            sharex=True,
            squeeze=False,
        )
        axes_list = list(axes.flat)
        minimum = data[value_column].min()
        maximum = data[value_column].max()
        binrange = (minimum, maximum) if minimum < maximum else None

        for ax, month in zip(axes_list, months):
            values = data.loc[data["month"] == month, value_column]
            sns.histplot(
                x=values,
                bins=self._hist_bins,
                binrange=binrange,
                color=self._palette[0] if self._palette else None,
                ax=ax,
            )
            ax.set_title(str(month))
            ax.set_xlabel("Net AOV (BRL)")
            ax.set_ylabel("Số đơn hàng")

        for ax in axes_list[len(months):]:
            ax.set_visible(False)

        fig.suptitle("Phân bố Net AOV theo từng tháng")
        fig.tight_layout(rect=(0, 0, 1, 0.96))
        return fig

    def _plot_monthly_revenue(self, df: pd.DataFrame) -> Figure:
        """Biểu đồ cột tổng doanh thu (tổng Net AOV) của từng tháng."""
        data = self._add_time_columns(df)
        value_column = self._columns["col_net_aov"]
        data = data.dropna(subset=["month", value_column])
        if data.empty:
            raise PipelineError("Không có dữ liệu hợp lệ để vẽ doanh thu theo tháng.")

        monthly_revenue = data.groupby("month")[value_column].sum().sort_index()

        fig, ax = plt.subplots(figsize=self._figure_size, dpi=self._dpi)
        sns.barplot(
            x=monthly_revenue.index.astype(str),
            y=monthly_revenue.to_numpy(),
            errorbar=None,
            color=self._palette[0] if self._palette else None,
            ax=ax,
        )
        ax.set_title("Tổng doanh thu theo tháng")
        ax.set_xlabel("Tháng mua hàng")
        ax.set_ylabel("Doanh thu (BRL)")
        ax.tick_params(axis="x", labelrotation=60)
        fig.tight_layout()
        return fig

    # biểu đồ của bảng theo (đơn, ngành) (TABLE_CATEGORY)

    def _plot_top_category_boxplot(self, df: pd.DataFrame) -> Figure:
        """Boxplot category spend của _top_n_categories ngành có tổng chi tiêu cao nhất."""
        if not self._is_configured:
            raise ConfigError("DataVisualizer chưa được nạp cấu hình.")

        category_column = self._columns["col_category"]
        spend_column = self._columns["col_spend"]
        data = df.dropna(subset=[category_column, spend_column])
        top_categories = (
            data.groupby(category_column)[spend_column]
            .sum()
            .sort_values(ascending=False, kind="stable")
            .head(self._top_n_categories)
            .index.tolist()
        )
        if not top_categories:
            raise PipelineError("Không có ngành hàng hợp lệ để vẽ boxplot.")

        data = data[data[category_column].isin(top_categories)]
        height = max(self._figure_size[1], len(top_categories) * 0.4)
        fig, ax = plt.subplots(
            figsize=(self._figure_size[0], height), dpi=self._dpi
        )
        sns.boxplot(
            data=data,
            x=spend_column,
            y=category_column,
            order=top_categories,
            color=self._palette[0] if self._palette else None,
            ax=ax,
        )
        ax.set_title(f"Chi tiêu trong một đơn của {len(top_categories)} ngành có tổng chi tiêu cao nhất")
        ax.set_xlabel("Category spend (BRL)")
        ax.set_ylabel("Ngành hàng")
        fig.tight_layout()
        return fig

    def _plot_category_ecdf(self, df: pd.DataFrame) -> Figure:
        """ECDF category spend của 3 ngành đại diện cho nhóm nhiều đơn, số đơn trung bình và ít đơn."""
        # chọn 3 ngành bằng _pick_three_categories
        if not self._is_configured:
            raise ConfigError("DataVisualizer chưa được nạp cấu hình.")

        category_column = self._columns["col_category"]
        spend_column = self._columns["col_spend"]
        data = df.dropna(subset=[category_column, spend_column])
        categories = self._pick_three_categories(data)
        if not categories:
            raise PipelineError("Không có ngành hàng hợp lệ để vẽ ECDF.")

        fig, ax = plt.subplots(figsize=self._figure_size, dpi=self._dpi)
        for index, category in enumerate(categories):
            values = data.loc[data[category_column] == category, spend_column]
            color = self._palette[index % len(self._palette)] if self._palette else None
            sns.ecdfplot(x=values, label=category, color=color, ax=ax)

        ax.set_title("ECDF chi tiêu của các ngành nhiều đơn, trung bình và ít đơn")
        ax.set_xlabel("Category spend (BRL)")
        ax.set_ylabel("Tỷ lệ đơn có chi tiêu ngành ≤ x")
        ax.set_ylim(0, 1.02)
        ax.grid(alpha=0.3)
        ax.legend(title="Ngành hàng")
        fig.tight_layout()
        return fig

    def _plot_category_hist(self, df: pd.DataFrame) -> Figure:
        """Histogram phân bố category spend theo ngành (mỗi ngành một ô con, lấy _top_n_categories ngành chi tiêu cao nhất)."""
        if not self._is_configured:
            raise ConfigError("DataVisualizer chưa được nạp cấu hình.")

        category_column = self._columns["col_category"]
        spend_column = self._columns["col_spend"]
        data = df.dropna(subset=[category_column, spend_column])
        top_categories = (
            data.groupby(category_column)[spend_column]
            .sum()
            .sort_values(ascending=False, kind="stable")
            .head(self._top_n_categories)
            .index.tolist()
        )
        if not top_categories:
            raise PipelineError("Không có ngành hàng hợp lệ để vẽ histogram.")

        data = data[data[category_column].isin(top_categories)]
        ncols = min(3, len(top_categories))
        nrows = (len(top_categories) + ncols - 1) // ncols
        height = max(self._figure_size[1], nrows * self._figure_size[1] / 2)
        fig, axes = plt.subplots(
            nrows,
            ncols,
            figsize=(self._figure_size[0], height),
            dpi=self._dpi,
            sharex=True,
            squeeze=False,
        )
        axes_list = list(axes.flat)
        minimum = data[spend_column].min()
        maximum = data[spend_column].max()
        binrange = (minimum, maximum) if minimum < maximum else None

        for ax, category in zip(axes_list, top_categories):
            values = data.loc[data[category_column] == category, spend_column]
            sns.histplot(
                x=values,
                bins=self._hist_bins,
                binrange=binrange,
                color=self._palette[0] if self._palette else None,
                ax=ax,
            )
            ax.set_title(category)
            ax.set_xlabel("Category spend (BRL)")
            ax.set_ylabel("Số đơn hàng")

        for ax in axes_list[len(top_categories):]:
            ax.set_visible(False)

        fig.suptitle("Phân bố chi tiêu của các ngành có tổng chi tiêu cao nhất")
        fig.tight_layout(rect=(0, 0, 1, 0.96))
        return fig

    def _pick_three_categories(self, df: pd.DataFrame) -> list[str]:
        """Xếp hạng các ngành theo số đơn rồi chọn 3 ngành: nhiều đơn nhất, ở giữa bảng xếp hạng và ít đơn nhất."""
        if not self._is_configured:
            raise ConfigError("DataVisualizer chưa được nạp cấu hình.")

        # Bảng đầu vào có một dòng cho mỗi cặp (đơn, ngành).
        order_counts = (
            df.groupby(self._columns["col_category"])
            .size()
            .sort_values(ascending=False, kind="stable")
        )
        categories = order_counts.index.tolist()
        if len(categories) <= 3:
            return categories

        return [categories[0], categories[len(categories) // 2], categories[-1]]
