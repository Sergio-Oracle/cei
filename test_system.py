"""
Script de test complet du système
"""
import requests
import os
from pathlib import Path

BASE_URL = "http://localhost:5000"
API_URL = f"{BASE_URL}/api"

class TestSystem:
    def __init__(self):
        self.token = None
        self.admin_id = None
        self.professor_id = None
        self.student_id = None
        self.formation_id = None
        self.semester_id = None
        self.ue_id = None
        self.ec_id = None
        self.subject_id = None
        self.paper_id = None
    
    def login(self, email, password):
        """Connexion"""
        response = requests.post(f"{API_URL}/auth/login", json={
            'email': email,
            'password': password
        })
        if response.status_code == 200:
            data = response.json()
            self.token = data['access_token']
            print(f"✅ Connexion réussie: {email}")
            return True
        print(f"❌ Échec connexion: {response.text}")
        return False
    
    def headers(self):
        return {'Authorization': f'Bearer {self.token}'}
    
    def test_create_formation(self):
        """Test création formation"""
        print("\n🧪 Test: Créer une formation")
        response = requests.post(f"{API_URL}/admin/formations", 
            headers=self.headers(),
            json={
                'code': 'TEST_FORMATION',
                'name': 'Formation de Test',
                'level': 'Master 1',
                'department': 'Test',
                'description': 'Formation pour tests automatisés'
            }
        )
        if response.status_code == 201:
            self.formation_id = response.json()['formation']['id']
            print(f"✅ Formation créée (ID: {self.formation_id})")
            return True
        print(f"❌ Échec: {response.text}")
        return False
    
    def test_create_semester(self):
        """Test création semestre"""
        print("\n🧪 Test: Créer un semestre")
        response = requests.post(f"{API_URL}/admin/semesters",
            headers=self.headers(),
            json={
                'formation_id': self.formation_id,
                'number': 1,
                'name': 'Semestre Test 1',
                'total_credits': 30
            }
        )
        if response.status_code == 201:
            self.semester_id = response.json()['semester']['id']
            print(f"✅ Semestre créé (ID: {self.semester_id})")
            return True
        print(f"❌ Échec: {response.text}")
        return False
    
    def test_create_ue(self):
        """Test création UE"""
        print("\n🧪 Test: Créer une UE")
        response = requests.post(f"{API_URL}/admin/ues",
            headers=self.headers(),
            json={
                'semester_id': self.semester_id,
                'code': 'TEST_UE1',
                'name': 'UE de Test',
                'credits': 6
            }
        )
        if response.status_code == 201:
            self.ue_id = response.json()['ue']['id']
            print(f"✅ UE créée (ID: {self.ue_id})")
            return True
        print(f"❌ Échec: {response.text}")
        return False
    
    def test_create_ec(self):
        """Test création EC"""
        print("\n🧪 Test: Créer un EC")
        response = requests.post(f"{API_URL}/admin/ecs",
            headers=self.headers(),
            json={
                'ue_id': self.ue_id,
                'code': 'TEST_EC1',
                'name': 'EC de Test',
                'cm': 10,
                'td': 10,
                'tp': 20,
                'tpe': 20,
                'vht': 60,
                'coefficient': 1
            }
        )
        if response.status_code == 201:
            self.ec_id = response.json()['ec']['id']
            print(f"✅ EC créé (ID: {self.ec_id})")
            return True
        print(f"❌ Échec: {response.text}")
        return False
    
    def test_create_subject(self):
        """Test création sujet"""
        print("\n🧪 Test: Créer un sujet")
        
        # Créer un fichier test
        test_file_path = '/tmp/test_subject.txt'
        with open(test_file_path, 'w') as f:
            f.write("""
EXAMEN DE TEST

Question 1 (10 points):
Expliquez le concept X.

Question 2 (10 points):
Démontrez le théorème Y.
""")
        
        with open(test_file_path, 'rb') as f:
            response = requests.post(f"{API_URL}/subjects/upload",
                headers=self.headers(),
                data={
                    'title': 'Sujet de Test',
                    'ec_id': self.ec_id
                },
                files={'file': f}
            )
        
        if response.status_code == 200:
            self.subject_id = response.json()['subject']['id']
            print(f"✅ Sujet créé (ID: {self.subject_id})")
            os.remove(test_file_path)
            return True
        print(f"❌ Échec: {response.text}")
        return False
    
    def test_upload_paper(self):
        """Test upload copie"""
        print("\n🧪 Test: Upload d'une copie")
        
        # Créer une copie test
        test_paper_path = '/tmp/test_paper.txt'
        with open(test_paper_path, 'w') as f:
            f.write("""
Nom: Jean TEST

Réponse Question 1:
Le concept X est important car...

Réponse Question 2:
Le théorème Y se démontre ainsi...
""")
        
        with open(test_paper_path, 'rb') as f:
            response = requests.post(f"{API_URL}/papers/upload",
                headers=self.headers(),
                data={
                    'subject_id': self.subject_id,
                    'student_name': 'Jean TEST'
                },
                files={'file': f}
            )
        
        if response.status_code == 200:
            result = response.json()
            self.paper_id = result['paper']['id']
            print(f"✅ Copie corrigée (ID: {self.paper_id})")
            print(f"   Note: {result['paper']['score']}/20")
            print(f"   Détection doublon: {result.get('duplicate_check', 'N/A')}")
            print(f"   Nom extrait: {result.get('extracted_name', 'N/A')}")
            os.remove(test_paper_path)
            return True
        print(f"❌ Échec: {response.text}")
        return False
    
    def test_duplicate_detection(self):
        """Test détection de doublon"""
        print("\n🧪 Test: Détection de doublon")
        
        # Réuploader la même copie
        test_paper_path = '/tmp/test_paper_duplicate.txt'
        with open(test_paper_path, 'w') as f:
            f.write("""
Nom: Jean TEST

Réponse Question 1:
Le concept X est important car...

Réponse Question 2:
Le théorème Y se démontre ainsi...
""")
        
        with open(test_paper_path, 'rb') as f:
            response = requests.post(f"{API_URL}/papers/upload",
                headers=self.headers(),
                data={
                    'subject_id': self.subject_id,
                    'student_name': 'Jean TEST'
                },
                files={'file': f}
            )
        
        os.remove(test_paper_path)
        
        if response.status_code == 400:
            error = response.json()
            if 'déjà été corrigée' in error.get('error', ''):
                print(f"✅ Doublon détecté correctement!")
                return True
        
        print(f"❌ Doublon non détecté: {response.text}")
        return False
    
    def test_export_pdf(self):
        """Test export PDF"""
        print("\n🧪 Test: Export PDF")
        response = requests.get(f"{API_URL}/papers/{self.paper_id}/export",
            headers=self.headers()
        )
        if response.status_code == 200:
            pdf_path = f'/tmp/test_export_{self.paper_id}.pdf'
            with open(pdf_path, 'wb') as f:
                f.write(response.content)
            size = os.path.getsize(pdf_path)
            print(f"✅ PDF exporté ({size} bytes)")
            return True
        print(f"❌ Échec export: {response.text}")
        return False
    
    def run_all_tests(self):
        """Exécuter tous les tests"""
        print("="*80)
        print("🧪 DÉBUT DES TESTS AUTOMATISÉS")
        print("="*80)
        
        if not self.login('admin@test.com', 'Admin123!'):
            print("❌ Impossible de se connecter")
            return False
        
        tests = [
            self.test_create_formation,
            self.test_create_semester,
            self.test_create_ue,
            self.test_create_ec,
            self.test_create_subject,
            self.test_upload_paper,
            self.test_duplicate_detection,
            self.test_export_pdf
        ]
        
        results = []
        for test in tests:
            try:
                results.append(test())
            except Exception as e:
                print(f"❌ Erreur: {e}")
                results.append(False)
        
        print("\n" + "="*80)
        print("📊 RÉSULTATS")
        print("="*80)
        print(f"✅ Réussis: {sum(results)}/{len(results)}")
        print(f"❌ Échoués: {len(results) - sum(results)}/{len(results)}")
        print("="*80)
        
        return all(results)

if __name__ == '__main__':
    tester = TestSystem()
    success = tester.run_all_tests()
    exit(0 if success else 1)
