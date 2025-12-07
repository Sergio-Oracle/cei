#!/usr/bin/env python3
"""
Réduire le timeout SMTP de 15s à 5s pour accélérer l'envoi d'emails
"""

def fix_utils_timeout():
    utils_path = '/home/serge/exam-grading-system/utils.py'
    
    with open(utils_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Remplacer timeout=15 par timeout=5
    if 'timeout=15' in content:
        content = content.replace('timeout=15', 'timeout=5')
        print("✅ Timeout réduit de 15s à 5s")
    else:
        print("⚠️ timeout=15 non trouvé dans utils.py")
        return False
    
    # Sauvegarder
    with open(utils_path, 'w', encoding='utf-8') as f:
        f.write(content)
    
    print(f"✅ Fichier {utils_path} mis à jour")
    return True

if __name__ == "__main__":
    print("🚀 Réduction du timeout SMTP pour accélérer l'envoi d'emails...")
    print("=" * 60)
    
    if fix_utils_timeout():
        print("\n✅ CORRECTION TERMINÉE")
        print("\n📋 Prochaines étapes:")
        print("1. Redémarrer le serveur Flask:")
        print("   pkill -f 'python app.py'")
        print("   cd /home/serge/exam-grading-system")
        print("   nohup python app.py > nohup.out 2>&1 &")
        print("\n2. Tester l'envoi d'email (devrait être 3x plus rapide)")
    else:
        print("\n❌ CORRECTION ÉCHOUÉE")
        print("Vérifiez manuellement le fichier utils.py")

