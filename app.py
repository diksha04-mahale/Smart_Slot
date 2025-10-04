from flask import Flask, render_template, request, jsonify, redirect, url_for, send_from_directory
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
from werkzeug.utils import secure_filename
import os

app = Flask(__name__)
app.config['SECRET_KEY'] = 'your-secret-key'
basedir = os.path.abspath(os.path.dirname(__file__))
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(basedir, 'timetable.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

# Database Models

class FacultyLoad(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    year = db.Column(db.String(20), nullable=False)
    subject = db.Column(db.String(200), nullable=False)
    th = db.Column(db.Integer, nullable=False)
    batches = db.Column(db.Integer, nullable=False)
    pr = db.Column(db.Integer, nullable=False)

class SyllabusLoad(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    year = db.Column(db.String(20), nullable=False)
    subject_code = db.Column(db.String(50), nullable=False)
    subject_name = db.Column(db.String(200), nullable=False)
    th = db.Column(db.Integer, nullable=False)
    pr = db.Column(db.Integer, nullable=False)
    batches = db.Column(db.Integer, nullable=False)
    divisions = db.Column(db.Integer, nullable=False)
    total_theory = db.Column(db.Integer, nullable=False)
    total_batches = db.Column(db.Integer, nullable=False)
    total_load = db.Column(db.Integer, nullable=False)

class LoadCalculation(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    year = db.Column(db.String(20), nullable=False)
    subject_code = db.Column(db.String(50), nullable=False)
    subject_name = db.Column(db.String(200), nullable=False)
    theory_hours = db.Column(db.Integer, nullable=False)
    practical_hours = db.Column(db.Integer, nullable=False)
    num_batches = db.Column(db.Integer, nullable=False)
    num_divisions = db.Column(db.Integer, nullable=False)

# File upload settings
UPLOAD_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'static', 'uploads', 'syllabus')
ALLOWED_EXTENSIONS = {'pdf'}

# Ensure upload folder exists
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

class Course(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(20), nullable=False)  # Course code
    year = db.Column(db.String(10), nullable=False)  # FY, SY, TY, BE
    semester = db.Column(db.String(10), nullable=False)  # Odd or Even
    name = db.Column(db.String(100), nullable=False)  # Course name
    course_type = db.Column(db.String(20), nullable=False)  # Theory or Lab
    syllabus_file = db.Column(db.String(255))  # Path to stored PDF file

class Faculty(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    department = db.Column(db.String(50), nullable=False)
    max_hours = db.Column(db.Integer, default=40)

class Room(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), nullable=False)
    capacity = db.Column(db.Integer, nullable=False)
    room_type = db.Column(db.String(50), nullable=False)  # Lecture Hall, Lab, etc.
    floor = db.Column(db.String(20), nullable=False)  # Ground Floor, First Floor, etc.
    category = db.Column(db.String(50), nullable=False)  # Regular, Computer Lab, Chemistry Lab, etc.

class LoadAllocation(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    faculty_id = db.Column(db.Integer, db.ForeignKey('faculty.id'), nullable=False)
    course_id = db.Column(db.Integer, db.ForeignKey('course.id'), nullable=False)
    hours_allocated = db.Column(db.Integer, nullable=False)

class FacultyLoadAllocation(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    year = db.Column(db.String(10), nullable=False)
    semester = db.Column(db.Integer, nullable=False)  # 1-8
    course_category = db.Column(db.String(100), nullable=False)
    course_code = db.Column(db.String(100), nullable=False)
    subject = db.Column(db.String(200), nullable=False)
    category = db.Column(db.String(20), nullable=False)  # Lab or Theory
    weekly_hours = db.Column(db.Integer, nullable=False)
    division_a = db.Column(db.String(100))
    division_b = db.Column(db.String(100))
    division_c = db.Column(db.String(100))
    division_d = db.Column(db.String(100))
    division_e = db.Column(db.String(100))

class TimeTable(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    day = db.Column(db.String(10), nullable=False)
    time_slot = db.Column(db.String(20), nullable=False)
    course_id = db.Column(db.Integer, db.ForeignKey('course.id'))
    faculty_id = db.Column(db.Integer, db.ForeignKey('faculty.id'))
    room_id = db.Column(db.Integer, db.ForeignKey('room.id'))

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/add_syllabus_load', methods=['GET', 'POST'])
def add_syllabus_load():
    if request.method == 'POST':
        try:
            year = request.form['year']
            subject_code = request.form['subject_code']
            subject_name = request.form['subject_name']
            th = int(request.form['th'])
            pr = int(request.form['pr'])
            batches = int(request.form['batches'])
            divisions = int(request.form['divisions'])
            total_theory = divisions * th
            total_batches = batches * pr
            total_load = total_theory + total_batches
            syllabus = SyllabusLoad(
                year=year,
                subject_code=subject_code,
                subject_name=subject_name,
                th=th,
                pr=pr,
                batches=batches,
                divisions=divisions,
                total_theory=total_theory,
                total_batches=total_batches,
                total_load=total_load
            )
            db.session.add(syllabus)
            db.session.commit()
            return redirect(url_for('view_syllabus_load', year=year))
        except Exception as e:
            return f"An error occurred: {e}"
    return render_template('add_syllabus_load.html')

@app.route('/view_syllabus_load', methods=['GET'])
def view_syllabus_load():
    selected_year = request.args.get('year', 'First Year')
    subjects = SyllabusLoad.query.filter_by(year=selected_year).all()
    return render_template('view_syllabus_load.html', subjects=subjects, selected_year=selected_year)

@app.route('/delete_syllabus_load', methods=['POST'])
def delete_syllabus_load():
    try:
        subject_id = request.form['subject_id']
        subject = SyllabusLoad.query.get(subject_id)
        if subject:
            db.session.delete(subject)
            db.session.commit()
        return redirect(url_for('view_syllabus_load'))
    except Exception as e:
        return f"An error occurred: {e}"

@app.route('/syllabus')
def syllabus():
    return render_template('syllabus.html')

@app.route('/add_syllabus')
def add_syllabus():
    return render_template('add_syllabus.html')

@app.route('/faculty_load', methods=['GET', 'POST'])
def faculty_load():
    if request.method == 'POST':
        name = request.form.get('name')
        year = request.form.get('year')
        subjects = request.form.getlist('subject[]')
        ths = request.form.getlist('th[]')
        batches_list = request.form.getlist('batches[]')
        prs = request.form.getlist('pr[]')
        for subject, th, batches, pr in zip(subjects, ths, batches_list, prs):
            faculty = FacultyLoad(
                name=name,
                year=year,
                subject=subject,
                th=int(th),
                batches=int(batches),
                pr=int(pr)
            )
            db.session.add(faculty)
        db.session.commit()
        return redirect(url_for('faculty_load', year=year))
    selected_year = request.args.get('year', 'First Year')
    faculties = FacultyLoad.query.filter_by(year=selected_year).all()
    # Group by (name, year)
    from collections import defaultdict
    grouped = defaultdict(list)
    for f in faculties:
        grouped[(f.name, f.year)].append(f)
    grouped_faculties = []
    for idx, ((name, year), records) in enumerate(grouped.items(), start=1):
        total_practical = sum(r.pr for r in records)
        total_theory = sum(r.th for r in records)
        total_load = total_practical + total_theory
        grouped_faculties.append({
            'serial': idx,
            'name': name,
            'year': year,
            'subjects': records,
            'total_practical': total_practical,
            'total_theory': total_theory,
            'total_load': total_load
        })
    return render_template('faculty_load.html', grouped_faculties=grouped_faculties, selected_year=selected_year)

@app.route('/delete_faculty_load', methods=['POST'])
def delete_faculty_load():
    faculty_id = request.form.get('faculty_id')
    faculty = FacultyLoad.query.get(faculty_id)
    if faculty:
        db.session.delete(faculty)
        db.session.commit()
    return redirect(url_for('faculty_load'))

@app.route('/load_allocation')
def load_allocation():
    year = request.args.get('year')
    semester = request.args.get('semester')
    query = FacultyLoadAllocation.query
    if year:
        query = query.filter_by(year=year)
    if semester:
        query = query.filter_by(semester=semester)
    allocations = query.all()
    faculties = Faculty.query.all()
    courses = Course.query.all()
    return render_template('load_allocation.html', allocations=allocations, faculties=faculties, courses=courses)

@app.route('/allocate_load', methods=['POST'])
def allocate_load():
    year = request.form.get('year')
    semester = request.form.get('semester')
    course_categories = request.form.getlist('course_category[]')
    subjects = request.form.getlist('subject[]')
    course_codes = request.form.getlist('course_code[]')
    faculty_a = request.form.getlist('faculty_a[]')
    faculty_b = request.form.getlist('faculty_b[]')
    faculty_c = request.form.getlist('faculty_c[]')
    faculty_d = request.form.getlist('faculty_d[]')
    faculty_e = request.form.getlist('faculty_e[]')

    categories = request.form.getlist('category[]')
    weekly_hours_list = request.form.getlist('weekly_hours[]')
    for i in range(len(subjects)):
        allocation = FacultyLoadAllocation(
            year=year,
            semester=semester,
            course_category=course_categories[i],
            course_code=course_codes[i],
            subject=subjects[i],
            category=categories[i],
            weekly_hours=int(weekly_hours_list[i]),
            division_a=faculty_a[i],
            division_b=faculty_b[i],
            division_c=faculty_c[i],
            division_d=faculty_d[i],
            division_e=faculty_e[i]
        )
        db.session.add(allocation)
    db.session.commit()
    return redirect(url_for('load_allocation'))

@app.route('/delete_allocation/<int:allocation_id>', methods=['POST'])
def delete_allocation(allocation_id):
    allocation = FacultyLoadAllocation.query.get_or_404(allocation_id)
    db.session.delete(allocation)
    db.session.commit()
    return redirect(url_for('load_allocation'))

@app.route('/edit_allocation/<int:allocation_id>', methods=['GET', 'POST'])
def edit_allocation(allocation_id):
    allocation = FacultyLoadAllocation.query.get_or_404(allocation_id)
    if request.method == 'POST':
        allocation.year = request.form.get('year')
        allocation.semester = int(request.form.get('semester'))
        allocation.course_category = request.form.get('course_category')
        allocation.course_code = request.form.get('course_code')
        allocation.subject = request.form.get('subject')
        allocation.category = request.form.get('category')
        allocation.weekly_hours = int(request.form.get('weekly_hours'))
        allocation.division_a = request.form.get('faculty_a')
        allocation.division_b = request.form.get('faculty_b')
        allocation.division_c = request.form.get('faculty_c')
        allocation.division_d = request.form.get('faculty_d')
        allocation.division_e = request.form.get('faculty_e')
        db.session.commit()
        return redirect(url_for('load_allocation'))
    return render_template('edit_allocation.html', allocation=allocation)

@app.route('/uploads/syllabus/<filename>')
def uploaded_file(filename):
    return send_from_directory(UPLOAD_FOLDER, filename)

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@app.route('/delete_course/<int:course_id>', methods=['DELETE'])
def delete_course(course_id):
    try:
        course = Course.query.get_or_404(course_id)
        
        # Delete the file if it exists
        if course.syllabus_file:
            file_path = os.path.join(UPLOAD_FOLDER, course.syllabus_file)
            if os.path.exists(file_path):
                os.remove(file_path)
        
        db.session.delete(course)
        db.session.commit()
        return jsonify({'success': True})
    except Exception as e:
        db.session.rollback()
        app.logger.error(f'Error deleting course: {str(e)}')
        return jsonify({'error': str(e)}), 500

@app.route('/add_course', methods=['POST'])
def add_course():
    try:
        app.logger.info('Received form data: %s', request.form)
        app.logger.info('Received files: %s', request.files)

        code = request.form.get('code')
        name = request.form.get('name')
        year = request.form.get('year')
        semester = request.form.get('semester_type', 'Odd')  # Default to Odd if not specified
        course_type = request.form.get('course_type')
        syllabus_file = request.files.get('syllabus_file')

        app.logger.info('Processing course: code=%s, name=%s, year=%s, semester=%s, type=%s', 
                        code, name, year, semester, course_type)

        if not all([code, name, year, semester, course_type]):
            return jsonify({'error': 'All fields are required'}), 400

        if not syllabus_file:
            return jsonify({'error': 'Syllabus file is required'}), 400

        if not allowed_file(syllabus_file.filename):
            return jsonify({'error': 'Only PDF files are allowed'}), 400

        # Save the file
        filename = secure_filename(f"{year}_{course_type}_{syllabus_file.filename}")
        file_path = os.path.join(UPLOAD_FOLDER, filename)
        app.logger.info('Saving file to: %s', file_path)
        syllabus_file.save(file_path)

        # Create course
        course = Course(
            code=code,
            name=name,
            year=year,
            semester=semester,
            course_type=course_type,
            syllabus_file=filename
        )
        
        app.logger.info('Adding course to database: %s', course)
        db.session.add(course)
        db.session.commit()
        app.logger.info('Course added successfully')
        
        return redirect(url_for('view_syllabus'))

    except Exception as e:
        app.logger.error('Error adding course: %s', str(e), exc_info=True)
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

    except Exception as e:
        db.session.rollback()
        app.logger.error(f'Error adding course: {str(e)}')
        return jsonify({'error': f'Error adding course: {str(e)}'}), 400

@app.route('/view_syllabus')
def view_syllabus():
    year = request.args.get('year', '')
    semester = request.args.get('semester', '')
    course_type = request.args.get('course_type', '')
    
    query = Course.query
    
    if year:
        query = query.filter_by(year=year)
    if semester:
        query = query.filter_by(semester=semester)
    if course_type:
        query = query.filter_by(course_type=course_type)
    
    courses = query.order_by(Course.year, Course.semester, Course.code).all()
    return render_template('view_syllabus.html', courses=courses, selected_year=year, selected_semester=semester, selected_type=course_type)

@app.route('/get_courses')
def get_courses():
    semester_type = request.args.get('semester_type')
    year = request.args.get('year')
    courses = Course.query.filter_by(semester_type=semester_type, year=int(year)).all()
    return jsonify([
        {
            'id': c.id,
            'code': c.code,
            'name': c.name,
            'credits': c.credits,
            'semester': c.semester,
            'course_type': c.course_type
        } for c in courses
    ])

# Load Calculation Routes (re-added)
@app.route('/load_calculation', methods=['GET', 'POST'])
def load_calculation():
    if request.method == 'POST':
        year = request.form.get('year')
        subject_code = request.form.get('subject_code')
        subject_name = request.form.get('subject_name')
        theory_hours = request.form.get('theory_hours')
        practical_hours = request.form.get('practical_hours')
        num_batches = request.form.get('num_batches')
        num_divisions = request.form.get('num_divisions')
        load = LoadCalculation(
            year=year,
            subject_code=subject_code,
            subject_name=subject_name,
            theory_hours=theory_hours,
            practical_hours=practical_hours,
            num_batches=num_batches,
            num_divisions=num_divisions
        )
        db.session.add(load)
        db.session.commit()
        return redirect(url_for('load_calculation'))
    selected_year = request.args.get('year', 'First Year')
    loads = LoadCalculation.query.filter_by(year=selected_year).all()
    return render_template('load_calculation.html', loads=loads, selected_year=selected_year)


@app.route('/calculate_load')
def calculate_load():
    faculty_loads = db.session.query(
        Faculty,
        db.func.sum(LoadAllocation.hours_allocated).label('total_hours')
    ).join(LoadAllocation).group_by(Faculty.id).all()
    return render_template('load_calculation.html', faculty_loads=faculty_loads)

@app.route('/rooms')
def rooms():
    # Get filter parameters
    category = request.args.get('category', '')
    floor = request.args.get('floor', '')
    
    # Base query
    query = Room.query
    
    # Apply filters if provided
    if category:
        query = query.filter(Room.category == category)
    if floor:
        query = query.filter(Room.floor == floor)
    
    # Restrict categories to Lab, Lecture Hall, and Auditorium
    categories = ['Lab', 'Lecture Hall', 'Auditorium']
    floors = db.session.query(Room.floor.distinct()).all()
    
    # Get filtered rooms
    rooms = query.all()
    
    return render_template('rooms.html', 
                         rooms=rooms,
                         categories=categories,
                         floors=[floor[0] for floor in floors],
                         selected_category=category,
                         selected_floor=floor)

@app.route('/add_room', methods=['POST'])
def add_room():
    name = request.form.get('name')
    capacity = request.form.get('capacity')
    room_type = request.form.get('room_type')
    floor = request.form.get('floor')
    category = request.form.get('category')

    room = Room(
        name=name,
        capacity=capacity,
        room_type=room_type,
        floor=floor,
        category=category
    )
    db.session.add(room)
    db.session.commit()

    return redirect(url_for('rooms'))

# Edit room
@app.route('/edit_room/<int:room_id>', methods=['POST'])
def edit_room(room_id):
    room = Room.query.get_or_404(room_id)
    room.name = request.form.get('name')
    room.capacity = request.form.get('capacity')
    room.room_type = request.form.get('room_type')
    room.floor = request.form.get('floor')
    room.category = request.form.get('category')
    db.session.commit()
    return redirect(url_for('rooms'))

# Delete room
@app.route('/delete_room/<int:room_id>', methods=['POST'])
def delete_room(room_id):
    room = Room.query.get_or_404(room_id)
    db.session.delete(room)
    db.session.commit()
    return redirect(url_for('rooms'))

@app.route('/generate_timetable', methods=['GET','POST'])
def generate_timetable():
    timetable = []
    selected_year = None
    if request.method == 'POST':
        selected_year = request.form['year']
        college_time = request.form['college_time']
        break_time = request.form['break_time']
        lab_time1 = request.form['lab_time1']
        lab_time2 = request.form.get('lab_time2', '').strip()
        lab2_not_eligible = request.form.get('lab2_not_eligible') == 'on'
        # Floors selection for lecture halls and labs
        lec_floors = request.form.getlist('lec_floors')  # e.g. ['1','2']
        lab_floors = request.form.getlist('lab_floors')

        # Timetable generation logic (PDF-style)
        divisions = ['A', 'B', 'C', 'D', 'E']
        days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday']
        # Dynamically generate time slots based on college timing
        from datetime import datetime, timedelta
        def parse_time(tstr):
            return datetime.strptime(tstr, '%H:%M')
        college_start, college_end = college_time.split('-')
        start_dt = parse_time(college_start)
        end_dt = parse_time(college_end)
        slots = []
        curr = start_dt
        while curr < end_dt:
            next_slot = curr + timedelta(hours=1)
            slot_str = f"{curr.strftime('%H:%M')}-{next_slot.strftime('%H:%M')}"
            slots.append(slot_str)
            curr = next_slot
        # Standardize break time to match slot format
        break_start, break_end = break_time.split('-')
        break_slot = f"{break_start}:00-{break_end}:00" if len(break_start) == 2 else break_time
        # Replace the slot matching the break start with the break slot
        time_slots = []
        for slot in slots:
            slot_start = slot.split('-')[0]
            if slot_start == break_start:
                time_slots.append(break_time)  # Use the break time as provided (should be in 'HH:MM-HH:MM' format)
            else:
                time_slots.append(slot)
        # Remove any duplicate slots (e.g., if break_time matches a slot)
        seen = set()
        unique_time_slots = []
        for slot in time_slots:
            if slot not in seen:
                unique_time_slots.append(slot)
                seen.add(slot)
        time_slots = unique_time_slots
        # Parse lab allowed time range(s)
        lab_ranges = []
        if lab_time1:
            lab_start1, lab_end1 = lab_time1.split('-')
            lab_ranges.append((lab_start1, lab_end1))
        if lab_time2 and not lab2_not_eligible:
            lab_start2, lab_end2 = lab_time2.split('-')
            lab_ranges.append((lab_start2, lab_end2))
        # Fetch allocations and rooms
        allocations = FacultyLoadAllocation.query.filter_by(year=selected_year).all()
        rooms = Room.query.all()
        # Prepare allocations per division
        allocs_by_div = {div: [] for div in divisions}
        for alloc in allocations:
            for idx, div in enumerate(['A','B','C','D','E']):
                faculty = getattr(alloc, f'division_{div.lower()}')
                if faculty and str(faculty).strip().upper() != 'NONE':
                    allocs_by_div[div].append({
                        'subject': alloc.subject,
                        'faculty': faculty,
                        'weekly_hours': alloc.weekly_hours,
                        'category': alloc.category
                    })
        # Validation: print/log allocations for each division
        import sys
        for div in divisions:
            print(f"[Timetable Debug] Division {div} allocations: {allocs_by_div[div]}", file=sys.stderr)
        # Warn if D or E is empty
        if not allocs_by_div['D']:
            print("[Timetable Warning] Division D has no allocations. Check FacultyLoadAllocation for division_d.", file=sys.stderr)
            for alloc in allocations:
                print(f"[D] {alloc.subject}: {getattr(alloc, 'division_d')}", file=sys.stderr)
        if not allocs_by_div['E']:
            print("[Timetable Warning] Division E has no allocations. Check FacultyLoadAllocation for division_e.", file=sys.stderr)
            for alloc in allocations:
                print(f"[E] {alloc.subject}: {getattr(alloc, 'division_e')}", file=sys.stderr)
        # Assign rooms by type and selected floors
        if lec_floors:
            lec_rooms = [r for r in rooms if r.floor in lec_floors and ('lecture' in r.room_type.lower() or 'hall' in r.room_type.lower())]
        else:
            lec_rooms = [r for r in rooms if 'lecture' in r.room_type.lower() or 'hall' in r.room_type.lower()]
        if lab_floors:
            lab_rooms = [r for r in rooms if r.floor in lab_floors and ('lab' in r.room_type.lower() or 'lab' in r.category.lower())]
        else:
            lab_rooms = [r for r in rooms if 'lab' in r.room_type.lower() or 'lab' in r.category.lower()]
        # Build timetable per division
        timetable = {}
        # Track used rooms, faculties, subjects for each slot across all divisions
        used_rooms = {(t_idx, d_idx): set() for t_idx in range(len(time_slots)) for d_idx in range(len(days))}
        used_faculties = {(t_idx, d_idx): set() for t_idx in range(len(time_slots)) for d_idx in range(len(days))}
        used_subjects = {(t_idx, d_idx): set() for t_idx in range(len(time_slots)) for d_idx in range(len(days))}
        for div in divisions:
            # Initialize empty table: time_slots x days
            table = [[{'subject': '', 'faculty': '', 'room': '', 'type': ''} for _ in days] for _ in time_slots]
            # Place breaks
            for t_idx, slot in enumerate(time_slots):
                if slot == break_time:
                    for d_idx in range(len(days)):
                        table[t_idx][d_idx] = {'subject': 'BR', 'faculty': '', 'room': '', 'type': 'Break'}
            # --- 1. Assign all labs in allowed lab slots (2-hour blocks, one per day, per division) ---
            lab_subjs = [dict(s) for s in allocs_by_div[div] if s['category'].lower() == 'lab']
            theory_subjs = [dict(s) for s in allocs_by_div[div] if s['category'].lower() != 'lab']
            faculty_last_slot = {subj['faculty']: -2 for subj in lab_subjs + theory_subjs}
            # Mark lab slots used per day
            for subj in lab_subjs:
                hours_left = subj['weekly_hours']
                for d_idx, day in enumerate(days):
                    if hours_left < 2:
                        break
                    # Find 2 consecutive available lab slots in allowed range
                    found = False
                    for t_idx in range(len(time_slots)-1):
                        slot = time_slots[t_idx]
                        next_slot = time_slots[t_idx+1]
                        # Both slots must be available and not a break
                        if (table[t_idx][d_idx]['subject'] or slot == break_time or
                            table[t_idx+1][d_idx]['subject'] or next_slot == break_time):
                            continue
                        # Both slots must be in allowed lab range
                        slot_start1 = slot.split('-')[0]
                        slot_start2 = next_slot.split('-')[0]
                        allowed1 = allowed2 = False
                        for lstart, lend in lab_ranges:
                            if lstart <= slot_start1 <= lend:
                                allowed1 = True
                            if lstart <= slot_start2 <= lend:
                                allowed2 = True
                        if not (allowed1 and allowed2):
                            continue
                        # Assign lab room (randomized, no clash)
                        import random
                        available_lab_rooms = [r for r in lab_rooms if r.name not in used_rooms[(t_idx, d_idx)] and r.name not in used_rooms[(t_idx+1, d_idx)]]
                        if not available_lab_rooms:
                            continue
                        room = random.choice(available_lab_rooms).name
                        # Check faculty and subject clash
                        if (subj['faculty'] in used_faculties[(t_idx, d_idx)] or subj['faculty'] in used_faculties[(t_idx+1, d_idx)] or
                            subj['subject'] in used_subjects[(t_idx, d_idx)] or subj['subject'] in used_subjects[(t_idx+1, d_idx)]):
                            continue
                        table[t_idx][d_idx] = {
                            'subject': subj['subject'],
                            'faculty': subj['faculty'],
                            'room': room,
                            'type': subj['category']
                        }
                        table[t_idx+1][d_idx] = {
                            'subject': subj['subject'],
                            'faculty': subj['faculty'],
                            'room': room,
                            'type': subj['category']
                        }
                        used_rooms[(t_idx, d_idx)].add(room)
                        used_rooms[(t_idx+1, d_idx)].add(room)
                        used_faculties[(t_idx, d_idx)].add(subj['faculty'])
                        used_faculties[(t_idx+1, d_idx)].add(subj['faculty'])
                        used_subjects[(t_idx, d_idx)].add(subj['subject'])
                        used_subjects[(t_idx+1, d_idx)].add(subj['subject'])
                        faculty_last_slot[subj['faculty']] = t_idx+1
                        hours_left -= 2
                        found = True
                        break
                    if found:
                        continue  # Only one lab block per day per subject
            # --- 2. Assign theory subjects only to non-lab, non-break, non-filled slots ---
            for subj in theory_subjs:
                hours_left = subj['weekly_hours']
                # Spread theory: try to assign one per day first (subject only once per day)
                for d_idx, day in enumerate(days):
                    if hours_left == 0:
                        break
                    # Check if this subject is already assigned today in this division
                    subject_already_today = False
                    for t_idx in range(len(time_slots)):
                        if table[t_idx][d_idx]['subject'] == subj['subject']:
                            subject_already_today = True
                            break
                    if subject_already_today:
                        continue
                    for t_idx, slot in enumerate(time_slots):
                        cell = table[t_idx][d_idx]
                        # Never schedule in break slot
                        if slot == break_time or cell['type'] == 'Break':
                            continue
                        if cell['subject']:
                            continue
                        # Do not assign theory in lab time ranges
                        slot_start = slot.split('-')[0]
                        in_lab_range = False
                        for lstart, lend in lab_ranges:
                            if lstart <= slot_start <= lend:
                                in_lab_range = True
                                break
                        if in_lab_range:
                            continue
                        # Minimize consecutive classes for faculty
                        if faculty_last_slot[subj['faculty']] == t_idx - 1:
                            continue
                        # Assign lecture room (randomized, no clash)
                        import random
                        available_lec_rooms = [r for r in lec_rooms if r.name not in used_rooms[(t_idx, d_idx)]]
                        if not available_lec_rooms:
                            continue
                        room = random.choice(available_lec_rooms).name
                        # Check faculty/subject clash
                        if subj['faculty'] in used_faculties[(t_idx, d_idx)] or subj['subject'] in used_subjects[(t_idx, d_idx)]:
                            continue
                        table[t_idx][d_idx] = {
                            'subject': subj['subject'],
                            'faculty': subj['faculty'],
                            'room': room,
                            'type': subj['category']
                        }
                        used_rooms[(t_idx, d_idx)].add(room)
                        used_faculties[(t_idx, d_idx)].add(subj['faculty'])
                        used_subjects[(t_idx, d_idx)].add(subj['subject'])
                        faculty_last_slot[subj['faculty']] = t_idx
                        hours_left -= 1
                        break  # Only one per day for spreading
                # If hours still left, fill any available slot (not lab, not break, not filled)
                while hours_left > 0:
                    placed = False
                    for d_idx, day in enumerate(days):
                        for t_idx, slot in enumerate(time_slots):
                            cell = table[t_idx][d_idx]
                            # Never schedule in break slot
                            if slot == break_time or cell['type'] == 'Break':
                                continue
                            if cell['subject']:
                                continue
                            # Do not assign theory in lab time ranges
                            slot_start = slot.split('-')[0]
                            in_lab_range = False
                            for lstart, lend in lab_ranges:
                                if lstart <= slot_start <= lend:
                                    in_lab_range = True
                                    break
                            if in_lab_range:
                                continue
                            if faculty_last_slot[subj['faculty']] == t_idx - 1:
                                continue
                            # Assign lecture room (randomized, no clash)
                            import random
                            available_lec_rooms = [r for r in lec_rooms if r.name not in used_rooms[(t_idx, d_idx)]]
                            if not available_lec_rooms:
                                continue
                            room = random.choice(available_lec_rooms).name
                            if subj['faculty'] in used_faculties[(t_idx, d_idx)] or subj['subject'] in used_subjects[(t_idx, d_idx)]:
                                continue
                            table[t_idx][d_idx] = {
                                'subject': subj['subject'],
                                'faculty': subj['faculty'],
                                'room': room,
                                'type': subj['category']
                            }
                            used_rooms[(t_idx, d_idx)].add(room)
                            used_faculties[(t_idx, d_idx)].add(subj['faculty'])
                            used_subjects[(t_idx, d_idx)].add(subj['subject'])
                            faculty_last_slot[subj['faculty']] = t_idx
                            hours_left -= 1
                            placed = True
                            break
                        if hours_left == 0 or placed:
                            break
                    if not placed:
                        break  # No more slots available

            timetable[div] = table
        # Save timetable and time_slots for view_timetable
        import pickle
        semester = request.form.get('semester')
        import os
        TIMETABLE_DIR = os.path.join(os.path.dirname(__file__), 'timetables')
        os.makedirs(TIMETABLE_DIR, exist_ok=True)
        if semester:
            tt_filename = os.path.join(TIMETABLE_DIR, f'timetable_{selected_year}_sem{semester}.pkl')
        else:
            tt_filename = os.path.join(TIMETABLE_DIR, f'timetable_{selected_year}.pkl')
        try:
            with open(tt_filename, 'wb') as f:
                pickle.dump({'timetable': timetable, 'time_slots': time_slots}, f)
        except Exception as e:
            return render_template('generate_timetable.html', timetable=None, selected_year=selected_year, error_message='Failed to save timetable: ' + str(e))
        
        # Build faculty timetable
        faculties = set()
        for div, table in timetable.items():
            for t_idx in range(len(table)):
                for d_idx in range(len(table[t_idx])):
                    faculty_name = table[t_idx][d_idx]['faculty']
                    if faculty_name:
                        faculties.add(faculty_name)
        faculty_timetable = {}
        for faculty in faculties:
            faculty_table = [[{'division': None, 'subject': '', 'room': ''} for _ in days] for _ in time_slots]
            for div, tbl in timetable.items():
                for t_idx in range(len(tbl)):
                    for d_idx in range(len(tbl[t_idx])):
                        cell = tbl[t_idx][d_idx]
                        if cell['faculty'] == faculty:
                            faculty_table[t_idx][d_idx] = {
                                'division': div,
                                'subject': cell['subject'],
                                'room': cell['room']
                            }
            faculty_timetable[faculty] = faculty_table

        # Build room timetable
        rooms_set = set()
        for div, tbl in timetable.items():
            for t_idx in range(len(tbl)):
                for d_idx in range(len(tbl[t_idx])):
                    room_name = tbl[t_idx][d_idx]['room']
                    if room_name:
                        rooms_set.add(room_name)
        # Build room timetable (fixed: aggregate all slots for each room across all divisions)
        room_timetable = {}
        for room_name in rooms_set:
            # Initialize empty table: time_slots x days
            room_table = [[{'division': '', 'subject': '', 'faculty': ''} for _ in days] for _ in time_slots]
            for div, tbl in timetable.items():
                for t_idx in range(len(tbl)):
                    for d_idx in range(len(tbl[t_idx])):
                        cell = tbl[t_idx][d_idx]
                        if cell['room'] == room_name and cell['subject']:
                            # If already occupied, concatenate info (for shared slots)
                            prev = room_table[t_idx][d_idx]
                            if prev['subject']:
                                room_table[t_idx][d_idx] = {
                                    'division': f"{prev['division']}, {div}",
                                    'subject': f"{prev['subject']}, {cell['subject']}",
                                    'faculty': f"{prev['faculty']}, {cell['faculty']}"
                                }
                            else:
                                room_table[t_idx][d_idx] = {
                                    'division': div,
                                    'subject': cell['subject'],
                                    'faculty': cell['faculty']
                                }
            room_timetable[room_name] = room_table

        return render_template('generate_timetable.html', timetable=timetable, selected_year=selected_year, days=days, time_slots=time_slots, faculty_timetable=faculty_timetable, room_timetable=room_timetable)
    return render_template('generate_timetable.html', timetable=None, selected_year=selected_year)


@app.route('/delete_timetable/<filename>', methods=['POST'])
def delete_timetable(filename):
    import os
    import re
    import os
    TIMETABLE_DIR = os.path.join(os.path.dirname(__file__), 'timetables')
    file_path = os.path.join(TIMETABLE_DIR, filename)
    if re.match(r'^timetable_[A-Za-z]+(_sem\d+)?\.pkl$', filename):
        try:
            os.remove(file_path)
        except Exception as e:
            pass  # Optionally log error
    return redirect(url_for('save_timetable'))

@app.route('/save_timetable')
def save_timetable():
    import os
    import re
    import os
    TIMETABLE_DIR = os.path.join(os.path.dirname(__file__), 'timetables')
    if not os.path.exists(TIMETABLE_DIR):
        os.makedirs(TIMETABLE_DIR)
    timetable_files = [f for f in os.listdir(TIMETABLE_DIR) if f.startswith('timetable_') and f.endswith('.pkl')]
    timetables = []
    for fname in timetable_files:
        match = re.match(r'timetable_([A-Za-z]+)(?:_sem(\d+))?\.pkl', fname)
        if match:
            year = match.group(1)
            semester = match.group(2) if match.group(2) else None
            timetables.append({'filename': fname, 'year': year, 'semester': semester})
    timetables = sorted(timetables, key=lambda x: (x['year'], x['semester'] or ''))
    return render_template('save_timetable.html', timetables=timetables)


@app.route('/backup_restore')
def backup_restore():
    message = request.args.get('message')
    return render_template('backup_restore.html', message=message)

@app.route('/download_backup')
def download_backup():
    import os
    return send_from_directory(os.path.dirname(app.config['SQLALCHEMY_DATABASE_URI'].replace('sqlite:///','')) or '.', 'timetable.db', as_attachment=True)

@app.route('/restore_backup', methods=['POST'])
def restore_backup():
    import os
    file = request.files['backup_file']
    if file:
        db_path = app.config['SQLALCHEMY_DATABASE_URI'].replace('sqlite:///','')
        file.save(db_path)
        return redirect(url_for('backup_restore', message='Database restored successfully!'))
    return redirect(url_for('backup_restore', message='No file uploaded.'))

@app.route('/view_timetable')
def view_timetable():
    from flask import request
    selected_year = request.args.get('year')
    selected_semester = request.args.get('semester')
    selected_division = request.args.get('division')
    timetable = None
    days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday']
    time_slots = []
    # Try to load the generated timetable for the selected year (and semester), if available
    tt_path = None
    import os
    TIMETABLE_DIR = os.path.join(os.path.dirname(__file__), 'timetables')
    if selected_year and selected_semester:
        tt_path = os.path.join(TIMETABLE_DIR, f'timetable_{selected_year}_sem{selected_semester}.pkl')
    elif selected_year:
        tt_path = os.path.join(TIMETABLE_DIR, f'timetable_{selected_year}.pkl')
    import pickle
    error_message = None
    if tt_path and os.path.exists(tt_path):
        try:
            with open(tt_path, 'rb') as f:
                data = pickle.load(f)
                timetable = data.get('timetable') if isinstance(data, dict) else data
                time_slots = data.get('time_slots', []) if isinstance(data, dict) else []
        except Exception as e:
            timetable = None
            time_slots = []
            error_message = f"Error loading timetable: {str(e)}"
    elif tt_path:
        error_message = "No timetable found for the selected year/semester."
    return render_template(
        'view_timetable.html',
        timetable=timetable,
        selected_year=selected_year,
        selected_semester=selected_semester,
        selected_division=selected_division,
        days=days,
        time_slots=time_slots,
        error_message=error_message
    )

def init_db():
    with app.app_context():
        # Create all tables if not existing (won't delete data)
        db.create_all()
        print("Database tables ensured/created successfully!")

if __name__ == "__main__":
    # Create DB file if missing
    db_path = os.path.join(basedir, 'timetable.db')
    if not os.path.exists(db_path):
        init_db()
    app.run(debug=True, port=5001)
