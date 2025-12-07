#!/bin/bash

set -e  # Arrêter en cas d'erreur

echo ""
echo "============================================================"
echo "🔧 CORRECTION COMPLÈTE DU SYSTÈME"
echo "============================================================"
echo ""

# Étape 1 : Vérifier la configuration
echo "📋 Étape 1/5 : Vérification de la configuration..."
python3 << 'ENDCHECK'
import os
from dotenv import load_dotenv
load_dotenv()
db_url = os.getenv('DATABASE_URL', 'sqlite:///exam_grading.db')
print(f"   DATABASE_URL: {db_url}")
if 'postgresql' in db_url:
    print("   ✅ PostgreSQL configuré")
else:
    print("   ⚠️  SQLite configuré (migration nécessaire)")
ENDCHECK

# Étape 2 : Migration SQLite → PostgreSQL
echo ""
echo "🔄 Étape 2/5 : Migration SQLite → PostgreSQL..."
python3 << 'ENDMIGRATE'
import sqlite3
import psycopg2
import os
from dotenv import load_dotenv

load_dotenv()

SQLITE_DB = 'exam_grading.db'
PG_HOST = 'localhost'
PG_DATABASE = 'exam_grader_db'
PG_USER = 'exam_user'
PG_PASSWORD = os.getenv('DB_PASSWORD', 'Passer@123')

print("   📂 Connexion aux bases de données...")

# SQLite
if not os.path.exists(SQLITE_DB):
    print(f"   ⚠️  {SQLITE_DB} introuvable, skip migration")
    exit(0)

sqlite_conn = sqlite3.connect(SQLITE_DB)
sqlite_conn.row_factory = sqlite3.Row
sqlite_cur = sqlite_conn.cursor()

# PostgreSQL
try:
    pg_conn = psycopg2.connect(
        host=PG_HOST, database=PG_DATABASE, 
        user=PG_USER, password=PG_PASSWORD
    )
    pg_cur = pg_conn.cursor()
except Exception as e:
    print(f"   ❌ Erreur PostgreSQL: {e}")
    exit(1)

# Compter les copies dans SQLite
sqlite_cur.execute("SELECT COUNT(*) FROM student_papers")
count = sqlite_cur.fetchone()[0]

print(f"   📄 {count} copie(s) dans SQLite")

if count == 0:
    print("   ℹ️  Aucune copie à migrer")
    exit(0)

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
    pg_cur.execute("SELECT id, full_name FROM users WHERE id = %s", (p['student_id'],))
    student = pg_cur.fetchone()
    
    if not student:
        # Récupérer de SQLite
        sqlite_cur.execute("SELECT * FROM users WHERE id = ?", (p['student_id'],))
        s = dict(sqlite_cur.fetchone())
        
        # Créer dans PostgreSQL
        pg_cur.execute("""
            INSERT INTO users (id, email, password_hash, full_name, role, is_active, created_at)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (id) DO NOTHING
        """, (s['id'], s['email'], s['password_hash'], s['full_name'], 
              s['role'], s['is_active'], s.get('created_at')))
        print(f"   ✅ Étudiant créé: {s['full_name']}")
    
    # Insérer la copie
    try:
        pg_cur.execute("""
            INSERT INTO student_papers (
                subject_id, student_id, content, grade, score,
                filename, file_hash, extracted_student_name,
                corrected_by_id, corrected_at, email_sent, created_at
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """, (p['subject_id'], p['student_id'], p['content'], p['grade'], 
              p['score'], p['filename'], p['file_hash'], p['extracted_student_name'],
              p['corrected_by_id'], p['corrected_at'], p.get('email_sent', False), 
              p['created_at']))
        
        print(f"   ✅ Copie migrée: ID {p['id']}, Note {p['score']}/20")
        migrated += 1
    except Exception as e:
        if 'duplicate' not in str(e).lower():
            print(f"   ⚠️  Erreur copie {p['id']}: {e}")

pg_conn.commit()
print(f"   📊 Total: {migrated} copie(s) migrée(s)")

sqlite_conn.close()
pg_conn.close()
ENDMIGRATE

# Étape 3 : Correction des associations
echo ""
echo "🔧 Étape 3/5 : Correction des associations..."
python3 << 'ENDFIX'
import psycopg2
import os
from dotenv import load_dotenv

load_dotenv()

PG_HOST = 'localhost'
PG_DATABASE = 'exam_grader_db'
PG_USER = 'exam_user'
PG_PASSWORD = os.getenv('DB_PASSWORD', 'Passer@123')

conn = psycopg2.connect(
    host=PG_HOST, database=PG_DATABASE,
    user=PG_USER, password=PG_PASSWORD
)
cur = conn.cursor()

# Trouver le compte temporaire
cur.execute("""
    SELECT id, email, full_name 
    FROM users 
    WHERE email LIKE '%@temp.edu'
""")
temp_users = cur.fetchall()

if not temp_users:
    print("   ℹ️  Aucun compte temporaire à corriger")
    exit(0)

temp_id = temp_users[0][0]
temp_name = temp_users[0][2]

print(f"   👤 Compte temporaire: {temp_name} (ID {temp_id})")

# Trouver le vrai étudiant BOUNGUELE Serge
cur.execute("""
    SELECT id, email, full_name 
    FROM users 
    WHERE (full_name ILIKE '%bounguele%serge%' OR full_name ILIKE '%serge%bounguele%')
      AND email NOT LIKE '%@temp.edu'
      AND role = 'STUDENT'
""")
real_student = cur.fetchone()

if not real_student:
    print("   ❌ Vrai étudiant BOUNGUELE Serge introuvable!")
    exit(1)

real_id = real_student[0]
real_name = real_student[2]

print(f"   ✅ Vrai étudiant: {real_name} (ID {real_id})")

# Réassocier les copies
cur.execute("""
    UPDATE student_papers 
    SET student_id = %s,
        extracted_student_name = %s
    WHERE student_id = %s
    RETURNING id, score
""", (real_id, real_name, temp_id))

updated = cur.fetchall()

if updated:
    for paper in updated:
        print(f"   🔄 Copie {paper[0]} réassociée: Note {paper[1]}/20")
    
    # Supprimer le compte temporaire
    cur.execute("DELETE FROM users WHERE id = %s", (temp_id,))
    print(f"   🗑️  Compte temporaire supprimé")
    
    conn.commit()
    print(f"   ✅ {len(updated)} copie(s) corrigée(s)")
else:
    print("   ℹ️  Aucune copie à réassocier")

conn.close()
ENDFIX

# Étape 4 : Vérification finale
echo ""
echo "🔍 Étape 4/5 : Vérification finale..."
python3 << 'ENDVERIF'
import psycopg2
import os
from dotenv import load_dotenv

load_dotenv()

conn = psycopg2.connect(
    host='localhost', database='exam_grader_db',
    user='exam_user', password=os.getenv('DB_PASSWORD', 'Passer@123')
)
cur = conn.cursor()

# Vérifier BOUNGUELE Serge
cur.execute("""
    SELECT u.id, u.full_name, COUNT(p.id) as copies
    FROM users u
    LEFT JOIN student_papers p ON u.id = p.student_id
    WHERE u.full_name ILIKE '%bounguele%serge%'
    GROUP BY u.id, u.full_name
""")
result = cur.fetchone()

if result:
    print(f"   👤 {result[1]} (ID {result[0]})")
    print(f"   📄 {result[2]} copie(s) associée(s)")
    
    if result[2] > 0:
        cur.execute("""
            SELECT id, score, filename 
            FROM student_papers 
            WHERE student_id = %s
        """, (result[0],))
        papers = cur.fetchall()
        
        for paper in papers:
            print(f"      • Copie {paper[0]}: {paper[1]}/20 - {paper[2]}")
        
        print("   ✅ OK: L'étudiant devrait voir sa copie!")
    else:
        print("   ⚠️  Problème: Aucune copie associée")
else:
    print("   ❌ Étudiant BOUNGUELE Serge introuvable!")

conn.close()
ENDVERIF

# Étape 5 : Redémarrage
echo ""
echo "🔄 Étape 5/5 : Redémarrage du serveur..."
pkill -f "python app.py" 2>/dev/null || true
sleep 2
nohup python app.py > nohup.out 2>&1 &
sleep 3

if pgrep -f "python app.py" > /dev/null; then
    echo "   ✅ Serveur démarré (PID: $(pgrep -f 'python app.py'))"
else
    echo "   ❌ Échec démarrage serveur"
    exit 1
fi

echo ""
echo "============================================================"
echo "✅ CORRECTION TERMINÉE AVEC SUCCÈS"
echo "============================================================"
echo ""
echo "🧪 TESTS À FAIRE:"
echo "   1. BOUNGUELE Serge se déconnecte"
echo "   2. Il se reconnecte à http://192.168.1.109:5000/app"
echo "   3. Il DOIT maintenant voir sa copie avec note 3.5/20"
echo ""
echo "📊 VÉRIFICATION POSTGRESQL:"
echo "   sudo -u postgres psql exam_grader_db"
echo "   SELECT u.full_name, p.score FROM student_papers p"
echo "   JOIN users u ON p.student_id = u.id;"
echo ""
