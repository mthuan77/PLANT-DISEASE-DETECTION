import os, io, csv, uuid, base64
from datetime import datetime
from io import StringIO
from functools import wraps

from flask import (Flask, render_template, request, jsonify,
                   Response, redirect, url_for, session, flash)
from werkzeug.utils import secure_filename
import tensorflow as tf
from PIL import Image

from predict_utils import predict_disease
from models import db, User, History, save_history_record

app = Flask(__name__)

# ── Cấu hình ──────────────────────────────────────────────────────────
BASE_DIR = os.path.abspath(os.path.dirname(__file__))
UPLOAD_FOLDER = os.path.join(BASE_DIR, 'static', 'uploads')

app.config.update(
    SECRET_KEY            = os.environ.get('SECRET_KEY', 'dev-change-this-in-prod'),
    SQLALCHEMY_DATABASE_URI = 'sqlite:///' + os.path.join(BASE_DIR, 'database.db'),
    SQLALCHEMY_TRACK_MODIFICATIONS = False,
    MAX_CONTENT_LENGTH    = 16 * 1024 * 1024,   # 16 MB
    UPLOAD_FOLDER         = UPLOAD_FOLDER,
)
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

db.init_app(app)

with app.app_context():
    db.create_all()
    # Tạo tài khoản admin mặc định nếu chưa có
    if not User.query.filter_by(username='admin').first():
        admin = User(username='admin', role='admin')
        admin.set_password('admin123')
        db.session.add(admin)
        db.session.commit()
        print("[LOG] ✅ Tài khoản admin mặc định đã được tạo (admin / admin123)")
    print("[LOG] ✅ Database SQLite sẵn sàng.")

# ── Load model ────────────────────────────────────────────────────────
MODEL_PATH = os.path.join(BASE_DIR, 'model', 'model.h5')
if os.path.exists(MODEL_PATH):
    model = tf.keras.models.load_model(MODEL_PATH)
    print("[LOG] ✅ Model đã nạp xong.")
else:
    print(f"[LOG] ❌ Không tìm thấy model tại: {MODEL_PATH}")
    model = None

RAW_CLASSES = [
    'Corn_(maize)___Common_rust_', 'Corn_(maize)___healthy',
    'Potato___Early_blight', 'Potato___Late_blight', 'Potato___healthy',
    'Tomato___Bacterial_spot', 'Tomato___Early_blight', 'Tomato___Late_blight',
    'Tomato___Leaf_Mold', 'Tomato___healthy',
]

# ── Decorators ────────────────────────────────────────────────────────
def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            flash('Bạn cần đăng nhập để truy cập trang này.', 'warning')
            return redirect(url_for('login_page'))
        return f(*args, **kwargs)
    return decorated

def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login_page'))
        if session.get('role') != 'admin':
            flash('Bạn không có quyền truy cập trang này.', 'danger')
            return redirect(url_for('index'))
        return f(*args, **kwargs)
    return decorated

def current_user():
    if 'user_id' in session:
        return User.query.get(session['user_id'])
    return None

# ── Context processor: đưa user vào mọi template ─────────────────────
@app.context_processor
def inject_user():
    return dict(current_user=current_user())

# ══════════════════════════════════════════════════════════════════════
# AUTH ROUTES
# ══════════════════════════════════════════════════════════════════════
@app.route('/login', methods=['GET'])
def login_page():
    if 'user_id' in session:
        return redirect(url_for('index'))
    return render_template('login.html')

@app.route('/login', methods=['POST'])
def login():
    username = request.form.get('username', '').strip()
    password = request.form.get('password', '')
    user = User.query.filter_by(username=username).first()
    if not user or not user.check_password(password):
        flash('Tên đăng nhập hoặc mật khẩu không đúng.', 'danger')
        return redirect(url_for('login_page'))
    if not user.is_active:
        flash('Tài khoản của bạn đã bị vô hiệu hóa.', 'danger')
        return redirect(url_for('login_page'))
    session.permanent = True
    session['user_id'] = user.id
    session['username'] = user.username
    session['role'] = user.role
    flash(f'Xin chào, {user.username}! 👋', 'success')
    return redirect(url_for('index'))

@app.route('/logout')
@login_required
def logout():
    session.clear()
    flash('Bạn đã đăng xuất thành công.', 'info')
    return redirect(url_for('login_page'))

@app.route('/register', methods=['GET'])
def register_page():
    if 'user_id' in session:
        return redirect(url_for('index'))
    return render_template('register.html')

@app.route('/register', methods=['POST'])
def register():
    username = request.form.get('username', '').strip()
    password = request.form.get('password', '')
    confirm  = request.form.get('confirm', '')
    if not username or not password:
        flash('Vui lòng điền đầy đủ tên đăng nhập và mật khẩu.', 'danger')
        return redirect(url_for('register_page'))
    if len(username) < 3:
        flash('Tên đăng nhập tối thiểu 3 ký tự.', 'danger')
        return redirect(url_for('register_page'))
    if len(password) < 6:
        flash('Mật khẩu tối thiểu 6 ký tự.', 'danger')
        return redirect(url_for('register_page'))
    if password != confirm:
        flash('Mật khẩu xác nhận không khớp.', 'danger')
        return redirect(url_for('register_page'))
    if User.query.filter_by(username=username).first():
        flash('Tên đăng nhập đã tồn tại, vui lòng chọn tên khác.', 'danger')
        return redirect(url_for('register_page'))
    user = User(username=username, role='user')
    user.set_password(password)
    db.session.add(user)
    db.session.commit()
    flash('Tạo tài khoản thành công! Mời bạn đăng nhập.', 'success')
    return redirect(url_for('login_page'))

@app.route('/change-password', methods=['GET'])
@login_required
def change_password_page():
    return render_template('change_password.html')

@app.route('/change-password', methods=['POST'])
@login_required
def change_password():
    user        = current_user()
    old_pw      = request.form.get('old_password', '')
    new_pw      = request.form.get('new_password', '')
    confirm_pw  = request.form.get('confirm_password', '')
    if not user.check_password(old_pw):
        flash('Mật khẩu hiện tại không đúng.', 'danger')
        return redirect(url_for('change_password_page'))
    if len(new_pw) < 6:
        flash('Mật khẩu mới tối thiểu 6 ký tự.', 'danger')
        return redirect(url_for('change_password_page'))
    if new_pw != confirm_pw:
        flash('Mật khẩu mới xác nhận không khớp.', 'danger')
        return redirect(url_for('change_password_page'))
    user.set_password(new_pw)
    db.session.commit()
    flash('Đổi mật khẩu thành công!', 'success')
    return redirect(url_for('index'))

# ══════════════════════════════════════════════════════════════════════
# ADMIN: quản lý tài khoản
# ══════════════════════════════════════════════════════════════════════
@app.route('/admin/users')
@admin_required
def admin_users():
    users = User.query.order_by(User.created_at.desc()).all()
    return render_template('admin_users.html', users=users)

@app.route('/admin/users/create', methods=['POST'])
@admin_required
def admin_create_user():
    username = request.form.get('username', '').strip()
    password = request.form.get('password', '')
    role     = request.form.get('role', 'user')
    if not username or not password:
        flash('Điền đầy đủ thông tin.', 'danger')
        return redirect(url_for('admin_users'))
    if User.query.filter_by(username=username).first():
        flash(f'Tên đăng nhập "{username}" đã tồn tại.', 'danger')
        return redirect(url_for('admin_users'))
    u = User(username=username, role=role)
    u.set_password(password)
    db.session.add(u)
    db.session.commit()
    flash(f'Tạo tài khoản "{username}" thành công.', 'success')
    return redirect(url_for('admin_users'))

@app.route('/admin/users/<int:uid>/toggle', methods=['POST'])
@admin_required
def admin_toggle_user(uid):
    u = User.query.get_or_404(uid)
    if u.username == 'admin':
        flash('Không thể vô hiệu hóa tài khoản admin gốc.', 'danger')
        return redirect(url_for('admin_users'))
    u.is_active = not u.is_active
    db.session.commit()
    state = 'kích hoạt' if u.is_active else 'vô hiệu hóa'
    flash(f'Đã {state} tài khoản "{u.username}".', 'success')
    return redirect(url_for('admin_users'))

@app.route('/admin/users/<int:uid>/reset-password', methods=['POST'])
@admin_required
def admin_reset_password(uid):
    u = User.query.get_or_404(uid)
    new_pw = request.form.get('new_password', '')
    if len(new_pw) < 6:
        flash('Mật khẩu mới tối thiểu 6 ký tự.', 'danger')
        return redirect(url_for('admin_users'))
    u.set_password(new_pw)
    db.session.commit()
    flash(f'Đã reset mật khẩu cho "{u.username}".', 'success')
    return redirect(url_for('admin_users'))

# ══════════════════════════════════════════════════════════════════════
# MAIN PAGES  (yêu cầu đăng nhập)
# ══════════════════════════════════════════════════════════════════════
@app.route('/')
@login_required
def index():
    return render_template('index.html')

@app.route('/webcam')
@login_required
def webcam_page():
    return render_template('webcam.html')

@app.route('/history')
@login_required
def history_page():
    return render_template('history.html')

@app.route('/diseases')
@login_required
def diseases_page():
    return render_template('diseases.html')

# ══════════════════════════════════════════════════════════════════════
# PREDICT ROUTES
# ══════════════════════════════════════════════════════════════════════
def _build_top3(raw_preds):
    pairs = [(RAW_CLASSES[i], float(raw_preds[i] * 100)) for i in range(len(RAW_CLASSES))]
    return [{"class": n, "confidence": f"{c:.2f}%"} for n, c in sorted(pairs, key=lambda x: x[1], reverse=True)[:3]]

@app.route('/predict', methods=['POST'])
@login_required
def predict():
    if model is None:
        return jsonify({'status': 'ERROR', 'message': 'Model chưa được nạp.'}), 500
    try:
        if 'image' not in request.files:
            return jsonify({'status': 'ERROR', 'message': 'Không có file ảnh trong request.'}), 400
        file = request.files['image']
        if not file.filename:
            return jsonify({'status': 'ERROR', 'message': 'Tên file trống.'}), 400

        filename = f"{uuid.uuid4().hex[:8]}_{secure_filename(file.filename)}"
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)

        result = predict_disease(model, filepath, RAW_CLASSES, confidence_threshold=60.0)
        if result['status'] == 'SUCCESS':
            top3 = _build_top3(result['raw_predictions'])
            save_history_record(filename, result['disease_name'], result['confidence'],
                                top3, source='Upload', user_id=session.get('user_id'))
            return jsonify({'status': 'SUCCESS', 'disease_name': result['disease_name'],
                            'confidence': result['confidence'], 'treatment': result['treatment'], 'top3': top3})
        return jsonify({'status': 'REJECTED', 'message': result['message']})
    except Exception as e:
        return jsonify({'status': 'ERROR', 'message': str(e)}), 500

@app.route('/predict_webcam', methods=['POST'])
@login_required
def predict_webcam():
    if model is None:
        return jsonify({'status': 'ERROR', 'message': 'Model chưa được nạp.'}), 500
    try:
        data = request.get_json()
        if not data or 'image' not in data:
            return jsonify({'status': 'ERROR', 'message': 'Dữ liệu base64 không hợp lệ.'}), 400
        img_bytes = base64.b64decode(data['image'].split(',')[1])
        image = Image.open(io.BytesIO(img_bytes))
        result = predict_disease(model, image, RAW_CLASSES, confidence_threshold=60.0)
        if result['status'] == 'SUCCESS':
            top3 = _build_top3(result['raw_predictions'])
            wcname = f"webcam_{uuid.uuid4().hex[:8]}.jpg"
            image.convert('RGB').save(os.path.join(app.config['UPLOAD_FOLDER'], wcname), 'JPEG')
            save_history_record(wcname, result['disease_name'], result['confidence'],
                                top3, source='Webcam', user_id=session.get('user_id'))
            return jsonify({'status': 'SUCCESS', 'disease_name': result['disease_name'],
                            'confidence': result['confidence'], 'treatment': result['treatment'], 'top3': top3})
        return jsonify({'status': 'REJECTED', 'message': result['message']})
    except Exception as e:
        return jsonify({'status': 'ERROR', 'message': str(e)}), 500

# ══════════════════════════════════════════════════════════════════════
# HISTORY API
# ══════════════════════════════════════════════════════════════════════
def _apply_filters(query):
    uid = session.get('user_id')
    role = session.get('role')
    # User thường chỉ thấy lịch sử của mình; admin thấy tất cả
    if role != 'admin':
        query = query.filter(History.user_id == uid)
    disease   = request.args.get('disease')
    date_from = request.args.get('from')
    date_to   = request.args.get('to')
    if disease:
        query = query.filter(History.disease_name == disease)
    if date_from:
        try:
            query = query.filter(History.timestamp >= datetime.strptime(date_from, '%Y-%m-%d'))
        except ValueError: pass
    if date_to:
        try:
            dt = datetime.strptime(date_to, '%Y-%m-%d').replace(hour=23, minute=59, second=59)
            query = query.filter(History.timestamp <= dt)
        except ValueError: pass
    return query

@app.route('/api/history')
@login_required
def api_history():
    records = _apply_filters(History.query.order_by(History.timestamp.desc())).all()
    return jsonify({'records': [r.to_dict() for r in records]})

@app.route('/api/history/clear', methods=['POST'])
@login_required
def api_history_clear():
    uid = session.get('user_id')
    if session.get('role') == 'admin':
        History.query.delete()
    else:
        History.query.filter_by(user_id=uid).delete()
    db.session.commit()
    return jsonify({'status': 'SUCCESS'})

@app.route('/export-csv')
@login_required
def export_csv():
    records = _apply_filters(History.query.order_by(History.timestamp.desc())).all()
    buf = StringIO()
    w = csv.writer(buf)
    w.writerow(['STT', 'Người dùng', 'Tên bệnh', 'Độ tin cậy', 'Top 2', 'Thời gian', 'Nguồn'])
    for i, r in enumerate(records, 1):
        w.writerow([i, r.user.username if r.user else '—', r.disease_name,
                    f"{r.confidence:.2f}%", r.top2_name or '',
                    r.timestamp.strftime('%H:%M:%S %d/%m/%Y'), r.source])
    return Response('\ufeff' + buf.getvalue(), mimetype='text/csv',
                    headers={'Content-Disposition': 'attachment; filename=lich_su_nhan_dien.csv'})

if __name__ == '__main__':
    app.run(debug=True, port=5000)
