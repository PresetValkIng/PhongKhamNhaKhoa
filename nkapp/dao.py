from datetime import datetime
import hashlib
from nkapp import app, db
from nkapp.models import (
    LoaiDichVu, NhanVien, BenhNhan, ThongTinCaNhan,
    UserRoleEnum, PhieuDatLich, Thuoc
)

def load_dich_vu(kw=None, page=1):
    query = db.session.query(LoaiDichVu)
    if kw:
        query = query.filter(LoaiDichVu.tenDichVu.contains(kw))
    page_size = app.config['PAGE_SIZE']
    start = (page - 1) * page_size
    dichvus = query.slice(
        start, start + page_size
    ).all()

    print("Dịch vụ lấy được:", len(dichvus))

    return dichvus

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

def load_lich_hen(user):
    if user.vaiTro != UserRoleEnum.BENHNHAN:
        return db.session.query(PhieuDatLich).order_by(PhieuDatLich.ngayHen.desc()).all()

    benh_nhan = get_benh_nhan_by_user(user)
    if benh_nhan:
        return db.session.query(PhieuDatLich).filter(
            PhieuDatLich.benhNhan_id == benh_nhan.id
        ).order_by(PhieuDatLich.ngayHen.desc()).all()
    return []

def add_lich_hen(benh_nhan_id, ngay_hen_str, ca_hen):
    ngay_hen = datetime.strptime(ngay_hen_str, '%Y-%m-%d')
    lh = PhieuDatLich(
        benhNhan_id=benh_nhan_id,
        ngayHen=ngay_hen,
        caHenKham=ca_hen
    )
    db.session.add(lh)
    db.session.commit()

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
def load_thuoc(kw=None, page=1):
    query = db.session.query(Thuoc)
    if kw:
        query = query.filter(Thuoc.ten.contains(kw))
    page_size = app.config['PAGE_SIZE']
    start = (page - 1) * page_size
    return query.slice(start, start + page_size).all()
def load_thong_tin(kw=None, page=1):
    query = db.session.query(ThongTinCaNhan)
    if kw:
        query = query.filter(ThongTinCaNhan.hoTen.contains(kw))
    page_size = app.config['PAGE_SIZE']
    start = (page - 1) * page_size
    return query.slice(start, start + page_size).all()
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
