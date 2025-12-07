#!/usr/bin/env python3
"""
Migration de la base de données : Ajouter colonnes manquantes
"""
import sqlite3
import os

DB_PATH = 'exam_grading.db'

def migrate_database():
    """Ajouter les colonnes manquantes à student_papers"""
    
    if not os.path.exists(DB_PATH):
        print(f"❌ Base de données {DB_PATH} introuvable!")
        return False
    
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    try:
        print("\n" + "="*60)
        print("🔧 MIGRATION DE LA BASE DE DONNÉES")
        print("="*60 + "\n")
        
        # Récupérer les colonnes actuelles
        cursor.execute("PRAGMA table_info(student_papers)")
        existing_columns = [row[1] for row in cursor.fetchall()]
        
        print(f"📋 Colonnes existantes: {len(existing_columns)}")
        for col in existing_columns:
            print(f"   - {col}")
        
        print("\n🔨 Ajout des colonnes manquantes...\n")
        
        # Liste des colonnes à ajouter
        new_columns = {
            'file_hash': 'TEXT',
            'extracted_student_name': 'TEXT',
            'email_sent': 'INTEGER DEFAULT 0'
        }
        
        added_count = 0
        
        for col_name, col_type in new_columns.items():
            if col_name not in existing_columns:
                try:
                    sql = f"ALTER TABLE student_papers ADD COLUMN {col_name} {col_type}"
                    cursor.execute(sql)
                    print(f"   ✅ Colonne ajoutée: {col_name} ({col_type})")
                    added_count += 1
                except sqlite3.OperationalError as e:
                    if "duplicate column name" in str(e).lower():
                        print(f"   ℹ️  Colonne déjà existante: {col_name}")
                    else:
                        raise
            else:
                print(f"   ℹ️  Colonne déjà existante: {col_name}")
        
        conn.commit()
        
        # Vérifier les colonnes après migration
        cursor.execute("PRAGMA table_info(student_papers)")
        final_columns = [row[1] for row in cursor.fetchall()]
        
        print(f"\n📊 Colonnes après migration: {len(final_columns)}")
        for col in final_columns:
            print(f"   - {col}")
        
        print("\n" + "="*60)
        print(f"✅ MIGRATION RÉUSSIE - {added_count} colonne(s) ajoutée(s)")
        print("="*60 + "\n")
        
        conn.close()
        return True
        
    except Exception as e:
        print(f"\n❌ Erreur lors de la migration: {e}")
        import traceback
        traceback.print_exc()
        conn.rollback()
        conn.close()
        return False

if __name__ == '__main__':
    import sys
    success = migrate_database()
    sys.exit(0 if success else 1)
