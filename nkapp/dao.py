from datetime import datetime, timedelta, date
import hashlib
import unicodedata

from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from werkzeug.security import generate_password_hash, check_password_hash

from nkapp import app, db
from sqlalchemy import func
from nkapp.models import (
    LoaiDichVu, NhanVien, BenhNhan, ThongTinCaNhan,
    UserRoleEnum, PhieuDatLich, Thuoc, PhieuKhamBenh, PhieuDichVu, ChiTietDichVu,
    DonThuoc, ChiTietDonThuoc, PhieuThuoc, HoaDonThanhToan
)


def kiem_tra_input(
    gia_tri,
    cho_phep_so=True,
    cho_phep_khoang_trang=True,
    ky_tu_them=""
):
    if not isinstance(gia_tri, str):
        return False

    gia_tri = unicodedata.normalize("NFC", gia_tri).strip()
    if not gia_tri:
        return False

    return all(
        ky_tu.isalpha()
        or (cho_phep_so and ky_tu.isdecimal())
        or (cho_phep_khoang_trang and ky_tu == " ")
        or ky_tu in ky_tu_them
        for ky_tu in gia_tri
    )


def load_dich_vu(kw=None, page=1):
    query = db.session.query(LoaiDichVu)
    if kw:
        kw = kw.strip()
        if not kiem_tra_input(kw):
            return []

        query = query.filter(
            LoaiDichVu.tenDichVu.contains(kw, autoescape=True)
        )
    page_size = app.config['PAGE_SIZE']
    start = (page - 1) * page_size
    return query.slice(start, start + page_size).all()


def count_dich_vu():
    return db.session.query(LoaiDichVu).count()


def load_dich_vu_list():
    return db.session.query(LoaiDichVu).order_by(LoaiDichVu.tenDichVu).all()


def load_bac_si():
    return db.session.query(NhanVien).filter(
        NhanVien.vaiTro == UserRoleEnum.NHASI
    ).all()
def load_dich_vu_list():
    return db.session.query(LoaiDichVu).all()

def kiem_tra_lich_hen(bac_si_id, ngay_hen):
    # 1. Không cho phép trùng giờ (cùng bác sĩ, cùng ngày + giờ)
    trung = db.session.query(PhieuDatLich).filter(
        PhieuDatLich.nhanVien_id == bac_si_id,
        PhieuDatLich.ngayHen == ngay_hen
    ).first()
    if trung:
        return False, 'Bác sĩ đã có lịch vào giờ này! Vui lòng chọn giờ khác.'

def kiem_tra_lich_hen(bac_si_id, ngay_hen_dt):
    query = db.session.query(PhieuDatLich).filter(
        PhieuDatLich.nhanVien_id == bac_si_id
    )

    if query.filter(PhieuDatLich.ngayHen == ngay_hen_dt).first():
        return False, "Bác sĩ đã có lịch hẹn vào giờ này."

    dau_ngay = datetime.combine(ngay_hen_dt.date(), datetime.min.time())
    dau_ngay_sau = dau_ngay + timedelta(days=1)

    so_lich = query.filter(
        PhieuDatLich.ngayHen >= dau_ngay,
        PhieuDatLich.ngayHen < dau_ngay_sau,
    ).count()

    if so_lich >= 5:
        return False, "Bác sĩ đã đủ 5 lịch hẹn trong ngày."

    return True, None

def add_lich_hen(benh_nhan_id, bac_si_id, dich_vu_id, ngay_hen_str, gio_kham):
    try:
        ngay_hen = datetime.strptime(
            f"{ngay_hen_str} {gio_kham[:5]}",
            "%Y-%m-%d %H:%M",
        )
    except (TypeError, ValueError):
        return False, "Ngày hoặc giờ khám không hợp lệ."

    ok, loi = kiem_tra_lich_hen(bac_si_id, ngay_hen)
    if not ok:
        return False, loi

    try:
        lich_hen = PhieuDatLich(
            benhNhan_id=benh_nhan_id,
            nhanVien_id=bac_si_id,
            loaiDichVu_id=dich_vu_id,
            ngayHen=ngay_hen,
            caHenKham=gio_kham[:5],
        )
        db.session.add(lich_hen)
        db.session.commit()
        return True, None
    except IntegrityError:
        db.session.rollback()
        return False, "Không thể lưu lịch hẹn. Vui lòng kiểm tra lại thông tin."


def load_lich_hen(user, ngay=None, page=1):
    query = db.session.query(PhieuDatLich)

    if user.vaiTro == UserRoleEnum.BENHNHAN:
        benh_nhan = get_benh_nhan_by_user(user)
        if not benh_nhan:
            return []
        query = query.filter(PhieuDatLich.benhNhan_id == benh_nhan.id)

    if ngay:
        query = query.filter(func.date(PhieuDatLich.ngayHen) == ngay)

    start = (page - 1) * app.config['PAGE_SIZE']
    return query.order_by(PhieuDatLich.ngayHen.desc()).slice(
        start, start + app.config['PAGE_SIZE']
    ).all()


def count_lich_hen(user, ngay=None):
    query = db.session.query(PhieuDatLich)

    if user.vaiTro == UserRoleEnum.BENHNHAN:
        benh_nhan = get_benh_nhan_by_user(user)
        if not benh_nhan:
            return 0
        query = query.filter(PhieuDatLich.benhNhan_id == benh_nhan.id)

    if ngay:
        query = query.filter(func.date(PhieuDatLich.ngayHen) == ngay)

    return query.count()


def tiep_nhan_lich_hen(lich_hen_id):
    lh = db.session.get(PhieuDatLich, lich_hen_id)
    if not lh or not lh.nhanVien_id:
        return None

    pk = PhieuKhamBenh(
        benhNhan_id=lh.benhNhan_id,
        nhanVien_id=lh.nhanVien_id
    )
    db.session.add(pk)
    db.session.flush()

    if lh.loaiDichVu_id:
        pdv = PhieuDichVu(phieuKhamBenh_id=pk.id)
        db.session.add(pdv)
        db.session.flush()
        db.session.add(ChiTietDichVu(
            phieuDichVu_id=pdv.id,
            loaiDichVu_id=lh.loaiDichVu_id
        ))

    db.session.delete(lh)
    db.session.commit()
    return True, ''

def load_dich_vu(kw=None, page=1):
    query = db.session.query(LoaiDichVu)
    if kw:
        query = query.filter(LoaiDichVu.tenDichVu.contains(kw))
    page_size = app.config['PAGE_SIZE']
    start = (page - 1) * page_size
    return query.slice(start, start + page_size).all()

def count_dich_vu():
    return db.session.query(LoaiDichVu).count()


def get_user_by_id(user_id):
    return db.session.query(NhanVien).filter(NhanVien.id == user_id).first()


def authenticate(username, password):
    if not username or password is None:
        return None

    user = db.session.query(NhanVien).filter(
        NhanVien.taiKhoan == username.strip()
    ).first()

    if not user:
        return None

    # Mật khẩu mới được tạo bằng Werkzeug.
    try:
        if check_password_hash(user.matKhau, password):
            return user
    except (TypeError, ValueError):
        pass

    # Cho tài khoản cũ đang lưu MD5 đăng nhập được một lần,
    # rồi chuyển mật khẩu của tài khoản đó sang dạng hash mới.
    mat_khau_md5_cu = hashlib.md5(
        password.strip().encode('utf-8')
    ).hexdigest()

    if user.matKhau == mat_khau_md5_cu:
        user.matKhau = generate_password_hash(password.strip())
        db.session.commit()
        return user

    return None


def add_user(name, username, password, avatar=None, sdt=None, cccd=None):
    if not kiem_tra_input(
            name,
            cho_phep_so=False,
            ky_tu_them="'-"
    ):
        return False

    if not kiem_tra_input(
            username,
            cho_phep_khoang_trang=False,
            ky_tu_them="._-"
    ):
        return False

    name = name.strip()
    username = username.strip()

    if db.session.query(NhanVien).filter_by(taiKhoan=username).first():
        return False
    if cccd and cccd.strip() and db.session.query(ThongTinCaNhan).filter_by(cccd=cccd.strip()).first():
        return False

    hashed_password = generate_password_hash(password)

    # 1. Tạo thông tin cá nhân
    tt = ThongTinCaNhan(hoTen=name.strip()[:150])
    db.session.add(tt)
    db.session.commit()

    u = NhanVien(
        taiKhoan=username,
        thongTinCaNhan_id=tt.id,
        matKhau=hashed_password,
        vaiTro=UserRoleEnum.BENHNHAN,
        avatar=avatar
    )
    db.session.add(u)
    db.session.commit()

    bn = BenhNhan(thongTinCaNhan_id=tt.id)
    db.session.add(bn)
    db.session.commit()
    return True

def get_benh_nhan_by_user(user):
    bn = db.session.query(BenhNhan).filter(
        BenhNhan.thongTinCaNhan_id == user.thongTinCaNhan_id
    ).first()

    if not bn and user.vaiTro == UserRoleEnum.BENHNHAN:
        bn = BenhNhan(thongTinCaNhan_id=user.thongTinCaNhan_id)
        db.session.add(bn)
        db.session.commit()

    return bn

def load_lich_hen(user, ngay=None, page=1):
    query = db.session.query(PhieuDatLich)

    if user.vaiTro == UserRoleEnum.BENHNHAN:
        benh_nhan = get_benh_nhan_by_user(user)
        if not benh_nhan:
            return []
        query = query.filter(PhieuDatLich.benhNhan_id == benh_nhan.id)

    if ngay:
        query = query.filter(func.date(PhieuDatLich.ngayHen) == ngay)

    start = (page - 1) * app.config['PAGE_SIZE']
    return query.order_by(PhieuDatLich.ngayHen.desc()).slice(start, start + app.config['PAGE_SIZE']).all()

def add_lich_hen(benh_nhan_id, bac_si_id, dich_vu_id, ngay_hen_str, gio_kham_str):
    # Gộp ngày + giờ thành datetime
    ngay_hen = datetime.strptime(f"{ngay_hen_str} {gio_kham_str}", "%Y-%m-%d %H:%M")

    hop_le, loi = kiem_tra_lich_hen(bac_si_id, ngay_hen)
    if not hop_le:
        return False, loi

    lh = PhieuDatLich(
        benhNhan_id=benh_nhan_id,
        nhanVien_id=bac_si_id,
        loaiDichVu_id=dich_vu_id,
        ngayHen=ngay_hen,
        caHenKham=gio_kham_str
    )
    db.session.add(lh)
    db.session.commit()
    return True, ''

def load_benh_nhan_list(kw=None):
    query = db.session.query(BenhNhan).join(ThongTinCaNhan)
    if kw:
        kw = kw.strip()
        if not kiem_tra_input(kw):
            return []

        query = query.filter(
            ThongTinCaNhan.hoTen.contains(kw, autoescape=True)
            | ThongTinCaNhan.sdt.contains(kw, autoescape=True)
            | ThongTinCaNhan.cccd.contains(kw, autoescape=True)
        )
    return query.all()


def tim_benh_nhan(cccd=None, sdt=None):
    q = db.session.query(BenhNhan).join(ThongTinCaNhan)
    if cccd and cccd.strip():
        bn = q.filter(ThongTinCaNhan.cccd == cccd.strip()).first()
        if bn:
            return bn
    if sdt and sdt.strip():
        bn = q.filter(ThongTinCaNhan.sdt == sdt.strip()).first()
        if bn:
            return bn
    return None


def tao_benh_nhan_moi(ho_ten, sdt=None, cccd=None, dia_chi=None, tao_tai_khoan=False):
    bn_cu = tim_benh_nhan(cccd=cccd, sdt=sdt)
    if bn_cu:
        return bn_cu

    tt = ThongTinCaNhan(
        hoTen=ho_ten.strip()[:150],
        sdt=(sdt or '').strip() or None,
        cccd=(cccd or '').strip() or None
    )
    db.session.add(tt)
    db.session.commit()

    bn = BenhNhan(thongTinCaNhan_id=tt.id, diaChi=dia_chi)
    db.session.add(bn)
    db.session.commit()

    if tao_tai_khoan and sdt:
        hashed = generate_password_hash('123456')
        tk = sdt.strip()
        if not db.session.query(NhanVien).filter_by(taiKhoan=tk).first():
            db.session.add(NhanVien(
                taiKhoan=tk,
                thongTinCaNhan_id=tt.id,
                matKhau=hashed,
                vaiTro=UserRoleEnum.BENHNHAN
            ))
            db.session.commit()

    return bn


# ==========================================
# KHÁM BỆNH / THANH TOÁN
# ==========================================
def tao_phieu_kham(benh_nhan_id, nhan_vien_id):
    pk = PhieuKhamBenh(
        benhNhan_id=benh_nhan_id,
        nhanVien_id=nhan_vien_id
    )
    db.session.add(pk)
    db.session.commit()
    return pk


def load_phieu_kham_chua_hoa_don():
    return db.session.query(PhieuKhamBenh).outerjoin(
        HoaDonThanhToan,
        HoaDonThanhToan.phieuKhamBenh_id == PhieuKhamBenh.id
    ).filter(HoaDonThanhToan.id.is_(None)).all()


def load_thuoc_list():
    return db.session.query(Thuoc).all()


def cap_nhat_kham_benh(phieu_kham_id, trieu_chung, du_doan, dich_vu_id=None, thuoc_id=None, so_luong=1):
    pk = db.session.get(PhieuKhamBenh, phieu_kham_id)
    if not pk:
        return False
    pk.trieuChungBenh = trieu_chung
    pk.duDoanLoaiBenh = du_doan
def count_lich_hen():
    return db.session.query(PhieuDatLich).count()
def load_benh_nhan_pagi(kw=None, page=1):
    query = db.session.query(BenhNhan).join(ThongTinCaNhan)
    if kw:
        query = query.filter(
            ThongTinCaNhan.hoTen.contains(kw) | ThongTinCaNhan.sdt.contains(kw)
        )
    page_size = app.config['PAGE_SIZE']
    start = (page - 1) * page_size
    return query.slice(start, start + page_size).all()
def count_benh_nhan():
    return db.session.query(BenhNhan).count()
def count_thuoc():
    return db.session.query(Thuoc).count()
def load_thuoc(kw=None, page=1):
    query = db.session.query(Thuoc)
    if kw:
        query = query.filter(Thuoc.ten.contains(kw))
    page_size = app.config['PAGE_SIZE']
    start = (page - 1) * page_size
    return query.slice(start, start + page_size).all()
def count_thuoc():
    return db.session.query(Thuoc).count()
def load_dich_vu_by_ids(ids):
    return db.session.query(LoaiDichVu).filter(LoaiDichVu.id.in_(ids)).all()
def load_thuoc_by_ids(ids):
    return db.session.query(Thuoc).filter(Thuoc.id.in_(ids)).all()
def load_phieu_kham(benh_nhan_id, bac_si_id):
    phieu = db.session.query(PhieuKhamBenh).filter(
        PhieuKhamBenh.benhNhan_id == benh_nhan_id,
        func.date(PhieuKhamBenh.ngayKham) == date.today(),
        ~PhieuKhamBenh.hoaDon.has()
    ).first()
    if not phieu:
        phieu = PhieuKhamBenh(benhNhan_id=benh_nhan_id, nhanVien_id=bac_si_id)
        db.session.add(phieu)
    return phieu

    if dich_vu_id:
        pdv = db.session.query(PhieuDichVu).filter_by(phieuKhamBenh_id=pk.id).first()
        if not pdv:
            pdv = PhieuDichVu(phieuKhamBenh_id=pk.id)
            db.session.add(pdv)
            db.session.flush()
        db.session.add(ChiTietDichVu(phieuDichVu_id=pdv.id, loaiDichVu_id=dich_vu_id))

def luu_phieu_dieu_tri(benh_nhan_id, bac_si_id, dich_vu_ids, ghi_chu):
    phieu_dv = PhieuDichVu(phieu_kham_benh=load_phieu_kham(benh_nhan_id, bac_si_id),
                           ghiChu=ghi_chu)
    for dv in load_dich_vu_by_ids(dich_vu_ids):
        phieu_dv.chiTiets.append(ChiTietDichVu(loaiDichVu_id=dv.id, donGia=dv.giaDichVu or 0))
    db.session.add(phieu_dv)
    db.session.commit()
    return True


def tinh_tien(phieu_kham):
    tien_kham = sum(
        float(ct.loai_dich_vu.giaDichVu or 0)
        for phieu_dich_vu in phieu_kham.phieuDichVus
        for ct in phieu_dich_vu.chiTiets
        if ct.loai_dich_vu
    )

    tien_thuoc = 0
    if phieu_kham.donThuoc:
        tien_thuoc = sum(
            float(ct.thuoc.gia or 0) * int(ct.soLuong or 0)
            for ct in phieu_kham.donThuoc.chiTiets
            if ct.thuoc
        )

    tam_tinh = tien_kham + tien_thuoc
    tien_vat = round(tam_tinh * 0.10)
    tong_thanh_toan = tam_tinh + tien_vat

    return tien_kham, tien_thuoc, tien_vat, tong_thanh_toan


def load_phieu_chua_lap_hoa_don(ngay=None, page=1):
    query = db.session.query(PhieuKhamBenh).outerjoin(
        HoaDonThanhToan,
        HoaDonThanhToan.phieuKhamBenh_id == PhieuKhamBenh.id
    ).filter(HoaDonThanhToan.id.is_(None))

    if ngay:
        query = query.filter(func.date(PhieuKhamBenh.ngayKham) == ngay)

    start = (page - 1) * app.config['PAGE_SIZE']
    return query.order_by(PhieuKhamBenh.ngayKham.desc()).slice(
        start, start + app.config['PAGE_SIZE']
    ).all()


def count_phieu_chua_lap_hoa_don(ngay=None):
    query = db.session.query(PhieuKhamBenh).outerjoin(
        HoaDonThanhToan,
        HoaDonThanhToan.phieuKhamBenh_id == PhieuKhamBenh.id
    ).filter(HoaDonThanhToan.id.is_(None))

    if ngay:
        query = query.filter(func.date(PhieuKhamBenh.ngayKham) == ngay)

    return query.count()

def luu_don_thuoc(benh_nhan_id, bac_si_id, ds):
    phieu = load_phieu_kham(benh_nhan_id, bac_si_id)
    don = phieu.donThuoc or DonThuoc(phieu_kham_benh=phieu)

    for thuoc_id, lieu, ngay in ds:
        so_luong = lieu * ngay
        gia = db.session.get(Thuoc, thuoc_id).gia or 0

        don.chiTiets.append(ChiTietDonThuoc(
            thuoc_id=thuoc_id, lieuDung=lieu, soNgay=ngay, soLuong=so_luong))
        db.session.add(PhieuThuoc(
            phieu_kham_benh=phieu, thuoc_id=thuoc_id,
            soLuong=so_luong, donGia=gia, thanhTien=so_luong * gia))


def tao_hoa_don(phieu_kham_id):
    phieu_kham = db.session.get(PhieuKhamBenh, phieu_kham_id)
    if not phieu_kham or phieu_kham.hoaDon:
        return None

    tien_kham, tien_thuoc, tien_vat, tong = tinh_tien(phieu_kham)
    hoa_don = HoaDonThanhToan(
        phieuKhamBenh_id=phieu_kham.id,
        tienKham=tien_kham,
        tienThuoc=tien_thuoc,
        tienVAT=tien_vat,
        tongTien=tong,
        phuongThucThanhToan='Chưa chọn',
        trangThai='Chưa thanh toán'
    )

    db.session.add(hoa_don)
    db.session.commit()
    return hoa_don


def load_hoa_don():
    return db.session.query(HoaDonThanhToan).order_by(
        HoaDonThanhToan.ngayLapHoaDon.desc()
    ).all()