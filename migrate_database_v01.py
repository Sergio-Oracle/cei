from models import engine
from sqlalchemy import text

with engine.connect() as conn:
    conn.execute(text("ALTER TABLE student_papers ADD COLUMN reclamation_window_end TIMESTAMP;"))
    conn.execute(text("UPDATE student_papers SET reclamation_window_end = corrected_at + INTERVAL '7 days' WHERE corrected_at IS NOT NULL;"))
    conn.execute(text("ALTER TABLE reclamations ADD COLUMN ia_decision TEXT;"))
    conn.commit()
print("Migration terminée")
