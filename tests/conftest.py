"""Fixture dùng chung cho các file test."""

from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

import pandas as pd
import pytest
import yaml


@pytest.fixture
def base_config() -> dict[str, Any]:
    """Cấu hình giả hợp lệ, mỗi test nhận một bản mới."""
    return {
        "paths": {"raw_dir": "data/raw", "figure_dir": "ket_qua/hinh"},
        "data_loader": {"encoding": "utf-8"},
        "preprocess": {"save_interim": True},
        "visualizer": {"dpi": 150},
    }


@pytest.fixture
def write_yaml(tmp_path: Path) -> Callable[[Any], Path]:
    """Trả về hàm ghi dict (hoặc chuỗi thô) ra file yaml tạm."""

    def _write(content: Any) -> Path:
        path = tmp_path / "cau_hinh.yaml"
        if not isinstance(content, str):
            content = yaml.safe_dump(content, allow_unicode=True)
        path.write_text(content, encoding="utf-8")
        return path

    return _write


# ---------- Dữ liệu giả cho DataLoader ----------

@pytest.fixture
def make_csv(tmp_path: Path) -> Callable[..., Path]:
    """Trả về hàm tạo file csv giả.

    content là dict {tên cột: danh sách giá trị}, chuỗi thô hoặc bytes.
    """

    def _make(name: str, content: Any, folder: Path | None = None) -> Path:
        folder = tmp_path if folder is None else folder
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / name

        if isinstance(content, bytes):
            path.write_bytes(content)
        elif isinstance(content, str):
            path.write_text(content, encoding="utf-8")
        else:
            pd.DataFrame(content).to_csv(path, index=False, encoding="utf-8")
        return path

    return _make


@pytest.fixture
def fake_tables() -> dict[str, dict[str, list[Any]]]:
    """Nội dung 3 bảng giả. Đơn 00003 cố ý không có sản phẩm nào."""
    return {
        "olist_orders_dataset.csv": {
            "order_id": ["00001", "00002", "00003"],
            "order_status": ["delivered", "delivered", "canceled"],
        },
        "olist_order_items_dataset.csv": {
            "order_id": ["00001", "00001", "00002"],
            "product_id": ["007", "008", "007"],
            "price": [10.5, 20.0, 10.5],
        },
        "olist_products_dataset.csv": {
            "product_id": ["007", "008"],
            "product_category_name": ["đồ chơi", "sách"],
        },
    }


@pytest.fixture
def raw_dir(tmp_path: Path, make_csv, fake_tables) -> Path:
    """Thư mục raw/ giả có đủ 3 file. Bảng ghép đúng sẽ có 3 dòng, 5 cột."""
    folder = tmp_path / "raw"
    for name, content in fake_tables.items():
        make_csv(name, content, folder)
    return folder


@pytest.fixture
def loader_config(raw_dir: Path) -> dict[str, dict[str, Any]]:
    """Cấu hình đầy đủ cho DataLoader, giống kết quả của get_sections."""
    return {
        "data_loader": {"encoding": "utf-8"},
        "paths": {"raw_dir": raw_dir},
    }


@pytest.fixture
def configured_loader(loader_config):
    """DataLoader đã apply_config sẵn."""
    # import bên trong để lỗi ở data_loader.py không làm hỏng test khác
    from data_analysis_project.data_loader import DataLoader

    loader = DataLoader()
    loader.apply_config(loader_config)
    return loader

# ---------- Dữ liệu giả cho DataPreprocessor ----------

DATE_COLUMNS = [
    "order_purchase_timestamp",
    "order_approved_at",
    "order_delivered_carrier_date",
    "order_delivered_customer_date",
    "order_estimated_delivery_date",
    "shipping_limit_date",
]


@pytest.fixture
def make_raw_df() -> Callable[[list[dict[str, Any]]], pd.DataFrame]:
    """Trả về hàm tạo bảng giả giống kết quả của DataLoader (cột ngày còn là chuỗi).

    Mỗi phần tử của rows là một dict ghi đè lên dòng hợp lệ mặc định,
    chỉ cần ghi những cột muốn khác. Không ghi order_id thì tự đánh số.
    Muốn ô NaN thì ghi None.
    """
    base_row: dict[str, Any] = {
        "order_status": "delivered",
        "order_purchase_timestamp": "2017-11-10 10:00:00",
        "order_approved_at": "2017-11-10 11:00:00",
        "order_delivered_carrier_date": "2017-11-11 09:00:00",
        "order_delivered_customer_date": "2017-11-15 09:00:00",
        "order_estimated_delivery_date": "2017-11-25 00:00:00",
        "shipping_limit_date": "2017-11-12 00:00:00",
        "product_id": "p001",
        "seller_id": "s001",
        "price": 50.0,
        "freight_value": 10.0,
        "product_category_name": "cama_mesa_banho",
        "product_weight_g": 500,
    }

    def _make(rows: list[dict[str, Any]]) -> pd.DataFrame:
        full_rows = []
        for index, overrides in enumerate(rows):
            row = {**base_row, "order_id": f"o{index:05d}", **overrides}
            full_rows.append(row)
        return pd.DataFrame(full_rows)

    return _make


@pytest.fixture
def make_bulk_rows() -> Callable[..., list[dict[str, Any]]]:
    """Trả về hàm sinh n dòng hợp lệ trong cùng một tháng và một ngành.

    Dùng để vượt ngưỡng số đơn (200 đơn/tháng, 30 đơn/ngành).
    Giá thay đổi từ 40 đến 60, order_id không bao giờ trùng giữa các lần gọi.
    """

    def _make(
        n: int,
        *,
        month: str = "2017-11",
        category: str | None = "cama_mesa_banho",
        **overrides: Any,
    ) -> list[dict[str, Any]]:
        rows = []
        for i in range(n):
            rows.append(
                {
                    "order_id": f"{month}-{category}-{i:04d}",
                    "order_purchase_timestamp": f"{month}-10 10:00:00",
                    "order_approved_at": f"{month}-10 11:00:00",
                    "order_delivered_carrier_date": f"{month}-11 09:00:00",
                    "order_delivered_customer_date": f"{month}-15 09:00:00",
                    "order_estimated_delivery_date": f"{month}-25 00:00:00",
                    "shipping_limit_date": f"{month}-12 00:00:00",
                    "product_category_name": category,
                    "price": 40.0 + (i % 21),
                    **overrides,
                }
            )
        return rows

    return _make


@pytest.fixture
def to_datetime_df() -> Callable[[pd.DataFrame], pd.DataFrame]:
    """Trả về hàm đổi 6 cột ngày sang datetime, cho test các bước chạy sau _convert_datetime."""

    def _convert(df: pd.DataFrame) -> pd.DataFrame:
        df = df.copy()
        for col in DATE_COLUMNS:
            df[col] = pd.to_datetime(df[col], errors="coerce")
        return df

    return _convert


@pytest.fixture
def translation_dir(tmp_path: Path) -> Path:
    """Thư mục external/ giả chứa bảng dịch danh mục (bồ đào nha -> anh)."""
    folder = tmp_path / "external"
    folder.mkdir()
    content = (
        "product_category_name,product_category_name_english\n"
        "cama_mesa_banho,bed_bath_table\n"
        "esporte_lazer,sports_leisure\n"
        "pc_gamer,pc_gamer\n"
    )
    (folder / "product_category_name_translation.csv").write_text(
        content, encoding="utf-8"
    )
    return folder


@pytest.fixture
def preprocess_config(tmp_path: Path, translation_dir: Path) -> dict[str, dict[str, Any]]:
    """Cấu hình đầy đủ cho DataPreprocessor, giống kết quả của get_sections."""
    return {
        "preprocess": {"save_interim": True},
        "paths": {
            "external_dir": translation_dir,
            "interim_dir": tmp_path / "interim",
            "processed_dir": tmp_path / "processed",
        },
    }


@pytest.fixture
def configured_preprocessor(preprocess_config):
    """DataPreprocessor đã apply_config sẵn."""
    from data_analysis_project.data_preprocessor import DataPreprocessor

    preprocessor = DataPreprocessor()
    preprocessor.apply_config(preprocess_config)
    return preprocessor


@pytest.fixture
def full_raw_df(make_raw_df, make_bulk_rows) -> pd.DataFrame:
    """Bảng giả đủ lớn để chạy cả lam_sach, chứa đủ mọi loại dòng lỗi.

    Kết quả mong đợi của lam_sach nằm ở fixture full_expected bên dưới.
    """
    rows: list[dict[str, Any]] = []

    # Hai tháng ổn định, mỗi tháng 210 đơn
    rows += make_bulk_rows(210, month="2017-11", category="cama_mesa_banho")
    rows += make_bulk_rows(210, month="2017-12", category="esporte_lazer")

    # Tháng có quá ít đơn (20 < 200): bị bỏ cả tháng
    rows += make_bulk_rows(20, month="2017-10", category="cama_mesa_banho")

    # Ngành ít đơn (10 < 30): gộp vào other_categories
    rows += make_bulk_rows(10, month="2017-11", category="pc_gamer")

    # Ngành bị khuyết (NaN): thành unknown rồi gộp vào other_categories
    rows += make_bulk_rows(5, month="2017-12", category=None)

    # Đơn không phải delivered, chưa có ngày khách nhận: bị bỏ
    rows += make_bulk_rows(
        3,
        month="2017-11",
        category="cama_mesa_banho",
        order_status="canceled",
        order_delivered_customer_date=None,
    )

    # Đơn delivered nhưng khuyết ngày khách nhận: được giữ lại
    rows += make_bulk_rows(
        1,
        month="2017-12",
        category="esporte_lazer",
        order_delivered_customer_date=None,
    )

    # Giao cho vận chuyển trước khi duyệt đơn: bị bỏ
    rows += make_bulk_rows(
        2,
        month="2017-11",
        category="cama_mesa_banho",
        order_delivered_carrier_date="2017-11-09 09:00:00",
    )

    # Khách nhận trước khi giao cho vận chuyển: bị bỏ
    rows += make_bulk_rows(
        2,
        month="2017-11",
        category="cama_mesa_banho",
        order_delivered_customer_date="2017-11-10 12:00:00",
    )

    # Giá outlier: bị bỏ
    rows += make_bulk_rows(
        1, month="2017-11", category="cama_mesa_banho", price=5000.0
    )

    return make_raw_df(rows)


@pytest.fixture
def full_expected() -> dict[str, Any]:
    """Kết quả mong đợi khi chạy lam_sach trên full_raw_df."""
    return {
        "rows": 436,
        "categories": {"bed_bath_table", "sports_leisure", "other_categories"},
        "months": {"2017-11", "2017-12"},
        "dropped_columns": {"seller_id", "freight_value", "product_weight_g"},
    }

# ---------- Dữ liệu giả cho AOVAnalyzer ----------

@pytest.fixture
def analysis_config(tmp_path: Path) -> dict[str, dict[str, Any]]:
    """Cấu hình đầy đủ cho AOVAnalyzer, giống kết quả của get_sections."""
    return {
        "analysis": {
            "threshold_quantile": 0.75,
            "col_order_id": "order_id",
            "col_category": "product_category_name",
            "col_time": "order_purchase_timestamp",
            "col_price": "price",
            "col_net_aov": "net_aov",
            "col_spend": "category_spend",
        },
        "paths": {"table_dir": tmp_path / "bang"},
    }


@pytest.fixture
def analysis_df() -> pd.DataFrame:
    """Bảng sạch giả: 6 dòng, 4 đơn, 2 ngành, số nhỏ để tính nhẩm được.

    Net AOV theo đơn:        o1=60, o2=40, o3=50, o4=60
    Category spend:          (o1,A)=30, (o1,B)=30, (o2,A)=40, (o3,B)=50, (o4,A)=60
    Ngưỡng 0.75 theo ngành:  A=50.0, B=45.0
    """
    return pd.DataFrame(
        {
            "order_id": ["o1", "o1", "o1", "o2", "o3", "o4"],
            "product_category_name": ["A", "A", "B", "A", "B", "A"],
            "order_purchase_timestamp": pd.to_datetime(
                ["2017-11-01", "2017-11-01", "2017-11-01",
                 "2017-11-02", "2017-12-01", "2017-12-02"]
            ),
            "price": [10.0, 20.0, 30.0, 40.0, 50.0, 60.0],
        }
    )


@pytest.fixture
def configured_analyzer(analysis_config):
    """AOVAnalyzer đã apply_config, chưa nạp bảng sạch."""
    from data_analysis_project.aov_analyzer import AOVAnalyzer

    analyzer = AOVAnalyzer()
    analyzer.apply_config(analysis_config)
    return analyzer


@pytest.fixture
def loaded_analyzer(configured_analyzer, analysis_df):
    """AOVAnalyzer đã apply_config và đã nạp bảng sạch, chưa có bảng cache nào."""
    configured_analyzer.input_cleaned_dataframe(analysis_df)
    return configured_analyzer

# ---------- Dữ liệu giả cho DataVisualizer ----------

@pytest.fixture
def visualizer_config(tmp_path: Path) -> dict[str, dict[str, Any]]:
    """Cấu hình riêng cho visualizer, ảnh được lưu vào thư mục tạm.

    Chọn 4 ngành trong 5 ngành để kiểm tra lọc top và ẩn ô subplot thừa.
    Kích thước, dpi và số bin nhỏ giúp các test vẽ và lưu ảnh chạy nhanh.
    """
    return {
        "visualizer": {
            "file_format": "png",
            "figure_size": [8, 5],
            "dpi": 72,
            "palette": ["#0072B2", "#E69F00", "#009E73"],
            "top_n_categories": 4,
            "hist_bins": 5,
        },
        "analysis": {
            "threshold_quantile": 0.75,
            "col_order_id": "order_id",
            "col_category": "product_category_name",
            "col_time": "order_purchase_timestamp",
            "col_price": "price",
            "col_net_aov": "net_aov",
            "col_spend": "category_spend",
        },
        "paths": {"figure_dir": tmp_path / "ket_qua" / "hinh"},
    }


@pytest.fixture
def close_figures() -> Iterator[None]:
    """Đóng figure do test tạo, kể cả khi test lỗi; giữ các figure có từ trước.

    configured_visualizer tự dùng fixture này. Test tự khởi tạo visualizer
    hoặc Figure có thể yêu cầu close_figures trực tiếp.
    """
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    existing_figures = set(plt.get_fignums())
    try:
        yield
    finally:
        for number in set(plt.get_fignums()) - existing_figures:
            plt.close(number)


@pytest.fixture
def configured_visualizer(visualizer_config, close_figures):
    """DataVisualizer đã nạp cấu hình; dọn figure sau khi test kết thúc."""
    from data_analysis_project.data_visualizer import DataVisualizer

    visualizer = DataVisualizer()
    visualizer.apply_config(visualizer_config)
    return visualizer


@pytest.fixture
def order_table() -> pd.DataFrame:
    """Bảng gom theo đơn: 12 đơn, 4 tháng chưa sắp xếp, qua hai năm.

    Tổng theo tháng: 2017-11 = 60, 2017-12 = 150,
    2018-01 = 240, 2018-11 = 330.
    Ba đơn 2017-11 cùng thứ Hai, giờ 10: count = 3, median = 20.
    Các giá trị đều dương, mỗi tháng có 3 giá trị khác nhau để vẽ violin.
    """
    return pd.DataFrame({
        "order_id": [f"o{index:03d}" for index in range(12)],
        "order_purchase_timestamp": pd.to_datetime([
            "2018-01-03 15:00:00",
            "2017-11-06 10:00:00",
            "2018-11-04 23:00:00",
            "2017-12-01 08:00:00",
            "2017-11-06 10:15:00",
            "2018-01-04 16:00:00",
            "2017-12-02 09:00:00",
            "2018-11-05 00:00:00",
            "2017-11-13 10:30:00",
            "2017-12-03 11:00:00",
            "2018-01-05 17:00:00",
            "2018-11-06 12:00:00",
        ]),
        "net_aov": [70.0, 10.0, 100.0, 40.0, 20.0, 80.0,
                    50.0, 110.0, 30.0, 60.0, 90.0, 120.0],
    })


@pytest.fixture
def order_category_table() -> pd.DataFrame:
    """Bảng gom theo (đơn, ngành), mỗi cặp chỉ xuất hiện một lần.

    Số đơn giảm dần: books (5), toys (4), beauty (3), sports (2), electronics (1).
    Tổng chi giảm dần: sports (400), electronics (300), beauty (180), toys (100), books (50).
    Ba ngành đại diện theo số đơn: books, beauty, electronics.
    Thứ tự dòng cố ý khác thứ tự xếp hạng để phát hiện việc chọn sai ngành.
    """
    rows = []
    category_values = {
        "toys": [10.0, 20.0, 30.0, 40.0],
        "electronics": [300.0],
        "books": [6.0, 8.0, 10.0, 12.0, 14.0],
        "sports": [150.0, 250.0],
        "beauty": [40.0, 60.0, 80.0],
    }
    for category, values in category_values.items():
        for index, spend in enumerate(values):
            rows.append({
                "order_id": f"o{index:03d}",
                "product_category_name": category,
                "category_spend": spend,
            })
    return pd.DataFrame(rows)