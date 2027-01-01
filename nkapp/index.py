import math
import os
from flask import render_template, request, redirect, abort
from nkapp import app, dao, login ,db
from flask_login import login_user, logout_user, current_user
from werkzeug.utils import secure_filename
from datetime import datetime, date, timedelta
from nkapp.models import UserRoleEnum, BenhNhan, ThongTinCaNhan
@app.route('/')
def index():
    dich_vus = dao.load_dich_vu(kw=request.args.get('kw'),page=int(request.args.get('page', 1)))
    page_size = app.config['PAGE_SIZE']
    return render_template('index.html', dich_vus=dich_vus, pages=math.ceil(dao.count_dich_vu()/page_size))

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
        UserRoleEnum.NHASI, UserRoleEnum.YTA
    )

    ds_bac_si = dao.load_bac_si()
    ds_dich_vu = dao.load_dich_vu_list()
    err_msg = ''

    # Lấy ngày xem + phân trang
    ngay_str = request.args.get('ngay')
    try:
        selected_date = datetime.strptime(ngay_str, '%Y-%m-%d').date() if ngay_str else date.today()
    except ValueError:
        selected_date = date.today()

    min_date = (date.today() - timedelta(days=3)).isoformat()
    max_date = (date.today() + timedelta(days=3)).isoformat()
    page = int(request.args.get('page', 1))

    if la_nhan_vien:
        ds_benh_nhan = dao.load_benh_nhan_list(kw=request.args.get('kw'))
        benh_nhan = None

        if request.method == 'POST':
            benh_nhan_id = request.form.get('benhNhanId')
            ho_ten = request.form.get('hoTenMoi')
            sdt = request.form.get('sdtMoi')
            cccd = request.form.get('cccdMoi')
            bac_si_id = request.form.get('bacSiId')
            dich_vu_id = request.form.get('dichVuId')
            ngay_hen = request.form.get('ngayHen')
            gio_kham = request.form.get('gioKham')

            if not (bac_si_id and dich_vu_id and ngay_hen and gio_kham):
                err_msg = 'Vui lòng nhập đầy đủ Bác sĩ, Dịch vụ, Ngày và Giờ khám!'
            elif not benh_nhan_id and not (ho_ten and (sdt or cccd)):
                err_msg = 'Vui lòng chọn bệnh nhân có sẵn hoặc nhập Họ tên + SĐT/CCCD!'
            else:
                gio_chuan = gio_kham[:5]
                ngay_hen_dt = datetime.strptime(f"{ngay_hen} {gio_chuan}", "%Y-%m-%d %H:%M")
                ok, loi = dao.kiem_tra_lich_hen(int(bac_si_id), ngay_hen_dt)

                if not ok:
                    err_msg = loi
                else:
                    if benh_nhan_id:
                        benh_nhan = db.session.query(BenhNhan).get(int(benh_nhan_id))
                    else:
                        benh_nhan = dao.tim_benh_nhan(cccd=cccd, sdt=sdt)
                        if not benh_nhan:
                            benh_nhan = dao.tao_benh_nhan_moi(
                                ho_ten=ho_ten, sdt=sdt, cccd=cccd
                            )

                    if benh_nhan:
                        ok, loi = dao.add_lich_hen(
                            benh_nhan.id, int(bac_si_id), int(dich_vu_id), ngay_hen, gio_kham
                        )
                        if ok:
                            return redirect(f"/datLichKham?ngay={selected_date.isoformat()}")
                        err_msg = loi

        lich_hens = dao.load_lich_hen(current_user, ngay=selected_date, page=page)
        pages = math.ceil(dao.count_lich_hen(current_user, ngay=selected_date) / app.config['PAGE_SIZE'])

        return render_template(
            'datLichKham.html',
            la_nhan_vien=True,
            ds_benh_nhan=ds_benh_nhan,
            ds_bac_si=ds_bac_si,
            ds_dich_vu=ds_dich_vu,
            lich_hens=lich_hens,
            benh_nhan=None,
            err_msg=err_msg,
            selected_date=selected_date.isoformat(),
            min_date=min_date,
            max_date=max_date,
            page=page,
            pages=pages
        )

    else:
        benh_nhan = dao.get_benh_nhan_by_user(current_user)
        if request.method == 'POST' and benh_nhan:
            bac_si_id = request.form.get('bacSiId')
            dich_vu_id = request.form.get('dichVuId')
            ngay_hen = request.form.get('ngayHen')
            gio_kham = request.form.get('gioKham')

            if not (bac_si_id and dich_vu_id and ngay_hen and gio_kham):
                err_msg = 'Vui lòng nhập đầy đủ thông tin!'
            else:
                ok, loi = dao.add_lich_hen(
                    benh_nhan.id, int(bac_si_id), int(dich_vu_id), ngay_hen, gio_kham
                )
                if ok:
                    return redirect(f"/datLichKham?ngay={selected_date.isoformat()}")
                err_msg = loi

        lich_hens = dao.load_lich_hen(current_user, ngay=selected_date, page=page)
        pages = math.ceil(dao.count_lich_hen(current_user, ngay=selected_date) / app.config['PAGE_SIZE'])

        return render_template(
            'datLichKham.html',
            la_nhan_vien=False,
            benh_nhan=benh_nhan,
            ds_bac_si=ds_bac_si,
            ds_dich_vu=ds_dich_vu,
            lich_hens=lich_hens,
            err_msg=err_msg,
            selected_date=selected_date.isoformat(),
            min_date=min_date,
            max_date=max_date,
            page=page,
            pages=pages
        )
@app.route('/xemLichKham')
def lich_kham_view():
    if not current_user.is_authenticated:
        return redirect('/login')

    ngay_str = request.args.get('ngay')
    try:
        selected_date = datetime.strptime(ngay_str, '%Y-%m-%d').date() if ngay_str else date.today()
    except ValueError:
        selected_date = date.today()

    min_date = (date.today() - timedelta(days=3)).isoformat()
    max_date = (date.today() + timedelta(days=3)).isoformat()
    page = int(request.args.get('page', 1))

    lich_hens = dao.load_lich_hen(current_user, ngay=selected_date, page=page)
    pages = math.ceil(dao.count_lich_hen(current_user, ngay=selected_date) / app.config['PAGE_SIZE'])

    return render_template(
        'lichKham.html',
        lich_hens=lich_hens,
        selected_date=selected_date.isoformat(),
        min_date=min_date,
        max_date=max_date,
        page=page,
        pages=pages
    )

@app.route('/profile', methods=['GET', 'POST'])
def profile_view():
    if not current_user.is_authenticated:
        return redirect('/login')


    tt = current_user.thongTin
    if not tt:
        tt = ThongTinCaNhan(hoTen=current_user.taiKhoan)
        db.session.add(tt)
        db.session.flush()
        current_user.thongTinCaNhan_id = tt.id
        db.session.commit()

    bn = dao.get_benh_nhan_by_user(current_user)

    if request.method == 'POST':
        tt.hoTen = (request.form.get('hoTen') or tt.hoTen).strip()[:150]
        tt.sdt = (request.form.get('sdt') or '').strip() or None
        tt.cccd = (request.form.get('cccd') or '').strip() or None
        tt.email = (request.form.get('email') or '').strip() or None
        if bn:
            bn.diaChi = (request.form.get('diaChi') or '').strip() or None
        db.session.commit()
        return redirect('/profile')

    return render_template('profile.html', tt=tt, bn=bn)


@app.route('/register', methods=['GET', 'POST'])
def register_view():
    if request.method == 'POST':
        name = request.form.get('name')
        username = request.form.get('username')
        password = request.form.get('password')
        confirm = request.form.get('confirm')
        sdt = request.form.get('sdt')
        cccd = request.form.get('cccd')

        # LẤY FILE ẢNH TỪ FORM
        avatar_file = request.files.get('avatar')

        if password != confirm:
            return render_template('register.html', err_msg='Mật khẩu KHÔNG khớp!')

        avatar_path = None
        if avatar_file and avatar_file.filename != '':
            filename = secure_filename(avatar_file.filename)

            # Lấy đường dẫn tuyệt đối tới thư mục nkapp/static/uploads
            upload_dir = os.path.join(app.static_folder, 'uploads')
            os.makedirs(upload_dir, exist_ok=True)

            # Lưu file vào đúng thư mục static/uploads
            save_path = os.path.join(upload_dir, filename)
            avatar_file.save(save_path)

            # Đường dẫn để hiển thị trên web
            avatar_path = f'/static/uploads/{filename}'

        if dao.add_user(name=name, username=username, password=password,
                        avatar=avatar_path, sdt=sdt, cccd=cccd):
            return redirect('/login')
        return render_template('register.html', err_msg='Tài khoản hoặc CCCD đã tồn tại!')

    return render_template('register.html')


@app.route('/lapPhieuThanhToan', methods=['GET', 'POST'])
def lap_phieu_thanh_toan_view():
    if not current_user.is_authenticated:
        return redirect('/login')
    if current_user.vaiTro != UserRoleEnum.YTA:
        abort(403)

    ngay_str = request.values.get('ngay')
    try:
        selected_date = datetime.strptime(ngay_str, '%Y-%m-%d').date() if ngay_str else date.today()
    except ValueError:
        selected_date = date.today()

    min_date = (date.today() - timedelta(days=3)).isoformat()
    max_date = (date.today() + timedelta(days=3)).isoformat()
    page = int(request.args.get('page', 1))

    if request.method == 'POST':
        action = request.form.get('action')

        if action == 'tao_phieu_kham':
            bn_id = request.form.get('benhNhanId', type=int)
            nv_id = request.form.get('nhanVienId', type=int)
            if bn_id and nv_id:
                dao.tao_phieu_kham(bn_id, nv_id)
            return redirect(f"/lapPhieuThanhToan?ngay={selected_date.isoformat()}")

        phieu_kham_id = request.form.get('phieuKhamId', type=int)
        if phieu_kham_id:
            dao.tao_hoa_don(phieu_kham_id)
        return redirect(f"/lapPhieuThanhToan?ngay={selected_date.isoformat()}")

    phieu_chua_lap = []
    for phieu in dao.load_phieu_chua_lap_hoa_don(ngay=selected_date, page=page):
        tien_kham, tien_thuoc, tien_vat, tong = dao.tinh_tien(phieu)
        phieu_chua_lap.append({
            'phieu': phieu,
            'tien_kham': tien_kham,
            'tien_thuoc': tien_thuoc,
            'tien_vat': tien_vat,
            'tong_tien': tong
        })

    pages = math.ceil(
        dao.count_phieu_chua_lap_hoa_don(ngay=selected_date) / app.config['PAGE_SIZE']
    )

    return render_template(
        'lapPhieuThanhToan.html',
        phieu_chua_lap=phieu_chua_lap,
        hoa_dons=dao.load_hoa_don(),
        ds_benh_nhan=dao.load_benh_nhan_list(),
        ds_bac_si=dao.load_bac_si(),
        selected_date=selected_date.isoformat(),
        min_date=min_date,
        max_date=max_date,
        page=page,
        pages=pages
    )


@app.route('/khamBenh', methods=['GET', 'POST'])
def kham_benh_view():
    if not current_user.is_authenticated:
        return redirect('/login')
    if current_user.vaiTro != UserRoleEnum.NHASI:
        abort(403)

    if request.method == 'POST':
        phieu_kham_id = request.form.get('phieuKhamId', type=int)
        trieu_chung = request.form.get('trieuChung')
        du_doan = request.form.get('duDoan')
        dich_vu_id = request.form.get('dichVuId', type=int)
        thuoc_id = request.form.get('thuocId', type=int)
        so_luong = request.form.get('soLuong', type=int)

        if phieu_kham_id:
            dao.cap_nhat_kham_benh(
                phieu_kham_id, trieu_chung, du_doan,
                dich_vu_id=dich_vu_id, thuoc_id=thuoc_id, so_luong=so_luong
            )
        return redirect('/khamBenh')

    return render_template(
        'khamBenh.html',
        phieu_khams=dao.load_phieu_kham_chua_hoa_don(),
        ds_dich_vu=dao.load_dich_vu_list(),
        ds_thuoc=dao.load_thuoc_list()
    )


@app.route('/tiepNhan/<int:lich_id>', methods=['POST'])
def tiep_nhan_view(lich_id):
    if not current_user.is_authenticated:
        return redirect('/login')

    if current_user.vaiTro != UserRoleEnum.YTA:
        abort(403)

    phieu = dao.tiep_nhan_lich_hen(lich_id)
    # Y tá tiếp nhận xong thì quay lại danh sách lịch để tiếp tục làm việc
    return redirect('/xemLichKham')


if __name__ == '__main__':
    with app.app_context():
        from nkapp import admin
        app.run(debug=True)