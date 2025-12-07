#!/usr/bin/env python3
import re

with open('app.py', 'r', encoding='utf-8') as f:
    content = f.read()

# Nouvelle fonction delete_user COMPLÈTE avec TOUTES les dépendances
new_function = """@app.route('/api/admin/users/<int:target_user_id>', methods=['DELETE'])
@jwt_required()
def delete_user(target_user_id):
    \"\"\"✅ CORRECTION FINALE: Supprimer utilisateur avec TOUTES les dépendances CASCADE\"\"\"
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
"""

# Chercher et remplacer la fonction delete_user
pattern = r"@app\.route\('/api/admin/users/<int:target_user_id>', methods=\['DELETE'\]\)\s*@jwt_required\(\)\s*def delete_user\(target_user_id\):.*?(?=\n@app\.route|$)"

match = re.search(pattern, content, re.DOTALL)
if match:
    content = content[:match.start()] + new_function + "\n" + content[match.end():]
    print("✅ Fonction delete_user remplacée complètement")
else:
    print("❌ Pattern de fonction non trouvé")

with open('app.py', 'w', encoding='utf-8') as f:
    f.write(content)

print("✅ Fichier app.py sauvegardé")
