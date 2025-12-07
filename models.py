"""Modèles de base de données - Système de Notation Avancé VERSION COMPLÈTE avec détection de doublons"""
from sqlalchemy import (
    create_engine, Column, Integer, String, Float, Text,
    DateTime, Boolean, ForeignKey, Enum as SQLEnum, UniqueConstraint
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

# MODÈLES POUR LA MAQUETTE PÉDAGOGIQUE
class Formation(Base):
    """Formation/Programme académique (ex: Master Télécommunications)"""
    __tablename__ = 'formations'

    id = Column(Integer, primary_key=True)
    code = Column(String(50), unique=True, nullable=False)
    name = Column(String(200), nullable=False)
    level = Column(String(50))
    department = Column(String(100))
    description = Column(Text)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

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
            'semesters_count': len(self.semesters) if self.semesters else 0,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }

class Semester(Base):
    """Semestre d'une formation"""
    __tablename__ = 'semesters'

    id = Column(Integer, primary_key=True)
    formation_id = Column(Integer, ForeignKey('formations.id'), nullable=False)
    number = Column(Integer, nullable=False)
    name = Column(String(100))
    total_credits = Column(Integer, default=30)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    formation = relationship('Formation', back_populates='semesters')
    ues = relationship('UE', back_populates='semester', cascade='all, delete-orphan')

    def to_dict(self):
        return {
            'id': self.id,
            'formation_id': self.formation_id,
            'formation_name': self.formation.name if self.formation else None,
            'number': self.number,
            'name': self.name,
            'total_credits': self.total_credits,
            'ues_count': len(self.ues) if self.ues else 0,
            'is_active': self.is_active,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }

class UE(Base):
    """Unité d'Enseignement"""
    __tablename__ = 'ues'

    id = Column(Integer, primary_key=True)
    semester_id = Column(Integer, ForeignKey('semesters.id'), nullable=False)
    code = Column(String(50), nullable=False, unique=True)
    name = Column(String(200), nullable=False)
    credits = Column(Integer, default=6)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    semester = relationship('Semester', back_populates='ues')
    ecs = relationship('EC', back_populates='ue', cascade='all, delete-orphan')
    enrollments = relationship('StudentUEEnrollment', back_populates='ue', cascade='all, delete-orphan')  # Nouveau: Inscriptions étudiants

    def to_dict(self):
        return {
            'id': self.id,
            'semester_id': self.semester_id,
            'semester_name': self.semester.name if self.semester else None,
            'code': self.code,
            'name': self.name,
            'credits': self.credits,
            'ecs_count': len(self.ecs) if self.ecs else 0,
            'students_count': len(self.enrollments) if self.enrollments else 0,  # Nouveau: Nombre d'étudiants inscrits
            'is_active': self.is_active,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }

class EC(Base):
    """Élément Constitutif"""
    __tablename__ = 'ecs'

    id = Column(Integer, primary_key=True)
    ue_id = Column(Integer, ForeignKey('ues.id'), nullable=False)
    code = Column(String(50), nullable=False, unique=True)
    name = Column(String(200), nullable=False)
    cm = Column(Integer, default=0)
    td = Column(Integer, default=0)
    tp = Column(Integer, default=0)
    tpe = Column(Integer, default=0)
    vht = Column(Integer, default=0)
    coefficient = Column(Integer, default=1)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    ue = relationship('UE', back_populates='ecs')
    subjects = relationship('Subject', back_populates='ec')
    assignments = relationship('ECAssignment', back_populates='ec', cascade='all, delete-orphan')  # Nouveau: Affectations professeurs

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
            'assigned_professor_id': self.assignments[0].professor_id if self.assignments else None,  # Nouveau
            'created_at': self.created_at.isoformat() if self.created_at else None
        }

# NOUVEAU: Affectation EC à Professeur (unicité par EC)
class ECAssignment(Base):
    __tablename__ = 'ec_assignments'
    id = Column(Integer, primary_key=True)
    ec_id = Column(Integer, ForeignKey('ecs.id'), nullable=False)
    professor_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    assigned_at = Column(DateTime, default=datetime.utcnow)

    __table_args__ = (UniqueConstraint('ec_id', name='unique_ec_assignment'),)  # Unicité: Un EC = un professeur

    ec = relationship('EC', back_populates='assignments')
    professor = relationship('User')

# NOUVEAU: Inscription Étudiant à UE
class StudentUEEnrollment(Base):
    __tablename__ = 'student_ue_enrollments'
    id = Column(Integer, primary_key=True)
    student_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    ue_id = Column(Integer, ForeignKey('ues.id'), nullable=False)
    enrolled_at = Column(DateTime, default=datetime.utcnow)

    __table_args__ = (UniqueConstraint('student_id', 'ue_id', name='unique_student_ue'),)  # Unicité: Pas de double inscription

    student = relationship('User')
    ue = relationship('UE', back_populates='enrollments')

# MODÈLES UTILISATEURS ET COPIES (avec hash pour doublons)
class User(Base):
    __tablename__ = 'users'

    id = Column(Integer, primary_key=True)
    email = Column(String(120), unique=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    full_name = Column(String(100), nullable=False)
    role = Column(SQLEnum(UserRole), default=UserRole.STUDENT)
    is_active = Column(Boolean, default=True)
    email_verified = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    last_login = Column(DateTime)

    created_subjects = relationship('Subject', foreign_keys='Subject.creator_id', back_populates='creator')
    student_papers = relationship('StudentPaper', foreign_keys='StudentPaper.student_id', back_populates='student')
    corrected_papers = relationship('StudentPaper', foreign_keys='StudentPaper.corrected_by_id', back_populates='corrector')
    reclamations = relationship('Reclamation', foreign_keys='Reclamation.student_id', back_populates='student')
    responded_reclamations = relationship('Reclamation', foreign_keys='Reclamation.responded_by_id', back_populates='responder')
    ec_assignments = relationship('ECAssignment', back_populates='professor')  # Nouveau: ECs affectés
    ue_enrollments = relationship('StudentUEEnrollment', back_populates='student')  # Nouveau: UEs inscrites

    def to_dict(self):
        return {
            'id': self.id,
            'email': self.email,
            'full_name': self.full_name,
            'role': self.role.value,
            'is_active': self.is_active,
            'email_verified': self.email_verified,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'last_login': self.last_login.isoformat() if self.last_login else None
        }

class Subject(Base):
    """Sujet d'examen"""
    __tablename__ = 'subjects'

    id = Column(Integer, primary_key=True)
    ec_id = Column(Integer, ForeignKey('ecs.id'), nullable=True)
    title = Column(String(200), nullable=False)
    content = Column(Text, nullable=False)
    rubric = Column(Text)
    filename = Column(String(255))
    creator_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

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
    """Copie d'étudiant - AVEC HASH POUR DÉTECTION DE DOUBLONS"""
    __tablename__ = 'student_papers'

    id = Column(Integer, primary_key=True)
    subject_id = Column(Integer, ForeignKey('subjects.id'), nullable=False)
    student_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    content = Column(Text, nullable=False)
    grade = Column(Text)
    score = Column(Float)
    filename = Column(String(255))
    file_hash = Column(String(64), unique=True) # SHA256 pour détecter doublons
    extracted_student_name = Column(String(200)) # Nom extrait par OCR
    corrected_by_id = Column(Integer, ForeignKey('users.id'))
    corrected_at = Column(DateTime)
    reclamation_window_end = Column(DateTime)  # Nouveau: Fin de la fenêtre de réclamation (corrected_at + 7 jours)
    email_sent = Column(Boolean, default=False) # Email envoyé?
    created_at = Column(DateTime, default=datetime.utcnow)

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
            'student_email': self.student.email if self.student else None,
            'content': self.content,
            'grade': self.grade,
            'score': self.score,
            'filename': self.filename,
            'extracted_student_name': self.extracted_student_name,
            'corrected_by_id': self.corrected_by_id,
            'corrector_name': self.corrector.full_name if self.corrector else None,
            'corrected_at': self.corrected_at.isoformat() if self.corrected_at else None,
            'reclamation_window_end': self.reclamation_window_end.isoformat() if self.reclamation_window_end else None,  # Nouveau
            'email_sent': self.email_sent,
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

    ia_decision = Column(Text)  # Décision complète/textuelle retournée par l'IA
    ia_proposed_status = Column(String(50))  # 'resolved' or 'rejected' as proposed by IA
    ia_proposed_score = Column(Float)
    ia_proposed_grade = Column(Text)
    ia_proposed_reason = Column(Text)
    ia_processed_at = Column(DateTime)

    responded_by_id = Column(Integer, ForeignKey('users.id'))
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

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
            'ia_decision': self.ia_decision,
            'ia_proposed_status': self.ia_proposed_status,
            'ia_proposed_score': self.ia_proposed_score,
            'ia_proposed_grade': self.ia_proposed_grade,
            'ia_proposed_reason': self.ia_proposed_reason,
            'ia_processed_at': self.ia_processed_at.isoformat() if self.ia_processed_at else None,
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

# CONFIGURATION BASE DE DONNÉES
DATABASE_URL = os.getenv('DATABASE_URL', 'sqlite:///exam_grading.db')
engine = create_engine(DATABASE_URL, echo=False)
SessionLocal = sessionmaker(bind=engine)

def get_session():
    return SessionLocal()

def init_db():
    Base.metadata.create_all(engine)
    print("✅ Base de données initialisée avec détection de doublons et emails")
