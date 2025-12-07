#!/usr/bin/env python3
from models import get_session, User, UserRole
from flask_bcrypt import Bcrypt
from flask import Flask

app = Flask(__name__)
bcrypt = Bcrypt(app)

session = get_session()

# Supprimer l'ancien admin
old_admin = session.query(User).filter_by(email='serge@rtn.sn').first()
if old_admin:
    session.delete(old_admin)
    session.commit()
    print("🗑️ Ancien admin supprimé")

# Créer le nouvel admin avec Flask-Bcrypt
hashed = bcrypt.generate_password_hash('passer').decode('utf-8')
new_admin = User(
    email='serge@rtn.sn',
    password_hash=hashed,
    full_name='serge',
    role=UserRole.ADMIN
)

session.add(new_admin)
session.commit()

print("\n✅ Admin recréé avec Flask-Bcrypt!")
print("   Email: serge@rtn.sn")
print("   Password: passer")

session.close()
