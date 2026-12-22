"""Các dữ kiện có kiểu và luật kiểm tra điều kiện hành vi giao thông."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Fact:
    label: str
    yes: str = ""
    no: str = ""
    unit: str = ""


@dataclass(frozen=True)
class Check:
    key: str
    expected: bool | tuple[float, float, bool, bool]
    exception: bool = False


@dataclass(frozen=True)
class Rule:
    terms: str
    checks: tuple[Check | tuple[Check, ...], ...]


def flag(key: str, expected: bool = True, *, exception: bool = False) -> Check:
    return Check(key, expected, exception)


def interval(
    key: str, low: float, high: float, *, left: bool = True, right: bool = True
) -> Check:
    return Check(key, (low, high, left, right))


# Mệnh đề IF trong workbook -> dữ kiện có kiểu và từ khóa truy vấn.
MOTION_CONDITIONS = {
    "Người lái lùi xe trong hầm đường bộ.": ("lui_ham", "lùi xe trong hầm | lùi trong hầm"),
    "Người lái quay đầu xe trong hầm đường bộ.": ("quay_ham", "quay đầu xe trong hầm | quay đầu trong hầm"),
    "Người lái quay đầu xe trên đường cao tốc.": ("quay_cao_toc", "quay đầu xe trên đường cao tốc | quay đầu trên cao tốc"),
}

FACTS = {
    "lui_ham": Fact("Người lái lùi xe trong hầm đường bộ?", r"lui (?:xe )?trong ham duong bo"),
    "quay_ham": Fact("Người lái quay đầu xe trong hầm đường bộ?", r"quay dau (?:xe )?trong ham duong bo"),
    "quay_cao_toc": Fact("Người lái quay đầu xe trên đường cao tốc?", r"quay dau (?:xe )?tren (?:duong )?cao toc"),
    "tuoi_chu_the": Fact("Người đang được hỏi bao nhiêu tuổi tại thời điểm xảy ra hành vi?", unit="tuổi"),
    "nguoi_dieu_khien_cho_di": Fact("Người điều khiển giao thông có ra hiệu cho đúng hướng xe của bạn đi?"),
    "chu_phuong_tien": Fact(
        "Người đang lái có đồng thời là chủ phương tiện không?",
        r"toi la chu (xe|phuong tien)|xe dung ten toi|chu (xe|phuong tien) truc tiep (lai|dieu khien)",
        r"(toi )?khong phai (la )?chu (xe|phuong tien)|xe (di )?muon|toi muon xe|xe thue",
    ),
    "tai_nan": Fact(
        "Hành vi có gây tai nạn giao thông không?",
        r"(gay(?: ra)?|dan den) tai nan",
        r"(khong|chua|chang) (gay|dan den|xay ra|co) tai nan",
    ),
    "dai_tai_xe": Fact("Người lái không thắt dây đai khi ô tô đang chạy trên đường?",
        r"(?:lai (?:xe|o to)|dieu khien o to)(?: tren duong)? (?:ma |nhung |va |toi )*(?:khong|quen) (?:that|cai) day|"
        r"(tai xe|nguoi lai) khong (that|cai) day.{0,25}(dang chay|tren duong)"),
    "dai_khach": Fact("Ô tô đang chạy và có người được chở không thắt dây?",
        r"(dang chay|dang di).{0,65}(hanh khach|nguoi ngoi|nguoi duoc cho).{0,25}khong (that|cai) day|"
        r"(hanh khach|nguoi ngoi|nguoi duoc cho).{0,25}khong (that|cai) day.{0,65}(dang chay|dang di)"),
    "ghe_co_day": Fact("Vị trí của người được chở có trang bị dây đai?",
        r"ghe co (day|trang bi day)|vi tri co (day|trang bi day)", r"(ghe|vi tri) khong co day"),
    "tuoi_tre": Fact("Trẻ bao nhiêu tuổi?", unit="tuổi"),
    "chieu_cao": Fact("Trẻ cao bao nhiêu mét?", unit="m"),
    "cung_hang": Fact("Trẻ ngồi cùng hàng ghế với người lái?",
        r"ngoi (cung hang|ghe truoc|canh (tai xe|nguoi lai))",
        r"ngoi (ghe sau|hang sau|(?:o )?phia sau|sau)|(?:ngoi )?o ghe sau"),
    "mot_hang": Fact("Ô tô chỉ có một hàng ghế?",
        r"(chi )?co (1|mot) hang ghe", r"(co )?(2|hai|3|ba|nhieu) hang ghe"),
    "thieu_thiet_bi": Fact("Trẻ không dùng thiết bị an toàn phù hợp?",
        r"(khong (dung|su dung|co)|thieu) (thiet bi an toan|ghe an toan|ghe tre em|ghe tre nho)",
        r"(co|dang|da) (dung|su dung) (thiet bi an toan|ghe an toan)"),
    "kinh_doanh": Fact("Đây là ô tô kinh doanh vận tải hành khách?",
        r"(xe|o to) (kinh doanh van tai hanh khach|taxi)|\btaxi\b",
        r"(o to|xe) (gia dinh|ca nhan|nha toi|nha minh|khong kinh doanh van tai hanh khach)"),
    "vuot_toc_do": Fact("Xe chạy cao hơn giới hạn bao nhiêu km/h?", unit="km/h"),
    "vi_pham_den": Fact("Người lái có vi phạm hiệu lệnh đèn tín hiệu đang áp dụng?",
        r"vuot den do|khong dung (khi|luc|theo)?\s*den do|"
        r"khong chap hanh (hieu lenh )?(cua )?den tin hieu|"
        r"(?:cot )?den (?:da )?(?:bat|ra lenh) dung (?:ma|nhung) (?:toi|nguoi lai|tai xe) "
        r"(?:van|cu) (?:chay |di )?qua|"
        r"(qua|vuot) (giao lo|nga tu|nga ba) (?:luc|khi) den (?:da |dang )?do|"
        r"(qua|vuot) vach dung.{0,35}den do.{0,20}yeu cau dung",
        r"(khong|chua) vuot den do|da dung (truoc vach|khi den do)|den do (khong|chua) yeu cau dung|"
        r"(?:cot )?den (?:da )?(?:bat|ra lenh) dung (?:ma|nhung) toi (?:khong|chua) (?:chay |di )?qua"),
    "chuyen_lan_sat": Fact("Khi chuyển làn, xe không bảo đảm khoảng cách an toàn với xe khác?",
        r"(chuyen|doi) lan (duong )?.{0,15}(qua sat|khong (bao dam|dam bao|giu) khoang cach)|tat dau khi doi lan"),
    "cao_toc": Fact("Hành vi xảy ra trên đường cao tốc?",
        r"(tren|vao|len|cua) (duong )?cao toc",
        r"(ngoai|khong (phai|tren)) (duong )?cao toc|tren duong (pho|noi do|thuong)"),
    "khong_xi_nhan": Fact("Khi rẽ, người lái không bật hoặc không duy trì tín hiệu báo rẽ?",
        r"(re|chuyen huong).{0,20}(?:khong |quen )(bat )?(xi nhan|bao re|co tin hieu)|quen bat den bao re"),
    "duong_cong": Fact("Xe chỉ đi theo hướng cong của đoạn đường ở nơi không giao nhau cùng mức?",
        r"di theo (huong cong|doan (duong )?cong).{0,30}khong giao nhau",
        r"(?:re|chuyen huong)(?: trai| phai)? (o |tai )?(nga tu|nga ba|nut giao)|(?:nga tu|nga ba|nut giao).{0,20}(?:re|chuyen huong)"),
    "do_cam": Fact("Xe đang đỗ tại nơi có biển cấm đỗ hoặc cấm cả dừng và đỗ đang áp dụng?",
        r"(do|dau) (xe )?(duoi bien cam do|(o |tai )?(cho|noi) (co bien )?cam do|"
        r".{0,20}bien cam (do|dung (xe )?va do))"),
    "ham": Fact("Hành vi xảy ra trong hầm đường bộ?",
        r"(trong|vao) ham( duong bo)?|di ham", r"ngoai ham|khong (o )?trong ham|tren duong (pho|noi do|thuong)"),
    "un_tac": Fact("Việc đỗ xe có gây ùn tắc giao thông?",
        r"(gay|dan den) (un tac|ket xe|tac duong)", r"khong (gay|dan den) (un tac|ket xe|tac duong)"),
    "cua_khong_an_toan": Fact("Người lái mở cửa hoặc để cửa mở không bảo đảm an toàn?",
        r"(mo cua|de cua mo).{0,20}(bat can|khong quan sat|khong (bao dam|dam bao) an toan)"),
    "lai_xe_tren_duong": Fact("Người được đo có điều khiển phương tiện trên đường?",
        r"(lai|chay|dieu khien) (xe )?(o to|oto|xe hoi|mo to|moto|xe may|gan may|dap(?: may| dien)?|"
        r"may chuyen dung|tai|taxi)|(?:toi|nguoi lai) di (mo to|xe (?:dap|gan may|may))",
        r"khong (lai|dieu khien) (xe|o to|mo to)|(?:toi )?chi ngoi ghe phu"),
    "con_khi": Fact("Nồng độ cồn trong khí thở là bao nhiêu mg/L?", unit="mg/L"),
    "con_mau": Fact("Nồng độ cồn trong máu là bao nhiêu mg/100 mL?", unit="mg/100 mL"),
    "quay_dau": Fact("Người lái có quay đầu xe?",
        r"quay (dau|xe)", r"khong quay (dau|xe)"),
    "uu_tien": Fact("Đây là xe ưu tiên đang đi làm nhiệm vụ thuộc ngoại lệ của điều khoản?",
        r"xe uu tien (dang )?(di )?lam nhiem vu",
        r"khong (phai (?:la )?xe uu tien|dang lam nhiem vu)|(?:xe|o to|mo to) (ca nhan|gia dinh|thong thuong)|khong thuoc (?:dien|nhom) (?:xe )?uu tien"),
    "khong_nhuong_vuot": Fact("Có xe xin vượt, đủ điều kiện an toàn để nhường, nhưng người lái không nhường?",
        r"(co xe xin vuot|xe sau xin vuot).{0,65}du dieu kien an toan.{0,45}khong nhuong"),
    "lan_khan_cap": Fact("Ô tô đang chạy ở làn dừng khẩn cấp hoặc phần lề của cao tốc?",
        r"(chay|di|luu thong|lai o to) (?:xe )?(o |tren |vao )?(lan (dung (xe )?)?khan cap|(phan )?le (duong )?cao toc)"),
    "di_via_he": Fact("Người lái điều khiển ô tô đi trên vỉa hè?",
        r"(chay|di|leo) (o to )?(tren |qua |len )?(via he|he pho)"),
    "vao_nha": Fact("Xe chỉ đi qua vỉa hè để vào nhà hoặc cơ quan?",
        r"(qua|len) via he de vao (nha|co quan)",
        r"khong (phai )?(de )?vao (nha|co quan)|di doc via he"),
    "mu_nguoi_lai": Fact("Chính người lái không đội mũ phù hợp hoặc không cài quai đúng khi tham gia giao thông?",
        r"(nguoi lai|tai xe|(toi )?(lai|chay|di|dieu khien) (mo to|xe gan may|xe may|xe))"
        r"( (ma|nhung))? (khong doi (mu|non)|quen cai quai|khong cai quai|cai quai sai)"),
    "so_khach": Fact("Có bao nhiêu người được chở, không tính người lái?", unit="người"),
    "ngoai_le_cho": Fact("Có chở người bệnh đi cấp cứu, trẻ dưới 12 tuổi, người già yếu, người khuyết tật hoặc người bị áp giải?",
        r"(nguoi benh|benh nhan) di cap cuu|tre (em )?duoi 12 tuoi|"
        r"tre (em )?([0-9]|1[01]) tuoi|nguoi gia yeu|nguoi khuyet tat|ap giai",
        r"khong thuoc ngoai le|ca hai (deu )?la nguoi truong thanh khoe manh"),
    "dien_thoai": Fact("Người lái vừa cầm tay vừa sử dụng điện thoại hoặc thiết bị điện tử trong lúc điều khiển xe?",
        r"vua (chay|lai)( xe)? vua (bam|goi|cam va su dung) dien thoai|"
        r"(cam dien thoai (de )?(goi|bam)|cam (tay )?va su dung (dien thoai|thiet bi dien tu)) "
        r"(khi|trong luc) (lai|dieu khien|xe dang chay)"),
    "nguoc_chieu": Fact("Người lái đi ngược chiều trên đường một chiều hoặc đường có biển cấm đi ngược chiều?",
        r"(di|chay|luu thong|lai) nguoc (chieu )?(?:tren |vao |o )?(?:doan |tuyen )?(duong mot chieu|duong co bien cam di nguoc chieu)"),
    "vao_cao_toc": Fact("Người lái đưa xe vào đường cao tốc?",
        r"(di|chay|dua xe|lai xe|xe may|mo to).{0,18}(vao|len) (duong )?cao toc"),
    "bao_tri": Fact("Xe đang phục vụ quản lý hoặc bảo trì đường cao tốc?",
        r"xe (phuc vu )?(quan ly|bao tri) (duong )?cao toc",
        r"khong (phai xe|phuc vu) (quan ly|bao tri)|xe (ca nhan|gia dinh|thong thuong)"),
    "den_gan": Fact("Xe chạy trong hầm mà không dùng đèn chiếu gần?",
        r"(di|trong|qua|vao) ham.{0,42}khong (bat|dung|su dung) den (cot|chieu (sang )?gan)|"
        r"khong (bat|dung|su dung) den (cot|chieu (sang )?gan).{0,42}(trong|qua|vao) ham"),
    "bam_coi": Fact("Người lái có sử dụng còi?", r"(bam|bop|su dung) coi"),
    "gio": Fact("Bấm còi vào giờ nào? Nhập giờ theo số thập phân, chẳng hạn 23,5 cho 23:30.", unit="giờ"),
    "khu_cam_coi": Fact("Đó là khu đông dân cư hoặc khu vực cơ sở khám, chữa bệnh?",
        r"khu (dong )?dan cu|khu vuc (benh vien|co so kham)|truoc benh vien"),
    "coi_lien_tuc": Fact("Hành vi có thuộc trường hợp bấm còi hoặc rú ga liên tục?",
        r"(coi|ru ga|net po) lien tuc", r"(coi|bam) (dung |chi )?(1|mot) lan|khong (bam|bop) coi lien tuc"),
    "khong_nhuong_nhanh": Fact("Từ đường nhánh hoặc không ưu tiên ra đường chính hoặc ưu tiên mà không thực hiện nghĩa vụ giảm tốc/dừng và nhường đường?",
        r"tu (hem|duong nhanh|duong khong uu tien) ra (duong lon|duong chinh|duong uu tien).{0,40}khong (nhuong|giam toc)"),
    "so_xe_ngang": Fact("Có tổng cộng bao nhiêu xe chạy dàn hàng ngang?", unit="xe"),
    "dung_o": Fact("Người lái đang chở người ngồi trên xe và người được chở đang sử dụng ô/dù?",
        r"(nguoi ngoi sau|hanh khach) (dang )?(che|dung|su dung) (o|du)|cho nguoi (dang )?(che|dung|su dung) (o|du)"),
    "lang_lach": Fact("Người lái lạng lách hoặc đánh võng trên đường bộ?",
        r"lang lach|danh vong", r"khong (lang lach|danh vong)"),
    "tai_pham": Fact("Đây có phải trường hợp tái phạm?", r"tai pham", r"khong tai pham|lan dau (vi pham|bi xu phat)"),
    "tu_choi_do": Fact("Người lái không chấp hành yêu cầu kiểm tra nồng độ cồn?",
        r"tu choi (thoi|do|kiem tra) (nong do )?con|khong (chap hanh|chiu) (yeu cau )?(thoi|do|kiem tra) (nong do )?con",
        r"(khong|chua) tu choi (thoi|do|kiem tra) (nong do )?con|(?:da |van )?chap hanh (yeu cau )?thoi con"),
    "nguoi_cong_vu": Fact("Yêu cầu kiểm tra hợp lệ do người thi hành công vụ đưa ra?",
        r"(csgt|canh sat giao thong|nguoi thi hanh cong vu).{0,20}yeu cau|"
        r"yeu cau.{0,55}(csgt|canh sat giao thong|nguoi thi hanh cong vu)"),
    "buong_tay": Fact("Người lái buông cả hai tay khi đang điều khiển xe?",
        r"(dang |vua )?(lai|chay|di|dieu khien) (xe( may| gan may| dap(?: may| dien)?)?|mo to) (ma |thi |vua )?"
        r"(buong|tha) (ca )?(2|hai) tay|"
        r"(buong|tha) (ca )?(2|hai) tay( lai)? (khi|luc|trong luc) (dang )?(lai|chay|dieu khien)"),
    "tuoi_lai": Fact("Người điều khiển bao nhiêu tuổi tại thời điểm vi phạm?", unit="tuổi"),
    "bao_hiem": Fact("Người lái thiếu chứng nhận bảo hiểm bắt buộc còn hiệu lực, hoặc chứng nhận đã hết hạn?",
        r"bao hiem.{0,35}het han|khong (co|mua) (chung nhan )?bao hiem bat buoc",
        r"co (chung nhan )?bao hiem.{0,30}(con hieu luc|con han)|chi (quen|khong) mang (theo )?bao hiem"),
}

NO_CRASH = flag("tai_nan", False)
SIGNAL_TERMS = (
    "vượt đèn đỏ | đèn tín hiệu | qua vạch dừng | đèn đã đỏ | đèn đang đỏ | "
    "không dừng đèn đỏ | đèn bắt dừng | đèn đã ra lệnh dừng | đèn ra lệnh dừng"
)

ALCOHOL_CASES = {
    "GT-6-6-C": 0, "OT11": 1, "GT-6-11-A": 2,
    "GT-7-6-A": 0, "GT-7-8-B": 1, "GT-7-9-D": 2,
    "GT-8-6-C": 0, "GT-8-7-A": 1, "GT-8-9-A": 2,
    "GT-9-1-P": 0, "GT-9-3-D": 1, "GT-9-4-B": 2,
}
ALCOHOL_TERMS = "nồng độ cồn | đo cồn | thổi cồn | mg/l | mg/lít | mg/1 lít | mg/100 ml | mg/100ml"
ALCOHOL_REFUSAL_CASES = {"GT-6-11-B", "XM12", "GT-8-9-B", "GT-9-4-C"}
ALCOHOL_REFUSAL_TERMS = (
    "từ chối thổi cồn | từ chối đo cồn | từ chối kiểm tra nồng độ cồn | "
    "không chịu thổi cồn | không chịu thổi nồng độ cồn | "
    "không chấp hành yêu cầu kiểm tra nồng độ cồn | không chấp hành yêu cầu thổi nồng độ cồn"
)


def alcohol_checks(band: int) -> tuple[Check, Check]:
    breath = (0, 0.25, 0.40, float("inf"))
    blood = (0, 50, 80, float("inf"))
    return (
        interval("con_khi", breath[band], breath[band + 1], left=False, right=band != 2),
        interval("con_mau", blood[band], blood[band + 1], left=False, right=band != 2),
    )

RULES = {
    "OT01": Rule("không thắt dây an toàn | không cài dây an toàn | quên thắt dây an toàn | quên cài dây an toàn", (flag("dai_tai_xe"),)),
    "OT02": Rule("chở người không thắt dây | hành khách không thắt dây", (flag("dai_khach"), flag("ghe_co_day"))),
    "OT03": Rule("ghế trước | cùng hàng ghế với người lái | ngồi cạnh tài xế", (
        interval("tuoi_tre", 0, 10, right=False), interval("chieu_cao", 0, 1.35, left=False, right=False),
        flag("cung_hang"), flag("mot_hang", False, exception=True),
    )),
    "OT04": Rule("không dùng thiết bị an toàn | không sử dụng thiết bị an toàn | không có ghế an toàn | "
                 "không dùng ghế trẻ em | không dùng ghế an toàn | không có ghế trẻ em | "
                 "thiếu thiết bị an toàn | thiếu ghế an toàn", (
        interval("tuoi_tre", 0, 10, right=False), interval("chieu_cao", 0, 1.35, left=False, right=False),
        flag("thieu_thiet_bi"), flag("kinh_doanh", False, exception=True),
    )),
    "OT05": Rule("quá tốc độ | vượt tốc độ | đoạn giới hạn | đoạn đường giới hạn", (
        interval("vuot_toc_do", 10, 20), NO_CRASH,
    )),
    "OT06": Rule(SIGNAL_TERMS + " | đèn đỏ", (flag("vi_pham_den"), NO_CRASH)),
    "OT07": Rule("chuyển làn | đổi làn", (flag("chuyen_lan_sat"), flag("cao_toc", False), NO_CRASH)),
    "OT08": Rule("không bật xi nhan | quên bật xi nhan | rẽ không báo", (
        flag("khong_xi_nhan"), flag("duong_cong", False, exception=True), NO_CRASH,
    )),
    "OT09": Rule("biển cấm đỗ | chỗ cấm đỗ | biển cấm dừng và đỗ", (
        flag("do_cam"), flag("ham", False), flag("cao_toc", False), flag("un_tac", False), NO_CRASH,
    )),
    "OT10": Rule("mở cửa xe | để cửa xe mở", (flag("cua_khong_an_toan"), NO_CRASH)),
    "OT12": Rule("quay đầu | quay xe", (flag("quay_dau"), flag("cao_toc"), flag("uu_tien", False, exception=True))),
    "OT13": Rule("xe xin vượt | xe sau xin vượt", (flag("khong_nhuong_vuot"), NO_CRASH)),
    "OT14": Rule("làn khẩn cấp | làn dừng xe khẩn cấp | lề cao tốc", (
        flag("lan_khan_cap"), flag("cao_toc"), NO_CRASH,
    )),
    "OT15": Rule("vỉa hè | hè phố", (flag("di_via_he"), flag("vao_nha", False, exception=True))),
    "XM01": Rule("không đội mũ | không cài quai | cài quai sai | không đội nón bảo hiểm", (flag("mu_nguoi_lai"),)),
    "XM02": Rule("chở hai người | chở 2 người | kẹp ba | chở ba người", (
        interval("so_khach", 2, 2), flag("ngoai_le_cho", False, exception=True), NO_CRASH,
    )),
    "XM03": Rule("cầm điện thoại | bấm điện thoại | sử dụng điện thoại", (flag("dien_thoai"), NO_CRASH)),
    "XM04": Rule("ngược chiều | ngược đường một chiều", (
        flag("nguoc_chieu"), flag("cao_toc", False), flag("uu_tien", False, exception=True), NO_CRASH,
    )),
    "XM05": Rule("vào cao tốc | lên cao tốc | vào đường cao tốc", (
        flag("vao_cao_toc"), flag("bao_tri", False, exception=True), NO_CRASH,
    )),
    "XM06": Rule("đèn cốt | đèn chiếu gần | đèn chiếu sáng gần", (flag("den_gan"), NO_CRASH)),
    "XM07": Rule("bấm còi | bóp còi", (
        flag("bam_coi"), (interval("gio", 22, 24, right=False), interval("gio", 0, 5, right=False)),
        flag("khu_cam_coi"), flag("uu_tien", False, exception=True), flag("coi_lien_tuc", False), NO_CRASH,
    )),
    "XM08": Rule("từ hẻm | từ đường nhánh | từ đường không ưu tiên", (flag("khong_nhuong_nhanh"), NO_CRASH)),
    "XM09": Rule("dàn hàng ngang | chạy dàn hàng | đi ngang hàng", (
        interval("so_xe_ngang", 3, float("inf"), right=False), NO_CRASH,
    )),
    "XM10": Rule("che dù | che ô | dùng ô | dùng dù", (flag("dung_o"), NO_CRASH)),
    "XM11": Rule("lạng lách | đánh võng", (flag("lang_lach"), flag("tai_pham", False), NO_CRASH)),
    "XM13": Rule("buông hai tay | buông cả hai tay | thả hai tay lái", (flag("buong_tay"),)),
    "XM14": Rule("tuổi chạy mô tô | tuổi lái mô tô | tuổi điều khiển mô tô | đủ tuổi lái", (
        interval("tuoi_lai", 16, 18, right=False),
    )),
    "XM15": Rule("bảo hiểm bắt buộc | bảo hiểm xe máy | bảo hiểm mô tô", (flag("bao_hiem"),)),
}



# Điều kiện đã tách từ workbook. Không suy ra một fact chỉ vì alias khớp.
FACTS.update({
    "duoi_toi_thieu": Fact("Đang chạy chậm hơn tốc độ tối thiểu quy định trên đoạn đường này?",
        r"(?:chay|di) (?:cham hon|duoi|thap hon) (?:muc )?(?:toc do )?toi thieu (?:quy dinh|cho phep|tren bien)"),
    "thieu_den": Fact("Xe đang chạy nhưng thiếu đèn chiếu sáng?",
        r"(?:dang chay|dang lai|chay xe|lai xe).{0,30}(?:khong bat|khong dung du) den chieu sang"),
    "khong_bat_den": Fact("Xe đang chạy không bật đèn chiếu sáng?",
        r"(?:dang chay|dang lai|chay xe|lai xe).{0,30}khong bat den chieu sang"),
    "vuot_cam": Fact("Vượt xe tại nơi có biển cấm vượt áp dụng cho xe này?",
        r"vuot (?:mot )?xe.{0,24}bien cam vuot (?:ap dung cho|doi voi) (?:xe|loai xe) (?:toi|nay|minh)"),
    "nhuong_nguoc": Fact("Khi rẽ, không nhường xe ngược chiều có quyền đi trước?",
        r"(?:re|chuyen huong).{0,20}khong nhuong (?:duong )?(?:cho )?xe nguoc chieu co quyen di truoc"),
    "nhuong_bo": Fact("Khi rẽ, không nhường người đang qua đường tại vạch dành cho họ?",
        r"(?:re|chuyen huong).{0,20}khong nhuong (?:duong )?(?:cho )?nguoi di bo dang (?:qua|sang) (?:duong )?(?:tai|tren) vach"),
    "chat_cam": Fact("Người đang lái xe trên đường có ma túy hoặc chất kích thích bị cấm trong cơ thể?",
        r"(?:lai|dieu khien).{0,22}tren duong.{0,30}(?:trong )?co the co (?:ma tuy|chat kich thich bi cam)"),
    "keo_khac": Fact("Người điều khiển đang dùng xe kéo theo một xe khác?",
        r"(?:dung|lai|dieu khien) (?:mo to|xe gan may|xe dap|xe tho so) (?:de )?keo (?:theo )?(?:mot )?xe khac"),
    "mot_banh": Fact("Đang điều khiển xe chạy chỉ bằng một bánh?",
        r"(?:chay|di) (?:chi )?(?:bang|tren) (?:mot|1) banh|boc dau (?:xe )?chay bang (?:mot|1) banh"),
    "hai_banh": Fact("Đây là xe hai bánh?",r"(?:xe|mo to|gan may) (?:hai|2) banh",r"(?:xe|mo to) (?:ba|3) banh"),
    "bao_re": Fact("Xe chuyển hướng mà không báo trước?",
        r"(?:re|chuyen huong).{0,12}khong (?:phat tin hieu |co tin hieu )?bao truoc"),
    "sai_phan": Fact("Đi ngoài phần đường quy định cho xe của mình?",
        r"(?:di|chay) (?:sai phan duong|ngoai phan duong (?:quy dinh|danh cho))"),
    "vuot_phai": Fact("Vượt bên phải xe khác trong trường hợp không được phép?",
        r"vuot (?:ve )?ben phai xe khac (?:trai quy dinh|khi khong duoc phep)"),
    "do_cau": Fact("Đỗ xe trên cầu gây cản trở lưu thông?",
        r"do (?:xe )?tren cau (?:lam |gay )can tro (?:luu thong|giao thong)"),
    "qua_sai": Fact("Người đi bộ qua đường tại nơi không được phép?",
        r"(?:bang |di )?(?:qua|sang) duong (?:tai |o )?(?:noi|cho) (?:cam|khong duoc phep) (?:qua|sang)"),
    "bam_xe": Fact("Người đi bộ bám vào xe đang chạy?",
        r"(?:di bo|di bo tren duong).{0,15}(?:du|bam) (?:vao )?(?:xe|o to|mo to) dang chay"),
    "cong_kenh": Fact("Người đi bộ mang vật cồng kềnh gây cản trở giao thông?",
        r"(?:mang|vac) (?:vat|do|hang) cong kenh (?:gay|lam) can tro giao thong"),
    "phoi_lua": Fact("Dùng phần đường bộ để phơi thóc hoặc lúa?",
        r"phoi (?:thoc|lua) (?:tren|giua|o) (?:mat |long |phan )?duong(?: bo)?"),
    "che_bien": Fact("Đặt đồ vật làm che khuất biển báo hoặc đèn tín hiệu?",
        r"(?:de|dat) (?:do vat|do|vat dung) (?:lam )?che khuat (?:bien bao|den tin hieu)"),
    "ngoi_duong": Fact("Nằm hoặc ngồi trên đường bộ làm cản trở giao thông?",
        r"(?:nam|ngoi) (?:tren|giua) (?:long )?duong (?:bo )?(?:lam|gay) can tro giao thong"),
    "qua_han_thang": Fact("GPLX của tài xế đã hết hạn bao nhiêu tháng?", unit="tháng"),
    "vuot_buong": Fact("Vượt số người được phép trong buồng lái?",
        r"(?:cho|co) qua so nguoi (?:duoc phep|quy dinh) trong buong lai"),
    "bam_ngoai": Fact("Người lái để người khác nằm, ngồi hoặc đu bám bên ngoài ô tô đang chạy?",
        r"de nguoi khac (?:nam|ngoi|du bam) (?:ben )?ngoai (?:xe|o to) dang chay"),
})


def register(ids, terms, *checks):
    for code in ids.split():
        if code in RULES:
            raise ValueError(code)
        RULES[code] = Rule(terms, checks)


register("GT-6-2-B", "trong buồng lái", flag("vuot_buong"))
register("GT-6-3-N GT-8-4-B", RULES["XM06"].terms, flag("den_gan"))
register("GT-6-3-O GT-7-1-K GT-8-3-Đ", "tốc độ tối thiểu | dưới mức tối thiểu", flag("duoi_toi_thieu"))
register("GT-6-5-A", "biển cấm vượt", flag("vuot_cam"), NO_CRASH)
register("GT-6-5-H GT-9-1-H", RULES["XM03"].terms + " | ô tô dùng điện thoại", flag("dien_thoai"))
register("GT-6-5-M GT-7-5-C GT-8-5-E", "nhường xe ngược chiều | nhường đường cho xe ngược chiều", flag("nhuong_nguoc"))
register("GT-6-5-P", "đu bám bên ngoài | ngồi ngoài xe", flag("bam_ngoai"))
register("GT-6-11-C GT-7-9-E GT-8-9-C", "cơ thể có ma túy | chất kích thích bị cấm", flag("chat_cam"))
register("GT-6-12", RULES["XM11"].terms, flag("lang_lach"), flag("tai_pham",False), NO_CRASH)
register("GT-6-13", RULES["XM11"].terms, flag("lang_lach"), flag("tai_nan"))
register("GT-6-14 GT-7-11-C", RULES["XM11"].terms, flag("lang_lach"), flag("tai_pham"))
register("GT-7-3-B", "chở ba người | chở 3 người | chở 4 người | chở ba hành khách | chở 3 hành khách | chở từ ba người", interval("so_khach",3,float("inf"),right=False))
register("GT-7-3-G GT-9-2-C", "kéo theo xe khác | kéo xe khác | kéo theo một xe khác", flag("keo_khac"))
register("GT-7-5-B GT-8-5-Đ", "nhường người đi bộ | nhường đường cho người đi bộ", flag("nhuong_bo"))
register("GT-7-11-B", "chạy bằng một bánh | chạy chỉ bằng một bánh | bốc đầu", flag("mot_banh"),flag("hai_banh"))
register("GT-8-6-E", RULES["OT14"].terms, flag("lan_khan_cap"), flag("cao_toc"))
register("GT-9-1-A", "sai phần đường | ngoài phần đường",flag("sai_phan"))
register("GT-9-1-B", "không báo trước | không phát tín hiệu báo trước",flag("bao_re"))
register("GT-9-1-D", "vượt bên phải",flag("vuot_phai"))
register("GT-9-1-G", RULES["XM09"].terms,interval("so_xe_ngang",3,float("inf"),right=False))
register("GT-9-1-K", "đỗ xe trên cầu | đỗ trên cầu",flag("do_cau"))
register("GT-9-2-A", RULES["XM13"].terms, flag("buong_tay"))
register("GT-9-3-A", RULES["XM11"].terms, flag("lang_lach"))
register("GT-9-3-B", "chạy bằng một bánh | chạy chỉ bằng một bánh",flag("mot_banh"))
register("GT-9-3-C", RULES["XM04"].terms, flag("nguoc_chieu"))
register("GT-10-1-A", "qua đường tại nơi | sang đường tại nơi | qua đường ở chỗ",flag("qua_sai"))
register("GT-10-1-B", SIGNAL_TERMS,flag("vi_pham_den"),flag("cao_toc",False))
register("GT-10-2-B", "vật cồng kềnh | đồ cồng kềnh",flag("cong_kenh"))
register("GT-10-2-C", "bám vào xe | đu vào xe",flag("bam_xe"))
register("GT-11-1-Đ", RULES["XM09"].terms,interval("so_xe_ngang",2,float("inf"),right=False))
register("GT-12-2-A", "ngồi trên đường | nằm giữa đường", flag("ngoi_duong"))
register("GT-12-2-G", "phơi thóc | phơi lúa",flag("phoi_lua"))
register("GT-12-3", "che khuất biển báo | che khuất đèn tín hiệu",flag("che_bien"))
register("GT-18-8-A", "gplx hết hạn | bằng lái hết hạn | giấy phép lái xe hết hạn",
         interval("qua_han_thang",0,12,left=False,right=False))
register("GT-18-9-A", RULES["GT-18-8-A"].terms,interval("qua_han_thang",12,float("inf"),right=False))

NIGHT = (interval("gio",18,24,right=False), interval("gio",0,6,right=False))
register("GT-6-3-G GT-8-3-C", "không bật đèn chiếu sáng | không dùng đủ đèn chiếu sáng",
         flag("thieu_den"), flag("ham", False), NIGHT)
register("GT-7-1-G", "không bật đèn chiếu sáng", flag("khong_bat_den"), flag("ham", False), NIGHT)

# Các điều kiện từ workbook được dùng chung theo phương tiện. Alias chỉ truy xuất.
# Điều kiện về chủ phương tiện vẫn phải được kiểm tra độc lập với tình trạng xe.
OPERATING = flag("dang_van_hanh")
NOT_OWNER = flag("chu_phuong_tien", False, exception=True)
FACTS.update({
    "dang_van_hanh": Fact("Người được hỏi đang điều khiển xe tham gia giao thông?",
        r"(?:toi |minh |dang |khi |luc )?(?:lai|chay|dieu khien|di) (?:chiec )?(?:xe (?:o to|hoi|gan may|may chuyen dung|tho so|dap|may|tai)|o to|oto|mo to|moto)|"
        r"(?:xe|o to|mo to) dang (?:luu thong|tham gia giao thong|chay tren duong)",
        r"khong (?:he )?(?:lai|chay|dieu khien|di) (?:xe|o to|mo to)|(?:xe|o to|mo to) (?:dang )?(?:do trong gara|do trong nha|khong luu thong)|chi (?:la hanh khach|ngoi sau|ngoi ghe phu)"),
    "can_bien_so": Fact("Xe thuộc loại bắt buộc gắn biển số?",
        r"(?:xe|loai xe) (?:nay )?(?:thuoc loai )?(?:bat buoc |phai )(?:gan|co) bien so"),
    "khong_bien": Fact("Không gắn biển số nào trên xe?",
        r"(?:khong gan|khong co) (?:bat ky )?bien so nao|khong gan ca hai bien so"),
    "sai_bien": Fact("Biển số đang gắn khác chứng nhận đăng ký xe?",
        r"(?:gan )?bien so (?:xe )?(?:khong khop|khong dung|khac)(?: voi)? (?:giay |chung nhan )?(?:dang ky|ca vet)",
        r"bien so (?:xe )?(?:da )?(?:khop|dung) (?:voi )?(?:giay )?dang ky"),
    "che_bien_so": Fact("Biển số bị che hoặc bị làm mất khả năng nhận diện?",
        r"che (?:lap |kin |mat )bien so|bien so (?:xe )?bi che(?: lap| kin| mat)?|lam mat kha nang nhan dien bien so",
        r"bien so (?:xe )?khong bi che|khong che bien so"),
    "guong_trai": Fact("Gương chiếu hậu bên trái bị thiếu hoặc mất tác dụng?",
        r"(?:khong co|thieu|mat|khong lap) guong (?:chieu hau )?(?:ben )?trai|guong (?:chieu hau )?(?:ben )?trai (?:hong|mat tac dung|khong con tac dung)",
        r"guong (?:chieu hau )?(?:ben )?trai (?:van tot|van hoat dong)"),
    "hong_den_bao": Fact("Thiếu hoặc hỏng đèn tín hiệu của xe?",
        r"(?:thieu|khong co) den tin hieu (?:cua xe|tren xe)|den (?:xi nhan|tin hieu cua xe) (?:bi hong|khong hoat dong)"),
    "den_sau": Fact("Lắp đèn chiếu sáng hướng về phía sau xe?",
        r"lap (?:them )?den chieu sang (?:huong )?ve phia sau"),
    "loi_phanh": Fact("Phanh bị thiếu, không hoạt động hoặc không đạt chuẩn kỹ thuật?",
        r"(?:thieu|khong co) (?:phanh|thang xe|he thong ham)|(?:phanh|he thong ham) (?:khong hoat dong|mat tac dung|khong dat (?:tieu )?chuan ky thuat)"),
    "giam_khoi": Fact("Thiếu bộ phận giảm thanh hoặc giảm khói, hay không đạt quy chuẩn tương ứng?",
        r"(?:thieu|khong co) (?:bo phan |bo )?giam (?:thanh|khoi)|giam (?:thanh|khoi) khong dat quy chuan"),
    "thieu_coi": Fact("Xe thiếu còi hoặc còi không có tác dụng?",
        r"(?:xe|o to) (?:thieu|khong co) coi|coi (?:xe )?(?:mat tac dung|khong (?:con tac dung|hoat dong))"),
    "coi_to": Fact("Lắp hoặc dùng còi vượt âm lượng cho phép?",
        r"(?:lap|dung|su dung) coi (?:co )?(?:am luong vuot|vuot am luong) (?:muc )?cho phep"),
    "coi_sai_chuan": Fact("Dùng còi không đáp ứng quy chuẩn kỹ thuật?",
        r"(?:dung|su dung) coi (?:khong dat|khong dung|sai) quy chuan ky thuat"),
    "lop_sai": Fact("Kích cỡ lốp sai so với yêu cầu kỹ thuật?",
        r"lop (?:xe )?(?:sai|khong dung) (?:kich co|kich thuoc) (?:so voi )?(?:thiet ke|yeu cau ky thuat|quy dinh)"),
    "loi_lai": Fact("Hệ thống chuyển hướng không đạt tiêu chuẩn an toàn kỹ thuật?",
        r"he thong (?:lai|chuyen huong) khong (?:dat|dap ung) (?:tieu )?chuan (?:an toan )?ky thuat"),
    "qua_tuyen_tam": Fact("Xe đăng ký tạm thời hoạt động vượt tuyến, phạm vi hoặc thời hạn cho phép?",
        r"dang ky tam thoi.{0,18}(?:vuot|qua|ngoai) (?:tuyen|pham vi|thoi han) (?:duoc )?cho phep"),
    "ngoai_pham_vi": Fact("Đang điều khiển xe ngoài phạm vi được quy định cho xe?",
        r"(?:chay|hoat dong|luu thong) ngoai pham vi (?:duoc phep|quy dinh)"),
    "kinh_thiet_ke": Fact("Thiết kế của ô tô có kính chắn gió?", r"thiet ke (?:xe )?co kinh chan gio"),
    "mat_kinh": Fact("Thiếu kính chắn gió hoặc kính đã vỡ mất tác dụng?",
        r"(?:thieu|khong co) kinh chan gio|kinh chan gio (?:da )?vo (?:khong con|mat) tac dung"),
    "bo_phan_sai": Fact("Bộ phận chuyên dùng lắp sai vị trí hoặc không bảo đảm an toàn khi di chuyển?",
        r"(?:lap bo phan chuyen dung sai vi tri|bo phan chuyen dung lap sai vi tri)"),
    "san_xuat_sai": Fact("Xe được sản xuất hoặc lắp ráp trái quy định?",
        r"(?:san xuat|lap rap) trai quy dinh"),
    "cai_tao_sai": Fact("Xe được sản xuất, lắp ráp hoặc cải tạo trái quy định?",
        r"(?:san xuat|lap rap|cai tao) trai quy dinh"),
    "cho_roi": Fact("Đang chở vật liệu xây dựng, đất đá, phế thải hoặc hàng rời?",
        r"cho (?:vat lieu xay dung|dat da|phe thai|hang roi)"),
    "thieu_che": Fact("Hàng không được che đậy theo quy định?",
        r"khong (?:duoc )?che day|khong phu bat", r"da che day dung quy dinh"),
    "keo_bun": Fact("Kéo bùn, đất, cát hoặc phế thải ra đường gây mất an toàn giao thông?",
        r"keo (?:bun|dat|cat|bun dat|phe thai) ra duong (?:bo )?gay mat an toan giao thong"),
    "do_thai": Fact("Đổ phế thải hoặc vật liệu trái phép ra đường phố?",
        r"do (?:trai phep (?:phe thai|vat lieu)|(?:phe thai|vat lieu) trai phep) ra duong pho"),
    "ve_sinh": Fact("Lưu thông trong đô thị khi xe không đáp ứng yêu cầu vệ sinh?",
        r"trong do thi.{0,25}khong (?:dam bao|bao dam|dap ung yeu cau) ve sinh"),
    "bao_hiem_bb": Fact("Thiếu chứng nhận bảo hiểm bắt buộc trách nhiệm dân sự còn hiệu lực?",
        r"(?:khong co|chua mua|khong mua) (?:giay |chung nhan )?bao hiem (?:bat buoc|trach nhiem dan su bat buoc)|"
        r"bao hiem (?:bat buoc|trach nhiem dan su bat buoc) (?:da )?het han",
        r"(?:chi )?(?:quen|khong) mang (?:theo )?(?:giay |chung nhan )?bao hiem|bao hiem bat buoc (?:van )?con (?:han|hieu luc)"),
    "thieu_chung_chi": Fact("Thiếu bằng hoặc chứng chỉ điều khiển xe máy chuyên dùng theo quy định?",
        r"khong co (?:bang|chung chi) dieu khien xe may chuyen dung"),
    "qua_kiem_thang": Fact("Đã quá hạn tem hoặc giấy kiểm định bao nhiêu tháng?",unit="tháng"),
    "pha_di_bo": Fact("Vẫn bật đèn chiếu xa khi gặp người đi bộ đang qua đường?",
        r"bat den (?:pha|chieu xa) (?:khi|luc) (?:gap |co )?nguoi di bo dang (?:qua|sang) duong"),
    "lenh_csgt": Fact("Người lái không tuân theo hiệu lệnh hoặc hướng dẫn của người điều khiển giao thông?",
        r"khong (?:chap hanh|tuan theo|nghe) (?:hieu lenh|huong dan) (?:cua )?(?:csgt|canh sat giao thong|nguoi dieu khien giao thong)"),
})

def vehicle_rule(ids, terms, *keys, owner=False):
    checks = (OPERATING, *(flag(k) for k in keys))
    register(ids, terms, *checks, *((NOT_OWNER,) if owner else ()))


vehicle_rule("GT-13-1", "kính chắn gió", "kinh_thiet_ke", "mat_kinh")
vehicle_rule("GT-13-2-B", "thiếu còi | không có còi | còi mất tác dụng | còi không hoạt động", "thieu_coi")
vehicle_rule("GT-13-2-C GT-14-2-D", "giảm thanh | giảm khói", "giam_khoi")
vehicle_rule("GT-13-3-B", "hệ thống lái | hệ thống chuyển hướng","loi_lai")
vehicle_rule("GT-13-3-C", "lốp sai | lốp xe sai | lốp không đúng","lop_sai")
vehicle_rule("GT-13-5-B GT-14-1-D GT-16-1-B",
             "thiếu phanh | không có phanh | phanh không hoạt động | phanh mất tác dụng | hệ thống hãm | phanh không đạt","loi_phanh")
vehicle_rule("GT-13-5-D", "còi vượt âm lượng | còi có âm lượng vượt | còi âm lượng vượt","coi_to")
vehicle_rule("GT-13-7-A", "đăng ký tạm thời", "qua_tuyen_tam",owner=True)
vehicle_rule("GT-13-7-B GT-16-1-A","không gắn biển số | không có biển số nào","can_bien_so","khong_bien",owner=True)
vehicle_rule("GT-13-8-A GT-14-3-A GT-16-2-D","biển số không khớp | biển số không đúng | biển số khác","sai_bien",owner=True)
vehicle_rule("GT-13-8-B GT-14-3-B","che biển số | che kín biển số | biển số bị che | che lấp biển số","che_bien_so")
vehicle_rule("GT-13-9-B","sản xuất trái quy định | lắp ráp trái quy định","san_xuat_sai",owner=True)
vehicle_rule("GT-14-1-A","gương trái | gương bên trái | gương chiếu hậu trái | gương chiếu hậu bên trái","guong_trai")
vehicle_rule("GT-14-1-B","đèn xi nhan bị hỏng | đèn xi nhan không hoạt động | đèn tín hiệu của xe","hong_den_bao")
vehicle_rule("GT-14-1-Đ","đèn chiếu sáng hướng về phía sau | đèn chiếu sáng về phía sau","den_sau")
vehicle_rule("GT-14-2-Đ","còi sai quy chuẩn | còi không đạt quy chuẩn","coi_sai_chuan")
vehicle_rule("GT-16-1-C","bộ phận chuyên dùng","bo_phan_sai")
vehicle_rule("GT-16-2-A","ngoài phạm vi được phép | ngoài phạm vi quy định","ngoai_pham_vi",owner=True)
vehicle_rule("GT-16-3","sản xuất trái quy định | lắp ráp trái quy định | cải tạo trái quy định","cai_tao_sai")
vehicle_rule("GT-17-1","yêu cầu vệ sinh | không đảm bảo vệ sinh | không bảo đảm vệ sinh","ve_sinh")
vehicle_rule("GT-17-2-A","chở vật liệu xây dựng | chở đất đá | chở hàng rời | chở phế thải","cho_roi","thieu_che")
vehicle_rule("GT-17-2-B","kéo bùn | kéo đất | kéo cát | kéo phế thải","keo_bun")
vehicle_rule("GT-17-4","đổ trái phép | đổ phế thải | đổ vật liệu","do_thai")
vehicle_rule("GT-18-4-C GT-19-1","bảo hiểm bắt buộc | bảo hiểm trách nhiệm dân sự bắt buộc","bao_hiem_bb")
vehicle_rule("GT-19-2","chứng chỉ điều khiển xe máy chuyên dùng | bằng điều khiển xe máy chuyên dùng","thieu_chung_chi")
register("GT-6-3-B","đèn pha khi gặp | đèn chiếu xa khi gặp | bật đèn pha gặp người qua đường",
         flag("pha_di_bo"),flag("uu_tien",False,exception=True))
vehicle_rule("GT-6-9-C","không nghe hiệu lệnh | không tuân theo hiệu lệnh | không chấp hành hiệu lệnh của csgt","lenh_csgt")

INSPECTION_TERMS = "đăng kiểm hết hạn | đăng kiểm đã hết hạn | hết đăng kiểm | tem kiểm định hết hạn | giấy kiểm định hết hạn | kiểm định quá hạn"
register("GT-13-5-A GT-16-1-Đ",INSPECTION_TERMS,OPERATING,
         interval("qua_kiem_thang",0,1,left=False,right=False),NOT_OWNER)
register("GT-13-6-B GT-16-2-B",INSPECTION_TERMS,OPERATING,
         interval("qua_kiem_thang",1,float("inf"),right=False),NOT_OWNER)

# IF trong workbook, tách điều kiện vai trò, hành vi và ngoại lệ.
FACTS.update({
    "hoi_khach": Fact("Bạn cần xét trách nhiệm của người được chở (chọn Không nếu hỏi cho người lái)?"),
    "khach_mu": Fact("Khi tham gia giao thông, chính người được chở không đội mũ đúng loại hoặc cài quai sai?"),
    "khach_day": Fact("Ô tô đang chạy và chính hành khách được hỏi không cài dây an toàn?"),
    "khach_o": Fact("Chính người được chở đang dùng ô hoặc dù khi đi trên xe?"),
    "khach_day_xe": Fact("Người đang được chở dùng tay, chân hoặc thân mình đẩy xe khác?",
        r"(?:dung|lay) (?:tay|chan|than minh) day (?:mot )?xe khac"),
    "khach_dung_yen": Fact("Người được chở đứng trên yên khi xe đang tham gia giao thông?",
        r"dung (?:tren|len) yen (?:xe )?(?:khi |luc )?(?:xe )?dang (?:di|chay|luu thong)|xe dang chay.{0,18}dung tren yen"),
    "di_bo_cao_toc": Fact("Người đi bộ vào đường cao tốc?",
        r"di bo (?:di |bang )?(?:vao|tren|len|qua) (?:duong )?cao toc|di bo.{0,16}di vao (?:duong )?cao toc"),
    "nguoi_bao_tri": Fact("Người đi bộ có thuộc nhóm phục vụ quản lý, bảo trì cao tốc?",
        r"(?:la|thuoc nhom) (?:nguoi |nhan vien )?(?:phuc vu )?(?:quan ly|bao tri) (?:duong )?cao toc",
        r"khong (?:phai |thuoc nhom |lam |phuc vu )*(?:la )?(?:nguoi |nhan vien )?(?:phuc vu )?(?:quan ly|bao tri)(?: (?:duong )?cao toc)?"),
    "lenh_nguoi": Fact("Không tuân hiệu lệnh hoặc hướng dẫn của người điều khiển, kiểm soát giao thông?",
        r"khong (?:chap hanh|tuan theo|tuan|nghe) (?:huong dan|hieu lenh) (?:cua )?(?:csgt|canh sat giao thong|nguoi (?:dieu khien|kiem soat) giao thong)"),
    "vat_nuoi_cao_toc": Fact("Đưa vật nuôi hoặc điều khiển xe vật nuôi kéo vào cao tốc?",
        r"(?:dan|dat|dua|dieu khien).{0,30}(?:vao|len) (?:duong )?cao toc"),
    "vat_nuoi_duong": Fact("Đưa vật nuôi vào phần đường dành cho xe cơ giới?",
        r"(?:dan|dat|dua|dieu khien).{0,30}vao (?:phan |lan )?duong (?:danh )?(?:cho |cua )?xe co gioi"),
    "vat_nuoi_thai": Fact("Vật nuôi để lại chất thải trên đường hoặc vỉa hè?",
        r"(?:de (?:lai )?chat thai|phong ue|di ve sinh|thai phan) (?:tren |ra )?(?:duong|via he|long duong|he pho)"),
    "khong_don": Fact("Người dẫn vật nuôi không dọn sạch chất thải?",
        r"(?:khong|chua) (?:thu )?don(?: sach| dep)?",r"(?:da|co) (?:thu )?don sach"),
    "keo_chuyen_huong": Fact("Xe vật nuôi kéo chuyển hướng mà không báo hiệu bằng tay?",
        r"(?:re|chuyen huong).{0,18}khong (?:ra )?(?:bao hieu|tin hieu) bang tay"),
    "keo_thieu_hieu": Fact("Xe vật nuôi kéo đang được điều khiển mà thiếu báo hiệu theo quy định?",
        r"(?:lai|dieu khien|dang chay).{0,25}(?:thieu|khong co) bao hieu theo quy dinh"),
    "keo_vo_chu": Fact("Người phụ trách để vật nuôi kéo xe trên đường không có người điều khiển?",
        r"(?:de|tha) (?:bo|ngua|trau|vat nuoi) keo xe tren duong.{0,14}khong co nguoi (?:lai|dieu khien)"),
    "dan_khong_an_toan": Fact("Để vật nuôi đi trên đường bộ trong điều kiện không an toàn cho người và phương tiện?",
        r"(?:di|chay) tren duong(?: bo)?.{0,18}khong an toan cho (?:nguoi|nguoi va phuong tien)"),
    "can_ham": Fact("Loại xe này thuộc diện bắt buộc có bộ phận hãm?",
        r"(?:thuoc loai |loai xe nay |xe nay )?(?:bat buoc |phai )(?:co|lap) (?:phanh|bo phan ham)"),
    "hong_ham": Fact("Xe thiếu phanh hoặc phanh mất tác dụng?",
        r"(?:thieu|khong co) (?:phanh|bo phan ham)|(?:phanh|bo phan ham) (?:mat tac dung|khong hoat dong|khong con tac dung)"),
    "can_chuong": Fact("Loại xe này bắt buộc có bộ phận phát âm thanh cảnh báo?",
        r"(?:bat buoc |phai )(?:co|lap) (?:chuong|coi|bo phan phat am thanh canh bao)"),
    "thieu_chuong": Fact("Xe thiếu bộ phận phát âm thanh cảnh báo bắt buộc?",
        r"(?:thieu|khong co) (?:chuong|coi|bo phan phat am thanh canh bao)"),
    "do_doc": Fact("Đỗ xe ở vị trí dốc?",r"(?:do|dau) (?:xe )?(?:tren|o|tai) (?:cho |duong |doan |vi tri )?doc"),
    "thieu_chen": Fact("Không chèn bánh xe khi đỗ?",r"(?:khong|quen) chen (?:banh|lop)",r"(?:da|co) chen banh"),
    "dung_do_cau": Fact("Người lái dừng hoặc đỗ xe trên cầu?",r"(?:dung|do|dau) (?:xe )?(?:o |ngay )?tren cau"),
    "bong_da": Fact("Chơi bóng đá trên đường bộ?",r"(?:choi bong da|da bong|da banh) (?:tren|giua|o) (?:long |mat )?duong"),
    "cam_bong_da": Fact("Địa điểm hoặc thời điểm đó bị cấm chơi bóng đá?",
        r"(?:noi|cho|gio|thoi diem) (?:cam|khong (?:duoc |cho )?phep) (?:choi bong da|da bong|da banh)|co bien cam (?:da bong|choi bong da)"),
    "ban_phan_cach": Fact("Dùng trái phép dải phân cách giữa đường đôi để bày bán hàng?",
        r"(?:dung|su dung) trai phep dai phan cach giua (?:cua )?duong doi (?:de |lam noi )?(?:bay )?ban hang"),
    "an_uong": Fact("Chiếm dụng lòng đường hoặc vỉa hè trái phép để kinh doanh ăn uống?",
        r"(?:chiem|chiem dung) (?:long duong|via he) trai phep (?:de )?(?:kinh doanh (?:dich vu )?an uong|ban do an)"),
})

PASSENGER = flag("hoi_khach")
register("GT-12-1 GT-12-2-D", RULES["XM10"].terms, PASSENGER, flag("khach_o"))
register("GT-12-4", RULES["OT01"].terms+" | "+RULES["OT02"].terms, PASSENGER,flag("khach_day"),flag("ghe_co_day"))
register("GT-12-5-B",RULES["XM01"].terms, PASSENGER,flag("khach_mu"))
register("GT-12-2-Đ","đẩy xe khác",PASSENGER,flag("khach_day_xe"))
register("GT-12-5-A","đứng trên yên | đứng lên yên",PASSENGER,flag("khach_dung_yen"))
register("GT-10-2-A","đi bộ vào cao tốc | đi bộ vào đường cao tốc | đi bộ trên cao tốc | người đi bộ qua đường cao tốc",
         flag("di_bo_cao_toc"),flag("nguoi_bao_tri",False,exception=True))
register("GT-10-1-C GT-11-2-A",RULES["GT-6-9-C"].terms+" | không chấp hành hướng dẫn | không tuân theo hướng dẫn",flag("lenh_nguoi"))
register("GT-11-3","vào cao tốc | vào đường cao tốc | lên cao tốc",flag("vat_nuoi_cao_toc"))
register("GT-11-1-A","không báo hiệu bằng tay | không ra tín hiệu bằng tay",flag("keo_chuyen_huong"))
register("GT-11-1-C","chất thải | phóng uế | thải phân | không dọn",flag("vat_nuoi_thai"),flag("khong_don"))
register("GT-11-1-D","không an toàn cho người",flag("dan_khong_an_toan"))
register("GT-11-1-E","kéo xe trên đường",flag("keo_vo_chu"))
register("GT-11-1-G","thiếu báo hiệu theo quy định | không có báo hiệu theo quy định",flag("keo_thieu_hieu"))
register("GT-11-2-C","phần đường xe cơ giới | đường dành cho xe cơ giới | phần đường của xe cơ giới",flag("vat_nuoi_duong"),flag("cao_toc",False))
register("GT-15-1","thiếu chuông | không có chuông | thiếu còi | không có còi | bộ phận phát âm thanh cảnh báo",OPERATING,flag("can_chuong"),flag("thieu_chuong"))
register("GT-15-2","thiếu phanh | không có phanh | phanh mất tác dụng | bộ phận hãm | phanh không hoạt động",OPERATING,flag("can_ham"),flag("hong_ham"))
register("GT-6-2-D","chèn bánh | đỗ xe trên dốc | đỗ trên dốc | quên chèn lốp",flag("do_doc"),flag("thieu_chen"),NO_CRASH)
register("GT-7-3-C","dừng trên cầu | dừng xe trên cầu | đỗ trên cầu | đỗ xe trên cầu",flag("dung_do_cau"),flag("cao_toc",False),NO_CRASH)
register("GT-12-2-B","chơi bóng đá | đá bóng | đá banh",flag("bong_da"),flag("cam_bong_da"))
register("GT-12-6-D","dải phân cách giữa",flag("ban_phan_cach"))
register("GT-12-7","kinh doanh ăn uống | kinh doanh dịch vụ ăn uống | bán đồ ăn",flag("an_uong"))

AGE_RULES = frozenset({"GT-18-1","GT-18-6","XM14"})
register("GT-18-1","tuổi lái xe | tuổi điều khiển xe | tuổi lái ô tô | đủ tuổi lái",OPERATING,interval("tuoi_lai",14,16,right=False))
register("GT-18-6","tuổi lái xe | tuổi điều khiển xe | tuổi lái ô tô | đủ tuổi lái",OPERATING,interval("tuoi_lai",16,18,right=False))
