#!/usr/bin/env python3
"""
Direct database fix - Add missing IA columns to reclamations table
"""

from app import db, app
from sqlalchemy import text

def fix_database():
    """Add missing IA columns to reclamations table"""
    
    print("\n" + "="*70)
    print("🔧 FIX DATABASE - Adding IA Columns")
    print("="*70 + "\n")
    
    with app.app_context():
        try:
            # Get the database connection
            connection = db.engine.connect()
            
            # List of columns to add
            columns_to_add = [
                ("ia_proposed_status", "VARCHAR(50)"),
                ("ia_proposed_score", "FLOAT"),
                ("ia_proposed_grade", "TEXT"),
                ("ia_proposed_reason", "TEXT"),
                ("ia_processed_at", "TIMESTAMP"),
            ]
            
            print("📝 Adding missing columns to reclamations table...\n")
            
            for col_name, col_type in columns_to_add:
                try:
                    sql = f"ALTER TABLE reclamations ADD COLUMN IF NOT EXISTS {col_name} {col_type};"
                    print(f"  → Adding {col_name}...", end=" ", flush=True)
                    connection.execute(text(sql))
                    connection.commit()
                    print("✅")
                except Exception as e:
                    print(f"⚠️  {str(e)[:50]}...")
                    connection.rollback()
            
            # Verify columns exist
            print("\n✅ Verifying columns were added...\n")
            result = connection.execute(text("""
                SELECT column_name FROM information_schema.columns 
                WHERE table_name = 'reclamations' 
                ORDER BY ordinal_position
            """))
            
            columns = [row[0] for row in result]
            print("📋 Columns in reclamations table:")
            for col in columns:
                status = "✅" if col.startswith('ia_') or col in ['id', 'paper_id', 'student_id', 'reason', 'status', 'response', 'ia_decision', 'responded_by_id', 'created_at', 'updated_at'] else "  "
                print(f"   {status} {col}")
            
            # Check if IA columns exist
            ia_columns = ['ia_proposed_status', 'ia_proposed_score', 'ia_proposed_grade', 'ia_proposed_reason', 'ia_processed_at']
            all_present = all(col in columns for col in ia_columns)
            
            connection.close()
            
            if all_present:
                print("\n" + "="*70)
                print("✅ DATABASE FIXED SUCCESSFULLY!")
                print("="*70)
                print("\n🚀 You can now start the server:")
                print("   python3 app.py\n")
                return True
            else:
                missing = [col for col in ia_columns if col not in columns]
                print(f"\n❌ Some columns still missing: {missing}")
                return False
                
        except Exception as e:
            print(f"\n❌ ERROR: {e}\n")
            return False

if __name__ == '__main__':
    import sys
    success = fix_database()
    sys.exit(0 if success else 1)
