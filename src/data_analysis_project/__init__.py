from pathlib import Path
from typing import Any

import pandas as pd

from .config_loader import ConfigLoader
from .data_loader import DataLoader
from .data_preprocessor import DataPreprocessor
from .aov_analyzer import AOVAnalyzer
from .data_visualizer import DataVisualizer
from .data_pipeline import DataPipeline
from .exceptions import PipelineError, ConfigError, DataLoadError, DataValidationError

__all__ = [
    "ConfigLoader",
    "Configurable",
    "DataLoader",
    "DataPreprocessor",
    "AOVAnalyzer",
    "DataVisualizer",
    "DataPipeline",
    "PipelineError",
    "ConfigError",
    "DataLoadError",
    "DataValidationError",
    "nap_du_lieu",
    "lam_sach",
    "thong_ke_lam_sach",
    "tong_hop",
    "tra_loi_cau_hoi",
    "ve_bieu_do",
]

_thanh_phan: dict[str, Any] = {}  # bộ đối tượng dùng chung, dựng một lần ở lần gọi đầu tiên

def _lay_thanh_phan() -> dict[str, Any]:
    """Dựng và tự cấu hình bốn class nghiệp vụ ở lần gọi đầu và cache để các lần sau dùng lại."""
    if not _thanh_phan:
        cau_hinh = ConfigLoader.from_default()
        cau_hinh.load_config()
        cac_class = {
            "loader": DataLoader(),
            "preprocessor": DataPreprocessor(),
            "analyzer": AOVAnalyzer(),
            "visualizer": DataVisualizer(),
        }
        for thanh_phan in cac_class.values():
            thanh_phan.apply_config(cau_hinh.get_sections(thanh_phan.CONFIG_SECTIONS))
        _thanh_phan.update(cac_class)
    return _thanh_phan

def nap_du_lieu(duong_dan: str | Path | None = None) -> pd.DataFrame:
    return _lay_thanh_phan()["loader"].nap_du_lieu(duong_dan)

def lam_sach(df: pd.DataFrame) -> pd.DataFrame:
    return _lay_thanh_phan()["preprocessor"].lam_sach(df)

def thong_ke_lam_sach(truoc: pd.DataFrame, sau: pd.DataFrame) -> dict[str, int]:
    return _lay_thanh_phan()["preprocessor"].thong_ke_lam_sach(truoc, sau)

def tong_hop(df: pd.DataFrame, theo: str) -> pd.DataFrame:
    analyzer = _lay_thanh_phan()["analyzer"]
    analyzer.input_cleaned_dataframe(df)
    return analyzer.tong_hop(df, theo)

def tra_loi_cau_hoi(df: pd.DataFrame) -> dict[str, float]:
    analyzer = _lay_thanh_phan()["analyzer"]
    analyzer.input_cleaned_dataframe(df)
    return analyzer.tra_loi_cau_hoi(df)

def ve_bieu_do(df: pd.DataFrame, thu_muc_ra: str | Path | None = None) -> list[Path]:
    return _lay_thanh_phan()["visualizer"].ve_bieu_do(df, thu_muc_ra)