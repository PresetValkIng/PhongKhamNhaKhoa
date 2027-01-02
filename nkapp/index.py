import math
import os
from flask import render_template, request, redirect, abort, send_file
from io import BytesIO
from pathlib import Path
from fpdf import FPDF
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

            if user.vaiTro == UserRoleEnum.ADMIN:
                return redirect('/admin')
            else:
                return redirect('/')

        return render_template(
            'login.html',
            err_msg='Tên đăng nhập hoặc mật khẩu không chính xác.'
        )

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
        name = request.form.get('name', '').strip()
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        confirm = request.form.get('confirm', '')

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

        tao_thanh_cong = dao.add_user(
            name=name,
            username=username,
            password=password,
            avatar=avatar_path
        )

        if not tao_thanh_cong:
            return render_template(
                'register.html',
                err_msg='Tên đăng nhập không hợp lệ hoặc đã được sử dụng.'
            )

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

    per_page = 4
    page = request.args.get('page', 1, type=int) or 1
    page = max(page, 1)

    query = db.session.query(PhieuKhamBenh).outerjoin(
        HoaDonThanhToan,
        HoaDonThanhToan.phieuKhamBenh_id == PhieuKhamBenh.id
    ).filter(
        HoaDonThanhToan.id.is_(None)
    )

    total = query.count()
    total_pages = max(1, math.ceil(total / per_page))
    page = min(page, total_pages)

    phieu_khams = query.order_by(
        PhieuKhamBenh.ngayKham.desc(),
        PhieuKhamBenh.id.desc()
    ).offset((page - 1) * per_page).limit(per_page).all()

    phieu_chua_lap = []

    for phieu in phieu_khams:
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
        page=page,
        total_pages=total_pages,
        total=total,
        start_item=(page - 1) * per_page + 1 if total else 0,
        end_item=min(page * per_page, total)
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

        elif hanh_dong == 'huy_giao_dich':
            if vai_tro != UserRoleEnum.YTA:
                abort(403)

            # Chỉ hủy hóa đơn chưa được thanh toán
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

    # Bệnh nhân chỉ xem hóa đơn của mình
    if vai_tro == UserRoleEnum.BENHNHAN:
        benh_nhan = dao.get_benh_nhan_by_user(current_user)

        if benh_nhan:
            query = query.filter(
                PhieuKhamBenh.benhNhan_id == benh_nhan.id
            )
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

    # Font Arial trên Windows để hiển thị tiếng Việt có dấu.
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

        # Bệnh nhân chỉ được tải hóa đơn của chính mình.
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

if __name__ == '__main__':
    with app.app_context():
        from nkapp import admin
        app.run(debug=True)