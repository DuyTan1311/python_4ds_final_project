# Từ điển dữ liệu

## 1. Nguồn dữ liệu thô:

- Link nguồn
[Brazilian E-Commerce Public Dataset by Olist, Kaggle]:
https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce

- Tải xuống được 3 tệp .csv, bao gồm:

| Tệp | Số dòng | &times; | cột | Khoá thuộc tính | Nội dung tệp |
|-|-:|-|-|-|-|
| raw/olist_orders_dataset.csv | 99.441 | &times; | 8 | `order_id` | Đơn hàng |
| raw/olist_order_items_dataset.csv | 112.650 | &times; | 7 | `order_id`, `order_item_id` | Món trong đơn
| raw/olist_products_dataset.csv | 32.951 | &times; | 9 | `product_id` | Sản phẩm

## 2. Làm sạch dữ liệu:

### 2.1. Luồng dữ liệu:

- Giai đoạn 1: Khởi động cấu hình qua `config_loader.py`
  - Đầu vào: `cau_hinh.yaml`
  - Đầu ra: đường dẫn các thư mục

- Giai đoạn 2: Nạp dữ liệu qua `data_loader.py`
  - Đầu vào: 3 tệp trong `raw/`
    - Gộp `orders` + `order_items` theo khoá `order_id`.
    - Gộp tiếp với `products` theo khoá `product_id`. Mỗi dòng là 1 món trong 1 đơn.
    - 775 đơn không có món nào nên bị loại khi gộp.
  - Đầu ra: bảng gộp <!-- Thêm DÒNG &times; CỘT -->

- Giai đoạn 3: Làm sạch bằng `data_preprocessor.py`
  - Đầu vào: bảng gộp + bảng dịch tên ngành trong `external/`
    - Đi qua 9 bước của DataPreprocessor
  - Đầu ra: `processed/df.csv` <!-- Thêm DÒNG &times; CỘT -->

### 2.2. Xử lý khuyết tật dữ liệu:

- Dữ liệu khuyết thiếu:
  - `product_category_name`: 1.603 ô -> 0. Gán `unknown`, sau gộp vào `other_categories`
  - `order_delivered_customer_date`: 2.454 ô. Bỏ 2.446 dòng đơn chưa giao, cột bị bỏ sau đó
- Dữ liệu lỗi định dạng:
  - 6 cột ngày đọc vào dạng chuỗi, đổi sang kiểu ngày giờ bằng `pd.to_datetime`
  - Ô sai định dạng sẽ thành NaT; khi kiểm tra thì không có ô nào sai
- Danh mục chưa chuẩn hoá:
  - `product_category_name`: từ  73 ngành tiếng Bồ Đào Nha -> 60 ngành tiếng Anh + `other_categories`
  - Dịch qua bảng trong `external/`, gộp các ngành dưới 30 đơn
- Xử lý thêm:
  - Trạng thái: `order_status`
  , từ 7 trạng thái -> chỉ 1 trạng thái (`delivered`)
  - Bỏ các dòng theo điều kiện:
    - Thời gian bị ngược
    - Giá trị ngoại lai (IQR, k = 1,5)
    - Tháng quá ít đơn (dưới 200 đơn)

## 3. Nơi lưu trữ dữ liệu:

- Sơ đồ tệp dữ liệu data/:

~~~
data/
|-- raw/
|   |-- olist_orders_dataset.csv
|   |-- olist_order_items_dataset.csv
|   `-- olist_products_dataset.csv 
|-- external/
|   `-- product_category_name_translation.csv
|-- interim/
|   `--
`-- processed/
    `-- df.csv
~~~

- Bao gồm:
  - `raw/`: 3 tệp thô tải từ Kaggle, chỉ đọc, không sửa.
  - `external/`: bảng dịch tên ngành từ tiếng Bồ Đào Nha sang tiếng Anh <!-- THÊM DÒNG &times; CỘT -->, lấy từ Kaggle.
  - `interim/`: bảng trung gian do code sinh ra.
  - `processed/`: `df.csv` là bảng đã làm sạch <!-- Thêm DÒNG &times; CỘT -->, dùng cho phân tích.

## 4. Mô tả dữ liệu:

### 4.1. Bảng dịch: `product_category_name_translation.csv`

- 71 dòng &times; 2 cột, mỗi dòng là một ngành hàng.
    - `product_category_name`: tên ngành tiếng Bồ Đào Nha, ví dụ 'beleza_saude'.
    - `product_category_name_english`: tên ngành tiếng Anh tương ứng, ví dụ 'health_beauty'.
- Tệp có BOM

### 4.2. Bảng gộp: `df.csv`

| Cột | Ý nghĩa | Đơn vị | Miền giá trị |
|-|-|-|-|
| `order_id` | Mã đơn | - | chuỗi 32 ký tự |
| `customer_id` | Mã khách của đơn | - | chuỗi 32 ký tự |
| `order_status` | Trạng thái đơn | - | 'delivered' |
| `order_purchase_timestamp` | Lúc đặt mua | ngày giờ | 2016 đến 2018 |
| `order_item_id` | Món thứ mấy trong đơn | món | số nguyên từ 1 |
| `product_id` | Mã sản phẩm | - | chuỗi 32 ký tự |
| `price` | Giá 1 món, chưa tính ship | R$ (tiền Brazil) | số dương |
| `product_category_name` | Ngành hàng, tiếng Anh | - | tên ngành, ví dụ 'housewares' |



