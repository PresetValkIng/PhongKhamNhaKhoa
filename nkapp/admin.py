from flask_admin.contrib.sqla import ModelView
from flask_admin import BaseView, expose, AdminIndexView
from nkapp.models import NhanVien, BenhNhan, LoaiDichVu, PhieuDatLich, PhieuKhamBenh, ThongTinCaNhan, UserRoleEnum
from flask_admin import Admin
from nkapp import app, db
from flask_login import logout_user, current_user
from flask import redirect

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

class AuthenticaBaseView(BaseView):
    def is_accessible(self) -> bool:
        return current_user.is_authenticated

class LogoutView(AuthenticaBaseView):
    @expose('/')
    def index(self):
        logout_user()
        return redirect('/admin')

# Thêm các bảng mới vào giao diện quản trị
admin.add_view(AdminModelView(ThongTinCaNhan, db.session, name="Thông Tin Cá Nhân"))
admin.add_view(AdminModelView(NhanVien, db.session, name="Nhân Viên"))
admin.add_view(AdminModelView(BenhNhan, db.session, name="Bệnh Nhân"))
admin.add_view(AdminModelView(LoaiDichVu, db.session, name="Loại Dịch Vụ"))
admin.add_view(AdminModelView(PhieuDatLich, db.session, name="Lịch Đặt Hẹn"))
admin.add_view(AdminModelView(PhieuKhamBenh, db.session, name="Phiếu Khám Bệnh"))
admin.add_view(LogoutView(name='Đăng xuất'))