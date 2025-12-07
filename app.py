"""
Application Flask - Système de Notation Avancé COMPLET
Avec CRUD Maquette + Gestion erreurs
"""
from flask import Flask, render_template, request, jsonify, send_file
from flask_cors import CORS
from csv_import_routes import register_csv_routes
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
    Formation, Semester, UE, EC, ECAssignment, StudentUEEnrollment,  # Nouveaux modèles
    get_session, init_db
)

from export_route import register_export_route
from utils import (
    send_account_created_email, send_paper_corrected_email,
    extract_text_from_file,
    generate_pdf_report,
    generate_corrected_paper_pdf,
    generate_statistics_chart,
    allowed_file, calculate_file_hash, extract_student_name_from_content,
    match_student_by_name  # Utilitaires améliorés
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
    from flask import request
    print("=" * 80)
    print("🚨 JWT INVALID TOKEN CALLBACK")
    print(f"Route: {request.path}")
    print(f"Method: {request.method}")
    print(f"Error: {callback}")
    print(f"Headers: {dict(request.headers)}")
    auth_header = request.headers.get('Authorization', 'MISSING')
    print(f"Authorization Header: {auth_header[:100] if auth_header != 'MISSING' else 'MISSING'}...")
    print("=" * 80)
    return jsonify({'error': 'Token invalide ou mal formate'}), 422

@jwt.expired_token_loader
def expired_token_callback(jwt_header, jwt_payload):
    print(f"🚨 JWT EXPIRED: header={jwt_header}, payload={jwt_payload}")
    return jsonify({'error': 'Token expire, veuillez vous reconnecter'}), 401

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
            return round(score, 2)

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

        # Envoi email
        send_account_created_email(data['email'], data['full_name'], 'student', data['password'])

        return jsonify({'success': True, 'message': 'Inscription réussie', 'user': user_dict}), 201
    except Exception as e:
        print(f"❌ Erreur register: {e}")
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
        print(f"❌ Erreur login: {e}")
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
        print(f"❌ Erreur get_current_user: {e}")
        return jsonify({'error': str(e)}), 500

# ============================================================================
# ROUTES FORMATIONS, UE, EC (LECTURE)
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
        print(f"❌ Erreur get_formations: {e}")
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
        print(f"❌ Erreur get_formation_semesters: {e}")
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
        print(f"❌ Erreur get_semester_ues: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/ues/<int:ue_id>/ecs', methods=['GET'])
@jwt_required()
def get_ue_ecs(ue_id):
    """Récupérer les ECs d'une UE - Amélioré : Filtrer par professeur si rôle professor"""
    try:
        user_id = int(get_jwt_identity())
        session = get_session()
        user = session.query(User).filter_by(id=user_id).first()
        
        query = session.query(EC).filter_by(ue_id=ue_id, is_active=True)
        
        if user.role == UserRole.PROFESSOR:
            # Filtrer seulement les ECs affectés au professeur
            query = query.join(ECAssignment).filter(ECAssignment.professor_id == user_id)
        
        ecs = query.all()
        ecs_list = [ec.to_dict() for ec in ecs]
        session.close()
        return jsonify(ecs_list)
    except Exception as e:
        print(f"❌ Erreur get_ue_ecs: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/ecs', methods=['GET'])
@jwt_required()
def get_all_ecs():
    """Récupérer tous les ECs (pour les sélecteurs) - Amélioré : Filtrer par professeur"""
    try:
        user_id = int(get_jwt_identity())
        session = get_session()
        user = session.query(User).filter_by(id=user_id).first()
        
        query = session.query(EC).filter_by(is_active=True).options(joinedload(EC.ue))
        
        if user.role == UserRole.PROFESSOR:
            # Seulement les ECs affectés
            query = query.join(ECAssignment).filter(ECAssignment.professor_id == user_id)
        
        ecs = query.all()
        ecs_list = [ec.to_dict() for ec in ecs]
        session.close()
        return jsonify(ecs_list)
    except Exception as e:
        print(f"❌ Erreur get_all_ecs: {e}")
        return jsonify({'error': str(e)}), 500

# ============================================================================
# ROUTES CRUD FORMATIONS (ADMIN ONLY)
# ============================================================================

@app.route('/api/admin/formations', methods=['POST'])
@jwt_required()
def create_formation():
    """Créer une formation"""
    try:
        user_id = int(get_jwt_identity())
        session = get_session()

        user = session.query(User).filter_by(id=user_id).first()
        if user.role != UserRole.ADMIN:
            session.close()
            return jsonify({'error': 'Accès non autorisé'}), 403

        data = request.json

        # Vérifier si le code existe déjà
        existing = session.query(Formation).filter_by(code=data['code']).first()
        if existing:
            session.close()
            return jsonify({'error': 'Code formation déjà utilisé'}), 400

        formation = Formation(
            code=data['code'],
            name=data['name'],
            level=data.get('level', ''),
            department=data.get('department', ''),
            description=data.get('description', '')
        )

        session.add(formation)
        session.commit()
        formation_dict = formation.to_dict()
        session.close()

        return jsonify({'success': True, 'formation': formation_dict}), 201
    except Exception as e:
        print(f"❌ Erreur create_formation: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/admin/formations/<int:formation_id>', methods=['PUT'])
@jwt_required()
def update_formation(formation_id):
    """Modifier une formation"""
    try:
        user_id = int(get_jwt_identity())
        session = get_session()

        user = session.query(User).filter_by(id=user_id).first()
        if user.role != UserRole.ADMIN:
            session.close()
            return jsonify({'error': 'Accès non autorisé'}), 403

        formation = session.query(Formation).filter_by(id=formation_id).first()
        if not formation:
            session.close()
            return jsonify({'error': 'Formation non trouvée'}), 404

        data = request.json

        if 'code' in data and data['code'] != formation.code:
            existing = session.query(Formation).filter_by(code=data['code']).first()
            if existing:
                session.close()
                return jsonify({'error': 'Code déjà utilisé'}), 400
            formation.code = data['code']

        if 'name' in data:
            formation.name = data['name']
        if 'level' in data:
            formation.level = data['level']
        if 'department' in data:
            formation.department = data['department']
        if 'description' in data:
            formation.description = data['description']
        if 'is_active' in data:
            formation.is_active = data['is_active']

        session.commit()
        formation_dict = formation.to_dict()
        session.close()

        return jsonify({'success': True, 'formation': formation_dict})
    except Exception as e:
        print(f"❌ Erreur update_formation: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/admin/formations/<int:formation_id>', methods=['DELETE'])
@jwt_required()
def delete_formation(formation_id):
    """Supprimer une formation"""
    try:
        user_id = int(get_jwt_identity())
        session = get_session()

        user = session.query(User).filter_by(id=user_id).first()
        if user.role != UserRole.ADMIN:
            session.close()
            return jsonify({'error': 'Accès non autorisé'}), 403

        formation = session.query(Formation).filter_by(id=formation_id).first()
        if not formation:
            session.close()
            return jsonify({'error': 'Formation non trouvée'}), 404

        session.delete(formation)
        session.commit()
        session.close()

        return jsonify({'success': True, 'message': 'Formation supprimée'})
    except Exception as e:
        print(f"❌ Erreur delete_formation: {e}")
        return jsonify({'error': str(e)}), 500

# ============================================================================
# ROUTES CRUD SEMESTRES (ADMIN ONLY)
# ============================================================================

@app.route('/api/admin/semesters', methods=['POST'])
@jwt_required()
def create_semester():
    """Créer un semestre"""
    try:
        user_id = int(get_jwt_identity())
        session = get_session()

        user = session.query(User).filter_by(id=user_id).first()
        if user.role != UserRole.ADMIN:
            session.close()
            return jsonify({'error': 'Accès non autorisé'}), 403

        data = request.json

        formation = session.query(Formation).filter_by(id=data['formation_id']).first()
        if not formation:
            session.close()
            return jsonify({'error': 'Formation non trouvée'}), 404

        semester = Semester(
            formation_id=data['formation_id'],
            number=data['number'],
            name=data['name'],
            total_credits=data.get('total_credits', 30)
        )

        session.add(semester)
        session.commit()
        semester_dict = semester.to_dict()
        session.close()

        return jsonify({'success': True, 'semester': semester_dict}), 201
    except Exception as e:
        print(f"❌ Erreur create_semester: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/admin/semesters/<int:semester_id>', methods=['PUT'])
@jwt_required()
def update_semester(semester_id):
    """Modifier un semestre"""
    try:
        user_id = int(get_jwt_identity())
        session = get_session()

        user = session.query(User).filter_by(id=user_id).first()
        if user.role != UserRole.ADMIN:
            session.close()
            return jsonify({'error': 'Accès non autorisé'}), 403

        semester = session.query(Semester).filter_by(id=semester_id).first()
        if not semester:
            session.close()
            return jsonify({'error': 'Semestre non trouvé'}), 404

        data = request.json

        if 'number' in data:
            semester.number = data['number']
        if 'name' in data:
            semester.name = data['name']
        if 'total_credits' in data:
            semester.total_credits = data['total_credits']
        if 'is_active' in data:
            semester.is_active = data['is_active']

        session.commit()
        semester_dict = semester.to_dict()
        session.close()

        return jsonify({'success': True, 'semester': semester_dict})
    except Exception as e:
        print(f"❌ Erreur update_semester: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/admin/semesters/<int:semester_id>', methods=['DELETE'])
@jwt_required()
def delete_semester(semester_id):
    """Supprimer un semestre"""
    try:
        user_id = int(get_jwt_identity())
        session = get_session()

        user = session.query(User).filter_by(id=user_id).first()
        if user.role != UserRole.ADMIN:
            session.close()
            return jsonify({'error': 'Accès non autorisé'}), 403

        semester = session.query(Semester).filter_by(id=semester_id).first()
        if not semester:
            session.close()
            return jsonify({'error': 'Semestre non trouvé'}), 404

        session.delete(semester)
        session.commit()
        session.close()

        return jsonify({'success': True, 'message': 'Semestre supprimé'})
    except Exception as e:
        print(f"❌ Erreur delete_semester: {e}")
        return jsonify({'error': str(e)}), 500

# ============================================================================
# ROUTES CRUD UEs (ADMIN ONLY)
# ============================================================================

@app.route('/api/admin/ues', methods=['POST'])
@jwt_required()
def create_ue():
    """Créer une UE"""
    try:
        user_id = int(get_jwt_identity())
        session = get_session()

        user = session.query(User).filter_by(id=user_id).first()
        if user.role != UserRole.ADMIN:
            session.close()
            return jsonify({'error': 'Accès non autorisé'}), 403

        data = request.json

        # Vérifier si le code existe déjà
        existing = session.query(UE).filter_by(code=data['code']).first()
        if existing:
            session.close()
            return jsonify({'error': 'Code UE déjà utilisé'}), 400

        semester = session.query(Semester).filter_by(id=data['semester_id']).first()
        if not semester:
            session.close()
            return jsonify({'error': 'Semestre non trouvé'}), 404

        ue = UE(
            semester_id=data['semester_id'],
            code=data['code'],
            name=data['name'],
            credits=data.get('credits', 6)
        )

        session.add(ue)
        session.commit()
        ue_dict = ue.to_dict()
        session.close()

        return jsonify({'success': True, 'ue': ue_dict}), 201
    except Exception as e:
        print(f"❌ Erreur create_ue: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/admin/ues/<int:ue_id>', methods=['PUT'])
@jwt_required()
def update_ue(ue_id):
    """Modifier une UE"""
    try:
        user_id = int(get_jwt_identity())
        session = get_session()

        user = session.query(User).filter_by(id=user_id).first()
        if user.role != UserRole.ADMIN:
            session.close()
            return jsonify({'error': 'Accès non autorisé'}), 403

        ue = session.query(UE).filter_by(id=ue_id).first()
        if not ue:
            session.close()
            return jsonify({'error': 'UE non trouvée'}), 404

        data = request.json

        if 'code' in data and data['code'] != ue.code:
            existing = session.query(UE).filter_by(code=data['code']).first()
            if existing:
                session.close()
                return jsonify({'error': 'Code déjà utilisé'}), 400
            ue.code = data['code']

        if 'name' in data:
            ue.name = data['name']
        if 'credits' in data:
            ue.credits = data['credits']
        if 'is_active' in data:
            ue.is_active = data['is_active']

        session.commit()
        ue_dict = ue.to_dict()
        session.close()

        return jsonify({'success': True, 'ue': ue_dict})
    except Exception as e:
        print(f"❌ Erreur update_ue: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/admin/ues/<int:ue_id>', methods=['DELETE'])
@jwt_required()
def delete_ue(ue_id):
    """Supprimer une UE"""
    try:
        user_id = int(get_jwt_identity())
        session = get_session()

        user = session.query(User).filter_by(id=user_id).first()
        if user.role != UserRole.ADMIN:
            session.close()
            return jsonify({'error': 'Accès non autorisé'}), 403

        ue = session.query(UE).filter_by(id=ue_id).first()
        if not ue:
            session.close()
            return jsonify({'error': 'UE non trouvée'}), 404

        session.delete(ue)
        session.commit()
        session.close()

        return jsonify({'success': True, 'message': 'UE supprimée'})
    except Exception as e:
        print(f"❌ Erreur delete_ue: {e}")
        return jsonify({'error': str(e)}), 500

# ============================================================================
# ROUTES CRUD ECs (ADMIN ONLY)
# ============================================================================

@app.route('/api/admin/ecs', methods=['POST'])
@jwt_required()
def create_ec():
    """Créer un EC"""
    try:
        user_id = int(get_jwt_identity())
        session = get_session()

        user = session.query(User).filter_by(id=user_id).first()
        if user.role != UserRole.ADMIN:
            session.close()
            return jsonify({'error': 'Accès non autorisé'}), 403

        data = request.json

        # Vérifier si le code existe déjà
        existing = session.query(EC).filter_by(code=data['code']).first()
        if existing:
            session.close()
            return jsonify({'error': 'Code EC déjà utilisé'}), 400

        ue = session.query(UE).filter_by(id=data['ue_id']).first()
        if not ue:
            session.close()
            return jsonify({'error': 'UE non trouvée'}), 404

        ec = EC(
            ue_id=data['ue_id'],
            code=data['code'],
            name=data['name'],
            cm=data.get('cm', 0),
            td=data.get('td', 0),
            tp=data.get('tp', 0),
            tpe=data.get('tpe', 0),
            vht=data.get('vht', 0),
            coefficient=data.get('coefficient', 1)
        )

        session.add(ec)
        session.commit()
        ec_dict = ec.to_dict()
        session.close()

        return jsonify({'success': True, 'ec': ec_dict}), 201
    except Exception as e:
        print(f"❌ Erreur create_ec: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/admin/ecs/<int:ec_id>', methods=['PUT'])
@jwt_required()
def update_ec(ec_id):
    """Modifier un EC"""
    try:
        user_id = int(get_jwt_identity())
        session = get_session()

        user = session.query(User).filter_by(id=user_id).first()
        if user.role != UserRole.ADMIN:
            session.close()
            return jsonify({'error': 'Accès non autorisé'}), 403

        ec = session.query(EC).filter_by(id=ec_id).first()
        if not ec:
            session.close()
            return jsonify({'error': 'EC non trouvé'}), 404

        data = request.json

        if 'code' in data and data['code'] != ec.code:
            existing = session.query(EC).filter_by(code=data['code']).first()
            if existing:
                session.close()
                return jsonify({'error': 'Code déjà utilisé'}), 400
            ec.code = data['code']

        if 'name' in data:
            ec.name = data['name']
        if 'cm' in data:
            ec.cm = data['cm']
        if 'td' in data:
            ec.td = data['td']
        if 'tp' in data:
            ec.tp = data['tp']
        if 'tpe' in data:
            ec.tpe = data['tpe']
        if 'vht' in data:
            ec.vht = data['vht']
        if 'coefficient' in data:
            ec.coefficient = data['coefficient']
        if 'is_active' in data:
            ec.is_active = data['is_active']

        session.commit()
        ec_dict = ec.to_dict()
        session.close()

        return jsonify({'success': True, 'ec': ec_dict})
    except Exception as e:
        print(f"❌ Erreur update_ec: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/admin/ecs/<int:ec_id>', methods=['DELETE'])
@jwt_required()
def delete_ec(ec_id):
    """Supprimer un EC"""
    try:
        user_id = int(get_jwt_identity())
        session = get_session()

        user = session.query(User).filter_by(id=user_id).first()
        if user.role != UserRole.ADMIN:
            session.close()
            return jsonify({'error': 'Accès non autorisé'}), 403

        ec = session.query(EC).filter_by(id=ec_id).first()
        if not ec:
            session.close()
            return jsonify({'error': 'EC non trouvé'}), 404

        session.delete(ec)
        session.commit()
        session.close()

        return jsonify({'success': True, 'message': 'EC supprimé'})
    except Exception as e:
        print(f"❌ Erreur delete_ec: {e}")
        return jsonify({'error': str(e)}), 500

# ============================================================================
# NOUVEAU : ROUTES AFFECTATION EC-PROFESSEUR (ADMIN ONLY)
# ============================================================================

@app.route('/api/admin/ec_assignments', methods=['POST'])
@jwt_required()
def assign_ec_to_professor():
    """Affecter un EC à un professeur - Refuse si déjà affecté"""
    try:
        user_id = int(get_jwt_identity())
        session = get_session()

        user = session.query(User).filter_by(id=user_id).first()
        if user.role != UserRole.ADMIN:
            session.close()
            return jsonify({'error': 'Accès non autorisé'}), 403

        data = request.json
        ec_id = data.get('ec_id')
        professor_id = data.get('professor_id')

        if not ec_id or not professor_id:
            session.close()
            return jsonify({'error': 'EC et professeur requis'}), 400

        ec = session.query(EC).filter_by(id=ec_id).first()
        if not ec:
            session.close()
            return jsonify({'error': 'EC non trouvé'}), 404

        professor = session.query(User).filter_by(id=professor_id, role=UserRole.PROFESSOR).first()
        if not professor:
            session.close()
            return jsonify({'error': 'Professeur non trouvé'}), 404

        # Vérifier si déjà affecté
        existing_assignment = session.query(ECAssignment).filter_by(ec_id=ec_id).first()
        if existing_assignment:
            session.close()
            return jsonify({'error': 'Cet EC est déjà affecté à un professeur'}), 400

        assignment = ECAssignment(
            ec_id=ec_id,
            professor_id=professor_id
        )

        session.add(assignment)
        session.commit()
        session.close()

        return jsonify({'success': True, 'message': 'EC affecté avec succès'}), 201
    except Exception as e:
        print(f"❌ Erreur assign_ec_to_professor: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/admin/ecs/<int:ec_id>/assign', methods=['POST'])
@jwt_required()
def assign_ec_by_id(ec_id):
    """Affecter un EC à un professeur par ID EC (endpoint alternatif pour le frontend)"""
    try:
        user_id = int(get_jwt_identity())
        session = get_session()

        user = session.query(User).filter_by(id=user_id).first()
        if user.role != UserRole.ADMIN:
            session.close()
            return jsonify({'error': 'Accès non autorisé'}), 403

        data = request.json
        professor_id = data.get('professor_id')

        if not professor_id:
            session.close()
            return jsonify({'error': 'Professeur requis'}), 400

        ec = session.query(EC).filter_by(id=ec_id).first()
        if not ec:
            session.close()
            return jsonify({'error': 'EC non trouvé'}), 404

        professor = session.query(User).filter_by(id=professor_id, role=UserRole.PROFESSOR).first()
        if not professor:
            session.close()
            return jsonify({'error': 'Professeur non trouvé'}), 404

        # Vérifier si déjà affecté
        existing_assignment = session.query(ECAssignment).filter_by(ec_id=ec_id).first()
        if existing_assignment:
            existing_assignment.professor_id = professor_id
            session.commit()
            session.close()
            return jsonify({'success': True, 'message': 'Affectation mise à jour'}), 200

        assignment = ECAssignment(
            ec_id=ec_id,
            professor_id=professor_id
        )

        session.add(assignment)
        session.commit()
        session.close()

        return jsonify({'success': True, 'message': 'EC affecté avec succès'}), 201
    except Exception as e:
        print(f"❌ Erreur assign_ec_by_id: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/admin/ec_assignments/<int:assignment_id>', methods=['DELETE'])
@jwt_required()
def remove_ec_assignment(assignment_id):
    """Retirer l'affectation d'un EC"""
    try:
        user_id = int(get_jwt_identity())
        session = get_session()

        user = session.query(User).filter_by(id=user_id).first()
        if user.role != UserRole.ADMIN:
            session.close()
            return jsonify({'error': 'Accès non autorisé'}), 403

        assignment = session.query(ECAssignment).filter_by(id=assignment_id).first()
        if not assignment:
            session.close()
            return jsonify({'error': 'Affectation non trouvée'}), 404

        session.delete(assignment)
        session.commit()
        session.close()

        return jsonify({'success': True, 'message': 'Affectation supprimée'})
    except Exception as e:
        print(f"❌ Erreur remove_ec_assignment: {e}")
        return jsonify({'error': str(e)}), 500

# ============================================================================
# NOUVEAU : ROUTES INSCRIPTION ÉTUDIANT-UE (ADMIN ONLY)
# ============================================================================

@app.route('/api/admin/student_enrollments', methods=['POST'])
@jwt_required()
def enroll_student_to_ue():
    """Inscrire un étudiant à une UE"""
    try:
        user_id = int(get_jwt_identity())
        session = get_session()

        user = session.query(User).filter_by(id=user_id).first()
        if user.role != UserRole.ADMIN:
            session.close()
            return jsonify({'error': 'Accès non autorisé'}), 403

        data = request.json
        student_id = data.get('student_id')
        ue_id = data.get('ue_id')

        if not student_id or not ue_id:
            session.close()
            return jsonify({'error': 'Étudiant et UE requis'}), 400

        student = session.query(User).filter_by(id=student_id, role=UserRole.STUDENT).first()
        if not student:
            session.close()
            return jsonify({'error': 'Étudiant non trouvé'}), 404

        ue = session.query(UE).filter_by(id=ue_id).first()
        if not ue:
            session.close()
            return jsonify({'error': 'UE non trouvée'}), 404

        # Vérifier si déjà inscrit
        existing_enrollment = session.query(StudentUEEnrollment).filter_by(student_id=student_id, ue_id=ue_id).first()
        if existing_enrollment:
            session.close()
            return jsonify({'error': 'Étudiant déjà inscrit à cette UE'}), 400

        enrollment = StudentUEEnrollment(
            student_id=student_id,
            ue_id=ue_id
        )

        session.add(enrollment)
        session.commit()
        session.close()

        return jsonify({'success': True, 'message': 'Étudiant inscrit avec succès'}), 201
    except Exception as e:
        print(f"❌ Erreur enroll_student_to_ue: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/admin/students/<int:student_id>/enroll', methods=['POST'])
@jwt_required()
def enroll_student_by_id(student_id):
    """Inscrire un étudiant à une UE par ID (endpoint alternatif pour le frontend)"""
    try:
        user_id = int(get_jwt_identity())
        session = get_session()

        user = session.query(User).filter_by(id=user_id).first()
        if user.role != UserRole.ADMIN:
            session.close()
            return jsonify({'error': 'Accès non autorisé'}), 403

        data = request.json
        ue_id = data.get('ue_id')

        if not ue_id:
            session.close()
            return jsonify({'error': 'UE requis'}), 400

        student = session.query(User).filter_by(id=student_id, role=UserRole.STUDENT).first()
        if not student:
            session.close()
            return jsonify({'error': 'Étudiant non trouvé'}), 404

        ue = session.query(UE).filter_by(id=ue_id).first()
        if not ue:
            session.close()
            return jsonify({'error': 'UE non trouvée'}), 404

        # Vérifier si déjà inscrit
        existing_enrollment = session.query(StudentUEEnrollment).filter_by(student_id=student_id, ue_id=ue_id).first()
        if existing_enrollment:
            session.close()
            return jsonify({'error': 'Étudiant déjà inscrit à cette UE'}), 400

        enrollment = StudentUEEnrollment(
            student_id=student_id,
            ue_id=ue_id
        )

        session.add(enrollment)
        session.commit()
        session.close()

        return jsonify({'success': True, 'message': 'Étudiant inscrit avec succès'}), 201
    except Exception as e:
        print(f"❌ Erreur enroll_student_by_id: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/admin/student_enrollments/<int:enrollment_id>', methods=['DELETE'])
@jwt_required()
def remove_student_enrollment(enrollment_id):
    """Retirer l'inscription d'un étudiant à une UE"""
    try:
        user_id = int(get_jwt_identity())
        session = get_session()

        user = session.query(User).filter_by(id=user_id).first()
        if user.role != UserRole.ADMIN:
            session.close()
            return jsonify({'error': 'Accès non autorisé'}), 403

        enrollment = session.query(StudentUEEnrollment).filter_by(id=enrollment_id).first()
        if not enrollment:
            session.close()
            return jsonify({'error': 'Inscription non trouvée'}), 404

        session.delete(enrollment)
        session.commit()
        session.close()

        return jsonify({'success': True, 'message': 'Inscription supprimée'})
    except Exception as e:
        print(f"❌ Erreur remove_student_enrollment: {e}")
        return jsonify({'error': str(e)}), 500

# ============================================================================
# ROUTES ADMIN - Dashboard et Utilisateurs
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

        total_users = session.query(User).count()
        total_students = session.query(User).filter_by(role=UserRole.STUDENT).count()
        total_professors = session.query(User).filter_by(role=UserRole.PROFESSOR).count()
        total_subjects = session.query(Subject).count()
        total_papers = session.query(StudentPaper).count()
        pending_reclamations = session.query(Reclamation).filter_by(status=ReclamationStatus.PENDING).count()
        total_corrected_papers = session.query(StudentPaper).filter(StudentPaper.corrected_at != None).count()

        dashboard_data = {
            'total_users': total_users,
            'total_students': total_students,
            'total_professors': total_professors,
            'total_subjects': total_subjects,
            'total_papers': total_papers,
            'pending_reclamations': pending_reclamations,
            'total_corrected_papers': total_corrected_papers
        }

        session.close()
        return jsonify(dashboard_data)
    except Exception as e:
        print(f"❌ Erreur admin_dashboard: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/admin/corrected_papers', methods=['GET'])
@jwt_required()
def admin_corrected_papers():
    """Renvoie la liste des copies corrigées récentes (ADMIN ONLY)"""
    try:
        user_id = int(get_jwt_identity())
        session = get_session()

        user = session.query(User).filter_by(id=user_id).first()
        if not user or user.role != UserRole.ADMIN:
            session.close()
            return jsonify({'error': 'Accès non autorisé'}), 403

        papers = session.query(StudentPaper).options(
            joinedload(StudentPaper.student),
            joinedload(StudentPaper.subject)
        ).filter(StudentPaper.corrected_at != None).order_by(StudentPaper.corrected_at.desc()).limit(50).all()

        papers_list = []
        for p in papers:
            papers_list.append({
                'id': p.id,
                'student_name': p.student.full_name if p.student else 'Inconnu',
                'student_email': p.student.email if p.student else 'N/A',
                'subject_title': p.subject.title if p.subject else 'N/A',
                'score': p.score,
                'corrected_at': p.corrected_at.isoformat() if p.corrected_at else None,
                'filename': p.filename
            })

        session.close()
        return jsonify({'papers': papers_list})
    except Exception as e:
        print(f"❌ Erreur admin_corrected_papers: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/admin/users', methods=['GET'])
@jwt_required()
def get_all_users():
    """Liste tous les utilisateurs - ADMIN ONLY"""
    try:
        user_id = int(get_jwt_identity())
        session = get_session()

        user = session.query(User).filter_by(id=user_id).first()
        if not user or user.role != UserRole.ADMIN:
            session.close()
            return jsonify({'error': 'Acces non autorise'}), 403

        users = session.query(User).order_by(User.created_at.desc()).all()
        users_list = [u.to_dict() for u in users]
        session.close()

        return jsonify(users_list)
    except Exception as e:
        print(f'Erreur get_all_users: {e}')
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

        # Envoyer email avec identifiants
        try:
            email_sent = send_account_created_email(
                user_email=data['email'],
                user_name=data['full_name'],
                role=data.get('role', 'student'),
                temp_password=data['password']
            )
            if email_sent:
                print(f"✅ Email envoyé avec succès à {data['email']}")
            else:
                print(f"⚠️ Échec envoi email à {data['email']}")
        except Exception as email_error:
            print(f"⚠️ Erreur envoi email: {email_error}")

        session.close()

        return jsonify({'success': True, 'message': 'Utilisateur créé avec succès', 'user': user_dict}), 201
    except Exception as e:
        print(f"❌ Erreur create_user: {e}")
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
        print(f"❌ Erreur update_user: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/admin/users/<int:target_user_id>', methods=['DELETE'])
@jwt_required()
def delete_user(target_user_id):
    """✅ CORRECTION FINALE: Supprimer utilisateur avec TOUTES les dépendances CASCADE"""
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

        # ✅ ORDRE CORRECT: Réclamations → Historique → Copies → Sujets → User

        # 1. Récupérer les IDs des copies de l'étudiant
        papers_ids = [p.id for p in session.query(StudentPaper).filter_by(student_id=target_user_id).all()]

        if papers_ids:
            from sqlalchemy import or_

            # 2. Supprimer TOUTES les réclamations liées à ces copies
            session.query(Reclamation).filter(
                or_(
                    Reclamation.paper_id.in_(papers_ids),
                    Reclamation.student_id == target_user_id
                )
            ).delete(synchronize_session=False)

            # 3. ✅ NOUVEAU: Supprimer l'historique de correction lié à ces copies
            session.query(CorrectionHistory).filter(
                CorrectionHistory.paper_id.in_(papers_ids)
            ).delete(synchronize_session=False)
        else:
            # Supprimer les réclamations de l'étudiant même s'il n'a pas de copies
            session.query(Reclamation).filter_by(student_id=target_user_id).delete()

        # 4. Mettre à NULL responded_by_id dans les réclamations répondues par cet utilisateur
        reclamations_responded = session.query(Reclamation).filter_by(responded_by_id=target_user_id).all()
        for reclamation in reclamations_responded:
            reclamation.responded_by_id = None

        # 5. ✅ NOUVEAU: Mettre à NULL corrector_id dans l'historique
        histories_corrected = session.query(CorrectionHistory).filter_by(corrector_id=target_user_id).all()
        for history in histories_corrected:
            history.corrector_id = None

        # 6. Maintenant supprimer les copies de l'étudiant
        session.query(StudentPaper).filter_by(student_id=target_user_id).delete()

        # 7. Mettre à NULL corrected_by_id dans les copies corrigées par cet utilisateur
        papers_corrected = session.query(StudentPaper).filter_by(corrected_by_id=target_user_id).all()
        for paper in papers_corrected:
            paper.corrected_by_id = None

        # 8. Supprimer les sujets créés par l'utilisateur
        session.query(Subject).filter_by(creator_id=target_user_id).delete()

        # Nouveau: Supprimer les affectations EC pour professeurs
        session.query(ECAssignment).filter_by(professor_id=target_user_id).delete()

        # Nouveau: Supprimer les inscriptions UE pour étudiants
        session.query(StudentUEEnrollment).filter_by(student_id=target_user_id).delete()

        # 9. Enfin, supprimer l'utilisateur
        session.delete(user)
        session.commit()
        session.close()

        return jsonify({'success': True, 'message': 'Utilisateur supprimé avec succès'})
    except Exception as e:
        print(f"❌ Erreur delete_user: {e}")
        import traceback
        traceback.print_exc()
        session.rollback()
        session.close()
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
        print(f"❌ Erreur get_students_list: {e}")
        return jsonify({'error': str(e)}), 500

# ============================================================================
# ROUTES SUJETS
# ============================================================================

@app.route('/api/subjects', methods=['GET'])
@jwt_required()
def get_subjects():
    """Récupérer les sujets - FILTRÉS par professeur"""
    try:
        user_id = int(get_jwt_identity())
        session = get_session()

        user = session.query(User).filter_by(id=user_id).first()

        query = session.query(Subject).options(
            joinedload(Subject.ec).joinedload(EC.ue),
            joinedload(Subject.creator)
        )

        if user.role == UserRole.STUDENT:
            subjects = query.filter_by(is_active=True).order_by(desc(Subject.created_at)).all()
        elif user.role == UserRole.PROFESSOR:
            # Montrer uniquement les sujets créés par ce professeur
            subjects = query.filter(Subject.creator_id == user_id).order_by(desc(Subject.created_at)).all()
        else:
            subjects = query.order_by(desc(Subject.created_at)).all()

        subjects_list = [subject.to_dict() for subject in subjects]
        session.close()
        return jsonify(subjects_list)
    except Exception as e:
        print(f"❌ Erreur get_subjects: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/subjects/<int:subject_id>', methods=['GET'])
@jwt_required()
def get_subject(subject_id):
    try:
        user_id = int(get_jwt_identity())
        session = get_session()

        subject = session.query(Subject).options(
            joinedload(Subject.ec).joinedload(EC.ue),
            joinedload(Subject.creator)
        ).filter_by(id=subject_id).first()

        if not subject:
            session.close()
            return jsonify({'error': 'Sujet non trouvé'}), 404

        user = session.query(User).filter_by(id=user_id).first()

        if user.role == UserRole.PROFESSOR and subject.creator_id != user_id:
            session.close()
            return jsonify({'error': 'Accès non autorisé'}), 403

        subject_dict = subject.to_dict()
        session.close()
        return jsonify(subject_dict)
    except Exception as e:
        print(f"❌ Erreur get_subject: {e}")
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
        print(f"❌ Erreur delete_subject: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/subjects/upload', methods=['POST'])
@jwt_required()
def upload_subject():
    """Créer un sujet - maintenant lié à un EC - Amélioré : Vérifier affectation pour prof"""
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
        ec_id = request.form.get('ec_id')

        if file.filename == '':
            session.close()
            return jsonify({'error': 'Aucun fichier sélectionné'}), 400

        if not allowed_file(file.filename):
            session.close()
            return jsonify({'error': 'Type de fichier non autorisé. Utilisez PDF, DOCX ou TXT'}), 400

        # Amélioré : Vérifier si prof a droit à cet EC
        if ec_id and user.role == UserRole.PROFESSOR:
            assignment = session.query(ECAssignment).filter_by(ec_id=ec_id, professor_id=user_id).first()
            if not assignment:
                session.close()
                return jsonify({'error': 'Vous n\'êtes pas responsable de cet EC'}), 403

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
            ec_id=int(ec_id) if ec_id else None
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
        print(f"❌ Erreur upload_subject: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500

# ============================================================================
# ROUTES CORRECTION DE COPIES
# ============================================================================

@app.route('/api/papers/upload', methods=['POST'])
@jwt_required()
def upload_paper():
    """Upload et correction de copie avec hash + email - Amélioré : Liée à EC via subject, fenêtre réclamation"""
    try:
        from utils import calculate_file_hash, extract_student_name_from_content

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

        if user.role == UserRole.PROFESSOR and subject.creator_id != user_id:
            session.close()
            return jsonify({'error': 'Vous ne pouvez corriger que vos propres sujets'}), 403

        # ✅ MATCHING INTELLIGENT OBLIGATOIRE
        if student_name and not student_id:
            from utils import match_student_by_name

            # Essayer de matcher avec un étudiant existant
            matched_student = match_student_by_name(student_name, session)

            if matched_student:
                student_id = matched_student.id
                print(f"✅ Étudiant matché: {matched_student.full_name} ({matched_student.email})")
            else:
                # Si aucun match, rejeter la copie avec message clair
                session.close()
                return jsonify({
                    'error': f'Étudiant "{student_name}" non trouvé dans le système',
                    "suggestion": "Veuillez creer cet etudiant via interface Admin",
                    'extracted_name': student_name
                }), 404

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

        # ✅ CALCUL HASH POUR DÉTECTION DOUBLONS
        file_hash = calculate_file_hash(filepath)

        if file_hash:
            # Vérifier si ce fichier a déjà été uploadé
            existing_paper = session.query(StudentPaper).filter_by(file_hash=file_hash).first()
            if existing_paper:
                os.remove(filepath) # Supprimer le fichier dupliqué
                session.close()
                return jsonify({
                    'error': 'Cette copie a déjà été corrigée',
                    'duplicate': True,
                    'existing_paper_id': existing_paper.id,
                    'student_name': existing_paper.student.full_name if existing_paper.student else 'Inconnu',
                    'score': existing_paper.score
                }), 400

        paper_content = extract_text_from_file(filepath)

        if not paper_content:
            os.remove(filepath)
            session.close()
            return jsonify({'error': 'Impossible d\'extraire le texte du fichier'}), 400

        # ✅ EXTRACTION NOM ÉTUDIANT
        extracted_name = extract_student_name_from_content(paper_content)

        # ✅ MATCHING AUTOMATIQUE SI NOM EXTRAIT
        if extracted_name and not student_id:
            from utils import match_student_by_name
            matched_student = match_student_by_name(extracted_name, session)

            if matched_student:
                student_id = matched_student.id
                print(f"✅ Étudiant auto-matché via extraction: {matched_student.full_name} ({matched_student.email})")
            else:
                print(f"⚠️ Nom extrait '{extracted_name}' non matché - copie rejetée")
                os.remove(filepath)
                session.close()
                return jsonify({
                    'error': f'Étudiant "{extracted_name}" non trouvé',
                    'suggestion': 'Créez d\'abord cet étudiant via Admin -> Utilisateurs',
                    'extracted_name': extracted_name
                }), 404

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

        corrected_at = datetime.utcnow()
        new_paper = StudentPaper(
            subject_id=subject_id,
            student_id=student_id,
            content=paper_content,
            grade=result,
            score=score,
            filename=filename,
            file_hash=file_hash,
            extracted_student_name=extracted_name,
            corrected_by_id=user_id if user.role in [UserRole.PROFESSOR, UserRole.ADMIN] else None,
            corrected_at=corrected_at,
            reclamation_window_end=corrected_at + timedelta(days=7)  # Nouveau: Fenêtre de 7 jours
        )

        session.add(new_paper)
        session.commit()

        # ✅ ENVOI EMAIL AUTOMATIQUE APRÈS CORRECTION AVEC PDF EN PIÈCE JOINTE
        try:
            student_obj = session.query(User).filter_by(id=student_id).first()
            if student_obj and student_obj.email and '@temp.edu' not in student_obj.email:
                # Générer PDF de la copie corrigée
                paper_data = {
                    'student_name': student_obj.full_name,
                    'subject_title': subject.title,
                    'score': score,
                    'grade': result,
                    'corrected_at': corrected_at.isoformat()
                }
                pdf_path = f"exports/copie_{new_paper.id}.pdf"
                generate_corrected_paper_pdf(paper_data, pdf_path)

                # Envoi email avec PDF attaché
                attachments = [{'filename': f'copie_{new_paper.id}.pdf', 'path': pdf_path}]
                email_sent = send_paper_corrected_email(
                    student_email=student_obj.email,
                    student_name=student_obj.full_name,
                    subject_title=subject.title,
                    score=score,
                    paper_id=new_paper.id,
                    attachments=attachments  # Nouveau: Pièce jointe
                )
                if email_sent:
                    new_paper.email_sent = True
                    session.commit()
                    print(f"✅ Email avec PDF envoyé à {student_obj.email}")
                else:
                    print(f"⚠️ Échec envoi email à {student_obj.email}")
                # Supprimer PDF temporaire si besoin
                os.remove(pdf_path)
        except Exception as email_error:
            print(f"⚠️ Erreur envoi email: {email_error}")

        paper_dict = new_paper.to_dict()
        session.close()

        return jsonify({
            'success': True,
            'paper': paper_dict,
            'duplicate_check': 'passed',
            'extracted_name': extracted_name,
            'email_sent': new_paper.email_sent
        })

    except Exception as e:
        print(f"❌ Erreur upload_paper: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500


@app.route('/api/papers/upload-batch', methods=['POST'])
@jwt_required()
def upload_papers_batch():
    """Correction en lot avec accès dossier - Amélioré : Fenêtre réclamation, PDF en email"""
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

                # Calculer hash pour éviter doublons
                file_hash = calculate_file_hash(filepath)
                if file_hash:
                    existing = session.query(StudentPaper).filter_by(file_hash=file_hash).first()
                    if existing:
                        # Fichier déjà corrigé -> ignorer
                        os.remove(filepath)
                        results.append({
                            'filename': file.filename,
                            'student_name': existing.student.full_name if existing.student else 'Inconnu',
                            'score': existing.score,
                            'success': False,
                            'duplicate': True,
                            'message': 'Copie déjà corrigée (hash trouvé)'
                        })
                        continue

                paper_content = extract_text_from_file(filepath)

                if not paper_content:
                    os.remove(filepath)
                    errors.append(f"Fichier {idx+1}: Extraction impossible")
                    continue

                # Essayer d'abord d'extraire le nom depuis le contenu (meilleure précision)
                extracted_name = extract_student_name_from_content(paper_content)
                student = None
                student_name = None

                if extracted_name:
                    student = match_student_by_name(extracted_name, session)
                    student_name = extracted_name

                # Si pas de match via extraction, tenter via nom fichier
                if not student:
                    guessed_name = os.path.splitext(file.filename)[0].replace('copie_', '').replace('_', ' ').title()
                    student = match_student_by_name(guessed_name, session)
                    student_name = student_name or guessed_name

                # Si toujours pas de match, créer étudiant temporaire (adresse @temp.edu)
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

                # Préparer prompt et corriger
                user_message = f"""SUJET: {subject.content}
BARÈME: {subject.rubric}
COPIE: {paper_content}

RAPPEL: Termine par "Note totale: XX.XX/20" """

                result = call_claude(system_prompt, user_message, temperature=0.15)
                score = extract_score_from_correction(result)

                corrected_at = datetime.utcnow()
                new_paper = StudentPaper(
                    subject_id=subject_id,
                    student_id=student.id,
                    content=paper_content,
                    grade=result,
                    score=score,
                    filename=filename_saved,
                    file_hash=file_hash,
                    corrected_by_id=user_id,
                    corrected_at=corrected_at,
                    reclamation_window_end=corrected_at + timedelta(days=7)
                )

                session.add(new_paper)
                session.flush()  # Pour avoir l'ID

                # Envoi email avec PDF si adresse valide
                if student.email and '@temp.edu' not in student.email:
                    paper_data = {
                        'student_name': student.full_name,
                        'subject_title': subject.title,
                        'score': score,
                        'grade': result,
                        'corrected_at': corrected_at.isoformat()
                    }
                    pdf_path = f"exports/copie_{new_paper.id}.pdf"
                    generate_corrected_paper_pdf(paper_data, pdf_path)

                    attachments = [{'filename': f'copie_{new_paper.id}.pdf', 'path': pdf_path}]
                    email_sent = send_paper_corrected_email(
                        student_email=student.email,
                        student_name=student.full_name,
                        subject_title=subject.title,
                        score=score,
                        paper_id=new_paper.id,
                        attachments=attachments
                    )
                    if email_sent:
                        new_paper.email_sent = True
                    os.remove(pdf_path)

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
        print(f"❌ Erreur batch: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500

@app.route('/api/papers/subject/<int:subject_id>', methods=['GET'])
@jwt_required()
def get_papers_by_subject(subject_id):
    """Récupérer les copies d'un sujet"""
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

        if user.role == UserRole.PROFESSOR and subject.creator_id != user_id:
            session.close()
            return jsonify({'error': 'Vous ne pouvez voir que les copies de vos propres sujets'}), 403

        papers = session.query(StudentPaper).options(
            joinedload(StudentPaper.student)
        ).filter_by(subject_id=subject_id).all()

        papers_list = []
        for paper in papers:
            papers_list.append({
                'id': paper.id,
                'student_id': paper.student_id,
                'student_name': paper.student.full_name if paper.student else 'Inconnu',
                'student_email': paper.student.email if paper.student else 'N/A',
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
        print(f"❌ Erreur get_papers_by_subject: {e}")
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

        paper = session.query(StudentPaper).options(
            joinedload(StudentPaper.subject),
            joinedload(StudentPaper.student)
        ).filter_by(id=paper_id).first()

        if not paper:
            session.close()
            return jsonify({'error': 'Copie non trouvée'}), 404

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
        print(f"❌ Erreur get_paper_detail: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500

# ============================================================================
# ROUTES STATISTIQUES
# ============================================================================

@app.route('/api/statistics/<int:subject_id>', methods=['GET'])
@jwt_required()
def get_subject_statistics(subject_id):
    """Statistiques d'un sujet"""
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

        if user.role == UserRole.PROFESSOR and subject.creator_id != user_id:
            session.close()
            return jsonify({'error': 'Vous ne pouvez voir que les statistiques de vos propres sujets'}), 403

        papers = session.query(StudentPaper).options(
            joinedload(StudentPaper.student)
        ).filter_by(subject_id=subject_id).all()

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
                'scoreDistribution': {'0-5': 0, '5-10': 0, '10-15': 0, '15-20': 0},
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
                'scoreDistribution': {'0-5': 0, '5-10': 0, '10-15': 0, '15-20': 0},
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
            papers_details.append({
                'id': paper.id,
                'student_name': paper.student.full_name if paper.student else 'Inconnu',
                'student_email': paper.student.email if paper.student else 'N/A',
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
        print(f"❌ Erreur get_subject_statistics: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500

# ============================================================================
# ROUTES RÉCLAMATIONS - Amélioré : Limite 1 semaine, traitement IA
# ============================================================================

@app.route('/api/reclamations', methods=['GET'])
@jwt_required()
def get_reclamations():
    try:
        user_id = int(get_jwt_identity())
        session = get_session()

        user = session.query(User).filter_by(id=user_id).first()

        query = session.query(Reclamation).options(
            joinedload(Reclamation.student),
            joinedload(Reclamation.paper).joinedload(StudentPaper.subject)
        )

        if user.role == UserRole.STUDENT:
            reclamations = query.filter_by(student_id=user_id).order_by(desc(Reclamation.created_at)).all()
        else:
            reclamations = query.order_by(desc(Reclamation.created_at)).all()

        reclamations_list = []
        for r in reclamations:
            reclamations_list.append({
                'id': r.id,
                'paper_id': r.paper_id,
                'student_id': r.student_id,
                'student_name': r.student.full_name if r.student else 'Inconnu',
                'subject_title': r.paper.subject.title if r.paper and r.paper.subject else 'Sujet supprimé',
                'reason': r.reason,
                'status': r.status.value,
                'response': r.response,
                'ia_decision': r.ia_decision,
                'ia_proposed_status': r.ia_proposed_status,
                'ia_proposed_score': r.ia_proposed_score,
                'ia_proposed_grade': r.ia_proposed_grade,
                'ia_proposed_reason': r.ia_proposed_reason,
                'ia_processed_at': r.ia_processed_at.isoformat() if r.ia_processed_at else None,
                'responded_by_id': r.responded_by_id,
                'responder_name': r.responder.full_name if r.responder else None,
                'created_at': r.created_at.isoformat() if r.created_at else None,
                'updated_at': r.updated_at.isoformat() if r.updated_at else None
            })

        session.close()
        return jsonify(reclamations_list)
    except Exception as e:
        print(f"❌ Erreur get_reclamations: {e}")
        import traceback
        traceback.print_exc()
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

        # Nouveau : Vérifier fenêtre de réclamation (1 semaine)
        if paper.reclamation_window_end < datetime.utcnow():
            session.close()
            return jsonify({'error': 'Période de réclamation expirée (7 jours après correction)'}), 400

        existing = session.query(Reclamation).filter_by(paper_id=paper_id, status=ReclamationStatus.PENDING).first()
        if existing:
            session.close()
            return jsonify({'error': 'Une réclamation est déjà en cours'}), 400

        reclamation = Reclamation(paper_id=paper_id, student_id=user_id, reason=reason)
        session.add(reclamation)
        session.commit()

        reclamation_dict = {
            'id': reclamation.id,
            'paper_id': reclamation.paper_id,
            'student_id': reclamation.student_id,
            'reason': reclamation.reason,
            'status': reclamation.status.value,
            'created_at': reclamation.created_at.isoformat() if reclamation.created_at else None
        }
        session.close()

        return jsonify({'success': True, 'reclamation': reclamation_dict}), 201
    except Exception as e:
        print(f"❌ Erreur create_reclamation: {e}")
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

        reclamation_dict = {
            'id': reclamation.id,
            'status': reclamation.status.value,
            'response': reclamation.response,
            'updated_at': reclamation.updated_at.isoformat() if reclamation.updated_at else None
        }
        session.close()

        return jsonify({'success': True, 'reclamation': reclamation_dict})
    except Exception as e:
        print(f"❌ Erreur respond_reclamation: {e}")
        return jsonify({'error': str(e)}), 500

# NOUVEAU : Traitement IA des réclamations
@app.route('/api/reclamations/<int:reclamation_id>/process_ia', methods=['POST'])
@jwt_required()
def process_reclamation_ia(reclamation_id):
    """Traiter une réclamation avec IA - Accepter/Rejeter + Recalcul note si acceptée"""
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

        if reclamation.status != ReclamationStatus.PENDING:
            session.close()
            return jsonify({'error': 'Réclamation déjà traitée'}), 400

        paper = reclamation.paper
        subject = paper.subject

        system_prompt = """Tu es un arbitre impartial pour les réclamations de notes d'examen.

Analyse la réclamation de l'étudiant, la copie originale, la correction originale et le barème.
Décide si la réclamation est valide.

Format de sortie OBLIGATOIRE:
=== DÉCISION ===
[RESOLVED ou REJECTED]

=== RAISON ===
[Explication détaillée]

=== NOUVELLE NOTE ===
Si RESOLVED: XX.XX/20
Si REJECTED: Note originale inchangée

=== NOUVELLE CORRECTION ===
Si RESOLVED: Correction révisée complète
Si REJECTED: Correction originale inchangée"""

        user_message = f"""SUJET: {subject.content}

BARÈME: {subject.rubric}

COPIE ÉTUDIANT: {paper.content}

CORRECTION ORIGINALE: {paper.grade} (Note: {paper.score}/20)

RÉCLAMATION ÉTUDIANT: {reclamation.reason}

Analyse et décide."""

        ia_response = call_claude(system_prompt, user_message, temperature=0.1)

        # Extraire décision de l'IA
        decision_match = re.search(r'=== DÉCISION ===\n(RESOLVED|REJECTED)', ia_response)
        reason_match = re.search(r'=== RAISON ===\n(.*?)=== NOUVELLE NOTE ===', ia_response, re.DOTALL)
        new_score_match = re.search(r'=== NOUVELLE NOTE ===\n(.*?)=== NOUVELLE CORRECTION ===', ia_response, re.DOTALL)
        new_grade_match = re.search(r'=== NOUVELLE CORRECTION ===\n(.*)', ia_response, re.DOTALL)

        if not decision_match:
            session.close()
            return jsonify({'error': 'Réponse IA invalide'}), 500

        decision = decision_match.group(1)
        reason = reason_match.group(1).strip() if reason_match else ''
        new_grade = new_grade_match.group(1).strip() if new_grade_match else paper.grade

        new_score = paper.score
        if decision == 'RESOLVED' and new_score_match:
            new_score_str = new_score_match.group(1).strip()
            new_score = extract_score_from_correction(new_score_str)

        # Stocker la proposition de l'IA sans appliquer automatiquement la décision
        reclamation.ia_decision = ia_response
        reclamation.ia_proposed_status = 'resolved' if decision == 'RESOLVED' else 'rejected'
        reclamation.ia_proposed_reason = reason
        reclamation.ia_proposed_grade = new_grade if decision == 'RESOLVED' else None
        reclamation.ia_proposed_score = new_score if decision == 'RESOLVED' else paper.score
        reclamation.ia_processed_at = datetime.utcnow()
        # Ne change pas le statut (reste PENDING) — la décision finale doit être approuvée par un professeur
        reclamation.updated_at = datetime.utcnow()

        session.commit()
        session.close()

        return jsonify({'success': True, 'decision': decision, 'ia_response': ia_response})
    except Exception as e:
        print(f"❌ Erreur process_reclamation_ia: {e}")
        return jsonify({'error': str(e)}), 500

# ============================================================================
# ROUTES PROFESSEUR
# ============================================================================

# Endpoint: Appliquer la proposition IA (doit être approuvé par le professeur propriétaire du sujet)
@app.route('/api/reclamations/<int:reclamation_id>/apply_proposal', methods=['POST'])
@jwt_required()
def apply_ai_proposal(reclamation_id):
    try:
        user_id = int(get_jwt_identity())
        session = get_session()

        user = session.query(User).filter_by(id=user_id).first()
        reclamation = session.query(Reclamation).options(joinedload(Reclamation.paper).joinedload(StudentPaper.subject)).filter_by(id=reclamation_id).first()
        if not reclamation:
            session.close()
            return jsonify({'error': 'Réclamation introuvable'}), 404

        paper = reclamation.paper
        subject = paper.subject

        # Permissions: admin or professeur propriétaire du sujet
        if user.role != UserRole.ADMIN and not (user.role == UserRole.PROFESSOR and subject and subject.creator_id == user_id):
            session.close()
            return jsonify({'error': 'Accès non autorisé'}), 403

        # Vérifier qu'il existe une proposition IA
        if not reclamation.ia_proposed_status:
            session.close()
            return jsonify({'error': 'Aucune proposition IA disponible pour cette réclamation'}), 400

        # Appliquer la proposition IA
        old_score = paper.score
        old_grade = paper.grade
        new_score = reclamation.ia_proposed_score or old_score
        new_grade = reclamation.ia_proposed_grade or old_grade

        history = CorrectionHistory(
            paper_id=paper.id,
            corrector_id=user_id,
            old_score=old_score,
            new_score=new_score,
            old_grade=old_grade,
            new_grade=new_grade,
            reason=f"Application de la proposition IA: {reclamation.ia_proposed_reason or 'N/A'}"
        )
        session.add(history)

        paper.score = new_score
        paper.grade = new_grade
        paper.corrected_at = datetime.utcnow()

        reclamation.status = ReclamationStatus.RESOLVED
        reclamation.response = reclamation.ia_proposed_reason or 'Proposition IA acceptée'
        reclamation.responded_by_id = user_id
        reclamation.updated_at = datetime.utcnow()

        session.commit()
        session.close()

        return jsonify({'success': True, 'message': 'Proposition IA appliquée'})

    except Exception as e:
        print(f"❌ Erreur apply_ai_proposal: {e}")
        return jsonify({'error': str(e)}), 500


# Endpoint: Rejeter la proposition IA (professeur)
@app.route('/api/reclamations/<int:reclamation_id>/reject_proposal', methods=['POST'])
@jwt_required()
def reject_ai_proposal(reclamation_id):
    try:
        user_id = int(get_jwt_identity())
        session = get_session()

        user = session.query(User).filter_by(id=user_id).first()
        reclamation = session.query(Reclamation).options(joinedload(Reclamation.paper).joinedload(StudentPaper.subject)).filter_by(id=reclamation_id).first()
        if not reclamation:
            session.close()
            return jsonify({'error': 'Réclamation introuvable'}), 404

        paper = reclamation.paper
        subject = paper.subject

        # Permissions: admin or professeur propriétaire du sujet
        if user.role != UserRole.ADMIN and not (user.role == UserRole.PROFESSOR and subject and subject.creator_id == user_id):
            session.close()
            return jsonify({'error': 'Accès non autorisé'}), 403

        # Rejeter la proposition IA
        reclamation.status = ReclamationStatus.REJECTED
        payload = request.get_json() or {}
        reclamation.response = payload.get('response', 'Proposition IA rejetée par le professeur')
        reclamation.responded_by_id = user_id
        reclamation.updated_at = datetime.utcnow()

        session.commit()
        session.close()

        return jsonify({'success': True, 'message': 'Proposition IA rejetée'})

    except Exception as e:
        print(f"❌ Erreur reject_ai_proposal: {e}")
        return jsonify({'error': str(e)}), 500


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

        my_subjects = session.query(Subject).filter_by(creator_id=user_id).count()
        papers_corrected = session.query(StudentPaper).filter_by(corrected_by_id=user_id).count()

        dashboard_data = {
            'my_subjects': my_subjects,
            'papers_corrected': papers_corrected
        }

        session.close()
        return jsonify(dashboard_data)
    except Exception as e:
        print(f"❌ Erreur professor_dashboard: {e}")
        import traceback
        traceback.print_exc()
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

        papers = session.query(StudentPaper).options(
            joinedload(StudentPaper.subject)
        ).filter_by(student_id=user_id).order_by(desc(StudentPaper.created_at)).all()

        papers_list = [paper.to_dict() for paper in papers]
        session.close()
        return jsonify(papers_list)
    except Exception as e:
        print(f"❌ Erreur get_student_papers: {e}")
        return jsonify({'error': str(e)}), 500

# ============================================================================
# MAIN
# ============================================================================

# Enregistrer route export PDF
register_export_route(app)
register_csv_routes(app)

if __name__ == '__main__':
    print("\n" + "="*60)
    print("🎓 SYSTÈME DE NOTATION AVANCÉ - VERSION COMPLÈTE")
    print("="*60)
    print("\n📱 URLs:")
    print(" Landing Page: http://localhost:5000")
    print(" Application: http://localhost:5000/app")
    print("\n💡 Fonctionnalités:")
    print(" ✅ Authentification multi-rôles")
    print(" ✅ CRUD Maquette pédagogique COMPLET")
    print(" ✅ CRUD Utilisateurs (Admin)")
    print(" ✅ Upload et création de sujets")
    print(" ✅ Correction de copies unique et en lot")
    print(" ✅ Gestion des réclamations")
    print(" ✅ Statistiques détaillées")
    print("\n🔐 Créer un admin: python create_admin.py\n")

    app.run(debug=True, host='0.0.0.0', port=5000)

# Note: export_paper_pdf route is registered from export_route.py via register_export_route(app)
