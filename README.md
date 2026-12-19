# Phân tích Net AOV theo mùa vụ và ngành hàng trên dữ liệu thương mại điện tử Olist

## Câu hỏi phân tích

Tổng giá trị đơn hàng (`net_aov`, chưa bao gồm phí vận chuyển) phân bố thế nào theo mùa vụ và theo từng ngành hàng, và đâu là ngưỡng tối ưu (phân vị 75% của `category_spend`) để áp dụng chiến dịch kích cầu theo từng loại hàng hóa?

## Nguồn dữ liệu

Bộ dữ liệu **Brazilian E-Commerce Public Dataset by Olist** trên Kaggle:
https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce

Các tệp CSV được sử dụng trong dự án (khớp với `ket_qua/tom_tat.json`):

| Tên | Loại | Đường dẫn | Kích thước (dòng × cột) | Mô tả |
| --- | --- | --- | --- | --- |
| Đơn hàng | `csv` | `data/raw/olist_orders_dataset.csv` | 99.441 × 8 | Thông tin đơn hàng, trạng thái và các mốc thời gian |
| Sản phẩm trong đơn | `csv` | `data/raw/olist_order_items_dataset.csv` | 112.650 × 7 | Từng món hàng trong đơn, mã sản phẩm và giá (`price`) |
| Sản phẩm | `csv` | `data/raw/olist_products_dataset.csv` | 32.951 × 9 | Thông tin sản phẩm và ngành hàng tiếng Bồ Đào Nha |
| Dịch tên ngành hàng | `csv` | `data/external/product_category_name_translation.csv` | 71 × 2 | Bảng ánh xạ tên ngành hàng từ tiếng Bồ Đào Nha sang tiếng Anh |

Chi tiết các cột và miền giá trị xem tại `tai_lieu/tu_dien_du_lieu.md`.

## Cách chạy

### 1. Tải dữ liệu thô

Tải bộ dữ liệu từ Kaggle: https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce

Giải nén và đặt 3 tệp dữ liệu thô vào thư mục `data/raw/`:

- `data/raw/olist_orders_dataset.csv`
- `data/raw/olist_order_items_dataset.csv`
- `data/raw/olist_products_dataset.csv`

Hoặc kéo data trực tiếp từ repo trên github về máy.

Đảm bảo tệp bảng dịch tên ngành hàng nằm ở `data/external/product_category_name_translation.csv`.

### 2. Tạo môi trường ảo, cài thư viện và chạy toàn bộ pipeline

Trên Windows (PowerShell):

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python chay.py --giai-doan tat-ca
```

Trên Linux / macOS:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python chay.py --giai-doan tat-ca
```

Các tùy chọn chạy từng giai đoạn riêng lẻ (thay `tat-ca` bằng `nap`, `lam-sach`, `phan-tich`, hoặc `bieu-do`):

```powershell
python chay.py --giai-doan nap
python chay.py --giai-doan lam-sach
python chay.py --giai-doan phan-tich
python chay.py --giai-doan bieu-do
```

Có thể truyền file cấu hình khác qua tham số `--cau-hinh <duong_dan_yaml>` (mặc định là `cau_hinh.yaml`). Sau khi chạy `tat-ca`, kết quả tóm tắt được ghi tại `ket_qua/tom_tat.json`, log thực thi tại `nhat_ky.log`.

Chạy kiểm thử đơn vị:

```powershell
pytest
```

## Cấu trúc thư mục

```text
python_4ds_final_project/
├── cau_hinh.yaml                  # Cấu hình đường dẫn, làm sạch, phân tích và trực quan hóa
├── chay.py                        # Điểm vào dòng lệnh (CLI) của chương trình
├── nhat_ky.log                    # Nhật ký chạy pipeline gần nhất
├── PHAN_CONG.md                   # Bảng phân công công việc nhóm
├── pytest.ini                     # Cấu hình pytest (pythonpath = src)
├── requirements.txt               # Danh sách thư viện Python và phiên bản
├── README.md                      # Tài liệu hướng dẫn dự án
├── data/
│   ├── raw/                       # Dữ liệu thô từ Kaggle (chỉ đọc)
│   ├── external/                  # Bảng dịch tên ngành hàng tiếng Bồ Đào Nha -> Anh
│   ├── interim/                   # 10 bảng trung gian sau từng bước làm sạch
│   └── processed/                 # Bảng sạch cuối cùng (df.csv)
├── ket_qua/
│   ├── tom_tat.json               # Tóm tắt thông số chạy và ngưỡng kích cầu theo ngành
│   ├── bang/                      # Các bảng thống kê CSV (thong_ke_don.csv, thong_ke_don_nganh.csv)
│   └── hinh/                      # 10 biểu đồ PNG xuất bởi DataVisualizer
├── notebooks/
│   └── khao_sat_ban_dau.ipynb     # Notebook khảo sát nháp ban đầu
├── src/
│   └── data_analysis_project/
│       ├── __init__.py            # Export các class, exception và hàm wrapper dùng chung
│       ├── config_loader.py       # ConfigLoader và interface trừu tượng Configurable
│       ├── data_loader.py         # DataLoader đọc và ghép dữ liệu thô
│       ├── data_preprocessor.py   # DataPreprocessor thực hiện 10 bước làm sạch dữ liệu
│       ├── aov_analyzer.py        # AOVAnalyzer tính Net AOV, category spend và ngưỡng kích cầu
│       ├── data_visualizer.py     # DataVisualizer vẽ và xuất biểu đồ PNG
│       ├── data_pipeline.py       # DataPipeline điều phối toàn bộ luồng xử lý
│       └── exceptions.py          # Các class ngoại lệ riêng của pipeline
├── tai_lieu/
│   └── tu_dien_du_lieu.md         # Từ điển dữ liệu mô tả nguồn và các cột
└── tests/
    ├── conftest.py                # Fixture dữ liệu giả dùng chung cho pytest
    ├── test_config_loader.py      # Kiểm thử ConfigLoader
    ├── test_data_loader.py        # Kiểm thử DataLoader
    ├── test_data_preprocessor.py  # Kiểm thử DataPreprocessor
    ├── test_aov_analyzer.py       # Kiểm thử AOVAnalyzer
    └── test_data_visualizer.py    # Kiểm thử DataVisualizer
```

## Danh sách lớp

| Tên lớp | Tệp chứa | Trách nhiệm |
| --- | --- | --- |
| `ConfigLoader` | `src/data_analysis_project/config_loader.py` | Đọc, kiểm tra, cache tệp cấu hình YAML và chuyển đổi các đường dẫn tương đối trong mục `paths` thành đường dẫn tuyệt đối theo thư mục gốc dự án. |
| `Configurable` | `src/data_analysis_project/config_loader.py` | Định nghĩa giao diện trừu tượng và các hàm tiện ích kiểm tra khóa cấu hình cho những lớp cần nhận cấu hình qua `apply_config`. |
| `DataLoader` | `src/data_analysis_project/data_loader.py` | Định vị, đọc ba tệp CSV thô trong `data/raw/` và ghép (`inner merge`) thành một DataFrame hợp nhất sẵn sàng cho bước làm sạch. |
| `DataPreprocessor` | `src/data_analysis_project/data_preprocessor.py` | Thực thi 10 bước làm sạch dữ liệu thô, ghi nhận thống kê xử lý, xuất các bảng trung gian (nếu bật) và lưu bảng sạch `data/processed/df.csv`. |
| `AOVAnalyzer` | `src/data_analysis_project/aov_analyzer.py` | Tính toán `net_aov` theo đơn, `category_spend` theo cặp `(đơn, ngành)`, xuất các bảng thống kê mô tả và tính ngưỡng kích cầu theo phân vị cấu hình cho từng ngành. |
| `DataVisualizer` | `src/data_analysis_project/data_visualizer.py` | Tự nhận diện loại bảng đầu vào từ `AOVAnalyzer` để vẽ và lưu toàn bộ biểu đồ PNG bằng backend `Agg` vào thư mục `ket_qua/hinh/`. |
| `DataPipeline` | `src/data_analysis_project/data_pipeline.py` | Điều phối việc nạp cấu hình cho các thành phần và chạy tuần tự các giai đoạn nạp dữ liệu, làm sạch, phân tích và trực quan hóa. |
| `PipelineError` | `src/data_analysis_project/exceptions.py` | Lớp ngoại lệ gốc của toàn bộ pipeline để gom nhóm và bắt lỗi nghiệp vụ thống nhất tại điểm vào `chay.py`. |
| `ConfigError` | `src/data_analysis_project/exceptions.py` | Biểu diễn các lỗi liên quan đến cấu hình như thiếu tệp YAML, sai cú pháp, thiếu section/key hoặc dùng lớp khi chưa gọi `apply_config`. |
| `DataLoadError` | `src/data_analysis_project/exceptions.py` | Biểu diễn các lỗi xảy ra khi tìm hoặc đọc tệp dữ liệu CSV như thiếu thư mục, thiếu tệp, tệp rỗng hoặc lỗi mã hóa. |
| `DataValidationError` | `src/data_analysis_project/exceptions.py` | Biểu diễn các lỗi kiểm tra tính hợp lệ của dữ liệu như thiếu cột khóa hoặc không thể ghép bảng. |

## Quyết định làm sạch dữ liệu

| Khuyết tật gặp phải | Cách xử lý | Lý do chọn cách đó |
| --- | --- | --- |
| Dòng trùng lặp hoàn toàn | Xóa các bản ghi trùng bằng `df.duplicated()` trong `_drop_duplicates`. | Tránh tính lặp doanh thu và số lượng đơn hàng khi gom nhóm phân tích. |
| Cột ngày giờ ở dạng chuỗi hoặc sai định dạng | Chuyển 6 cột thời gian sang kiểu `datetime` bằng `pd.to_datetime(..., errors="coerce")` trong `_convert_datetime`. | Đảm bảo so sánh logic thời gian và tách tháng/thứ/giờ chính xác mà không làm gãy pipeline nếu gặp ô lỗi định dạng. |
| Giá trị thiếu ở `product_category_name` và `order_delivered_customer_date` | Gán `"unknown"` cho `product_category_name` bị thiếu; xóa các dòng thiếu `order_delivered_customer_date` khi `order_status != "delivered"`. | Giữ lại thông tin doanh thu của sản phẩm thiếu tên ngành (để gộp vào `other_categories`) đồng thời loại các đơn chưa giao thành công. |
| Trạng thái đơn hàng đa dạng (đơn hủy, đang giao, ...) | Chỉ giữ lại các dòng có `order_status == "delivered"` trong `_filter_order_status`. | Phản ánh đúng giá trị đơn hàng thực tế đã hoàn tất để tính `net_aov` và doanh thu. |
| Tên ngành hàng bằng tiếng Bồ Đào Nha chưa chuẩn hóa | Ánh xạ sang tiếng Anh bằng `data/external/product_category_name_translation.csv` (mã hóa `utf-8-sig`) trong `_normalize_categories`. | Giúp tên ngành dễ đọc, đồng nhất trên bảng kết quả và biểu đồ, đồng thời xử lý đúng ký tự BOM của tệp CSV. |
| Lỗi logic thời gian giao nhận | Loại bỏ các dòng có `order_delivered_carrier_date < order_approved_at` hoặc `order_delivered_customer_date < order_delivered_carrier_date`. | Loại các bản ghi bất hợp lý về mặt quy trình xử lý đơn hàng. |
| Các cột không phục vụ câu hỏi phân tích | Xóa các cột như `seller_id`, `freight_value`, kích thước/khối lượng sản phẩm và các mốc ngày giao nhận phụ trong `_drop_columns`. | Giảm bộ nhớ, làm gọn `df.csv` và giữ đúng phạm vi tính `net_aov` chưa gồm phí vận chuyển. |
| Giá trị ngoại lai (outlier) ở cột `price` | Loại ngoại lai theo từng ngành hàng bằng quy tắc IQR với hệ số `k = 1.5` (`[Q1 - 1.5*IQR, Q3 + 1.5*IQR]`). | Tính riêng theo ngành tránh việc xóa nhầm sản phẩm thuộc ngành vốn có mặt bằng giá cao. |
| Tháng có quá ít đơn hàng | Loại bỏ các tháng có số đơn hàng duy nhất `< 200` trong `_filter_months`. | Tránh nhiễu phân bố mùa vụ do các tháng mới vận hành hoặc thiếu dữ liệu. |
| Ngành hàng có quá ít đơn hoặc nhãn `"unknown"` | Gộp các ngành có số đơn duy nhất `< 200` và `"unknown"` thành `"other_categories"` trong `_filter_categories`. | Đảm bảo mỗi nhóm ngành có đủ cỡ mẫu khi tính phân vị và vẽ biểu đồ so sánh. |

## Kết quả chính

Các con số dưới đây khớp trực tiếp với `ket_qua/tom_tat.json` (nhóm `03`, thời gian chạy `13.47` giây):

- **Số dòng thô (`so_dong_tho`)**: `112650`
- **Số dòng sạch (`so_dong_sach`)**: `99579`
- **Thống kê làm sạch (`thong_ke_lam_sach`)**:
  - `gia_tri_thieu`: `3983`
  - `ban_ghi_trung`: `0`
  - `kieu_sai`: `0`
  - `danh_muc_chuan_hoa`: `101165`
- **Tổng quan `net_aov` toàn sàn** (từ `ket_qua/bang/thong_ke_don.csv`): `86696` đơn hàng, trung bình `99.43` BRL, trung vị (`50%`) `78.00` BRL, `25%` là `42.90` BRL, `75%` là `129.50` BRL, nhỏ nhất `0.85` BRL, lớn nhất `5934.60` BRL.
- **Sản phẩm đầu ra**:
  - `2` bảng thống kê: `ket_qua/bang/thong_ke_don.csv`, `ket_qua/bang/thong_ke_don_nganh.csv`
  - `10` biểu đồ PNG: `category_spend_ecdf_3_nganh.png`, `category_spend_hist_nganh.png`, `doanh_thu_thang.png`, `heatmap_so_don_thu_gio.png`, `heatmap_trung_vi_thu_gio.png`, `net_aov_ecdf.png`, `net_aov_hist_thang.png`, `net_aov_phan_bo_log.png`, `net_aov_violin_thang.png`, `top_nganh_boxplot.png`

### Ngưỡng kích cầu theo ngành hàng (phân vị 75%, đơn vị: BRL)

| Ngành hàng | Ngưỡng kích cầu | Ngành hàng | Ngưỡng kích cầu |
| --- | ---: | --- | ---: |
| `air_conditioning` | 199.0 | `health_beauty` | 116.78 |
| `audio` | 130.95 | `home_appliances` | 96.75 |
| `auto` | 143.8 | `home_appliances_2` | 473.0 |
| `baby` | 129.0 | `home_confort` | 179.8 |
| `bed_bath_table` | 122.9 | `home_construction` | 150.0 |
| `books_general_interest` | 115.0 | `housewares` | 116.0 |
| `books_technical` | 69.67 | `kitchen_dining_laundry_garden_furniture` | 206.5 |
| `computers_accessories` | 149.0 | `luggage_accessories` | 139.9 |
| `consoles_games` | 88.9 | `market_place` | 99.9 |
| `construction_tools_construction` | 149.9 | `musical_instruments` | 219.88 |
| `construction_tools_lights` | 230.0 | `office_furniture` | 199.99 |
| `cool_stuff` | 179.9 | `other_categories` | 137.0 |
| `drinks` | 58.0 | `perfumery` | 138.6 |
| `electronics` | 31.9 | `pet_shop` | 120.0 |
| `fashion_bags_accessories` | 69.0 | `small_appliances` | 193.0 |
| `fashion_shoes` | 92.05 | `sports_leisure` | 128.7 |
| `food` | 81.9 | `stationery` | 119.0 |
| `furniture_decor` | 118.0 | `telephony` | 37.99 |
| `furniture_living_room` | 139.9 | `toys` | 119.9 |
| `garden_tools` | 100.46 | `watches_gifts` | 189.99 |

## Môi trường

- **Phiên bản Python đã chạy thử**: `3.11.x`
- **Hệ điều hành đã chạy thử**: Windows
- **Các thư viện chính** (theo `requirements.txt`): `pandas==3.1.1`, `numpy==2.4.6`, `matplotlib==3.11.2`, `seaborn==0.13.2`, `pyyaml==6.0.4`, `pytest==9.2.0`, `ipykernel==7.4.0`
