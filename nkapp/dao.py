from datetime import datetime, date
import hashlib
from nkapp import app, db
from sqlalchemy import func
from nkapp.models import (
    LoaiDichVu, NhanVien, BenhNhan, ThongTinCaNhan,
    UserRoleEnum, PhieuDatLich, Thuoc, PhieuKhamBenh, PhieuDichVu, ChiTietDichVu,
    DonThuoc, ChiTietDonThuoc, PhieuThuoc
)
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

    # 2. Mỗi bác sĩ tối đa 5 lịch khám/ngày
    so_lich = db.session.query(func.count(PhieuDatLich.id)).filter(
        PhieuDatLich.nhanVien_id == bac_si_id,
        func.date(PhieuDatLich.ngayHen) == ngay_hen.date()
    ).scalar()
    if so_lich >= 5:
        return False, 'Bác sĩ đã đạt tối đa 5 lịch khám trong ngày này!'

    return True, ''


def kiem_tra_lich_hen(bac_si_id, ngay_hen):
    # 1. Không cho phép trùng giờ (cùng bác sĩ, cùng ngày + giờ)
    trung = db.session.query(PhieuDatLich).filter(
        PhieuDatLich.nhanVien_id == bac_si_id,
        PhieuDatLich.ngayHen == ngay_hen
    ).first()
    if trung:
        return False, 'Bác sĩ đã có lịch vào giờ này! Vui lòng chọn giờ khác.'

    # 2. Mỗi bác sĩ tối đa 5 lịch khám/ngày
    so_lich = db.session.query(func.count(PhieuDatLich.id)).filter(
        PhieuDatLich.nhanVien_id == bac_si_id,
        func.date(PhieuDatLich.ngayHen) == ngay_hen.date()
    ).scalar()
    if so_lich >= 5:
        return False, 'Bác sĩ đã đạt tối đa 5 lịch khám trong ngày này!'

    return True, ''


def add_lich_hen(benh_nhan_id, bac_si_id, dich_vu_id, ngay_hen_str, gio_kham_str):
    # Chuẩn hóa giờ về HH:MM (tránh trường hợp trình duyệt trả HH:MM:SS)
    gio_chuan = gio_kham_str[:5]
    ngay_hen = datetime.strptime(f"{ngay_hen_str} {gio_chuan}", "%Y-%m-%d %H:%M")

    hop_le, loi = kiem_tra_lich_hen(bac_si_id, ngay_hen)
    if not hop_le:
        return False, loi

    lh = PhieuDatLich(
        benhNhan_id=benh_nhan_id,
        nhanVien_id=bac_si_id,
        loaiDichVu_id=dich_vu_id,
        ngayHen=ngay_hen,
        caHenKham=gio_chuan
    )
    db.session.add(lh)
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

def authenticate(username, password):
    password = str(hashlib.md5(password.strip().encode('utf-8')).hexdigest())
    return db.session.query(NhanVien).filter(
        NhanVien.taiKhoan == username.strip(),
        NhanVien.matKhau == password
    ).first()

def get_user_by_id(user_id):
    return db.session.query(NhanVien).get(user_id)

def add_user(name, username, password, avatar=None):
    hashed_password = str(hashlib.md5(password.strip().encode('utf-8')).hexdigest())

    # 1. Tạo thông tin cá nhân
    tt = ThongTinCaNhan(hoTen=name.strip()[:150])
    db.session.add(tt)
    db.session.commit()

    # 2. Tạo tài khoản đăng nhập (vai trò Bệnh nhân)
    u = NhanVien(
        taiKhoan=username,
        thongTinCaNhan_id=tt.id,
        matKhau=hashed_password,
        vaiTro=UserRoleEnum.BENHNHAN,
        avatar=avatar
    )
    db.session.add(u)
    db.session.commit()

    # 3. Tạo luôn hồ sơ Bệnh nhân để đặt lịch khám
    bn = BenhNhan(thongTinCaNhan_id=tt.id)
    db.session.add(bn)
    db.session.commit()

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
        query = query.filter(
            ThongTinCaNhan.hoTen.contains(kw) | ThongTinCaNhan.sdt.contains(kw)
        )
    return query.all()

def tao_benh_nhan_moi(ho_ten, sdt, dia_chi=None, tao_tai_khoan=False):
    # 1. Tạo thông tin cá nhân
    tt = ThongTinCaNhan(hoTen=ho_ten.strip()[:150], sdt=sdt)
    db.session.add(tt)
    db.session.commit()

    # 2. Tạo hồ sơ bệnh nhân
    bn = BenhNhan(thongTinCaNhan_id=tt.id, diaChi=dia_chi)
    db.session.add(bn)
    db.session.commit()

    # 3. Nếu muốn cấp tài khoản đăng nhập luôn (tài khoản = sdt, mật khẩu = 123456)
    if tao_tai_khoan and sdt:
        hashed = str(hashlib.md5('123456'.encode('utf-8')).hexdigest())
        nv = NhanVien(
            taiKhoan=sdt,
            thongTinCaNhan_id=tt.id,
            matKhau=hashed,
            vaiTro=UserRoleEnum.BENHNHAN
        )
        db.session.add(nv)
        db.session.commit()

    return bn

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


def luu_phieu_dieu_tri(benh_nhan_id, bac_si_id, dich_vu_ids, ghi_chu):
    phieu_dv = PhieuDichVu(phieu_kham_benh=load_phieu_kham(benh_nhan_id, bac_si_id),
                           ghiChu=ghi_chu)
    for dv in load_dich_vu_by_ids(dich_vu_ids):
        phieu_dv.chiTiets.append(ChiTietDichVu(loaiDichVu_id=dv.id, donGia=dv.giaDichVu or 0))
    db.session.add(phieu_dv)
    db.session.commit()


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

    db.session.add(don)
    db.session.commit()