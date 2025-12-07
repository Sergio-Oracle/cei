#!/usr/bin/env python3
"""
Script de correction : Réassocier les copies mal associées aux bons étudiants
"""
from models import User, StudentPaper, UserRole, get_session
from utils import match_student_by_name
import sys

def fix_misassigned_papers():
    """Corriger les copies mal associées"""
    session = get_session()
    
    try:
        # Récupérer TOUTES les copies
        papers = session.query(StudentPaper).all()
        
        print(f"\n📋 Analyse de {len(papers)} copie(s)...\n")
        
        fixed_count = 0
        errors = []
        
        for paper in papers:
            current_student = paper.student
            
            # Vérifier si c'est un compte temporaire
            if not current_student:
                continue
            
            is_temp = '@temp.edu' in current_student.email
            
            # Essayer d'extraire le nom depuis extracted_student_name OU filename
            extracted_name = None
            
            # Priorité 1: extracted_student_name (si la colonne existe)
            try:
                if hasattr(paper, 'extracted_student_name') and paper.extracted_student_name:
                    extracted_name = paper.extracted_student_name
            except:
                pass
            
            # Priorité 2: analyser le filename
            if not extracted_name and paper.filename:
                import re
                filename_clean = paper.filename
                # Enlever timestamp et "paper_"
                filename_clean = re.sub(r'paper_\d{8}_\d{6}_\d+_', '', filename_clean)
                # Enlever "Copie", "copie", etc.
                filename_clean = re.sub(r'(?i)(copie|copy|exam|test|devoir)[-_\s]*', '', filename_clean)
                # Enlever extension
                filename_clean = re.sub(r'\.(pdf|docx|doc|txt)$', '', filename_clean, flags=re.IGNORECASE)
                # Remplacer - et _ par espaces
                filename_clean = re.sub(r'[-_]', ' ', filename_clean)
                # Nettoyer espaces multiples
                filename_clean = ' '.join(filename_clean.split()).title()
                
                if filename_clean and len(filename_clean) > 3:
                    extracted_name = filename_clean
            
            if not extracted_name:
                continue
            
            print(f"📄 Copie ID {paper.id}:")
            print(f"   Nom extrait: '{extracted_name}'")
            print(f"   Étudiant actuel: '{current_student.full_name}' (ID: {current_student.id}, Email: {current_student.email})")
            print(f"   Compte temporaire: {'Oui' if is_temp else 'Non'}")
            
            # Essayer de matcher avec un vrai étudiant
            real_student = match_student_by_name(extracted_name, session)
            
            if real_student and real_student.id != current_student.id:
                print(f"   ✅ Match trouvé: '{real_student.full_name}' (ID: {real_student.id}, Email: {real_student.email})")
                
                # Réassocier la copie
                old_student_name = current_student.full_name
                paper.student_id = real_student.id
                
                # Mettre à jour extracted_student_name si la colonne existe
                try:
                    if hasattr(paper, 'extracted_student_name'):
                        paper.extracted_student_name = extracted_name
                except:
                    pass
                
                fixed_count += 1
                print(f"   🔄 Copie réassociée: '{old_student_name}' → '{real_student.full_name}'")
                print()
            else:
                if real_student and real_student.id == current_student.id:
                    print(f"   ℹ️  Déjà associée au bon étudiant")
                    print()
                else:
                    error_msg = f"Copie ID {paper.id}: Aucun match pour '{extracted_name}'"
                    errors.append(error_msg)
                    print(f"   ❌ Aucun étudiant réel trouvé dans le système")
                    print(f"   💡 Créez l'étudiant '{extracted_name}' via Admin → Utilisateurs")
                    print()
        
        if fixed_count > 0:
            session.commit()
            print(f"\n{'='*60}")
            print(f"✅ {fixed_count} copie(s) réassociée(s) avec succès!")
            print(f"{'='*60}\n")
        
        if errors:
            print(f"\n⚠️  {len(errors)} copie(s) non résolue(s):")
            for error in errors:
                print(f"   - {error}")
            print("\n💡 Actions à faire:")
            print("   1. Créez ces étudiants via Admin → Utilisateurs")
            print("   2. Relancez ce script pour réassocier automatiquement")
            print()
        
        session.close()
        return fixed_count, len(errors)
        
    except Exception as e:
        print(f"\n❌ Erreur: {e}")
        import traceback
        traceback.print_exc()
        session.rollback()
        session.close()
        return 0, 0

if __name__ == '__main__':
    print("\n" + "="*60)
    print("🔧 CORRECTION DES COPIES MAL ASSOCIÉES")
    print("="*60)
    
    fixed, errors = fix_misassigned_papers()
    
    print("\n" + "="*60)
    print(f"📊 RÉSUMÉ:")
    print(f"   ✅ Copies corrigées: {fixed}")
    print(f"   ⚠️  Copies non résolues: {errors}")
    print("="*60 + "\n")
    
    if fixed > 0:
        print("🎉 Les étudiants peuvent maintenant voir leurs copies!")
        print("📧 Les emails seront envoyés aux prochaines corrections.\n")
    
    sys.exit(0 if errors == 0 else 1)
