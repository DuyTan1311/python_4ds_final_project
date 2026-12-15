import logging
from pathlib import Path

import pandas as pd

from .aov_analyzer import AOVAnalyzer
from .config_loader import ConfigLoader, Configurable
from .data_loader import DataLoader
from .data_preprocessor import DataPreprocessor
from .data_visualizer import DataVisualizer

logger = logging.getLogger(__name__)

class DataPipeline:
    """Điều phối năm class ConfigLoader, DataLoader, DataPreprocessor, AOVAnalyzer, DataVisualizer:
    nạp cấu hình, rồi chạy lần lượt các giai đoạn nạp dữ liệu, làm sạch, phân tích và trực quan hóa."""

    _config_loader: ConfigLoader
    _data_loader: DataLoader
    _data_preprocessor: DataPreprocessor
    _aov_analyzer: AOVAnalyzer
    _data_visualizer: DataVisualizer
    _configurables: list[Configurable]  # bốn class con cần nạp cấu hình, dùng để lặp trong _load_and_apply_config

    def __init__(
        self,
        config_loader: ConfigLoader,
        data_loader: DataLoader,
        data_preprocessor: DataPreprocessor,
        aov_analyzer: AOVAnalyzer,
        data_visualizer: DataVisualizer,
    ) -> None:
        """Nhận năm component đã khởi tạo (chưa nạp cấu hình) từ chay.py, gán vào các thuộc tính
        và gom bốn class kế thừa Configurable vào _configurables."""
        self._config_loader = config_loader
        self._data_loader = data_loader
        self._data_preprocessor = data_preprocessor
        self._aov_analyzer = aov_analyzer
        self._data_visualizer = data_visualizer

        self._configurables = [
            self._data_loader,
            self._data_preprocessor,
            self._aov_analyzer,
            self._data_visualizer,
        ]

    def _load_and_apply_config(self) -> None:
        """Gọi ConfigLoader.load_config, sau đó lặp qua _configurables:
        với mỗi class lấy các section nó cần bằng get_sections(CONFIG_SECTIONS) rồi gọi apply_config."""
        self._config_loader.load_config()

        for component in self._configurables:
            config = self._config_loader.get_sections(component.CONFIG_SECTIONS)
            component.apply_config(config)

        logger.info("Đã áp dụng cấu hình: %r", self)

    def run_load_phase(self) -> pd.DataFrame:
        """Giai đoạn nạp dữ liệu: gọi _load_and_apply_config, rồi gọi DataLoader.nap_du_lieu
        (không truyền đường dẫn, dùng raw_dir trong cấu hình) và trả về dataframe đã nạp."""
        self._load_and_apply_config()
        df_raw = self._data_loader.nap_du_lieu()
        logger.info("Xong giai đoạn: nap")
        return df_raw

    def run_cleaning_phase(self) -> pd.DataFrame:
        """Giai đoạn làm sạch: gọi run_load_phase, đưa dataframe nhận được vào DataPreprocessor.lam_sach
        và trả về dataframe sạch."""
        df_raw = self.run_load_phase()
        df_clean = self._data_preprocessor.lam_sach(df_raw)
        logger.info("Xong giai đoạn: lam-sach")
        return df_clean

    def run_analyzing_phase(self) -> dict[str, float]:
        """Giai đoạn phân tích: gọi run_cleaning_phase, nạp dataframe sạch vào AOVAnalyzer,
        xuất hai bảng thống kê mô tả rồi trả về dict ngưỡng kích cầu theo ngành."""
        df_clean = self.run_cleaning_phase()
        self._aov_analyzer.input_cleaned_dataframe(df_clean)
        self._aov_analyzer.tong_hop(df_clean, "don")
        self._aov_analyzer.tong_hop(df_clean, "don_nganh")
        nguong = self._aov_analyzer.tra_loi_cau_hoi(df_clean)
        logger.info("Xong giai đoạn: phan-tich")
        return nguong

    def run_visualization_phase(self) -> None:
        """Giai đoạn trực quan hóa: gọi run_analyzing_phase, lấy order_table và order_category_table
        từ AOVAnalyzer rồi gọi DataVisualizer.ve_bieu_do hai lần, mỗi lần một bảng.
        Biểu đồ được lưu vào thư mục figure_dir trong cấu hình."""
        self.run_analyzing_phase()
        self._data_visualizer.ve_bieu_do(self._aov_analyzer.order_table)
        self._data_visualizer.ve_bieu_do(self._aov_analyzer.order_category_table)
        logger.info("Xong giai đoạn: bieu-do")

    def run_pipeline(self) -> None:
        """Chạy toàn bộ pipeline, viết tường minh từng bước (không gọi lại các hàm run_*_phase) để dễ đọc luồng."""
        # 1. _load_and_apply_config()
        # 2. df_raw = DataLoader.nap_du_lieu()
        # 3. df_clean = DataPreprocessor.lam_sach(df_raw)
        # 4. AOVAnalyzer.input_cleaned_dataframe(df_clean)
        # 5. AOVAnalyzer.tong_hop(df_clean, "don"); AOVAnalyzer.tong_hop(df_clean, "don_nganh")
        # 6. AOVAnalyzer.tra_loi_cau_hoi(df_clean)
        # 7. ve_bieu_do(AOVAnalyzer.order_table)
        # 8. ve_bieu_do(AOVAnalyzer.order_category_table)
        self._load_and_apply_config()
        df_raw = self._data_loader.nap_du_lieu()
        logger.info("Xong giai đoạn: nap")
        df_clean = self._data_preprocessor.lam_sach(df_raw)
        logger.info("Xong giai đoạn: lam-sach")

        self._aov_analyzer.input_cleaned_dataframe(df_clean)
        self._aov_analyzer.tong_hop(df_clean, "don")
        self._aov_analyzer.tong_hop(df_clean, "don_nganh")
        self._aov_analyzer.tra_loi_cau_hoi(df_clean)
        logger.info("Xong giai đoạn: phan-tich")

        self._data_visualizer.ve_bieu_do(self._aov_analyzer.order_table)
        self._data_visualizer.ve_bieu_do(self._aov_analyzer.order_category_table)
        logger.info("Xong giai đoạn: bieu-do")
        logger.info("Xong toàn bộ pipeline")

    def __repr__(self) -> str:
        """Trả về chuỗi mô tả pipeline: đã nạp cấu hình hay chưa và các class con đã được apply cấu hình chưa."""
        return (
            f"DataPipeline(ConfigLoader da nap cau hinh={self._config_loader.is_loaded}, "
            f"DataLoader da ap dung cau hinh={self._data_loader.is_configured}, "
            f"DataPreprocessor da ap dung cau hinh={self._data_preprocessor.is_configured}, "
            f"AOVAnalyzer da ap dung cau hinh={self._aov_analyzer.is_configured}, "
            f"DataVisualizer da ap dung cau hinh={self._data_visualizer.is_configured})"
        )
