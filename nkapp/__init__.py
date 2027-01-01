from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager

app = Flask(__name__) #Tao website
app.secret_key = '*&(*GHKHIGU&T(TYUHILHGYGF*Y*&TGGOUHIOUIG'
app.config["SQLALCHEMY_DATABASE_URI"] = "mysql+pymysql://root:root@localhost/phongkham_db?charset=utf8mb4"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = True
app.config["PAGE_SIZE"] = 8
app.config['PAYMENT_QR_URL'] = 'https://res.cloudinary.com/vtdibung/image/upload/f_auto,q_auto/952402709_1829776741461592_5781802466330928462_n'
db = SQLAlchemy(app=app)
login = LoginManager(app=app)