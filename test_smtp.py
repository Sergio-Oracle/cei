#!/usr/bin/env python3
import smtplib
import os

# Charger .env manuellement
env_vars = {}
with open('.env', 'r') as f:
    for line in f:
        line = line.strip()
        if line and not line.startswith('#') and '=' in line:
            key, value = line.split('=', 1)
            env_vars[key] = value

smtp_server = env_vars.get('SMTP_SERVER', 'smtp.gmail.com')
smtp_port = int(env_vars.get('SMTP_PORT', 587))
smtp_user = env_vars.get('SMTP_USERNAME', '')
smtp_pass = env_vars.get('SMTP_PASSWORD', '')

# Corriger username si nécessaire
if smtp_user and '@' not in smtp_user:
    smtp_user = smtp_user + '@gmail.com'

print("\n" + "="*60)
print("🧪 TEST CONNEXION SMTP GMAIL")
print("="*60)
print(f"📧 Server: {smtp_server}:{smtp_port}")
print(f"👤 Username: {smtp_user}")
print(f"🔑 Password: {smtp_pass[:4]}{'*' * (len(smtp_pass)-4) if len(smtp_pass) > 4 else '****'}")
print(f"📝 Longueur: {len(smtp_pass)} caractères")
print(f"⚠️  Espaces: {'OUI ❌' if ' ' in smtp_pass else 'NON ✅'}")
print("="*60)

if ' ' in smtp_pass:
    print("\n❌ ERREUR: Mot de passe contient des ESPACES !")
    print(f"   Actuel: '{smtp_pass}'")
    print(f"   Corrigé: '{smtp_pass.replace(' ', '')}'")
    exit(1)

if not smtp_user or not smtp_pass:
    print("\n❌ ERREUR: Variables SMTP manquantes")
    exit(1)

try:
    print("\n🔄 Connexion à Gmail...")
    server = smtplib.SMTP(smtp_server, smtp_port, timeout=10)
    print("   ✅ Socket établi")
    
    server.starttls()
    print("   ✅ TLS activé")
    
    server.login(smtp_user, smtp_pass)
    print("   ✅ Authentification réussie")
    
    server.quit()
    print("   ✅ Déconnexion propre")
    
    print("\n" + "="*60)
    print("🎉 SUCCÈS ! Configuration SMTP valide")
    print("="*60)
    print("\n✅ Vous pouvez envoyer des emails")
    print("📧 Testez en créant un utilisateur\n")
    exit(0)
    
except smtplib.SMTPAuthenticationError as e:
    print(f"\n❌ ERREUR AUTHENTIFICATION: {e}")
    print("\n📖 SOLUTIONS:")
    print("   1. Activer validation 2 étapes:")
    print("      https://myaccount.google.com/security")
    print("\n   2. Créer nouveau mot de passe application:")
    print("      https://myaccount.google.com/apppasswords")
    print("\n   3. Modifier .env:")
    print("      nano .env")
    print(f"      SMTP_USERNAME={smtp_user}")
    print("      SMTP_PASSWORD=xxxxxxxxxxxxxxxx")
    exit(1)
    
except Exception as e:
    print(f"\n❌ ERREUR: {e}")
    exit(1)
