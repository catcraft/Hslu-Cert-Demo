from sqlalchemy import create_engine, Column, String, DateTime, Text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from datetime import datetime
import os
import configparser

Base = declarative_base()

class Certificate(Base):
    __tablename__ = 'certificates'
    
    cert_id = Column(String(32), primary_key=True)
    access_token = Column(String(64), nullable=False, unique=True)
    status = Column(String(20), nullable=False)
    abschlussdatum = Column(String(10), nullable=False)
    password_hash = Column(Text, nullable=False)
    name = Column(String(255), nullable=False)
    abschluss = Column(String(255), nullable=False)
    type = Column(String(10), nullable=False)
    bereich = Column(String(100), nullable=False)
    geburtsdatum = Column(String(10), nullable=False)
    von = Column(String(255), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class Admin(Base):
    __tablename__ = 'admins'
    
    username = Column(String(50), primary_key=True)
    password_hash = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class DatabaseController:
    def __init__(self, database_url):
        self.engine = create_engine(database_url, echo=False)
        self.SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=self.engine)
        
    def create_tables(self):
        """Create all tables"""
        Base.metadata.create_all(bind=self.engine)
    
    def get_session(self):
        """Get a database session"""
        return self.SessionLocal()
    
    # Certificate operations
    def get_certificate(self, cert_id):
        """Get a certificate by ID"""
        session = self.get_session()
        try:
            cert = session.query(Certificate).filter(Certificate.cert_id == cert_id).first()
            return self._cert_to_dict(cert) if cert else None
        finally:
            session.close()
    
    def get_certificate_by_token(self, cert_id, access_token):
        """Get a certificate by ID and access token"""
        session = self.get_session()
        try:
            cert = session.query(Certificate).filter(
                Certificate.cert_id == cert_id,
                Certificate.access_token == access_token
            ).first()
            return self._cert_to_dict(cert) if cert else None
        finally:
            session.close()
    
    def get_all_certificates(self):
        """Get all certificates"""
        session = self.get_session()
        try:
            certs = session.query(Certificate).all()
            return {cert.cert_id: self._cert_to_dict(cert) for cert in certs}
        finally:
            session.close()
    
    def create_certificate(self, cert_id, cert_data):
        """Create a new certificate"""
        session = self.get_session()
        try:
            cert = Certificate(
                cert_id=cert_id,
                access_token=cert_data['Acsesstoken'],
                status=cert_data['Status'],
                abschlussdatum=cert_data['Abschlussdatum'],
                password_hash=cert_data['Passwort'],
                name=cert_data['Name'],
                abschluss=cert_data['Abschluss'],
                type=cert_data['Type'],
                bereich=cert_data['Bereich'],
                geburtsdatum=cert_data['Geburtsdatum'],
                von=cert_data['Von']
            )
            session.add(cert)
            session.commit()
            return True
        except Exception as e:
            session.rollback()
            print(f"Error creating certificate: {e}")
            return False
        finally:
            session.close()
    
    def update_certificate(self, cert_id, cert_data):
        """Update an existing certificate"""
        session = self.get_session()
        try:
            cert = session.query(Certificate).filter(Certificate.cert_id == cert_id).first()
            if cert:
                cert.access_token = cert_data['Acsesstoken']
                cert.status = cert_data['Status']
                cert.abschlussdatum = cert_data['Abschlussdatum']
                cert.password_hash = cert_data['Passwort']
                cert.name = cert_data['Name']
                cert.abschluss = cert_data['Abschluss']
                cert.type = cert_data['Type']
                cert.bereich = cert_data['Bereich']
                cert.geburtsdatum = cert_data['Geburtsdatum']
                cert.von = cert_data['Von']
                cert.updated_at = datetime.utcnow()
                session.commit()
                return True
            return False
        except Exception as e:
            session.rollback()
            print(f"Error updating certificate: {e}")
            return False
        finally:
            session.close()
    
    def delete_certificate(self, cert_id):
        """Delete a certificate"""
        session = self.get_session()
        try:
            cert = session.query(Certificate).filter(Certificate.cert_id == cert_id).first()
            if cert:
                session.delete(cert)
                session.commit()
                return True
            return False
        except Exception as e:
            session.rollback()
            print(f"Error deleting certificate: {e}")
            return False
        finally:
            session.close()
    
    # Admin operations
    def get_admin(self, username):
        """Get an admin by username"""
        session = self.get_session()
        try:
            admin = session.query(Admin).filter(Admin.username == username).first()
            return {'username': admin.username, 'password': admin.password_hash} if admin else None
        finally:
            session.close()
    
    def get_all_admins(self):
        """Get all admins"""
        session = self.get_session()
        try:
            admins = session.query(Admin).all()
            return {admin.username: {'username': admin.username, 'password': admin.password_hash} for admin in admins}
        finally:
            session.close()
    
    def create_admin(self, username, password_hash):
        """Create a new admin"""
        session = self.get_session()
        try:
            admin = Admin(username=username, password_hash=password_hash)
            session.add(admin)
            session.commit()
            return True
        except Exception as e:
            session.rollback()
            print(f"Error creating admin: {e}")
            return False
        finally:
            session.close()
    
    def update_admin(self, username, password_hash):
        """Update an admin's password"""
        session = self.get_session()
        try:
            admin = session.query(Admin).filter(Admin.username == username).first()
            if admin:
                admin.password_hash = password_hash
                admin.updated_at = datetime.utcnow()
                session.commit()
                return True
            return False
        except Exception as e:
            session.rollback()
            print(f"Error updating admin: {e}")
            return False
        finally:
            session.close()
    
    def _cert_to_dict(self, cert):
        """Convert Certificate model to dictionary format"""
        if not cert:
            return None
        return {
            'Acsesstoken': cert.access_token,
            'Status': cert.status,
            'Abschlussdatum': cert.abschlussdatum,
            'Passwort': cert.password_hash,
            'Name': cert.name,
            'Abschluss': cert.abschluss,
            'Type': cert.type,
            'Bereich': cert.bereich,
            'Geburtsdatum': cert.geburtsdatum,
            'Von': cert.von
        }

def get_database_url():
    """Get database URL from configuration file"""
    config = configparser.ConfigParser()
    config_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'config.ini')
    
    if not os.path.exists(config_path):
        raise FileNotFoundError(f"Configuration file not found: {config_path}")
    
    config.read(config_path)
    
    if os.getenv('DOCKER_CONTAINER') == 'true':
        # Docker environment
        section = 'database_docker'
    else:
        # Local development
        section = 'database'
    
    db_host = config.get(section, 'host')
    db_port = config.get(section, 'port')
    db_name = config.get(section, 'name')
    db_user = config.get(section, 'user')
    db_password = config.get(section, 'password')
    
    return f"mysql+pymysql://{db_user}:{db_password}@{db_host}:{db_port}/{db_name}"
