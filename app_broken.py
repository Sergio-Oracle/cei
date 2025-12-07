"""
Application Flask - Système de Notation Avancé COMPLET
Avec gestion de la maquette pédagogique (Formation, UE, EC)
"""
from flask import Flask, render_template, request, jsonify, send_file
from flask_cors import CORS
from flask_jwt_extended import (
    JWTManager, create_access_token, jwt_required, 
    get_jwt_identity, get_jwt
)
from flask_bcrypt import Bcrypt
import os
from datetime import datetime, timedelta
from pathlib import Path
from dotenv import load_dotenv
from anthropic import Anthropic
from werkzeug.utils import secure_filename
import PyPDF2
import docx
from sqlalchemy import func, desc
from sqlalchemy.orm import joinedload
import io
import re
import statistics

from models import (
    User, Subject, StudentPaper, Reclamation, CorrectionHistory,
    UserRole, ReclamationStatus, 
    Formation, Semester, UE, EC,
    get_session, init_db
)

from utils import (
    extract_text_from_file,
    generate_pdf_report,
    generate_statistics_chart,
    allowed_file
)

load_dotenv()

app = Flask(__name__)
CORS(app, resources={r"/api/*": {"origins": "*"}})

# Configuration
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'dev-secret-key-change-in-production')
app.config['JWT_SECRET_KEY'] = os.getenv('JWT_SECRET_KEY', 'dev-jwt-secret-key-change-in-production')
app.config['JWT_ACCESS_TOKEN_EXPIRES'] = timedelta(hours=24)
app.config['MAX_CONTENT_LENGTH'] = int(os.getenv('MAX_FILE_SIZE', 16 * 1024 * 1024))
app.config['UPLOAD_FOLDER'] = os.getenv('UPLOAD_FOLDER', 'static/uploads')

jwt = JWTManager(app)
bcrypt = Bcrypt(app)
client = Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))

@jwt.unauthorized_loader
def unauthorized_callback(callback):
    return jsonify({'error': 'Token d\'authentification manquant'}), 401

@jwt.invalid_token_loader
def invalid_token_callback(callback):
    return jsonify({'error': 'Token invalide ou mal formaté'}), 422

@jwt.expired_token_loader
def expired_token_callback(jwt_header, jwt_payload):
    return jsonify({'error': 'Token expiré, veuillez vous reconnecter'}), 401

Path(app.config['UPLOAD_FOLDER']).mkdir(exist_ok=True, parents=True)
Path('exports').mkdir(exist_ok=True)

try:
    init_db()
    print("✅ Base de données initialisée")
except Exception as e:
    print(f"⚠️ Attention lors de l'initialisation de la base: {e}")

def call_claude(system_prompt: str, user_message: str, temperature: float = 0.2) -> str:
    try:
        message = client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=8192,
            temperature=temperature,
            system=system_prompt,
            messages=[{"role": "user", "content": user_message}]
        )
        return message.content[0].text
    except Exception as e:
        raise Exception(f"Erreur API Claude: {str(e)}")

def extract_score_from_correction(correction_text: str) -> float:
    """Extraire la note de la correction avec de multiples patterns"""
    print(f"\n📊 DEBUG - Texte de correction à analyser:")
    print(f"{'='*60}")
    print(correction_text[:500])
    print(f"{'='*60}\n")
    
    patterns = [
        r'Note totale\s*:\s*(\d+\.?\d*)\s*/\s*20',
        r'Note totale\s*:\s*(\d+\.?\d*)\s*/\s*(\d+)',
        r'Score\s*:\s*(\d+\.?\d*)\s*/\s*20',
        r'Total\s*:\s*(\d+\.?\d*)\s*/\s*20',
        r'Note finale\s*:\s*(\d+\.?\d*)\s*/\s*20',
        r'Note\s*:\s*(\d+\.?\d*)\s*/\s*20',
        r'(\d+\.?\d*)\s*/\s*20\s*points?',
        r'(\d+\.?\d*)\s*sur\s*20',
    ]
    
    for pattern in patterns:
        match = re.search(pattern, correction_text, re.IGNORECASE)
        if match:
            score = float(match.group(1))
            if len(match.groups()) > 1 and match.group(2):
                total = float(match.group(2))
                score = (score / total) * 20
            
            print(f"✅ Score extrait: {score}/20 avec le pattern: {pattern}")
            return round(score, 2)
    
    print(f"⚠️ AUCUN SCORE TROUVÉ - Retour 0.0")
    return 0.0

@app.route('/')
def landing():
    return render_template('landing.html')

@app.route('/app')
def app_page():
    return render_template('index.html')

# ============================================================================
# ROUTES AUTHENTIFICATION
# ============================================================================

@app.route('/api/auth/register', methods=['POST'])
def register():
    try:
        data = request.json
        session = get_session()
        
        existing_user = session.query(User).filter_by(email=data['email']).first()
        if existing_user:
            session.close()
            return jsonify({'error': 'Cet email est déjà utilisé'}), 400
        
        hashed_password = bcrypt.generate_password_hash(data['password']).decode('utf-8')
        role = UserRole.STUDENT
        
        new_user = User(
            email=data['email'],
            password_hash=hashed_password,
            full_name=data['full_name'],
            role=role
        )
        
        session.add(new_user)
        session.commit()
        user_dict = new_user.to_dict()
        session.close()
        
        return jsonify({'success': True, 'message': 'Inscription réussie', 'user': user_dict}), 201
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/auth/login', methods=['POST'])
def login():
    try:
        data = request.json
        session = get_session()
        
        user = session.query(User).filter_by(email=data['email']).first()
        
        if not user or not bcrypt.check_password_hash(user.password_hash, data['password']):
            session.close()
            return jsonify({'error': 'Email ou mot de passe incorrect'}), 401
        
        if not user.is_active:
            session.close()
            return jsonify({'error': 'Compte désactivé'}), 403
        
        user.last_login = datetime.utcnow()
        session.commit()
        
        access_token = create_access_token(
            identity=str(user.id),
            additional_claims={'role': user.role.value, 'email': user.email}
        )
        
        user_dict = user.to_dict()
        session.close()
        
        return jsonify({'success': True, 'access_token': access_token, 'user': user_dict})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/auth/me', methods=['GET'])
@jwt_required()
def get_current_user():
    try:
        user_id = int(get_jwt_identity())
        session = get_session()
        
        user = session.query(User).filter_by(id=user_id).first()
        if not user:
            session.close()
            return jsonify({'error': 'Utilisateur non trouvé'}), 404
        
        user_dict = user.to_dict()
        session.close()
        return jsonify(user_dict)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# ============================================================================
# ROUTES FORMATIONS, UE, EC
# ============================================================================

@app.route('/api/formations', methods=['GET'])
@jwt_required()
def get_formations():
    """Récupérer toutes les formations"""
    try:
        session = get_session()
        formations = session.query(Formation).filter_by(is_active=True).all()
        formations_list = [f.to_dict() for f in formations]
        session.close()
        return jsonify(formations_list)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/formations/<int:formation_id>/semesters', methods=['GET'])
@jwt_required()
def get_formation_semesters(formation_id):
    """Récupérer les semestres d'une formation"""
    try:
        session = get_session()
        semesters = session.query(Semester).filter_by(formation_id=formation_id, is_active=True).all()
        semesters_list = [s.to_dict() for s in semesters]
        session.close()
        return jsonify(semesters_list)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/semesters/<int:semester_id>/ues', methods=['GET'])
@jwt_required()
def get_semester_ues(semester_id):
    """Récupérer les UEs d'un semestre"""
    try:
        session = get_session()
        ues = session.query(UE).filter_by(semester_id=semester_id, is_active=True).all()
        ues_list = [ue.to_dict() for ue in ues]
        session.close()
        return jsonify(ues_list)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/ues/<int:ue_id>/ecs', methods=['GET'])
@jwt_required()
def get_ue_ecs(ue_id):
    """Récupérer les ECs d'une UE"""
    try:
        session = get_session()
        ecs = session.query(EC).filter_by(ue_id=ue_id, is_active=True).all()
        ecs_list = [ec.to_dict() for ec in ecs]
        session.close()
        return jsonify(ecs_list)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/ecs', methods=['GET'])
@jwt_required()
def get_all_ecs():
    """Récupérer tous les ECs (pour les sélecteurs)"""
    try:
        session = get_session()
        ecs = session.query(EC).filter_by(is_active=True).options(joinedload(EC.ue)).all()
        ecs_list = [ec.to_dict() for ec in ecs]
        session.close()
        return jsonify(ecs_list)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# ============================================================================
# ROUTES ADMIN
# ============================================================================

@app.route('/api/admin/dashboard', methods=['GET'])
@jwt_required()
def admin_dashboard():
    try:
        user_id = int(get_jwt_identity())
        session = get_session()
        
        user = session.query(User).filter_by(id=user_id).first()
        if not user or user.role != UserRole.ADMIN:
            session.close()
            return jsonify({'error': 'Accès non autorisé'}), 403
        
        dashboard_data = {
            'total_users': session.query(User).count(),
            'total_students': session.query(User).filter_by(role=UserRole.STUDENT).count(),
            'total_professors': session.query(User).filter_by(role=UserRole.PROFESSOR).count(),
            'total_subjects': session.query(Subject).count(),
            'total_papers': session.query(StudentPaper).count(),
            'pending_reclamations': session.query(Reclamation).filter_by(status=ReclamationStatus.PENDING).count()
        }
        
        session.close()
        return jsonify(dashboard_data)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/admin/users', methods=['GET'])
@jwt_required()
def get_all_users():
    try:
        user_id = int(get_jwt_identity())
        session = get_session()
        
        user = session.query(User).filter_by(id=user_id).first()
        if user.role != UserRole.ADMIN:
            session.close()
            return jsonify({'error': 'Accès non autorisé'}), 403
        
        users = session.query(User).order_by(User.created_at.desc()).all()
        users_list = [u.to_dict() for u in users]
        session.close()
        return jsonify(users_list)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/admin/users', methods=['POST'])
@jwt_required()
def create_user():
    try:
        admin_id = int(get_jwt_identity())
        session = get_session()
        
        admin = session.query(User).filter_by(id=admin_id).first()
        if admin.role != UserRole.ADMIN:
            session.close()
            return jsonify({'error': 'Accès non autorisé'}), 403
        
        data = request.json
        existing = session.query(User).filter_by(email=data['email']).first()
        if existing:
            session.close()
            return jsonify({'error': 'Cet email est déjà utilisé'}), 400
        
        role_str = data.get('role', 'student').upper()
        if role_str not in ['STUDENT', 'PROFESSOR', 'ADMIN']:
            session.close()
            return jsonify({'error': 'Rôle invalide'}), 400
        
        hashed_password = bcrypt.generate_password_hash(data['password']).decode('utf-8')
        
        new_user = User(
            email=data['email'],
            password_hash=hashed_password,
            full_name=data['full_name'],
            role=UserRole[role_str]
        )
        
        session.add(new_user)
        session.commit()
        user_dict = new_user.to_dict()
        session.close()
        
        return jsonify({'success': True, 'message': 'Utilisateur créé avec succès', 'user': user_dict}), 201
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/admin/users/<int:target_user_id>', methods=['PUT'])
@jwt_required()
def update_user(target_user_id):
    try:
        admin_id = int(get_jwt_identity())
        session = get_session()
        
        admin = session.query(User).filter_by(id=admin_id).first()
        if admin.role != UserRole.ADMIN:
            session.close()
            return jsonify({'error': 'Accès non autorisé'}), 403
        
        user = session.query(User).filter_by(id=target_user_id).first()
        if not user:
            session.close()
            return jsonify({'error': 'Utilisateur non trouvé'}), 404
        
        data = request.json
        
        if 'full_name' in data:
            user.full_name = data['full_name']
        if 'email' in data and data['email'] != user.email:
            existing = session.query(User).filter_by(email=data['email']).first()
            if existing:
                session.close()
                return jsonify({'error': 'Cet email est déjà utilisé'}), 400
            user.email = data['email']
        if 'password' in data and data['password']:
            user.password_hash = bcrypt.generate_password_hash(data['password']).decode('utf-8')
        if 'role' in data:
            role_str = data['role'].upper()
            if role_str in ['STUDENT', 'PROFESSOR', 'ADMIN']:
                user.role = UserRole[role_str]
        if 'is_active' in data:
            user.is_active = data['is_active']
        
        session.commit()
        user_dict = user.to_dict()
        session.close()
        
        return jsonify({'success': True, 'message': 'Utilisateur modifié avec succès', 'user': user_dict})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/admin/users/<int:target_user_id>', methods=['DELETE'])
@jwt_required()
def delete_user(target_user_id):
    try:
        admin_id = int(get_jwt_identity())
        session = get_session()
        
        admin = session.query(User).filter_by(id=admin_id).first()
        if admin.role != UserRole.ADMIN:
            session.close()
            return jsonify({'error': 'Accès non autorisé'}), 403
        
        if admin_id == target_user_id:
            session.close()
            return jsonify({'error': 'Impossible de supprimer votre propre compte'}), 400
        
        user = session.query(User).filter_by(id=target_user_id).first()
        if not user:
            session.close()
            return jsonify({'error': 'Utilisateur non trouvé'}), 404
        
        session.delete(user)
        session.commit()
        session.close()
        
        return jsonify({'success': True, 'message': 'Utilisateur supprimé avec succès'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/students/list', methods=['GET'])
@jwt_required()
def get_students_list():
    try:
        user_id = int(get_jwt_identity())
        session = get_session()
        
        user = session.query(User).filter_by(id=user_id).first()
        if user.role not in [UserRole.PROFESSOR, UserRole.ADMIN]:
            session.close()
            return jsonify({'error': 'Accès non autorisé'}), 403
        
        students = session.query(User).filter_by(role=UserRole.STUDENT).order_by(User.full_name).all()
        students_list = [{'id': s.id, 'full_name': s.full_name, 'email': s.email} for s in students]
        session.close()
        
        return jsonify(students_list)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# ============================================================================
# ROUTES SUJETS (MODIFIÉ POUR FILTRER PAR PROFESSEUR)
# ============================================================================

@app.route('/api/subjects', methods=['GET'])
@jwt_required()
def get_subjects():
    """Récupérer les sujets - FILTRÉS par professeur"""
    try:
        user_id = int(get_jwt_identity())
        session = get_session()
        
        user = session.query(User).filter_by(id=user_id).first()
        
        if user.role == UserRole.STUDENT:
            # Les étudiants voient tous les sujets actifs
            subjects = session.query(Subject).filter_by(is_active=True).order_by(desc(Subject.created_at)).all()
        elif user.role == UserRole.PROFESSOR:
            # Les professeurs ne voient QUE leurs propres sujets
            subjects = session.query(Subject).filter_by(creator_id=user_id).order_by(desc(Subject.created_at)).all()
        else:
            # Les admins voient tous les sujets
            subjects = session.query(Subject).order_by(desc(Subject.created_at)).all()
        
        subjects_list = [subject.to_dict() for subject in subjects]
        session.close()
        return jsonify(subjects_list)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/subjects/<int:subject_id>', methods=['GET'])
@jwt_required()
def get_subject(subject_id):
    try:
        user_id = int(get_jwt_identity())
        session = get_session()
        
        subject = session.query(Subject).filter_by(id=subject_id).first()
        
        if not subject:
            session.close()
            return jsonify({'error': 'Sujet non trouvé'}), 404
        
        user = session.query(User).filter_by(id=user_id).first()
        
        # Vérifier les permissions
        if user.role == UserRole.PROFESSOR and subject.creator_id != user_id:
            session.close()
            return jsonify({'error': 'Accès non autorisé'}), 403
        
        subject_dict = subject.to_dict()
        session.close()
        return jsonify(subject_dict)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/subjects/<int:subject_id>', methods=['DELETE'])
@jwt_required()
def delete_subject(subject_id):
    try:
        user_id = int(get_jwt_identity())
        session = get_session()
        
        user = session.query(User).filter_by(id=user_id).first()
        if user.role not in [UserRole.ADMIN, UserRole.PROFESSOR]:
            session.close()
            return jsonify({'error': 'Accès non autorisé'}), 403
        
        subject = session.query(Subject).filter_by(id=subject_id).first()
        if not subject:
            session.close()
            return jsonify({'error': 'Sujet non trouvé'}), 404
        
        if user.role == UserRole.PROFESSOR and subject.creator_id != user_id:
            session.close()
            return jsonify({'error': 'Vous ne pouvez supprimer que vos propres sujets'}), 403
        
        session.delete(subject)
        session.commit()
        session.close()
        
        return jsonify({'success': True, 'message': 'Sujet supprimé avec succès'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/subjects/upload', methods=['POST'])
@jwt_required()
def upload_subject():
    """Créer un sujet - maintenant lié à un EC"""
    try:
        user_id = int(get_jwt_identity())
        session = get_session()
        
        user = session.query(User).filter_by(id=user_id).first()
        if user.role not in [UserRole.PROFESSOR, UserRole.ADMIN]:
            session.close()
            return jsonify({'error': 'Accès non autorisé'}), 403
        
        if 'file' not in request.files:
            session.close()
            return jsonify({'error': 'Aucun fichier fourni'}), 400
        
        file = request.files['file']
        title = request.form.get('title', 'Sans titre')
        ec_id = request.form.get('ec_id')  # NOUVEAU: Lien avec EC
        
        if file.filename == '':
            session.close()
            return jsonify({'error': 'Aucun fichier sélectionné'}), 400
        
        if not allowed_file(file.filename):
            session.close()
            return jsonify({'error': 'Type de fichier non autorisé. Utilisez PDF, DOCX ou TXT'}), 400
        
        # Vérifier que l'EC existe si fourni
        if ec_id:
            ec = session.query(EC).filter_by(id=ec_id).first()
            if not ec:
                session.close()
                return jsonify({'error': 'EC non trouvé'}), 404
        
        filename = secure_filename(file.filename)
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"subject_{timestamp}_{filename}"
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)
        
        content = extract_text_from_file(filepath)
        
        if not content:
            os.remove(filepath)
            session.close()
            return jsonify({'error': 'Impossible d\'extraire le texte du fichier'}), 400
        
        system_prompt = """Tu es un expert en évaluation pédagogique.

Ton rôle: Analyser un sujet d'examen et créer un barème de notation détaillé et précis.

Format de sortie OBLIGATOIRE:
=== BARÈME DE NOTATION ===
Question 1 (X points):
- Critère 1: Y points - [description précise]
...
Total: 20 points"""

        rubric = call_claude(system_prompt, content, temperature=0.1)
        
        new_subject = Subject(
            title=title,
            content=content,
            rubric=rubric,
            filename=filename,
            creator_id=user_id,
            ec_id=int(ec_id) if ec_id else None  # NOUVEAU
        )
        
        session.add(new_subject)
        session.commit()
        
        subject_dict = new_subject.to_dict()
        session.close()
        
        return jsonify({
            'success': True,
            'subject': subject_dict
        })
        
    except Exception as e:
        print(f"Erreur upload_subject: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500

# ============================================================================
# ROUTES COPIES (suite dans le prochain message...)
# ============================================================================

# [Le reste du code continue...]

# ============================================================================
# ROUTES CORRECTION DE COPIES
# ============================================================================

@app.route('/api/papers/upload', methods=['POST'])
@jwt_required()
def upload_paper():
    try:
        user_id = int(get_jwt_identity())
        session = get_session()
        
        user = session.query(User).filter_by(id=user_id).first()
        
        if 'file' not in request.files:
            session.close()
            return jsonify({'error': 'Aucun fichier fourni'}), 400
        
        file = request.files['file']
        subject_id = request.form.get('subject_id')
        student_id = request.form.get('student_id')
        student_name = request.form.get('student_name')
        
        if not subject_id:
            session.close()
            return jsonify({'error': 'ID du sujet requis'}), 400
        
        if not student_id and not student_name:
            session.close()
            return jsonify({'error': 'ID ou nom de l\'étudiant requis'}), 400
        
        subject = session.query(Subject).filter_by(id=subject_id).first()
        if not subject:
            session.close()
            return jsonify({'error': 'Sujet non trouvé'}), 404
        
        # Vérifier que le professeur corrige son propre sujet
        if user.role == UserRole.PROFESSOR and subject.creator_id != user_id:
            session.close()
            return jsonify({'error': 'Vous ne pouvez corriger que vos propres sujets'}), 403
        
        if student_name and not student_id:
            student = session.query(User).filter_by(full_name=student_name, role=UserRole.STUDENT).first()
            if not student:
                temp_email = f"{student_name.lower().replace(' ', '.')}@temp.edu"
                temp_password = bcrypt.generate_password_hash('TempPassword123').decode('utf-8')
                student = User(
                    email=temp_email,
                    password_hash=temp_password,
                    full_name=student_name,
                    role=UserRole.STUDENT
                )
                session.add(student)
                session.flush()
            student_id = student.id
        
        if file.filename == '':
            session.close()
            return jsonify({'error': 'Aucun fichier sélectionné'}), 400
        
        if not allowed_file(file.filename):
            session.close()
            return jsonify({'error': 'Type de fichier non autorisé'}), 400
        
        filename = secure_filename(file.filename)
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"paper_{timestamp}_{filename}"
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)
        
        paper_content = extract_text_from_file(filepath)
        
        if not paper_content:
            os.remove(filepath)
            session.close()
            return jsonify({'error': 'Impossible d\'extraire le texte du fichier'}), 400
        
        system_prompt = """Tu es un correcteur d'examen EXTRÊMEMENT rigoureux.

IMPORTANT: Tu DOIS terminer ta correction par une ligne contenant EXACTEMENT:
Note totale: XX.XX/20

Format de correction:
=== CORRECTION DÉTAILLÉE ===
[Évaluation détaillée de chaque question]

=== RÉSUMÉ ===
Points forts: [...]
Points à améliorer: [...]

Note totale: XX.XX/20
"""

        user_message = f"""SUJET D'EXAMEN:
{subject.content}

BARÈME DE NOTATION:
{subject.rubric}

COPIE À CORRIGER:
{paper_content}

RAPPEL: Tu DOIS finir par "Note totale: XX.XX/20" """

        result = call_claude(system_prompt, user_message, temperature=0.15)
        score = extract_score_from_correction(result)
        
        new_paper = StudentPaper(
            subject_id=subject_id,
            student_id=student_id,
            content=paper_content,
            grade=result,
            score=score,
            filename=filename,
            corrected_by_id=user_id if user.role in [UserRole.PROFESSOR, UserRole.ADMIN] else None,
            corrected_at=datetime.utcnow()
        )
        
        session.add(new_paper)
        session.commit()
        
        paper_dict = new_paper.to_dict()
        session.close()
        
        return jsonify({
            'success': True,
            'paper': paper_dict
        })
        
    except Exception as e:
        print(f"Erreur upload_paper: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500

@app.route('/api/papers/upload-batch', methods=['POST'])
@jwt_required()
def upload_papers_batch():
    """Correction en lot avec accès dossier"""
    try:
        user_id = int(get_jwt_identity())
        session = get_session()
        
        user = session.query(User).filter_by(id=user_id).first()
        if user.role not in [UserRole.PROFESSOR, UserRole.ADMIN]:
            session.close()
            return jsonify({'error': 'Accès non autorisé'}), 403
        
        subject_id = request.form.get('subject_id')
        if not subject_id:
            session.close()
            return jsonify({'error': 'ID du sujet requis'}), 400
        
        subject = session.query(Subject).filter_by(id=subject_id).first()
        if not subject:
            session.close()
            return jsonify({'error': 'Sujet non trouvé'}), 404
        
        # Vérifier que le professeur corrige son propre sujet
        if user.role == UserRole.PROFESSOR and subject.creator_id != user_id:
            session.close()
            return jsonify({'error': 'Vous ne pouvez corriger que vos propres sujets'}), 403
        
        files = request.files.getlist('files')
        if not files:
            session.close()
            return jsonify({'error': 'Aucun fichier fourni'}), 400
        
        results = []
        errors = []
        
        system_prompt = """Tu es un correcteur d'examen EXTRÊMEMENT rigoureux.

IMPORTANT: Tu DOIS terminer ta correction par:
Note totale: XX.XX/20

Format:
=== CORRECTION DÉTAILLÉE ===
[Évaluation]

Note totale: XX.XX/20"""

        for idx, file in enumerate(files):
            try:
                if file.filename == '':
                    errors.append(f"Fichier {idx+1}: Nom vide")
                    continue
                
                if not allowed_file(file.filename):
                    errors.append(f"Fichier {idx+1}: Type non autorisé")
                    continue
                
                filename = secure_filename(file.filename)
                timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                filename_saved = f"paper_{timestamp}_{idx}_{filename}"
                filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename_saved)
                file.save(filepath)
                
                paper_content = extract_text_from_file(filepath)
                
                if not paper_content:
                    os.remove(filepath)
                    errors.append(f"Fichier {idx+1}: Extraction impossible")
                    continue
                
                user_message = f"""SUJET: {subject.content}
BARÈME: {subject.rubric}
COPIE: {paper_content}

RAPPEL: Termine par "Note totale: XX.XX/20" """

                result = call_claude(system_prompt, user_message, temperature=0.15)
                score = extract_score_from_correction(result)
                
                student_name = os.path.splitext(file.filename)[0].replace('copie_', '').replace('_', ' ').title()
                student = session.query(User).filter_by(full_name=student_name).first()
                
                if not student:
                    temp_email = f"{student_name.lower().replace(' ', '.')}@temp.edu"
                    temp_password = bcrypt.generate_password_hash('TempPassword123').decode('utf-8')
                    student = User(
                        email=temp_email,
                        password_hash=temp_password,
                        full_name=student_name,
                        role=UserRole.STUDENT
                    )
                    session.add(student)
                    session.flush()
                
                new_paper = StudentPaper(
                    subject_id=subject_id,
                    student_id=student.id,
                    content=paper_content,
                    grade=result,
                    score=score,
                    filename=filename_saved,
                    corrected_by_id=user_id,
                    corrected_at=datetime.utcnow()
                )
                
                session.add(new_paper)
                results.append({
                    'filename': file.filename,
                    'student_name': student_name,
                    'score': score,
                    'success': True
                })
                
            except Exception as e:
                errors.append(f"Fichier {idx+1}: {str(e)}")
        
        session.commit()
        session.close()
        
        return jsonify({
            'success': True,
            'corrected': len(results),
            'errors': len(errors),
            'results': results,
            'error_details': errors
        })
        
    except Exception as e:
        print(f"Erreur batch: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500

@app.route('/api/papers/subject/<int:subject_id>', methods=['GET'])
@jwt_required()
def get_papers_by_subject(subject_id):
    """Récupérer les copies d'un sujet - FILTRÉ par professeur"""
    try:
        user_id = int(get_jwt_identity())
        session = get_session()
        
        user = session.query(User).filter_by(id=user_id).first()
        if user.role not in [UserRole.PROFESSOR, UserRole.ADMIN]:
            session.close()
            return jsonify({'error': 'Accès non autorisé'}), 403
        
        # Vérifier que le sujet appartient au professeur
        subject = session.query(Subject).filter_by(id=subject_id).first()
        if not subject:
            session.close()
            return jsonify({'error': 'Sujet non trouvé'}), 404
        
        if user.role == UserRole.PROFESSOR and subject.creator_id != user_id:
            session.close()
            return jsonify({'error': 'Vous ne pouvez voir que les copies de vos propres sujets'}), 403
        
        papers = session.query(StudentPaper).filter_by(subject_id=subject_id).all()
        
        papers_list = []
        for paper in papers:
            student = session.query(User).filter_by(id=paper.student_id).first()
            papers_list.append({
                'id': paper.id,
                'student_id': paper.student_id,
                'student_name': student.full_name if student else 'Inconnu',
                'student_email': student.email if student else 'N/A',
                'score': paper.score,
                'grade': paper.grade,
                'content': paper.content,
                'filename': paper.filename,
                'corrected_at': paper.corrected_at.isoformat() if paper.corrected_at else None,
                'created_at': paper.created_at.isoformat() if paper.created_at else None
            })
        
        session.close()
        return jsonify(papers_list)
        
    except Exception as e:
        print(f"Erreur get_papers_by_subject: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500

@app.route('/api/papers/detail/<int:paper_id>', methods=['GET'])
@jwt_required()
def get_paper_detail(paper_id):
    try:
        user_id = int(get_jwt_identity())
        session = get_session()
        
        user = session.query(User).filter_by(id=user_id).first()
        paper = session.query(StudentPaper).filter_by(id=paper_id).first()
        
        if not paper:
            session.close()
            return jsonify({'error': 'Copie non trouvée'}), 404
        
        # Vérifications d'accès
        if user.role == UserRole.STUDENT and paper.student_id != user_id:
            session.close()
            return jsonify({'error': 'Accès non autorisé'}), 403
        
        if user.role == UserRole.PROFESSOR and paper.subject.creator_id != user_id:
            session.close()
            return jsonify({'error': 'Accès non autorisé'}), 403
        
        paper_dict = paper.to_dict()
        session.close()
        
        return jsonify(paper_dict)
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# ============================================================================
# ROUTES STATISTIQUES
# ============================================================================

@app.route('/api/statistics/<int:subject_id>', methods=['GET'])
@jwt_required()
def get_subject_statistics(subject_id):
    """Statistiques d'un sujet - FILTRÉ par professeur"""
    try:
        user_id = int(get_jwt_identity())
        session = get_session()
        
        user = session.query(User).filter_by(id=user_id).first()
        if user.role not in [UserRole.PROFESSOR, UserRole.ADMIN]:
            session.close()
            return jsonify({'error': 'Accès non autorisé'}), 403
        
        subject = session.query(Subject).filter_by(id=subject_id).first()
        if not subject:
            session.close()
            return jsonify({'error': 'Sujet non trouvé'}), 404
        
        # Vérifier que le professeur consulte ses propres statistiques
        if user.role == UserRole.PROFESSOR and subject.creator_id != user_id:
            session.close()
            return jsonify({'error': 'Vous ne pouvez voir que les statistiques de vos propres sujets'}), 403
        
        papers = session.query(StudentPaper).filter_by(subject_id=subject_id).all()
        
        if not papers:
            session.close()
            return jsonify({
                'subject_id': subject_id,
                'subject_title': subject.title,
                'totalStudents': 0,
                'averageScore': 0,
                'medianScore': 0,
                'minScore': 0,
                'maxScore': 0,
                'stdDeviation': 0,
                'passRate': 0,
                'scoreDistribution': {
                    '0-5': 0,
                    '5-10': 0,
                    '10-15': 0,
                    '15-20': 0
                },
                'papers': []
            })
        
        scores = [p.score for p in papers if p.score is not None]
        
        if not scores:
            session.close()
            return jsonify({
                'subject_id': subject_id,
                'subject_title': subject.title,
                'totalStudents': len(papers),
                'averageScore': 0,
                'medianScore': 0,
                'minScore': 0,
                'maxScore': 0,
                'stdDeviation': 0,
                'passRate': 0,
                'scoreDistribution': {
                    '0-5': 0,
                    '5-10': 0,
                    '10-15': 0,
                    '15-20': 0
                },
                'papers': []
            })
        
        scores_sorted = sorted(scores)
        average = sum(scores) / len(scores)
        median = scores_sorted[len(scores_sorted) // 2] if len(scores_sorted) % 2 == 1 else (scores_sorted[len(scores_sorted) // 2 - 1] + scores_sorted[len(scores_sorted) // 2]) / 2
        min_score = min(scores)
        max_score = max(scores)
        std_dev = statistics.stdev(scores) if len(scores) > 1 else 0
        pass_rate = (sum(1 for s in scores if s >= 10) / len(scores)) * 100
        
        distribution = {
            '0-5': sum(1 for s in scores if 0 <= s < 5),
            '5-10': sum(1 for s in scores if 5 <= s < 10),
            '10-15': sum(1 for s in scores if 10 <= s < 15),
            '15-20': sum(1 for s in scores if 15 <= s <= 20)
        }
        
        papers_details = []
        for paper in papers:
            student = session.query(User).filter_by(id=paper.student_id).first()
            papers_details.append({
                'id': paper.id,
                'student_name': student.full_name if student else 'Inconnu',
                'student_email': student.email if student else 'N/A',
                'score': paper.score,
                'corrected_at': paper.corrected_at.isoformat() if paper.corrected_at else None,
                'filename': paper.filename
            })
        
        session.close()
        
        return jsonify({
            'subject_id': subject_id,
            'subject_title': subject.title,
            'totalStudents': len(papers),
            'averageScore': round(average, 2),
            'medianScore': round(median, 2),
            'minScore': min_score,
            'maxScore': max_score,
            'stdDeviation': round(std_dev, 2),
            'passRate': round(pass_rate, 2),
            'scoreDistribution': distribution,
            'papers': papers_details
        })
        
    except Exception as e:
        print(f"Erreur get_subject_statistics: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500

# ============================================================================
# ROUTES RÉCLAMATIONS
# ============================================================================

@app.route('/api/reclamations', methods=['GET'])
@jwt_required()
def get_reclamations():
    try:
        user_id = int(get_jwt_identity())
        session = get_session()
        
        user = session.query(User).filter_by(id=user_id).first()
        
        if user.role == UserRole.STUDENT:
            reclamations = session.query(Reclamation).filter_by(student_id=user_id).order_by(desc(Reclamation.created_at)).all()
        else:
            reclamations = session.query(Reclamation).order_by(desc(Reclamation.created_at)).all()
        
        reclamations_list = [r.to_dict() for r in reclamations]
        session.close()
        return jsonify(reclamations_list)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/reclamations', methods=['POST'])
@jwt_required()
def create_reclamation():
    try:
        user_id = int(get_jwt_identity())
        session = get_session()
        
        user = session.query(User).filter_by(id=user_id).first()
        if user.role != UserRole.STUDENT:
            session.close()
            return jsonify({'error': 'Seuls les étudiants peuvent créer des réclamations'}), 403
        
        data = request.json
        paper_id = data.get('paper_id')
        reason = data.get('reason')
        
        if not paper_id or not reason:
            session.close()
            return jsonify({'error': 'Données manquantes'}), 400
        
        paper = session.query(StudentPaper).filter_by(id=paper_id).first()
        if not paper:
            session.close()
            return jsonify({'error': 'Copie non trouvée'}), 404
        
        if paper.student_id != user_id:
            session.close()
            return jsonify({'error': 'Cette copie ne vous appartient pas'}), 403
        
        existing = session.query(Reclamation).filter_by(paper_id=paper_id, status=ReclamationStatus.PENDING).first()
        if existing:
            session.close()
            return jsonify({'error': 'Une réclamation est déjà en cours'}), 400
        
        reclamation = Reclamation(paper_id=paper_id, student_id=user_id, reason=reason)
        session.add(reclamation)
        session.commit()
        
        reclamation_dict = reclamation.to_dict()
        session.close()
        
        return jsonify({'success': True, 'reclamation': reclamation_dict}), 201
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/reclamations/<int:reclamation_id>', methods=['PUT'])
@jwt_required()
def respond_reclamation(reclamation_id):
    try:
        user_id = int(get_jwt_identity())
        session = get_session()
        
        user = session.query(User).filter_by(id=user_id).first()
        if user.role not in [UserRole.PROFESSOR, UserRole.ADMIN]:
            session.close()
            return jsonify({'error': 'Accès non autorisé'}), 403
        
        reclamation = session.query(Reclamation).filter_by(id=reclamation_id).first()
        if not reclamation:
            session.close()
            return jsonify({'error': 'Réclamation non trouvée'}), 404
        
        data = request.json
        status = data.get('status')
        response = data.get('response')
        new_score = data.get('new_score')
        
        if not status or status not in ['resolved', 'rejected']:
            session.close()
            return jsonify({'error': 'Statut invalide'}), 400
        
        reclamation.status = ReclamationStatus[status.upper()]
        reclamation.response = response
        reclamation.responded_by_id = user_id
        reclamation.updated_at = datetime.utcnow()
        
        if status == 'resolved' and new_score is not None:
            paper = session.query(StudentPaper).filter_by(id=reclamation.paper_id).first()
            if paper:
                history = CorrectionHistory(
                    paper_id=paper.id,
                    corrector_id=user_id,
                    old_score=paper.score,
                    new_score=new_score,
                    old_grade=paper.grade,
                    new_grade=f"Note modifiée suite à réclamation: {new_score}/20",
                    reason=f"Réclamation acceptée: {response}"
                )
                session.add(history)
                paper.score = new_score
                paper.corrected_at = datetime.utcnow()
        
        session.commit()
        reclamation_dict = reclamation.to_dict()
        session.close()
        
        return jsonify({'success': True, 'reclamation': reclamation_dict})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# ============================================================================
# ROUTES PROFESSEUR
# ============================================================================

@app.route('/api/professor/dashboard', methods=['GET'])
@jwt_required()
def professor_dashboard():
    try:
        user_id = int(get_jwt_identity())
        session = get_session()
        
        user = session.query(User).filter_by(id=user_id).first()
        if user.role != UserRole.PROFESSOR:
            session.close()
            return jsonify({'error': 'Accès réservé aux professeurs'}), 403
        
        dashboard_data = {
            'my_subjects': session.query(Subject).filter_by(creator_id=user_id).count(),
            'papers_corrected': session.query(StudentPaper).filter_by(corrected_by_id=user_id).count()
        }
        
        session.close()
        return jsonify(dashboard_data)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# ============================================================================
# ROUTES ÉTUDIANT
# ============================================================================

@app.route('/api/student/papers', methods=['GET'])
@jwt_required()
def get_student_papers():
    try:
        user_id = int(get_jwt_identity())
        session = get_session()
        
        user = session.query(User).filter_by(id=user_id).first()
        if user.role != UserRole.STUDENT:
            session.close()
            return jsonify({'error': 'Accès réservé aux étudiants'}), 403
        
        papers = session.query(StudentPaper).filter_by(student_id=user_id).order_by(desc(StudentPaper.created_at)).all()
        papers_list = [paper.to_dict() for paper in papers]
        session.close()
        return jsonify(papers_list)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# ============================================================================
# MAIN
# ============================================================================

if __name__ == '__main__':
    print("\n" + "="*60)
    print("🎓 SYSTÈME DE NOTATION AVANCÉ - VERSION COMPLÈTE")
    print("="*60)
    print("\n📱 URLs:")
    print("   Landing Page: http://localhost:5000")
    print("   Application: http://localhost:5000/app")
    print("\n💡 Fonctionnalités:")
    print("   ✅ Authentification multi-rôles")
    print("   ✅ Gestion maquette pédagogique (Formation, UE, EC)")
    print("   ✅ CRUD Utilisateurs (Admin)")
    print("   ✅ Upload et création de sujets (Professeur)")
    print("   ✅ Filtrage des sujets par professeur")
    print("   ✅ Correction de copies unique et en lot")
    print("   ✅ Gestion des réclamations")
    print("   ✅ Statistiques détaillées par sujet")
    print("\n🔐 Compte professeur:")
    print("   Email: nasry.ahamadi@esp.sn")
    print("   Password: Prof123!")
    print("\n🔐 Créer un admin: python create_admin.py\n")
    
    app.run(debug=True, host='0.0.0.0', port=5000)

# ============================================================================
# ROUTES CORRECTION DE COPIES
# ============================================================================

@app.route('/api/papers/upload', methods=['POST'])
@jwt_required()
def upload_paper():
    try:
        user_id = int(get_jwt_identity())
        session = get_session()
        
        user = session.query(User).filter_by(id=user_id).first()
        
        if 'file' not in request.files:
            session.close()
            return jsonify({'error': 'Aucun fichier fourni'}), 400
        
        file = request.files['file']
        subject_id = request.form.get('subject_id')
        student_id = request.form.get('student_id')
        student_name = request.form.get('student_name')
        
        if not subject_id:
            session.close()
            return jsonify({'error': 'ID du sujet requis'}), 400
        
        if not student_id and not student_name:
            session.close()
            return jsonify({'error': 'ID ou nom de l\'étudiant requis'}), 400
        
        subject = session.query(Subject).filter_by(id=subject_id).first()
        if not subject:
            session.close()
            return jsonify({'error': 'Sujet non trouvé'}), 404
        
        # Vérifier que le professeur corrige son propre sujet
        if user.role == UserRole.PROFESSOR and subject.creator_id != user_id:
            session.close()
            return jsonify({'error': 'Vous ne pouvez corriger que vos propres sujets'}), 403
        
        if student_name and not student_id:
            student = session.query(User).filter_by(full_name=student_name, role=UserRole.STUDENT).first()
            if not student:
                temp_email = f"{student_name.lower().replace(' ', '.')}@temp.edu"
                temp_password = bcrypt.generate_password_hash('TempPassword123').decode('utf-8')
                student = User(
                    email=temp_email,
                    password_hash=temp_password,
                    full_name=student_name,
                    role=UserRole.STUDENT
                )
                session.add(student)
                session.flush()
            student_id = student.id
        
        if file.filename == '':
            session.close()
            return jsonify({'error': 'Aucun fichier sélectionné'}), 400
        
        if not allowed_file(file.filename):
            session.close()
            return jsonify({'error': 'Type de fichier non autorisé'}), 400
        
        filename = secure_filename(file.filename)
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"paper_{timestamp}_{filename}"
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)
        
        paper_content = extract_text_from_file(filepath)
        
        if not paper_content:
            os.remove(filepath)
            session.close()
            return jsonify({'error': 'Impossible d\'extraire le texte du fichier'}), 400
        
        system_prompt = """Tu es un correcteur d'examen EXTRÊMEMENT rigoureux.

IMPORTANT: Tu DOIS terminer ta correction par une ligne contenant EXACTEMENT:
Note totale: XX.XX/20

Format de correction:
=== CORRECTION DÉTAILLÉE ===
[Évaluation détaillée de chaque question]

=== RÉSUMÉ ===
Points forts: [...]
Points à améliorer: [...]

Note totale: XX.XX/20
"""

        user_message = f"""SUJET D'EXAMEN:
{subject.content}

BARÈME DE NOTATION:
{subject.rubric}

COPIE À CORRIGER:
{paper_content}

RAPPEL: Tu DOIS finir par "Note totale: XX.XX/20" """

        result = call_claude(system_prompt, user_message, temperature=0.15)
        score = extract_score_from_correction(result)
        
        new_paper = StudentPaper(
            subject_id=subject_id,
            student_id=student_id,
            content=paper_content,
            grade=result,
            score=score,
            filename=filename,
            corrected_by_id=user_id if user.role in [UserRole.PROFESSOR, UserRole.ADMIN] else None,
            corrected_at=datetime.utcnow()
        )
        
        session.add(new_paper)
        session.commit()
        
        paper_dict = new_paper.to_dict()
        session.close()
        
        return jsonify({
            'success': True,
            'paper': paper_dict
        })
        
    except Exception as e:
        print(f"Erreur upload_paper: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500

@app.route('/api/papers/upload-batch', methods=['POST'])
@jwt_required()
def upload_papers_batch():
    """Correction en lot avec accès dossier"""
    try:
        user_id = int(get_jwt_identity())
        session = get_session()
        
        user = session.query(User).filter_by(id=user_id).first()
        if user.role not in [UserRole.PROFESSOR, UserRole.ADMIN]:
            session.close()
            return jsonify({'error': 'Accès non autorisé'}), 403
        
        subject_id = request.form.get('subject_id')
        if not subject_id:
            session.close()
            return jsonify({'error': 'ID du sujet requis'}), 400
        
        subject = session.query(Subject).filter_by(id=subject_id).first()
        if not subject:
            session.close()
            return jsonify({'error': 'Sujet non trouvé'}), 404
        
        # Vérifier que le professeur corrige son propre sujet
        if user.role == UserRole.PROFESSOR and subject.creator_id != user_id:
            session.close()
            return jsonify({'error': 'Vous ne pouvez corriger que vos propres sujets'}), 403
        
        files = request.files.getlist('files')
        if not files:
            session.close()
            return jsonify({'error': 'Aucun fichier fourni'}), 400
        
        results = []
        errors = []
        
        system_prompt = """Tu es un correcteur d'examen EXTRÊMEMENT rigoureux.

IMPORTANT: Tu DOIS terminer ta correction par:
Note totale: XX.XX/20

Format:
=== CORRECTION DÉTAILLÉE ===
[Évaluation]

Note totale: XX.XX/20"""

        for idx, file in enumerate(files):
            try:
                if file.filename == '':
                    errors.append(f"Fichier {idx+1}: Nom vide")
                    continue
                
                if not allowed_file(file.filename):
                    errors.append(f"Fichier {idx+1}: Type non autorisé")
                    continue
                
                filename = secure_filename(file.filename)
                timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                filename_saved = f"paper_{timestamp}_{idx}_{filename}"
                filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename_saved)
                file.save(filepath)
                
                paper_content = extract_text_from_file(filepath)
                
                if not paper_content:
                    os.remove(filepath)
                    errors.append(f"Fichier {idx+1}: Extraction impossible")
                    continue
                
                user_message = f"""SUJET: {subject.content}
BARÈME: {subject.rubric}
COPIE: {paper_content}

RAPPEL: Termine par "Note totale: XX.XX/20" """

                result = call_claude(system_prompt, user_message, temperature=0.15)
                score = extract_score_from_correction(result)
                
                student_name = os.path.splitext(file.filename)[0].replace('copie_', '').replace('_', ' ').title()
                student = session.query(User).filter_by(full_name=student_name).first()
                
                if not student:
                    temp_email = f"{student_name.lower().replace(' ', '.')}@temp.edu"
                    temp_password = bcrypt.generate_password_hash('TempPassword123').decode('utf-8')
                    student = User(
                        email=temp_email,
                        password_hash=temp_password,
                        full_name=student_name,
                        role=UserRole.STUDENT
                    )
                    session.add(student)
                    session.flush()
                
                new_paper = StudentPaper(
                    subject_id=subject_id,
                    student_id=student.id,
                    content=paper_content,
                    grade=result,
                    score=score,
                    filename=filename_saved,
                    corrected_by_id=user_id,
                    corrected_at=datetime.utcnow()
                )
                
                session.add(new_paper)
                results.append({
                    'filename': file.filename,
                    'student_name': student_name,
                    'score': score,
                    'success': True
                })
                
            except Exception as e:
                errors.append(f"Fichier {idx+1}: {str(e)}")
        
        session.commit()
        session.close()
        
        return jsonify({
            'success': True,
            'corrected': len(results),
            'errors': len(errors),
            'results': results,
            'error_details': errors
        })
        
    except Exception as e:
        print(f"Erreur batch: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500

@app.route('/api/papers/subject/<int:subject_id>', methods=['GET'])
@jwt_required()
def get_papers_by_subject(subject_id):
    """Récupérer les copies d'un sujet - FILTRÉ par professeur"""
    try:
        user_id = int(get_jwt_identity())
        session = get_session()
        
        user = session.query(User).filter_by(id=user_id).first()
        if user.role not in [UserRole.PROFESSOR, UserRole.ADMIN]:
            session.close()
            return jsonify({'error': 'Accès non autorisé'}), 403
        
        # Vérifier que le sujet appartient au professeur
        subject = session.query(Subject).filter_by(id=subject_id).first()
        if not subject:
            session.close()
            return jsonify({'error': 'Sujet non trouvé'}), 404
        
        if user.role == UserRole.PROFESSOR and subject.creator_id != user_id:
            session.close()
            return jsonify({'error': 'Vous ne pouvez voir que les copies de vos propres sujets'}), 403
        
        papers = session.query(StudentPaper).filter_by(subject_id=subject_id).all()
        
        papers_list = []
        for paper in papers:
            student = session.query(User).filter_by(id=paper.student_id).first()
            papers_list.append({
                'id': paper.id,
                'student_id': paper.student_id,
                'student_name': student.full_name if student else 'Inconnu',
                'student_email': student.email if student else 'N/A',
                'score': paper.score,
                'grade': paper.grade,
                'content': paper.content,
                'filename': paper.filename,
                'corrected_at': paper.corrected_at.isoformat() if paper.corrected_at else None,
                'created_at': paper.created_at.isoformat() if paper.created_at else None
            })
        
        session.close()
        return jsonify(papers_list)
        
    except Exception as e:
        print(f"Erreur get_papers_by_subject: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500

@app.route('/api/papers/detail/<int:paper_id>', methods=['GET'])
@jwt_required()
def get_paper_detail(paper_id):
    try:
        user_id = int(get_jwt_identity())
        session = get_session()
        
        user = session.query(User).filter_by(id=user_id).first()
        paper = session.query(StudentPaper).filter_by(id=paper_id).first()
        
        if not paper:
            session.close()
            return jsonify({'error': 'Copie non trouvée'}), 404
        
        # Vérifications d'accès
        if user.role == UserRole.STUDENT and paper.student_id != user_id:
            session.close()
            return jsonify({'error': 'Accès non autorisé'}), 403
        
        if user.role == UserRole.PROFESSOR and paper.subject.creator_id != user_id:
            session.close()
            return jsonify({'error': 'Accès non autorisé'}), 403
        
        paper_dict = paper.to_dict()
        session.close()
        
        return jsonify(paper_dict)
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# ============================================================================
# ROUTES STATISTIQUES
# ============================================================================

@app.route('/api/statistics/<int:subject_id>', methods=['GET'])
@jwt_required()
def get_subject_statistics(subject_id):
    """Statistiques d'un sujet - FILTRÉ par professeur"""
    try:
        user_id = int(get_jwt_identity())
        session = get_session()
        
        user = session.query(User).filter_by(id=user_id).first()
        if user.role not in [UserRole.PROFESSOR, UserRole.ADMIN]:
            session.close()
            return jsonify({'error': 'Accès non autorisé'}), 403
        
        subject = session.query(Subject).filter_by(id=subject_id).first()
        if not subject:
            session.close()
            return jsonify({'error': 'Sujet non trouvé'}), 404
        
        # Vérifier que le professeur consulte ses propres statistiques
        if user.role == UserRole.PROFESSOR and subject.creator_id != user_id:
            session.close()
            return jsonify({'error': 'Vous ne pouvez voir que les statistiques de vos propres sujets'}), 403
        
        papers = session.query(StudentPaper).filter_by(subject_id=subject_id).all()
        
        if not papers:
            session.close()
            return jsonify({
                'subject_id': subject_id,
                'subject_title': subject.title,
                'totalStudents': 0,
                'averageScore': 0,
                'medianScore': 0,
                'minScore': 0,
                'maxScore': 0,
                'stdDeviation': 0,
                'passRate': 0,
                'scoreDistribution': {
                    '0-5': 0,
                    '5-10': 0,
                    '10-15': 0,
                    '15-20': 0
                },
                'papers': []
            })
        
        scores = [p.score for p in papers if p.score is not None]
        
        if not scores:
            session.close()
            return jsonify({
                'subject_id': subject_id,
                'subject_title': subject.title,
                'totalStudents': len(papers),
                'averageScore': 0,
                'medianScore': 0,
                'minScore': 0,
                'maxScore': 0,
                'stdDeviation': 0,
                'passRate': 0,
                'scoreDistribution': {
                    '0-5': 0,
                    '5-10': 0,
                    '10-15': 0,
                    '15-20': 0
                },
                'papers': []
            })
        
        scores_sorted = sorted(scores)
        average = sum(scores) / len(scores)
        median = scores_sorted[len(scores_sorted) // 2] if len(scores_sorted) % 2 == 1 else (scores_sorted[len(scores_sorted) // 2 - 1] + scores_sorted[len(scores_sorted) // 2]) / 2
        min_score = min(scores)
        max_score = max(scores)
        std_dev = statistics.stdev(scores) if len(scores) > 1 else 0
        pass_rate = (sum(1 for s in scores if s >= 10) / len(scores)) * 100
        
        distribution = {
            '0-5': sum(1 for s in scores if 0 <= s < 5),
            '5-10': sum(1 for s in scores if 5 <= s < 10),
            '10-15': sum(1 for s in scores if 10 <= s < 15),
            '15-20': sum(1 for s in scores if 15 <= s <= 20)
        }
        
        papers_details = []
        for paper in papers:
            student = session.query(User).filter_by(id=paper.student_id).first()
            papers_details.append({
                'id': paper.id,
                'student_name': student.full_name if student else 'Inconnu',
                'student_email': student.email if student else 'N/A',
                'score': paper.score,
                'corrected_at': paper.corrected_at.isoformat() if paper.corrected_at else None,
                'filename': paper.filename
            })
        
        session.close()
        
        return jsonify({
            'subject_id': subject_id,
            'subject_title': subject.title,
            'totalStudents': len(papers),
            'averageScore': round(average, 2),
            'medianScore': round(median, 2),
            'minScore': min_score,
            'maxScore': max_score,
            'stdDeviation': round(std_dev, 2),
            'passRate': round(pass_rate, 2),
            'scoreDistribution': distribution,
            'papers': papers_details
        })
        
    except Exception as e:
        print(f"Erreur get_subject_statistics: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500

# ============================================================================
# ROUTES RÉCLAMATIONS
# ============================================================================

@app.route('/api/reclamations', methods=['GET'])
@jwt_required()
def get_reclamations():
    try:
        user_id = int(get_jwt_identity())
        session = get_session()
        
        user = session.query(User).filter_by(id=user_id).first()
        
        if user.role == UserRole.STUDENT:
            reclamations = session.query(Reclamation).filter_by(student_id=user_id).order_by(desc(Reclamation.created_at)).all()
        else:
            reclamations = session.query(Reclamation).order_by(desc(Reclamation.created_at)).all()
        
        reclamations_list = [r.to_dict() for r in reclamations]
        session.close()
        return jsonify(reclamations_list)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/reclamations', methods=['POST'])
@jwt_required()
def create_reclamation():
    try:
        user_id = int(get_jwt_identity())
        session = get_session()
        
        user = session.query(User).filter_by(id=user_id).first()
        if user.role != UserRole.STUDENT:
            session.close()
            return jsonify({'error': 'Seuls les étudiants peuvent créer des réclamations'}), 403
        
        data = request.json
        paper_id = data.get('paper_id')
        reason = data.get('reason')
        
        if not paper_id or not reason:
            session.close()
            return jsonify({'error': 'Données manquantes'}), 400
        
        paper = session.query(StudentPaper).filter_by(id=paper_id).first()
        if not paper:
            session.close()
            return jsonify({'error': 'Copie non trouvée'}), 404
        
        if paper.student_id != user_id:
            session.close()
            return jsonify({'error': 'Cette copie ne vous appartient pas'}), 403
        
        existing = session.query(Reclamation).filter_by(paper_id=paper_id, status=ReclamationStatus.PENDING).first()
        if existing:
            session.close()
            return jsonify({'error': 'Une réclamation est déjà en cours'}), 400
        
        reclamation = Reclamation(paper_id=paper_id, student_id=user_id, reason=reason)
        session.add(reclamation)
        session.commit()
        
        reclamation_dict = reclamation.to_dict()
        session.close()
        
        return jsonify({'success': True, 'reclamation': reclamation_dict}), 201
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/reclamations/<int:reclamation_id>', methods=['PUT'])
@jwt_required()
def respond_reclamation(reclamation_id):
    try:
        user_id = int(get_jwt_identity())
        session = get_session()
        
        user = session.query(User).filter_by(id=user_id).first()
        if user.role not in [UserRole.PROFESSOR, UserRole.ADMIN]:
            session.close()
            return jsonify({'error': 'Accès non autorisé'}), 403
        
        reclamation = session.query(Reclamation).filter_by(id=reclamation_id).first()
        if not reclamation:
            session.close()
            return jsonify({'error': 'Réclamation non trouvée'}), 404
        
        data = request.json
        status = data.get('status')
        response = data.get('response')
        new_score = data.get('new_score')
        
        if not status or status not in ['resolved', 'rejected']:
            session.close()
            return jsonify({'error': 'Statut invalide'}), 400
        
        reclamation.status = ReclamationStatus[status.upper()]
        reclamation.response = response
        reclamation.responded_by_id = user_id
        reclamation.updated_at = datetime.utcnow()
        
        if status == 'resolved' and new_score is not None:
            paper = session.query(StudentPaper).filter_by(id=reclamation.paper_id).first()
            if paper:
                history = CorrectionHistory(
                    paper_id=paper.id,
                    corrector_id=user_id,
                    old_score=paper.score,
                    new_score=new_score,
                    old_grade=paper.grade,
                    new_grade=f"Note modifiée suite à réclamation: {new_score}/20",
                    reason=f"Réclamation acceptée: {response}"
                )
                session.add(history)
                paper.score = new_score
                paper.corrected_at = datetime.utcnow()
        
        session.commit()
        reclamation_dict = reclamation.to_dict()
        session.close()
        
        return jsonify({'success': True, 'reclamation': reclamation_dict})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# ============================================================================
# ROUTES PROFESSEUR
# ============================================================================

@app.route('/api/professor/dashboard', methods=['GET'])
@jwt_required()
def professor_dashboard():
    try:
        user_id = int(get_jwt_identity())
        session = get_session()
        
        user = session.query(User).filter_by(id=user_id).first()
        if user.role != UserRole.PROFESSOR:
            session.close()
            return jsonify({'error': 'Accès réservé aux professeurs'}), 403
        
        dashboard_data = {
            'my_subjects': session.query(Subject).filter_by(creator_id=user_id).count(),
            'papers_corrected': session.query(StudentPaper).filter_by(corrected_by_id=user_id).count()
        }
        
        session.close()
        return jsonify(dashboard_data)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# ============================================================================
# ROUTES ÉTUDIANT
# ============================================================================

@app.route('/api/student/papers', methods=['GET'])
@jwt_required()
def get_student_papers():
    try:
        user_id = int(get_jwt_identity())
        session = get_session()
        
        user = session.query(User).filter_by(id=user_id).first()
        if user.role != UserRole.STUDENT:
            session.close()
            return jsonify({'error': 'Accès réservé aux étudiants'}), 403
        
        papers = session.query(StudentPaper).filter_by(student_id=user_id).order_by(desc(StudentPaper.created_at)).all()
        papers_list = [paper.to_dict() for paper in papers]
        session.close()
        return jsonify(papers_list)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# ============================================================================
# MAIN
# ============================================================================

if __name__ == '__main__':
    print("\n" + "="*60)
    print("🎓 SYSTÈME DE NOTATION AVANCÉ - VERSION COMPLÈTE")
    print("="*60)
    print("\n📱 URLs:")
    print("   Landing Page: http://localhost:5000")
    print("   Application: http://localhost:5000/app")
    print("\n💡 Fonctionnalités:")
    print("   ✅ Authentification multi-rôles")
    print("   ✅ Gestion maquette pédagogique (Formation, UE, EC)")
    print("   ✅ CRUD Utilisateurs (Admin)")
    print("   ✅ Upload et création de sujets (Professeur)")
    print("   ✅ Filtrage des sujets par professeur")
    print("   ✅ Correction de copies unique et en lot")
    print("   ✅ Gestion des réclamations")
    print("   ✅ Statistiques détaillées par sujet")
    print("\n🔐 Compte professeur:")
    print("   Email: nasry.ahamadi@esp.sn")
    print("   Password: Prof123!")
    print("\n🔐 Créer un admin: python create_admin.py\n")
    
    app.run(debug=True, host='0.0.0.0', port=5000)

# ============================================================================
# ROUTES CORRECTION DE COPIES
# ============================================================================

@app.route('/api/papers/upload', methods=['POST'])
@jwt_required()
def upload_paper():
    try:
        user_id = int(get_jwt_identity())
        session = get_session()
        
        user = session.query(User).filter_by(id=user_id).first()
        
        if 'file' not in request.files:
            session.close()
            return jsonify({'error': 'Aucun fichier fourni'}), 400
        
        file = request.files['file']
        subject_id = request.form.get('subject_id')
        student_id = request.form.get('student_id')
        student_name = request.form.get('student_name')
        
        if not subject_id:
            session.close()
            return jsonify({'error': 'ID du sujet requis'}), 400
        
        if not student_id and not student_name:
            session.close()
            return jsonify({'error': 'ID ou nom de l\'étudiant requis'}), 400
        
        subject = session.query(Subject).filter_by(id=subject_id).first()
        if not subject:
            session.close()
            return jsonify({'error': 'Sujet non trouvé'}), 404
        
        # Vérifier que le professeur corrige son propre sujet
        if user.role == UserRole.PROFESSOR and subject.creator_id != user_id:
            session.close()
            return jsonify({'error': 'Vous ne pouvez corriger que vos propres sujets'}), 403
        
        if student_name and not student_id:
            student = session.query(User).filter_by(full_name=student_name, role=UserRole.STUDENT).first()
            if not student:
                temp_email = f"{student_name.lower().replace(' ', '.')}@temp.edu"
                temp_password = bcrypt.generate_password_hash('TempPassword123').decode('utf-8')
                student = User(
                    email=temp_email,
                    password_hash=temp_password,
                    full_name=student_name,
                    role=UserRole.STUDENT
                )
                session.add(student)
                session.flush()
            student_id = student.id
        
        if file.filename == '':
            session.close()
            return jsonify({'error': 'Aucun fichier sélectionné'}), 400
        
        if not allowed_file(file.filename):
            session.close()
            return jsonify({'error': 'Type de fichier non autorisé'}), 400
        
        filename = secure_filename(file.filename)
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"paper_{timestamp}_{filename}"
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)
        
        paper_content = extract_text_from_file(filepath)
        
        if not paper_content:
            os.remove(filepath)
            session.close()
            return jsonify({'error': 'Impossible d\'extraire le texte du fichier'}), 400
        
        system_prompt = """Tu es un correcteur d'examen EXTRÊMEMENT rigoureux.

IMPORTANT: Tu DOIS terminer ta correction par une ligne contenant EXACTEMENT:
Note totale: XX.XX/20

Format de correction:
=== CORRECTION DÉTAILLÉE ===
[Évaluation détaillée de chaque question]

=== RÉSUMÉ ===
Points forts: [...]
Points à améliorer: [...]

Note totale: XX.XX/20
"""

        user_message = f"""SUJET D'EXAMEN:
{subject.content}

BARÈME DE NOTATION:
{subject.rubric}

COPIE À CORRIGER:
{paper_content}

RAPPEL: Tu DOIS finir par "Note totale: XX.XX/20" """

        result = call_claude(system_prompt, user_message, temperature=0.15)
        score = extract_score_from_correction(result)
        
        new_paper = StudentPaper(
            subject_id=subject_id,
            student_id=student_id,
            content=paper_content,
            grade=result,
            score=score,
            filename=filename,
            corrected_by_id=user_id if user.role in [UserRole.PROFESSOR, UserRole.ADMIN] else None,
            corrected_at=datetime.utcnow()
        )
        
        session.add(new_paper)
        session.commit()
        
        paper_dict = new_paper.to_dict()
        session.close()
        
        return jsonify({
            'success': True,
            'paper': paper_dict
        })
        
    except Exception as e:
        print(f"Erreur upload_paper: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500

@app.route('/api/papers/upload-batch', methods=['POST'])
@jwt_required()
def upload_papers_batch():
    """Correction en lot avec accès dossier"""
    try:
        user_id = int(get_jwt_identity())
        session = get_session()
        
        user = session.query(User).filter_by(id=user_id).first()
        if user.role not in [UserRole.PROFESSOR, UserRole.ADMIN]:
            session.close()
            return jsonify({'error': 'Accès non autorisé'}), 403
        
        subject_id = request.form.get('subject_id')
        if not subject_id:
            session.close()
            return jsonify({'error': 'ID du sujet requis'}), 400
        
        subject = session.query(Subject).filter_by(id=subject_id).first()
        if not subject:
            session.close()
            return jsonify({'error': 'Sujet non trouvé'}), 404
        
        # Vérifier que le professeur corrige son propre sujet
        if user.role == UserRole.PROFESSOR and subject.creator_id != user_id:
            session.close()
            return jsonify({'error': 'Vous ne pouvez corriger que vos propres sujets'}), 403
        
        files = request.files.getlist('files')
        if not files:
            session.close()
            return jsonify({'error': 'Aucun fichier fourni'}), 400
        
        results = []
        errors = []
        
        system_prompt = """Tu es un correcteur d'examen EXTRÊMEMENT rigoureux.

IMPORTANT: Tu DOIS terminer ta correction par:
Note totale: XX.XX/20

Format:
=== CORRECTION DÉTAILLÉE ===
[Évaluation]

Note totale: XX.XX/20"""

        for idx, file in enumerate(files):
            try:
                if file.filename == '':
                    errors.append(f"Fichier {idx+1}: Nom vide")
                    continue
                
                if not allowed_file(file.filename):
                    errors.append(f"Fichier {idx+1}: Type non autorisé")
                    continue
                
                filename = secure_filename(file.filename)
                timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                filename_saved = f"paper_{timestamp}_{idx}_{filename}"
                filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename_saved)
                file.save(filepath)
                
                paper_content = extract_text_from_file(filepath)
                
                if not paper_content:
                    os.remove(filepath)
                    errors.append(f"Fichier {idx+1}: Extraction impossible")
                    continue
                
                user_message = f"""SUJET: {subject.content}
BARÈME: {subject.rubric}
COPIE: {paper_content}

RAPPEL: Termine par "Note totale: XX.XX/20" """

                result = call_claude(system_prompt, user_message, temperature=0.15)
                score = extract_score_from_correction(result)
                
                student_name = os.path.splitext(file.filename)[0].replace('copie_', '').replace('_', ' ').title()
                student = session.query(User).filter_by(full_name=student_name).first()
                
                if not student:
                    temp_email = f"{student_name.lower().replace(' ', '.')}@temp.edu"
                    temp_password = bcrypt.generate_password_hash('TempPassword123').decode('utf-8')
                    student = User(
                        email=temp_email,
                        password_hash=temp_password,
                        full_name=student_name,
                        role=UserRole.STUDENT
                    )
                    session.add(student)
                    session.flush()
                
                new_paper = StudentPaper(
                    subject_id=subject_id,
                    student_id=student.id,
                    content=paper_content,
                    grade=result,
                    score=score,
                    filename=filename_saved,
                    corrected_by_id=user_id,
                    corrected_at=datetime.utcnow()
                )
                
                session.add(new_paper)
                results.append({
                    'filename': file.filename,
                    'student_name': student_name,
                    'score': score,
                    'success': True
                })
                
            except Exception as e:
                errors.append(f"Fichier {idx+1}: {str(e)}")
        
        session.commit()
        session.close()
        
        return jsonify({
            'success': True,
            'corrected': len(results),
            'errors': len(errors),
            'results': results,
            'error_details': errors
        })
        
    except Exception as e:
        print(f"Erreur batch: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500

@app.route('/api/papers/subject/<int:subject_id>', methods=['GET'])
@jwt_required()
def get_papers_by_subject(subject_id):
    """Récupérer les copies d'un sujet - FILTRÉ par professeur"""
    try:
        user_id = int(get_jwt_identity())
        session = get_session()
        
        user = session.query(User).filter_by(id=user_id).first()
        if user.role not in [UserRole.PROFESSOR, UserRole.ADMIN]:
            session.close()
            return jsonify({'error': 'Accès non autorisé'}), 403
        
        # Vérifier que le sujet appartient au professeur
        subject = session.query(Subject).filter_by(id=subject_id).first()
        if not subject:
            session.close()
            return jsonify({'error': 'Sujet non trouvé'}), 404
        
        if user.role == UserRole.PROFESSOR and subject.creator_id != user_id:
            session.close()
            return jsonify({'error': 'Vous ne pouvez voir que les copies de vos propres sujets'}), 403
        
        papers = session.query(StudentPaper).filter_by(subject_id=subject_id).all()
        
        papers_list = []
        for paper in papers:
            student = session.query(User).filter_by(id=paper.student_id).first()
            papers_list.append({
                'id': paper.id,
                'student_id': paper.student_id,
                'student_name': student.full_name if student else 'Inconnu',
                'student_email': student.email if student else 'N/A',
                'score': paper.score,
                'grade': paper.grade,
                'content': paper.content,
                'filename': paper.filename,
                'corrected_at': paper.corrected_at.isoformat() if paper.corrected_at else None,
                'created_at': paper.created_at.isoformat() if paper.created_at else None
            })
        
        session.close()
        return jsonify(papers_list)
        
    except Exception as e:
        print(f"Erreur get_papers_by_subject: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500

@app.route('/api/papers/detail/<int:paper_id>', methods=['GET'])
@jwt_required()
def get_paper_detail(paper_id):
    try:
        user_id = int(get_jwt_identity())
        session = get_session()
        
        user = session.query(User).filter_by(id=user_id).first()
        paper = session.query(StudentPaper).filter_by(id=paper_id).first()
        
        if not paper:
            session.close()
            return jsonify({'error': 'Copie non trouvée'}), 404
        
        # Vérifications d'accès
        if user.role == UserRole.STUDENT and paper.student_id != user_id:
            session.close()
            return jsonify({'error': 'Accès non autorisé'}), 403
        
        if user.role == UserRole.PROFESSOR and paper.subject.creator_id != user_id:
            session.close()
            return jsonify({'error': 'Accès non autorisé'}), 403
        
        paper_dict = paper.to_dict()
        session.close()
        
        return jsonify(paper_dict)
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# ============================================================================
# ROUTES STATISTIQUES
# ============================================================================

@app.route('/api/statistics/<int:subject_id>', methods=['GET'])
@jwt_required()
def get_subject_statistics(subject_id):
    """Statistiques d'un sujet - FILTRÉ par professeur"""
    try:
        user_id = int(get_jwt_identity())
        session = get_session()
        
        user = session.query(User).filter_by(id=user_id).first()
        if user.role not in [UserRole.PROFESSOR, UserRole.ADMIN]:
            session.close()
            return jsonify({'error': 'Accès non autorisé'}), 403
        
        subject = session.query(Subject).filter_by(id=subject_id).first()
        if not subject:
            session.close()
            return jsonify({'error': 'Sujet non trouvé'}), 404
        
        # Vérifier que le professeur consulte ses propres statistiques
        if user.role == UserRole.PROFESSOR and subject.creator_id != user_id:
            session.close()
            return jsonify({'error': 'Vous ne pouvez voir que les statistiques de vos propres sujets'}), 403
        
        papers = session.query(StudentPaper).filter_by(subject_id=subject_id).all()
        
        if not papers:
            session.close()
            return jsonify({
                'subject_id': subject_id,
                'subject_title': subject.title,
                'totalStudents': 0,
                'averageScore': 0,
                'medianScore': 0,
                'minScore': 0,
                'maxScore': 0,
                'stdDeviation': 0,
                'passRate': 0,
                'scoreDistribution': {
                    '0-5': 0,
                    '5-10': 0,
                    '10-15': 0,
                    '15-20': 0
                },
                'papers': []
            })
        
        scores = [p.score for p in papers if p.score is not None]
        
        if not scores:
            session.close()
            return jsonify({
                'subject_id': subject_id,
                'subject_title': subject.title,
                'totalStudents': len(papers),
                'averageScore': 0,
                'medianScore': 0,
                'minScore': 0,
                'maxScore': 0,
                'stdDeviation': 0,
                'passRate': 0,
                'scoreDistribution': {
                    '0-5': 0,
                    '5-10': 0,
                    '10-15': 0,
                    '15-20': 0
                },
                'papers': []
            })
        
        scores_sorted = sorted(scores)
        average = sum(scores) / len(scores)
        median = scores_sorted[len(scores_sorted) // 2] if len(scores_sorted) % 2 == 1 else (scores_sorted[len(scores_sorted) // 2 - 1] + scores_sorted[len(scores_sorted) // 2]) / 2
        min_score = min(scores)
        max_score = max(scores)
        std_dev = statistics.stdev(scores) if len(scores) > 1 else 0
        pass_rate = (sum(1 for s in scores if s >= 10) / len(scores)) * 100
        
        distribution = {
            '0-5': sum(1 for s in scores if 0 <= s < 5),
            '5-10': sum(1 for s in scores if 5 <= s < 10),
            '10-15': sum(1 for s in scores if 10 <= s < 15),
            '15-20': sum(1 for s in scores if 15 <= s <= 20)
        }
        
        papers_details = []
        for paper in papers:
            student = session.query(User).filter_by(id=paper.student_id).first()
            papers_details.append({
                'id': paper.id,
                'student_name': student.full_name if student else 'Inconnu',
                'student_email': student.email if student else 'N/A',
                'score': paper.score,
                'corrected_at': paper.corrected_at.isoformat() if paper.corrected_at else None,
                'filename': paper.filename
            })
        
        session.close()
        
        return jsonify({
            'subject_id': subject_id,
            'subject_title': subject.title,
            'totalStudents': len(papers),
            'averageScore': round(average, 2),
            'medianScore': round(median, 2),
            'minScore': min_score,
            'maxScore': max_score,
            'stdDeviation': round(std_dev, 2),
            'passRate': round(pass_rate, 2),
            'scoreDistribution': distribution,
            'papers': papers_details
        })
        
    except Exception as e:
        print(f"Erreur get_subject_statistics: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500

# ============================================================================
# ROUTES RÉCLAMATIONS
# ============================================================================

@app.route('/api/reclamations', methods=['GET'])
@jwt_required()
def get_reclamations():
    try:
        user_id = int(get_jwt_identity())
        session = get_session()
        
        user = session.query(User).filter_by(id=user_id).first()
        
        if user.role == UserRole.STUDENT:
            reclamations = session.query(Reclamation).filter_by(student_id=user_id).order_by(desc(Reclamation.created_at)).all()
        else:
            reclamations = session.query(Reclamation).order_by(desc(Reclamation.created_at)).all()
        
        reclamations_list = [r.to_dict() for r in reclamations]
        session.close()
        return jsonify(reclamations_list)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/reclamations', methods=['POST'])
@jwt_required()
def create_reclamation():
    try:
        user_id = int(get_jwt_identity())
        session = get_session()
        
        user = session.query(User).filter_by(id=user_id).first()
        if user.role != UserRole.STUDENT:
            session.close()
            return jsonify({'error': 'Seuls les étudiants peuvent créer des réclamations'}), 403
        
        data = request.json
        paper_id = data.get('paper_id')
        reason = data.get('reason')
        
        if not paper_id or not reason:
            session.close()
            return jsonify({'error': 'Données manquantes'}), 400
        
        paper = session.query(StudentPaper).filter_by(id=paper_id).first()
        if not paper:
            session.close()
            return jsonify({'error': 'Copie non trouvée'}), 404
        
        if paper.student_id != user_id:
            session.close()
            return jsonify({'error': 'Cette copie ne vous appartient pas'}), 403
        
        existing = session.query(Reclamation).filter_by(paper_id=paper_id, status=ReclamationStatus.PENDING).first()
        if existing:
            session.close()
            return jsonify({'error': 'Une réclamation est déjà en cours'}), 400
        
        reclamation = Reclamation(paper_id=paper_id, student_id=user_id, reason=reason)
        session.add(reclamation)
        session.commit()
        
        reclamation_dict = reclamation.to_dict()
        session.close()
        
        return jsonify({'success': True, 'reclamation': reclamation_dict}), 201
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/reclamations/<int:reclamation_id>', methods=['PUT'])
@jwt_required()
def respond_reclamation(reclamation_id):
    try:
        user_id = int(get_jwt_identity())
        session = get_session()
        
        user = session.query(User).filter_by(id=user_id).first()
        if user.role not in [UserRole.PROFESSOR, UserRole.ADMIN]:
            session.close()
            return jsonify({'error': 'Accès non autorisé'}), 403
        
        reclamation = session.query(Reclamation).filter_by(id=reclamation_id).first()
        if not reclamation:
            session.close()
            return jsonify({'error': 'Réclamation non trouvée'}), 404
        
        data = request.json
        status = data.get('status')
        response = data.get('response')
        new_score = data.get('new_score')
        
        if not status or status not in ['resolved', 'rejected']:
            session.close()
            return jsonify({'error': 'Statut invalide'}), 400
        
        reclamation.status = ReclamationStatus[status.upper()]
        reclamation.response = response
        reclamation.responded_by_id = user_id
        reclamation.updated_at = datetime.utcnow()
        
        if status == 'resolved' and new_score is not None:
            paper = session.query(StudentPaper).filter_by(id=reclamation.paper_id).first()
            if paper:
                history = CorrectionHistory(
                    paper_id=paper.id,
                    corrector_id=user_id,
                    old_score=paper.score,
                    new_score=new_score,
                    old_grade=paper.grade,
                    new_grade=f"Note modifiée suite à réclamation: {new_score}/20",
                    reason=f"Réclamation acceptée: {response}"
                )
                session.add(history)
                paper.score = new_score
                paper.corrected_at = datetime.utcnow()
        
        session.commit()
        reclamation_dict = reclamation.to_dict()
        session.close()
        
        return jsonify({'success': True, 'reclamation': reclamation_dict})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# ============================================================================
# ROUTES PROFESSEUR
# ============================================================================

@app.route('/api/professor/dashboard', methods=['GET'])
@jwt_required()
def professor_dashboard():
    try:
        user_id = int(get_jwt_identity())
        session = get_session()
        
        user = session.query(User).filter_by(id=user_id).first()
        if user.role != UserRole.PROFESSOR:
            session.close()
            return jsonify({'error': 'Accès réservé aux professeurs'}), 403
        
        dashboard_data = {
            'my_subjects': session.query(Subject).filter_by(creator_id=user_id).count(),
            'papers_corrected': session.query(StudentPaper).filter_by(corrected_by_id=user_id).count()
        }
        
        session.close()
        return jsonify(dashboard_data)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# ============================================================================
# ROUTES ÉTUDIANT
# ============================================================================

@app.route('/api/student/papers', methods=['GET'])
@jwt_required()
def get_student_papers():
    try:
        user_id = int(get_jwt_identity())
        session = get_session()
        
        user = session.query(User).filter_by(id=user_id).first()
        if user.role != UserRole.STUDENT:
            session.close()
            return jsonify({'error': 'Accès réservé aux étudiants'}), 403
        
        papers = session.query(StudentPaper).filter_by(student_id=user_id).order_by(desc(StudentPaper.created_at)).all()
        papers_list = [paper.to_dict() for paper in papers]
        session.close()
        return jsonify(papers_list)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# ============================================================================
# MAIN
# ============================================================================

if __name__ == '__main__':
    print("\n" + "="*60)
    print("🎓 SYSTÈME DE NOTATION AVANCÉ - VERSION COMPLÈTE")
    print("="*60)
    print("\n📱 URLs:")
    print("   Landing Page: http://localhost:5000")
    print("   Application: http://localhost:5000/app")
    print("\n💡 Fonctionnalités:")
    print("   ✅ Authentification multi-rôles")
    print("   ✅ Gestion maquette pédagogique (Formation, UE, EC)")
    print("   ✅ CRUD Utilisateurs (Admin)")
    print("   ✅ Upload et création de sujets (Professeur)")
    print("   ✅ Filtrage des sujets par professeur")
    print("   ✅ Correction de copies unique et en lot")
    print("   ✅ Gestion des réclamations")
    print("   ✅ Statistiques détaillées par sujet")
    print("\n🔐 Compte professeur:")
    print("   Email: nasry.ahamadi@esp.sn")
    print("   Password: Prof123!")
    print("\n🔐 Créer un admin: python create_admin.py\n")
    
    app.run(debug=True, host='0.0.0.0', port=5000)
