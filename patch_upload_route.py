#!/usr/bin/env python3
import re

with open('app.py', 'r', encoding='utf-8') as f:
    content = f.read()

# Trouver la fonction upload_paper et la remplacer
old_pattern = r"@app\.route\('/api/papers/upload', methods=\['POST'\]\)\s+@jwt_required\(\)\s+def upload_paper\(\):.*?(?=\n@app\.route|\nif __name__)"

new_route = '''@app.route('/api/papers/upload', methods=['POST'])
@jwt_required()
def upload_paper():
    """Upload et correction de copie avec hash + email"""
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
            return jsonify({'error': 'ID ou nom de l\\'étudiant requis'}), 400

        subject = session.query(Subject).filter_by(id=subject_id).first()
        if not subject:
            session.close()
            return jsonify({'error': 'Sujet non trouvé'}), 404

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

        # ✅ CALCUL HASH POUR DÉTECTION DOUBLONS
        file_hash = calculate_file_hash(filepath)
        
        if file_hash:
            # Vérifier si ce fichier a déjà été uploadé
            existing_paper = session.query(StudentPaper).filter_by(file_hash=file_hash).first()
            if existing_paper:
                os.remove(filepath)  # Supprimer le fichier dupliqué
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
            return jsonify({'error': 'Impossible d\\'extraire le texte du fichier'}), 400

        # ✅ EXTRACTION NOM ÉTUDIANT
        extracted_name = extract_student_name_from_content(paper_content)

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
            file_hash=file_hash,
            extracted_student_name=extracted_name,
            corrected_by_id=user_id if user.role in [UserRole.PROFESSOR, UserRole.ADMIN] else None,
            corrected_at=datetime.utcnow()
        )

        session.add(new_paper)
        session.commit()

        # ✅ ENVOI EMAIL AUTOMATIQUE APRÈS CORRECTION
        try:
            student_obj = session.query(User).filter_by(id=student_id).first()
            if student_obj and student_obj.email and '@temp.edu' not in student_obj.email:
                email_sent = send_paper_corrected_email(
                    student_email=student_obj.email,
                    student_name=student_obj.full_name,
                    subject_title=subject.title,
                    score=score,
                    paper_id=new_paper.id
                )
                if email_sent:
                    new_paper.email_sent = True
                    session.commit()
                    print(f"✅ Email copie corrigée envoyé à {student_obj.email}")
                else:
                    print(f"⚠️ Échec envoi email à {student_obj.email}")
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

'''

# Remplacer la route
if re.search(old_pattern, content, re.DOTALL):
    content = re.sub(old_pattern, new_route, content, flags=re.DOTALL)
    print("✅ Route upload_paper modifiée avec hash + email")
    
    with open('app.py', 'w', encoding='utf-8') as f:
        f.write(content)
else:
    print("⚠️ Pattern upload_paper non trouvé - ajout manuel nécessaire")
