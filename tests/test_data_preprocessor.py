"""Test cho DataPreprocessor. Mọi dữ liệu đều là dữ liệu giả."""

import re

import pandas as pd
import pytest

from data_analysis_project.data_preprocessor import DataPreprocessor
from data_analysis_project.exceptions import ConfigError

# Ngưỡng lọc, phải khớp với số trong data_preprocessor.py
MONTH_MIN_ORDERS = 200      # tháng có ít hơn số đơn này bị bỏ
CATEGORY_MIN_ORDERS = 30    # ngành có ít hơn số đơn này bị gộp vào other_categories

DATE_COLUMNS = [
    "order_purchase_timestamp",
    "order_approved_at",
    "order_delivered_carrier_date",
    "order_delivered_customer_date",
    "order_estimated_delivery_date",
    "shipping_limit_date",
]

NOT_CONFIGURED_MESSAGE = "DataPreprocessor chua nap cau hinh"


# ---------- Cấu hình ----------

def test_apply_config_normally(preprocess_config):
    """Cấu hình đủ: is_configured là True, đường dẫn và cờ được nạp đúng."""
    preprocessor = DataPreprocessor()

    preprocessor.apply_config(preprocess_config)

    assert preprocessor.is_configured
    assert preprocessor._save_interim is True
    assert preprocessor._paths == {
        key: preprocess_config["paths"][key]
        for key in ("external_dir", "interim_dir", "processed_dir")
    }


@pytest.mark.parametrize("method", ["_export_interim", "_export_processed"])
def test_export_without_config(make_raw_df, method):
    """Chưa apply_config: hàm xuất file raise ConfigError."""
    preprocessor = DataPreprocessor()

    assert not preprocessor.is_configured
    with pytest.raises(ConfigError, match=re.escape(NOT_CONFIGURED_MESSAGE)):
        getattr(preprocessor, method)(make_raw_df([{}]), "a.csv")


@pytest.mark.parametrize("empty", [None, "", [], {}, False])
def test_empty_save_interim_uses_default(preprocess_config, empty):
    """save_interim rỗng: dùng _default_save_interim (False), không ghi file interim."""
    preprocess_config["preprocess"]["save_interim"] = empty
    preprocessor = DataPreprocessor()
    preprocessor.apply_config(preprocess_config)

    preprocessor._export_interim(pd.DataFrame({"a": [1]}), "01_test.csv")

    assert not (preprocess_config["paths"]["interim_dir"] / "01_test.csv").exists()


# ---------- Từng bước làm sạch ----------

def test_convert_datetime(configured_preprocessor, make_raw_df):
    """Cột ngày giờ thành datetime, chuỗi không phải ngày thành NaT."""
    df = make_raw_df([{}, {"order_approved_at": "khong phai ngay"}])

    result = configured_preprocessor._convert_datetime(df)

    for col in DATE_COLUMNS:
        assert pd.api.types.is_datetime64_any_dtype(result[col]), col
    assert result["order_approved_at"].isna().tolist() == [False, True]


def test_handle_missing_values(configured_preprocessor, make_raw_df):
    """Ngành NaN thành unknown; dòng khuyết ngày nhận hàng chỉ giữ nếu là delivered."""
    df = make_raw_df([
        {"order_id": "a", "product_category_name": None},
        {"order_id": "b", "order_delivered_customer_date": None},
        {
            "order_id": "c",
            "order_status": "canceled",
            "order_delivered_customer_date": None,
        },
        {"order_id": "d", "order_status": "canceled"},
    ])

    result = configured_preprocessor._handle_missing_values(df)

    assert list(result["order_id"]) == ["a", "b", "d"]
    assert result.loc[result["order_id"] == "a", "product_category_name"].iloc[0] == "unknown"


def test_filter_order_status(configured_preprocessor, make_raw_df):
    """Chỉ giữ các đơn delivered."""
    df = make_raw_df([
        {"order_id": "a", "order_status": "delivered"},
        {"order_id": "b", "order_status": "canceled"},
        {"order_id": "c", "order_status": "shipped"},
    ])

    result = configured_preprocessor._filter_order_status(df)

    assert list(result["order_id"]) == ["a"]


def test_normalize_categories(configured_preprocessor, make_raw_df):
    """Ngành có trong bảng dịch thành tiếng Anh, ngành không có giữ nguyên."""
    df = make_raw_df([
        {"product_category_name": "cama_mesa_banho"},
        {"product_category_name": "esporte_lazer"},
        {"product_category_name": "khong_co_trong_bang"},
    ])

    result = configured_preprocessor._normalize_categories(df)

    assert list(result["product_category_name"]) == [
        "bed_bath_table",
        "sports_leisure",
        "khong_co_trong_bang",
    ]


def test_fix_time_logic(configured_preprocessor, make_raw_df, to_datetime_df):
    """Bỏ dòng giao vận chuyển trước khi duyệt, và khách nhận trước khi giao vận chuyển."""
    df = to_datetime_df(make_raw_df([
        {"order_id": "ok"},
        {"order_id": "carrier_before_approved",
         "order_delivered_carrier_date": "2017-11-09 09:00:00"},
        {"order_id": "customer_before_carrier",
         "order_delivered_customer_date": "2017-11-10 12:00:00"},
        # bằng nhau thì không coi là sai
        {"order_id": "equal",
         "order_delivered_carrier_date": "2017-11-10 11:00:00"},
        # thiếu ngày nhận hàng thì không so sánh được, giữ lại
        {"order_id": "no_customer_date", "order_delivered_customer_date": None},
    ]))

    result = configured_preprocessor._fix_time_logic(df)

    assert list(result["order_id"]) == ["ok", "equal", "no_customer_date"]


def test_drop_columns(configured_preprocessor, make_raw_df):
    """Bỏ các cột không cần thiết, giữ lại các cột còn lại."""
    df = make_raw_df([{}])
    dropped = {
        "seller_id", "freight_value", "product_weight_g", "order_approved_at",
        "order_delivered_carrier_date", "order_delivered_customer_date",
        "order_estimated_delivery_date", "shipping_limit_date",
    }
    kept = {
        "order_id", "order_status", "order_purchase_timestamp",
        "product_id", "price", "product_category_name",
    }

    result = configured_preprocessor._drop_columns(df)

    assert not dropped & set(result.columns)
    assert kept <= set(result.columns)


def test_drop_columns_ignores_missing_columns(configured_preprocessor):
    """Bảng không có cột cần bỏ thì không lỗi."""
    df = pd.DataFrame({"order_id": ["a"], "price": [1.0]})

    result = configured_preprocessor._drop_columns(df)

    assert list(result.columns) == ["order_id", "price"]


def test_remove_price_outliers(configured_preprocessor, make_bulk_rows, make_raw_df):
    """Bỏ dòng có giá quá lớn, giữ các dòng bình thường."""
    rows = make_bulk_rows(20) + [{"order_id": "outlier", "price": 5000.0}]
    df = make_raw_df(rows)

    result = configured_preprocessor._remove_price_outliers(df)

    assert len(result) == 20
    assert "outlier" not in set(result["order_id"])


def test_remove_price_outliers_per_category(
    configured_preprocessor, make_bulk_rows, make_raw_df
):
    """Outlier tính riêng từng ngành: giá 200 là outlier của ngành giá ~50,
    còn ngành giá ~500 không bị coi là outlier của ngành kia."""
    cheap = make_bulk_rows(20, category="cama_mesa_banho")
    expensive = [
        {**row, "price": 500.0 + index}
        for index, row in enumerate(make_bulk_rows(20, category="esporte_lazer"))
    ]
    df = make_raw_df(cheap + expensive + [{"order_id": "outlier", "price": 200.0}])

    result = configured_preprocessor._remove_price_outliers(df)

    assert "outlier" not in set(result["order_id"])
    assert len(result) == 40


def test_filter_months(configured_preprocessor, make_bulk_rows, make_raw_df, to_datetime_df):
    """Tháng đủ số đơn được giữ, tháng thiếu một đơn bị bỏ."""
    rows = (
        make_bulk_rows(MONTH_MIN_ORDERS, month="2017-11")
        + make_bulk_rows(MONTH_MIN_ORDERS - 1, month="2017-10")
    )
    df = to_datetime_df(make_raw_df(rows))

    result = configured_preprocessor._filter_months(df)

    assert set(result["order_purchase_timestamp"].dt.strftime("%Y-%m")) == {"2017-11"}
    assert len(result) == MONTH_MIN_ORDERS


def test_filter_months_counts_unique_orders(
    configured_preprocessor, make_bulk_rows, make_raw_df, to_datetime_df
):
    """Đếm theo đơn, không đếm theo dòng: một đơn nhiều sản phẩm vẫn là một đơn."""
    rows = make_bulk_rows(MONTH_MIN_ORDERS - 1, month="2017-11")
    rows.append(dict(rows[0], product_id="p002"))    # đơn đầu có thêm dòng thứ hai
    df = to_datetime_df(make_raw_df(rows))
    assert len(df) == MONTH_MIN_ORDERS               # đủ dòng nhưng thiếu một đơn

    result = configured_preprocessor._filter_months(df)

    assert result.empty


def test_filter_categories(configured_preprocessor, make_bulk_rows, make_raw_df):
    """Ngành ít đơn và ngành unknown được gộp vào other_categories."""
    rows = (
        make_bulk_rows(CATEGORY_MIN_ORDERS, category="cama_mesa_banho")
        + make_bulk_rows(CATEGORY_MIN_ORDERS - 1, category="esporte_lazer")
        + make_bulk_rows(CATEGORY_MIN_ORDERS + 5, category="unknown")
    )
    df = make_raw_df(rows)

    result = configured_preprocessor._filter_categories(df)

    counts = result["product_category_name"].value_counts().to_dict()
    assert counts == {
        "cama_mesa_banho": CATEGORY_MIN_ORDERS,
        "other_categories": (CATEGORY_MIN_ORDERS - 1) + (CATEGORY_MIN_ORDERS + 5),
    }


# ---------- Xuất file ----------

def test_export_interim(configured_preprocessor, preprocess_config):
    """Bảng được ghi vào đúng thư mục interim (tự tạo nếu chưa có), nội dung nguyên vẹn."""
    interim_dir = preprocess_config["paths"]["interim_dir"]
    processed_dir = preprocess_config["paths"]["processed_dir"]
    df = pd.DataFrame({"a": [1, 2], "b": ["x", "y"]})
    assert not interim_dir.exists()

    configured_preprocessor._export_interim(df, "01_test.csv")

    path = interim_dir / "01_test.csv"
    assert path.is_file()
    pd.testing.assert_frame_equal(pd.read_csv(path), df)
    assert not (processed_dir / "01_test.csv").exists()


def test_export_processed(configured_preprocessor, preprocess_config):
    """Bảng được ghi vào đúng thư mục processed (tự tạo nếu chưa có), nội dung nguyên vẹn."""
    interim_dir = preprocess_config["paths"]["interim_dir"]
    processed_dir = preprocess_config["paths"]["processed_dir"]
    df = pd.DataFrame({"a": [1, 2], "b": ["x", "y"]})
    assert not processed_dir.exists()

    configured_preprocessor._export_processed(df, "ket_qua.csv")

    path = processed_dir / "ket_qua.csv"
    assert path.is_file()
    pd.testing.assert_frame_equal(pd.read_csv(path), df)
    assert not (interim_dir / "ket_qua.csv").exists()


# ---------- Toàn tuyến ----------

def test_lam_sach(configured_preprocessor, preprocess_config, full_raw_df, full_expected):
    """Bảng cuối sạch hết lỗi, 9 bảng trung gian trong interim, 1 bảng trong processed."""
    original = full_raw_df.copy()

    result = configured_preprocessor.lam_sach(full_raw_df)

    # bảng cuối đã sạch
    assert len(result) == full_expected["rows"]
    assert set(result["order_status"]) == {"delivered"}
    assert set(result["product_category_name"]) == full_expected["categories"]
    months = set(result["order_purchase_timestamp"].dt.strftime("%Y-%m"))
    assert months == full_expected["months"]
    assert result["price"].max() < 5000
    assert not full_expected["dropped_columns"] & set(result.columns)

    # không sửa bảng đầu vào
    pd.testing.assert_frame_equal(full_raw_df, original)

    # file xuất ra
    interim_files = list(preprocess_config["paths"]["interim_dir"].glob("*.csv"))
    processed_files = list(preprocess_config["paths"]["processed_dir"].glob("*.csv"))
    assert len(configured_preprocessor.step_log) == 10
    assert len(interim_files) == 10
    assert len(processed_files) == 1
    assert len(pd.read_csv(processed_files[0])) == len(result)