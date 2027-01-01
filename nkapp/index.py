import math
import os
from flask import render_template, request, redirect, abort
from nkapp import app, dao, login ,db
from flask_login import login_user, logout_user, current_user
from werkzeug.utils import secure_filename
from nkapp.models import ( UserRoleEnum , BenhNhan, HoaDonThanhToan, PhieuKhamBenh )
from datetime import datetime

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
        UserRoleEnum.ADMIN, UserRoleEnum.NHASI, UserRoleEnum.YTA
    )

    ds_bac_si = dao.load_bac_si()
    ds_dich_vu = dao.load_dich_vu_list()
    err_msg = ''

    if la_nhan_vien:
        ds_benh_nhan = dao.load_benh_nhan_list(kw=request.args.get('kw'))
        benh_nhan = None

        if request.method == 'POST':
            benh_nhan_id = request.form.get('benhNhanId')
            ho_ten = request.form.get('hoTenMoi')
            sdt = request.form.get('sdtMoi')
            bac_si_id = request.form.get('bacSiId')
            dich_vu_id = request.form.get('dichVuId')
            ngay_hen = request.form.get('ngayHen')
            gio_kham = request.form.get('gioKham')

            if not (bac_si_id and dich_vu_id and ngay_hen and gio_kham):
                err_msg = 'Vui lòng nhập đầy đủ Bác sĩ, Dịch vụ, Ngày và Giờ khám!'
            elif not benh_nhan_id and not (ho_ten and sdt):
                err_msg = 'Vui lòng chọn bệnh nhân có sẵn hoặc nhập Họ tên + SĐT!'
            else:
                # 1. Chuẩn hóa và kiểm tra trùng giờ / quá 5 lịch trước khi tạo bệnh nhân
                gio_chuan = gio_kham[:5]
                ngay_hen_dt = datetime.strptime(f"{ngay_hen} {gio_chuan}", "%Y-%m-%d %H:%M")
                ok, loi = dao.kiem_tra_lich_hen(int(bac_si_id), ngay_hen_dt)

                if not ok:
                    err_msg = loi
                else:
                    # 2. Lấy bệnh nhân cũ hoặc tạo mới
                    if benh_nhan_id:
                        benh_nhan = db.session.query(BenhNhan).get(int(benh_nhan_id))
                    else:
                        benh_nhan = dao.tao_benh_nhan_moi(ho_ten=ho_ten, sdt=sdt)

                    # 3. Lưu lịch
                    if benh_nhan:
                        ok, loi = dao.add_lich_hen(
                            benh_nhan.id, int(bac_si_id), int(dich_vu_id), ngay_hen, gio_kham
                        )
                        if ok:
                            return redirect('/datLichKham')
                        err_msg = loi

        lich_hens = dao.load_lich_hen(current_user)
        return render_template(
            'datLichKham.html',
            la_nhan_vien=True,
            ds_benh_nhan=ds_benh_nhan,
            ds_bac_si=ds_bac_si,
            ds_dich_vu=ds_dich_vu,
            lich_hens=lich_hens,
            benh_nhan=None,
            err_msg=err_msg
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
                    return redirect('/datLichKham')
                err_msg = loi

        lich_hens = dao.load_lich_hen(current_user)
        return render_template(
            'datLichKham.html',
            la_nhan_vien=False,
            benh_nhan=benh_nhan,
            ds_bac_si=ds_bac_si,
            ds_dich_vu=ds_dich_vu,
            lich_hens=lich_hens,
            err_msg=err_msg
        )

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

@app.route('/lapPhieuThanhToan', methods=['GET', 'POST'])
def lap_phieu_thanh_toan_view():
    if not current_user.is_authenticated:
        return redirect('/login')

    # Chặn các vai trò khác truy cập trang lập hóa đơn
    if current_user.vaiTro != UserRoleEnum.YTA:
        abort(403)

    if request.method == 'POST':
        phieu_kham_id = request.form.get('phieuKhamId', type=int)

        if phieu_kham_id:
            hoa_don = dao.tao_hoa_don(phieu_kham_id)

            # Tạo thành công thì sang danh sách hóa đơn
            if hoa_don:
                return redirect('/hoaDon')

        # Không tạo được thì quay lại trang lập hóa đơn
        return redirect('/lapPhieuThanhToan')

    phieu_chua_lap = []

    for phieu in dao.load_phieu_chua_lap_hoa_don():
        tien_kham, tien_thuoc, tien_vat, tong = dao.tinh_tien(phieu)

        phieu_chua_lap.append({
            'phieu': phieu,
            'tien_kham': tien_kham,
            'tien_thuoc': tien_thuoc,
            'tien_vat': tien_vat,
            'tong_tien': tong
        })

    hoa_dons = dao.load_hoa_don()

    return render_template(
        'lapPhieuThanhToan.html',
        phieu_chua_lap=phieu_chua_lap,
        hoa_dons=hoa_dons
    )

@app.route('/hoaDon', methods=['GET', 'POST'])
def danh_sach_hoa_don_view():
    if not current_user.is_authenticated:
        return redirect('/login')

    vai_tro = current_user.vaiTro

    if vai_tro not in (UserRoleEnum.YTA, UserRoleEnum.BENHNHAN):
        abort(403)

    if request.method == 'POST':
        hoa_don_id = request.form.get('hoaDonId', type=int)
        hanh_dong = request.form.get('action')

        hoa_don = db.session.get(HoaDonThanhToan, hoa_don_id)

        if not hoa_don:
            abort(404)

        # Bệnh nhân báo đã chuyển khoản
        if hanh_dong == 'bao_da_chuyen':
            if vai_tro != UserRoleEnum.BENHNHAN:
                abort(403)

            benh_nhan = dao.get_benh_nhan_by_user(current_user)

            if (
                not benh_nhan
                or hoa_don.phieu_kham_benh.benhNhan_id != benh_nhan.id
            ):
                abort(404)

            if hoa_don.trangThai == 'Chưa thanh toán':
                hoa_don.trangThai = 'Chờ xác nhận'
                hoa_don.phuongThucThanhToan = 'Chuyển khoản QR'
                db.session.commit()

        # Y tá xác nhận đã nhận tiền
        elif hanh_dong == 'xac_nhan':
            if vai_tro != UserRoleEnum.YTA:
                abort(403)

            if hoa_don.trangThai == 'Chờ xác nhận':
                hoa_don.trangThai = 'Đã thanh toán'
                db.session.commit()

        else:
            abort(400)

        return redirect('/hoaDon')

    query = db.session.query(HoaDonThanhToan).join(
        PhieuKhamBenh,
        HoaDonThanhToan.phieuKhamBenh_id == PhieuKhamBenh.id
    )

    # Bệnh nhân chỉ xem hóa đơn của mình
    if vai_tro == UserRoleEnum.BENHNHAN:
        benh_nhan = dao.get_benh_nhan_by_user(current_user)

        if benh_nhan:
            query = query.filter(
                PhieuKhamBenh.benhNhan_id == benh_nhan.id
            )
        else:
            query = query.filter(HoaDonThanhToan.id == -1)

    # Y tá xem hóa đơn của tất cả bệnh nhân
    # Phân trang, tối đa 4 hóa đơn mỗi trang
    per_page = 4
    page = request.args.get('page', 1, type=int) or 1
    page = max(page, 1)

    total = query.count()
    total_pages = max(1, math.ceil(total / per_page))
    page = min(page, total_pages)

    # Hóa đơn mới nhất lên trước
    hoa_dons = query.order_by(
        HoaDonThanhToan.ngayLapHoaDon.desc(),
        HoaDonThanhToan.id.desc()
    ).offset((page - 1) * per_page).limit(per_page).all()

    return render_template(
        'hoaDon.html',
        hoa_dons=hoa_dons,
        la_benh_nhan=(vai_tro == UserRoleEnum.BENHNHAN),
        la_yta=(vai_tro == UserRoleEnum.YTA),
        payment_qr_url=app.config.get('PAYMENT_QR_URL'),
        page=page,
        total_pages=total_pages,
        pages=total_pages
    )

if __name__ == '__main__':
    with app.app_context():
        from nkapp import admin
        app.run(debug=True)