import math
import os
from flask import render_template, request, redirect
from nkapp import app, dao, login
from flask_login import login_user, logout_user
from werkzeug.utils import secure_filename
@app.route('/')
def index():
    # Hiển thị danh sách dịch vụ nha khoa ở trang chủ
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
            return redirect('/admin') # Nhân viên đăng nhập thì vào thẳng Admin
    return render_template('login.html')

@app.route('/logout')
def logout_view():
    logout_user()
    return redirect('/login')

@login.user_loader
def get_user(user_id):
    return dao.get_user_by_id(user_id)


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
        # NẾU NGƯỜI DÙNG CÓ CHỌN ẢNH
        if avatar_file and avatar_file.filename != '':
            # 1. Lấy tên file an toàn (tránh hacker chèn mã độc vào tên file)
            filename = secure_filename(avatar_file.filename)
            # 2. Tạo đường dẫn lưu file (nằm trong thư mục static/uploads)
            save_path = os.path.join('nkapp', 'static', 'uploads', filename)
            # 3. Lưu file vào ổ cứng máy tính
            avatar_file.save(save_path)
            # 4. Lưu đường dẫn vào database để hiển thị
            avatar_path = f'/static/uploads/{filename}'

        dao.add_user(name=name, username=username, password=password, avatar=avatar_path)
        return redirect('/login')

    return render_template('register.html')
if __name__ == '__main__':
    with app.app_context():
        from nkapp import admin
        app.run(debug=True)