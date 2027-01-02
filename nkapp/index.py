import math
import os
from datetime import datetime, date, timedelta
from io import BytesIO
from pathlib import Path

from flask import render_template, request, redirect, abort, send_file
from flask import render_template, request, redirect, abort, session, url_for
from nkapp import app, dao, login ,db
from flask_login import login_user, logout_user, current_user
from werkzeug.utils import secure_filename
from fpdf import FPDF

from nkapp import app, dao, login, db
from nkapp.models import (
    UserRoleEnum, BenhNhan, ThongTinCaNhan,
    HoaDonThanhToan, PhieuKhamBenh
)


@app.route('/')
def index():
    page = int(request.args.get('page', 1))
    kw = request.args.get('kw')
    dich_vus = dao.load_dich_vu(kw=kw, page=page)
    page_size = app.config['PAGE_SIZE']
    pages = math.ceil(dao.count_dich_vu() / page_size)
    return render_template(
        'index.html',
        dich_vus=dich_vus,
        pages=pages,
        page=page,
        kw=kw or ''
    )


@app.route('/LapPhieuDT', methods=['GET'])
def lap_phieu_dt_view():
    benhnhans= dao.load_benh_nhan_pagi(kw=request.args.get('keyBenhNhan'), page=int(request.args.get('pageBN', 1)))
    dichvus=dao.load_dich_vu(kw=request.args.get('keyDichVu'), page=int(request.args.get('pageDV', 1)))
    page_size = app.config['PAGE_SIZE']
    return render_template('LapPhieuDieuTri.html',
                           dichvus=dichvus,
                           benhnhans=benhnhans,
                           pageDV= math.ceil(dao.count_dich_vu()/page_size),
                           pageBN= math.ceil(dao.count_benh_nhan()/page_size))

@app.route('/LapPhieuT', methods=['GET'])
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
            if user.vaiTro == UserRoleEnum.ADMIN:
                return redirect('/admin')
            return redirect('/')

        return render_template(
            'login.html',
            err_msg='Tên đăng nhập hoặc mật khẩu không chính xác.'
        )

    return render_template('login.html')


@app.route('/logout')
def logout_view():
    logout_user()
    session.pop('dichVuDT', None)
    session.pop('benhNhanDT', None)
    session.pop('thuocT', None)
    session.pop('benhNhanT', None)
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
        pages = math.ceil(
            dao.count_lich_hen() / app.config['PAGE_SIZE']
        )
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
        pages = math.ceil(
            dao.count_lich_hen() / app.config['PAGE_SIZE']
        )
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
    pages = math.ceil(
        dao.count_lich_hen() / app.config['PAGE_SIZE']
    )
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
        name = request.form.get('name', '').strip()
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        confirm = request.form.get('confirm', '')
        sdt = request.form.get('sdt')
        cccd = request.form.get('cccd')

        if not name or not username or not password or not confirm:
            return render_template(
                'register.html',
                err_msg='Vui lòng nhập đầy đủ thông tin.'
            )

        if password != confirm:
            return render_template(
                'register.html',
                err_msg='Mật khẩu xác nhận không khớp.'
            )

        if (
            len(password) < 8
            or not any(char.isupper() for char in password)
            or not any(char.islower() for char in password)
            or not any(char.isdigit() for char in password)
        ):
            return render_template(
                'register.html',
                err_msg='Mật khẩu cần có ít nhất 8 ký tự, gồm chữ hoa, chữ thường và số.'
            )

        avatar_file = request.files.get('avatar')
        avatar_path = None

        if avatar_file and avatar_file.filename != '':
            filename = secure_filename(avatar_file.filename)
            upload_dir = os.path.join(app.static_folder, 'uploads')
            os.makedirs(upload_dir, exist_ok=True)
            save_path = os.path.join(upload_dir, filename)
            avatar_file.save(save_path)
            avatar_path = f'/static/uploads/{filename}'

        if dao.add_user(
            name=name,
            username=username,
            password=password,
            avatar=avatar_path,
            sdt=sdt,
            cccd=cccd
        ):
            return redirect('/login')

        return render_template(
            'register.html',
            err_msg='Thông tin đăng ký không hợp lệ hoặc tài khoản/CCCD đã tồn tại.'
        )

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
        phieu_kham_id = request.form.get('phieuKhamId', type=int)
        if phieu_kham_id:
            hoa_don = dao.tao_hoa_don(phieu_kham_id)
            if hoa_don:
                return redirect('/hoaDon')
        return redirect(f"/lapPhieuThanhToan?ngay={selected_date.isoformat()}")

    total = dao.count_phieu_chua_lap_hoa_don(ngay=selected_date)
    pages = math.ceil(total / app.config['PAGE_SIZE']) if total else 1
    if page < 1:
        page = 1
    if page > pages:
        page = pages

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
        pages=pages,
        total_pages=pages,
        total=total,
        start_item=(page - 1) * app.config['PAGE_SIZE'] + 1 if total else 0,
        end_item=min(page * app.config['PAGE_SIZE'], total)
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

    dao.tiep_nhan_lich_hen(lich_id)
    return redirect('/xemLichKham')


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

        if hanh_dong == 'bao_da_chuyen':
            if vai_tro != UserRoleEnum.BENHNHAN:
                abort(403)
            benh_nhan = dao.get_benh_nhan_by_user(current_user)
            if not benh_nhan or hoa_don.phieu_kham_benh.benhNhan_id != benh_nhan.id:
                abort(404)
            if hoa_don.trangThai == 'Chưa thanh toán':
                hoa_don.trangThai = 'Chờ xác nhận'
                hoa_don.phuongThucThanhToan = 'Chuyển khoản QR'
                db.session.commit()

        elif hanh_dong == 'xac_nhan':
            if vai_tro != UserRoleEnum.YTA:
                abort(403)
            if hoa_don.trangThai == 'Chờ xác nhận':
                hoa_don.trangThai = 'Đã thanh toán'
                db.session.commit()

        elif hanh_dong == 'huy_giao_dich':
            if vai_tro != UserRoleEnum.YTA:
                abort(403)
            if hoa_don.trangThai != 'Chưa thanh toán':
                abort(400)
            hoa_don.trangThai = 'Đã hủy'
            db.session.commit()

        else:
            abort(400)

        return redirect('/hoaDon')

    query = db.session.query(HoaDonThanhToan).join(
        PhieuKhamBenh,
        HoaDonThanhToan.phieuKhamBenh_id == PhieuKhamBenh.id
    )

    if vai_tro == UserRoleEnum.BENHNHAN:
        benh_nhan = dao.get_benh_nhan_by_user(current_user)
        if benh_nhan:
            query = query.filter(PhieuKhamBenh.benhNhan_id == benh_nhan.id)
        else:
            query = query.filter(HoaDonThanhToan.id == -1)

    invoice_numbers = {}
    if vai_tro == UserRoleEnum.BENHNHAN:
        invoices_oldest_first = query.order_by(
            HoaDonThanhToan.ngayLapHoaDon.asc(),
            HoaDonThanhToan.id.asc()
        ).all()

        invoice_numbers = {
            hd.id: number
            for number, hd in enumerate(invoices_oldest_first, start=1)
        }

    view = request.args.get('view', 'current')
    if view not in ('current', 'history'):
        view = 'current'

    hien_lich_su = view == 'history'

    if hien_lich_su:
        query = query.filter(
            HoaDonThanhToan.trangThai.in_(['Đã thanh toán', 'Đã hủy'])
        )
    else:
        query = query.filter(
            HoaDonThanhToan.trangThai.notin_(['Đã thanh toán', 'Đã hủy'])
        )

    per_page = 4
    page = request.args.get('page', 1, type=int) or 1
    page = max(page, 1)

    total = query.count()
    total_pages = max(1, math.ceil(total / per_page))
    page = min(page, total_pages)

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
        pages=total_pages,
        invoice_numbers=invoice_numbers,
        view=view,
        hien_lich_su=hien_lich_su
    )


def dinh_dang_tien_vnd(value):
    return f"{int(round(value or 0)):,}".replace(",", ".") + " VNĐ"


def tao_pdf_hoa_don(hoa_don, ma_hoa_don):
    pdf = FPDF(format="A5", unit="mm")
    pdf.set_margins(12, 12, 12)
    pdf.set_auto_page_break(auto=True, margin=12)

    font_dir = Path(r"C:\Windows\Fonts")
    pdf.add_font("Arial", style="", fname=str(font_dir / "arial.ttf"))
    pdf.add_font("Arial", style="B", fname=str(font_dir / "arialbd.ttf"))

    pdf.add_page()
    pdf.set_text_color(25, 55, 95)

    pdf.set_font("Arial", "B", 15)
    pdf.cell(
        0, 9, text="PHÒNG KHÁM NHA KHOA",
        align="C", new_x="LMARGIN", new_y="NEXT"
    )

    pdf.set_font("Arial", "B", 18)
    pdf.cell(
        0, 10, text="HÓA ĐƠN THANH TOÁN",
        align="C", new_x="LMARGIN", new_y="NEXT"
    )

    pdf.set_text_color(90, 100, 115)
    pdf.set_font("Arial", size=9)
    pdf.cell(
        0, 7, text="Phiếu thu dịch vụ khám và điều trị",
        align="C", new_x="LMARGIN", new_y="NEXT"
    )
    pdf.ln(4)

    ngay_lap = (
        hoa_don.ngayLapHoaDon.strftime("%d/%m/%Y %H:%M")
        if hoa_don.ngayLapHoaDon else "—"
    )

    pdf.set_text_color(35, 45, 60)
    pdf.cell(
        0, 7, text=f"Mã hóa đơn: {ma_hoa_don}",
        new_x="LMARGIN", new_y="NEXT"
    )
    pdf.cell(
        0, 7, text=f"Ngày lập: {ngay_lap}",
        new_x="LMARGIN", new_y="NEXT"
    )

    ho_ten = hoa_don.phieu_kham_benh.benh_nhan.thongTin.hoTen
    pdf.multi_cell(0, 7, text=f"Bệnh nhân: {ho_ten}")
    pdf.cell(
        0, 7, text=f"Trạng thái: {hoa_don.trangThai or 'Chưa rõ'}",
        new_x="LMARGIN", new_y="NEXT"
    )

    pdf.ln(3)
    pdf.set_draw_color(220, 226, 235)
    pdf.line(pdf.l_margin, pdf.get_y(), pdf.w - pdf.r_margin, pdf.get_y())
    pdf.ln(3)

    pdf.set_font("Arial", size=10)
    cac_khoan = [
        ("Dịch vụ", hoa_don.tienKham),
        ("Thuốc", hoa_don.tienThuoc),
        ("VAT (10%)", hoa_don.tienVAT),
    ]

    for ten_khoan, so_tien in cac_khoan:
        pdf.cell(82, 8, text=ten_khoan, new_x="RIGHT")
        pdf.cell(
            0, 8, text=dinh_dang_tien_vnd(so_tien),
            align="R", new_x="LMARGIN", new_y="NEXT"
        )

    pdf.ln(2)
    pdf.set_draw_color(220, 226, 235)
    pdf.line(pdf.l_margin, pdf.get_y(), pdf.w - pdf.r_margin, pdf.get_y())
    pdf.ln(3)

    pdf.set_font("Arial", "B", 12)
    pdf.cell(82, 9, text="TỔNG CỘNG", new_x="RIGHT")
    pdf.cell(
        0, 9, text=dinh_dang_tien_vnd(hoa_don.tongTien),
        align="R", new_x="LMARGIN", new_y="NEXT"
    )

    pdf.ln(5)
    pdf.set_font("Arial", size=9)
    pdf.multi_cell(
        0, 6,
        text=f"Phương thức thanh toán: {hoa_don.phuongThucThanhToan or 'Chưa chọn'}"
    )
    pdf.ln(3)
    pdf.cell(
        0, 6, text="Cảm ơn quý khách đã sử dụng dịch vụ.",
        align="C", new_x="LMARGIN", new_y="NEXT"
    )

    return bytes(pdf.output())


@app.route("/hoaDon/<int:hoa_don_id>/pdf")
def xuat_hoa_don_pdf_view(hoa_don_id):
    if not current_user.is_authenticated:
        return redirect("/login")

    vai_tro = current_user.vaiTro
    if vai_tro not in (UserRoleEnum.YTA, UserRoleEnum.BENHNHAN):
        abort(403)

    hoa_don = db.session.get(HoaDonThanhToan, hoa_don_id)
    if not hoa_don:
        abort(404)

    if vai_tro == UserRoleEnum.BENHNHAN:
        benh_nhan = dao.get_benh_nhan_by_user(current_user)

        if (
            not benh_nhan
            or hoa_don.phieu_kham_benh.benhNhan_id != benh_nhan.id
        ):
            abort(404)

        danh_sach_cua_benh_nhan = db.session.query(HoaDonThanhToan).join(
            PhieuKhamBenh,
            HoaDonThanhToan.phieuKhamBenh_id == PhieuKhamBenh.id
        ).filter(
            PhieuKhamBenh.benhNhan_id == benh_nhan.id
        ).order_by(
            HoaDonThanhToan.ngayLapHoaDon.asc(),
            HoaDonThanhToan.id.asc()
        ).all()

        ma_hoa_don = str(next(
            so_thu_tu
            for so_thu_tu, item in enumerate(danh_sach_cua_benh_nhan, start=1)
            if item.id == hoa_don.id
        ))
    else:
        ma_hoa_don = f"HD-{hoa_don.id:06d}"

    noi_dung_pdf = tao_pdf_hoa_don(hoa_don, ma_hoa_don)

    return send_file(
        BytesIO(noi_dung_pdf),
        mimetype="application/pdf",
        as_attachment=True,
        download_name=f"hoa-don-{ma_hoa_don}.pdf"
    )


def trang_thai_phieu_dt():
    dich_vus = dao.load_dich_vu_by_ids(session.get('dichVuDT', []))
    bn_id = session.get('benhNhanDT')
    bn = db.session.get(BenhNhan, bn_id) if bn_id else None

    return {
        'dichVus': [{'id': d.id, 'ten': d.tenDichVu, 'gia': d.giaDichVu or 0,
                     'moTa': d.moTa or 'Chưa có mô tả'} for d in dich_vus],
        'benhNhan': {'hoTen': bn.thongTin.hoTen,
                     'sdt': bn.thongTin.sdt or 'Chưa cập nhật'} if bn else None
    }

@app.route('/api/phieu-dt')
def xem_phieu_dt():
    return trang_thai_phieu_dt()


@app.route('/api/phieu-dt/dich-vu', methods=['post'])
def them_dich_vu_dt():
    ids = session.get('dichVuDT', [])
    for i in request.json.get('ids', []):
        if int(i) not in ids:
            ids.append(int(i))
    session['dichVuDT'] = ids
    return trang_thai_phieu_dt()


@app.route('/api/phieu-dt/dich-vu', methods=['delete'])
def xoa_dich_vu_dt():
    xoa = [int(i) for i in request.json.get('ids', [])]
    session['dichVuDT'] = [i for i in session.get('dichVuDT', []) if i not in xoa]
    return trang_thai_phieu_dt()


@app.route('/api/phieu-dt/benh-nhan', methods=['put'])
def chon_benh_nhan_dt():
    session['benhNhanDT'] = int(request.json.get('id'))
    session.pop('dichVuDT', None)
    return trang_thai_phieu_dt()


@app.route('/api/phieu-dt/benh-nhan', methods=['delete'])
def huy_benh_nhan_dt():
    session.pop('benhNhanDT', None)
    session.pop('dichVuDT', None)
    return trang_thai_phieu_dt()


def trang_thai_phieu_t():
    thuocs = dao.load_thuoc_by_ids(session.get('thuocT', []))
    bn_id = session.get('benhNhanT')
    bn = db.session.get(BenhNhan, bn_id) if bn_id else None

    return {
        'thuocs': [{'id': t.id, 'ten': t.ten, 'donVi': t.donVi or '', 'gia': t.gia or 0}
                   for t in thuocs],
        'benhNhan': {'hoTen': bn.thongTin.hoTen,
                     'sdt': bn.thongTin.sdt or 'Chưa cập nhật'} if bn else None
    }


@app.route('/api/phieu-t')
def xem_phieu_t():
    return trang_thai_phieu_t()


@app.route('/api/phieu-t/thuoc', methods=['post'])
def them_thuoc_t():
    ids = session.get('thuocT', [])
    for i in request.json.get('ids', []):
        if int(i) not in ids:
            ids.append(int(i))
    session['thuocT'] = ids
    return trang_thai_phieu_t()


@app.route('/api/phieu-t/thuoc', methods=['delete'])
def xoa_thuoc_t():
    xoa = [int(i) for i in request.json.get('ids', [])]
    session['thuocT'] = [i for i in session.get('thuocT', []) if i not in xoa]
    return trang_thai_phieu_t()


@app.route('/api/phieu-t/benh-nhan', methods=['put'])
def chon_benh_nhan_t():
    session['benhNhanT'] = int(request.json.get('id'))
    session.pop('thuocT', None)
    return trang_thai_phieu_t()


@app.route('/api/phieu-t/benh-nhan', methods=['delete'])
def huy_benh_nhan_t():
    session.pop('benhNhanT', None)
    session.pop('thuocT', None)
    return trang_thai_phieu_t()


@app.route('/LapPhieuDT/luu', methods=['post'])
def luu_phieu_dt_view():
    if not current_user.is_authenticated or current_user.vaiTro != UserRoleEnum.NHASI:
        return redirect('/login')

    bn_id = session.get('benhNhanDT')
    ids = request.form.getlist('dichVuId', type=int)
    if bn_id and ids:
        dao.luu_phieu_dieu_tri(bn_id, current_user.id, ids, request.form.get('ghiChu'))
        session.pop('dichVuDT', None)
        session.pop('benhNhanDT', None)
        msg = 'Lưu phiếu điều trị thành công!'
    else:
        msg = 'Vui lòng chọn bệnh nhân và dịch vụ!'
    return redirect(url_for('lap_phieu_dt_view', msg=msg))


@app.route('/LapPhieuT/luu', methods=['post'])
def luu_phieu_thuoc_view():
    if not current_user.is_authenticated or current_user.vaiTro != UserRoleEnum.NHASI:
        return redirect('/login')

    bn_id = session.get('benhNhanT')
    ids = request.form.getlist('thuocId', type=int)
    lieus = request.form.getlist('lieuDung', type=int)
    ngays = request.form.getlist('soNgay', type=int)
    if bn_id and ids and len(ids) == len(lieus) == len(ngays) and min(lieus + ngays) >= 1:
        dao.luu_don_thuoc(bn_id, current_user.id, zip(ids, lieus, ngays))
        session.pop('thuocT', None)
        session.pop('benhNhanT', None)
        msg = 'Lưu phiếu thuốc thành công!'
    else:
        msg = 'Vui lòng chọn bệnh nhân, thuốc và nhập số hợp lệ!'
    return redirect(url_for('lap_phieu_thuoc_view', msg=msg))

if __name__ == '__main__':
    with app.app_context():
        from nkapp import admin
        app.run(debug=True)