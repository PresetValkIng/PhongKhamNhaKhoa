from flask_admin.contrib.sqla import ModelView
from flask_admin import BaseView, expose, AdminIndexView, Admin
from nkapp.models import (
    NhanVien, BenhNhan, LoaiDichVu, PhieuDatLich,
    PhieuKhamBenh, ThongTinCaNhan, UserRoleEnum
)
from nkapp import app, db
from flask_login import logout_user, current_user
from flask import redirect
import hashlib

class MyAdminIndexView(AdminIndexView):
    def is_accessible(self) -> bool:
        return current_user.is_authenticated and current_user.vaiTro == UserRoleEnum.ADMIN

    @expose('/')
    def index(self):
        return self.render('admin/index.html')

admin = Admin(app=app, name="Nha Khoa Admin", index_view=MyAdminIndexView())

class AdminModelView(ModelView):
    def is_accessible(self) -> bool:
        return current_user.is_authenticated and current_user.vaiTro == UserRoleEnum.ADMIN

    def on_model_change(self, form, model, is_created):
        if hasattr(model, 'matKhau') and model.matKhau and len(model.matKhau) != 32:
            model.matKhau = str(hashlib.md5(model.matKhau.strip().encode('utf-8')).hexdigest())

# 1. View Nhân Viên: chỉ lọc Admin / Nha sĩ / Y tá (bỏ bệnh nhân ra)
class NhanVienView(AdminModelView):
    column_list = ['id', 'taiKhoan', 'thongTin', 'vaiTro', 'avatar']
    column_labels = {
        'taiKhoan': 'Tài khoản',
        'thongTin': 'Thông tin cá nhân',
        'vaiTro': 'Vai trò',
        'avatar': 'Ảnh đại diện'
    }
    column_searchable_list = ['taiKhoan']
    column_filters = ['vaiTro']

    def get_query(self):
        # Chỉ hiện tài khoản KHÔNG phải bệnh nhân
        return super().get_query().filter(NhanVien.vaiTro != UserRoleEnum.BENHNHAN)

    def get_count_query(self):
        return super().get_count_query().filter(NhanVien.vaiTro != UserRoleEnum.BENHNHAN)
    def on_model_change(self, form, model, is_created: bool):
        model.matKhau = hashlib.md5(model.matKhau.strip().encode('utf-8')).hexdigest()

# 2. View Bệnh Nhân: hiện thông tin cá nhân rõ ràng
class BenhNhanView(AdminModelView):
    column_list = ['id', 'thongTin', 'diaChi']
    column_labels = {
        'thongTin': 'Thông tin cá nhân',
        'diaChi': 'Địa chỉ'
    }
    column_searchable_list = ['diaChi']

# 3. View Tài khoản bệnh nhân (nếu muốn quản lý riêng tài khoản đăng nhập của BN)
class TaiKhoanBenhNhanView(AdminModelView):
    column_list = ['id', 'taiKhoan', 'thongTin', 'avatar']
    column_labels = {
        'taiKhoan': 'Tài khoản',
        'thongTin': 'Thông tin cá nhân',
        'avatar': 'Ảnh đại diện'
    }
    def get_query(self):
        return super().get_query().filter(NhanVien.vaiTro == UserRoleEnum.BENHNHAN)
    def get_count_query(self):
        return super().get_count_query().filter(NhanVien.vaiTro == UserRoleEnum.BENHNHAN)

class AuthenticaBaseView(BaseView):
    def is_accessible(self) -> bool:
        return current_user.is_authenticated and current_user.vaiTro == UserRoleEnum.ADMIN

class LogoutView(AuthenticaBaseView):
    @expose('/')
    def index(self):
        logout_user()
        return redirect('/login')

admin.add_view(AdminModelView(ThongTinCaNhan, db.session, name="Thông Tin Cá Nhân"))
admin.add_view(NhanVienView(NhanVien, db.session, name="Nhân Viên", endpoint='nhanvien_view'))
admin.add_view(BenhNhanView(BenhNhan, db.session, name="Bệnh Nhân"))
admin.add_view(TaiKhoanBenhNhanView(NhanVien, db.session, name="Tài Khoản Bệnh Nhân", endpoint='taikhoan_benhnhan_view'))
admin.add_view(AdminModelView(LoaiDichVu, db.session, name="Loại Dịch Vụ"))
admin.add_view(AdminModelView(PhieuDatLich, db.session, name="Lịch Đặt Hẹn"))
admin.add_view(AdminModelView(PhieuKhamBenh, db.session, name="Phiếu Khám Bệnh"))
admin.add_view(LogoutView(name='Đăng xuất'))