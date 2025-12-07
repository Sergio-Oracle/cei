#!/usr/bin/env python3

# Lire app.py
with open('app.py', 'r') as f:
    lines = f.readlines()

# Trouver et remplacer la fonction login
new_lines = []
in_login_function = False
login_replaced = False

for i, line in enumerate(lines):
    if '@app.route(\'/api/auth/login\', methods=[\'POST\'])' in line:
        in_login_function = True
        new_lines.append(line)
        new_lines.append(lines[i+1])  # def login():
        new_lines.append(lines[i+2])  # try:
        new_lines.append(lines[i+3])  # data = request.json
        new_lines.append(lines[i+4])  # session = get_session()
        # Ajouter la nouvelle logique
        new_lines.append('\n')
        new_lines.append('        user = session.query(User).filter_by(email=data[\'email\']).first()\n')
        new_lines.append('\n')
        new_lines.append('        if not user:\n')
        new_lines.append('            session.close()\n')
        new_lines.append('            return jsonify({\'error\': \'Email ou mot de passe incorrect\'}), 401\n')
        new_lines.append('\n')
        new_lines.append('        # Vérifier le mot de passe avec bcrypt\n')
        new_lines.append('        import bcrypt as bcrypt_lib\n')
        new_lines.append('        try:\n')
        new_lines.append('            password_valid = bcrypt_lib.checkpw(\n')
        new_lines.append('                data[\'password\'].encode(\'utf-8\'),\n')
        new_lines.append('                user.password_hash.encode(\'utf-8\')\n')
        new_lines.append('            )\n')
        new_lines.append('        except Exception as e:\n')
        new_lines.append('            print(f"❌ Erreur vérification: {e}")\n')
        new_lines.append('            password_valid = False\n')
        new_lines.append('\n')
        new_lines.append('        if not password_valid:\n')
        new_lines.append('            session.close()\n')
        new_lines.append('            return jsonify({\'error\': \'Email ou mot de passe incorrect\'}), 401\n')
        
        # Sauter les anciennes lignes jusqu'à "if not user.is_active"
        j = i + 5
        while j < len(lines) and 'if not user.is_active' not in lines[j]:
            j += 1
        i = j - 1
        login_replaced = True
        continue
    
    if not login_replaced or i > 100:  # Seulement pour les 100 premières lignes
        new_lines.append(line)

# Écrire le fichier
with open('app.py', 'w') as f:
    f.writelines(new_lines)

print("✅ Route de login corrigée!")
