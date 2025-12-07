#!/usr/bin/env python3
"""
Migration complète : SQLite → PostgreSQL
"""
import sqlite3
import sys
import os
from dotenv import load_dotenv

load_dotenv()

# Configuration
SQLITE_DB = 'exam_grading.db'
PG_HOST = 'localhost'
PG_DATABASE = 'exam_grader_db'
PG_USER = 'exam_user'
PG_PASSWORD = os.getenv('DB_PASSWORD', 'Passer@123')

def migrate():
    """Migrer les données de SQLite vers PostgreSQL"""
    
    import psycopg2
    
    # Connexion SQLite
    if not os.path.exists(SQLITE_DB):
        print(f"❌ {SQLITE_DB} introuvable!")
        return False
    
    sqlite_conn = sqlite3.connect(SQLITE_DB)
    sqlite_conn.row_factory = sqlite3.Row
    sqlite_cur = sqlite_conn.cursor()
    
    # Connexion PostgreSQL
    try:
        pg_conn = psycopg2.connect(
            host=PG_HOST,
            database=PG_DATABASE,
            user=PG_USER,
            password=PG_PASSWORD
        )
        pg_cur = pg_conn.cursor()
    except Exception as e:
        print(f"❌ Erreur connexion PostgreSQL: {e}")
        return False
    
    print("\n" + "="*60)
    print("🔄 MIGRATION SQLite → PostgreSQL")
    print("="*60 + "\n")
    
    try:
        # 1. Vérifier les copies dans SQLite
        sqlite_cur.execute("SELECT COUNT(*) FROM student_papers")
        count = sqlite_cur.fetchone()[0]
        
        print(f"📄 {count} copie(s) dans SQLite")
        
        if count == 0:
            print("\n⚠️  Aucune copie à migrer!")
            return True
        
        # 2. Récupérer les copies
        sqlite_cur.execute("""
            SELECT 
                id, subject_id, student_id, content, grade, score,
                filename, file_hash, extracted_student_name,
                corrected_by_id, corrected_at, email_sent, created_at
            FROM student_papers
        """)
        papers = sqlite_cur.fetchall()
        
        print(f"\n🔄 Migration de {len(papers)} copie(s)...\n")
        
        migrated = 0
        
        for paper in papers:
            paper_dict = dict(paper)
            
            print(f"   Copie ID {paper_dict['id']}:")
            print(f"      Student ID: {paper_dict['student_id']}")
            print(f"      Score: {paper_dict['score']}/20")
            
            # Vérifier si l'étudiant existe dans PostgreSQL
            pg_cur.execute("SELECT id FROM users WHERE id = %s", (paper_dict['student_id'],))
            student_exists = pg_cur.fetchone()
            
            if not student_exists:
                print(f"      ⚠️  Étudiant ID {paper_dict['student_id']} n'existe pas dans PostgreSQL")
                
                # Récupérer l'étudiant de SQLite
                sqlite_cur.execute("SELECT * FROM users WHERE id = ?", (paper_dict['student_id'],))
                student = dict(sqlite_cur.fetchone())
                
                # Créer l'étudiant dans PostgreSQL
                pg_cur.execute("""
                    INSERT INTO users (id, email, password_hash, full_name, role, is_active, created_at, last_login, email_verified)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                    ON CONFLICT (id) DO NOTHING
                """, (
                    student['id'],
                    student['email'],
                    student['password_hash'],
                    student['full_name'],
                    student['role'],
                    student['is_active'],
                    student.get('created_at'),
                    student.get('last_login'),
                    student.get('email_verified', False)
                ))
                print(f"      ✅ Étudiant créé: {student['full_name']}")
            
            # Insérer la copie dans PostgreSQL
            pg_cur.execute("""
                INSERT INTO student_papers (
                    subject_id, student_id, content, grade, score,
                    filename, file_hash, extracted_student_name,
                    corrected_by_id, corrected_at, email_sent, created_at
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT DO NOTHING
            """, (
                paper_dict['subject_id'],
                paper_dict['student_id'],
                paper_dict['content'],
                paper_dict['grade'],
                paper_dict['score'],
                paper_dict['filename'],
                paper_dict['file_hash'],
                paper_dict['extracted_student_name'],
                paper_dict['corrected_by_id'],
                paper_dict['corrected_at'],
                paper_dict.get('email_sent', False),
                paper_dict['created_at']
            ))
            
            print(f"      ✅ Copie migrée\n")
            migrated += 1
        
        pg_conn.commit()
        
        print("="*60)
        print(f"✅ {migrated} copie(s) migrée(s) avec succès!")
        print("="*60 + "\n")
        
        sqlite_conn.close()
        pg_conn.close()
        
        return True
        
    except Exception as e:
        print(f"\n❌ Erreur: {e}")
        import traceback
        traceback.print_exc()
        pg_conn.rollback()
        return False

if __name__ == '__main__':
    success = migrate()
    sys.exit(0 if success else 1)
