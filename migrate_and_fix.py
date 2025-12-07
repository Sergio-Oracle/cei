#!/usr/bin/env python3
"""
Script complet : Migration SQLite → PostgreSQL et correction
"""
import sqlite3
import psycopg2
import os
import sys

# Configuration directe (sans .env)
SQLITE_DB = 'exam_grading.db'
PG_HOST = 'localhost'
PG_DATABASE = 'exam_grader_db'
PG_USER = 'exam_user'
PG_PASSWORD = 'passer'

def step1_check_config():
    """Vérifier la configuration"""
    print("\n" + "="*60)
    print("🔧 CORRECTION COMPLÈTE DU SYSTÈME")
    print("="*60 + "\n")
    
    print("📋 Étape 1/5 : Vérification de la configuration...")
    
    # Vérifier SQLite
    sqlite_exists = os.path.exists(SQLITE_DB)
    print(f"   SQLite ({SQLITE_DB}): {'✅ Trouvé' if sqlite_exists else '❌ Absent'}")
    
    # Vérifier PostgreSQL
    try:
        pg_conn = psycopg2.connect(
            host=PG_HOST, database=PG_DATABASE,
            user=PG_USER, password=PG_PASSWORD
        )
        pg_conn.close()
        print(f"   PostgreSQL ({PG_DATABASE}): ✅ Accessible")
    except Exception as e:
        print(f"   PostgreSQL ({PG_DATABASE}): ❌ {e}")
        return False
    
    return sqlite_exists

def step2_migrate():
    """Migrer SQLite → PostgreSQL"""
    print("\n🔄 Étape 2/5 : Migration SQLite → PostgreSQL...")
    
    if not os.path.exists(SQLITE_DB):
        print("   ⚠️  SQLite absent, skip migration")
        return 0
    
    # Connexions
    sqlite_conn = sqlite3.connect(SQLITE_DB)
    sqlite_conn.row_factory = sqlite3.Row
    sqlite_cur = sqlite_conn.cursor()
    
    pg_conn = psycopg2.connect(
        host=PG_HOST, database=PG_DATABASE,
        user=PG_USER, password=PG_PASSWORD
    )
    pg_cur = pg_conn.cursor()
    
    # Compter les copies dans SQLite
    sqlite_cur.execute("SELECT COUNT(*) FROM student_papers")
    count = sqlite_cur.fetchone()[0]
    print(f"   📄 {count} copie(s) dans SQLite")
    
    if count == 0:
        print("   ℹ️  Aucune copie à migrer")
        sqlite_conn.close()
        pg_conn.close()
        return 0
    
    # Récupérer les copies
    sqlite_cur.execute("""
        SELECT 
            id, subject_id, student_id, content, grade, score,
            filename, file_hash, extracted_student_name,
            corrected_by_id, corrected_at, email_sent, created_at
        FROM student_papers
    """)
    papers = sqlite_cur.fetchall()
    
    migrated = 0
    
    for paper in papers:
        p = dict(paper)
        
        # Vérifier si l'étudiant existe dans PostgreSQL
        pg_cur.execute("SELECT id FROM users WHERE id = %s", (p['student_id'],))
        exists = pg_cur.fetchone()
        
        if not exists:
            # Récupérer de SQLite
            sqlite_cur.execute("SELECT * FROM users WHERE id = ?", (p['student_id'],))
            s_row = sqlite_cur.fetchone()
            if s_row:
                s = dict(s_row)
                
                # Créer dans PostgreSQL
                try:
                    pg_cur.execute("""
                        INSERT INTO users (id, email, password_hash, full_name, role, is_active, created_at)
                        VALUES (%s, %s, %s, %s, %s, %s, COALESCE(%s, NOW()))
                        ON CONFLICT (id) DO NOTHING
                    """, (s['id'], s['email'], s['password_hash'], s['full_name'],
                          s['role'], s.get('is_active', True), s.get('created_at')))
                    
                    print(f"   ✅ Étudiant créé: {s['full_name']} (ID {s['id']})")
                except Exception as e:
                    print(f"   ⚠️  Erreur création étudiant: {e}")
        
        # Insérer la copie dans PostgreSQL
        try:
            pg_cur.execute("""
                INSERT INTO student_papers (
                    subject_id, student_id, content, grade, score,
                    filename, file_hash, extracted_student_name,
                    corrected_by_id, corrected_at, email_sent, created_at
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, COALESCE(%s, NOW()))
            """, (p['subject_id'], p['student_id'], p['content'], p['grade'],
                  p['score'], p['filename'], p['file_hash'], p['extracted_student_name'],
                  p['corrected_by_id'], p['corrected_at'], p.get('email_sent', False),
                  p['created_at']))
            
            print(f"   ✅ Copie migrée: Note {p['score']}/20")
            migrated += 1
            
        except Exception as e:
            error_msg = str(e).lower()
            if 'duplicate' not in error_msg and 'unique' not in error_msg:
                print(f"   ⚠️  Erreur copie: {e}")
    
    pg_conn.commit()
    print(f"   📊 Total: {migrated} copie(s) migrée(s)")
    
    sqlite_conn.close()
    pg_conn.close()
    
    return migrated

def step3_fix_associations():
    """Corriger les associations"""
    print("\n🔧 Étape 3/5 : Correction des associations...")
    
    conn = psycopg2.connect(
        host=PG_HOST, database=PG_DATABASE,
        user=PG_USER, password=PG_PASSWORD
    )
    cur = conn.cursor()
    
    # Trouver les comptes temporaires
    cur.execute("""
        SELECT id, email, full_name 
        FROM users 
        WHERE email LIKE '%@temp.edu'
    """)
    temp_users = cur.fetchall()
    
    if not temp_users:
        print("   ℹ️  Aucun compte temporaire")
        conn.close()
        return 0
    
    fixed = 0
    
    for temp_user in temp_users:
        temp_id, temp_email, temp_name = temp_user
        print(f"   👤 Compte temporaire: {temp_name} (ID {temp_id})")
        
        # Chercher le vrai étudiant
        cur.execute("""
            SELECT id, email, full_name 
            FROM users 
            WHERE (
                full_name ILIKE '%bounguele%serge%' 
                OR full_name ILIKE '%serge%bounguele%'
            )
            AND email NOT LIKE '%@temp.edu'
            AND role = 'STUDENT'
        """)
        real_student = cur.fetchone()
        
        if real_student:
            real_id, real_email, real_name = real_student
            print(f"   ✅ Vrai étudiant: {real_name} (ID {real_id})")
            
            # Réassocier
            cur.execute("""
                UPDATE student_papers 
                SET student_id = %s,
                    extracted_student_name = %s
                WHERE student_id = %s
                RETURNING id, score
            """, (real_id, real_name, temp_id))
            
            updated = cur.fetchall()
            
            if updated:
                for paper_id, score in updated:
                    print(f"   🔄 Copie {paper_id} réassociée: {score}/20")
                
                # Supprimer le temporaire
                cur.execute("DELETE FROM users WHERE id = %s", (temp_id,))
                print(f"   🗑️  Compte temporaire supprimé")
                
                fixed += len(updated)
        else:
            print(f"   ⚠️  Aucun vrai étudiant trouvé pour {temp_name}")
    
    conn.commit()
    conn.close()
    
    return fixed

def step4_verify():
    """Vérifier le résultat"""
    print("\n🔍 Étape 4/5 : Vérification finale...")
    
    conn = psycopg2.connect(
        host=PG_HOST, database=PG_DATABASE,
        user=PG_USER, password=PG_PASSWORD
    )
    cur = conn.cursor()
    
    # Vérifier BOUNGUELE Serge
    cur.execute("""
        SELECT u.id, u.full_name, u.email, COUNT(p.id) as copies
        FROM users u
        LEFT JOIN student_papers p ON u.id = p.student_id
        WHERE (u.full_name ILIKE '%bounguele%serge%' 
               OR u.full_name ILIKE '%serge%bounguele%')
          AND u.email NOT LIKE '%@temp.edu'
        GROUP BY u.id, u.full_name, u.email
    """)
    result = cur.fetchone()
    
    if result:
        user_id, name, email, copies = result
        print(f"   👤 {name} (ID {user_id})")
        print(f"   📧 {email}")
        print(f"   📄 {copies} copie(s)")
        
        if copies > 0:
            cur.execute("""
                SELECT id, score, filename 
                FROM student_papers 
                WHERE student_id = %s
            """, (user_id,))
            papers = cur.fetchall()
            
            for paper_id, score, filename in papers:
                print(f"      • Copie {paper_id}: {score}/20")
            
            print("   ✅ OK: L'étudiant devrait voir sa copie!")
            conn.close()
            return True
        else:
            print("   ⚠️  Aucune copie associée")
            conn.close()
            return False
    else:
        print("   ❌ Étudiant BOUNGUELE Serge introuvable!")
        conn.close()
        return False

def step5_restart():
    """Redémarrer le serveur"""
    print("\n🔄 Étape 5/5 : Redémarrage du serveur...")
    
    import subprocess
    import time
    
    # Arrêter
    subprocess.run(['pkill', '-f', 'python app.py'], stderr=subprocess.DEVNULL)
    time.sleep(2)
    
    # Démarrer
    subprocess.Popen(
        ['nohup', 'python', 'app.py'],
        stdout=open('nohup.out', 'w'),
        stderr=subprocess.STDOUT,
        cwd=os.getcwd()
    )
    
    time.sleep(3)
    
    # Vérifier
    result = subprocess.run(['pgrep', '-f', 'python app.py'], 
                          capture_output=True, text=True)
    
    if result.returncode == 0:
        pid = result.stdout.strip()
        print(f"   ✅ Serveur démarré (PID: {pid})")
        return True
    else:
        print("   ❌ Échec démarrage")
        return False

if __name__ == '__main__':
    try:
        # Exécution
        if not step1_check_config():
            print("\n❌ Configuration invalide")
            sys.exit(1)
        
        migrated = step2_migrate()
        fixed = step3_fix_associations()
        verified = step4_verify()
        restarted = step5_restart()
        
        # Résumé
        print("\n" + "="*60)
        print("📊 RÉSUMÉ")
        print("="*60)
        print(f"   📄 Copies migrées: {migrated}")
        print(f"   🔄 Associations corrigées: {fixed}")
        print(f"   ✅ Vérification: {'OK' if verified else 'ERREUR'}")
        print(f"   🚀 Serveur: {'Démarré' if restarted else 'Erreur'}")
        print("="*60 + "\n")
        
        if verified and restarted:
            print("🎉 SUCCÈS!")
            print("\n🧪 TESTS:")
            print("   1. BOUNGUELE Serge se déconnecte")
            print("   2. Il se reconnecte à http://192.168.1.109:5000/app")
            print("   3. Il doit voir sa copie avec note 3.5/20!\n")
            sys.exit(0)
        else:
            print("⚠️  Problème détecté, vérifiez les logs\n")
            sys.exit(1)
        
    except Exception as e:
        print(f"\n❌ Erreur fatale: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
