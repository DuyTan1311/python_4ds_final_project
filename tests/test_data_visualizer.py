"""Test DataVisualizer bằng dữ liệu giả; chưa xét bảng rỗng."""

from math import isnan
from pathlib import Path

import pandas as pd
import pytest

from data_analysis_project.data_visualizer import DataVisualizer
from data_analysis_project.exceptions import ConfigError, PipelineError

# Import visualizer trước pyplot để module chọn backend Agg.
import matplotlib.pyplot as plt
from matplotlib.figure import Figure


pytestmark = pytest.mark.usefixtures("close_figures")

ORDER_CHART_NAMES = [
    "net_aov_phan_bo",
    "net_aov_phan_bo_log",
    "net_aov_ecdf",
    "net_aov_violin_thang",
    "heatmap_so_don_thu_gio",
    "heatmap_trung_vi_thu_gio",
    "net_aov_hist_thang",
    "doanh_thu_thang",
]
CATEGORY_CHART_NAMES = [
    "top_nganh_boxplot",
    "category_spend_ecdf_3_nganh",
    "category_spend_hist_nganh",
]
MONTH_LABELS = ["2017-11", "2017-12", "2018-01", "2018-11"]


# ---------- Khởi tạo và cấu hình ----------

def test_initial_state():
    """Chưa nạp cấu hình nhưng đã đăng ký đủ biểu đồ cho hai loại bảng."""
    visualizer = DataVisualizer()

    assert not visualizer.is_configured
    assert visualizer._columns == {}
    assert visualizer._paths == {}
    assert [name for name, _ in visualizer._charts_by_table["order"]] == ORDER_CHART_NAMES
    assert [name for name, _ in visualizer._charts_by_table["category"]] == CATEGORY_CHART_NAMES
    for charts in visualizer._charts_by_table.values():
        assert all(callable(plot) for _, plot in charts)


def test_apply_config(visualizer_config):
    """Nạp đủ cấu hình, đổi kiểu đường dẫn/kích thước, chỉ lấy các key col_*."""
    figure_dir = visualizer_config["paths"]["figure_dir"]
    visualizer_config["paths"]["figure_dir"] = str(figure_dir)
    visualizer = DataVisualizer()

    visualizer.apply_config(visualizer_config)

    assert visualizer.is_configured
    assert visualizer._file_format == "png"
    assert visualizer._figure_size == (8, 5)
    assert visualizer._dpi == 72
    assert visualizer._palette == ["#0072B2", "#E69F00", "#009E73"]
    assert visualizer._top_n_categories == 4
    assert visualizer._hist_bins == 5
    assert visualizer._columns == {
        "col_order_id": "order_id",
        "col_category": "product_category_name",
        "col_time": "order_purchase_timestamp",
        "col_price": "price",
        "col_net_aov": "net_aov",
        "col_spend": "category_spend",
    }
    assert visualizer._paths == {"figure_dir": figure_dir}
    assert isinstance(visualizer._paths["figure_dir"], Path)
    assert not figure_dir.exists()


@pytest.mark.parametrize(
    "section, key",
    [
        ("visualizer", None),
        ("analysis", None),
        ("paths", None),
        ("visualizer", "file_format"),
        ("visualizer", "figure_size"),
        ("visualizer", "dpi"),
        ("visualizer", "palette"),
        ("visualizer", "top_n_categories"),
        ("visualizer", "hist_bins"),
        ("analysis", "col_category"),
        ("analysis", "col_time"),
        ("analysis", "col_net_aov"),
        ("analysis", "col_spend"),
        ("paths", "figure_dir"),
    ],
)
def test_apply_config_missing_key(visualizer_config, section, key):
    """Thiếu section hoặc key bắt buộc thì báo lỗi và chưa đánh dấu đã cấu hình."""
    if key is None:
        del visualizer_config[section]
    else:
        del visualizer_config[section][key]
    visualizer = DataVisualizer()

    with pytest.raises(ConfigError, match=key or section):
        visualizer.apply_config(visualizer_config)

    assert not visualizer.is_configured


def test_apply_config_can_replace_previous_config(configured_visualizer, visualizer_config):
    """Nạp lần hai thay được số bin và tên cột của lần trước."""
    visualizer_config["visualizer"]["hist_bins"] = 3
    visualizer_config["analysis"]["col_net_aov"] = "order_total"

    configured_visualizer.apply_config(visualizer_config)

    assert configured_visualizer._hist_bins == 3
    assert configured_visualizer._columns["col_net_aov"] == "order_total"


# ---------- Nhận diện bảng và xử lý dữ liệu ----------

@pytest.mark.parametrize(
    "table_name, expected",
    [("order_table", "order"), ("order_category_table", "category")],
)
def test_detect_table_type(configured_visualizer, request, table_name, expected):
    df = request.getfixturevalue(table_name)

    assert configured_visualizer._detect_table_type(df) == expected


def test_detect_table_with_both_value_columns(configured_visualizer, order_table):
    """Nếu có cả hai cột giá trị thì ưu tiên nhận là bảng đơn."""
    df = order_table.assign(category_spend=10.0)

    assert configured_visualizer._detect_table_type(df) == "order"


def test_detect_unknown_table(configured_visualizer):
    df = pd.DataFrame({"unexpected_column": [1]})

    with pytest.raises(PipelineError, match="unexpected_column"):
        configured_visualizer._detect_table_type(df)


@pytest.mark.parametrize("as_string", [False, True])
def test_add_time_columns(configured_visualizer, order_table, as_string):
    """Tách đúng năm-tháng, thứ (thứ Hai = 0), giờ, giữ nguyên bảng và index gốc."""
    df = order_table.copy()
    df.index = range(100, 112)
    if as_string:
        df["order_purchase_timestamp"] = df["order_purchase_timestamp"].dt.strftime(
            "%Y-%m-%d %H:%M:%S"
        )
    original = df.copy(deep=True)

    result = configured_visualizer._add_time_columns(df)

    assert result is not df
    pd.testing.assert_frame_equal(df, original)
    pd.testing.assert_frame_equal(result[original.columns], original)
    assert result["month"].tolist() == list(pd.PeriodIndex([
        "2018-01", "2017-11", "2018-11", "2017-12", "2017-11", "2018-01",
        "2017-12", "2018-11", "2017-11", "2017-12", "2018-01", "2018-11",
    ], freq="M"))
    assert result["day_of_week"].tolist() == [2, 0, 6, 4, 0, 3, 5, 0, 0, 6, 4, 1]
    assert result["hour"].tolist() == [15, 10, 23, 8, 10, 16, 9, 0, 10, 11, 17, 12]


def test_add_time_columns_missing_time(configured_visualizer, order_table):
    df = order_table.drop(columns="order_purchase_timestamp")

    with pytest.raises(PipelineError, match="order_purchase_timestamp"):
        configured_visualizer._add_time_columns(df)


def test_pick_three_categories(configured_visualizer, order_category_table):
    """Chọn theo số đơn: nhiều nhất, giữa bảng xếp hạng, ít nhất."""
    result = configured_visualizer._pick_three_categories(order_category_table)

    assert result == ["books", "beauty", "electronics"]


@pytest.mark.parametrize("categories", [["books"], ["books", "toys"], ["books", "toys", "beauty"]])
def test_pick_at_most_three_categories(configured_visualizer, order_category_table, categories):
    df = order_category_table[
        order_category_table["product_category_name"].isin(categories)
    ]

    assert configured_visualizer._pick_three_categories(df) == categories


@pytest.mark.parametrize("table_name", ["order_table", "order_category_table"])
def test_custom_column_names(visualizer_config, request, table_name):
    """Nhận diện, tách thời gian và vẽ đều dùng tên cột lấy từ config."""
    renamed = {
        "order_purchase_timestamp": "purchase_time",
        "net_aov": "order_total",
        "product_category_name": "category",
        "category_spend": "spend",
    }
    for key in ("col_time", "col_net_aov", "col_category", "col_spend"):
        visualizer_config["analysis"][key] = renamed[visualizer_config["analysis"][key]]
    df = request.getfixturevalue(table_name).rename(columns=renamed)
    visualizer = DataVisualizer()
    visualizer.apply_config(visualizer_config)

    if table_name == "order_table":
        assert visualizer._detect_table_type(df) == "order"
        assert visualizer._add_time_columns(df)["hour"].iloc[0] == 15
        fig = visualizer._plot_monthly_revenue(df)
        assert [bar.get_height() for bar in fig.axes[0].patches] == pytest.approx(
            [60, 150, 240, 330]
        )
    else:
        assert visualizer._detect_table_type(df) == "category"
        fig = visualizer._plot_category_ecdf(df)
        assert [line.get_label() for line in fig.axes[0].lines] == [
            "books", "beauty", "electronics"
        ]


# ---------- Biểu đồ theo đơn ----------

@pytest.mark.parametrize("log", [False, True])
def test_net_aov_distribution(configured_visualizer, order_table, log):
    fig = configured_visualizer._plot_net_aov_distribution(order_table, log=log)
    ax = fig.axes[0]

    assert isinstance(fig, Figure)
    assert fig.get_size_inches().tolist() == pytest.approx([8, 5])
    assert fig.dpi == 72
    assert ax.get_xscale() == ("log" if log else "linear")
    assert len(ax.patches) == 5
    assert sum(bar.get_height() for bar in ax.patches) == pytest.approx(12)
    if not log:
        assert [bar.get_height() for bar in ax.patches] == pytest.approx([3, 2, 2, 2, 3])


def test_log_distribution_filters_non_positive_values(configured_visualizer, order_table):
    """Bảng vẫn có giá trị dương sau khi loại 0 và giá trị âm."""
    df = order_table.copy()
    df.loc[[0, 1], "net_aov"] = [0.0, -10.0]

    fig = configured_visualizer._plot_net_aov_distribution(df, log=True)

    assert fig.axes[0].get_xscale() == "log"
    assert sum(bar.get_height() for bar in fig.axes[0].patches) == pytest.approx(10)
    assert all(bar.get_x() > 0 for bar in fig.axes[0].patches)


def test_net_aov_ecdf(configured_visualizer, order_table):
    fig = configured_visualizer._plot_net_aov_ecdf(order_table)
    ax = fig.axes[0]

    assert len(ax.lines) == 1
    line = ax.lines[0]
    assert line.get_xdata().tolist() == [float("-inf")] + list(range(10, 121, 10))
    assert line.get_ydata().tolist() == pytest.approx([index / 12 for index in range(13)])
    assert ax.get_ylim() == pytest.approx((0, 1.02))


def test_monthly_violin(configured_visualizer, order_table):
    """Các violin được xếp đúng tháng và chứa đúng khoảng giá trị mỗi tháng."""
    fig = configured_visualizer._plot_monthly_violin(order_table)
    ax = fig.axes[0]

    assert [label.get_text() for label in ax.get_xticklabels()] == MONTH_LABELS
    assert len(ax.collections) == 4
    for body, (minimum, maximum) in zip(ax.collections, [(10, 30), (40, 60), (70, 90), (100, 120)]):
        values = body.get_paths()[0].vertices[:, 1]
        assert values.min() == pytest.approx(minimum)
        assert values.max() == pytest.approx(maximum)


@pytest.mark.parametrize("aggfunc", ["count", "median"])
def test_weekday_hour_heatmap(configured_visualizer, order_table, aggfunc):
    """Kiểm tra từng ô, kể cả ô không có đơn, trên toàn bộ ma trận 7 x 24."""
    fig = configured_visualizer._plot_weekday_hour_heatmap(order_table, aggfunc=aggfunc)
    ax = fig.axes[0]
    grid = ax.collections[0].get_array().reshape(7, 24).filled(float("nan"))
    # (thứ, giờ): Net AOV; riêng ô thứ Hai giờ 10 có 3 đơn 10, 20, 30.
    occupied_cells = {
        (0, 0): 110, (0, 10): 20, (1, 12): 120, (2, 15): 70,
        (3, 16): 80, (4, 8): 40, (4, 17): 90, (5, 9): 50,
        (6, 11): 60, (6, 23): 100,
    }

    assert len(ax.get_xticklabels()) == 24
    assert [label.get_text() for label in ax.get_yticklabels()] == [
        "Thứ 2", "Thứ 3", "Thứ 4", "Thứ 5", "Thứ 6", "Thứ 7", "CN"
    ]
    for day in range(7):
        for hour in range(24):
            cell = (day, hour)
            if aggfunc == "count":
                expected = 3 if cell == (0, 10) else int(cell in occupied_cells)
                assert grid[day, hour] == expected, cell
            elif cell in occupied_cells:
                assert grid[day, hour] == occupied_cells[cell], cell
            else:
                assert isnan(grid[day, hour]), cell


@pytest.mark.parametrize("aggfunc", ["sum", "mean", ""])
def test_heatmap_invalid_aggregation(configured_visualizer, order_table, aggfunc):
    with pytest.raises(PipelineError, match="aggfunc"):
        configured_visualizer._plot_weekday_hour_heatmap(order_table, aggfunc=aggfunc)


def test_monthly_hist(configured_visualizer, order_table):
    """Bốn tháng dùng chung bin; hai ô cuối trong lưới 2 x 3 bị ẩn."""
    fig = configured_visualizer._plot_monthly_hist(order_table)
    visible_axes = [ax for ax in fig.axes if ax.get_visible()]
    expected_counts = [
        [3, 0, 0, 0, 0],
        [0, 2, 1, 0, 0],
        [0, 0, 1, 2, 0],
        [0, 0, 0, 0, 3],
    ]

    assert len(fig.axes) == 6
    assert len(visible_axes) == 4
    assert [ax.get_title() for ax in visible_axes] == MONTH_LABELS
    for ax, counts in zip(visible_axes, expected_counts):
        assert [bar.get_height() for bar in ax.patches] == pytest.approx(counts)
        assert [bar.get_x() for bar in ax.patches] == pytest.approx([10, 32, 54, 76, 98])
        assert [bar.get_width() for bar in ax.patches] == pytest.approx([22] * 5)


def test_monthly_hist_single_month(configured_visualizer, order_table):
    df = order_table.iloc[[1, 4, 8]]

    fig = configured_visualizer._plot_monthly_hist(df)

    assert len(fig.axes) == 1
    assert fig.axes[0].get_title() == "2017-11"
    assert sum(bar.get_height() for bar in fig.axes[0].patches) == pytest.approx(3)


def test_monthly_revenue(configured_visualizer, order_table):
    fig = configured_visualizer._plot_monthly_revenue(order_table)
    ax = fig.axes[0]

    assert [label.get_text() for label in ax.get_xticklabels()] == MONTH_LABELS
    assert [bar.get_height() for bar in ax.patches] == pytest.approx([60, 150, 240, 330])


# ---------- Biểu đồ theo (đơn, ngành) ----------

@pytest.mark.parametrize(
    "top_n, expected",
    [
        (1, ["sports"]),
        (4, ["sports", "electronics", "beauty", "toys"]),
        (20, ["sports", "electronics", "beauty", "toys", "books"]),
    ],
)
def test_top_category_boxplot(configured_visualizer, visualizer_config, order_category_table, top_n, expected):
    """Chọn ngành theo tổng chi, kể cả khi top_n lớn hơn số ngành đang có."""
    visualizer_config["visualizer"]["top_n_categories"] = top_n
    configured_visualizer.apply_config(visualizer_config)

    fig = configured_visualizer._plot_top_category_boxplot(order_category_table)

    ax = fig.axes[0]
    assert [label.get_text() for label in ax.get_yticklabels()] == expected
    expected_quartiles = {
        "sports": (175, 225),
        "electronics": (300, 300),
        "beauty": (50, 70),
        "toys": (17.5, 32.5),
        "books": (8, 12),
    }
    assert len(ax.patches) == len(expected)
    for box, category in zip(ax.patches, expected):
        values = box.get_path().vertices[:, 0]
        assert (values.min(), values.max()) == pytest.approx(expected_quartiles[category])


@pytest.mark.parametrize("palette", [["#0072B2", "#E69F00", "#009E73"], ["#0072B2"], []])
def test_category_ecdf(configured_visualizer, visualizer_config, order_category_table, palette):
    """ECDF đúng từng ngành; bảng màu ngắn hoặc rỗng vẫn vẽ được."""
    visualizer_config["visualizer"]["palette"] = palette
    configured_visualizer.apply_config(visualizer_config)

    fig = configured_visualizer._plot_category_ecdf(order_category_table)
    ax = fig.axes[0]
    expected_values = {
        "books": [6, 8, 10, 12, 14],
        "beauty": [40, 60, 80],
        "electronics": [300],
    }

    assert [line.get_label() for line in ax.lines] == list(expected_values)
    assert [text.get_text() for text in ax.get_legend().get_texts()] == list(expected_values)
    for line in ax.lines:
        values = expected_values[line.get_label()]
        assert line.get_xdata().tolist() == [float("-inf")] + values
        assert line.get_ydata().tolist() == pytest.approx(
            [index / len(values) for index in range(len(values) + 1)]
        )


def test_category_hist(configured_visualizer, order_category_table):
    """Lọc đúng 4 ngành tổng chi cao nhất và dùng chung khoảng bin sau khi lọc."""
    fig = configured_visualizer._plot_category_hist(order_category_table)
    visible_axes = [ax for ax in fig.axes if ax.get_visible()]
    expected_counts = [
        [0, 0, 1, 0, 1],
        [0, 0, 0, 0, 1],
        [2, 1, 0, 0, 0],
        [4, 0, 0, 0, 0],
    ]

    assert len(fig.axes) == 6
    assert len(visible_axes) == 4
    assert [ax.get_title() for ax in visible_axes] == ["sports", "electronics", "beauty", "toys"]
    for ax, counts in zip(visible_axes, expected_counts):
        assert [bar.get_height() for bar in ax.patches] == pytest.approx(counts)
        assert [bar.get_x() for bar in ax.patches] == pytest.approx([10, 68, 126, 184, 242])
        assert [bar.get_width() for bar in ax.patches] == pytest.approx([58] * 5)


def test_category_hist_single_category(configured_visualizer, order_category_table):
    df = order_category_table[order_category_table["product_category_name"] == "books"]

    fig = configured_visualizer._plot_category_hist(df)

    assert len(fig.axes) == 1
    assert fig.axes[0].get_title() == "books"
    assert sum(bar.get_height() for bar in fig.axes[0].patches) == pytest.approx(5)


@pytest.mark.parametrize("method", ["_plot_monthly_hist", "_plot_category_hist"])
def test_hist_with_equal_values(configured_visualizer, order_table, order_category_table, method):
    """Giá trị giống nhau vẫn vẽ được histogram và đếm đủ dòng."""
    if method == "_plot_monthly_hist":
        df = order_table.copy()
        df["net_aov"] = 50.0
    else:
        df = order_category_table.copy()
        # Giữ một ngành để không phụ thuộc quy tắc phá hòa khi xếp top.
        df = df[df["product_category_name"] == "books"].copy()
        df["category_spend"] = 50.0

    fig = getattr(configured_visualizer, method)(df)

    count = sum(
        bar.get_height()
        for ax in fig.axes if ax.get_visible()
        for bar in ax.patches
    )
    assert count == pytest.approx(len(df))


# ---------- Lưu ảnh ----------

def test_save_figure(configured_visualizer, tmp_path):
    """Tự tạo thư mục lồng nhau, ghi PNG đọc được và đóng đúng figure."""
    fig, ax = plt.subplots()
    ax.plot([0, 1], [0, 1])
    output_dir = tmp_path / "nested" / "figures"
    assert not output_dir.exists()

    path = configured_visualizer._save_figure(fig, "test_chart", output_dir)

    assert path == output_dir / "test_chart.png"
    assert path.is_file()
    assert path.read_bytes().startswith(b"\x89PNG\r\n\x1a\n")
    image = plt.imread(path)
    assert image.shape[0] > 0 and image.shape[1] > 0
    assert not plt.fignum_exists(fig.number)


def test_save_figure_uses_configured_options(
    configured_visualizer, visualizer_config, tmp_path, monkeypatch,
):
    """Truyền đúng định dạng và dpi cho savefig; chỉ thay thao tác ghi file ở test này."""
    visualizer_config["visualizer"]["file_format"] = "svg"
    visualizer_config["visualizer"]["dpi"] = 96
    configured_visualizer.apply_config(visualizer_config)
    fig, _ = plt.subplots()
    received = {}

    def fake_savefig(path, **kwargs):
        received["path"] = path
        received.update(kwargs)

    monkeypatch.setattr(fig, "savefig", fake_savefig)

    path = configured_visualizer._save_figure(fig, "options", tmp_path)

    assert received == {
        "path": tmp_path / "options.svg",
        "format": "svg",
        "dpi": 96,
        "bbox_inches": "tight",
    }
    assert path == tmp_path / "options.svg"
    assert not plt.fignum_exists(fig.number)


def test_save_figure_closes_on_write_error(configured_visualizer, tmp_path, monkeypatch):
    fig, _ = plt.subplots()

    def fail_savefig(*args, **kwargs):
        raise OSError("cannot write image")

    monkeypatch.setattr(fig, "savefig", fail_savefig)

    with pytest.raises(OSError, match="cannot write image"):
        configured_visualizer._save_figure(fig, "failed", tmp_path)

    assert not plt.fignum_exists(fig.number)


def test_save_figure_closes_on_directory_error(configured_visualizer, tmp_path):
    """Đường dẫn thư mục bị chặn bởi một file thì vẫn đóng figure."""
    blocked_dir = tmp_path / "blocked"
    blocked_dir.write_text("existing file", encoding="utf-8")
    fig, _ = plt.subplots()

    with pytest.raises(OSError):
        configured_visualizer._save_figure(fig, "failed", blocked_dir)

    assert not plt.fignum_exists(fig.number)
    assert blocked_dir.read_text(encoding="utf-8") == "existing file"


# ---------- API public và luồng vẽ đầy đủ ----------

@pytest.mark.parametrize(
    "chart_name, method, expected_kwargs",
    [
        ("net_aov_phan_bo", "_plot_net_aov_distribution", {"log": False}),
        ("net_aov_phan_bo_log", "_plot_net_aov_distribution", {"log": True}),
        ("heatmap_so_don_thu_gio", "_plot_weekday_hour_heatmap", {"aggfunc": "count"}),
        ("heatmap_trung_vi_thu_gio", "_plot_weekday_hour_heatmap", {"aggfunc": "median"}),
    ],
)
def test_registered_chart_variants(
    configured_visualizer, order_table, monkeypatch,
    chart_name, method, expected_kwargs,
):
    """Các biểu đồ dùng chung hàm phải được đăng ký với đúng chế độ log/aggfunc."""
    calls = []
    expected_figure, _ = plt.subplots()

    def fake_plot(df, **kwargs):
        calls.append((df, kwargs))
        return expected_figure

    monkeypatch.setattr(configured_visualizer, method, fake_plot)
    charts = dict(configured_visualizer._charts_by_table["order"])

    result = charts[chart_name](order_table)

    assert result is expected_figure
    assert len(calls) == 1
    assert calls[0][0] is order_table
    assert calls[0][1] == expected_kwargs


def test_ve_bieu_do_without_config(order_table, tmp_path):
    with pytest.raises(ConfigError, match="chưa được nạp cấu hình"):
        DataVisualizer().ve_bieu_do(order_table, tmp_path / "figures")

    assert not (tmp_path / "figures").exists()


def test_ve_bieu_do_unknown_table(configured_visualizer, visualizer_config):
    with pytest.raises(PipelineError, match="unexpected_column"):
        configured_visualizer.ve_bieu_do(pd.DataFrame({"unexpected_column": [1]}))

    assert not visualizer_config["paths"]["figure_dir"].exists()


@pytest.mark.parametrize(
    "table_name, expected_names, output_kind",
    [
        ("order_table", ORDER_CHART_NAMES, "default"),
        ("order_category_table", CATEGORY_CHART_NAMES, "default"),
        ("order_category_table", CATEGORY_CHART_NAMES, "path"),
        ("order_category_table", CATEGORY_CHART_NAMES, "string"),
    ],
)
def test_ve_bieu_do(
    configured_visualizer, visualizer_config, request, tmp_path,
    table_name, expected_names, output_kind,
):
    """Vẽ thật, lưu đủ ảnh đúng thứ tự và không thay đổi bảng đầu vào."""
    df = request.getfixturevalue(table_name)
    original = df.copy(deep=True)
    default_dir = visualizer_config["paths"]["figure_dir"]
    existing_figures = set(plt.get_fignums())
    if output_kind == "default":
        output_dir = default_dir
        paths = configured_visualizer.ve_bieu_do(df)
    else:
        output_dir = tmp_path / "override" / "figures"
        argument = str(output_dir) if output_kind == "string" else output_dir
        paths = configured_visualizer.ve_bieu_do(df, argument)

    assert paths == [output_dir / f"{name}.png" for name in expected_names]
    assert set(output_dir.iterdir()) == set(paths)
    for path in paths:
        assert path.is_file()
        image = plt.imread(path)
        assert image.shape[0] > 0 and image.shape[1] > 0
    pd.testing.assert_frame_equal(df, original)
    assert set(plt.get_fignums()) == existing_figures
    if output_kind != "default":
        assert not default_dir.exists()
