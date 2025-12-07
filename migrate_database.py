#!/usr/bin/env python3
"""
Migration complète de la base de données PostgreSQL
- Ajoute file_hash, extracted_student_name, email_sent à student_papers
- Ajoute email_verified à users
- Ajoute reclamation_window_end à student_papers et met à jour les valeurs existantes
- Ajoute ia_decision à reclamations
"""
import psycopg2
import os
from dotenv import load_dotenv

load_dotenv()

DB_HOST = os.getenv('DB_HOST', 'localhost')
DB_NAME = os.getenv('DB_NAME', 'exam_grader_db')
DB_USER = os.getenv('DB_USER', 'exam_user')
DB_PASSWORD = os.getenv('DB_PASSWORD', 'passer')
DB_PORT = os.getenv('DB_PORT', '5432')

print("\n" + "="*60)
print("🔄 MIGRATION COMPLÈTE BASE DE DONNÉES")
print("="*60)

try:
    conn = psycopg2.connect(
        host=DB_HOST,
        database=DB_NAME,
        user=DB_USER,
        password=DB_PASSWORD,
        port=DB_PORT
    )
    cursor = conn.cursor()
    
    # Migrations pour student_papers
    cursor.execute("ALTER TABLE student_papers ADD COLUMN IF NOT EXISTS file_hash VARCHAR(64) UNIQUE;")
    print("✅ Colonne 'file_hash' ajoutée/vérifiée")
    
    cursor.execute("ALTER TABLE student_papers ADD COLUMN IF NOT EXISTS extracted_student_name VARCHAR(200);")
    print("✅ Colonne 'extracted_student_name' ajoutée/vérifiée")
    
    cursor.execute("ALTER TABLE student_papers ADD COLUMN IF NOT EXISTS email_sent BOOLEAN DEFAULT FALSE;")
    print("✅ Colonne 'email_sent' ajoutée/vérifiée")
    
    cursor.execute("ALTER TABLE student_papers ADD COLUMN IF NOT EXISTS reclamation_window_end TIMESTAMP;")
    print("✅ Colonne 'reclamation_window_end' ajoutée/vérifiée")
    
    cursor.execute("UPDATE student_papers SET reclamation_window_end = corrected_at + INTERVAL '7 days' WHERE corrected_at IS NOT NULL AND reclamation_window_end IS NULL;")
    print("✅ Mise à jour de 'reclamation_window_end' effectuée")
    
    # Migration pour users
    cursor.execute("ALTER TABLE users ADD COLUMN IF NOT EXISTS email_verified BOOLEAN DEFAULT FALSE;")
    print("✅ Colonne 'email_verified' ajoutée/vérifiée")
    
    # Migration pour reclamations
    cursor.execute("ALTER TABLE reclamations ADD COLUMN IF NOT EXISTS ia_decision TEXT;")
    print("✅ Colonne 'ia_decision' ajoutée/vérifiée")
    
    conn.commit()
    cursor.close()
    conn.close()
    
    print("\n✅ Migration complète terminée avec succès !")
    print("="*60 + "\n")

except Exception as e:
    print(f"\n❌ Erreur lors de la migration: {e}")
    print("="*60 + "\n")