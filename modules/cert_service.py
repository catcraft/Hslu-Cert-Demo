"""
Certificate service module for handling certificate business logic.
"""
import qrcode
from io import BytesIO
from datetime import datetime
from modules.auth import generate_secure_id, generate_secure_token, generate_secure_password
import json
import os


class CertificateService:
    def __init__(self, db_controller, auth_service, config):
        self.db = db_controller
        self.auth = auth_service
        self.config = config
        self.website_url = self._get_website_url()
    
    def _get_website_url(self):
        """Get the appropriate website URL based on environment"""
        if self._is_running_in_docker():
            return os.getenv('WEBSITE_URL', self.config.get('app', 'website_url_docker'))
        else:
            return os.getenv('WEBSITE_URL', self.config.get('app', 'website_url_local'))
    
    def _is_running_in_docker(self):
        """Check if the application is running inside a Docker container"""
        return os.path.exists('/.dockerenv') or os.environ.get('DOCKER_CONTAINER') == 'true'
    
    def get_departments(self):
        """Return list of available departments"""
        return [
            'Technik & Architektur',
            'Wirtschaft',
            'Informatik',
            'Soziale Arbeit',
            'Design Film Kunst',
            'Musik'
        ]
    
    def get_german_status(self, status_code):
        """Convert status code to German"""
        status_dict = {
            'valid': 'Gültig',
            'expired': 'Abgelaufen',
            'revoked': 'Widerrufen',
            'In Progress': 'In Bearbeitung',
            'hold': 'In Wartestellung'
        }
        return status_dict.get(status_code, status_code)
    
    def create_certificate(self, form_data):
        """Create a new certificate with generated credentials"""
        cert_id = generate_secure_id(self.config.getint('security', 'cert_id_length'))
        access_token = generate_secure_token(self.config.getint('security', 'access_token_length'))
        password = generate_secure_password(self.config.getint('security', 'password_length'))
        
        cert_data = {
            'Acsesstoken': access_token,
            'Status': self._sanitize_status(form_data.get('status', '')),
            'Abschlussdatum': self._sanitize_date(form_data.get('abschlussdatum', '')),
            'Passwort': self.auth.hash_password(password),
            'Name': self._sanitize_text(form_data.get('name', ''), max_length=255),
            'Abschluss': self._sanitize_text(form_data.get('abschluss', ''), max_length=255),
            'Type': self._sanitize_type(form_data.get('type', '')),
            'Bereich': self._sanitize_department(form_data.get('bereich', '')),
            'Geburtsdatum': self._sanitize_date(form_data.get('geburtsdatum', '')),
            'Von': self._sanitize_text(form_data.get('von', ''), max_length=255)
        }
        
        self.db.create_certificate(cert_id, cert_data)
        
        return {
            'cert_id': cert_id,
            'access_token': access_token,
            'password': password
        }
    
    def get_certificate_by_token(self, cert_id, access_token):
        """Get certificate by ID and access token"""
        return self.db.get_certificate_by_token(cert_id, access_token)
    
    def update_certificate(self, cert_id, form_data):
        """Update an existing certificate"""
        try:
            # Get existing certificate to preserve certain fields
            existing_cert = self.db.get_certificate(cert_id)
            if not existing_cert:
                return False, "Certificate not found"
            
            # Update only the fields that should be editable
            updated_data = {
                'Status': self._sanitize_status(form_data.get('status', existing_cert.get('Status', ''))),
                'Abschlussdatum': self._sanitize_date(form_data.get('abschlussdatum', existing_cert.get('Abschlussdatum', ''))),
                'Name': self._sanitize_text(form_data.get('name', existing_cert.get('Name', '')), max_length=255),
                'Abschluss': self._sanitize_text(form_data.get('abschluss', existing_cert.get('Abschluss', '')), max_length=255),
                'Type': self._sanitize_type(form_data.get('type', existing_cert.get('Type', ''))),
                'Bereich': self._sanitize_department(form_data.get('bereich', existing_cert.get('Bereich', ''))),
                'Geburtsdatum': self._sanitize_date(form_data.get('geburtsdatum', existing_cert.get('Geburtsdatum', ''))),
                'Von': self._sanitize_text(form_data.get('von', existing_cert.get('Von', '')), max_length=255)
            }
            
            # Preserve fields that shouldn't be changed
            updated_data['Acsesstoken'] = existing_cert.get('Acsesstoken')
            updated_data['Passwort'] = existing_cert.get('Passwort')
            
            # Update the certificate
            success = self.db.update_certificate(cert_id, updated_data)
            if success:
                return True, "Certificate updated successfully"
            else:
                return False, "Failed to update certificate"
                
        except Exception as e:
            return False, f"Error updating certificate: {str(e)}"
    
    def get_certificate(self, cert_id):
        """Get certificate by ID"""
        return self.db.get_certificate(cert_id)
    
    def get_all_certificates(self):
        """Get all certificates"""
        return self.db.get_all_certificates()
    
    def delete_certificate(self, cert_id):
        """Delete a certificate"""
        return self.db.delete_certificate(cert_id)
    
    def verify_certificate_password(self, cert, password):
        """Verify certificate password"""
        return self.auth.verify_password(password, cert['Passwort'])
    
    def get_certificate_url(self, cert_id, access_token):
        """Generate the full URL for a certificate"""
        return f"{self.website_url}cert/{cert_id}/{access_token}"
    
    def generate_qr_code(self, cert_id, access_token):
        """Generate QR code for certificate URL"""
        cert_url = self.get_certificate_url(cert_id, access_token)
        
        qr = qrcode.QRCode(
            version=1,
            error_correction=qrcode.constants.ERROR_CORRECT_L,
            box_size=10,
            border=5,
        )
        qr.add_data(cert_url)
        qr.make(fit=True)
        
        img = qr.make_image(fill_color="black", back_color="white")
        img_io = BytesIO()
        img.save(img_io, 'PNG')
        img_io.seek(0)
        
        return img_io
    
    def migrate_from_json(self):
        """Migrate data from JSON files if database is empty"""
        # Check if database is empty
        existing_certs = self.db.get_all_certificates()
        if existing_certs:
            return False, "Database already contains certificates"
        
        # Check for JSON files
        data_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'data')
        certs_json = os.path.join(data_dir, 'certs.json')
        admins_json = os.path.join(data_dir, 'admins.json')
        
        migrated_count = 0
        
        # Migrate certificates if possible
        if os.path.exists(certs_json):
            try:
                with open(certs_json, 'r', encoding='utf-8') as f:
                    certs_data = json.load(f)
                
                for cert_id, cert_data in certs_data.items():
                    # Ensure all required fields exist
                    if self._validate_cert_data(cert_data):
                        self.db.create_certificate(cert_id, cert_data)
                        migrated_count += 1
                
            except (json.JSONDecodeError, FileNotFoundError, KeyError) as e:
                return False, f"Error migrating certificates: {str(e)}"
        
        # Migrate admins if possible
        if os.path.exists(admins_json):
            try:
                with open(admins_json, 'r', encoding='utf-8') as f:
                    admins_data = json.load(f)
                
                for username, admin_data in admins_data.items():
                    if 'password' in admin_data:
                        self.db.create_admin(username, admin_data['password'])
                
            except (json.JSONDecodeError, FileNotFoundError, KeyError) as e:
                return False, f"Error migrating admins: {str(e)}"
        
        return True, f"Successfully migrated {migrated_count} certificates"
    
    def _validate_cert_data(self, cert_data):
        """Validate certificate data structure"""
        required_fields = [
            'Acsesstoken', 'Status', 'Abschlussdatum', 'Passwort',
            'Name', 'Abschluss', 'Type', 'Bereich', 'Geburtsdatum', 'Von'
        ]
        return all(field in cert_data for field in required_fields)
    
    def _sanitize_text(self, text, max_length=None):
        """Sanitize text input"""
        if not isinstance(text, str):
            return ""
        text = text.strip()
        if max_length:
            text = text[:max_length]
        return text
    
    def _sanitize_status(self, status):
        """Sanitize status input"""
        valid_statuses = ['valid', 'expired', 'revoked', 'In Progress', 'hold']
        return status if status in valid_statuses else 'In Progress'
    
    def _sanitize_type(self, cert_type):
        """Sanitize certificate type"""
        valid_types = ['MAS', 'CAS', 'DAS']
        return cert_type if cert_type in valid_types else 'Certificate'
    
    def _sanitize_department(self, department):
        """Sanitize department input"""
        valid_departments = self.get_departments()
        return department if department in valid_departments else valid_departments[0]
    
    def _sanitize_date(self, date_string):
        """Sanitize date input"""
        try:
            # Try to parse the date to validate format
            datetime.strptime(date_string, '%Y-%m-%d')
            return date_string
        except (ValueError, TypeError):
            return datetime.now().strftime('%Y-%m-%d')
