from nkapp.models import DichVu, NhanVien, BenhNhan, LichHen
from nkapp import app, db
from nkapp.models import UserRoleEnum
import hashlib


# 1. Lấy danh sách Dịch Vụ (có hỗ trợ tìm kiếm và phân trang)
def load_dich_vu(kw=None, page=1):
    query = db.session.query(DichVu)
    if kw:
        query = query.filter(DichVu.tenDichVu.contains(kw))

    page_size = app.config['PAGE_SIZE']
    start = (page - 1) * page_size
    return query.slice(start, start + page_size).all()


# 2. Đếm tổng số Dịch Vụ
def count_dich_vu():
    return db.session.query(DichVu).count()

# Tao tai khoan
def add_user(name, username, password, avatar):
    # 1. Mã hóa mật khẩu
    hashed_password = str(hashlib.md5(password.strip().encode('utf-8')).hexdigest())

    # 2. Tạo đối tượng NhanVien mới (Mặc định cho họ làm NHASI)
    u = NhanVien(hoTen=name, taiKhoan=username, matKhau=hashed_password,
                 vaiTro=UserRoleEnum.NHASI, avatar=avatar)
    # 3. Lưu vào database
    db.session.add(u)
    db.session.commit()

# 3. Hàm kiểm tra đăng nhập
def authenticate(username, password):
    password = str(hashlib.md5(password.strip().encode('utf-8')).hexdigest())
    return db.session.query(NhanVien).filter(
        NhanVien.taiKhoan == username.strip(),
        NhanVien.matKhau == password
    ).first()


# 4. Lấy thông tin nhân viên bằng ID
def get_user_by_id(user_id):
    return db.session.query(NhanVien).get(user_id)


# 5. Lấy danh sách Bệnh Nhân
def load_benh_nhan():
    return db.session.query(BenhNhan).all()


# 6. Lấy danh sách Lịch Hẹn
def load_lich_hen():
    return db.session.query(LichHen).order_by(LichHen.ngayHen.desc()).all()