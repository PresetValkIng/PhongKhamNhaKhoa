from flask import Flask, render_template

app = Flask(__name__)  #__name__ la bien toan cuc giup tu dong change nhaKhoa -> __name__
@app.route('/') #Tuong ung voi 1 def duoi , mo 1 tab moi voi duong dan '/'
def home():
    return render_template('index.html')

if __name__ == "__main__":
    app.run(debug=True) #Hien thi debug tren website de fix