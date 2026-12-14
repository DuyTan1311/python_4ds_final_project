"""Test cho AOVAnalyzer. Mọi dữ liệu đều là dữ liệu giả."""

import pandas as pd
import pytest

from data_analysis_project.aov_analyzer import AOVAnalyzer
from data_analysis_project.exceptions import ConfigError, PipelineError

NOT_CONFIGURED_MESSAGE = "AOVAnalyzer chưa được nạp config."
NOT_LOADED_MESSAGE = "Chưa nạp dataframe đã làm sạch."

ANALYSIS_KEYS = [
    "threshold_quantile",
    "col_order_id",
    "col_category",
    "col_time",
    "col_price",
    "col_net_aov",
    "col_spend",
]

# Kết quả tính nhẩm từ analysis_df trong conftest.py
EXPECTED_NET_AOV = {"o1": 60.0, "o2": 40.0, "o3": 50.0, "o4": 60.0}
EXPECTED_SPEND = {
    ("o1", "A"): 30.0,
    ("o1", "B"): 30.0,
    ("o2", "A"): 40.0,
    ("o3", "B"): 50.0,
    ("o4", "A"): 60.0,
}
EXPECTED_THRESHOLDS = {"A": 50.0, "B": 45.0}


def count_calls(monkeypatch, analyzer, method_name):
    """Bọc một method để đếm số lần nó được gọi. Trả về list, len(list) là số lần gọi."""
    calls = []
    original = getattr(analyzer, method_name)

    def wrapper(*args, **kwargs):
        calls.append(1)
        return original(*args, **kwargs)

    monkeypatch.setattr(analyzer, method_name, wrapper)
    return calls


# ---------- Cấu hình ----------

def test_apply_config_normally(analysis_config):
    """Cấu hình đủ: is_configured là True, ngưỡng, tên cột và đường dẫn được nạp đúng."""
    analyzer = AOVAnalyzer()

    analyzer.apply_config(analysis_config)

    assert analyzer.is_configured
    assert analyzer._threshold_quantile == 0.75
    assert analyzer._columns == {
        key: value
        for key, value in analysis_config["analysis"].items()
        if key.startswith("col_")
    }
    assert analyzer._paths == {"table_dir": analysis_config["paths"]["table_dir"]}


@pytest.mark.parametrize("method", ["calculate_net_aov", "calculate_category_spend"])
def test_calculate_without_config(method):
    """Chưa apply_config: hai hàm tính raise ConfigError."""
    analyzer = AOVAnalyzer()

    with pytest.raises(ConfigError, match=NOT_CONFIGURED_MESSAGE):
        getattr(analyzer, method)()


@pytest.mark.parametrize("section, key", [
    ("analysis", None),
    ("paths", None),
    *[("analysis", key) for key in ANALYSIS_KEYS],
    ("paths", "table_dir"),
])
def test_missing_config_key(analysis_config, section, key):
    """Thiếu một section hoặc key quan trọng: ConfigError."""
    if key is None:
        del analysis_config[section]
    else:
        del analysis_config[section][key]
    analyzer = AOVAnalyzer()

    with pytest.raises(ConfigError):
        analyzer.apply_config(analysis_config)

    assert not analyzer.is_configured


def test_empty_threshold_quantile_uses_default(analysis_config):
    """threshold_quantile rỗng (None): dùng _default_threshold_quantile."""
    analysis_config["analysis"]["threshold_quantile"] = None
    analyzer = AOVAnalyzer()

    analyzer.apply_config(analysis_config)

    assert analyzer.is_configured
    assert analyzer._threshold_quantile == analyzer._default_threshold_quantile


# ---------- Nạp bảng sạch ----------

@pytest.mark.parametrize(
    "missing", ["order_id", "product_category_name", "order_purchase_timestamp", "price"]
)
def test_input_missing_column(configured_analyzer, analysis_df, missing):
    """Bảng thiếu một cột quan trọng: PipelineError nêu tên cột thiếu."""
    df = analysis_df.drop(columns=[missing])

    with pytest.raises(PipelineError, match=f"Các cột bị thiếu: \\['{missing}'\\]"):
        configured_analyzer.input_cleaned_dataframe(df)


def test_input_resets_cache(loaded_analyzer, analysis_df):
    """Nạp bảng mới: cả hai bảng cache và _thresholds bị reset hoàn toàn."""
    loaded_analyzer.tra_loi_cau_hoi(analysis_df)     # làm đầy cache
    assert loaded_analyzer.order_table is not None
    assert loaded_analyzer.order_category_table is not None
    assert len(loaded_analyzer) == 2

    new_df = analysis_df.iloc[:2]
    loaded_analyzer.input_cleaned_dataframe(new_df)

    assert loaded_analyzer.order_table is None
    assert loaded_analyzer.order_category_table is None
    assert loaded_analyzer.thresholds == {}
    assert len(loaded_analyzer) == 0
    pd.testing.assert_frame_equal(loaded_analyzer._df, new_df)
    assert loaded_analyzer._df is not new_df          # lưu bản copy


# ---------- calculate_net_aov và calculate_category_spend ----------

@pytest.mark.parametrize("method", ["calculate_net_aov", "calculate_category_spend"])
def test_calculate_without_dataframe(configured_analyzer, method):
    """Chưa nạp bảng sạch: PipelineError."""
    with pytest.raises(PipelineError, match=NOT_LOADED_MESSAGE):
        getattr(configured_analyzer, method)()


def test_calculate_net_aov(loaded_analyzer):
    """Bảng theo đơn có đủ cột, net_aov bằng tổng price của đơn, kết quả được cache."""
    result = loaded_analyzer.calculate_net_aov()

    assert result.to_dict() == EXPECTED_NET_AOV
    table = loaded_analyzer.order_table
    assert set(table.columns) == {
        "order_id", "order_purchase_timestamp", "product_category_name", "net_aov"
    }
    assert len(table) == 4


def test_calculate_category_spend(loaded_analyzer):
    """Bảng theo (đơn, ngành) có đủ cột, category_spend đúng, kết quả được cache."""
    result = loaded_analyzer.calculate_category_spend()

    assert result.to_dict() == EXPECTED_SPEND
    table = loaded_analyzer.order_category_table
    assert set(table.columns) == {
        "order_id", "product_category_name", "order_purchase_timestamp", "category_spend"
    }
    assert len(table) == 5


# ---------- calculate_threshold ----------

def test_threshold_without_config():
    """Chưa apply_config: ConfigError."""
    with pytest.raises(ConfigError, match=NOT_CONFIGURED_MESSAGE):
        AOVAnalyzer().calculate_threshold(pd.DataFrame())


@pytest.mark.parametrize(
    "missing", ["product_category_name", "category_spend", "order_id"]
)
def test_threshold_missing_column(loaded_analyzer, missing):
    """Bảng gom thiếu cột: PipelineError nêu tên cột thiếu."""
    loaded_analyzer.calculate_category_spend()
    table = loaded_analyzer.order_category_table.drop(columns=[missing])

    with pytest.raises(PipelineError, match=f"thiếu cột: \\['{missing}'\\]"):
        loaded_analyzer.calculate_threshold(table)


def test_calculate_threshold(loaded_analyzer):
    """Ngưỡng theo ngành đúng, được lưu lại và truy cập được qua len, [] và thresholds."""
    loaded_analyzer.calculate_category_spend()

    result = loaded_analyzer.calculate_threshold(loaded_analyzer.order_category_table)

    assert result == EXPECTED_THRESHOLDS
    assert loaded_analyzer.thresholds == EXPECTED_THRESHOLDS
    assert len(loaded_analyzer) == 2
    assert loaded_analyzer["A"] == 50.0
    with pytest.raises(KeyError):
        loaded_analyzer["khong_co"]


# ---------- _export_table ----------

def test_export_table_without_config():
    """Chưa apply_config: ConfigError."""
    with pytest.raises(ConfigError, match=NOT_CONFIGURED_MESSAGE):
        AOVAnalyzer()._export_table(pd.DataFrame({"a": [1]}), "a.csv")


def test_export_table(configured_analyzer, analysis_config):
    """Bảng được ghi vào table_dir (tự tạo nếu chưa có), giữ cả index."""
    table_dir = analysis_config["paths"]["table_dir"]
    df = pd.DataFrame({"mean": [1.5, 2.5]}, index=pd.Index(["A", "B"], name="nganh"))
    assert not table_dir.exists()

    configured_analyzer._export_table(df, "bang_thu.csv")

    path = table_dir / "bang_thu.csv"
    assert path.is_file()
    pd.testing.assert_frame_equal(pd.read_csv(path, index_col=0), df)


# ---------- tong_hop ----------

def test_tong_hop_without_config(analysis_df):
    """Chưa apply_config: ConfigError."""
    with pytest.raises(ConfigError, match=NOT_CONFIGURED_MESSAGE):
        AOVAnalyzer().tong_hop(analysis_df, "don")


def test_tong_hop_without_dataframe(configured_analyzer, analysis_df):
    """Chưa nạp bảng sạch: PipelineError."""
    with pytest.raises(PipelineError, match="chưa được nạp dữ liệu"):
        configured_analyzer.tong_hop(analysis_df, "don")


def test_tong_hop_invalid_theo(loaded_analyzer, analysis_df):
    """Tham số theo không hợp lệ: PipelineError nêu các giá trị hợp lệ."""
    message = "Tham số theo 'abc' không hợp lệ, chỉ nhận: don, don_nganh"

    with pytest.raises(PipelineError, match=message):
        loaded_analyzer.tong_hop(analysis_df, "abc")


def test_tong_hop_don(loaded_analyzer, analysis_df, analysis_config):
    """theo="don": thống kê net_aov của các đơn, xuất đúng file thong_ke_don.csv."""
    table_dir = analysis_config["paths"]["table_dir"]

    result = loaded_analyzer.tong_hop(analysis_df, "don")

    assert list(result.index) == ["net_aov"]
    assert list(result.columns) == [
        "count", "mean", "std", "min", "25%", "50%", "75%", "max"
    ]
    assert result.loc["net_aov", "count"] == 4
    assert result.loc["net_aov", "mean"] == 52.5
    assert result.loc["net_aov", "max"] == 60.0
    assert (table_dir / "thong_ke_don.csv").is_file()
    assert not (table_dir / "thong_ke_don_nganh.csv").exists()
    pd.testing.assert_frame_equal(
        pd.read_csv(table_dir / "thong_ke_don.csv", index_col=0), result
    )


def test_tong_hop_don_nganh(loaded_analyzer, analysis_df, analysis_config):
    """theo="don_nganh": thống kê category_spend theo ngành, xuất đúng file thong_ke_don_nganh.csv."""
    table_dir = analysis_config["paths"]["table_dir"]

    result = loaded_analyzer.tong_hop(analysis_df, "don_nganh")

    assert list(result.index) == ["A", "B"]
    assert result["count"].to_dict() == {"A": 3, "B": 2}
    assert result["75%"].to_dict() == EXPECTED_THRESHOLDS
    assert (table_dir / "thong_ke_don_nganh.csv").is_file()
    assert not (table_dir / "thong_ke_don.csv").exists()
    pd.testing.assert_frame_equal(
        pd.read_csv(table_dir / "thong_ke_don_nganh.csv", index_col=0), result
    )


def test_tong_hop_has_threshold_column(analysis_config, analysis_df):
    """Bảng mô tả luôn có cột ứng với threshold_quantile, kể cả khi khác 0.25, 0.5, 0.75."""
    analysis_config["analysis"]["threshold_quantile"] = 0.9
    analyzer = AOVAnalyzer()
    analyzer.apply_config(analysis_config)
    analyzer.input_cleaned_dataframe(analysis_df)

    result = analyzer.tong_hop(analysis_df, "don")

    assert "90%" in result.columns


# ---------- tra_loi_cau_hoi ----------

def test_tra_loi_without_config(analysis_df):
    """Chưa apply_config: ConfigError."""
    with pytest.raises(ConfigError, match=NOT_CONFIGURED_MESSAGE):
        AOVAnalyzer().tra_loi_cau_hoi(analysis_df)


@pytest.mark.parametrize(
    "first_theo, expected_net_aov_calls, expected_spend_calls",
    [
        ("don", 0, 1),         # đã có bảng theo đơn, chỉ tính bảng còn thiếu
        ("don_nganh", 1, 0),   # đã có bảng theo (đơn, ngành), chỉ tính bảng còn thiếu
    ],
)
def test_tra_loi_with_one_cached_table(
    loaded_analyzer, analysis_df, monkeypatch,
    first_theo, expected_net_aov_calls, expected_spend_calls,
):
    """Đã cache một bảng: tạo bảng còn thiếu, không tính lại bảng đã có."""
    loaded_analyzer.tong_hop(analysis_df, first_theo)
    net_aov_calls = count_calls(monkeypatch, loaded_analyzer, "calculate_net_aov")
    spend_calls = count_calls(monkeypatch, loaded_analyzer, "calculate_category_spend")

    result = loaded_analyzer.tra_loi_cau_hoi(analysis_df)

    assert len(net_aov_calls) == expected_net_aov_calls
    assert len(spend_calls) == expected_spend_calls
    assert loaded_analyzer.order_table is not None
    assert loaded_analyzer.order_category_table is not None
    assert result == EXPECTED_THRESHOLDS


def test_tra_loi_with_no_cached_table(loaded_analyzer, analysis_df, monkeypatch):
    """Chưa cache bảng nào: tạo cả hai bảng, mỗi bảng đúng một lần."""
    net_aov_calls = count_calls(monkeypatch, loaded_analyzer, "calculate_net_aov")
    spend_calls = count_calls(monkeypatch, loaded_analyzer, "calculate_category_spend")
    assert loaded_analyzer.order_table is None
    assert loaded_analyzer.order_category_table is None

    result = loaded_analyzer.tra_loi_cau_hoi(analysis_df)

    assert len(net_aov_calls) == 1
    assert len(spend_calls) == 1
    assert loaded_analyzer.order_table is not None
    assert loaded_analyzer.order_category_table is not None
    assert result == EXPECTED_THRESHOLDS