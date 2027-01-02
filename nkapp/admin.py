import hashlib
from flask import redirect
from flask_admin import Admin, AdminIndexView, BaseView, expose
from flask_admin.contrib.sqla import ModelView
from flask_login import current_user, logout_user
from wtforms import StringField, DateField
from sqlalchemy import case
from nkapp import app, db
from nkapp.models import (
    BenhNhan, LoaiDichVu, NhanVien, PhieuDatLich, PhieuKhamBenh,
    ThongTinCaNhan, UserRoleEnum
)



class MyAdminIndexView(AdminIndexView):
    def is_accessible(self) -> bool:
        return la_nhan_vien_quan_ly()
    @expose('/')
    def index(self):
        return self.render('admin/index.html')

admin = Admin(app=app, name="Nha Khoa Admin", index_view=MyAdminIndexView())



def la_nhan_vien_quan_ly():
    return current_user.is_authenticated and current_user.vaiTro in (
        UserRoleEnum.ADMIN, UserRoleEnum.NHASI, UserRoleEnum.YTA
    )



class AdminModelView(ModelView):
    def is_accessible(self) -> bool:
        return la_nhan_vien_quan_ly()

class ThongTinCaNhanView(AdminModelView):
    can_create = False
    column_list = ['id', 'hoTen', 'sdt', 'cccd', 'vaiTroHienThi', 'ngaySinh', 'email', 'ghiChu']
    column_labels = {
        'hoTen': 'Họ tên',
        'sdt': 'Số điện thoại',
        'cccd': 'CCCD',
        'vaiTroHienThi': 'Vai trò',
        'ngaySinh': 'Ngày sinh',
        'email': 'Email',
        'ghiChu': 'Ghi chú'
    }
    column_searchable_list = ['hoTen', 'sdt', 'cccd']

    def get_query(self):
        from sqlalchemy import case
        q = super().get_query()
        q = q.outerjoin(NhanVien, NhanVien.thongTinCaNhan_id == ThongTinCaNhan.id)
        q = q.outerjoin(BenhNhan, BenhNhan.thongTinCaNhan_id == ThongTinCaNhan.id)
        role_order = case(
            (NhanVien.vaiTro == UserRoleEnum.ADMIN, 1),
            (NhanVien.vaiTro == UserRoleEnum.NHASI, 2),
            (NhanVien.vaiTro == UserRoleEnum.YTA, 3),
            (NhanVien.vaiTro == UserRoleEnum.BENHNHAN, 4),
            (BenhNhan.id.isnot(None), 4),
            else_=5
        )
        return q.order_by(role_order, ThongTinCaNhan.id)

class NhanVienAccountView(AdminModelView):
    column_list = ['id', 'taiKhoan', 'thongTin', 'vaiTro']
    column_labels = {
        'taiKhoan': 'Tài khoản',
        'thongTin': 'Thông tin cá nhân',
        'vaiTro': 'Vai trò',
        'matKhau': 'Mật khẩu'
    }
    column_searchable_list = ['taiKhoan']
    column_filters = ['vaiTro']

    # Ẩn các quan hệ và avatar khỏi form
    form_excluded_columns = [
        'thongTinCaNhan_id',
        'thongTin',
        'caLamViecs',
        'phieuKhams',
        'lich_hen_bac_si',
        'avatar'
    ]
    form_extra_fields = {
        'hoTen': StringField('Họ tên', render_kw={'required': True}),
        'sdt': StringField('Số điện thoại')
    }

    def edit_form(self, obj=None):
        form = super().edit_form(obj=obj)
        if obj and obj.thongTin:
            form.hoTen.data = obj.thongTin.hoTen
            form.sdt.data = obj.thongTin.sdt
        return form

    def create_model(self, form):
        mk = (form.matKhau.data or '123456').strip()
        if len(mk) != 32:
            mk = hashlib.md5(mk.encode('utf-8')).hexdigest()

        ho_ten = (form.hoTen.data or '').strip()
        sdt = (form.sdt.data or '').strip() or None

        tt = ThongTinCaNhan(hoTen=ho_ten[:150], sdt=sdt)
        db.session.add(tt)
        db.session.flush()

        vt = form.vaiTro.data if hasattr(form, 'vaiTro') else UserRoleEnum.BENHNHAN
        if isinstance(vt, str):
            vt = UserRoleEnum[vt]

        model = NhanVien(
            taiKhoan=(form.taiKhoan.data or '').strip(),
            matKhau=mk,
            vaiTro=vt,
            thongTinCaNhan_id=tt.id
        )
        db.session.add(model)
        if vt == UserRoleEnum.BENHNHAN:
            db.session.add(BenhNhan(thongTinCaNhan_id=tt.id))
        db.session.commit()
        return model

    def update_model(self, form, model):
        if form.matKhau.data:
            mk = form.matKhau.data.strip()
            if len(mk) != 32:
                mk = hashlib.md5(mk.encode('utf-8')).hexdigest()
            model.matKhau = mk

        if model.thongTin:
            if form.hoTen.data and form.hoTen.data.strip():
                model.thongTin.hoTen = form.hoTen.data.strip()[:150]
            model.thongTin.sdt = (form.sdt.data or '').strip() or None

        model.taiKhoan = (form.taiKhoan.data or '').strip()
        if hasattr(form, 'vaiTro'):
            vt = form.vaiTro.data
            if isinstance(vt, str):
                vt = UserRoleEnum[vt]
            model.vaiTro = vt

        db.session.commit()
        return True


class NhanVienView(NhanVienAccountView):
    def is_accessible(self) -> bool:
        return current_user.is_authenticated and current_user.vaiTro == UserRoleEnum.ADMIN

    def scaffold_form(self):
        form_class = super().scaffold_form()
        if hasattr(form_class, 'vaiTro'):
            # Chỉ giữ lại 3 vai trò nhân viên, bỏ BENHNHAN
            form_class.vaiTro.kwargs['choices'] = [
                ('NHASI', 'NHASI'),
                ('YTA', 'YTA'),
                ('ADMIN', 'ADMIN'),
            ]
        return form_class

    def get_query(self):
        return super().get_query().filter(NhanVien.vaiTro != UserRoleEnum.BENHNHAN)

    def get_count_query(self):
        return super().get_count_query().filter(NhanVien.vaiTro != UserRoleEnum.BENHNHAN)
class TaiKhoanBenhNhanView(NhanVienAccountView):
    form_excluded_columns = [
        'thongTinCaNhan_id',
        'thongTin',
        'caLamViecs',
        'phieuKhams',
        'lich_hen_bac_si',
        'avatar',
        'vaiTro'
    ]

    def get_query(self):
        return super().get_query().filter(NhanVien.vaiTro == UserRoleEnum.BENHNHAN)

    def get_count_query(self):
        return super().get_count_query().filter(NhanVien.vaiTro == UserRoleEnum.BENHNHAN)

    def create_model(self, form):
        mk = (form.matKhau.data or '123456').strip()
        if len(mk) != 32:
            mk = hashlib.md5(mk.encode('utf-8')).hexdigest()

        ho_ten = (form.hoTen.data or '').strip()
        sdt = (form.sdt.data or '').strip() or None

        tt = ThongTinCaNhan(hoTen=ho_ten[:150], sdt=sdt)
        db.session.add(tt)
        db.session.flush()

        model = NhanVien(
            taiKhoan=(form.taiKhoan.data or '').strip(),
            matKhau=mk,
            vaiTro=UserRoleEnum.BENHNHAN,
            thongTinCaNhan_id=tt.id
        )
        db.session.add(model)
        db.session.add(BenhNhan(thongTinCaNhan_id=tt.id))
        db.session.commit()
        return model

class BenhNhanView(AdminModelView):
    can_create = True
    column_list = ['id', 'thongTin', 'diaChi', 'tuoi', 'ngayKhamCuoi']
    column_labels = {
        'thongTin': 'Thông tin cá nhân',
        'diaChi': 'Địa chỉ',
        'tuoi': 'Tuổi',
        'ngayKhamCuoi': 'Ngày khám cuối'
    }
    form_excluded_columns = [
        'thongTinCaNhan_id', 'thongTin', 'phieuDatLiches', 'phieuKhams'
    ]
    form_extra_fields = {
        'hoTen': StringField('Họ tên', render_kw={'required': True}),
        'sdt': StringField('Số điện thoại'),
        'cccd': StringField('CCCD'),
        'ngaySinh': DateField('Ngày sinh'),
        'taiKhoan': StringField('Tài khoản (nếu muốn cấp tài khoản)'),
        'matKhau': StringField('Mật khẩu')
    }

    def edit_form(self, obj=None):
        form = super().edit_form(obj=obj)
        if obj and obj.thongTin:
            form.hoTen.data = obj.thongTin.hoTen
            form.sdt.data = obj.thongTin.sdt
            form.cccd.data = obj.thongTin.cccd
            form.ngaySinh.data = obj.thongTin.ngaySinh
            if obj.thongTin.nhan_vien:
                nv = obj.thongTin.nhan_vien[0] if isinstance(obj.thongTin.nhan_vien, list) else obj.thongTin.nhan_vien
                form.taiKhoan.data = nv.taiKhoan
        return form

    def create_model(self, form):
        ho_ten = (form.hoTen.data or '').strip()
        sdt = (form.sdt.data or '').strip() or None
        cccd = (form.cccd.data or '').strip() or None
        ngay_sinh = form.ngaySinh.data
        tk = (form.taiKhoan.data or '').strip()

        if cccd and db.session.query(ThongTinCaNhan).filter_by(cccd=cccd).first():
            raise Exception('CCCD này đã có hồ sơ bệnh nhân!')
        if sdt and db.session.query(ThongTinCaNhan).filter_by(sdt=sdt).first():
            raise Exception('Số điện thoại này đã có hồ sơ bệnh nhân!')

        tt = ThongTinCaNhan(
            hoTen=ho_ten[:150], sdt=sdt, cccd=cccd, ngaySinh=ngay_sinh
        )
        db.session.add(tt)
        db.session.flush()

        model = BenhNhan(
            thongTinCaNhan_id=tt.id,
            diaChi=(form.diaChi.data or '').strip() or None
        )
        db.session.add(model)

        if tk:
            mk = (form.matKhau.data or '123456').strip()
            if len(mk) != 32:
                mk = hashlib.md5(mk.encode('utf-8')).hexdigest()
            db.session.add(NhanVien(
                taiKhoan=tk,
                matKhau=mk,
                vaiTro=UserRoleEnum.BENHNHAN,
                thongTinCaNhan_id=tt.id
            ))

        db.session.commit()
        return model

    def update_model(self, form, model):
        model.diaChi = (form.diaChi.data or '').strip() or None
        if model.thongTin:
            if form.hoTen.data and form.hoTen.data.strip():
                model.thongTin.hoTen = form.hoTen.data.strip()[:150]
            model.thongTin.sdt = (form.sdt.data or '').strip() or None
            model.thongTin.cccd = (form.cccd.data or '').strip() or None
            model.thongTin.ngaySinh = form.ngaySinh.data
        db.session.commit()
        return True

class AuthenticaBaseView(BaseView):
    def is_accessible(self) -> bool:
        return la_nhan_vien_quan_ly()

class LogoutView(AuthenticaBaseView):
    @expose('/')
    def index(self):
        logout_user()
        return redirect('/login')

admin.add_view(ThongTinCaNhanView(ThongTinCaNhan, db, name="Thông Tin Cá Nhân"))
admin.add_view(NhanVienView(NhanVien, db, name="Nhân Viên", endpoint='nhanvien_view'))
admin.add_view(BenhNhanView(BenhNhan, db, name="Bệnh Nhân"))
admin.add_view(AdminModelView(LoaiDichVu, db, name="Loại Dịch Vụ"))

admin.add_view(LogoutView(name='Đăng xuất'))