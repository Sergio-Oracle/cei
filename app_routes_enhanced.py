"""
Routes améliorées avec détection de doublons, emails, export PDF
À intégrer dans app.py
"""
from utils import (
    calculate_file_hash, extract_student_name_from_content,
    generate_corrected_paper_pdf, send_account_created_email,
    send_paper_corrected_email
)

# ============================================================================
# ROUTE CRÉATION UTILISATEUR AMÉLIORÉE (avec email)
# ============================================================================

@app.route('/api/admin/users', methods=['POST'])
@jwt_required()
def create_user_enhanced():
    """Créer un utilisateur - VERSION AVEC EMAIL"""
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
        
        # 📧 ENVOI EMAIL
        send_account_created_email(
            new_user.email,
            new_user.full_name,
            role_str.lower(),
            data['password']
        )
        
        session.close()
        
        return jsonify({
            'success': True,
            'message': 'Utilisateur créé et email envoyé',
            'user': user_dict
        }), 201
    except Exception as e:
        print(f"❌ Erreur create_user_enhanced: {e}")
        return jsonify({'error': str(e)}), 500

# ============================================================================
# ROUTE CORRECTION AMÉLIORÉE (détection doublons + extraction nom + email)
# ============================================================================

@app.route('/api/papers/upload', methods=['POST'])
@jwt_required()
def upload_paper_enhanced():
    """Upload copie - VERSION AVEC DÉTECTION DOUBLONS + EMAIL"""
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
        
        subject = session.query(Subject).filter_by(id=subject_id).first()
        if not subject:
            session.close()
            return jsonify({'error': 'Sujet non trouvé'}), 404
        
        if user.role == UserRole.PROFESSOR and subject.creator_id != user_id:
            session.close()
            return jsonify({'error': 'Vous ne pouvez corriger que vos propres sujets'}), 403
        
        if file.filename == '' or not allowed_file(file.filename):
            session.close()
            return jsonify({'error': 'Fichier invalide'}), 400
        
        # Sauvegarder temporairement
        filename = secure_filename(file.filename)
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"paper_{timestamp}_{filename}"
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)
        
        # ✅ CALCUL DU HASH
        file_hash = calculate_file_hash(filepath)
        
        # ✅ VÉRIFIER SI DÉJÀ CORRIGÉ
        existing_paper = session.query(StudentPaper).filter_by(file_hash=file_hash).first()
        if existing_paper:
            os.remove(filepath)
            session.close()
            return jsonify({
                'error': 'Cette copie a déjà été corrigée',
                'existing_paper_id': existing_paper.id,
                'student_name': existing_paper.student.full_name if existing_paper.student else None,
                'score': existing_paper.score
            }), 400
        
        # Extraire le contenu
        paper_content = extract_text_from_file(filepath)
        if not paper_content:
            os.remove(filepath)
            session.close()
            return jsonify({'error': 'Impossible d\'extraire le texte'}), 400
        
        # ✅ EXTRACTION DU NOM ÉTUDIANT
        extracted_name = extract_student_name_from_content(paper_content)
        
        # Déterminer l'étudiant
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
        
        # Correction par Claude
        system_prompt = """Tu es un correcteur d'examen EXTRÊMEMENT rigoureux.

IMPORTANT: Tu DOIS terminer ta correction par:
Note totale: XX.XX/20

Format:
=== CORRECTION DÉTAILLÉE ===
[Évaluation détaillée]

Note totale: XX.XX/20"""
        
        user_message = f"""SUJET:
{subject.content}

BARÈME:
{subject.rubric}

COPIE:
{paper_content}

RAPPEL: Termine par "Note totale: XX.XX/20" """
        
        result = call_claude(system_prompt, user_message, temperature=0.15)
        score = extract_score_from_correction(result)
        
        # Créer la copie corrigée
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
            corrected_at=datetime.utcnow()
        )
        
        session.add(new_paper)
        session.commit()
        
        # ✅ ENVOI EMAIL À L'ÉTUDIANT
        student_obj = session.query(User).filter_by(id=student_id).first()
        if student_obj and '@temp.edu' not in student_obj.email:
            send_paper_corrected_email(
                student_obj.email,
                student_obj.full_name,
                subject.title,
                score,
                new_paper.id
            )
            new_paper.email_sent = True
            session.commit()
        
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
        print(f"❌ Erreur upload_paper_enhanced: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500

# ============================================================================
# ROUTE EXPORT PDF COPIE CORRIGÉE
# ============================================================================

@app.route('/api/papers/<int:paper_id>/export', methods=['GET'])
@jwt_required()
def export_paper_pdf(paper_id):
    """Exporter une copie corrigée en PDF"""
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
        
        # Vérifier les permissions
        if user.role == UserRole.STUDENT and paper.student_id != user_id:
            session.close()
            return jsonify({'error': 'Accès non autorisé'}), 403
        
        if user.role == UserRole.PROFESSOR and paper.subject.creator_id != user_id:
            session.close()
            return jsonify({'error': 'Accès non autorisé'}), 403
        
        # Préparer les données
        paper_data = {
            'student_name': paper.student.full_name if paper.student else 'Inconnu',
            'subject_title': paper.subject.title if paper.subject else 'N/A',
            'score': paper.score,
            'grade': paper.grade,
            'corrected_at': paper.corrected_at.isoformat() if paper.corrected_at else datetime.now().isoformat()
        }
        
        # Générer le PDF
        export_dir = 'exports'
        os.makedirs(export_dir, exist_ok=True)
        
        pdf_filename = f"copie_{paper.id}_{paper.student.full_name.replace(' ', '_')}.pdf"
        pdf_path = os.path.join(export_dir, pdf_filename)
        
        generate_corrected_paper_pdf(paper_data, pdf_path)
        
        session.close()
        
        return send_file(
            pdf_path,
            as_attachment=True,
            download_name=pdf_filename,
            mimetype='application/pdf'
        )
    
    except Exception as e:
        print(f"❌ Erreur export_paper_pdf: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500
