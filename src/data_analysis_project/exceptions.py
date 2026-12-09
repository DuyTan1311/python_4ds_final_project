class PipelineError(Exception):
    """Lỗi gốc của toàn bộ pipeline, mọi exception riêng của đồ án đều kế thừa từ đây."""


class ConfigError(PipelineError):
    """Lỗi ở khâu nạp cấu hình: file yaml thiếu, hỏng, thiếu section,
    hoặc class chưa được apply config trước khi dùng."""

class DataLoadError(PipelineError):
    """Lỗi ở khâu nạp data"""

class DataValidationError(PipelineError):
    """Lỗi ở khâu check valid data: thiếu cột, không merge được bảng"""