from flask import Flask, render_template, redirect, url_for, request, flash
from flask_sqlalchemy import SQLAlchemy
from flask_wtf import FlaskForm
from wtforms import StringField, SelectField, SubmitField, DateField
from wtforms.validators import DataRequired
import os
from datetime import datetime

app = Flask(__name__)
# security settings
import os
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'fallback-secret')
# use a relative database path suitable for production or local testing
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///database.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

# Models
class Subject(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), unique=True, nullable=False)

class Attendance(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    subject_id = db.Column(db.Integer, db.ForeignKey('subject.id'), nullable=False)
    date = db.Column(db.Date, nullable=False)
    status = db.Column(db.String(10), nullable=False)  # e.g., Present/Absent
    subject = db.relationship('Subject', backref=db.backref('attendances', lazy=True))

class Timetable(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    subject_id = db.Column(db.Integer, db.ForeignKey('subject.id'), nullable=False)
    day = db.Column(db.String(10), nullable=False)  # e.g., Monday
    start_time = db.Column(db.Time, nullable=False)
    end_time = db.Column(db.Time, nullable=False)
    subject = db.relationship('Subject', backref=db.backref('timetable_entries', lazy=True))

# Forms
class SubjectForm(FlaskForm):
    name = StringField('Subject Name', validators=[DataRequired()])
    submit = SubmitField('Add Subject')

class AttendanceForm(FlaskForm):
    subject = SelectField('Subject', coerce=int, validators=[DataRequired()])
    # status will be injected by client buttons
    status = SelectField('Status', choices=[('Present', 'Present'), ('Absent', 'Absent')])
    submit = SubmitField('Record Attendance')

class TimetableForm(FlaskForm):
    subject = SelectField('Subject', coerce=int, validators=[DataRequired()])
    day = SelectField('Day', choices=[('Monday','Monday'),('Tuesday','Tuesday'),('Wednesday','Wednesday'),('Thursday','Thursday'),('Friday','Friday'),('Saturday','Saturday'),('Sunday','Sunday')], validators=[DataRequired()])
    start_time = StringField('Start Time (HH:MM)', validators=[DataRequired()])
    end_time = StringField('End Time (HH:MM)', validators=[DataRequired()])
    submit = SubmitField('Add Entry')

# ensure database tables exist
with app.app_context():
    db.create_all()

# Routes
@app.route('/')
def index():
    # calculate overall and per-subject attendance percentages and metrics
    total = Attendance.query.count()
    present = Attendance.query.filter_by(status='Present').count()
    absent = total - present
    overall_pct = (present / total * 100) if total else None
    per_subject = []
    import math, calendar, datetime
    now = datetime.datetime.utcnow()
    # allow month/year navigation via query params
    try:
        year = int(request.args.get('year', now.year))
        month = int(request.args.get('month', now.month))
    except ValueError:
        year, month = now.year, now.month
    # ensure valid month
    if month < 1:
        month = 12
        year -= 1
    elif month > 12:
        month = 1
        year += 1
    _, days_in_month = calendar.monthrange(year, month)
    # prev/next for navigation
    prev_month = month - 1
    prev_year = year
    if prev_month < 1:
        prev_month = 12
        prev_year -= 1
    next_month = month + 1
    next_year = year
    if next_month > 12:
        next_month = 1
        next_year += 1
    for s in Subject.query.all():
        records = s.attendances
        s_present = sum(1 for a in records if a.status=='Present')
        s_absent = sum(1 for a in records if a.status=='Absent')
        s_total = s_present + s_absent
        pct = (s_present / s_total * 100) if s_total else None
        # 75% logic
        needed = None
        can_skip = None
        if s_total:
            if pct < 75:
                needed = math.ceil(3 * s_total - 4 * s_present)
                if needed < 0: needed = 0
            else:
                can_skip = math.floor((4 * s_present / 3) - s_total)
                if can_skip < 0: can_skip = 0
        cal_map = {}
        for a in records:
            if a.date.year == year and a.date.month == month:
                cal_map[a.date.day] = a.status
        per_subject.append({
            'id': s.id,
            'name': s.name,
            'present': s_present,
            'absent': s_absent,
            'total': s_total,
            'pct': pct,
            'needed': needed,
            'can_skip': can_skip,
            'calendar': cal_map,
            'days_in_month': days_in_month
        })
    timetable = Timetable.query.all()
    timetable_data = []
    for e in timetable:
        timetable_data.append({
            'day': e.day,
            'start_time': e.start_time.strftime('%H:%M'),
            'end_time': e.end_time.strftime('%H:%M'),
            'subject': {'name': e.subject.name}
        })
    return render_template('index.html', overall_pct=overall_pct, present=present, absent=absent,
                           per_subject=per_subject, timetable=timetable_data,
                           year=year, month=month, prev_year=prev_year, prev_month=prev_month,
                           next_year=next_year, next_month=next_month)

@app.route('/subjects', methods=['GET', 'POST'])
def subjects():
    form = SubjectForm()
    if form.validate_on_submit():
        name = form.name.data.strip()
        if not Subject.query.filter_by(name=name).first():
            db.session.add(Subject(name=name))
            db.session.commit()
            flash(f'Subject "{name}" added.', 'success')
        else:
            flash('Subject already exists.', 'warning')
        return redirect(url_for('subjects'))
    all_subjects = Subject.query.all()
    return render_template('subjects.html', form=form, subjects=all_subjects)

@app.route('/attendance', methods=['GET', 'POST'])
def attendance():
    subjects = Subject.query.order_by(Subject.name).all()
    if request.method == 'POST':
        subject_id = request.form.get('subject')
        status = request.form.get('status')
        if subject_id and status:
            today = datetime.utcnow().date()
            att = Attendance(subject_id=int(subject_id), date=today, status=status)
            db.session.add(att)
            db.session.commit()
            flash('Attendance recorded.', 'success')
        else:
            flash('Please choose a subject.', 'warning')
        return redirect(url_for('attendance'))
    records = Attendance.query.order_by(Attendance.date.desc()).all()
    return render_template('attendance.html', subjects=subjects, records=records)

@app.route('/reports')
def reports():
    subjects = Subject.query.all()
    return render_template('reports.html', subjects=subjects)

@app.route('/timetable', methods=['GET', 'POST'])
def timetable():
    form = TimetableForm()
    form.subject.choices = [(s.id, s.name) for s in Subject.query.order_by(Subject.name)]
    if form.validate_on_submit():
        # parse times
        import datetime
        start = datetime.datetime.strptime(form.start_time.data, '%H:%M').time()
        end = datetime.datetime.strptime(form.end_time.data, '%H:%M').time()
        entry = Timetable(subject_id=form.subject.data, day=form.day.data,
                          start_time=start, end_time=end)
        db.session.add(entry)
        db.session.commit()
        flash('Timetable entry added.', 'success')
        return redirect(url_for('timetable'))
    entries = Timetable.query.order_by(Timetable.day, Timetable.start_time).all()
    return render_template('timetable.html', form=form, entries=entries)

if __name__ == '__main__':
    app.run()