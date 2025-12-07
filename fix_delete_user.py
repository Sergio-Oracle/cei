#!/usr/bin/env python3
import re

# Lire le fichier
with open('app.py', 'r', encoding='utf-8') as f:
    content = f.read()

# Chercher la fonction delete_user et remplacer le bloc de suppression
old_block = """        # ✅ CORRECTION: Supprimer d'abord toutes les dépendances
        # Supprimer les copies où l'utilisateur est étudiant
        session.query(StudentPaper).filter_by(student_id=target_user_id).delete()

        # Supprimer les copies où l'utilisateur est correcteur (mettre corrected_by_id à NULL)
        papers_corrected = session.query(StudentPaper).filter_by(corrected_by_id=target_user_id).all()
        for paper in papers_corrected:
            paper.corrected_by_id = None

        # Supprimer les réclamations de l'étudiant
        session.query(Reclamation).filter_by(student_id=target_user_id).delete()"""

new_block = """        # ✅ CORRECTION: Supprimer dans le bon ordre (réclamations → copies → user)
        
        # 1. D'ABORD: Supprimer les réclamations liées aux copies de l'étudiant
        papers_ids = [p.id for p in session.query(StudentPaper).filter_by(student_id=target_user_id).all()]
        if papers_ids:
            session.query(Reclamation).filter(Reclamation.paper_id.in_(papers_ids)).delete(synchronize_session=False)
        
        # 2. Supprimer les réclamations créées par l'étudiant
        session.query(Reclamation).filter_by(student_id=target_user_id).delete()
        
        # 3. ENSUITE: Supprimer les copies où l'utilisateur est étudiant
        session.query(StudentPaper).filter_by(student_id=target_user_id).delete()

        # 4. Mettre à NULL les copies où l'utilisateur est correcteur
        papers_corrected = session.query(StudentPaper).filter_by(corrected_by_id=target_user_id).all()
        for paper in papers_corrected:
            paper.corrected_by_id = None"""

if old_block in content:
    content = content.replace(old_block, new_block)
    print("✅ Bloc de suppression corrigé")
else:
    print("⚠️ Bloc exact non trouvé, recherche alternative...")
    # Chercher juste les lignes clés pour diagnostiquer
    if "session.query(StudentPaper).filter_by(student_id=target_user_id).delete()" in content:
        print("   Found: ligne delete StudentPaper")
    if "session.query(Reclamation).filter_by(student_id=target_user_id).delete()" in content:
        print("   Found: ligne delete Reclamation")

# Sauvegarder
with open('app.py', 'w', encoding='utf-8') as f:
    f.write(content)

print("✅ Fichier app.py modifié")
