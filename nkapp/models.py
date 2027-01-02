from sqlalchemy import Column, Integer, String, Float, ForeignKey, DateTime, Date, Text, Enum, Boolean
from sqlalchemy.orm import relationship
from nkapp import db, app
from enum import Enum as RoleEnum
from flask_login import UserMixin
import hashlib
from datetime import datetime,date



class BaseModel(db.Model):
    __abstract__ = True
    id = Column(Integer, primary_key=True, autoincrement=True)


class UserRoleEnum(RoleEnum):
    ADMIN = 1
    NHASI = 2
    YTA = 3
    BENHNHAN = 4


class ThongTinCaNhan(BaseModel):
    __tablename__ = 'thong_tin_ca_nhan'
    hoTen = Column(String(150), nullable=False)
    ngaySinh = Column(Date)
    sdt = Column(String(15))
    cccd = Column(String(20), unique=True, nullable=True)  # <-- THÊM DÒNG NÀY
    email = Column(String(100))
    ghiChu = Column(Text)

    def __str__(self):
        if self.cccd:
            return f"{self.hoTen} - {self.cccd}"
        if self.sdt:
            return f"{self.hoTen} - {self.sdt}"
        return self.hoTen

    @property
    def vaiTroHienThi(self):
        if self.nhan_vien:
            nv = self.nhan_vien[0] if isinstance(self.nhan_vien, (list, tuple)) else self.nhan_vien
            if nv and nv.vaiTro:
                return nv.vaiTro.name
        if self.benh_nhan:
            return 'BENHNHAN'
        return 'Chưa có'


class NhanVien(BaseModel, UserMixin):
    __tablename__ = 'nhan_vien'
    taiKhoan = Column(String(50), unique=True, nullable=False)
    thongTinCaNhan_id = Column(Integer, ForeignKey(ThongTinCaNhan.id), nullable=False)
    matKhau = Column(String(255), nullable=False)
    vaiTro = Column(Enum(UserRoleEnum), default=UserRoleEnum.BENHNHAN)
    avatar = Column(String(255))

    thongTin = relationship('ThongTinCaNhan', backref='nhan_vien', uselist=False, lazy=True)
    caLamViecs = relationship('CaLamViecBacSi', backref='nhan_vien', lazy=True)
    phieuKhams = relationship('PhieuKhamBenh', backref='nhan_vien', lazy=True)

    def __str__(self):
        return self.taiKhoan
    @property
    def tenHienThi(self):
        if self.vaiTro == UserRoleEnum.BENHNHAN:
            return self.thongTin.hoTen if self.thongTin else self.taiKhoan
        if self.vaiTro == UserRoleEnum.ADMIN:
            return "Admin"
        if self.vaiTro == UserRoleEnum.YTA:
            return "Y tá"
        if self.vaiTro == UserRoleEnum.NHASI:
            return "Nha sĩ"
        return self.taiKhoan


class BenhNhan(BaseModel):
    __tablename__ = 'benh_nhan'
    thongTinCaNhan_id = Column(Integer, ForeignKey(ThongTinCaNhan.id), nullable=False)
    diaChi = Column(String(200))

    thongTin = relationship('ThongTinCaNhan', backref='benh_nhan', uselist=False, lazy=True)
    phieuDatLiches = relationship('PhieuDatLich', backref='benh_nhan', lazy=True)
    phieuKhams = relationship('PhieuKhamBenh', backref='benh_nhan', lazy=True)

    def __str__(self):
        return self.thongTin.hoTen if self.thongTin else "Chưa có tên"

    @property
    def tuoi(self):
        if not self.thongTin or not self.thongTin.ngaySinh:
            return None
        hom_nay = date.today()
        ns = self.thongTin.ngaySinh
        tuoi = hom_nay.year - ns.year
        if (hom_nay.month, hom_nay.day) < (ns.month, ns.day):
            tuoi -= 1
        return tuoi

    @property
    def ngayKhamCuoi(self):
        ds = [pk.ngayKham for pk in self.phieuKhams if pk.ngayKham]
        return max(ds) if ds else None

class CaLamViecBacSi(BaseModel):
    __tablename__ = 'ca_lam_viec_bac_si'
    nhanVien_id = Column(Integer, ForeignKey(NhanVien.id), nullable=False)
    ngayLam = Column(Date, nullable=False)
    caLam = Column(String(50))


class PhieuKhamBenh(BaseModel):
    __tablename__ = 'phieu_kham_benh'
    benhNhan_id = Column(Integer, ForeignKey(BenhNhan.id), nullable=False)
    nhanVien_id = Column(Integer, ForeignKey(NhanVien.id), nullable=False)
    ngayKham = Column(DateTime, default=datetime.now)
    trieuChungBenh = Column(Text)
    duDoanLoaiBenh = Column(String(200))

    hoaDon = relationship('HoaDonThanhToan', backref='phieu_kham_benh', uselist=False, lazy=True)
    donThuoc = relationship('DonThuoc', backref='phieu_kham_benh', uselist=False, lazy=True)
    phieuDichVus = relationship('PhieuDichVu', backref='phieu_kham_benh', lazy=True)


class HoaDonThanhToan(BaseModel):
    __tablename__ = 'hoa_don_thanh_toan'

    phieuKhamBenh_id = Column(
        Integer,
        ForeignKey(PhieuKhamBenh.id),
        unique=True,
        nullable=False
    )
    tienKham = Column(Float, default=0)
    tienThuoc = Column(Float, default=0)
    tienVAT = Column(Float, default=0)
    tongTien = Column(Float, default=0)
    tienVAT = Column(Float, default=0)
    ngayLapHoaDon = Column(DateTime, default=datetime.now)
    phuongThucThanhToan = Column(String(50))
    trangThai = Column(String(50))
    payUrl = Column(String(255))

class DanhMucThuoc(BaseModel):
    __tablename__ = 'danh_muc_thuoc'
    ten = Column(String(100), nullable=False)
    thuocs = relationship('Thuoc', backref='danh_muc_thuoc', lazy=True)

class PhieuThuoc(BaseModel):
    __tablename__ = 'phieu_thuoc'
    phieuKhamBenh_id = Column(Integer, ForeignKey('phieu_kham_benh.id'), nullable=False)
    thuoc_id = Column(Integer, ForeignKey('thuoc.id'), nullable=False)
    soLuong = Column(Integer, default=1)
    donGia = Column(Float, default=0)
    thanhTien = Column(Float, default=0)

    thuoc = relationship('Thuoc', backref='phieu_thuocs', lazy=True)
    phieu_kham_benh = relationship('PhieuKhamBenh', backref='phieu_thuocs', lazy=True)

    def __str__(self):
        return f"{self.thuoc.ten if self.thuoc else ''} x {self.soLuong}"

class Thuoc(BaseModel):
    __tablename__ = 'thuoc'
    danhMucThuoc_id = Column(Integer, ForeignKey(DanhMucThuoc.id), nullable=False)
    ten = Column(String(100), nullable=False)
    nhaSanXuat = Column(String(100))
    noiXuatXu = Column(String(100))
    donVi = Column(String(50))
    gia = Column(Float, default=0)

    loHangs = relationship('LoHang', backref='thuoc', lazy=True)
    chiTietDonThuocs = relationship('ChiTietDonThuoc', backref='thuoc', lazy=True)


class LoHang(BaseModel):
    __tablename__ = 'lo_hang'
    thuoc_id = Column(Integer, ForeignKey(Thuoc.id), nullable=False)
    ngaySanXuat = Column(Date)
    ngayHetHan = Column(Date)
    soLuong = Column(Integer, default=0)


class DonThuoc(BaseModel):
    __tablename__ = 'don_thuoc'
    phieuKhamBenh_id = Column(Integer, ForeignKey(PhieuKhamBenh.id), unique=True, nullable=False)
    ngayKeDon = Column(DateTime, default=datetime.now)
    chiTiets = relationship('ChiTietDonThuoc', backref='don_thuoc', lazy=True)


class ChiTietDonThuoc(BaseModel):
    __tablename__ = 'chi_tiet_don_thuoc'
    donThuoc_id = Column(Integer, ForeignKey(DonThuoc.id), nullable=False)
    thuoc_id = Column(Integer, ForeignKey(Thuoc.id), nullable=False)
    soLuong = Column(Integer, default=1)
    cachDung = Column(String(200))
    lieuDung = Column(Integer, nullable=False, default=1)
    soNgay = Column(Integer, nullable=False, default=1)



class LoaiDichVu(BaseModel):
    __tablename__ = 'loai_dich_vu'
    tenDichVu = Column(String(100), nullable=False)
    giaDichVu = Column(Float, default=0)
    moTa = Column(Text)
    chiTietDichVus = relationship('ChiTietDichVu', backref='loai_dich_vu', lazy=True)
    giaDichVu = Column(Float, default=0)

class PhieuDichVu(BaseModel):
    __tablename__ = 'phieu_dich_vu'
    phieuKhamBenh_id = Column(Integer, ForeignKey(PhieuKhamBenh.id), nullable=False)
    ghiChu = Column(Text)
    ngayLap = Column(DateTime, default=datetime.now)
    trangThai = Column(String(50))
    chiTiets = relationship('ChiTietDichVu', backref='phieu_dich_vu', lazy=True)


class ChiTietDichVu(BaseModel):
    __tablename__ = 'chi_tiet_dich_vu'
    phieuDichVu_id = Column(Integer, ForeignKey(PhieuDichVu.id), nullable=False)
    loaiDichVu_id = Column(Integer, ForeignKey(LoaiDichVu.id), nullable=False)
    ketQua = Column(Text)
    donGia = Column(Float, default=0)
    ghiChu = Column(String(200))

class PhieuDatLich(BaseModel):
    __tablename__ = 'phieu_dat_lich'
    benhNhan_id = Column(Integer, ForeignKey(BenhNhan.id), nullable=False)
    nhanVien_id = Column(Integer, ForeignKey(NhanVien.id), nullable=True)     # Bác sĩ khám
    loaiDichVu_id = Column(Integer, ForeignKey(LoaiDichVu.id), nullable=True) # Dịch vụ
    ngayDat = Column(DateTime, default=datetime.now)
    ngayHen = Column(DateTime, nullable=False)
    caHenKham = Column(String(50))
    daTiepNhan = Column(Boolean, default=False)

    # Quan hệ để template lấy tên bác sĩ / dịch vụ dễ dàng
    bac_si = relationship('NhanVien', foreign_keys=[nhanVien_id], backref='lich_hen_bac_si', lazy=True)
    dich_vu = relationship('LoaiDichVu', foreign_keys=[loaiDichVu_id], backref='lich_hen_dich_vu', lazy=True)



if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        print("Đã tạo Database thành công!")

        if not NhanVien.query.filter(NhanVien.taiKhoan == 'admin').first():
            tt = ThongTinCaNhan(hoTen='Quản Trị Viên', sdt='0123456789')
            db.session.add(tt)
            db.session.commit()

            admin = NhanVien(
                taiKhoan='admin',
                thongTinCaNhan_id=tt.id,
                matKhau=str(hashlib.md5('123456'.encode('utf-8')).hexdigest()),
                vaiTro=UserRoleEnum.ADMIN
            )
            db.session.add(admin)
            db.session.commit()