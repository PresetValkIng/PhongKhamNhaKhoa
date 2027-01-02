from datetime import date
import hashlib
from nkapp import app, db
from nkapp.models import (
    ThongTinCaNhan, NhanVien, BenhNhan, LoaiDichVu, UserRoleEnum
)




def md5(s):
    return str(hashlib.md5(s.encode('utf-8')).hexdigest())


def seed():
    with app.app_context():
        y_ta = [
            ('yta1', 'Lê Thu Hà', '0903333333', '001090333333', 'yta1@nk.vn', date(1995, 11, 5)),
            ('yta2', 'Phạm Quốc Bảo', '0904444444', '001090444444', 'yta2@nk.vn', date(1996, 2, 18)),
        ]
        for tk, hoten, sdt, cccd, email, ns in y_ta:
            if not NhanVien.query.filter_by(taiKhoan=tk).first():
                tt = ThongTinCaNhan(hoTen=hoten, sdt=sdt, cccd=cccd, email=email, ngaySinh=ns)
                db.session.add(tt)
                db.session.flush()
                db.session.add(NhanVien(taiKhoan=tk, thongTinCaNhan_id=tt.id, matKhau=md5('123456'), vaiTro=UserRoleEnum.YTA))
                db.session.commit()

        nha_si = [
            ('nhasi1', 'Trần Minh Khang', '0901111111', '001090111111', 'nhasi1@nk.vn', date(1985, 3, 15)),
            ('nhasi2', 'Nguyễn Lan Anh', '0902222222', '001090222222', 'nhasi2@nk.vn', date(1990, 7, 22)),
        ]
        for tk, hoten, sdt, cccd, email, ns in nha_si:
            if not NhanVien.query.filter_by(taiKhoan=tk).first():
                tt = ThongTinCaNhan(hoTen=hoten, sdt=sdt, cccd=cccd, email=email, ngaySinh=ns)
                db.session.add(tt)
                db.session.flush()
                db.session.add(NhanVien(taiKhoan=tk, thongTinCaNhan_id=tt.id, matKhau=md5('123456'), vaiTro=UserRoleEnum.NHASI))
                db.session.commit()

        benh_nhan = [
            ('benhnhan1', 'Đặng Hà Danh', '0911111111', '001090000001', 'TP.HCM', date(1990, 1, 1)),
            ('benhnhan2', 'Nguyễn Tấn Huy', '0911111112', '001090000002', 'Hà Nội', date(1992, 2, 2)),
            ('benhnhan3', 'Cao Quân Bảo', '0911111113', '001090000003', 'Đà Nẵng', date(1993, 3, 3)),
            ('benhnhan4', 'Tiêu Viêm', '0911111114', '001090000004', 'Cần Thơ', date(1994, 4, 4)),
            ('benhnhan5', 'Hàn Lập', '0911111115', '001090000005', 'Hải Phòng', date(1995, 5, 5)),
        ]
        for tk, hoten, sdt, cccd, diachi, ns in benh_nhan:
            if not NhanVien.query.filter_by(taiKhoan=tk).first():
                tt = ThongTinCaNhan(hoTen=hoten, sdt=sdt, cccd=cccd, ngaySinh=ns)
                db.session.add(tt)
                db.session.flush()
                db.session.add(NhanVien(taiKhoan=tk, thongTinCaNhan_id=tt.id, matKhau=md5('123456'), vaiTro=UserRoleEnum.BENHNHAN))
                db.session.add(BenhNhan(thongTinCaNhan_id=tt.id, diaChi=diachi))
                db.session.commit()

        dich_vu = [
            ('Khám tổng quát', 100000, 'Khám và tư vấn tình trạng răng miệng'),
            ('Cạo vôi răng', 250000, 'Làm sạch mảng bám và cao răng'),
            ('Trám răng', 300000, 'Trám răng bị sâu hoặc mẻ'),
            ('Nhổ răng khôn', 1500000, 'Nhổ răng khôn an toàn'),
            ('Tẩy trắng răng', 2000000, 'Làm trắng răng bằng công nghệ cao'),
            ('Niềng răng', 30000000, 'Chỉnh nha niềng răng thẩm mỹ'),
            ('Bọc răng sứ', 5000000, 'Bọc răng sứ thẩm mỹ'),
            ('Điều trị tủy', 1200000, 'Điều trị viêm tủy răng'),
            ('Cấy ghép Implant', 25000000, 'Cấy ghép trụ Implant'),
            ('Hàn răng sữa', 150000, 'Hàn răng cho trẻ em'),
        ]
        for ten, gia, mota in dich_vu:
            if not LoaiDichVu.query.filter_by(tenDichVu=ten).first():
                db.session.add(LoaiDichVu(tenDichVu=ten, giaDichVu=gia, moTa=mota))
        db.session.commit()


if __name__ == '__main__':
    seed()