from flask_admin.contrib.sqla import ModelView
from flask_admin import BaseView, expose, AdminIndexView
from nkapp.models import NhanVien, BenhNhan, DichVu, LichHen, UserRoleEnum
from flask_admin import Admin
from nkapp import app, db
from flask_login import logout_user, current_user
from flask import redirect

class MyAdminIndexView(AdminIndexView):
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

# Thêm các bảng quản lý
admin.add_view(AdminModelView(NhanVien, db.session, name="Nhân Viên"))
admin.add_view(AdminModelView(BenhNhan, db.session, name="Bệnh Nhân"))
admin.add_view(AdminModelView(DichVu, db.session, name="Dịch Vụ"))
admin.add_view(AdminModelView(LichHen, db.session, name="Lịch Hẹn"))
admin.add_view(LogoutView(name='Đăng xuất'))