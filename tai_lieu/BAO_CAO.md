# BÁO CÁO ĐỒ ÁN CUỐI KỲ: PHÂN TÍCH NET AOV THEO MÙA VỤ VÀ NGÀNH HÀNG

- **Môn:** MTH10605, Python cho Khoa học Dữ liệu
- **Nhóm:** 03
- **Thành viên:** 

| MSSV | Họ tên |
|------|--------|
| 24280019 | Phạm Long Nhật Phong | 
| 24280008 | Nguyễn Phước Bình | 
| 24110143 | Đoàn Vũ Minh Đức | 
| 24280024 | Bùi Duy Tấn | 

## 1. Câu hỏi phân tích và lý do chọn

**Câu hỏi:** Tổng giá trị đơn hàng phân bố thế nào theo mùa vụ và theo từng ngành hàng, và đâu là ngưỡng tối ưu để áp dụng chiến dịch kích cầu theo từng loại hàng hóa?

**Lý do chọn:**

- Khi bán hàng trên sàn thương mại điện tử, các doanh nghiệp thường có các chiến dịch kích cầu như “Giảm X đồng cho đơn từ Y đồng đối với nhóm mặt hàng Z” để tối ưu AOV (average order value) trên mỗi đơn hàng. Câu hỏi đặt ra cho đề tài là làm sao để xác định được ngưỡng Y hợp lý để áp dụng chiến dịch kích cầu mang lại hiệu quả cao nhất.
- Để giải quyết bài toán này, nhóm quyết định chọn bộ dữ liệu Brazilian E-Commerce Public Dataset by Olist, vì bộ dữ liệu này mang đầy đủ các thông tin cần thiết để giải quyết bài toán cần tìm như thời điểm đặt hàng, đơn giá, ngành hàng.

**Định nghĩa dùng trong báo cáo:**

| Khái niệm | Định nghĩa |
|---|---|
| Net AOV | Tổng `price` của các dòng sản phẩm thuộc một đơn hàng (không tính phí vận chuyển) |
| Category spend | Tổng `price` của các sản phẩm thuộc riêng một ngành hàng trong cùng một đơn hàng |
| Ngưỡng kích cầu | Phân vị (mặc định 0.75, cấu hình trong `cau_hinh.yaml`) của category spend theo từng ngành |

## 2. Dữ liệu

**Nguồn:** Brazilian E-Commerce Public Dataset by Olist (https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce)

**Giấy phép:** CC BY-NC-SA 4.0

**Các file sử dụng:**

| File | Số dòng | Số cột | Vai trò |
|---|---|---|---|
| `olist_orders_dataset.csv` | 99441 | 8 | Thông tin đơn hàng, trạng thái, các mốc thời gian |
| `olist_order_items_dataset.csv` | 112650 | 7 | Các dòng sản phẩm trong đơn, giá, phí vận chuyển |
| `olist_products_dataset.csv` | 32951 | 9 | Thông tin sản phẩm, ngành hàng |
| `product_category_name_translation.csv` | 71 | 2 | Dịch tên ngành từ tiếng Bồ Đào Nha sang tiếng Anh |

**Ý nghĩa các cột chính:**

| Cột | Ý nghĩa |
|---|---|
| `order_id` | Mã đơn hàng |
| `order_status` | Trạng thái đơn (chỉ giữ `delivered`) |
| `order_purchase_timestamp` | Thời điểm khách đặt hàng |
| `product_id` | Mã sản phẩm |
| `price` | Giá của một dòng sản phẩm (BRL) |
| `product_category_name` | Tên ngành hàng |
| `order_purchase_timestamp` | Thời điểm khách chốt đơn hàng |

**Ghi chú**: BRL là viết tắt của đơn vị tiền Real của Brazil

## 3. Khuyết tật của dữ liệu và cách xử lý

### 3.1. Giá trị thiếu (NaN)

**Khuyết tật:** cột `product_category_name` có ô trống ở một số sản phẩm, và cột `order_delivered_customer_date` trống ở các đơn chưa được giao.

**Cách xử lý:**

- Với ngành hàng bị thiếu, gán nhãn `unknown` thay vì bỏ dòng. Sau đó nhãn này được gộp vào nhóm `other_categories` ở bước lọc ngành.
- Với các dòng thiếu ngày giao hàng mà trạng thái đơn không phải `delivered` thì bỏ dòng đó.

**Lý do:**

- Đơn thiếu ngành vẫn có giá và thời điểm mua hợp lệ. Bỏ dòng sẽ làm mất giá trị đơn hàng của toàn sàn, trong khi giữ lại thì Net AOV theo tháng, thứ, giờ vẫn đầy đủ. Chỉ phân tích theo ngành mới cần biết ngành hàng cụ thể, và nhóm `other_categories` đã xử lý phần đó bằng cách gom các đơn không rõ ngành lại.
- Đối với đơn thiếu ngày giao hàng, nếu đã có trạng thái `delivered` nghĩa là đơn đã được giao hoàn tất và hệ thống đã ghi nhận, phần ngày giao hàng bị mất có thể do trục trặc ghi nhận dữ liệu, và ở đây ta chỉ xét các đơn có đóng góp doanh thu, nên trạng thái `delivered` là đủ.
- Với các đơn thiếu ngày giao nhưng trạng thái không phải `delivered` thì coi như chưa giao. Đơn chưa giao thì chưa phải giao dịch hoàn tất, giữ lại sẽ làm sai giá trị đơn hàng thực tế mà câu hỏi phân tích quan tâm.

### 3.2. Danh mục chưa chuẩn hóa

**Khuyết tật:** tên ngành hàng trong `olist_products_dataset.csv` viết bằng tiếng Bồ Đào Nha.

**Cách xử lý:** dịch sang tiếng Anh bằng bảng `product_category_name_translation.csv` trong thư mục `data/external/`. Tên ngành không có trong bảng dịch được giữ nguyên.

**Lý do:** tên ngành tiếng Anh dễ đọc hơn trên biểu đồ và trong báo cáo, và việc dùng bảng dịch có sẵn từ nguồn dữ liệu giúp bản dịch nhất quán, không phụ thuộc vào cách dịch riêng của nhóm.

### 3.3. Kiểu dữ liệu sai

**Khuyết tật:** các cột ngày giờ (như `order_purchase_timestamp`) được `pd.read_csv` đọc thành chuỗi chứ không phải kiểu thời gian.

**Cách xử lý:** chuyển các cột này sang `datetime` bằng `pd.to_datetime(..., errors="coerce")`.

**Lý do:** phân tích mùa vụ cần tách tháng, thứ trong tuần và giờ trong ngày từ thời điểm đặt hàng, việc này chỉ làm được trên kiểu `datetime`.

### 3.4. Các bước làm sạch khác

- **Chỉ giữ đơn `delivered`:** đơn bị hủy hoặc chưa giao không phản ánh hành vi mua hàng đã hoàn tất.
- **Bỏ dòng sai logic thời gian:** những dòng có thời điểm giao cho vận chuyển trước thời điểm duyệt đơn, hoặc khách nhận hàng trước khi giao cho vận chuyển, là dữ liệu mâu thuẫn nên không đáng tin.
- **Bỏ các cột không cần thiết:** các cột về kích thước, cân nặng, ảnh sản phẩm, phí vận chuyển và các mốc giao hàng không phục vụ câu hỏi về giá trị đơn hàng, bỏ đi để bảng gọn hơn.
- **Loại outlier giá bằng IQR theo từng ngành:** một số sản phẩm có giá quá cao làm lệch phân bố. Tính ngưỡng theo từng ngành chứ không trên toàn bộ dữ liệu, vì mức giá bình quân của mỗi ngành khác nhau, tính chung sẽ loại nhầm các sản phẩm đắt nhưng bình thường trong ngành của chúng.
- **Bỏ tháng có dưới 200 đơn:** các tháng quá ít đơn cho phân bố nhiễu, dễ dẫn đến kết luận sai về mùa vụ.
- **Gộp ngành dưới 200 đơn vào `other_categories`:** ngành quá ít đơn tạo thành các mẫu quá nhỏ và không đáng tin khi phân tích. Cách xử lý là gộp lại thành `other_categories` thay vì bỏ để không mất các đơn đó.

## 4. Thiết kế lớp

### 4.1. Sơ đồ quan hệ giữa các lớp

![Hình 1. Sơ đồ quan hệ](../tai_lieu/so_do_lop.png)

### 4.2. Vai trò từng lớp

| Lớp | Vai trò |
|---|---|
| `ConfigLoader` | Đọc `cau_hinh.yaml` một lần và cache, cho phép class bên ngoài truy vấn từng phần của cấu hình theo tên |
| `Configurable` | Lớp trừu tượng (ABC), interface cho các lớp cần nhận cấu hình |
| `DataLoader` | Đọc 3 file csv trong `raw/` và ghép thành một DataFrame sẵn sàng cho bước làm sạch |
| `DataPreprocessor` | Làm sạch dữ liệu theo từng bước, xuất bảng trung gian ra `interim/` và bảng sạch ở `processed/`|
| `AOVAnalyzer` | Gom nhóm, tính Net AOV, category spend và ngưỡng kích cầu |
| `DataVisualizer` | Vẽ biểu đồ và lưu thành file png |
| `DataPipeline` | Điều phối toàn bộ các class nghiệp vụ bên dưới để tạo thành pipeline xử lý dữ liệu hoàn chỉnh |

### 4.3. Chỗ dùng kế thừa

- `DataLoader`, `DataPreprocessor`, `AOVAnalyzer`, `DataVisualizer` kế thừa `Configurable` và override `apply_config`.
- `ConfigError`, `DataLoadError`, `DataValidationError` kế thừa `PipelineError`, và `PipelineError` kế thừa `Exception`.

### 4.4. Chỗ dùng quan hệ chứa (aggregation)

- `DataPipeline.__init__` nhận 5 đối tượng đã tạo sẵn từ `chay.py` và dùng chúng. Các đối tượng này tồn tại độc lập, không bị `DataPipeline` tạo ra hay hủy đi.

### 4.5. Lý do tách lớp như vậy

- Năm lớp nghiệp vụ `ConfigLoader`, `DataLoader`, `DataPreprocessor`, `AOVAnalyzer`, `DataVisualizer` đóng vai trò như một trạm xử lý độc lập cho mỗi khâu của pipeline. Mỗi lớp chỉ làm đúng một công việc của mình và không cần biết các lớp khác đang làm gì. Mỗi lớp đều không import bất kỳ lớp nào khác, kể cả `DataPipeline` (ngoại trừ `Configurable`). Khi một lớp bị lỗi, các lớp khác vẫn chạy bình thường và chương trình không bị ảnh hưởng nặng nề.
- Lớp trừu tượng `Configurable` hoạt động như một interface, gom toàn bộ logic về hành vi nhận cấu hình của các lớp khác về một nơi. Bất kỳ lớp nào phải nhận cấu hình từ bên ngoài đều phải ghi đè hàm `apply_config()` và định nghĩa `CONFIG_SECTIONS` để khai báo mình cần loại cấu hình nào, giúp dễ quản lý logic hơn. 
- Ngoài ra, `Configurable` cũng làm giảm độ phụ thuộc của các lớp nghiệp vụ khi `DataPipeline` không cần phải gọi thẳng hàm của từng lớp để nạp cấu hình, mà chỉ cần lặp qua danh sách các `Configurable` và gọi `configurable.apply_config(configurable.CONFIG_SECTIONS)` mà không cần biết lớp đang nhận cấu hình ở đằng sau là gì
- Lớp điều phối `DataPipeline` đóng vai trò như một bộ điều phối tổng dùng để quản lý cả pipeline. Nó không chứa logic xử lý mà chỉ gọi các phương thức công khai của các lớp nghiệp vụ để điều phối luồng logic của pipeline. Việc tạo một lớp điều phối riêng thay vì cho tất cả gọi nhau trong `chay.py` giúp luồng logic chỉ chạy 1 chiều (các lớp nghiệp vụ không hề biết đến `DataPipeline`), dễ quản lý và bảo trì.
- Lý do `DataPipeline` và các lớp nghiệp vụ khác có quan hệ aggregation thay vì quan hệ composition là bởi vì `DataPipeline` chỉ đóng vai trò như một đường ống dữ liệu được tạo ra để kết nối các lớp nghiệp vụ để tạo thành một dây chuyền xử lý dữ liệu hoàn chỉnh, chứ không phải một thứ mà sự tồn tại của nó gắn chặt vào các bộ xử lý phía dưới.

### 4.6. Các yếu tố khác theo yêu cầu đề

| Yêu cầu | Chỗ đáp ứng |
|---|---|
| Từ 4 lớp trở lên | 7 lớp nghiệp vụ và nhóm exception |
| Lớp trừu tượng `abc.ABC` có `@abstractmethod` | `Configurable.apply_config` |
| Ít nhất 2 magic method | `DataLoader.__repr__`, `AOVAnalyzer.__len__`, `AOVAnalyzer.__getitem__`, `DataPipeline.__repr__` |
| `@classmethod` | `ConfigLoader.from_default` |
| `@staticmethod` | `DataPreprocessor.describe`, `ConfigLoader._read_yaml`, `ConfigLoader._resolve_paths`, `Configurable.check_key` |
| `@property` | `row_count`, `col_count`, `raw_dataframe`, `step_log`, `config`, `is_loaded`, `is_configured`, `order_table`, `thresholds` |
| Type hinting | Tất cả chữ ký hàm |
| Lớp kế thừa `Exception` | `PipelineError` và các lớp con |
| `logging` ra `nhat_ky.log` | Cấu hình một lần ở `chay.py`, mỗi module dùng `logging.getLogger(__name__)` |
| Điểm vào `chay.py` dùng `argparse` | Tham số `--giai-doan` và `--cau-hinh` |


## 5. Kết quả

### 5.1. Bảng số liệu

**Thống kê mô tả Net AOV theo đơn**:

| Chỉ tiêu | count | mean | std | min | 25% | 50% | 75% | max |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| net_aov | 86696 | 99.43 | 100.73 | 0.85 | 42.90 | 78.00 | 129.50 | 5934.60 |

**Thống kê category spend theo ngành** (`ket_qua/bang/thong_ke_don_nganh.csv`):

| Ngành | count | mean | std | min | 25% | 50% | 75% | max |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| air_conditioning | 220 | 156.26 | 139.47 | 10.90 | 60.75 | 130.00 | 199.00 | 1330.00 |
| audio | 303 | 90.68 | 74.78 | 14.90 | 19.90 | 76.89 | 130.95 | 399.00 |
| auto | 3446 | 102.03 | 92.09 | 3.49 | 37.90 | 74.90 | 143.80 | 1974.00 |
| baby | 2519 | 91.20 | 60.51 | 3.54 | 48.90 | 73.50 | 129.00 | 958.80 |
| bed_bath_table | 8714 | 97.30 | 64.54 | 7.50 | 52.64 | 84.90 | 122.90 | 749.50 |
| books_general_interest | 464 | 68.67 | 51.53 | 6.00 | 30.00 | 45.00 | 115.00 | 499.60 |
| books_technical | 231 | 57.88 | 34.86 | 9.95 | 29.90 | 56.00 | 69.68 | 159.00 |
| computers_accessories | 6197 | 109.13 | 105.24 | 3.90 | 39.98 | 82.80 | 149.00 | 2000.00 |
| consoles_games | 839 | 67.07 | 56.01 | 5.18 | 24.50 | 48.90 | 88.90 | 306.00 |
| construction_tools_construction | 645 | 118.43 | 117.03 | 0.85 | 45.97 | 89.00 | 149.90 | 1138.30 |
| construction_tools_lights | 235 | 155.62 | 98.82 | 12.51 | 77.85 | 120.00 | 230.00 | 500.00 |
| cool_stuff | 3272 | 132.34 | 82.55 | 11.99 | 69.99 | 125.00 | 179.90 | 1360.00 |
| drinks | 254 | 49.99 | 30.44 | 6.00 | 34.00 | 47.49 | 58.00 | 278.80 |
| electronics | 2165 | 31.35 | 30.61 | 3.99 | 13.70 | 19.90 | 31.90 | 449.50 |
| fashion_bags_accessories | 1588 | 54.60 | 30.71 | 6.00 | 34.30 | 49.00 | 69.00 | 379.40 |
| fashion_shoes | 204 | 78.21 | 43.65 | 25.90 | 35.90 | 74.90 | 92.05 | 254.70 |
| food | 417 | 60.17 | 39.72 | 9.99 | 27.90 | 56.97 | 81.90 | 299.80 |
| furniture_decor | 5626 | 89.61 | 64.23 | 6.57 | 49.00 | 75.00 | 118.00 | 982.35 |
| furniture_living_room | 354 | 117.14 | 88.10 | 13.90 | 69.99 | 103.97 | 139.90 | 1099.70 |
| garden_tools | 2929 | 83.06 | 58.64 | 6.35 | 49.90 | 59.90 | 100.46 | 935.94 |
| health_beauty | 7390 | 87.40 | 60.76 | 2.20 | 42.49 | 74.70 | 116.78 | 661.92 |
| home_appliances | 690 | 67.08 | 52.58 | 6.19 | 27.05 | 45.00 | 96.75 | 238.40 |
| home_appliances_2 | 201 | 326.83 | 256.27 | 13.90 | 149.00 | 209.99 | 473.00 | 1148.00 |
| home_confort | 363 | 128.99 | 79.77 | 6.99 | 86.90 | 89.90 | 179.80 | 498.00 |
| home_construction | 415 | 123.44 | 95.53 | 8.97 | 76.40 | 113.85 | 150.00 | 1228.50 |
| housewares | 5285 | 82.54 | 70.65 | 5.31 | 35.90 | 59.99 | 116.00 | 1161.00 |
| kitchen_dining_laundry_garden_furniture | 214 | 146.89 | 128.43 | 9.60 | 55.15 | 109.90 | 206.50 | 849.50 |
| luggage_accessories | 935 | 116.58 | 69.69 | 13.33 | 68.95 | 99.98 | 139.90 | 499.80 |
| market_place | 252 | 80.02 | 65.40 | 9.99 | 32.21 | 62.80 | 99.90 | 467.40 |
| musical_instruments | 534 | 161.56 | 166.93 | 4.90 | 55.00 | 88.90 | 219.88 | 1679.60 |
| office_furniture | 1166 | 194.59 | 149.08 | 25.00 | 119.99 | 159.94 | 199.99 | 1879.90 |
| other_categories | 3882 | 155.14 | 283.65 | 3.00 | 39.00 | 79.90 | 137.00 | 5934.60 |
| perfumery | 2777 | 102.64 | 74.20 | 4.99 | 53.99 | 84.99 | 138.60 | 585.80 |
| pet_shop | 1538 | 94.91 | 60.11 | 2.90 | 49.90 | 91.39 | 120.00 | 820.00 |
| small_appliances | 519 | 146.30 | 144.21 | 6.50 | 49.60 | 93.00 | 193.00 | 798.00 |
| sports_leisure | 6922 | 96.19 | 66.79 | 5.49 | 45.99 | 79.99 | 128.70 | 799.60 |
| stationery | 2142 | 87.13 | 50.79 | 2.29 | 49.00 | 79.00 | 119.00 | 398.05 |
| telephony | 3370 | 31.72 | 19.46 | 5.00 | 19.99 | 27.99 | 37.99 | 419.86 |
| toys | 3378 | 88.89 | 55.09 | 4.90 | 45.99 | 79.90 | 119.90 | 777.13 |
| watches_gifts | 4805 | 140.10 | 91.28 | 8.99 | 68.00 | 123.43 | 189.99 | 1296.00 |

**Ngưỡng kích cầu theo ngành**:

| Ngành | Ngưỡng kích cầu (BRL) |
|---|---:|
| air_conditioning | 199.00 |
| audio | 130.95 |
| auto | 143.80 |
| baby | 129.00 |
| bed_bath_table | 122.90 |
| books_general_interest | 115.00 |
| books_technical | 69.67 |
| computers_accessories | 149.00 |
| consoles_games | 88.90 |
| construction_tools_construction | 149.90 |
| construction_tools_lights | 230.00 |
| cool_stuff | 179.90 |
| drinks | 58.00 |
| electronics | 31.90 |
| fashion_bags_accessories | 69.00 |
| fashion_shoes | 92.05 |
| food | 81.90 |
| furniture_decor | 118.00 |
| furniture_living_room | 139.90 |
| garden_tools | 100.46 |
| health_beauty | 116.78 |
| home_appliances | 96.75 |
| home_appliances_2 | 473.00 |
| home_confort | 179.80 |
| home_construction | 150.00 |
| housewares | 116.00 |
| kitchen_dining_laundry_garden_furniture | 206.50 |
| luggage_accessories | 139.90 |
| market_place | 99.90 |
| musical_instruments | 219.88 |
| office_furniture | 199.99 |
| other_categories | 137.00 |
| perfumery | 138.60 |
| pet_shop | 120.00 |
| small_appliances | 193.00 |
| sports_leisure | 128.70 |
| stationery | 119.00 |
| telephony | 37.99 |
|

### 5.2. Biểu đồ và diễn giải

Năm biểu đồ dưới đây xếp theo mạch lập luận: (1) phân bố Net AOV lệch nên dùng trung vị và phân vị; (2) và (3) Net AOV không thay đổi đáng kể theo tháng, thứ trong tuần và giờ trong ngày, chỉ số đơn thay đổi; (4) Net AOV khác nhau rõ giữa các ngành nên cần ngưỡng riêng theo ngành.

**Hình 1. Phân bố Net AOV toàn sàn (thang log)**

![Hình 1. Phân bố Net AOV toàn sàn (thang log)](../ket_qua/hinh/net_aov_phan_bo_log.png)

 Net AOV trải trên một khoảng rất rộng, từ 0.85 BRL đến 5934.60 BRL, nên phải dùng thang log để nhìn được cả phần đuôi. Trên thang này, phân bố có dạng gần hình chuông với đỉnh quanh 90 đến 100 BRL, nghĩa là trên thang thường phân bố lệch phải mạnh (gần với log-normal). Số liệu ở mục 5.1 khớp với hình: trung bình là 99.43 BRL nhưng trung vị chỉ 78.00 BRL, và độ lệch chuẩn (100.73 BRL) lớn hơn cả trung bình. Một số ít đơn có giá trị rất cao kéo trung bình lên, nên trung bình không đại diện được cho đơn hàng điển hình. Vì vậy phân tích dùng trung vị và các phân vị để mô tả, thay vì trung bình.

**Hình 2. Phân bố Net AOV theo tháng (violin plot, thang log)**

![Hình 2. Phân bố Net AOV theo tháng](../ket_qua/hinh/net_aov_violin_thang.png)

Hình gồm 21 violin, mỗi violin là phân bố Net AOV của một tháng. Hình dạng, độ rộng và vị trí của các đường tứ phân vị bên trong gần như giống nhau ở mọi tháng: trung vị nằm quanh 65 đến 80 BRL, tứ phân vị dưới khoảng 40 BRL và tứ phân vị trên khoảng 125 BRL. Khác biệt giữa các tháng chủ yếu nằm ở phần đuôi mỏng (một vài đơn rất lớn hoặc rất nhỏ), chứ không phải ở phần thân chứa đa số đơn. Điều này cho thấy Net AOV của đơn hàng không thay đổi đáng kể theo tháng.

**Hình 3. Số đơn hàng theo thứ trong tuần và giờ trong ngày (heatmap)**

![Hình 3. Số đơn hàng theo thứ và giờ](../ket_qua/hinh/heatmap_so_don_thu_gio.png)

Số đơn thay đổi rất mạnh theo thời điểm. Đơn tập trung từ khoảng 10h đến 22h vào các ngày thứ Hai đến thứ Sáu, với các ô đậm nhất vượt 800 đơn. Từ 2h đến 6h sáng số đơn gần như bằng không. Thứ Bảy có số đơn thấp hơn rõ so với các ngày trong tuần, còn Chủ nhật tăng lên vào buổi tối (khoảng 18h đến 22h). Như vậy thời điểm ảnh hưởng mạnh đến lượng đơn.

**Hình 4. Trung vị Net AOV theo thứ trong tuần và giờ trong ngày (heatmap)**

![Hình 4. Trung vị Net AOV theo thứ và giờ](../ket_qua/hinh/heatmap_trung_vi_thu_gio.png)

Khác với Hình 3, phần lớn các ô trong Hình 4 có cùng một tông màu, tức trung vị Net AOV quanh mức 70 đến 90 BRL ở hầu hết các khung giờ và các ngày. Một số ô có giá trị khác biệt (ví dụ ô thứ Ba lúc 3h có trung vị cao nhất, trên 110 BRL), nhưng các ô này đều nằm ở khung giờ rất ít đơn theo Hình 3, nên trung vị tính trên rất ít đơn và dễ bị lệch bởi vài đơn đơn lẻ. Ở các khung giờ đông đơn (10h đến 22h), trung vị gần như không đổi. So Hình 3 với Hình 4: thời điểm làm thay đổi số đơn nhưng không làm thay đổi giá trị của một đơn.

**Kết luận từ Hình 2, 3 và 4:** tính chất theo thời điểm (tháng, thứ, giờ) chủ yếu ảnh hưởng đến số đơn, không ảnh hưởng rõ đến Net AOV. Vì ngưỡng kích cầu được xác định trên giá trị đơn hàng, thời điểm không giúp tách ra các ngưỡng khác nhau, nên bài toán không cần chia ngưỡng theo mùa vụ. Thông tin về số đơn theo thời điểm chỉ hữu ích cho việc chọn lúc chạy chiến dịch.

**Hình 5. Chi tiêu trong một đơn của 15 ngành có tổng chi tiêu cao nhất (boxplot, thang log)**

![Hình 5. Boxplot category spend của 15 ngành](../ket_qua/hinh/top_nganh_boxplot.png)

Diễn giải: Mỗi hộp là phân bố chi tiêu trong một đơn của một ngành, với vạch giữa là trung vị. Các ngành khác nhau rõ rệt về mức chi tiêu. Ví dụ `office_furniture` có trung vị 159.94 BRL, `cool_stuff` 125.00 BRL và `watches_gifts` 123.43 BRL, trong khi `garden_tools` chỉ 59.90 BRL và `housewares` 59.99 BRL. Chênh lệch giữa ngành cao nhất và thấp nhất trong 15 ngành này khoảng 2.7 lần. Phần lớn các ngành còn lại (như `bed_bath_table`, `computers_accessories`, `sports_leisure`, `health_beauty`) tập trung quanh 74 đến 85 BRL. Độ rộng của hộp và số điểm ngoại lai cũng khác nhau giữa các ngành. Vì vậy một ngưỡng chung cho toàn sàn sẽ quá cao với ngành chi tiêu thấp và quá thấp với ngành chi tiêu cao, nên ngưỡng kích cầu cần được tính riêng cho từng ngành.

### 5.3. Trả lời câu hỏi

**Phân bố giá trị đơn hàng:** Net AOV toàn sàn lệch phải rõ rệt: trung bình là 99.43 BRL nhưng trung vị chỉ 78.00 BRL, và giá trị lớn nhất lên tới 5934.60 BRL. Một nửa số đơn có giá trị dưới 78.00 BRL, và 75% số đơn dưới 129.50 BRL. Vì phân bố lệch nên dùng phân vị thay cho trung bình để đặt ngưỡng là hợp lý.

**Theo mùa vụ:**
- Dữ liệu hiện có chưa đủ để khẳng định tính mùa vụ của Net AOV. Khoảng thời gian quan sát của bộ dữ liệu Olist còn ngắn, chỉ vài tháng của mỗi năm và không có năm nào đầy đủ 12 tháng. Vì vậy ta chưa thể kiểm chứng một mùa vụ lặp lại theo chu kỳ năm, chẳng hạn so sánh cùng một tháng ở các năm khác nhau.

- Trong phạm vi dữ liệu hiện có, kết quả cho thấy mùa vụ chỉ ảnh hưởng đến **số lượng đơn hàng**, không ảnh hưởng rõ rệt đến **Net AOV**. Biểu đồ violin theo tháng cho thấy phân bố Net AOV của các tháng gần như tương đồng (cùng lệch phải, trung vị xấp xỉ nhau). Hai heatmap theo giờ và thứ cũng cho thấy số đơn dao động mạnh giữa các khung giờ, còn trung vị Net AOV gần như phẳng. Một vài ô có trung vị cao hoặc thấp bất thường nằm ở những khung giờ có rất ít đơn nên là nhiễu mẫu nhỏ, không phản ánh xu hướng.

- Do đó, yếu tố mùa vụ không giúp xác định ngưỡng kích cầu. Ngưỡng kích cầu dựa trên giá trị đơn, mà giá trị đơn không thay đổi theo thời gian, nên việc chia ngưỡng theo tháng hay theo mùa không mang lại thông tin bổ sung. Điều thực sự làm Net AOV khác nhau là **ngành hàng**, vì vậy đồ án chọn tính ngưỡng theo từng ngành.

**Theo ngành hàng:** Ngưỡng kích cầu (phân vị 0.75 của chi tiêu trong một đơn) khác nhau rất nhiều giữa các ngành, từ 31.90 BRL đến 473.00 BRL, nên một ngưỡng chung cho toàn sàn sẽ không phù hợp:

- **Nhóm ngưỡng thấp** (dưới 70 BRL): `electronics` (31.90), `telephony` (37.99), `drinks` (58.00), `fashion_bags_accessories` (69.00), `books_technical` (69.67). Đây là các ngành đơn nhỏ, chiến dịch nên đặt mức tối thiểu thấp.
- **Nhóm ngưỡng trung bình** (khoảng 100 đến 150 BRL): đa số các ngành lớn như `bed_bath_table` (122.90), `health_beauty` (116.78), `sports_leisure` (128.70), `computers_accessories` (149.00). Nhóm này gần với mức 129.50 BRL của toàn sàn.
- **Nhóm ngưỡng cao** (từ khoảng 190 BRL trở lên): `home_appliances_2` (473.00), `construction_tools_lights` (230.00), `musical_instruments` (219.88), `kitchen_dining_laundry_garden_furniture` (206.50), `office_furniture` (199.99), `air_conditioning` (199.00), `watches_gifts` (189.99). Đây là các ngành hàng giá trị lớn, chiến dịch cần mức tối thiểu cao hơn mới có ý nghĩa.

**Kết luận.** Nên áp dụng ngưỡng kích cầu riêng cho từng ngành thay vì một ngưỡng chung. Ngưỡng trong báo cáo là mức chi tiêu mà 25% đơn của ngành đó vượt qua, dùng làm điểm tham chiếu để đặt mức "mua đủ X được ưu đãi".


## 6. Kiểm chứng

### 6.1. Cách kiểm thử

Nhóm dùng `pytest`, cấu hình trong `pytest.ini`, các file test nằm trong thư mục `tests/`, mỗi lớp nghiệp vụ có một file test riêng (`test_config_loader.py`, `test_data_loader.py`, `test_data_preprocessor.py`, `test_aov_analyzer.py`, `test_data_visualizer.py`). Các nguyên tắc chung:

- **Chỉ dùng dữ liệu giả.** Fixture trong `conftest.py` tạo yaml và csv nhỏ bằng `tmp_path`, test không đọc `data/raw` hay `cau_hinh.yaml` thật, nên chạy nhanh và không phụ thuộc máy người chạy.
- **Mỗi test kiểm một hành vi**, có docstring nói rõ trường hợp đang kiểm tra.
- **Số liệu kỳ vọng tính nhẩm trước từ dữ liệu giả**, rồi so với kết quả của code (ví dụ Net AOV của từng đơn, ngưỡng theo ngành, chiều cao từng cột histogram), thay vì chỉ kiểm tra "code chạy không lỗi".
- **Dùng `@pytest.mark.parametrize`** để một test bao phủ nhiều tình huống cùng dạng (ví dụ thiếu từng key cấu hình).

### 6.2. Các ca kiểm thử đã viết và ca biên được xử lý

**ConfigLoader** (`test_config_loader.py`)

- Hành vi chính: đọc file yaml hợp lệ ra đủ các section; `paths` được đổi thành đường dẫn tuyệt đối tính từ `PROJECT_ROOT` còn các section khác giữ nguyên; `get_section` trả về nội dung section, `get_sections` trả về dict lồng đúng các section được yêu cầu.
- Ca biên: file không tồn tại, đường dẫn trỏ tới thư mục, cú pháp yaml hỏng, nội dung không phải dict (list, chuỗi, số, file rỗng), thiếu từng section chính. Tất cả đều raise `ConfigError`, riêng thiếu section thì thông báo nêu đúng tên section thiếu. Giá trị `False` và `0` được coi là giá trị hợp lệ, không bị xem là rỗng.

**DataLoader** (`test_data_loader.py`)

- Hành vi chính: nạp và ghép đúng 3 bảng, `row_count` và `col_count` khớp với bảng ghép.
- Ca biên về cấu hình: thiếu section hoặc key (`encoding`, `raw_dir`), gọi `nap_du_lieu` khi chưa `apply_config` đều raise `ConfigError`. Nếu `encoding` rỗng (`None`, chuỗi rỗng, list rỗng, dict rỗng) thì dùng bảng mã mặc định và vẫn đọc đúng tiếng Việt có dấu.
- Ca biên về file: thư mục `raw/` không tồn tại, đường dẫn raw là một file, thiếu nhiều file cùng lúc (thông báo nêu cả hai tên), file csv không tồn tại hoặc là thư mục, file rỗng, file có dòng thừa cột, file không phải utf-8 (lỗi của pandas được bọc thành `DataLoadError`), thiếu cột khóa (`DataValidationError` nêu tên các cột thiếu).
- Ca biên về ghép bảng: thiếu cột ghép ở bảng thứ nhất hoặc bảng thứ hai, hai cột khóa lệch kiểu, khóa trùng khi yêu cầu `one_to_one`. Các lỗi này được bọc thành `DataValidationError`.

**DataPreprocessor** (`test_data_preprocessor.py`)

- Hành vi từng bước: chuyển cột ngày sang `datetime`; ngành thiếu thành `unknown`; chỉ giữ đơn `delivered`; dịch tên ngành sang tiếng Anh; bỏ cột không cần thiết; loại outlier giá; lọc tháng và ngành ít đơn.
- Ca biên của từng bước:
  - Chuỗi không phải ngày chuyển thành `NaT`, không làm dừng chương trình.
  - Dòng thiếu ngày giao nhưng đơn chưa `delivered` thì bị bỏ, còn dòng `delivered` được giữ.
  - Ngành không có trong bảng dịch được giữ nguyên tên.
  - Dòng có hai mốc thời gian bằng nhau không bị coi là sai; dòng thiếu ngày nhận hàng thì giữ vì không so sánh được.
  - Bảng không có cột cần bỏ thì bước bỏ cột không lỗi.
  - Outlier tính riêng từng ngành: giá 200 là outlier của ngành giá khoảng 50 nhưng không làm ngành giá khoảng 500 bị loại nhầm.
  - Lọc tháng đếm theo số đơn chứ không theo số dòng (một đơn nhiều sản phẩm vẫn là một đơn), và kiểm tra đúng ở mốc 200 đơn (đủ thì giữ, thiếu một đơn thì bỏ).
  - Ngành dưới 30 đơn và ngành `unknown` đều được gộp vào `other_categories`.
- Xuất file: bảng trung gian và bảng kết quả ghi đúng thư mục, tự tạo thư mục nếu chưa có, nội dung nguyên vẹn. Nếu `save_interim` rỗng hoặc `False` thì không ghi file interim. Chưa `apply_config` thì raise `ConfigError`.
- Toàn tuyến (`lam_sach`): bảng cuối chỉ còn đơn `delivered`, đúng các tháng và ngành kỳ vọng, không còn outlier, không còn cột đã bỏ; bảng đầu vào không bị sửa; có đúng 10 file trung gian trong `interim/`, 1 file trong `processed/` và 10 mục trong `step_log`.

**AOVAnalyzer** (`test_aov_analyzer.py`)

- Hành vi chính: Net AOV của từng đơn bằng tổng `price` của đơn; category spend bằng tổng `price` của đơn trong từng ngành; ngưỡng kích cầu theo ngành đúng với số tính nhẩm; `len` và `[]` trả đúng số ngành và ngưỡng của từng ngành.
- Ca biên về cấu hình: thiếu section hoặc từng key cần thiết, gọi hàm tính khi chưa `apply_config` (`ConfigError`); `threshold_quantile` để trống thì dùng giá trị mặc định.
- Ca biên về dữ liệu: bảng sạch thiếu một trong các cột quan trọng (`PipelineError` nêu tên cột thiếu); chưa nạp bảng sạch mà đã tính; nạp bảng mới thì toàn bộ cache (hai bảng và ngưỡng) bị reset và bảng được lưu dưới dạng bản copy; bảng gom theo (đơn, ngành) thiếu cột khi tính ngưỡng; ngành không tồn tại khi tra `[]` (raise `KeyError`).
- `tong_hop`: tham số `theo` không hợp lệ; xuất đúng file `thong_ke_don.csv` hoặc `thong_ke_don_nganh.csv` và chỉ file được yêu cầu; bảng mô tả luôn có cột ứng với `threshold_quantile` kể cả khi khác 0.25, 0.5, 0.75 (ví dụ 0.9).
- `tra_loi_cau_hoi`: kiểm tra bằng cách đếm số lần gọi hàm tính rằng khi đã có một bảng trong cache thì chỉ tính bảng còn thiếu, và khi chưa có bảng nào thì mỗi bảng được tính đúng một lần.
- `_export_table`: tự tạo thư mục, giữ cả index (vì ngành hàng nằm ở index của bảng mô tả theo ngành).

**DataVisualizer** (`test_data_visualizer.py`)

- Hành vi chính: mỗi biểu đồ được kiểm tra bằng giá trị thật bên trong hình chứ không chỉ kiểm tra là có hình. Ví dụ chiều cao từng cột histogram, các giá trị của đường ECDF, từng ô của heatmap 7 x 24, khoảng giá trị của từng violin, các hộp của boxplot, tổng doanh thu từng tháng.
- Nhận diện bảng: bảng theo đơn và bảng theo (đơn, ngành) được phân biệt đúng; bảng có cả hai cột giá trị thì ưu tiên nhận là bảng theo đơn; bảng lạ thì raise `PipelineError` kèm danh sách cột đang có.
- Ca biên về dữ liệu: cột thời gian ở dạng `datetime` hoặc dạng chuỗi đều tách đúng tháng, thứ, giờ và không sửa bảng gốc; thiếu cột thời gian; thang log tự loại giá trị bằng 0 hoặc âm; heatmap với `aggfunc` không hợp lệ; chỉ có một tháng hoặc một ngành; mọi giá trị bằng nhau; `top_n_categories` lớn hơn số ngành hiện có; ít hơn 3 ngành khi chọn 3 ngành đại diện; bảng màu ngắn hơn số ngành hoặc rỗng.
- Ca biên về cấu hình: thiếu từng key của `visualizer`, `analysis`, `paths`; nạp cấu hình lần hai thay được cấu hình cũ; tên cột lấy từ config chứ không viết cứng (đổi tên cột trong config thì nhận diện, tách thời gian và vẽ vẫn đúng).
- Lưu ảnh: tự tạo thư mục lồng nhau; file PNG ghi ra đọc lại được; truyền đúng định dạng và `dpi` cấu hình cho `savefig`; figure luôn được đóng kể cả khi ghi file lỗi hoặc thư mục bị chặn bởi một file.
- `ve_bieu_do`: chưa cấu hình thì raise `ConfigError` và không tạo thư mục; thư mục ra là mặc định, `Path` hoặc chuỗi đều được; trả về đúng danh sách đường dẫn theo đúng thứ tự đăng ký; không làm thay đổi bảng đầu vào; không để sót figure đang mở.


## 7. Giới hạn của kết quả

- **Phạm vi thời gian:** dữ liệu chỉ có từ 2016-2018 nên chưa đủ để khẳng định tính mùa vụ lặp lại hằng năm.
- **Đơn bị loại:** chỉ phân tích đơn `delivered`; các đơn hủy hoặc chưa giao không nằm trong kết quả. Các tháng dưới 200 đơn và ngành dưới 30 đơn bị loại hoặc gộp nên không có ngưỡng riêng.
- **Ngưỡng kích cầu chỉ là mô tả:** phân vị 0.75 của category spend cho biết mức chi tiêu thực tế của nhóm khách chi nhiều, không chứng minh rằng chiến dịch kích cầu ở ngưỡng đó sẽ hiệu quả. Dữ liệu không có thông tin khuyến mãi và đồ án không bao gồm thử nghiệm A/B để kiểm chứng mức độ hiệu quả của chiến dịch
- **Chưa so sánh các cách chọn ngưỡng:** mới dùng phân vị; chưa thử các phương pháp khác.
- **Không có dữ liệu ngoài:** chưa xét lễ hội, tỷ giá, hay chiến dịch của sàn trong cùng giai đoạn.
- **Hệ thống bị ràng buộc cao**: codebase hiện tại chỉ tập trung tối ưu cho bộ dữ liệu hiện tại, các thao tác làm sạch chỉ tối ưu cho bộ dữ liệu hiện tại. Nếu đưa vào dữ liệu khác, hay dữ liệu tăng lên nhiều lần, có thể phát sinh các khuyết thiếu dữ liệu mới khiến kết quả có thể sai lệch

## 8. Phân công và lịch sử làm việc

**Phân công:**

| MSSV | Họ tên | Công việc | Module và lớp phụ trách | Số commit |
|------|--------|-----------|-------------------------|-----------|
| 24280019 | Phạm Long Nhật Phong | Viết module nạp cấu hình và trực quan hóa | config_loader.py: ConfigLoader, Configurable; data_visualizer.py: DataVisualizer | 39 |
| 24280008 | Nguyễn Phước Bình | Viết module nạp dữ liệu và phân tích dữ liệu | data_loader.py: DataLoader; aov_analyzer.py: AOVAnalyzer | 32 |
| 24110143 | Đoàn Vũ Minh Đức | Viết module làm sạch dữ liệu và module điều phối pipeline | data_preprocessor.py: DataPreprocessor; data_pipeline.py: DataPipeline | 11 |
| 24280024 | Bùi Duy Tấn | Thiết kế lớp, làm EDA, kiểm duyệt code, viết test, viết báo cáo | Thiết kế kiến trúc toàn bộ lớp; review toàn bộ module; các module test trong thư mục tests/; exceptions.py: PipelineError, ConfigError, DataLoadError, DataValidationError, file khao_sat_ban_dau.ipynb | 82 |

**Lịch sử làm việc:** xem trên Github của nhóm
