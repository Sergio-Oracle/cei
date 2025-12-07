#!/usr/bin/env python3
"""
Script de synchronisation de la base de données PostgreSQL
"""
import psycopg2
from models import Base, engine
import os

# Connexion directe à PostgreSQL
conn = psycopg2.connect(
    dbname="exam_grader_db",
    user="exam_user",
    password="passer",
    host="localhost"
)
cursor = conn.cursor()

print("🔧 Synchronisation de la base de données...")
print("="*60)

# 1. Supprimer la colonne total_points si elle existe (elle n'est pas dans models.py)
print("1️⃣ Suppression des colonnes obsolètes...")
try:
    cursor.execute("ALTER TABLE subjects DROP COLUMN IF EXISTS total_points;")
    conn.commit()
    print("   ✅ Colonne 'total_points' supprimée")
except Exception as e:
    print(f"   ⚠️ Erreur: {e}")
    conn.rollback()

# 2. Vérifier que ec_id existe
print("\n2️⃣ Vérification de la colonne ec_id...")
cursor.execute("""
    SELECT column_name 
    FROM information_schema.columns 
    WHERE table_name='subjects' AND column_name='ec_id';
""")
if cursor.fetchone():
    print("   ✅ Colonne 'ec_id' présente")
else:
    print("   ❌ Colonne 'ec_id' manquante - ajout en cours...")
    cursor.execute("ALTER TABLE subjects ADD COLUMN ec_id INTEGER REFERENCES ecs(id);")
    conn.commit()
    print("   ✅ Colonne 'ec_id' ajoutée")

# 3. Afficher la structure finale
print("\n3️⃣ Structure finale de la table subjects:")
cursor.execute("""
    SELECT column_name, data_type, is_nullable
    FROM information_schema.columns
    WHERE table_name = 'subjects'
    ORDER BY ordinal_position;
""")
for row in cursor.fetchall():
    print(f"   - {row[0]}: {row[1]} (nullable: {row[2]})")

cursor.close()
conn.close()

print("\n" + "="*60)
print("✅ Synchronisation terminée!")
print("\n👉 Redémarrez maintenant avec: ./start_system.sh")
