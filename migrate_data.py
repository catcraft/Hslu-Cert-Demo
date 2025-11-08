import json
import os
import configparser
from modules.dbcontroll import DatabaseController, get_database_url

def migrate_json_to_database():
    """Migrate existing JSON data to MySQL database"""
    
    # Load configuration
    config = configparser.ConfigParser()
    config_path = os.path.join(os.path.dirname(__file__), 'config.ini')
    if not os.path.exists(config_path):
        raise FileNotFoundError(f"Configuration file not found: {config_path}")
    config.read(config_path)
    
    # File paths
    BASE_PATH = os.path.dirname(__file__)
    CERTS_FILE = os.path.join(BASE_PATH, 'data', 'certs.json')
    ADMINS_FILE = os.path.join(BASE_PATH, 'data', 'admins.json')
    
    # Initialize database
    db = DatabaseController(get_database_url())
    db.create_tables()
    
    # Migrate certificates
    if os.path.exists(CERTS_FILE):
        try:
            with open(CERTS_FILE, 'r', encoding='utf-8') as f:
                certs = json.load(f)
            
            print(f"Migrating {len(certs)} certificates...")
            
            for cert_id, cert_data in certs.items():
                success = db.create_certificate(cert_id, cert_data)
                if success:
                    print(f"Migrated certificate: {cert_id}")
                else:
                    print(f"Failed to migrate certificate: {cert_id}")
                    
        except Exception as e:
            print(f"Error migrating certificates: {e}")
    
    # Migrate admins
    if os.path.exists(ADMINS_FILE):
        try:
            with open(ADMINS_FILE, 'r', encoding='utf-8') as f:
                admins = json.load(f)
            
            print(f"Migrating {len(admins)} admins...")
            
            for username, admin_data in admins.items():
                success = db.create_admin(username, admin_data['password'])
                if success:
                    print(f"Migrated admin: {username}")
                else:
                    print(f"Failed to migrate admin: {username}")
                    
        except Exception as e:
            print(f"Error migrating admins: {e}")
    
    print("Migration completed!")

if __name__ == '__main__':
    migrate_json_to_database()
