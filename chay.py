"""Điểm vào của chương trình."""
import argparse
import logging
import sys
import time
import json
import platform
from pathlib import Path

import pandas as pd

# thêm src/ vào đường tìm module để import được package
sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from data_analysis_project.aov_analyzer import AOVAnalyzer
from data_analysis_project.config_loader import DEFAULT_CONFIG_PATH, ConfigLoader
from data_analysis_project.data_loader import DataLoader
from data_analysis_project.data_pipeline import DataPipeline
from data_analysis_project.data_preprocessor import DataPreprocessor
from data_analysis_project.data_visualizer import DataVisualizer
from data_analysis_project.exceptions import PipelineError

# chay.py nằm ở gốc dự án: parent là thư mục dự án, parent.parent là thư mục cha
GOC_DU_AN: Path = Path(__file__).resolve().parent
TOM_TAT_PATH: Path = GOC_DU_AN / "ket_qua" / "tom_tat.json"
LOG_PATH: Path = GOC_DU_AN / "nhat_ky.log"

logger = logging.getLogger(__name__)


def setup_log() -> None:
    """Cấu hình logging cho toàn bộ chương trình, chỉ gọi một lần ở đầu main."""
    logging.basicConfig(
        filename=LOG_PATH,
        filemode="w",  # mỗi lần chạy ghi đè log cũ
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        encoding="utf-8",
    )
    # matplotlib hay ghi nhiều dòng INFO không cần thiết
    logging.getLogger("matplotlib").setLevel(logging.WARNING)

def build_parser() -> argparse.ArgumentParser:
    """Khai báo các tham số dòng lệnh."""
    parser = argparse.ArgumentParser(description="Phân tích Net AOV theo mùa vụ và ngành hàng.")
    parser.add_argument(
        "--giai-doan",
        required=True,
        choices=["tat-ca", "nap", "lam-sach", "phan-tich", "bieu-do"],
        help="giai đoạn cần chạy",
    )
    parser.add_argument(
        "--cau-hinh",
        default=DEFAULT_CONFIG_PATH,
        help="đường dẫn file cấu hình yaml (mặc định: cau_hinh.yaml của dự án)",
    )
    return parser

def _tuong_doi(duong_dan: Path) -> str:
    """Đổi đường dẫn tuyệt đối thành đường dẫn tương đối so với thư mục dự án, dùng dấu /."""
    return duong_dan.relative_to(GOC_DU_AN).as_posix()

def ghi_tom_tat(
    config_loader: ConfigLoader,
    loader: DataLoader,
    preprocessor: DataPreprocessor,
    analyzer: AOVAnalyzer,
    thoi_gian_chay: float,
) -> None:
    """Ghi ket_qua/tom_tat.json sau khi chạy xong toàn bộ pipeline."""
    paths = config_loader.get_section("paths")

    # thong_ke_lam_sach cần cả bảng trước và sau làm sạch để đối chiếu số dòng;
    # bảng sau đọc lại từ processed/ (chỉ cần một cột để đếm dòng cho nhẹ)
    bang_truoc = preprocessor.raw_dataframe
    bang_sau = pd.read_csv(paths["processed_dir"] / "df.csv", usecols=["order_id"])
    thong_ke = preprocessor.thong_ke_lam_sach(bang_truoc, bang_sau)

    tom_tat = {
        "nhom": "03",
        "thanh_vien": ["24280024", "24280019", "24280008", "24110143"],  # TODO: điền mã số sinh viên thật
        "cau_hoi": (
            "Tong gia tri don hang phan bo the nao theo mua vu va theo tung nganh hang, "
            "va dau la nguong toi uu de ap dung chien dich kich cau theo tung loai hang hoa?"
        ),
        "nguon_du_lieu": [
            {"ten": "don hang", "loai": "csv", "duong_dan": "data/raw/olist_orders_dataset.csv"},
            {"ten": "san pham trong don", "loai": "csv", "duong_dan": "data/raw/olist_order_items_dataset.csv"},
            {"ten": "san pham", "loai": "csv", "duong_dan": "data/raw/olist_products_dataset.csv"},
            {"ten": "dich ten nganh hang", "loai": "csv",
             "duong_dan": "data/external/product_category_name_translation.csv"},
        ],
        "so_dong_tho": loader.row_count,
        "so_dong_sach": len(bang_sau),
        "thong_ke_lam_sach": thong_ke,
        "ket_qua": {
            "nguong_kich_cau_theo_nganh": {
                nganh: round(float(nguong), 2) for nganh, nguong in analyzer.thresholds.items()
            },
        },
        "hinh": sorted(_tuong_doi(p) for p in paths["figure_dir"].glob("*.png")),
        "bang": sorted(_tuong_doi(p) for p in paths["table_dir"].glob("*.csv")),
        "phien_ban_python": platform.python_version(),
        "thoi_gian_chay_giay": round(thoi_gian_chay, 2),
    }

    TOM_TAT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(TOM_TAT_PATH, "w", encoding="utf-8") as file:
        json.dump(tom_tat, file, ensure_ascii=False, indent=2)
    logger.info("Đã ghi tóm tắt: %s", TOM_TAT_PATH)

def build_pipeline(duong_dan_config: str | Path) -> DataPipeline:
    """Khởi tạo các class nghiệp vụ và đưa vào DataPipeline."""
    return DataPipeline(
        config_loader=ConfigLoader(duong_dan_config),
        data_loader=DataLoader(),
        data_preprocessor=DataPreprocessor(),
        aov_analyzer=AOVAnalyzer(),
        data_visualizer=DataVisualizer(),
    )

def main(argv: list[str] | None = None) -> int:
    """Đọc lệnh, chạy giai đoạn được chọn và trả về mã thoát (0 là thành công)."""
    args = build_parser().parse_args(argv)
    setup_log()
    logger.info("Bắt đầu chạy giai đoạn: %s", args.giai_doan)
    bat_dau = time.perf_counter()

    try:
        # không cần build_pipeline nữa, tự dựng để giữ tham chiếu để gọi hàm tom_tat.json
        config_loader = ConfigLoader(args.cau_hinh)
        loader = DataLoader()
        preprocessor = DataPreprocessor()
        analyzer = AOVAnalyzer()
        visualizer = DataVisualizer()
        pipeline = DataPipeline(config_loader, loader, preprocessor, analyzer, visualizer)

        cac_lenh = {
            "tat-ca": pipeline.run_pipeline,
            "nap": pipeline.run_load_phase,
            "lam-sach": pipeline.run_cleaning_phase,
            "phan-tich": pipeline.run_analyzing_phase,
            "bieu-do": pipeline.run_visualization_phase,
        }
        cac_lenh[args.giai_doan]()

        # khi chạy lệnh --giai-doan tat-ca thì mới ghi tóm tắt
        if args.giai_doan == "tat-ca":
            ghi_tom_tat(config_loader, loader, preprocessor, analyzer,
                        time.perf_counter() - bat_dau)
            
    except PipelineError as error:
        logger.exception("Pipeline thất bại")
        print(f"[loi] {error}", file=sys.stderr)
        return 1
    except Exception as error:  # lỗi ngoài dự tính, vẫn phải ghi vào log
        logger.exception("Lỗi không lường trước")
        print(f"[loi] {type(error).__name__}: {error}", file=sys.stderr)
        return 1
    finally:
        logger.info(
            "Tổng thời gian chạy giai đoạn %s: %.2f giây",
            args.giai_doan,
            time.perf_counter() - bat_dau,
        )

    logger.info("Chạy thành công giai đoạn: %s", args.giai_doan)
    print(f"[xong] {args.giai_doan}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
