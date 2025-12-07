"""
Script de migration pour ajouter les colonnes IA manquantes à la table reclamations
"""
import os
from dotenv import load_dotenv
import psycopg2

load_dotenv()

# Récupérer l'URL de la base de données
DATABASE_URL = os.getenv('DATABASE_URL', '')

# Extraire les informations de connexion
if DATABASE_URL.startswith('postgresql://'):
    # Format: postgresql://user:password@host:port/database
    parts = DATABASE_URL.replace('postgresql://', '').split('@')
    user_pass = parts[0].split(':')
    host_db = parts[1].split('/')
    host_port = host_db[0].split(':')
    
    conn_params = {
        'user': user_pass[0],
        'password': user_pass[1],
        'host': host_port[0],
        'port': host_port[1] if len(host_port) > 1 else '5432',
        'database': host_db[1]
    }
else:
    print("❌ URL de base de données invalide dans .env")
    exit(1)

print("🔧 Migration : Ajout des colonnes IA à la table reclamations")
print(f"📍 Connexion à : {conn_params['host']}:{conn_params['port']}/{conn_params['database']}")

try:
    # Connexion à PostgreSQL
    conn = psycopg2.connect(**conn_params)
    cursor = conn.cursor()
    
    # Vérifier les colonnes existantes
    cursor.execute("""
        SELECT column_name 
        FROM information_schema.columns 
        WHERE table_name = 'reclamations'
    """)
    existing_columns = [row[0] for row in cursor.fetchall()]
    print(f"\n📋 Colonnes existantes : {existing_columns}")
    
    # Liste des colonnes à ajouter
    columns_to_add = [
        ("ia_proposed_status", "VARCHAR(50)"),
        ("ia_proposed_score", "FLOAT"),
        ("ia_proposed_grade", "TEXT"),
        ("ia_proposed_reason", "TEXT"),
        ("ia_processed_at", "TIMESTAMP")
    ]
    
    added_count = 0
    
    for col_name, col_type in columns_to_add:
        if col_name not in existing_columns:
            print(f"➕ Ajout de la colonne : {col_name} ({col_type})")
            cursor.execute(f"""
                ALTER TABLE reclamations 
                ADD COLUMN {col_name} {col_type}
            """)
            added_count += 1
        else:
            print(f"✅ Colonne déjà présente : {col_name}")
    
    # Valider les changements
    conn.commit()
    
    # Vérifier le résultat
    cursor.execute("""
        SELECT column_name, data_type 
        FROM information_schema.columns 
        WHERE table_name = 'reclamations'
        ORDER BY ordinal_position
    """)
    
    print(f"\n✅ Migration terminée ! {added_count} colonne(s) ajoutée(s)")
    print("\n📋 Structure finale de la table reclamations :")
    for row in cursor.fetchall():
        print(f"   - {row[0]} : {row[1]}")
    
    cursor.close()
    conn.close()
    
    print("\n🎉 Migration réussie !")
    print("🚀 Vous pouvez maintenant relancer l'application avec : python app.py")

except psycopg2.Error as e:
    print(f"\n❌ Erreur PostgreSQL : {e}")
    print("\n💡 Assurez-vous que :")
    print("   1. PostgreSQL est en cours d'exécution")
    print("   2. Les identifiants dans .env sont corrects")
    print("   3. La base de données existe")
    exit(1)

except Exception as e:
    print(f"\n❌ Erreur : {e}")
    exit(1)
