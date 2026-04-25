import json
import os
import sys
from sqlalchemy import create_engine, Column, Integer, String, Date, Boolean, ForeignKey, Float
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship

Base = declarative_base()

# Database connection string - update with your PostgreSQL details
if getattr(sys, 'frozen', False):
    if hasattr(sys, '_MEIPASS'):
        base_dir = sys._MEIPASS
        config_path = os.path.join(base_dir, 'config.json')
        if not os.path.exists(config_path):
            base_dir = os.path.dirname(sys.executable)
            config_path = os.path.join(base_dir, 'config.json')
    else:
        base_dir = os.path.dirname(sys.executable)
        config_path = os.path.join(base_dir, 'config.json')
else:
    base_dir = os.path.dirname(os.path.abspath(__file__))
    config_path = os.path.join(base_dir, 'config.json')

if not os.path.exists(config_path):
    raise FileNotFoundError(
        f"Configuration file not found: {config_path}. "
        "Place config.json next to the executable or rebuild with the config bundled."
    )

with open(config_path, 'r') as f:
    config = json.load(f)

DATABASE_URL = f"postgresql://{config['user']}:{config['password']}@{config['host']}:{config['port']}/{config['db_name']}"

# Add connect_timeout to fail fast if DB is unreachable or locked
engine = create_engine(DATABASE_URL, connect_args={'connect_timeout': 10})

class Permit(Base):
    __tablename__ = 'permits'

    id = Column(Integer, primary_key=True)
    applicant_name = Column(String(100))
    exploitant_name = Column(String(100))
    dispatch_number = Column(String(100))
    n_tel = Column(String(20))
    submission_date = Column(Date)
    is_institution = Column(Boolean, default=False)
    circonscription = Column(String(100))
    commune = Column(String(100))
    subject_type = Column(String(200))
    status = Column(String(50), default="Pending")

    # Decision details
    decision_number = Column(String(50))
    decision_date = Column(Date)
    amount = Column(Float, default=0.0)
    
    # Payment details
    payment_date = Column(Date)
    receipt_number = Column(String(50))
    
    # Execution details
    execution_start_date = Column(Date)
    execution_end_date = Column(Date)

    # Investigation details
    investigation_outcome = Column(String(50)) # Positive, Negative
    investigation_reason = Column(String(200))
    
    # Enumeration details
    enumeration_date = Column(Date)
    enumeration_number = Column(String(50))
    volume_bo = Column(Float, default=0.0) # Bois d'oeuvre
    volume_bi = Column(Float, default=0.0) # Bois industrie
    volume_bc = Column(Float, default=0.0) # Bois chauffage
    constat = Column(String(1000))
    present_agents = Column(String(500))
    address = Column(String(200))
    intervention_duration = Column(String(100))
    operation_type = Column(String(50))

    approvals = relationship("PermitApproval", back_populates="permit", cascade="all, delete-orphan")
    subjects = relationship("EnumerationSubject", back_populates="permit", cascade="all, delete-orphan")
    payments = relationship("Payment", back_populates="permit", cascade="all, delete-orphan")
    execution_permits = relationship("ExecutionPermit", back_populates="permit", cascade="all, delete-orphan")
    fiches_navettes = relationship("FicheNavette", back_populates="permit", cascade="all, delete-orphan")

class PermitApproval(Base):
    __tablename__ = 'permit_approvals'
    id = Column(Integer, primary_key=True)
    permit_id = Column(Integer, ForeignKey('permits.id'))
    service_name = Column(String(100))
    status = Column(String(50), default="Pending")
    direct_approval = Column(Boolean, default=False)
    note = Column(String(200))
    permit = relationship("Permit", back_populates="approvals")
    correspondences = relationship("PermitApprovalCorrespondence", back_populates="approval", cascade="all, delete-orphan")

class PermitApprovalCorrespondence(Base):
    __tablename__ = 'permit_approval_correspondences'
    id = Column(Integer, primary_key=True)
    approval_id = Column(Integer, ForeignKey('permit_approvals.id'))
    number = Column(String(50))
    date = Column(Date)
    signer_function = Column(String(100))
    approval = relationship("PermitApproval", back_populates="correspondences")

class Circonscription(Base):
    __tablename__ = 'circonscriptions'
    id = Column(Integer, primary_key=True)
    name = Column(String(100), unique=True, nullable=False)
    communes = relationship("Commune", back_populates="circonscription", cascade="all, delete-orphan")

class Commune(Base):
    __tablename__ = 'communes'
    id = Column(Integer, primary_key=True)
    name = Column(String(100), nullable=False)
    name_ar = Column(String(100))
    district = Column(String(100))
    circonscription_id = Column(Integer, ForeignKey('circonscriptions.id'))
    circonscription = relationship("Circonscription", back_populates="communes")

class EnumerationSubject(Base):
    __tablename__ = 'enumeration_subjects'
    id = Column(Integer, primary_key=True)
    permit_id = Column(Integer, ForeignKey('permits.id'))
    species = Column(String(100))
    diameter = Column(Float)
    height = Column(Float)
    count = Column(Integer)
    vol_bo = Column(Float, default=0.0)
    vol_bi = Column(Float, default=0.0)
    vol_bc = Column(Float, default=0.0)
    perches = Column(Integer, default=0)
    perchettes = Column(Integer, default=0)
    operation_type = Column(String(50))
    etat_de_bois = Column(String(50))
    permit = relationship("Permit", back_populates="subjects")

class Payment(Base):
    __tablename__ = 'payments'
    id = Column(Integer, primary_key=True)
    permit_id = Column(Integer, ForeignKey('permits.id'))
    amount = Column(Float)
    date = Column(Date)
    receipt_number = Column(String(50))
    permit = relationship("Permit", back_populates="payments")

class ExecutionPermit(Base):
    __tablename__ = 'execution_permits'
    id = Column(Integer, primary_key=True)
    permit_id = Column(Integer, ForeignKey('permits.id'))
    number = Column(String(50))
    date = Column(Date)
    type = Column(String(50)) # الاستغلال or النزع
    permit = relationship("Permit", back_populates="execution_permits")

class FicheNavette(Base):
    __tablename__ = 'fiches_navettes'
    id = Column(Integer, primary_key=True)
    permit_id = Column(Integer, ForeignKey('permits.id'))
    numero_fiche = Column(String(50))
    date = Column(Date)
    numero_permis_colportage = Column(String(50))
    nombre_ouvriers = Column(Integer)
    destination_camion = Column(String(100))
    type_camion = Column(String(50))
    matricule_camion = Column(String(50))
    permit = relationship("Permit", back_populates="fiches_navettes")
    volumes = relationship("VolumeExploite", back_populates="fiche", cascade="all, delete-orphan")

class VolumeExploite(Base):
    __tablename__ = 'volumes_exploites'
    id = Column(Integer, primary_key=True)
    fiche_id = Column(Integer, ForeignKey('fiches_navettes.id'))
    species = Column(String(100))
    vol_bo = Column(Float, default=0.0)
    vol_bi = Column(Float, default=0.0)
    vol_bc = Column(Float, default=0.0)
    perches = Column(Integer, default=0)
    perchettes = Column(Integer, default=0)
    etat_de_bois = Column(String(50)) # Added wood state for volumes
    fiche = relationship("FicheNavette", back_populates="volumes")

# Create tables
# Base.metadata.create_all(engine) - Moved to init_db.py to prevent import errors

from sqlalchemy.orm import sessionmaker
Session = sessionmaker(bind=engine)