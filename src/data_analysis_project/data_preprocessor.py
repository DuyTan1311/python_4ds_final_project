from pathlib import Path
from typing import Any, Callable
import logging

import pandas as pd

from .config_loader import Configurable
from .exceptions import ConfigError, PipelineError

logger = logging.getLogger(__name__)

class DataPreprocessor(Configurable):
    """Class làm sạch dữ liệu thô: nhận một DataFrame, trả về một DataFrame đã sạch."""

    CONFIG_SECTIONS: tuple[str, ...] = ("preprocess", "paths")
    REQUIRED_NON_EMPTY_COLUMNS: tuple[str, ...] = (
        "order_id", "price", "order_purchase_timestamp", "order_status",
    ) # các cột không được phép toàn giá trị NaN, cái này sẽ bỏ vào yaml sau

    _raw: pd.DataFrame | None # dataframe raw
    _current: pd.DataFrame | None # dataframe đang được xử lý
    _step_log: list[dict[str, Any]] # danh sách lưu log mỗi lần chạy một bước làm sạch

    # TODO: thêm thuộc tính này, cái này để đếm số dòng được xử lý theo từng loại ở lam_sach gần nhất
    # danh sách này có bốn khóa: "gia_tri_thieu", "ban_ghi_trung", "kieu_sai", "danh_muc_chuan_hoa"
    #_processed_counts: dict[str, int]
    _processed_counts: dict[str, int]
    # -- thuộc tính nạp từ config

    # check export_interim chạy được hay không bằng đặc tính này
    _save_interim: bool | None # flag bật/tắt ghi file csv trung gian, được nạp vào bằng apply_config
    _default_save_interim: bool = False
    
    _paths: dict[str, Path] # các đường dẫn thư mục, được nạp vào bằng apply_config

    def __init__(self) -> None:
        """Khởi tạo _config, _raw, _current về None, _step_log về danh sách rỗng.
        Cấu hình được đưa vào sau, qua apply_config do DataPipeline gọi."""
        self._config,self._raw,self._current=None,None,None
        self._step_log=[]
        # TODO: khởi tạo _processed_counts thành dict rỗng
        self._processed_counts = {"gia_tri_thieu": 0,
                                  "ban_ghi_trung": 0,
                                  "kieu_sai": 0,
                                  "danh_muc_chuan_hoa": 0}
        self._is_configured = False
        self._save_interim = None
        self._paths = {}

    def apply_config(self, config: dict[str, dict[str, Any]]) -> None: # nhằm apply cau_hinh.yaml
        """Nhận một dict chứa các section mà class cần và gán nó vào các thuộc tính cần thiết"""
        self.check_key(["preprocess", "paths"], config)
        self.check_key(["external_dir", "interim_dir", "processed_dir"], config["paths"])
        self.check_key(["save_interim"], config["preprocess"])
        
        self._save_interim=config["preprocess"]["save_interim"]
        self._paths={
            "external_dir": config["paths"]["external_dir"],
            "interim_dir": config["paths"]["interim_dir"],
            "processed_dir": config["paths"]["processed_dir"]
        }
        
        self._is_configured=True

    @property
    def raw_dataframe(self) -> pd.DataFrame | None:
        """thuộc tính read only, bên ngoài có thể gọi vào để xem dataframe raw nhưng không thể sửa"""
        if self._raw is None: 
            raise PipelineError # check nếu chưa có bảng thô thì cần làm sạch bằng lam_sach trước
        return self._raw.copy()

    @property
    def step_log(self) -> list[dict[str, Any]]:
        """thuộc tính trả về một bản copy của _step_log"""
        return self._step_log.copy()

    def lam_sach(self, df: pd.DataFrame) -> pd.DataFrame:
        """API public, DataPipeline chỉ cần gọi hàm này để làm sạch toàn bộ dữ liệu thô, 
        clean_data chỉ cần gọi hàm _run_step để có thể đi qua các bước làm sạch, 
        sau bước cuối cùng thì gọi _export_processed để lưu kết quả"""
        # lưu ý: không được dùng _raw để thao tác, ở bước đầu tiên của quy trình làm sạch, luôn phải copy thành một dataframe khác rồi lưu vào _current
        self._raw = df.copy()                  # cất bảng gốc
        self._current = self.raw_dataframe     # raw_dataframe trả về _raw.copy() → bảng KHÁC
        self._step_log=[] # reset về rỗng khi bắt đầu làm sạch

        # TODO: reset _processed_counts về dict đủ bốn khóa với mỗi khóa có value bằng 0
        self._processed_counts = {"gia_tri_thieu": 0,
                                  "ban_ghi_trung": 0,
                                  "kieu_sai": 0,
                                  "danh_muc_chuan_hoa": 0}
        logger.info("Bắt đầu làm sạch: %d dòng, %d cột", *df.shape)
        self._check_required_columns(df) # check xem các cột quan trọng có toàn NaN không trước khi làm sạch

        steps=[
            ("_drop_duplicates", self._drop_duplicates),
            ("_convert_datetime", self._convert_datetime),
            ("_handle_missing_values", self._handle_missing_values),
            ("_filter_order_status", self._filter_order_status),
            ("_normalize_categories", self._normalize_categories),
            ("_fix_time_logic", self._fix_time_logic),
            ("_drop_columns", self._drop_columns),
            ("_remove_price_outliers", self._remove_price_outliers),
            ("_filter_months", self._filter_months),
            ("_filter_categories", self._filter_categories),
        ]
        for name,function in steps:
            self._current=self._run_step(name,function,self._current)
        # TODO: thêm một dòng if check xem bảng sau làm sạch có rỗng không (bằng hàm is_empty_table trong Configurable),
        # nếu true thì là có rỗng và raise PipelineError
        if Configurable.is_empty_table(self._current):
            raise PipelineError("Bảng rỗng sau khi làm sạch")

        logger.info(
            "Làm sạch xong: vào %d dòng, ra %d dòng",
            self._step_log[0]["before"]["so_dong"],
            self._step_log[-1]["after"]["so_dong"],
        )
        
        self._export_processed(self._current,"df.csv")
        return self._current.copy()
    
    def thong_ke_lam_sach(self, truoc: pd.DataFrame, sau: pd.DataFrame) -> dict[str, int]:
        """API Public, nhận dataframe trước và sau làm sạch của lần lam_sach gần nhất,
        trả về số dòng được xử lý ở mỗi loại: gia_tri_thieu, ban_ghi_trung, kieu_sai, danh_muc_chuan_hoa."""
        # raise PipelineError nếu _processed_counts rỗng (chưa chạy lam_sach)
        if not self._processed_counts:
            raise PipelineError("DataPreprocessor chưa chạy làm sạch")
        # raise PipelineError nếu len(truoc) != len(_raw) hoặc len(sau) != len(_current)
        if len(truoc)!=len(self._raw) or len(sau)!=len(self._current):
            raise PipelineError("Số dòng của df raw và current không đồng nhất với df đưa vào thong_ke_lam_sach")
        # trả về bản copy của _processed_counts
        return self._processed_counts.copy()

    def _check_required_columns(self, df: pd.DataFrame) -> None:
        """Raise PipelineError nếu có cột bắt buộc nào toàn giá trị thiếu (NaN)."""
        if df.empty:
            return  # bảng rỗng đã có kiểm tra riêng, tránh báo nhầm "toàn NaN"
        all_nan_columns = [
            column for column in self.REQUIRED_NON_EMPTY_COLUMNS
            if df[column].isna().all()
        ]
        if all_nan_columns:
            raise PipelineError(
                f"Các cột bắt buộc toàn giá trị thiếu: {', '.join(all_nan_columns)}"
            )
    
    def _drop_duplicates(self, df: pd.DataFrame) -> pd.DataFrame:
        """hàm loại bỏ các dòng trùng lặp hoàn toàn"""
        # chỉ xét các dòng trùng bằng df.duplicated()
        df_row_duplicated = df.duplicated()
        # ghi số dòng trùng vào _processed_counts["ban_ghi_trung"] (nhớ ép kiểu sang int)
        self._processed_counts["ban_ghi_trung"] += int(sum(df_row_duplicated))
        # trả về df đã bỏ các dòng trùng
        df=df.drop(df[df_row_duplicated].index)
        return df.copy()

    def _convert_datetime(self, df: pd.DataFrame) -> pd.DataFrame:
        """hàm chuyển cột ngày giờ từ kiểu string sang datetime"""
        # TODO: thêm phần đếm số dòng có ít nhất một ô của cột ngày không rỗng nhưng bị ép thành NaT sau khi chuyển datetime,
        # ghi vào _processed_counts["kieu_sai"] (nhớ ép kiểu sang int)
        cac_cot_ngay=[
            # sau data_loader
            # dựa trên olist_orders_dataset.csv
            "order_purchase_timestamp",
            "order_approved_at",
            "order_delivered_carrier_date",
            "order_delivered_customer_date",
            "order_estimated_delivery_date",
            # dựa trên olist_order_items_dataset.csv 
            "shipping_limit_date",
        ]
        
        col_df_included=[col for col in cac_cot_ngay if col in df.columns]
        df_TF_khong_rong=df[col_df_included].notna()
        
        for col in col_df_included:
            df[col]=pd.to_datetime(df[col], errors="coerce")
            
        df_TF_chua_NaT_after=df[col_df_included].isna()
        df_TF_chua_NaT=df_TF_khong_rong & df_TF_chua_NaT_after
        cot_TF_theo_dong=df_TF_chua_NaT.any(axis=1)
        self._processed_counts["kieu_sai"]+=int(cot_TF_theo_dong.sum())# đếm ở đây
        
        return df

    def _handle_missing_values(self, df: pd.DataFrame) -> pd.DataFrame:
        """hàm xử lý các giá trị NaN"""
        # với cột product_category_name, gán nhãn 'unknown' cho các giá trị NaN
        # với giá trị NaN ở cột order_delivered_customer_data, chỉ lọc lấy các dòng có order_status là 'delivered', các dòng khác bỏ
        # TODO: đếm số dòng được xử lý vì có giá trị NaN (tức các dòng bị bỏ đi hoặc các dòng có gán nhãn unknown),
        # chú ý không đếm trùng, ghi vào _processed_counts["gia_tri_thieu"] (ép kiểu sang int)
        col_TF_gia_tri_thieu=df["product_category_name"].isna()  # phải lấy trước khi fillna
        col_TF_bi_xoa=df["order_delivered_customer_date"].isna() & ~(df["order_status"]=="delivered")  # [SỬA] tính trước, dùng cho cả đếm lẫn xóa
        self._processed_counts["gia_tri_thieu"] += int((col_TF_gia_tri_thieu | col_TF_bi_xoa).sum())  # [SỬA] hợp hai điều kiện, không đếm trùng
        
        df["product_category_name"] = df["product_category_name"].fillna("unknown")
        df = df.drop(df[col_TF_bi_xoa].index)  # [SỬA] dùng mặt nạ đã tính ở trên
        return df

    def _normalize_categories(self, df: pd.DataFrame) -> pd.DataFrame:
        """hàm chuẩn hóa tên các danh mục ngành hàng"""
        # danh mục ngành hàng đang ở tiếng Bồ Đào Nha, 
        # cần chuyển sang tiếng Anh thông qua bảng product_category_nam_translation.csv ở thư mục external
        # TODO: đếm số dòng có tên ngành thực sự bị đổi sau khi dịch (vì sẽ có dòng không thể dịch được nên không tính dòng đó ),
        # ghi vào _processed_counts["danh_muc_chuan_hoa"] (ép kiểu sang int)
        path = Path(self._paths["external_dir"])/"product_category_name_translation.csv"
        categories = pd.read_csv(path,encoding="utf-8-sig")
        dict_from_P_to_Eng = dict(zip(categories.iloc[:,0], categories.iloc[:,1]))
        col_before_translating=df["product_category_name"].copy()
        df["product_category_name"]=df["product_category_name"].replace(dict_from_P_to_Eng)
        col_TF_translated = df["product_category_name"]!=col_before_translating
        self._processed_counts["danh_muc_chuan_hoa"] += int(col_TF_translated.sum()) # đếm ở đây
        return df
        

    def _fix_time_logic(self, df: pd.DataFrame) -> pd.DataFrame:
        """hàm sửa các lỗi logic về thời gian"""
        # có vài dòng có thời gian giao cho bên vận chuyển trước thời gian duyệt đơn, bỏ mấy dòng này đi (1)
        # có vài dòng có thời gian khách nhận hàng trước thời gian giao cho bên vận chuyển, mấy dòng này cũng bỏ luôn (2)
        duyet=df["order_approved_at"]
        giao_vc=df["order_delivered_carrier_date"]
        khach_nhan=df["order_delivered_customer_date"]
        df=df.drop(df[(giao_vc<duyet) | (khach_nhan < giao_vc)].index)
        return df

    def _remove_price_outliers(self, df: pd.DataFrame) -> pd.DataFrame:
        """hàm loại bỏ outlier khỏi cột giá tiền"""
        # có một số sản phẩm có giá tiền quá lớn, có thể loại bỏ outlier bằng IQR
        # nhớ loại bỏ theo ngành hàng (categories) nha, không phải trên toàn tập dữ liệu đâu
        k=1.5 # giả sử hệ số kéo dài
        q1=df.groupby("product_category_name")["price"].transform("quantile",0.25)
        q3=df.groupby("product_category_name")["price"].transform("quantile",0.75)
        iqr=q3-q1
        can_duoi=q1-k*iqr
        can_tren=q3+k*iqr
        outliers=(df["price"]<can_duoi) | (df["price"]>can_tren)
        df=df.drop(df[outliers].index)
        return df

    #hai hàm filter sử dụng số lần khách đặt hàng, dựa trên thời gian từ "order_purchase_timestamp"
    def _filter_months(self, df: pd.DataFrame) -> pd.DataFrame:
        """hàm xử lý các tháng có số đơn hàng quá thấp"""
        # có các tháng có số đơn hàng quá thấp (< 200 đơn), cần bỏ luôn các đơn thuộc tháng này để tránh nhiễu
        low_orders=200 # giả sử các tháng có số đơn hàng quá thấp hơn low_orders đơn
        thang=df["order_purchase_timestamp"].dt.to_period("M")
        so_don=df.groupby(thang)["order_id"].nunique() # đếm đơn mỗi tháng
        thang_du=so_don[so_don >= low_orders].index
        df=df[thang.isin(thang_du)]
        return df

    def _filter_categories(self, df: pd.DataFrame) -> pd.DataFrame:
        """hàm xử lý các ngành hàng có số đơn hàng quá thấp"""
        # có một số ngành hàng với số đơn quá ít, gộp danh mục các ngành đó lại thành 'other_categories', kể cả mục 'unknown' ở trên cũng gộp vào đây
        df=df.copy() # đè lên
        nganh = df["product_category_name"]
        so_don = df.groupby("product_category_name")["order_id"].nunique()   # số đơn mỗi ngành
        gop = nganh.isin(so_don[so_don < 200].index) | (nganh == "unknown")
        df.loc[gop, "product_category_name"]="other_categories"
        return df

    def _filter_order_status(self, df: pd.DataFrame) -> pd.DataFrame:
        """hàm lọc các đơn hàng theo trạng thái đơn"""
        # chỉ giữ lại các dòng có order_status là 'delivered', các dòng khác bỏ
        is_delivered=df["order_status"]=="delivered"
        df=df[is_delivered]
        return df

    def _drop_columns(self, df: pd.DataFrame) -> pd.DataFrame:
        """hàm bỏ các cột không cần thiết cho bài toán"""
        # danh sách các cột cần bỏ
        cols_to_drop = [
            'seller_id', 'freight_value',
            'product_name_lenght', 'product_name_length',
            'product_description_lenght', 'product_description_length',
            'product_photos_qty', 'product_weight_g',
            'product_length_cm', 'product_height_cm', 'product_width_cm',
            'order_approved_at',
            'order_delivered_carrier_date', 'order_delivered_customer_date',
            'order_estimated_delivery_date', 'shipping_limit_date',
        ]
        df=df.drop(columns=cols_to_drop, errors="ignore")
        return df
    
    def _run_step(
        self,
        name: str,
        step: Callable[[pd.DataFrame], pd.DataFrame],
        df: pd.DataFrame,
    ) -> pd.DataFrame:
        """hàm thực thi đúng 1 bước làm sạch bất kỳ được truyền vào và ghi log vào _step_log, 
        xuất file csv trung gian ra thư mục interim"""
        
        describe_before_step=self.describe(df) # phương thức describe(df) làm ở dưới
        after_step=step(df)
        describe_after_step=self.describe(after_step)
        #append log vào _step_log:
        self._step_log.append({
            "step": name,
            #thông số df, trước và sau chạy step lọc
            "before": describe_before_step, 
            "after": describe_after_step
        })
        buoc = self._step_log[-1]
        logger.info("Bước %s: vào %d dòng, ra %d dòng",
                    buoc["step"], buoc["before"]["so_dong"], buoc["after"]["so_dong"])
        self._export_interim(after_step, f"{len(self._step_log):02d}_{name.lstrip('_')}.csv")
        return after_step
    
    def _export_interim(self, df: pd.DataFrame, file_name: str) -> None:
        """hàm xuất dataframe trung gian sang thư mục interim dưới dạng file csv, 
        tên file được truyền vào từ tham số đầu vào"""
        if not self._is_configured: 
            raise ConfigError('DataPreprocessor chua nap cau hinh') # check nếu chưa nạp cấu hình thì cần nạp qua apply_config trước
        save_interim = self._save_interim
        if save_interim in self.MISSING_VALUES:
            save_interim = self._default_save_interim
        if not save_interim:
            return 
        path=Path(self._paths["interim_dir"])
        path.mkdir(parents=True, exist_ok=True)
        df.to_csv(path/file_name, index=False)

    def _export_processed(self, df: pd.DataFrame, file_name: str) -> None:
        """hàm xuất dataframe đã làm sạch hoàn chỉnh (sau bước cuối cùng) sang thư mục processed dưới dạng file csv, 
        tên file được truyền vào từ tham số đầu vào"""
        if not self._is_configured: 
            raise ConfigError('DataPreprocessor chua nap cau hinh') # check nếu chưa nạp cấu hình thì cần nạp qua apply_config trước
        
        path=Path(self._paths["processed_dir"])
        path.mkdir(parents=True, exist_ok=True)
        df.to_csv(path/file_name, index=False)
        logger.info("Đã lưu bảng đã làm sạch: %s (%d dòng)", path/file_name, len(df))

    @staticmethod
    def describe(df: pd.DataFrame) -> dict[str, int]:
        """Trả về thông số của dataframe: số dòng, số cột, số ô NaN (dùng để ghi log trước/sau mỗi bước)."""
        bang_thieu = df.isna()
        thieu_moi_cot = bang_thieu.sum()
        tong_thieu = thieu_moi_cot.sum()
        return {
            "so_dong": len(df),
            "so_cot": len(df.columns),
            "so_o_thieu": int(tong_thieu)
        }
