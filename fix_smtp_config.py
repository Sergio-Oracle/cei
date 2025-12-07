#!/usr/bin/env python3
"""
Corriger les noms de variables SMTP dans utils.py
"""
import re

with open('utils.py', 'r', encoding='utf-8') as f:
    content = f.read()

# Remplacer les anciens noms de variables par ceux du .env
replacements = {
    "os.getenv('SMTP_HOST'": "os.getenv('SMTP_SERVER'",
    "os.getenv('SMTP_USER'": "os.getenv('SMTP_USERNAME'",
    'os.getenv("SMTP_HOST"': 'os.getenv("SMTP_SERVER"',
    'os.getenv("SMTP_USER"': 'os.getenv("SMTP_USERNAME"',
}

modified = False
for old, new in replacements.items():
    if old in content:
        content = content.replace(old, new)
        modified = True
        print(f"✅ Remplacé: {old} → {new}")

if modified:
    # Sauvegarder
    with open('utils.py', 'w', encoding='utf-8') as f:
        f.write(content)
    print("\n✅ utils.py mis à jour avec les bons noms de variables")
else:
    print("ℹ️ Aucune modification nécessaire")

# Vérifier aussi que FROM_EMAIL est configuré
if 'FROM_EMAIL' not in content and 'SMTP_FROM_EMAIL' in content:
    content = content.replace('SMTP_FROM_EMAIL', 'FROM_EMAIL')
    with open('utils.py', 'w', encoding='utf-8') as f:
        f.write(content)
    print("✅ Variable FROM_EMAIL corrigée")

print("\n📋 Vérification finale des variables utilisées:")
import os
from dotenv import load_dotenv
load_dotenv()

print(f"SMTP_SERVER: {'✅' if os.getenv('SMTP_SERVER') else '❌'}")
print(f"SMTP_PORT: {'✅' if os.getenv('SMTP_PORT') else '❌'}")
print(f"SMTP_USERNAME: {'✅' if os.getenv('SMTP_USERNAME') else '❌'}")
print(f"SMTP_PASSWORD: {'✅' if os.getenv('SMTP_PASSWORD') else '❌'}")
print(f"SMTP_FROM_EMAIL: {'✅' if os.getenv('SMTP_FROM_EMAIL') else '❌'}")
