from sqlalchemy import Column, Integer, String, Float, ForeignKey, Date, Enum
from sqlalchemy.orm import relationship
from nkapp import db, app
from enum import Enum as RoleEnum
from flask_login import UserMixin


class BaseModel(db.Model):
    __abstract__ = True
    id = Column(Integer, primary_key=True, autoincrement=True)


class UserRoleEnum(RoleEnum):
    ADMIN = 1
    NHASI = 2
    LETAN = 3



class NhanVien(BaseModel, UserMixin):

    def __str__(self):
        return self.hoTen



# 2. Bảng Bệnh Nhân
class BenhNhan(BaseModel):

    def __str__(self):
        return self.hoTen



class DichVu(BaseModel):
    def __str__(self):
        return self.tenDichVu



class LichHen(BaseModel):
    def __str__(self):
        return f"Lịch hẹn của {self.benh_nhan.hoTen} - {self.ngayHen}"


# Chạy file này để tạo DB và tạo tài khoản Admin
if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        import hashlib

        # Tạo 1 tài khoản admin/123456
        admin = NhanVien(hoTen='Quản Trị Viên', taiKhoan='admin',
                         matKhau=str(hashlib.md5('123456'.encode('utf-8')).hexdigest()),
                         vaiTro=UserRoleEnum.ADMIN)
        db.session.add(admin)
        db.session.commit()
        print("Đã tạo database và tài khoản admin!")