from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any

# Thư viện tự thêm dùng để đọc file yaml
import yaml

# Phần này là đường dẫn đến file cấu hình và file thư mục gốc của dự án, không cần đụng vào
PROJECT_ROOT: Path = Path(__file__).resolve().parent.parent.parent
DEFAULT_CONFIG_PATH: Path = PROJECT_ROOT / "cau_hinh.yaml"
PATHS_SECTION: str = "paths"


class ConfigLoader:
    """Class phụ trách việc nạp config từ file yaml"""

    _config_path: Path
    _config: dict[str, Any] | None

    def __init__(self, config_path: str | Path) -> None:
        """Ghi nhớ đường dẫn file yaml và khởi tạo _config về None (chưa đọc file)."""
        self._config_path = Path(config_path)
        self._config = None

    @classmethod
    def from_default(cls) -> "ConfigLoader":
        """Tạo ConfigLoader với đường dẫn mặc định DEFAULT_CONFIG_PATH."""
        return cls(DEFAULT_CONFIG_PATH)

    @property
    def config(self) -> dict[str, Any]:
        """trả về một dictionary chứa toàn bộ dữ liệu load từ config (trả về _config), chỉ đọc, không được sửa"""
        return self._config

    @property
    def is_loaded(self) -> bool:
        """dùng để check xem config đã được load chưa"""
        if self.config is None:
            return False
        return True

    
    def load_config(self) -> dict[str, Any]:
        """hàm chịu trách nhiệm load config, nếu config đã cache thì không đọc, 
        nếu không thì gọi hàm _read_yaml để load config và lưu cache, trả về dictionary"""
        # sau khi load config xong thì cần phải gọi _resolve_paths để ghép đường dẫn tương đối thành đường dẫn đúng
        if self.config is not None:
            return self.config
        
        config = self._read_yaml(self._config_path)
        self._resolve_paths(config[PATHS_SECTION], PROJECT_ROOT)

        self._config = config
        return config

    def get_section(self, name: str) -> dict[str, Any]:
        """hàm lấy dữ liệu config theo tên section lưu trong file config, 
        dùng để truyền đúng config cho các class khác, tham số nhận vào là một chuỗi chứa tên của section đó"""
        if not self.is_loaded:
            raise ValueError("config chưa được load")

        config = self.config
        
        if name not in config:
            raise ValueError(f"Cấu hình không có section {name}")

        return config[name]

    def get_sections(self, names: list[str] | tuple[str, ...]) -> dict[str, dict[str, Any]]:
        """hàm lấy dữ liệu config theo nhiều section trong file config, nhận vào danh sách các tên section cần lấy"""
        result = {}

        for section_name in names:
            result[section_name] = self.get_section(section_name)
        
        return result

    
    @staticmethod
    def _read_yaml(path: Path) -> dict[str, Any]:
        """hàm static, nhận vào đường dẫn đến file yaml, chịu trách nhiệm đọc file, 
        check file config có tồn tại không, check cấu hình có valid hay không và 
        trả về một dictionary, nếu có lỗi thì raise exception"""
        # check file có tồn tại hay không
        if not path.is_file():
            raise ValueError(f"Đường dẫn không phải file: {path}")

        # list các key chính cần phải check:
        section_list = ["paths", "data_loader", "preprocess", "visualizer"]

        with open(path, "r", encoding="utf-8") as file_config:
            config = yaml.safe_load(file_config)

        if not isinstance(config, dict):
            raise ValueError("Cấu hình phải là một dictionary")

        for section in section_list:
            if section not in config:
                raise ValueError(f"Cấu hình thiếu section {section}")
        
        return config


    @staticmethod
    def _resolve_paths(paths_section: dict[str, Any], root: Path) -> dict[str, Any]:
        """Hàm có trách nhiệm đổi các đường dẫn tương đối trong section paths của _config load từ file cấu hình
        thành đường dẫn tính từ thư mục gốc của project (PROJECT_ROOT)."""
        for direction in paths_section:
            paths_section[direction] = root / paths_section[direction]


class Configurable(ABC):
    """Interface Configurable: class trừu tượng, được kế thừa bởi các class cần nạp cấu hình, 
    toàn bộ các class kế thừa cần khai báo rõ tên của các section cần load tại CONFIG_SECTIONS"""

    CONFIG_SECTIONS: tuple[str, ...] = ()
    _config: dict[str, dict[str, Any]] | None

    @abstractmethod
    def apply_config(self, config: dict[str, dict[str, Any]]) -> None:
        """hàm trừu tượng, nhận vào một dictionary (config đã được load) và load các section mà class con cần"""
        result = {}
        
        for section_name in self.CONFIG_SECTIONS:
            if section_name not in config:
                raise ValueError(f"Cấu hình không có section {section}")
            result[section_name] = config[section_name]

        self._config = result


    @property
    def is_configured(self) -> bool:
        """property trả về trạng thái đã apply config hay chưa"""
        return self._config is not None

    def _require_config(self) -> dict[str, dict[str, Any]]:
        """Hàm được gọi khi class kế thừa Configurable cần lấy dữ liệu từ config,
        hàm sẽ trả về _config của class đó, nếu _config None (chưa apply config) thì
        raise exception"""
        if self._config is None:
            raise ValueError("Chưa áp dụng cấu hình")

        return self._config 
