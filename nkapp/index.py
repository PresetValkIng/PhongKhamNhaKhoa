import math
import os
from flask import render_template, request, redirect
from nkapp import app, dao, login ,db
from flask_login import login_user, logout_user, current_user
from werkzeug.utils import secure_filename
from nkapp.models import UserRoleEnum , BenhNhan
@app.route('/')
def index():
    dich_vus = dao.load_dich_vu(kw=request.args.get('kw'),page=int(request.args.get('page', 1)))
    page_size = app.config['PAGE_SIZE']
    return render_template('index.html', dich_vus=dich_vus, pages=math.ceil(dao.count_dich_vu()/page_size))

@app.route('/LapPhieuDT', methods=['GET', 'POST'])
def lap_phieu_dt_view():
    benhnhans= dao.load_benh_nhan_pagi(kw=request.args.get('keyBenhNhan'), page=int(request.args.get('pageBN', 1)))
    dichvus=dao.load_dich_vu(kw=request.args.get('keyDichVu'), page=int(request.args.get('pageDV', 1)))
    page_size = app.config['PAGE_SIZE']
    return render_template('LapPhieuDieuTri.html', dichvus=dichvus,
                           benhnhans=benhnhans,
                           pageDV= math.ceil(dao.count_dich_vu()/page_size),
                           pageBN= math.ceil(dao.count_benh_nhan()/page_size))

@app.route('/LapPhieuT', methods=['GET', 'POST'])
def lap_phieu_thuoc_view():
    benhnhans = dao.load_benh_nhan_pagi(kw=request.args.get('keyBenhNhan'), page=int(request.args.get('pageBN', 1)))
    thuocs = dao.load_thuoc(kw=request.args.get('keyThuoc'), page=int(request.args.get('pageT', 1)))
    page_size = app.config['PAGE_SIZE']
    return render_template('LapPhieuThuoc.html', thuocs=thuocs,
                           benhnhans=benhnhans,
                           pageT=math.ceil(dao.count_thuoc() / page_size),
                           pageBN=math.ceil(dao.count_benh_nhan() / page_size))

@app.route('/login', methods=['GET', 'POST'])
def login_view():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        user = dao.authenticate(username=username, password=password)
        if user:
            login_user(user=user)
            # Phân luồng theo vai trò
            if user.vaiTro == UserRoleEnum.ADMIN:
                return redirect('/admin')
            else:
                return redirect('/')
    return render_template('login.html')
@app.route('/logout')
def logout_view():
    logout_user()
    return redirect('/login')

@login.user_loader
def get_user(user_id):
    return dao.get_user_by_id(user_id)


@app.route('/datLichKham', methods=['GET', 'POST'])
def dat_lich_view():
    if not current_user.is_authenticated:
        return redirect('/login')

    la_nhan_vien = current_user.vaiTro in (
        UserRoleEnum.ADMIN, UserRoleEnum.NHASI, UserRoleEnum.YTA
    )

    if la_nhan_vien:
        kw = request.args.get('kw')
        ds_benh_nhan = dao.load_benh_nhan_list(kw=kw)
        benh_nhan = None

        if request.method == 'POST':
            benh_nhan_id = request.form.get('benhNhanId')
            if benh_nhan_id:
                benh_nhan = db.session.query(BenhNhan).get(int(benh_nhan_id))
            else:
                ho_ten = request.form.get('hoTenMoi')
                sdt = request.form.get('sdtMoi')
                if ho_ten and sdt:
                    benh_nhan = dao.tao_benh_nhan_moi(ho_ten=ho_ten, sdt=sdt)

            if benh_nhan:
                ngay_hen = request.form.get('ngayHen')
                ca_hen = request.form.get('caHenKham')
                if ngay_hen and ca_hen:
                    dao.add_lich_hen(benh_nhan.id, ngay_hen, ca_hen)
                    return redirect('/datLichKham')

        lich_hens = dao.load_lich_hen(current_user)
        return render_template('datLichKham.html',
                               la_nhan_vien=True,
                               ds_benh_nhan=ds_benh_nhan,
                               benh_nhan=None,
                               lich_hens=lich_hens)

    else:
        # Bệnh nhân: tự lấy hoặc tạo hồ sơ BenhNhan nếu thiếu
        benh_nhan = dao.get_benh_nhan_by_user(current_user)

        if request.method == 'POST' and benh_nhan:
            ngay_hen = request.form.get('ngayHen')
            ca_hen = request.form.get('caHenKham')
            if ngay_hen and ca_hen:
                dao.add_lich_hen(benh_nhan.id, ngay_hen, ca_hen)
                return redirect('/datLichKham')

        lich_hens = dao.load_lich_hen(current_user)
        return render_template('datLichKham.html',
                               la_nhan_vien=False,
                               benh_nhan=benh_nhan,
                               lich_hens=lich_hens)
@app.route('/xemLichKham')
def lich_kham_view():
    if not current_user.is_authenticated:
        return redirect('/login')

    lich_hens = dao.load_lich_hen(current_user)
    return render_template('lichKham.html', lich_hens=lich_hens)


# Trang thông tin cá nhân (nếu bấm vào menu avatar cũng cần có)
@app.route('/profile')
def profile_view():
    if not current_user.is_authenticated:
        return redirect('/login')
    return render_template('profile.html')
@app.route('/register', methods=['GET', 'POST'])
def register_view():
    if request.method == 'POST':
        name = request.form.get('name')
        username = request.form.get('username')
        password = request.form.get('password')
        confirm = request.form.get('confirm')

        # LẤY FILE ẢNH TỪ FORM
        avatar_file = request.files.get('avatar')

        if password != confirm:
            return render_template('register.html', err_msg='Mật khẩu KHÔNG khớp!')

        avatar_path = None
        if avatar_file and avatar_file.filename != '':
            filename = secure_filename(avatar_file.filename)

            # Lấy đường dẫn tuyệt đối tới thư mục nkapp/static/uploads
            upload_dir = os.path.join(app.static_folder, 'uploads')
            os.makedirs(upload_dir, exist_ok=True)  # Đảm bảo thư mục uploads luôn tồn tại

            # Lưu file vào đúng thư mục static/uploads
            save_path = os.path.join(upload_dir, filename)
            avatar_file.save(save_path)

            # Đường dẫn để hiển thị trên web
            avatar_path = f'/static/uploads/{filename}'

        dao.add_user(name=name, username=username, password=password, avatar=avatar_path)
        return redirect('/login')

    return render_template('register.html')


@app.route('/settings')
def settings_view():
    return render_template('settings.html')


if __name__ == '__main__':
    with app.app_context():
        from nkapp import admin
        app.run(debug=True)