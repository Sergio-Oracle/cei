#!/usr/bin/env python3
"""
Correction PostgreSQL : Réassocier la copie au bon étudiant
"""
import sys
import os
from dotenv import load_dotenv

load_dotenv()

PG_HOST = 'localhost'
PG_DATABASE = 'exam_grader_db'
PG_USER = 'exam_user'
PG_PASSWORD = os.getenv('DB_PASSWORD', 'Passer@123')

def fix_papers():
    """Corriger les associations dans PostgreSQL"""
    
    import psycopg2
    
    try:
        conn = psycopg2.connect(
            host=PG_HOST,
            database=PG_DATABASE,
            user=PG_USER,
            password=PG_PASSWORD
        )
        cur = conn.cursor()
        
        print("\n" + "="*60)
        print("🔧 CORRECTION POSTGRESQL")
        print("="*60 + "\n")
        
        # 1. Trouver l'étudiant temporaire
        cur.execute("""
            SELECT id, email, full_name 
            FROM users 
            WHERE email LIKE '%@temp.edu'
        """)
        temp_users = cur.fetchall()
        
        print(f"👥 {len(temp_users)} compte(s) temporaire(s):")
        for user in temp_users:
            print(f"   ID {user[0]}: {user[2]} ({user[1]})")
        
        # 2. Trouver le vrai étudiant BOUNGUELE Serge
        cur.execute("""
            SELECT id, email, full_name 
            FROM users 
            WHERE full_name ILIKE '%bounguele%serge%'
              AND email NOT LIKE '%@temp.edu'
        """)
        real_student = cur.fetchone()
        
        if real_student:
            print(f"\n✅ Vrai étudiant trouvé:")
            print(f"   ID {real_student[0]}: {real_student[2]} ({real_student[1]})")
            
            # 3. Réassocier toutes les copies du compte temporaire
            if temp_users:
                temp_id = temp_users[0][0]
                real_id = real_student[0]
                
                cur.execute("""
                    UPDATE student_papers 
                    SET student_id = %s,
                        extracted_student_name = %s
                    WHERE student_id = %s
                    RETURNING id, score
                """, (real_id, real_student[2], temp_id))
                
                updated = cur.fetchall()
                
                if updated:
                    print(f"\n🔄 {len(updated)} copie(s) réassociée(s):")
                    for paper in updated:
                        print(f"   Copie ID {paper[0]}: Note {paper[1]}/20")
                    
                    # Supprimer le compte temporaire
                    cur.execute("DELETE FROM users WHERE id = %s", (temp_id,))
                    print(f"\n🗑️  Compte temporaire supprimé (ID {temp_id})")
                    
                    conn.commit()
                    
                    print("\n" + "="*60)
                    print("✅ CORRECTION RÉUSSIE!")
                    print("="*60 + "\n")
                else:
                    print("\nℹ️  Aucune copie à réassocier")
            else:
                print("\nℹ️  Aucun compte temporaire à corriger")
        else:
            print("\n❌ Étudiant BOUNGUELE Serge introuvable!")
        
        conn.close()
        return True
        
    except Exception as e:
        print(f"\n❌ Erreur: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == '__main__':
    success = fix_papers()
    sys.exit(0 if success else 1)
