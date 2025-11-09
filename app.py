import os, json, threading, uuid, random
from flask import Flask, render_template, request, redirect, url_for, send_file, flash, jsonify, session
from werkzeug.utils import secure_filename
from config import UPLOAD_FOLDER, ALLOWED_EXTENSIONS, SECRET_KEY
from utils.resume_parser import extract_text
from utils.skill_matcher import extract_skills, highlight_text
from utils.report_generator import generate_pdf, generate_excel
from utils.ai_suggestions import generate_suggestions
from utils.visualizations import generate_all_visualizations
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
from flask_pymongo import PyMongo
from flask_bcrypt import Bcrypt
from bson.objectid import ObjectId
from flask_mail import Mail, Message

app = Flask(__name__)
app.config["MONGO_URI"] = "mongodb://localhost:27017/resume_screener_db"
app.secret_key = SECRET_KEY
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

# Email Configuration
app.config['MAIL_SERVER'] = 'smtp.gmail.com'
app.config['MAIL_PORT'] = 587
app.config['MAIL_USE_TLS'] = True
app.config['MAIL_USERNAME'] = os.environ.get('MAIL_USERNAME', 'anjalimadhavi19@gmail.com')  # Use environment variable
app.config['MAIL_PASSWORD'] = os.environ.get('MAIL_PASSWORD', 'gvptjaecjxbacnaf')     # Use environment variable
app.config['MAIL_DEFAULT_SENDER'] = os.environ.get('MAIL_USERNAME', 'anjalimadhavi19@gmail.com')

mongo = PyMongo(app)
bcrypt = Bcrypt(app)
mail = Mail(app)

# Access the users collection
users = mongo.db.users

HISTORY_FILE = os.path.join(UPLOAD_FOLDER, 'history.json')
if not os.path.exists(HISTORY_FILE):
    with open(HISTORY_FILE,'w') as f:
        json.dump([], f)

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.',1)[1].lower() in ALLOWED_EXTENSIONS

def save_history(entry):
    with open(HISTORY_FILE,'r+') as f:
        data = json.load(f)
        data.insert(0, entry)
        data = data[:100]
        f.seek(0); f.truncate(); json.dump(data, f, indent=2)

def process_resume(file_path, filename, job_keys=None, agg_mode='union'):
    text = extract_text(file_path)
    if not job_keys:
        job_keys = ['default']
    elif isinstance(job_keys, str):
        job_keys = [job_keys]

    if agg_mode == 'intersection' and len(job_keys) > 1:
        role_lists = [set(__import__('json').load(open(os.path.join(os.path.dirname(__file__), '..', 'data', 'job_skills.json'), 'r')) .get(k, [])) for k in job_keys]
        combined_skills = list(set.intersection(*role_lists)) if role_lists else []
        pass

    found, missing, highlights, match_percent, per_role_scores = extract_skills(text, job_key=job_keys, return_per_role=True)
    suggestions = generate_suggestions(missing, top_n=6)
    result = {
        'id': str(uuid.uuid4()),
        'filename': filename,
        'text_snippet': (text[:2000] + '...') if len(text)>2000 else text,
        'text_highlighted': highlight_text(text, found),
        'found': found,
        'missing': missing,
        'highlights': highlights,
        'match_percent': match_percent,
        'per_role_scores': per_role_scores,
        'job_keys': job_keys,
        'agg_mode': agg_mode,
        'suggestions': suggestions
    }
    visualizations = generate_all_visualizations(result)
    result['visualizations'] = visualizations

    with open(os.path.join(app.config['UPLOAD_FOLDER'], filename + '.json'),'w', encoding='utf-8') as f:
        json.dump(result, f, indent=2)
    save_history({'id': result['id'], 'filename': filename, 'match_percent': match_percent, 'per_role_scores': per_role_scores})
    return result


# -----------------
# Authentication
# -----------------

@app.route('/')
def index():
    """Root route - redirect to login if not authenticated"""
    if 'user' not in session:
        return redirect(url_for('login'))
    return redirect(url_for('home'))


@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'GET':
        return render_template('signup.html')
    
    email = request.form.get('email', '').lower().strip()
    password = request.form.get('password')
    name = request.form.get('name', '').strip()
    
    if not email or not password or not name:
        flash('All fields are required', 'danger')
        return redirect(url_for('signup'))
    
    # Check if user already exists
    existing_user = users.find_one({'email': email})
    if existing_user:
        flash('User already exists. Please login.', 'warning')
        return redirect(url_for('login'))
    
    # Create user with hashed password
    hashed_password = generate_password_hash(password)
    otp = str(random.randint(100000, 999999))
    
    users.insert_one({
        'email': email,
        'password': hashed_password,
        'name': name,
        'verified': False,
        'otp': otp
    })
    
    # Send OTP via email
    try:
        msg = Message(
            "Resume Screener - Email Verification",
            recipients=[email]
        )
        msg.body = f"Hi {name},\n\nYour OTP for email verification is: {otp}\n\nThis code will expire in 10 minutes.\n\nThank you!"
        mail.send(msg)
        flash('OTP sent to your email. Please verify to complete signup.', 'info')
    except Exception as e:
        flash(f'Error sending email: {str(e)}. Please try again.', 'danger')
        users.delete_one({'email': email})  # Clean up user if email fails
        return redirect(url_for('signup'))
    
    session['pending_email'] = email
    return redirect(url_for('verify_otp'))


@app.route('/verify-otp', methods=['GET', 'POST'])
def verify_otp():
    email = session.get('pending_email')
    if not email:
        flash('Session expired. Please signup again.', 'warning')
        return redirect(url_for('signup'))
    
    user = users.find_one({'email': email})
    if not user:
        flash('User not found. Please signup again.', 'danger')
        session.pop('pending_email', None)
        return redirect(url_for('signup'))
    
    if request.method == 'POST':
        entered_otp = request.form.get('otp', '').strip()
        
        if user['otp'] == entered_otp:
            # Mark user as verified
            users.update_one(
                {'email': email},
                {'$set': {'verified': True}, '$unset': {'otp': ""}}
            )
            session.pop('pending_email', None)
            flash('Email verified successfully! Please login.', 'success')
            return redirect(url_for('login'))
        else:
            flash('Invalid OTP. Please try again.', 'danger')
    
    return render_template('otp_verify.html', email=email)


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'GET':
        return render_template('login.html')
    
    email = request.form.get('email', '').lower().strip()
    password = request.form.get('password')
    
    if not email or not password:
        flash('Email and password are required', 'danger')
        return redirect(url_for('login'))
    
    user = users.find_one({'email': email})
    
    if not user:
        flash('No account found. Please signup first.', 'danger')
        return redirect(url_for('signup'))
    
    # Check if user is verified
    if not user.get('verified', False):
        flash('Please verify your email first.', 'warning')
        session['pending_email'] = email
        return redirect(url_for('verify_otp'))
    
    # Verify password
    if not check_password_hash(user['password'], password):
        flash('Incorrect password. Please try again.', 'danger')
        return redirect(url_for('login'))
    
    # Login successful - no OTP needed for existing verified users
    session['user'] = email
    flash('Login successful!', 'success')
    return redirect(url_for('home'))


@app.route('/logout')
def logout():
    session.pop('user', None)
    flash('Logged out successfully', 'info')
    return redirect(url_for('login'))


@app.route('/home')
def home():
    """Main upload page - requires login"""
    if 'user' not in session:
        return redirect(url_for('login'))
    
    job_skills_path = os.path.join(os.path.dirname(__file__), 'data', 'job_skills.json')
    with open(job_skills_path, 'r', encoding='utf-8') as f:
        skills = json.load(f)
    roles = {k: k.replace('_', ' ').title() for k in skills.keys()}
    return render_template('home.html', roles=roles)


@app.route('/upload', methods=['POST'])
def upload():
    if 'user' not in session:
        return redirect(url_for('login'))
    
    file = request.files.get('resume')
    job_keys = request.form.getlist('job_key') or ['default']
    agg_mode = request.form.get('agg_mode', 'union')
    if not file or file.filename == '':
        flash('No file provided','danger'); return redirect(url_for('home'))
    if not allowed_file(file.filename):
        flash('Invalid file type','danger'); return redirect(url_for('home'))
    filename = secure_filename(file.filename)
    save_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    file.save(save_path)
    thread = threading.Thread(target=process_resume, args=(save_path, filename, job_keys, agg_mode))
    thread.start()
    flash('Resume uploaded and being processed. Open Dashboard to view results.','success')
    return redirect(url_for('dashboard'))


@app.route('/dashboard')
def dashboard():
    if 'user' not in session:
        return redirect(url_for('login'))
    
    with open(HISTORY_FILE,'r') as f:
        history = json.load(f)
    uploads = []
    for fname in os.listdir(app.config['UPLOAD_FOLDER']):
        if fname.endswith('.json') and not fname == 'history.json':
            with open(os.path.join(app.config['UPLOAD_FOLDER'], fname),'r', encoding='utf-8') as f:
                uploads.append(json.load(f))
    uploads = sorted(uploads, key=lambda x: x.get('match_percent',0), reverse=True)
    colors = [f'rgba({random.randint(30,220)},{random.randint(30,220)},{random.randint(30,220)},0.85)' for _ in range(20)]
    return render_template('dashboard.html', uploads=uploads, history=history, colors=colors)


@app.route('/result/<file_id>')
def result(file_id):
    if 'user' not in session:
        return redirect(url_for('login'))
    
    for fname in os.listdir(app.config['UPLOAD_FOLDER']):
        if fname.endswith('.json') and not fname=='history.json':
            with open(os.path.join(app.config['UPLOAD_FOLDER'], fname),'r', encoding='utf-8') as f:
                data = json.load(f)
                if data.get('id') == file_id:
                    if 'visualizations' not in data:
                        data['visualizations'] = generate_all_visualizations(data)
                        with open(os.path.join(app.config['UPLOAD_FOLDER'], fname), 'w', encoding='utf-8') as wf:
                            json.dump(data, wf, indent=2)
                    return render_template('result.html', result=data)
    flash('Result not found','danger')
    return redirect(url_for('dashboard'))


@app.route('/compare', methods=['GET','POST'])
def compare():
    if 'user' not in session:
        return redirect(url_for('login'))
    
    uploads = []
    for fname in os.listdir(app.config['UPLOAD_FOLDER']):
        if fname.endswith('.json') and not fname=='history.json':
            with open(os.path.join(app.config['UPLOAD_FOLDER'], fname),'r', encoding='utf-8') as f:
                uploads.append(json.load(f))
    uploads = sorted(uploads, key=lambda x: x.get('match_percent',0), reverse=True)
    if request.method == 'POST':
        selected = request.form.getlist('files')[:3]
        selected_data = [u for u in uploads if u['filename'] in selected]
        return render_template('compare.html', selected=selected_data, colors=[f'rgba({random.randint(30,220)},{random.randint(30,220)},{random.randint(30,220)},0.85)' for _ in range(5)])
    return render_template('compare_select.html', uploads=uploads)


@app.route('/download/<filename>/<rtype>')
def download(filename, rtype):
    if 'user' not in session:
        return redirect(url_for('login'))
    
    if rtype not in ['pdf', 'xlsx']:
        flash('Invalid download type requested', 'danger')
        return redirect(url_for('dashboard'))
    
    safe_filename = secure_filename(filename)
    json_path = os.path.join(app.config['UPLOAD_FOLDER'], safe_filename + '.json')
    
    if not os.path.exists(json_path):
        flash('Analysis result not available', 'danger')
        return redirect(url_for('dashboard'))
    
    try:
        with open(json_path, 'r', encoding='utf-8') as f:
            res = json.load(f)
        
        out = os.path.join(app.config['UPLOAD_FOLDER'], safe_filename + 
                          ('.pdf' if rtype == 'pdf' else '.xlsx'))
        
        if rtype == 'pdf':
            generate_pdf(filename, res, out)
        else:
            generate_excel(filename, res, out)
        
        if not os.path.exists(out):
            raise Exception("Failed to generate output file")
            
        return send_file(
            out,
            as_attachment=True,
            download_name=f"{safe_filename}_report.{rtype}"
        )
        
    except Exception as e:
        flash(f'Error generating report: {str(e)}', 'danger')
        return redirect(url_for('dashboard'))


if __name__=='__main__':
    app.run(debug=True)