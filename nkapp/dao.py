from nkapp.models import LoaiDichVu, NhanVien, BenhNhan, ThongTinCaNhan, UserRoleEnum
from nkapp import app, db
import hashlib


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

    # Tách chuỗi "Họ và Tên" thành "Họ" và "Tên" để lưu vào 2 cột
    parts = name.strip().rsplit(' ', 1)
    ho = parts[0] if len(parts) > 1 else ''
    ten = parts[1] if len(parts) > 1 else parts[0]

    # Bước 1: Tạo Thông tin cá nhân
    tt = ThongTinCaNhan(ho=ho, ten=ten)
    db.session.add(tt)
    db.session.commit()

    # Bước 2: Tạo Tài khoản Nhân viên liên kết với Thông tin cá nhân
    u = NhanVien(
        taiKhoan=username,
        thongTinCaNhan_id=tt.id,  # Lấy id vừa tạo ở trên
        matKhau=hashed_password,
        vaiTro=UserRoleEnum.NHASI
    )
    db.session.add(u)
    db.session.commit()