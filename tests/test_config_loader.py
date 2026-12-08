"""Test cho ConfigLoader. Mọi dữ liệu đều là dữ liệu giả."""

import pytest

from data_analysis_project import ConfigLoader
from data_analysis_project.config_loader import PROJECT_ROOT
from data_analysis_project import ConfigError


# ---------- Đọc file ----------

def test_load_valid_yaml(base_config, write_yaml):
    """File hợp lệ: trả về dict đầy đủ các section."""
    result = ConfigLoader(write_yaml(base_config)).load_config()

    assert isinstance(result, dict)
    assert set(result) == set(base_config)
    for name in ("data_loader", "preprocess", "visualizer"):
        assert result[name] == base_config[name]
    assert set(result["paths"]) == set(base_config["paths"])


def test_file_not_found(tmp_path):
    """File không tồn tại: raise ConfigError."""
    loader = ConfigLoader(tmp_path / "khong_co.yaml")

    with pytest.raises(ConfigError):
        loader.load_config()


def test_path_is_directory(tmp_path):
    """Đường dẫn trỏ tới thư mục: raise ConfigError."""
    loader = ConfigLoader(tmp_path)

    with pytest.raises(ConfigError):
        loader.load_config()


def test_broken_syntax(write_yaml):
    """Cú pháp yaml hỏng: raise ConfigError."""
    loader = ConfigLoader(write_yaml("paths: [data/raw"))

    with pytest.raises(ConfigError):
        loader.load_config()


@pytest.mark.parametrize("content", ["- a\n- b", "xin chao", "123", ""])
def test_content_is_not_dict(write_yaml, content):
    """Nội dung không phải dict (list, chuỗi, số, file rỗng): raise ConfigError."""
    loader = ConfigLoader(write_yaml(content))

    with pytest.raises(ConfigError):
        loader.load_config()


# ---------- Kiểm tra nội dung ----------

@pytest.mark.parametrize(
    "section", ["paths", "data_loader", "preprocess", "visualizer"]
)
def test_missing_section(base_config, write_yaml, section):
    """Thiếu section chính: ConfigError nêu đúng tên section thiếu."""
    del base_config[section]
    loader = ConfigLoader(write_yaml(base_config))

    with pytest.raises(ConfigError, match=f"Cấu hình thiếu section {section}"):
        loader.load_config()


@pytest.mark.parametrize("empty", [None, {}])
def test_empty_section(base_config, write_yaml, empty):
    """Section có value rỗng: ConfigError nêu tên section."""
    base_config["data_loader"] = empty
    loader = ConfigLoader(write_yaml(base_config))

    with pytest.raises(ConfigError, match="Giá trị rỗng: data_loader"):
        loader.load_config()


@pytest.mark.parametrize("empty", [None, "", [], {}])
def test_empty_value(base_config, write_yaml, empty):
    """Key trong section có value rỗng: ConfigError nêu section.key."""
    base_config["data_loader"]["encoding"] = empty
    loader = ConfigLoader(write_yaml(base_config))

    with pytest.raises(ConfigError, match=r"Giá trị rỗng: data_loader\.encoding"):
        loader.load_config()


@pytest.mark.parametrize("value", [False, 0])
def test_false_and_zero_are_not_empty(base_config, write_yaml, value):
    """False và 0 là giá trị hợp lệ, không bị coi là rỗng."""
    base_config["preprocess"]["save_interim"] = value
    result = ConfigLoader(write_yaml(base_config)).load_config()

    assert result["preprocess"]["save_interim"] == value


# ---------- Xử lý đường dẫn ----------

def test_paths_are_resolved(base_config, write_yaml):
    """Section paths thành đường dẫn tuyệt đối, section khác giữ nguyên."""
    result = ConfigLoader(write_yaml(base_config)).load_config()

    for key, relative in base_config["paths"].items():
        assert result["paths"][key] == PROJECT_ROOT / relative
        assert result["paths"][key].is_absolute()

    for name in ("data_loader", "preprocess", "visualizer"):
        assert result[name] == base_config[name]


# ---------- Lấy section ----------

def test_get_section_returns_flat_dict(base_config, write_yaml):
    """get_section trả về nội dung section, không bọc thêm tên section."""
    loader = ConfigLoader(write_yaml(base_config))
    loader.load_config()

    result = loader.get_section("data_loader")

    assert result == base_config["data_loader"]


def test_get_sections_returns_nested_dict(base_config, write_yaml):
    """get_sections trả về dict lồng, đúng và đủ các section được yêu cầu."""
    loader = ConfigLoader(write_yaml(base_config))
    loader.load_config()
    names = ("data_loader", "preprocess")

    result = loader.get_sections(names)

    assert result == {name: base_config[name] for name in names}