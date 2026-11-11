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


FACTS = {
    "tuoi_chu_the": Fact("Người đang được hỏi bao nhiêu tuổi tại thời điểm xảy ra hành vi?", unit="tuổi"),
    "nguoi_dieu_khien_cho_di": Fact("Người điều khiển giao thông có ra hiệu cho đúng hướng xe của bạn đi?"),
    "chu_phuong_tien": Fact(
        "Người đang lái có đồng thời là chủ phương tiện không?",
        r"toi la chu (xe|phuong tien)|xe dung ten toi|chu (xe|phuong tien) truc tiep (lai|dieu khien)",
        r"(toi )?khong phai (la )?chu (xe|phuong tien)|xe (di )?muon|toi muon xe|xe thue",
    ),
    "tai_nan": Fact(
        "Hành vi có gây tai nạn giao thông không?",
        r"(gay|dan den) tai nan",
        r"(khong|chua|chang) (gay|dan den|xay ra|co) tai nan",
    ),
    "dai_tai_xe": Fact("Người lái không thắt dây đai khi ô tô đang chạy trên đường?",
        r"(lai (xe|o to)|dieu khien o to)( tren duong)? (ma )?khong (that|cai) day|"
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
        r"(re|chuyen huong).{0,20}khong (bat )?(xi nhan|bao re|co tin hieu)|quen bat den bao re"),
    "duong_cong": Fact("Xe chỉ đi theo hướng cong của đoạn đường ở nơi không giao nhau cùng mức?",
        r"di theo (huong cong|doan (duong )?cong).{0,30}khong giao nhau",
        r"(re|chuyen huong) (o |tai )?(nga tu|nga ba|nut giao)"),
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
        r"khong (phai xe uu tien|dang lam nhiem vu)|xe (ca nhan|gia dinh|thong thuong)"),
    "khong_nhuong_vuot": Fact("Có xe xin vượt, đủ điều kiện an toàn để nhường, nhưng người lái không nhường?",
        r"(co xe xin vuot|xe sau xin vuot).{0,65}du dieu kien an toan.{0,45}khong nhuong"),
    "lan_khan_cap": Fact("Ô tô đang chạy ở làn dừng khẩn cấp hoặc phần lề của cao tốc?",
        r"(chay|di) (o |tren |vao )?(lan (dung (xe )?)?khan cap|(phan )?le (duong )?cao toc)"),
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
        r"(di|chay) nguoc (chieu )?(tren )?(duong mot chieu|duong co bien cam di nguoc chieu)"),
    "vao_cao_toc": Fact("Người lái đưa xe vào đường cao tốc?",
        r"(di|chay|dua xe|lai xe|xe may|mo to).{0,18}(vao|len) (duong )?cao toc"),
    "bao_tri": Fact("Xe đang phục vụ quản lý hoặc bảo trì đường cao tốc?",
        r"xe (phuc vu )?(quan ly|bao tri) (duong )?cao toc",
        r"khong (phai xe|phuc vu) (quan ly|bao tri)|xe (ca nhan|gia dinh|thong thuong)"),
    "den_gan": Fact("Xe chạy trong hầm mà không dùng đèn chiếu gần?",
        r"(di|trong) ham.{0,30}khong (bat|dung|su dung) den (cot|chieu (sang )?gan)|"
        r"khong (bat|dung|su dung) den (cot|chieu (sang )?gan).{0,20}trong ham"),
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
        r"(dang |vua )?(lai|chay|dieu khien) (xe( may| gan may)?|mo to) (ma |thi |vua )?"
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
    "OT01": Rule("không thắt dây an toàn | không cài dây an toàn", (flag("dai_tai_xe"),)),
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
    "OT08": Rule("không bật xi nhan | rẽ không báo", (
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

