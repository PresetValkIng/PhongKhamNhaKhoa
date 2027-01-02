from datetime import datetime, timedelta
import hashlib
import unicodedata
from nkapp import app, db
from sqlalchemy.exc import IntegrityError
from werkzeug.security import generate_password_hash, check_password_hash
from nkapp.models import (
    LoaiDichVu, NhanVien, BenhNhan, ThongTinCaNhan,
    UserRoleEnum, PhieuDatLich, HoaDonThanhToan, PhieuKhamBenh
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

def load_bac_si():
    return db.session.query(NhanVien).filter(
        NhanVien.vaiTro == UserRoleEnum.NHASI
    ).all()


def load_dich_vu_list():
    return db.session.query(LoaiDichVu).order_by(
        LoaiDichVu.tenDichVu
    ).all()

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

def get_user_by_id(user_id):
    return db.session.query(NhanVien).get(user_id)

def add_user(name, username, password, avatar=None):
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

    # Chặn tài khoản đã tồn tại trước khi tạo thông tin cá nhân
    if db.session.query(NhanVien).filter_by(taiKhoan=username).first():
        return False

    try:
        hashed_password = generate_password_hash(password)

        # Tạo thông tin cá nhân
        tt = ThongTinCaNhan(hoTen=name.strip()[:150])
        db.session.add(tt)
        db.session.flush()  # Lấy tt.id mà chưa commit giao dịch

        # Tạo tài khoản đăng nhập
        u = NhanVien(
            taiKhoan=username,
            thongTinCaNhan_id=tt.id,
            matKhau=hashed_password,
            vaiTro=UserRoleEnum.BENHNHAN,
            avatar=avatar,
        )

        # Tạo hồ sơ bệnh nhân
        bn = BenhNhan(thongTinCaNhan_id=tt.id)

        db.session.add_all([u, bn])
        db.session.commit()
        return True

    except IntegrityError:
        db.session.rollback()

        # Xử lý trường hợp tài khoản vừa được thêm đồng thời ở nơi khác
        if db.session.query(NhanVien).filter_by(taiKhoan=username).first():
            return False
        raise

    except Exception:
        db.session.rollback()
        raise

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

def add_lich_hen(benh_nhan_id, bac_si_id, dich_vu_id, ngay_hen_str, gio_kham):
    try:
        ngay_hen = datetime.strptime(
            f"{ngay_hen_str} {gio_kham[:5]}",
            "%Y-%m-%d %H:%M",
        )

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

    except (TypeError, ValueError):
        db.session.rollback()
        return False, "Ngày hoặc giờ khám không hợp lệ."
    except IntegrityError:
        db.session.rollback()
        return False, "Không thể lưu lịch hẹn. Vui lòng kiểm tra lại thông tin."

def load_benh_nhan_list(kw=None):
    query = db.session.query(BenhNhan).join(ThongTinCaNhan)
    if kw:
        kw = kw.strip()
        if not kiem_tra_input(kw):
            return []

        query = query.filter(
            ThongTinCaNhan.hoTen.contains(kw, autoescape=True)
            | ThongTinCaNhan.sdt.contains(kw, autoescape=True)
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
            float(ct.thuoc.gia or 0) * int(ct.soLuong or 0
        )
            for ct in phieu_kham.donThuoc.chiTiets
            if ct.thuoc
            )

    tam_tinh = tien_kham + tien_thuoc
    tien_vat = round(tam_tinh * 0.10)
    tong_thanh_toan = tam_tinh + tien_vat

    return tien_kham, tien_thuoc, tien_vat, tong_thanh_toan

def load_phieu_chua_lap_hoa_don():
    return db.session.query(PhieuKhamBenh).outerjoin(
        HoaDonThanhToan,
        HoaDonThanhToan.phieuKhamBenh_id == PhieuKhamBenh.id
    ).filter(
        HoaDonThanhToan.id.is_(None)
    ).order_by(PhieuKhamBenh.ngayKham.desc()).all()

def tao_hoa_don(phieu_kham_id):
    phieu_kham = db.session.get(PhieuKhamBenh, phieu_kham_id)

    if not phieu_kham or phieu_kham.hoaDon:
        return None

    # Nhận 4 kết quả từ hàm tính tiền
    tien_kham, tien_thuoc, tien_vat, tong = tinh_tien(phieu_kham)

    # Gán các kết quả vào hóa đơn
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