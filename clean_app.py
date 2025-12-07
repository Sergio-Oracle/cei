#!/usr/bin/env python3
import re

with open('app_broken.py', 'r') as f:
    content = f.read()

# Supprimer les blocs dupliqués après le if __name__ == '__main__':
# Trouver la première occurrence de if __name__
first_main = content.find("if __name__ == '__main__':")
if first_main != -1:
    # Garder seulement jusqu'à la première occurrence du main
    # et supprimer tout ce qui suit après la fin du app.run()
    end_of_main = content.find("app.run(debug=True, host='0.0.0.0', port=5000)", first_main)
    if end_of_main != -1:
        end_of_main += len("app.run(debug=True, host='0.0.0.0', port=5000)")
        content = content[:end_of_main]

with open('app.py', 'w') as f:
    f.write(content)

print("✅ Fichier app.py nettoyé!")
