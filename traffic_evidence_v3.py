"""Bằng chứng từ câu hỏi. Mỗi nhóm là phép hội các dấu hiệu, không chứa mức phạt."""
from dataclasses import dataclass
from functools import lru_cache
import re
import unicodedata
from engine import normalize_query

@dataclass(frozen=True)
class Pattern:
    codes: tuple
    required: tuple
    blocked: object

@lru_cache(maxsize=512)
def rx(term):
    return re.compile(r'\b(?:'+term+r')\b')

def text_of(question):
    # Preserve words which lose meaning when stripped of Vietnamese diacritics.
    text=unicodedata.normalize('NFC',question).lower()
    text=rx('có lề').sub('co leduong',text)
    text=rx('để lại').sub('delai',text)
    for word,tag in [('đỗ|đậu','park'),('dừng','stopxe'),('đẩy','pushxe')]:
        text=rx(word).sub(tag,text)
    return ' '.join(re.findall(r'\w+',normalize_query(text)))

def rule(codes,*parts,unless=''):
    return Pattern(tuple('GT-'+k for k in codes.split()),tuple(rx(p) for p in parts),rx(unless) if unless else None)

PARK='park|stopxe'
RAIL='duong sat|ray tau'
CROSS='vach .{0,25}(?:di bo|sang duong|qua duong)|phan duong .{0,25}nguoi di bo'
HIGH='cao toc'
ORDINARY='cao toc|trong ham|cap cuu|canh sat|uu tien|bat kha khang'
ILLEGAL='sai (?:cho|noi|quy dinh)|trai (?:phep|quy dinh)|noi cam|cho cam|khong (?:duoc|cho) phep|cam (?:park|stopxe)'
SIREN='coi (?:hu|uu tien)|tin hieu uu tien|den (?:chop|uu tien)'
PRIORITY='xe (?:uu tien|cuu thuong|cuu hoa|chua chay|canh sat)'
NO_GIVE='khong (?:chiu |he )?nhuong|chan (?:duong|loi)|can tro'
DRIVE='lai|dieu khien|cam lai|chay'
NO_LIGHT='khong (?:bat|mo|co)|quen (?:bat|mo)|thieu'
MANUAL=(
    rule('6-1-B 8-2-D','(?:ra|vao|roi|tap vao) .{0,18}(?:cho|vi tri|diem) (?:stopxe|park)',
         '(?:khong|chang) (?:co )?(?:bao hieu|bao truoc|bat xi nhan|ra tin hieu|ra dau)|quen (?:bao hieu|xi nhan)'),
    rule('6-1-C 8-1-B','su co|bat kha khang|hong xe|xe hong','park','chiem .{0,15}phan duong|noi cam|cho cam',
         'khong (?:bat|dat|co|dung) .{0,18}(?:khan cap|canh bao)'),
    rule('6-1-D','keo (?:mot )?xe|xe (?:dang )?keo','(?:thieu|khong co|khong gan|khong dat) bien (?:canh )?bao','dau xe|duoi xe'),
    rule('6-2-Đ','stopxe','bien .{0,12}cam (?:ca )?stopxe (?:va |lan )?park',unless=ORDINARY+'|het hieu luc'),
    rule('6-3-D 8-4-C','park',RAIL,'pham vi (?:bao ve|an toan)|hanh lang an toan',unless='ngoai pham vi|duoc phep'),
    rule('6-3-H','pushxe (?:mot )?(?:chiec )?(?:xe|o to)','dung o to|lay o to|o to .{0,12}pushxe',unless='xe day|keo xe|day xe lan'),
    rule('6-3-I','(?:tren|trong) (?:chiec )?xe (?:dang )?(?:duoc|bi) keo','cho (?:them )?nguoi|hanh khach|nguoi ngoi',unless='chi co nguoi lai'),
    rule('6-3-P','cham hon','cung chieu','dung (?:toc do|quy dinh)','khong .{0,18}(?:lan|ben) (?:ben )?phai'),
    rule('6-3-Đ',PARK,'(?:cach|sat) mep duong giao nhau [1-4] (?:m|met)|ngay (?:tai )?cho (?:duong )?giao nhau',unless=ORDINARY+'|hon [1-4] (?:m|met)|ngoai pham vi|cach xa'),
    rule('6-4-A','lan (?:danh rieng )?(?:etc|thu phi (?:dien tu|khong stopxe))','(?:khong|chua) (?:gan|dan|co|lap) the','vao|di qua',unless='khong vao|da gan the'),
    rule('6-4-B 8-2-B',PARK,'song song','xe khac|(?:xe|o to) (?:dang|da) (?:park|stopxe)|xe ben canh',unless=ORDINARY),
    rule('6-4-C 8-5-B',RAIL,'giao (?:cat|nhau|cung muc)|duong ngang','hong|chet may|su co',
         'khong .{0,18}(?:canh bao|bien phap|bao dam|bao hieu)'),
    rule('6-4-E 8-4-E','lui|de lai|cai so lui','(?:pho|duong|tuyen|tuyen pho) mot chieu',unless=ORDINARY+'|khong .{0,8}(?:lui|de lai)|cam lui|cam xe lui|dinh lui|muon lui|co duoc lui'),
    rule('6-4-G','lien quan .{0,20}tai nan','khong (?:giu|bao ve) (?:nguyen )?hien truong',unless='gay tai nan'),
    rule('6-4-H','xe uu tien|duoc quyen uu tien',SIREN,'giay phep .{0,18}het (?:han|gia tri|hieu luc)'),
    rule('6-4-I 8-4-Đ','quay dau','tren cau','trai (?:phep|quy dinh)|khong co (?:cho|noi|diem|bien)|khong duoc phep',unless='hieu lenh cho phep|cao toc'),
    rule('6-4-K 7-2-K','(?:van|da|lai|cho|em|toi|cu|lai xe|o to|mo to) quay dau|quay dau .{0,30}(?:du|mac|tai|noi|khi)','cam quay dau',unless=ORDINARY+'|het hieu luc'),
    rule('6-4-L 7-3-I','bien (?:bao )?.{0,15}(?:cu ly|khoang cach)','khong giu|nho hon|gan hon|ngan hon',unless=HIGH),
    rule('6-5-B 7-3-D 8-6-Đ','(?:qua|vuot|bang|leo len|can len) (?:mot )?dai phan cach','co dinh|bang be tong',unless='quay dau|khong .{0,10}(?:qua|vuot|leo)|du kien'),
    rule('6-5-C 8-3-D','duong hep','khong nhuong','nguoc chieu','phai nhuong|ben co .{0,15}(?:tranh|chuong ngai)'),
    rule('6-5-E 7-2-Đ','khong (?:phai (?:la )?|thuoc (?:dien |nhom )?|duoc )?(?:xe |quyen )?uu tien',
         'lap|gan|su dung|bat','thiet bi .{0,20}uu tien|coi uu tien|den uu tien',unless='khong (?:lap|gan|su dung|bat)'),
    rule('6-5-G 8-6-H',HIGH,'chuyen lan|doi lan','khong (?:giu|bao dam|dam bao|duy tri) .{0,15}khoang cach|tat dau'),
    rule('7-1-E','chuyen lan|doi lan','khong (?:giu|bao dam|dam bao|duy tri) .{0,15}khoang cach',unless=HIGH),
    rule('6-5-I 7-6-B 8-6-D','di vao|chay vao|lai .{0,18}vao','duong cam|bien cam (?:o to|mo to|xe may chuyen dung)',unless='nguoc chieu|khong (?:di |chay )?vao|uu tien|cam re|cam park'),
    rule('6-5-K',PARK+'|quay dau',ILLEGAL,'(?:gay|lam) (?:un tac|ket xe|ket duong)',unless='khong (?:he )?gay|khong (?:bi )?un tac'),
    rule('6-5-L','re|chuyen huong','khong nhuong','di bo','vach|phan duong danh'),
    rule('6-5-N 8-6-I 9-1-N','duong nhanh .{0,30}duong chinh','khong (?:he )?nhuong','khong (?:he )?(?:giam toc|stopxe)|khong cham lai'),
    rule('6-5-O','giao nhau|giao lo|nga tu','khong (?:co )?.{0,16}vong xuyen','khong nhuong','ben phai','khong giam toc'),
    rule('6-6-B 7-7-Đ 8-6-G',PRIORITY,SIREN,'lam nhiem vu|dang cap cuu|di cap cuu',NO_GIVE,unless='khong (?:bat|co|phat|lam|can tro|chan)|da nhuong'),
    rule('6-7-C 8-6-B',HIGH,PARK,ILLEGAL,unless='su co|bat kha khang|khan cap|hong xe'),
    rule('6-9-D 8-7-D','(?:di|chay|lai) nguoc chieu','mot chieu|bien cam di nguoc chieu',unless=ORDINARY+'|khong (?:di|chay) nguoc'),
    rule('6-11-D 7-9-G 8-9-D','tu choi|khong (?:chiu|chap hanh|dong y)','kiem tra|xet nghiem|test','ma tuy|chat kich thich','csgt|canh sat|cong vu|tham quyen|cong an',unless='khong tu choi|khong phai'),
    rule('7-1-B','vuot xe|vuot .{0,8}xe khac','khong (?:bao hieu|ra tin hieu|co tin hieu|xin vuot)',unless='cam vuot'),
    rule('7-1-C','ba banh|3 banh','lui','khong (?:bao hieu|ra tin hieu|co tin hieu|phat tin hieu)'),
    rule('7-1-H','(?:bat|dung|chieu|de) (?:den )?(?:pha|chieu xa)','nguoc chieu|di nguoc lai',unless='khong (?:bat|dung|chieu)|da ha|da tat'),
    rule('7-2-A 9-1-Đ',PARK,'ngoai (?:khu vuc )?do thi','phan (?:duong )?xe chay','(?:le|leduong) .{0,12}(?:rong|du)|co le duong',unless='khong co le|khong du'),
    rule('7-2-C','cham','khong (?:di |di ve |ve )(?:lan )?ben phai','(?:khien|gay) .{0,15}can tro',unless='khong gay'),
    rule('7-2-D 8-2-Đ','park|de xe','via he|le pho',ILLEGAL,unless='co giay phep'),
    rule('7-2-E','stopxe',CROSS,unless='tin hieu|den do|theo lenh|truoc vach|nhuong'),
    rule('8-2-C','park',CROSS,unless='truoc vach|nhuong'),
    rule('7-3-A','(?:toi|da|van|cu|mo to|lai xe|em) (?:re|queo) trai|(?:re|queo) trai .{0,30}(?:du|mac|tai|noi)','(?:bien|bang) .{0,20}cam .{0,12}(?:re|queo) trai',unless='cam o to|het hieu luc|khong re'),
    rule('7-3-E','(?:cho|de nguoi) .{0,24}dung (?:tren|len) (?:yen|gac chan)','yen',unless='khong cho'),
    rule('7-4-B 8-5-C',PARK,'trong ham|duoi ham',ILLEGAL,unless='bat kha khang|su co'),
    rule('7-4-C','(?:van|da|toi|cu|lai) vuot|vuot xe','bien cam vuot',unless='khong vuot|het hieu luc'),
    rule('7-5-A 8-5-D','lien quan .{0,22}tai nan','khong (?:tro giup|giup|cuu|ho tro)','nan nhan|nguoi bi nan',unless='gay tai nan'),
    rule('7-6-D','vong xuyen|bung binh','khong nhuong','ben trai',unless='khong co vong xuyen'),
    rule('7-7-D 8-7-B 9-2-B','khong (?:tuan|chap hanh|lam theo)|phot lo','hieu lenh|chi dan|huong dan','csgt|canh sat|nguoi (?:dang )?(?:dieu khien|kiem soat) giao thong'),
    rule('7-9-H','ngoi (?:phia )?sau','vong tay qua','nguoi .{0,12}truoc','lai|dieu khien',unless='tre em|benh|cap cuu'),
    rule('7-9-I','thanh doan','gay can tro','khong (?:co phep|duoc phep|duoc cap phep)',unless='khong gay'),
    rule('7-9-K','ru ga|net po','lien (?:tuc|hoi)|nhieu lan','khu (?:dong )?dan cu|khu dong dan|benh vien|co so kham',unless='khong (?:ru|net)|uu tien|phuc vu'),
    rule('8-2-A','park','doc','khong chen|quen chen','banh|lop',unless=HIGH),
    rule('8-3-B','bam coi hoi|su dung coi hoi|bop coi hoi',unless='uu tien|khong (?:bam|su dung|bop)'),
    rule('8-4-D','quay dau',RAIL,'giao (?:cat|nhau|cung muc)|duong ngang'),
    rule('9-1-M','xe pushxe|pushxe hang','ban hang|ban do','gay can tro',unless='khong gay'),
    rule('9-5','(?:di|chay|dap|dua|lai) .{0,22}vao (?:duong )?cao toc',unless='bao tri|quan ly|khong vao|cam vao'),
    rule('12-2-E','ban hang rong|ban rong','pho cam|duong cam|cam ban',unless='khong ban'),
    rule('12-9','gia cong','hang hoa','long duong',unless='khong gia cong'),
    rule('13-2-A','(?:can|bo) gat (?:nuoc|mua)','thieu|hong|khong co','thiet ke|bat buoc|phai co'),
    rule('13-3-A','lap them|gan them','den','trai quy dinh|sai quy dinh|khong dung thiet ke',unless='khong lap|khong gan'),
    rule('13-4-A 14-2-A',DRIVE,'chung nhan dang ky|giay dang ky|ca vet|dang ky xe','het han|het hieu luc',unless='gia mao|tay xoa|chua het|khong het|da gia han'),
    rule('13-9-A',DRIVE,'qua nien han|het nien han',unless='chua qua|chua het'),
    rule('14-1-C','(?:thieu|khong co) den (?:chieu gan|chieu xa|cot|pha)',unless='khong bat'),
    rule('18-9-B',DRIVE,'(?:khong co|chua tung co|chua (?:tung )?duoc cap) (?:gplx|bang lai|giay phep lai xe)',unless='quen|khong mang|het han|tai nha|khong co .{0,15}(?:theo|trong nguoi)|gia mao'),
)

def find_manual(text):
    result={}
    for pattern in MANUAL:
        snippets=[m[0] for r in pattern.required if (m:=r.search(text))]
        if len(snippets)==len(pattern.required) and not (pattern.blocked and pattern.blocked.search(text)):
            for code in pattern.codes:
                result[code]=tuple(snippets)
    return result
