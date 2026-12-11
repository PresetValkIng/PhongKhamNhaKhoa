from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager

app = Flask(__name__) #Tao website
#Chia khoa bao mat, bat buoc phai co neu khong login vao website se bao loi
app.secret_key = '*&(*GHKHIGU&T(TYUHILHGYGF*Y*&TGGOUHIOUIG'

#Ket noi toi csdl : Lay acc : root - mk : root - database name : phongkham.db
app.config["SQLALCHEMY_DATABASE_URI"] = "mysql+pymysql://root:root@localhost/phongkham_db?charset=utf8mb4"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = True
#Cau hinh so luong san pham hien thi tren 1 tab
app.config["PAGE_SIZE"] = 8

#Khoi tao database vs Gan vao app - Gio thi database co the su dung o file khac
db = SQLAlchemy(app=app)
#Khoi tao cong cu quan ly login
login = LoginManager(app=app)