"""Điểm vào của chương trình."""

import logging
import sys
from pathlib import Path

# chay.py nằm ở gốc dự án: parent là thư mục dự án, parent.parent là thư mục cha
LOG_PATH: Path = Path(__file__).resolve().parent.parent / "nhat_ky.log"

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


def main() -> int:
    """Thiết lập log và trả về mã thoát (0 là thành công)."""
    thiet_lap_log()
    logger.info("Bắt đầu chương trình")

    # TODO: đọc lệnh bằng argparse, lắp ráp các class và gọi DataPipeline

    logger.info("Kết thúc chương trình")
    return 0


if __name__ == "__main__":
    sys.exit(main())
