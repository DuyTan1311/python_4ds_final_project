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

## 2. Mô tả dữ liệu:

### 2.1. Bảng dịch: `product_category_name_translation.csv`

- 71 dòng &times; 2 cột, mỗi dòng là một ngành hàng.
    - `product_category_name`: tên ngành tiếng Bồ Đào Nha, ví dụ 'beleza_saude'.
    - `product_category_name_english`: tên ngành tiếng Anh tương ứng, ví dụ 'health_beauty'.
- Tệp có BOM

### 2.2. Bảng gộp: `df.csv`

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



