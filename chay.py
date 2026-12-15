"""Điểm vào của chương trình."""
import argparse
import logging
import sys
from pathlib import Path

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
LOG_PATH: Path = Path(__file__).resolve().parent / "nhat_ky.log"

logger = logging.getLogger(__name__)


def thiet_lap_log() -> None:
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
    thiet_lap_log()
    logger.info("Bắt đầu chạy giai đoạn: %s", args.giai_doan)

    try:
        pipeline = build_pipeline(args.cau_hinh)
        cac_lenh = {
            "tat-ca": pipeline.run_pipeline,
            "nap": pipeline.run_load_phase,
            "lam-sach": pipeline.run_cleaning_phase,
            "phan-tich": pipeline.run_analyzing_phase,
            "bieu-do": pipeline.run_visualization_phase,
        }
        cac_lenh[args.giai_doan]()
    except PipelineError as error:
        logger.exception("Pipeline thất bại")
        print(f"[loi] {error}", file=sys.stderr)
        return 1
    except Exception as error:  # lỗi ngoài dự tính, vẫn phải ghi vào log
        logger.exception("Lỗi không lường trước")
        print(f"[loi] {type(error).__name__}: {error}", file=sys.stderr)
        return 1

    logger.info("Chạy thành công giai đoạn: %s", args.giai_doan)
    print(f"[xong] {args.giai_doan}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
