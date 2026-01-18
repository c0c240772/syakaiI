import os
from flask import Flask, render_template, request, jsonify, redirect, url_for
from flask_sqlalchemy import SQLAlchemy
from flask_babel import Babel, gettext
import requests
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, 'app.db')

def create_app():
    app = Flask(__name__)
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + DB_PATH
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    app.config['BABEL_DEFAULT_LOCALE'] = 'ja'
    app.config['BABEL_TRANSLATION_DIRECTORIES'] = os.path.join(BASE_DIR, 'translations')

    db.init_app(app)
    
    # Initialize Babel with locale selector
    babel_instance = Babel(app, locale_selector=get_locale)

    with app.app_context():
        db.create_all()

    return app

db = SQLAlchemy()
babel = Babel()

def get_locale():
    # check query param, cookie, or default
    return request.args.get('lang') or request.cookies.get('lang') or 'ja'

class Report(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200))
    description = db.Column(db.Text)
    category = db.Column(db.String(50))
    lat = db.Column(db.Float)
    lng = db.Column(db.Float)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Notification(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    message = db.Column(db.String(300))
    read = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

app = create_app()

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/report', methods=['GET', 'POST'])
def report():
    if request.method == 'POST':
        data = request.form or request.json or {}
        r = Report(
            title=data.get('title'),
            description=data.get('description'),
            category=data.get('category'),
            lat=float(data.get('lat') or 0),
            lng=float(data.get('lng') or 0)
        )
        db.session.add(r)
        db.session.commit()
        # create a notification
        n = Notification(message=f"New report: {r.title}")
        db.session.add(n)
        db.session.commit()
        return redirect(url_for('index'))
    return render_template('report.html')

@app.route('/history')
def history():
    reports = Report.query.order_by(Report.created_at.desc()).limit(100).all()
    return render_template('history.html', reports=reports)

@app.route('/api/reports')
def api_reports():
    # supports search and filters: q, category
    q = request.args.get('q', '').strip()
    category = request.args.get('category')
    query = Report.query
    if q:
        query = query.filter((Report.title.contains(q)) | (Report.description.contains(q)))
    if category:
        query = query.filter_by(category=category)
    reports = query.order_by(Report.created_at.desc()).limit(100).all()
    out = []
    for r in reports:
        out.append({
            'id': r.id,
            'title': r.title,
            'description': r.description,
            'category': r.category,
            'lat': r.lat,
            'lng': r.lng,
            'created_at': r.created_at.isoformat()
        })
    return jsonify(out)

@app.route('/api/notifications')
def api_notifications():
    unread = Notification.query.filter_by(read=False).order_by(Notification.created_at.desc()).all()
    out = [{'id': n.id, 'message': n.message, 'created_at': n.created_at.isoformat()} for n in unread]
    return jsonify(out)

@app.route('/api/translate', methods=['POST'])
def api_translate():
    data = request.json or {}
    text = data.get('text', '')
    target = data.get('target', 'en')
    if not text:
        return jsonify({'error': 'no text'}), 400
    # use LibreTranslate public instance by default; allow override
    endpoint = os.environ.get('LIBRETRANSLATE_ENDPOINT', 'https://libretranslate.com/translate')
    try:
        res = requests.post(endpoint, json={
            'q': text,
            'source': 'auto',
            'target': target,
            'format': 'text'
        }, timeout=10)
        if res.status_code == 200:
            j = res.json()
            return jsonify({'translated': j.get('translatedText')})
        return jsonify({'error': 'translate_failed', 'detail': res.text}), 502
    except Exception as e:
        return jsonify({'error': 'exception', 'detail': str(e)}), 502

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
