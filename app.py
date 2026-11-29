import os
import random
from flask import Flask, request, flash, url_for, redirect, render_template
from flask_sqlalchemy import SQLAlchemy

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get(
    'DATABASE_URL',
    'sqlite:///students.sqlite3'
)
app.config['SECRET_KEY'] = "random string"
db = SQLAlchemy(app)

def major_enabled():
    return os.environ.get('ENABLE_MAJOR_FIELD', '').strip().lower() in ('true', '1', 'yes', 'on')

class Students(db.Model):
    id = db.Column('student_id', db.Integer, primary_key=True)
    name = db.Column(db.String(100))
    city = db.Column(db.String(50))
    addr = db.Column(db.String(200))
    pin = db.Column(db.String(10))
    phone = db.Column(db.String(20))
    major = db.Column(db.String(50), nullable=True)

    def __init__(self, name, city, addr, pin, phone=None, major=None):
        self.name = name
        self.city = city
        self.addr = addr
        self.pin = pin
        self.phone = phone
        self.major = major

@app.route('/')
def show_all():
    return render_template('show_all.html', students=Students.query.all(), show_major=major_enabled())

@app.route('/new', methods=['GET', 'POST'])
def new():
    show_major = major_enabled()
    if request.method == 'POST':
        if not request.form.get('name') or not request.form.get('city') or not request.form.get('addr'):
            flash('Please enter all the fields', 'error')
        else:
            major_val = request.form.get('major') if show_major else None
            student = Students(
                name=request.form['name'],
                city=request.form['city'],
                addr=request.form['addr'],
                pin=request.form.get('pin', ''),
                phone=request.form.get('phone', ''),
                major=major_val
            )
            db.session.add(student)
            db.session.commit()
            flash('Record was successfully added')
            return redirect(url_for('show_all'))
    return render_template('new.html', show_major=show_major)

def init_db():
    with app.app_context():
        db.create_all()
        # Verify if 'phone' and 'major' columns exist in SQLite table; add if missing
        if db.engine.dialect.name == 'sqlite':
            with db.engine.connect() as conn:
                columns = [row[1] for row in conn.execute(db.text("PRAGMA table_info(students)")).fetchall()]
                if 'phone' not in columns:
                    conn.execute(db.text("ALTER TABLE students ADD COLUMN phone VARCHAR(20)"))
                    conn.commit()
                if 'major' not in columns:
                    conn.execute(db.text("ALTER TABLE students ADD COLUMN major VARCHAR(50)"))
                    conn.commit()

            # Preserve existing students by filling empty phone numbers with random numbers
            existing_without_phone = Students.query.filter(
                (Students.phone == None) | (Students.phone == '')
            ).all()
            if existing_without_phone:
                for student in existing_without_phone:
                    student.phone = f"{random.randint(200, 999)}-{random.randint(200, 999)}-{random.randint(1000, 9999)}"
                db.session.commit()

init_db()

if __name__ == '__main__':
    app.run(debug=True)
