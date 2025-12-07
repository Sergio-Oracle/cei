"""
Modèles de base de données - Système de Notation Avancé
"""
from sqlalchemy import (
    create_engine, Column, Integer, String, Float, Text, 
    DateTime, Boolean, ForeignKey, Enum as SQLEnum
)
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
from datetime import datetime
import enum
import os

Base = declarative_base()

# Enums
class UserRole(enum.Enum):
    STUDENT = "student"
    PROFESSOR = "professor"
    ADMIN = "admin"

class ReclamationStatus(enum.Enum):
    PENDING = "pending"
    RESOLVED = "resolved"
    REJECTED = "rejected"

# ============================================================================
# MODÈLES POUR LA MAQUETTE PÉDAGOGIQUE
# ============================================================================

class Formation(Base):
    """Formation/Programme académique (ex: Master Télécommunications)"""
    __tablename__ = 'formations'
    
    id = Column(Integer, primary_key=True)
    code = Column(String(50), unique=True, nullable=False)
    name = Column(String(200), nullable=False)
    level = Column(String(50))  # Master1, Master2, Licence, etc.
    department = Column(String(100))
    description = Column(Text)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relations
    semesters = relationship('Semester', back_populates='formation', cascade='all, delete-orphan')
    
    def to_dict(self):
        return {
            'id': self.id,
            'code': self.code,
            'name': self.name,
            'level': self.level,
            'department': self.department,
            'description': self.description,
            'is_active': self.is_active,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }

class Semester(Base):
    """Semestre d'une formation"""
    __tablename__ = 'semesters'
    
    id = Column(Integer, primary_key=True)
    formation_id = Column(Integer, ForeignKey('formations.id'), nullable=False)
    number = Column(Integer, nullable=False)  # 1, 2, 3, 4
    name = Column(String(100))  # "Semestre 1", "S1", etc.
    total_credits = Column(Integer, default=30)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relations
    formation = relationship('Formation', back_populates='semesters')
    ues = relationship('UE', back_populates='semester', cascade='all, delete-orphan')
    
    def to_dict(self):
        return {
            'id': self.id,
            'formation_id': self.formation_id,
            'number': self.number,
            'name': self.name,
            'total_credits': self.total_credits,
            'is_active': self.is_active,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }

class UE(Base):
    """Unité d'Enseignement (ex: UEM111)"""
    __tablename__ = 'ues'
    
    id = Column(Integer, primary_key=True)
    semester_id = Column(Integer, ForeignKey('semesters.id'), nullable=False)
    code = Column(String(50), nullable=False, unique=True)
    name = Column(String(200), nullable=False)
    credits = Column(Integer, default=6)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relations
    semester = relationship('Semester', back_populates='ues')
    ecs = relationship('EC', back_populates='ue', cascade='all, delete-orphan')
    
    def to_dict(self):
        return {
            'id': self.id,
            'semester_id': self.semester_id,
            'code': self.code,
            'name': self.name,
            'credits': self.credits,
            'is_active': self.is_active,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'ecs_count': len(self.ecs) if self.ecs else 0
        }

class EC(Base):
    """Élément Constitutif (ex: M1111 - Bases de données)"""
    __tablename__ = 'ecs'
    
    id = Column(Integer, primary_key=True)
    ue_id = Column(Integer, ForeignKey('ues.id'), nullable=False)
    code = Column(String(50), nullable=False, unique=True)
    name = Column(String(200), nullable=False)
    
    # Volumes horaires
    cm = Column(Integer, default=0)  # Cours Magistral
    td = Column(Integer, default=0)  # Travaux Dirigés
    tp = Column(Integer, default=0)  # Travaux Pratiques
    tpe = Column(Integer, default=0)  # Travail Personnel Étudiant
    vht = Column(Integer, default=0)  # Volume Horaire Total
    
    coefficient = Column(Integer, default=1)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relations
    ue = relationship('UE', back_populates='ecs')
    subjects = relationship('Subject', back_populates='ec')
    
    def to_dict(self):
        return {
            'id': self.id,
            'ue_id': self.ue_id,
            'ue_code': self.ue.code if self.ue else None,
            'ue_name': self.ue.name if self.ue else None,
            'code': self.code,
            'name': self.name,
            'cm': self.cm,
            'td': self.td,
            'tp': self.tp,
            'tpe': self.tpe,
            'vht': self.vht,
            'coefficient': self.coefficient,
            'is_active': self.is_active,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }

# ============================================================================
# MODÈLES EXISTANTS (modifiés pour intégrer EC)
# ============================================================================

class User(Base):
    __tablename__ = 'users'
    
    id = Column(Integer, primary_key=True)
    email = Column(String(120), unique=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    full_name = Column(String(100), nullable=False)
    role = Column(SQLEnum(UserRole), default=UserRole.STUDENT)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    last_login = Column(DateTime)
    
    # Relations
    created_subjects = relationship('Subject', foreign_keys='Subject.creator_id', back_populates='creator')
    student_papers = relationship('StudentPaper', foreign_keys='StudentPaper.student_id', back_populates='student')
    corrected_papers = relationship('StudentPaper', foreign_keys='StudentPaper.corrected_by_id', back_populates='corrector')
    reclamations = relationship('Reclamation', foreign_keys='Reclamation.student_id', back_populates='student')
    responded_reclamations = relationship('Reclamation', foreign_keys='Reclamation.responded_by_id', back_populates='responder')
    
    def to_dict(self):
        return {
            'id': self.id,
            'email': self.email,
            'full_name': self.full_name,
            'role': self.role.value,
            'is_active': self.is_active,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'last_login': self.last_login.isoformat() if self.last_login else None
        }

class Subject(Base):
    """Sujet d'examen - maintenant lié à un EC"""
    __tablename__ = 'subjects'
    
    id = Column(Integer, primary_key=True)
    ec_id = Column(Integer, ForeignKey('ecs.id'), nullable=True)  # Nullable pour migration
    title = Column(String(200), nullable=False)
    content = Column(Text, nullable=False)
    rubric = Column(Text)
    filename = Column(String(255))
    creator_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relations
    ec = relationship('EC', back_populates='subjects')
    creator = relationship('User', foreign_keys=[creator_id], back_populates='created_subjects')
    papers = relationship('StudentPaper', back_populates='subject', cascade='all, delete-orphan')
    
    def to_dict(self):
        return {
            'id': self.id,
            'ec_id': self.ec_id,
            'ec_code': self.ec.code if self.ec else None,
            'ec_name': self.ec.name if self.ec else None,
            'title': self.title,
            'content': self.content,
            'rubric': self.rubric,
            'filename': self.filename,
            'creator_id': self.creator_id,
            'creator_name': self.creator.full_name if self.creator else None,
            'is_active': self.is_active,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }

class StudentPaper(Base):
    __tablename__ = 'student_papers'
    
    id = Column(Integer, primary_key=True)
    subject_id = Column(Integer, ForeignKey('subjects.id'), nullable=False)
    student_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    content = Column(Text, nullable=False)
    grade = Column(Text)
    score = Column(Float)
    filename = Column(String(255))
    corrected_by_id = Column(Integer, ForeignKey('users.id'))
    corrected_at = Column(DateTime)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relations
    subject = relationship('Subject', back_populates='papers')
    student = relationship('User', foreign_keys=[student_id], back_populates='student_papers')
    corrector = relationship('User', foreign_keys=[corrected_by_id], back_populates='corrected_papers')
    reclamations = relationship('Reclamation', back_populates='paper', cascade='all, delete-orphan')
    history = relationship('CorrectionHistory', back_populates='paper', cascade='all, delete-orphan')
    
    def to_dict(self):
        return {
            'id': self.id,
            'subject_id': self.subject_id,
            'subject_title': self.subject.title if self.subject else None,
            'student_id': self.student_id,
            'student_name': self.student.full_name if self.student else None,
            'content': self.content,
            'grade': self.grade,
            'score': self.score,
            'filename': self.filename,
            'corrected_by_id': self.corrected_by_id,
            'corrector_name': self.corrector.full_name if self.corrector else None,
            'corrected_at': self.corrected_at.isoformat() if self.corrected_at else None,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }

class Reclamation(Base):
    __tablename__ = 'reclamations'
    
    id = Column(Integer, primary_key=True)
    paper_id = Column(Integer, ForeignKey('student_papers.id'), nullable=False)
    student_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    reason = Column(Text, nullable=False)
    status = Column(SQLEnum(ReclamationStatus), default=ReclamationStatus.PENDING)
    response = Column(Text)
    responded_by_id = Column(Integer, ForeignKey('users.id'))
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relations
    paper = relationship('StudentPaper', back_populates='reclamations')
    student = relationship('User', foreign_keys=[student_id], back_populates='reclamations')
    responder = relationship('User', foreign_keys=[responded_by_id], back_populates='responded_reclamations')
    
    def to_dict(self):
        return {
            'id': self.id,
            'paper_id': self.paper_id,
            'student_id': self.student_id,
            'student_name': self.student.full_name if self.student else None,
            'subject_title': self.paper.subject.title if self.paper and self.paper.subject else None,
            'reason': self.reason,
            'status': self.status.value,
            'response': self.response,
            'responded_by_id': self.responded_by_id,
            'responder_name': self.responder.full_name if self.responder else None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }

class CorrectionHistory(Base):
    __tablename__ = 'correction_history'
    
    id = Column(Integer, primary_key=True)
    paper_id = Column(Integer, ForeignKey('student_papers.id'), nullable=False)
    corrector_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    old_score = Column(Float)
    new_score = Column(Float)
    old_grade = Column(Text)
    new_grade = Column(Text)
    reason = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relations
    paper = relationship('StudentPaper', back_populates='history')
    corrector = relationship('User')
    
    def to_dict(self):
        return {
            'id': self.id,
            'paper_id': self.paper_id,
            'corrector_id': self.corrector_id,
            'corrector_name': self.corrector.full_name if self.corrector else None,
            'old_score': self.old_score,
            'new_score': self.new_score,
            'reason': self.reason,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }

# ============================================================================
# CONFIGURATION BASE DE DONNÉES
# ============================================================================

DATABASE_URL = os.getenv('DATABASE_URL', 'sqlite:///exam_grading.db')
engine = create_engine(DATABASE_URL, echo=False)
SessionLocal = sessionmaker(bind=engine)

def get_session():
    return SessionLocal()

def init_db():
    Base.metadata.create_all(engine)
    print("✅ Base de données initialisée avec les nouveaux modèles (Formation, Semester, UE, EC)")
