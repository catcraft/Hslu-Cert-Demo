from flask import Flask, render_template, request, redirect, url_for, session, jsonify, send_file
import json
import hashlib
import secrets
import string
from datetime import datetime
import qrcode
from io import BytesIO
import os
import configparser
from flask_wtf.csrf import CSRFProtect
from modules.dbcontroll import DatabaseController, get_database_url
from modules.auth import AuthService, require_admin
from modules.cert_service import CertificateService

app = Flask(__name__, static_folder='static', static_url_path='/static')

# Load configuration
config = configparser.ConfigParser()
config_path = os.path.join(os.path.dirname(__file__), 'config.ini')
if not os.path.exists(config_path):
    raise FileNotFoundError(f"Configuration file not found: {config_path}")
config.read(config_path)

# Set app secret key from config
app.secret_key = config.get('app', 'secret_key')

# Configure secure session settings
app.config.update(
    SESSION_COOKIE_SECURE=True,
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE='Lax',
    PERMANENT_SESSION_LIFETIME=config.getint('app', 'session_timeout', fallback=3600)
)

# Ensure static directory exists
os.makedirs('static', exist_ok=True)

# Initialize database
db = DatabaseController(get_database_url())
db.create_tables()

# Initialize services
auth_service = AuthService(config)
cert_service = CertificateService(db, auth_service, config)

# Initialize Flask-WTF CSRF protection
csrf = CSRFProtect(app)

# Create decorators with services
admin_required = require_admin(auth_service)

def is_running_in_docker():
    """Check if the application is running inside a Docker container"""
    return os.path.exists('/.dockerenv') or os.environ.get('DOCKER_CONTAINER') == 'true'

# Set website URL based on environment and config
if is_running_in_docker():
    WEBSITE_URL = os.getenv('WEBSITE_URL', config.get('app', 'website_url_docker'))
else:
    WEBSITE_URL = os.getenv('WEBSITE_URL', config.get('app', 'website_url_local'))

# Make WEBSITE_URL available to all templates
@app.context_processor
def inject_website_url():
    return {
        'website_url': WEBSITE_URL,
        'current_date': datetime.now().strftime('%d.%m.%Y')
    }

def get_german_status(status_code):
    return cert_service.get_german_status(status_code)

def get_departments():
    """Return list of available departments"""
    return cert_service.get_departments()

@app.template_filter('cert_url')
def cert_url_filter(cert_data):
    """Template filter to generate certificate URLs"""
    if isinstance(cert_data, tuple) and len(cert_data) == 2:
        cert_id, access_token = cert_data
        return cert_service.get_certificate_url(cert_id, access_token)
    return ''

@app.template_filter('german_status')
def german_status_filter(status):
    """Template filter to convert status to German"""
    return get_german_status(status)

@app.errorhandler(404)
def page_not_found(e):
    return render_template('404.html'), 404

def load_certs():
    return cert_service.get_all_certificates()

def load_admins():
    return db.get_all_admins()

def generate_id():
    length = config.getint('security', 'cert_id_length')
    return ''.join(secrets.choice(string.ascii_letters + string.digits) for _ in range(length))

def generate_access_token():
    length = config.getint('security', 'access_token_length')
    return ''.join(secrets.choice(string.ascii_letters + string.digits) for _ in range(length))

def generate_password():
    length = config.getint('security', 'password_length')
    return ''.join(secrets.choice(string.ascii_letters + string.digits) for _ in range(length))

def get_cert_url(cert_id, access_token):
    """Generate the full URL for a certificate"""
    return cert_service.get_certificate_url(cert_id, access_token)

# Misc routes
@app.route('/credits')
def credits():
    return render_template('credits.html')

# Certificate routes
@app.route('/cert/<cert_id>/<access_token>')
def view_cert(cert_id, access_token):
    cert = cert_service.get_certificate_by_token(cert_id, access_token)
    
    if not cert:
        return "Certificate not found", 404
    
    return render_template('cert.html', cert=cert, cert_id=cert_id, show_details=False)

@app.route('/cert/<cert_id>/<access_token>/details', methods=['POST'])
def cert_details(cert_id, access_token):
    cert = cert_service.get_certificate_by_token(cert_id, access_token)
    
    if not cert:
        return "Certificate not found", 404
    
    password = request.form.get('password')
    
    if cert_service.verify_certificate_password(cert, password):
        return render_template('cert.html', cert=cert, cert_id=cert_id, show_details=True)
    else:
        return render_template('cert.html', cert=cert, cert_id=cert_id, show_details=False, error="Incorrect password")

# Admin routes
@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        admin = db.get_admin(username)
        if admin and auth_service.verify_password(password, admin['password']):
            auth_service.login_admin(username)
            return redirect(url_for('admin_certs'))
        else:
            return render_template('admin_login.html', error="Invalid credentials")
    
    return render_template('admin_login.html')

@app.route('/admin/certs')
@admin_required
def admin_certs():
    certs = cert_service.get_all_certificates()
    return render_template('admin.html', certs=certs)

@app.route('/admin/cert/<cert_id>', methods=['GET', 'POST'])
@admin_required
def admin_cert_view(cert_id):
    cert = cert_service.get_certificate(cert_id)
    if not cert:
        return "Certificate not found", 404
    
    if request.method == 'POST':
        # Handle certificate update
        success, message = cert_service.update_certificate(cert_id, request.form)
        if success:
            return redirect(url_for('admin_cert_view', cert_id=cert_id))
        else:
            return render_template('admin_cert.html', cert=cert, cert_id=cert_id, 
                                 error=message, departments=cert_service.get_departments())
    
    return render_template('admin_cert.html', cert=cert, cert_id=cert_id, 
                         departments=cert_service.get_departments())

@app.route('/admin/cert/<cert_id>/qr')
@admin_required
def admin_cert_qr(cert_id):
    cert = cert_service.get_certificate(cert_id)
    if not cert:
        return "Certificate not found", 404
    
    img_io = cert_service.generate_qr_code(cert_id, cert['Acsesstoken'])
    return send_file(img_io, mimetype='image/png')

@app.route('/admin/cert/<cert_id>/delete', methods=['POST'])
@admin_required
def admin_cert_delete(cert_id):
    cert_service.delete_certificate(cert_id)
    return redirect(url_for('admin_certs'))

@app.route('/admin/cert/new', methods=['GET', 'POST'])
@admin_required
def admin_cert_new():
    if request.method == 'POST':
        result = cert_service.create_certificate(request.form)
        return render_template('admin_cert_created.html', 
                             cert_id=result['cert_id'], 
                             password=result['password'], 
                             access_token=result['access_token'])
    
    departments = cert_service.get_departments()
    return render_template('admin_cert_new.html', departments=departments)

@app.route('/admin/cert/<cert_id>/preview')
@admin_required
def admin_cert_preview(cert_id):
    cert = cert_service.get_certificate(cert_id)
    if not cert:
        return "Certificate not found", 404
    
    # Redirect to the public certificate view
    return redirect(url_for('view_cert', cert_id=cert_id, access_token=cert['Acsesstoken']))

@app.route('/admin/logout')
@admin_required
def admin_logout():
    auth_service.logout_admin()
    return redirect(url_for('admin_login'))

# Initialize default admin if none exists
def init_default_admin():
    """Initialize default admin if database is empty"""
    admins = db.get_all_admins()
    if not admins:
        default_username = config.get('admin', 'default_username')
        default_password = config.get('admin', 'default_password')
        db.create_admin(default_username, auth_service.hash_password(default_password))

if __name__ == '__main__':
    # Initialize default admin
    init_default_admin()
    
    # Try to migrate from JSON files if database is empty
    success, message = cert_service.migrate_from_json()
    if success:
        print(f"Migration: {message}")
    
    # Ensure required directories exist
    os.makedirs('static', exist_ok=True)
    
    debug_mode = config.getboolean('app', 'debug')
    host = config.get('app', 'host', fallback='0.0.0.0')
    port = config.getint('app', 'port', fallback=5000)
    app.run(host=host, port=port, debug=debug_mode)