#!/bin/bash

echo "============================================================"
echo "🎓 DÉMARRAGE DU SYSTÈME DE NOTATION AVANCÉ"
echo "============================================================"
echo ""

# Arrêter les processus existants
echo "🛑 Arrêt des processus existants..."
pkill -f "python app.py" 2>/dev/null

# Attendre un peu
sleep 2

# Démarrer l'application
echo "🚀 Démarrage de l'application..."
cd /home/serge/exam-grading-system

# Activer l'environnement virtuel si existant
if [ -d ".venv" ]; then
    source .venv/bin/activate
fi

# Démarrer en arrière-plan
nohup python app.py > nohup.out 2>&1 &

echo "✅ Serveur démarré (PID: $!)"
echo ""
echo "📊 URLs d'accès:"
echo "   http://localhost:5000"
echo "   http://192.168.1.109:5000"
echo ""
echo "📝 Logs en temps réel:"
echo "   tail -f nohup.out"
echo ""
