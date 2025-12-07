// Variables globales
let currentUser = null;
let authToken = null;
// Configuration des requêtes avec JWT
async function authenticatedFetch(url, options = {}) {
    const headers = { 'Content-Type': 'application/json', ...options.headers };
    if (authToken) headers['Authorization'] = `Bearer ${authToken}`;
    const config = { ...options, headers };
    const response = await fetch(url, config);
    if (response.status === 401 || response.status === 422) {
        localStorage.removeItem('authToken');
        authToken = null;
        currentUser = null;
        showLogin();
        throw new Error('Session expirée');
    }
    return response;
}
// Initialisation
document.addEventListener('DOMContentLoaded', function() {
    authToken = localStorage.getItem('authToken');
    if (authToken) {
        verifyToken();
    } else {
        showLogin();
    }
    document.getElementById('login-form').addEventListener('submit', handleLogin);
    document.getElementById('register-form').addEventListener('submit', handleRegister);
});
// Authentification
async function handleLogin(e) {
    e.preventDefault();
    const email = document.getElementById('login-email').value;
    const password = document.getElementById('login-password').value;
    showLoader(true);
    try {
        const response = await fetch('/api/auth/login', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ email, password })
        });
        const data = await response.json();
        if (data.success) {
            authToken = data.access_token;
            currentUser = data.user;
            localStorage.setItem('authToken', authToken);
            showApp();
        } else {
            showAlert('Erreur: ' + data.error, 'error');
        }
    } catch (error) {
        showAlert('Erreur: ' + error.message, 'error');
    } finally {
        showLoader(false);
    }
}
async function handleRegister(e) {
    e.preventDefault();
    showLoader(true);
    try {
        const response = await fetch('/api/auth/register', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                full_name: document.getElementById('register-name').value,
                email: document.getElementById('register-email').value,
                password: document.getElementById('register-password').value
            })
        });
        const data = await response.json();
        if (data.success) {
            showAlert('Inscription réussie!', 'success');
            showLogin();
        } else {
            showAlert('Erreur: ' + data.error, 'error');
        }
    } catch (error) {
        showAlert('Erreur: ' + error.message, 'error');
    } finally {
        showLoader(false);
    }
}
async function verifyToken() {
    try {
        const response = await authenticatedFetch('/api/auth/me');
        if (response.ok) {
            currentUser = await response.json();
            showApp();
        } else {
            localStorage.removeItem('authToken');
            authToken = null;
            showLogin();
        }
    } catch (error) {
        localStorage.removeItem('authToken');
        authToken = null;
        showLogin();
    }
}
function logout() {
    localStorage.removeItem('authToken');
    authToken = null;
    currentUser = null;
    window.location.reload();
}
function showLogin() {
    document.getElementById('login-screen').style.display = 'flex';
    document.getElementById('register-screen').style.display = 'none';
    document.getElementById('app-screen').style.display = 'none';
}
function showRegister() {
    document.getElementById('login-screen').style.display = 'none';
    document.getElementById('register-screen').style.display = 'flex';
    document.getElementById('app-screen').style.display = 'none';
}
function showApp() {
    document.getElementById('login-screen').style.display = 'none';
    document.getElementById('register-screen').style.display = 'none';
    document.getElementById('app-screen').style.display = 'block';
    document.getElementById('user-name').textContent = currentUser.full_name;
    document.getElementById('user-role').textContent = getRoleLabel(currentUser.role);
    loadNavigation();
    loadDashboard();
}
function getRoleLabel(role) {
    const labels = { 'admin': '👑 Administrateur', 'professor': '👨‍🏫 Professeur', 'student': '👨‍🎓 Étudiant' };
    return labels[role] || role;
}
// Navigation
function loadNavigation() {
    const nav = document.getElementById('main-nav');
    let tabs = '';
    if (currentUser.role === 'admin') {
        tabs = `<div class="nav-tabs">
            <button class="nav-tab active" onclick="loadDashboard()"><i class="fa fa-chart-line"></i> Dashboard</button>
            <button class="nav-tab" onclick="loadUsers()"><i class="fa fa-users"></i> Utilisateurs</button>
            <button class="nav-tab" onclick="loadSubjects()"><i class="fa fa-file-alt"></i> Sujets</button>
            <button class="nav-tab" onclick="loadMaquette()"><i class="fa fa-layer-group"></i> Maquette</button>
            <button class="nav-tab" onclick="loadECAssignments()"><i class="fa fa-link"></i> Affectations EC</button>
            <button class="nav-tab" onclick="loadStudentEnrollments()"><i class="fa fa-user-graduate"></i> Inscriptions UE</button>
            <button class="nav-tab" onclick="loadReclamations()"><i class="fa fa-triangle-exclamation"></i> Réclamations</button>
        </div>`;
    } else if (currentUser.role === 'professor') {
        tabs = `<div class="nav-tabs">
            <button class="nav-tab active" onclick="loadDashboard()"><i class="fa fa-chart-line"></i> Dashboard</button>
            <button class="nav-tab" onclick="loadCreateSubject()"><i class="fa fa-plus-circle"></i> Créer Sujet</button>
            <button class="nav-tab" onclick="loadCorrectPapers()"><i class="fa fa-pencil-alt"></i> Corriger</button>
            <button class="nav-tab" onclick="loadMySubjects()"><i class="fa fa-book"></i> Mes Sujets</button>
            <button class="nav-tab" onclick="loadViewResults()"><i class="fa fa-chart-bar"></i> Résultats</button>
            <button class="nav-tab" onclick="loadReclamations()"><i class="fa fa-triangle-exclamation"></i> Réclamations</button>
        </div>`;
    } else {
        tabs = `<div class="nav-tabs">
            <button class="nav-tab active" onclick="loadDashboard()"><i class="fa fa-chart-line"></i> Mes Notes</button>
            <button class="nav-tab" onclick="loadMyReclamations()"><i class="fa fa-exclamation-circle"></i> Mes Réclamations</button>
        </div>`;
    }
    nav.innerHTML = tabs;
}
function setActiveTab(button) {
    document.querySelectorAll('.nav-tab').forEach(tab => tab.classList.remove('active'));
    if (button) button.classList.add('active');
}
// Dashboard
async function loadDashboard() {
    if (window.event && window.event.target) setActiveTab(window.event.target);
    if (currentUser.role === 'admin') await loadAdminDashboard();
    else if (currentUser.role === 'professor') await loadProfessorDashboard();
    else await loadStudentDashboard();
}
async function loadAdminDashboard() {
    showLoader(true);
    try {
        const response = await authenticatedFetch('/api/admin/dashboard');
        if (!response.ok) {
            throw new Error(await response.text());
        }
        const data = await response.json();
        document.getElementById('main-content').innerHTML = `
            <div class="page-header"><h2>📊 Tableau de Bord Administrateur</h2></div>
            <div class="grid">
                <div class="stat-card"><div class="stat-label">Total Utilisateurs</div><div class="stat-value">${data.total_users || 0}</div></div>
                <div class="stat-card"><div class="stat-label">Étudiants</div><div class="stat-value">${data.total_students || 0}</div></div>
                <div class="stat-card"><div class="stat-label">Professeurs</div><div class="stat-value">${data.total_professors || 0}</div></div>
                <div class="stat-card"><div class="stat-label">Sujets</div><div class="stat-value">${data.total_subjects || 0}</div></div>
                <div class="stat-card"><div class="stat-label">Copies</div><div class="stat-value">${data.total_papers || 0}</div></div>
                <div class="stat-card"><div class="stat-label">Copies Corrigées</div><div class="stat-value">${data.total_corrected_papers || 0}</div></div>
                <div class="stat-card"><div class="stat-label">Réclamations</div><div class="stat-value">${data.pending_reclamations || 0}</div></div>
            </div>
            <div style="margin-top:16px;">
                <button class="btn btn-primary" onclick="loadAdminCorrectedPapers()">📄 Voir copies corrigées récentes</button>
            </div>
        `;
    } catch (error) {
        showAlert('Erreur lors du chargement du dashboard: ' + error.message, 'error');
        document.getElementById('main-content').innerHTML = `
            <div class="page-header"><h2>📊 Tableau de Bord Administrateur</h2></div>
            <div class="alert alert-error">Erreur de chargement des données. Veuillez vérifier la base de données ou réessayer.</div>
        `;
    } finally {
        showLoader(false);
    }
}
async function loadProfessorDashboard() {
    showLoader(true);
    try {
        const response = await authenticatedFetch('/api/professor/dashboard');
        if (!response.ok) {
            throw new Error(await response.text());
        }
        const data = await response.json();
        document.getElementById('main-content').innerHTML = `
            <div class="page-header">
                <h2>📊 Tableau de Bord Professeur</h2>
                <p>Bienvenue ${currentUser.full_name}</p>
            </div>
            <div class="grid">
                <div class="stat-card"><div class="stat-label">Mes Sujets</div><div class="stat-value">${data.my_subjects}</div></div>
                <div class="stat-card"><div class="stat-label">Copies Corrigées</div><div class="stat-value">${data.papers_corrected}</div></div>
            </div>
            <div class="card mt-3">
                <div class="card-header"><h3>🚀 Actions Rapides</h3></div>
                <div class="d-flex gap-2">
                    <button class="btn btn-primary" onclick="loadCreateSubject()">📝 Créer un Sujet</button>
                    <button class="btn btn-success" onclick="loadCorrectPapers()">✍️ Corriger des Copies</button>
                </div>
            </div>
        `;
    } catch (error) {
        showAlert('Erreur: ' + error.message, 'error');
    } finally {
        showLoader(false);
    }
}
async function loadAdminCorrectedPapers() {
    if (window.event && window.event.target) setActiveTab(window.event.target);
    showLoader(true);
    try {
        const response = await authenticatedFetch('/api/admin/corrected_papers');
        if (!response.ok) throw new Error(await response.text());
        const data = await response.json();
        let html = `<div class="page-header"><h2>📄 Copies corrigées récentes</h2></div>`;
        if (!data.papers || data.papers.length === 0) {
            html += `<div class="alert alert-info">Aucune copie corrigée récemment.</div>`;
        } else {
            html += `<table class="user-table"><thead><tr><th>Étudiant</th><th>Email</th><th>Sujet</th><th>Note</th><th>Date</th><th>Actions</th></tr></thead><tbody>`;
            data.papers.forEach(p => {
                html += `<tr>
                    <td>${p.student_name}</td>
                    <td>${p.student_email}</td>
                    <td>${p.subject_title}</td>
                    <td>${p.score !== null ? p.score + '/20' : 'N/A'}</td>
                    <td>${p.corrected_at ? new Date(p.corrected_at).toLocaleString('fr-FR') : 'N/A'}</td>
                    <td><button class="btn btn-sm btn-primary" onclick="viewPaperDetail(${p.id})">📄 Détail</button></td>
                </tr>`;
            });
            html += `</tbody></table>`;
        }
        document.getElementById('main-content').innerHTML = html;
    } catch (error) {
        showAlert('Erreur: ' + error.message, 'error');
    } finally {
        showLoader(false);
    }
}
async function loadStudentDashboard() {
    showLoader(true);
    try {
        const response = await authenticatedFetch('/api/student/papers');
        if (!response.ok) {
            throw new Error(await response.text());
        }
        const papers = await response.json();
        const content = document.getElementById('main-content');

        if (papers.length === 0) {
            content.innerHTML = `
                <div class="page-header"><h2>📊 Mes Notes</h2><p>Bienvenue ${currentUser.full_name}</p></div>
                <div class="alert alert-info">Vous n'avez pas encore de copies corrigées.</div>
            `;
        } else {
            const scores = papers.filter(p => p.score).map(p => p.score);
            const average = scores.length > 0 ? (scores.reduce((a, b) => a + b, 0) / scores.length).toFixed(2) : 0;

            let papersHTML = papers.map(paper => {
                const scoreClass = paper.score >= 10 ? 'success' : 'danger';
                return `<tr>
                    <td>${paper.subject_title}</td>
                    <td><span class="status-badge ${scoreClass}">${paper.score ? paper.score + '/20' : 'En attente'}</span></td>
                    <td>${new Date(paper.created_at).toLocaleDateString('fr-FR')}</td>
                    <td>
                        ${paper.score ? `
                            <button class="btn btn-sm btn-success" onclick="exportPaperPDF(${paper.id})" title="Télécharger la copie corrigée">
                                📄 Export PDF
                            </button>
                            <button class="btn btn-sm btn-warning" onclick="showCreateReclamationModal(${paper.id})" title="Contester la note">
                                ⚠️ Réclamer
                            </button>
                        ` : '<span style="color: #94a3b8;">En attente de correction</span>'}
                    </td>
                </tr>`;
            }).join('');

            content.innerHTML = `
                <div class="page-header"><h2>📊 Mes Notes</h2><p>Bienvenue ${currentUser.full_name}</p></div>
                <div class="grid">
                    <div class="stat-card"><div class="stat-label">Copies</div><div class="stat-value">${papers.length}</div></div>
                    <div class="stat-card"><div class="stat-label">Moyenne</div><div class="stat-value">${average}/20</div></div>
                </div>
                <div class="card mt-3">
                    <div class="card-header"><h3>📄 Mes Copies</h3></div>
                    <table><thead><tr><th>Sujet</th><th>Note</th><th>Date</th><th>Actions</th></tr></thead><tbody>${papersHTML}</tbody></table>
                </div>
            `;
        }
    } catch (error) {
        showAlert('Erreur: ' + error.message, 'error');
    } finally {
        showLoader(false);
    }
}
// ============================================================================
// GESTION DE LA MAQUETTE PÉDAGOGIQUE
// ============================================================================
async function loadMaquette() {
    if (window.event && window.event.target) setActiveTab(window.event.target);
    showLoader(true);
    try {
        const response = await authenticatedFetch('/api/formations');
        const formations = await response.json();
        let formationsHTML = '';
        for (const formation of formations) {
            formationsHTML += `
                <div class="card mb-3">
                    <div class="card-header">
                        <h3>🎓 ${formation.name}</h3>
                        <p><strong>Code:</strong> ${formation.code} | <strong>Niveau:</strong> ${formation.level}</p>
                    </div>
                    <button class="btn btn-primary btn-sm" onclick="loadFormationDetails(${formation.id})">📚 Voir les semestres</button>
                </div>
            `;
        }
        document.getElementById('main-content').innerHTML = `
            <div class="page-header">
                <h2>📚 Maquette Pédagogique</h2>
                <p>Gestion des formations, UE et EC</p>
            </div>
            ${formationsHTML}
        `;
    } catch (error) {
        showAlert('Erreur: ' + error.message, 'error');
    } finally {
        showLoader(false);
    }
}
async function loadFormationDetails(formationId) {
    showLoader(true);
    try {
        const response = await authenticatedFetch(`/api/formations/${formationId}/semesters`);
        const semesters = await response.json();
        let semestersHTML = '';
        for (const semester of semesters) {
            const uesResponse = await authenticatedFetch(`/api/semesters/${semester.id}/ues`);
            const ues = await uesResponse.json();
            let uesHTML = '<ul class="ue-list">';
            for (const ue of ues) {
                uesHTML += `<li><strong>${ue.code}:</strong> ${ue.name} (${ue.credits} crédits) - ${ue.ecs_count} EC(s)</li>`;
            }
            uesHTML += '</ul>';
            semestersHTML += `
                <div class="card mb-3">
                    <div class="card-header">
                        <h4>📖 ${semester.name} (${semester.total_credits} crédits)</h4>
                    </div>
                    ${uesHTML}
                </div>
            `;
        }
        showModal(`
            <h2>📚 Détails de la Formation</h2>
            ${semestersHTML}
            <button class="btn btn-secondary mt-2" onclick="closeModal()">Fermer</button>
        `, '900px');
    } catch (error) {
        showAlert('Erreur: ' + error.message, 'error');
    } finally {
        showLoader(false);
    }
}
// ============================================================================
// CRÉATION DE SUJET AVEC SÉLECTEUR D'EC
// ============================================================================
async function loadCreateSubject() {
    if (window.event && window.event.target) setActiveTab(window.event.target);
    showLoader(true);
    try {
        // Charger tous les ECs pour le sélecteur
        const ecsResponse = await authenticatedFetch('/api/ecs');
        const ecs = await ecsResponse.json();
        let ecsOptions = '<option value="">-- Optionnel: Lier à un EC --</option>';
        ecs.forEach(ec => {
            ecsOptions += `<option value="${ec.id}">${ec.ue_code} - ${ec.code}: ${ec.name}</option>`;
        });
        document.getElementById('main-content').innerHTML = `
            <div class="page-header">
                <h2>📝 Créer un Sujet d'Examen</h2>
                <p>Uploadez un fichier PDF, DOCX ou TXT contenant le sujet</p>
            </div>
            <div class="card">
                <form id="create-subject-form">
                    <div class="form-group">
                        <label>📌 Élément Constitutif (EC)</label>
                        <select id="subject-ec">${ecsOptions}</select>
                        <small class="form-help">Associez ce sujet à un EC de la maquette pédagogique</small>
                    </div>
                    <div class="form-group">
                        <label>Titre du Sujet *</label>
                        <input type="text" id="subject-title" required placeholder="Ex: Examen Blockchain">
                    </div>
                    <div class="form-group">
                        <label>Fichier du Sujet (PDF, DOCX, TXT) *</label>
                        <input type="file" id="subject-file" accept=".pdf,.docx,.doc,.txt" required>
                        <small class="form-help">Le système analysera automatiquement le sujet et générera un barème de notation</small>
                    </div>
                    <div class="d-flex gap-2">
                        <button type="submit" class="btn btn-primary">📝 Créer le Sujet</button>
                        <button type="button" class="btn btn-secondary" onclick="loadDashboard()">Annuler</button>
                    </div>
                </form>
            </div>
        `;
        document.getElementById('create-subject-form').addEventListener('submit', handleCreateSubject);
    } catch (error) {
        showAlert('Erreur: ' + error.message, 'error');
    } finally {
        showLoader(false);
    }
}
async function handleCreateSubject(e) {
    e.preventDefault();
    showLoader(true);
    const title = document.getElementById('subject-title').value;
    const ecId = document.getElementById('subject-ec').value;
    const fileInput = document.getElementById('subject-file');
    const file = fileInput.files[0];
    if (!file) {
        showAlert('Veuillez sélectionner un fichier', 'error');
        showLoader(false);
        return;
    }
    const formData = new FormData();
    formData.append('title', title);
    if (ecId) formData.append('ec_id', ecId);
    formData.append('file', file);
    try {
        const response = await fetch('/api/subjects/upload', {
            method: 'POST',
            headers: { 'Authorization': `Bearer ${authToken}` },
            body: formData
        });
        const data = await response.json();
        if (data.success) {
            showAlert('Sujet créé avec succès! Le barème a été généré automatiquement.', 'success');
            loadMySubjects();
        } else {
            showAlert('Erreur: ' + data.error, 'error');
        }
    } catch (error) {
        showAlert('Erreur: ' + error.message, 'error');
    } finally {
        showLoader(false);
    }
}
// ============================================================================
// CORRECTION DE COPIES (avec accès dossier amélioré)
// ============================================================================
async function loadCorrectPapers() {
    if (window.event && window.event.target) setActiveTab(window.event.target);
    showLoader(true);
    try {
        const subjectsResponse = await authenticatedFetch('/api/subjects');
        const subjects = await subjectsResponse.json();
        if (subjects.length === 0) {
            document.getElementById('main-content').innerHTML = `
                <div class="page-header">
                    <h2>✍️ Corriger des Copies</h2>
                </div>
                <div class="alert alert-warning">
                    ⚠️ Vous n'avez créé aucun sujet. Veuillez d'abord créer un sujet d'examen.
                    <br><br>
                    <button class="btn btn-primary" onclick="loadCreateSubject()">➕ Créer un Sujet</button>
                </div>
            `;
            showLoader(false);
            return;
        }
        const subjectsOptions = subjects.map(s => {
            const ecInfo = s.ec_code ? ` [${s.ec_code}]` : '';
            return `<option value="${s.id}">${s.title}${ecInfo}</option>`;
        }).join('');
        document.getElementById('main-content').innerHTML = `
            <div class="page-header">
                <h2>✍️ Corriger des Copies</h2>
                <p>Correction automatique avec IA</p>
            </div>
            <div class="card mb-3">
                <div class="card-header"><h3>📄 Correction d'une Seule Copie</h3></div>
                <form id="single-correction-form">
                    <div class="form-group">
                        <label>Sujet d'Examen *</label>
                        <select id="single-subject" required>
                            <option value="">-- Choisir un sujet --</option>
                            ${subjectsOptions}
                        </select>
                    </div>
                    <div class="form-group">
                        <label>Nom de l'Étudiant *</label>
                        <input type="text" id="single-student-name" placeholder="Ex: Jean Dupont" required>
                    </div>
      
                 <div class="form-group">
                        <label>Copie de l'Étudiant (PDF, DOCX, TXT) *</label>
                        <input type="file" id="single-paper-file" accept=".pdf,.docx,.doc,.txt" required>
                    </div>
                    <button type="submit" class="btn btn-primary">Corriger cette Copie</button>
                </form>
            </div>
            <div class="card">
                <div class="card-header">
                    <h3>📚 Correction en Lot (Plusieurs Copies)</h3>
                    <p style="color: #64748b; font-size: 14px; margin-top: 8px;">
                        💡 Sélectionnez plusieurs fichiers à la fois ou glissez-déposez un dossier complet
                    </p>
                </div>
                <form id="batch-correction-form">
                    <div class="form-group">
                        <label>Sujet d'Examen *</label>
                        <select id="batch-subject" required>
                            <option value="">-- Choisir un sujet --</option>
                            ${subjectsOptions}
                        </select>
                    </div>
                    <div class="form-group">
                        <label>Copies des Étudiants (PDF, DOCX, TXT) *</label>
                        <input type="file" id="batch-papers-files" accept=".pdf,.docx,.doc,.txt" multiple required
                               webkitdirectory directory>
                        <small class="form-help">
                            💡 <strong>Astuce:</strong> Nommez vos fichiers avec le nom de l'étudiant (ex: copie_jean_dupont.pdf)<br>
                            📁 Vous pouvez aussi sélectionner un dossier entier contenant toutes les copies
                        </small>
                    </div>
                    <div class="form-group">
                        <label><input type="checkbox" id="batch-auto-extract" checked> Extraire automatiquement les noms depuis les copies et envoyer les emails aux étudiants (si adresse valide)</label>
                    </div>
                    <button type="submit" class="btn btn-success">📚 Corriger Toutes les Copies</button>
                </form>
            </div>
            <div id="correction-results" class="card mt-3" style="display: none;">
                <div class="card-header"><h3>📊 Résultats</h3></div>
                <div id="correction-results-content"></div>
            </div>
        `;
        document.getElementById('single-correction-form').addEventListener('submit', handleSingleCorrection);
        document.getElementById('batch-correction-form').addEventListener('submit', handleBatchCorrection);
    } catch (error) {
        showAlert('Erreur: ' + error.message, 'error');
    } finally {
        showLoader(false);
    }
}
async function handleSingleCorrection(e) {
    e.preventDefault();
    showLoader(true);
    const subjectId = document.getElementById('single-subject').value;
    const studentName = document.getElementById('single-student-name').value;
    const fileInput = document.getElementById('single-paper-file');
    const file = fileInput.files[0];
    if (!file) {
        showAlert('Veuillez sélectionner un fichier', 'error');
        showLoader(false);
        return;
    }
    const formData = new FormData();
    formData.append('subject_id', subjectId);
    formData.append('student_name', studentName);
    formData.append('file', file);
    try {
        const response = await fetch('/api/papers/upload', {
            method: 'POST',
            headers: { 'Authorization': `Bearer ${authToken}` },
            body: formData
        });
        const data = await response.json();
        if (data.success) {
            showAlert(`Copie corrigée! Note: ${data.paper.score}/20`, 'success');
            document.getElementById('correction-results').style.display = 'block';
            document.getElementById('correction-results-content').innerHTML = `
                <div class="alert alert-success">
                    <strong>✅ Correction réussie!</strong><br>
                    Note attribuée: <strong>${data.paper.score}/20</strong>
                </div>
            `;
            e.target.reset();
        } else {
            showAlert('Erreur: ' + data.error, 'error');
        }
    } catch (error) {
        showAlert('Erreur: ' + error.message, 'error');
    } finally {
        showLoader(false);
    }
}
async function handleBatchCorrection(e) {
    e.preventDefault();
    showLoader(true);
    const subjectId = document.getElementById('batch-subject').value;
    const filesInput = document.getElementById('batch-papers-files');
    const files = filesInput.files;
    if (files.length === 0) {
        showAlert('Veuillez sélectionner au moins un fichier', 'error');
        showLoader(false);
        return;
    }
    showAlert(`📚 Correction de ${files.length} copie(s) en cours... Veuillez patienter.`, 'info');
    const formData = new FormData();
    formData.append('subject_id', subjectId);
    const autoExtract = document.getElementById('batch-auto-extract') ? document.getElementById('batch-auto-extract').checked : false;
    formData.append('auto_extract', autoExtract ? '1' : '0');
    for (let i = 0; i < files.length; i++) {
        formData.append('files', files[i]);
    }
    try {
        const response = await fetch('/api/papers/upload-batch', {
            method: 'POST',
            headers: { 'Authorization': `Bearer ${authToken}` },
            body: formData
        });
        const data = await response.json();
        if (data.success) {
            showAlert(`Correction terminée! ${data.corrected} copie(s) corrigée(s)`, 'success');
            let resultsHTML = `<div class="alert alert-success"><strong>✅ ${data.corrected} copie(s) corrigée(s)</strong></div>`;
            if (data.results.length > 0) {
                resultsHTML += '<table><thead><tr><th>Fichier</th><th>Étudiant</th><th>Note</th><th>Statut</th></tr></thead><tbody>';
                data.results.forEach(result => {
                    const scoreClass = result.score >= 10 ? 'success' : 'danger';
                    resultsHTML += `<tr>
                        <td>${result.filename}</td>
                        <td>${result.student_name}</td>
                        <td><span class="status-badge ${scoreClass}">${result.score}/20</span></td>
                        <td>✅ Corrigée</td>
                    </tr>`;
                });
                resultsHTML += '</tbody></table>';
            }
            if (data.errors > 0) {
                resultsHTML += `<div class="alert alert-warning mt-2"><strong>⚠️ ${data.errors} erreur(s)</strong><br>${data.error_details.join('<br>')}</div>`;
            }
            document.getElementById('correction-results').style.display = 'block';
            document.getElementById('correction-results-content').innerHTML = resultsHTML;
            e.target.reset();
        } else {
            showAlert('Erreur: ' + data.error, 'error');
        }
    } catch (error) {
        showAlert('Erreur: ' + error.message, 'error');
    } finally {
        showLoader(false);
    }
}
// ============================================================================
// GESTION DES UTILISATEURS (Admin)
// ============================================================================
// [Le reste du code continue dans le prochain message - partie trop longue]
// ============================================================================
// GESTION DES UTILISATEURS (ADMIN)
// ============================================================================
async function loadUsers() {
    if (window.event && window.event.target) setActiveTab(window.event.target);
    showLoader(true);
   
    try {
        const response = await authenticatedFetch('/api/admin/users');
        const users = await response.json();
       
        // Séparer par rôle
        const students = users.filter(u => u.role === 'student');
        const professors = users.filter(u => u.role === 'professor');
        const admins = users.filter(u => u.role === 'admin');
       
        let html = `
            <div class="user-management">
                <div class="user-header">
                    <h2>👥 Gestion des Utilisateurs</h2>
                    <div class="user-stats">
                        <span>👑 ${admins.length} admin(s)</span>
                        <span>👨‍🏫 ${professors.length} professeur(s)</span>
                        <span>👨‍🎓 ${students.length} étudiant(s)</span>
                    </div>
                </div>
                <div class="create-buttons">
                    <button onclick="showCreateUserModal('student')" class="btn btn-primary">
                        ➕ Créer Étudiant
                    </button>
                    <button onclick="showCreateUserModal('professor')" class="btn btn-primary">
                        ➕ Créer Professeur
                    </button>
                </div>
        `;
       
        // Section ADMINISTRATEURS
        if (admins.length > 0) {
            html += `
                <div class="user-section">
                    <h3>👑 Administrateurs (${admins.length})</h3>
                    <table class="user-table">
                        <thead>
                            <tr>
                                <th>Nom</th>
                                <th>Email</th>
                                <th>Statut</th>
                                <th>Actions</th>
                            </tr>
                        </thead>
                        <tbody>
            `;
           
            admins.forEach(user => {
                html += `
                    <tr>
                        <td>${user.full_name}</td>
                        <td>${user.email}</td>
                        <td>${user.is_active ? '✅ Actif' : '❌ Inactif'}</td>
                        <td>
                            <button onclick="showEditUserModal(${user.id})" class="btn-icon">✏️ Modifier</button>
                        </td>
                    </tr>
                `;
            });
           
            html += `</tbody></table></div>`;
        }
       
        // Section PROFESSEURS
        html += `
            <div class="user-section">
                <h3>👨‍🏫 Professeurs (${professors.length})</h3>
        `;
       
        if (professors.length === 0) {
            html += `<p class="empty-message">Aucun professeur pour le moment</p>`;
        } else {
            html += `
                <table class="user-table">
                    <thead>
                        <tr>
                            <th>Nom</th>
                            <th>Email</th>
                            <th>Statut</th>
                            <th>Actions</th>
                        </tr>
                    </thead>
                    <tbody>
            `;
           
            professors.forEach(user => {
                html += `
                    <tr>
                        <td>${user.full_name}</td>
                        <td>${user.email}</td>
                        <td>${user.is_active ? '✅ Actif' : '❌ Inactif'}</td>
                        <td>
                            <button onclick="showEditUserModal(${user.id})" class="btn-icon">✏️ Modifier</button>
                            <button onclick="deleteUser(${user.id})" class="btn-icon btn-delete">🗑️ Supprimer</button>
                        </td>
                    </tr>
                `;
            });
           
            html += `</tbody></table>`;
        }
        html += `</div>`;
       
        // Section ÉTUDIANTS
        html += `
            <div class="user-section">
                <h3>👨‍🎓 Étudiants (${students.length})</h3>
        `;
       
        if (students.length === 0) {
            html += `<p class="empty-message">Aucun étudiant pour le moment</p>`;
        } else {
            html += `
                <table class="user-table">
                    <thead>
                        <tr>
                            <th>Nom</th>
                            <th>Email</th>
                            <th>Statut</th>
                            <th>Actions</th>
                        </tr>
                    </thead>
                    <tbody>
            `;
           
            students.forEach(user => {
                html += `
                    <tr>
                        <td>${user.full_name}</td>
                        <td>${user.email}</td>
                        <td>${user.is_active ? '✅ Actif' : '❌ Inactif'}</td>
                        <td>
                            <button onclick="showEditUserModal(${user.id})" class="btn-icon">✏️ Modifier</button>
                            <button onclick="deleteUser(${user.id})" class="btn-icon btn-delete">🗑️ Supprimer</button>
                        </td>
                    </tr>
                `;
            });
           
            html += `</tbody></table>`;
        }
        html += `</div></div>`;
       
        document.getElementById('main-content').innerHTML = html;
       
    } catch (error) {
        showAlert('Erreur: ' + error.message, 'error');
    } finally {
        showLoader(false);
    }
}
function showCreateUserModal(role = 'student') {
    const modalContent = `
        <h2>➕ Créer un ${role === 'professor' ? 'Professeur' : 'Étudiant'}</h2>
        <form id="create-user-form">
            <div class="form-group"><label>Nom Complet *</label><input type="text" id="new-user-name" required></div>
            <div class="form-group"><label>Email *</label><input type="email" id="new-user-email" required></div>
            <div class="form-group"><label>Mot de Passe *</label><input type="password" id="new-user-password" required></div>
            <div class="form-group">
                <label>Rôle</label>
                <select id="new-user-role">
                    <option value="student" ${role === 'student' ? 'selected' : ''}>Étudiant</option>
                    <option value="professor" ${role === 'professor' ? 'selected' : ''}>Professeur</option>
                </select>
            </div>
            <div class="d-flex gap-2 mt-2">
                <button type="submit" class="btn btn-primary">Créer</button>
                <button type="button" class="btn btn-secondary" onclick="closeModal()">Annuler</button>
            </div>
        </form>
    `;
    showModal(modalContent);
    document.getElementById('create-user-form').addEventListener('submit', async (e) => {
        e.preventDefault();
        showLoader(true);
        try {
            const response = await authenticatedFetch('/api/admin/users', {
                method: 'POST',
                body: JSON.stringify({
                    full_name: document.getElementById('new-user-name').value,
                    email: document.getElementById('new-user-email').value,
                    password: document.getElementById('new-user-password').value,
                    role: document.getElementById('new-user-role').value
                })
            });
            const data = await response.json();
            if (data.success) {
                showAlert('Utilisateur créé!', 'success');
                closeModal();
                loadUsers();
            } else {
                showAlert('Erreur: ' + data.error, 'error');
            }
        } catch (error) {
            showAlert('Erreur: ' + error.message, 'error');
        } finally {
            showLoader(false);
        }
    });
}
async function showEditUserModal(userId) {
    showLoader(true);
    try {
        const response = await authenticatedFetch('/api/admin/users');
        const users = await response.json();
        const user = users.find(u => u.id === userId);
        if (!user) {
            showAlert('Utilisateur non trouvé', 'error');
            return;
        }
        const modalContent = `
            <h2>✏️ Modifier l'utilisateur</h2>
            <form id="edit-user-form">
                <div class="form-group"><label>Nom *</label><input type="text" id="edit-user-name" value="${user.full_name}" required></div>
                <div class="form-group"><label>Email *</label><input type="email" id="edit-user-email" value="${user.email}" required></div>
                <div class="form-group"><label>Nouveau Mot de Passe</label><input type="password" id="edit-user-password"></div>
                <div class="form-group">
                    <label>Rôle</label>
                    <select id="edit-user-role">
                        <option value="student" ${user.role === 'student' ? 'selected' : ''}>Étudiant</option>
                        <option value="professor" ${user.role === 'professor' ? 'selected' : ''}>Professeur</option>
                        <option value="admin" ${user.role === 'admin' ? 'selected' : ''}>Admin</option>
                    </select>
                </div>
                <div class="form-group">
                    <label><input type="checkbox" id="edit-user-active" ${user.is_active ? 'checked' : ''}> Actif</label>
                </div>
                <div class="d-flex gap-2 mt-2">
                    <button type="submit" class="btn btn-primary">Enregistrer</button>
                    <button type="button" class="btn btn-secondary" onclick="closeModal()">Annuler</button>
                </div>
            </form>
        `;
        showModal(modalContent);
        document.getElementById('edit-user-form').addEventListener('submit', async (e) => {
            e.preventDefault();
            showLoader(true);
            const userData = {
                full_name: document.getElementById('edit-user-name').value,
                email: document.getElementById('edit-user-email').value,
                role: document.getElementById('edit-user-role').value,
                is_active: document.getElementById('edit-user-active').checked
            };
            const password = document.getElementById('edit-user-password').value;
            if (password) userData.password = password;
            try {
                const response = await authenticatedFetch(`/api/admin/users/${userId}`, {
                    method: 'PUT',
                    body: JSON.stringify(userData)
                });
                const data = await response.json();
                if (data.success) {
                    showAlert('Utilisateur modifié!', 'success');
                    closeModal();
                    loadUsers();
                } else {
                    showAlert('Erreur: ' + data.error, 'error');
                }
            } catch (error) {
                showAlert('Erreur: ' + error.message, 'error');
            } finally {
                showLoader(false);
            }
        });
    } catch (error) {
        showAlert('Erreur: ' + error.message, 'error');
    } finally {
        showLoader(false);
    }
}
async function deleteUser(userId) {
    if (!confirm('Confirmer la suppression?')) return;
    showLoader(true);
    try {
        const response = await authenticatedFetch(`/api/admin/users/${userId}`, { method: 'DELETE' });
        const data = await response.json();
        if (data.success) {
            showAlert('Utilisateur supprimé!', 'success');
            loadUsers();
        } else {
            showAlert('Erreur: ' + data.error, 'error');
        }
    } catch (error) {
        showAlert('Erreur: ' + error.message, 'error');
    } finally {
        showLoader(false);
    }
}
// ============================================================================
// GESTION DES SUJETS (FILTRÉS PAR PROFESSEUR)
// ============================================================================
async function loadSubjects() {
    if (window.event && window.event.target) setActiveTab(window.event.target);
    showLoader(true);
    try {
        const response = await authenticatedFetch('/api/subjects');
        const subjects = await response.json();
        if (subjects.length === 0) {
            document.getElementById('main-content').innerHTML = `
                <div class="page-header"><h2>📝 Gestion des Sujets</h2></div>
                <div class="alert alert-info">
                    ${currentUser.role === 'professor' ?
                        'Vous n\'avez créé aucun sujet. <button class="btn btn-primary" onclick="loadCreateSubject()">➕ Créer un Sujet</button>' :
                        'Aucun sujet disponible.'
                    }
                </div>
            `;
            showLoader(false);
            return;
        }
        let subjectsHTML = subjects.map(s => {
            const ecInfo = s.ec_code ? `<br><small>📚 ${s.ec_code}: ${s.ec_name}</small>` : '';
            return `
            <tr>
                <td>${s.title}${ecInfo}</td>
                <td>${s.creator_name || 'N/A'}</td>
                <td>${new Date(s.created_at).toLocaleDateString('fr-FR')}</td>
                <td>${s.is_active ? '✅' : '❌'}</td>
                <td>
                    <button class="btn btn-sm btn-primary" onclick="viewSubjectDetail(${s.id})">👁️ Voir</button>
                    ${currentUser.role === 'admin' || (currentUser.role === 'professor' && s.creator_id === currentUser.id) ?
                        `<button class="btn btn-sm btn-danger" onclick="deleteSubject(${s.id})">🗑️</button>` : ''}
                </td>
            </tr>
        `}).join('');
        document.getElementById('main-content').innerHTML = `
            <div class="page-header">
                <h2>📝 Gestion des Sujets</h2>
                <p>${subjects.length} sujet(s) ${currentUser.role === 'professor' ? '(vos sujets uniquement)' : ''}</p>
            </div>
            <div class="card">
                <table>
                    <thead><tr><th>Titre</th><th>Créateur</th><th>Date</th><th>Statut</th><th>Actions</th></tr></thead>
                    <tbody>${subjectsHTML || '<tr><td colspan="5">Aucun sujet</td></tr>'}</tbody>
                </table>
            </div>
        `;
    } catch (error) {
        showAlert('Erreur: ' + error.message, 'error');
    } finally {
        showLoader(false);
    }
}
function loadMySubjects() {
    loadSubjects();
}
async function viewSubjectDetail(subjectId) {
    showLoader(true);
    try {
        const response = await authenticatedFetch(`/api/subjects/${subjectId}`);
        const subject = await response.json();
        const ecInfo = subject.ec_code ? `<p><strong>📚 EC:</strong> ${subject.ec_code} - ${subject.ec_name}</p>` : '';
        showModal(`
            <h2>📝 ${subject.title}</h2>
            <p><strong>Créateur:</strong> ${subject.creator_name}</p>
            ${ecInfo}
            <p><strong>Créé:</strong> ${new Date(subject.created_at).toLocaleDateString('fr-FR')}</p>
            <h4>Contenu:</h4>
            <div style="white-space: pre-wrap; background: #f8fafc; padding: 15px; max-height: 300px; overflow-y: auto;">${subject.content}</div>
            <h4 class="mt-2">Barème:</h4>
            <div style="white-space: pre-wrap; background: #f8fafc; padding: 15px; max-height: 300px; overflow-y: auto;">${subject.rubric}</div>
            <button class="btn btn-secondary mt-2" onclick="closeModal()">Fermer</button>
        `, '900px');
    } catch (error) {
        showAlert('Erreur: ' + error.message, 'error');
    } finally {
        showLoader(false);
    }
}
async function deleteSubject(subjectId) {
    if (!confirm('Confirmer la suppression?')) return;
    showLoader(true);
    try {
        const response = await authenticatedFetch(`/api/subjects/${subjectId}`, { method: 'DELETE' });
        const data = await response.json();
        if (data.success) {
            showAlert('Sujet supprimé!', 'success');
            loadSubjects();
        } else {
            showAlert('Erreur: ' + data.error, 'error');
        }
    } catch (error) {
        showAlert('Erreur: ' + error.message, 'error');
    } finally {
        showLoader(false);
    }
}
// ============================================================================
// RÉSULTATS ET STATISTIQUES (FILTRÉS PAR PROFESSEUR)
// ============================================================================
async function loadViewResults() {
    if (window.event && window.event.target) setActiveTab(window.event.target);
    showLoader(true);
    try {
        const subjectsResponse = await authenticatedFetch('/api/subjects');
        const subjects = await subjectsResponse.json();
        if (subjects.length === 0) {
            document.getElementById('main-content').innerHTML = `
                <div class="page-header">
                    <h2>📊 Résultats et Statistiques</h2>
                </div>
                <div class="alert alert-warning">
                    ⚠️ Vous n'avez créé aucun sujet. Veuillez d'abord créer un sujet d'examen.
                    <br><br>
                    <button class="btn btn-primary" onclick="loadCreateSubject()">➕ Créer un Sujet</button>
                </div>
            `;
            showLoader(false);
            return;
        }
        const subjectsOptions = subjects.map(s => {
            const ecInfo = s.ec_code ? ` [${s.ec_code}]` : '';
            return `<option value="${s.id}">${s.title}${ecInfo}</option>`;
        }).join('');
        document.getElementById('main-content').innerHTML = `
            <div class="page-header">
                <h2>📊 Résultats et Statistiques</h2>
                <p>Consultez les statistiques de vos sujets</p>
            </div>
            <div class="form-group">
                <label for="results-subject">Sélectionner un sujet</label>
                <select id="results-subject">
                    <option value="">-- Choisir un sujet --</option>
                    ${subjectsOptions}
                </select>
            </div>
            <div id="statistics-box" class="stats-box" style="display:none;">
                <h3>📊 Statistiques de la classe</h3>
                <div id="statistics-content"></div>
            </div>
            <div id="papers-list" class="papers-list" style="display:none;">
                <h3>📄 Liste des copies corrigées</h3>
                <table id="papers-table">
                    <thead><tr><th>Étudiant</th><th>Note</th><th>Fichier</th><th>Date</th><th>Actions</th></tr></thead>
                    <tbody></tbody>
                </table>
            </div>
        `;
        document.getElementById('results-subject').addEventListener('change', handleResultsSubjectChange);
    } catch (error) {
        showAlert('Erreur: ' + error.message, 'error');
    } finally {
        showLoader(false);
    }
}
async function handleResultsSubjectChange(e) {
    const subjectId = e.target.value;
    if (!subjectId) {
        document.getElementById('statistics-box').style.display = 'none';
        document.getElementById('papers-list').style.display = 'none';
        return;
    }
    showLoader(true);
    try {
        // Charger les statistiques
        const statsResponse = await authenticatedFetch(`/api/statistics/${subjectId}`);
        const stats = await statsResponse.json();
        if (!stats.error) {
            const statsHtml = `
                <div class="stat-item"><strong>📊 Nombre d'étudiants:</strong> <span>${stats.totalStudents}</span></div>
                <div class="stat-item"><strong>📈 Moyenne:</strong> <span>${stats.averageScore}/20</span></div>
                <div class="stat-item"><strong>📊 Médiane:</strong> <span>${stats.medianScore}/20</span></div>
                <div class="stat-item"><strong>⬇️ Note minimale:</strong> <span>${stats.minScore}/20</span></div>
                <div class="stat-item"><strong>⬆️ Note maximale:</strong> <span>${stats.maxScore}/20</span></div>
                <div class="stat-item"><strong>📏 Écart-type:</strong> <span>${stats.stdDeviation}</span></div>
                <div class="stat-item"><strong>✅ Taux de réussite:</strong> <span>${stats.passRate}%</span></div>
            `;
            document.getElementById('statistics-content').innerHTML = statsHtml;
            document.getElementById('statistics-box').style.display = 'block';
        } else {
            showAlert(stats.error, 'info');
        }
        // Charger les copies
        const papersResponse = await authenticatedFetch(`/api/papers/subject/${subjectId}`);
        const papers = await papersResponse.json();
        const tbody = document.querySelector('#papers-table tbody');
        tbody.innerHTML = '';
        if (papers.length === 0) {
            tbody.innerHTML = '<tr><td colspan="5">Aucune copie corrigée pour ce sujet</td></tr>';
        } else {
            papers.forEach(paper => {
                const scoreClass = paper.score >= 10 ? 'success' : 'danger';
                const row = document.createElement('tr');
                row.innerHTML = `
                    <td>${paper.student_name}</td>
                    <td><span class="status-badge ${scoreClass}">${paper.score ? paper.score + '/20' : 'N/A'}</span></td>
                    <td>${paper.filename || 'N/A'}</td>
                    <td>${new Date(paper.created_at).toLocaleString('fr-FR')}</td>
                    <td><button class="btn btn-sm btn-primary" onclick="viewPaperDetail(${paper.id})">📄 Détail</button></td>
                `;
                tbody.appendChild(row);
            });
        }
        document.getElementById('papers-list').style.display = 'block';
    } catch (error) {
        showAlert('Erreur: ' + error.message, 'error');
    } finally {
        showLoader(false);
    }
}
async function viewPaperDetail(paperId) {
    showLoader(true);
    try {
        const response = await authenticatedFetch(`/api/papers/detail/${paperId}`);
        const paper = await response.json();
        showModal(`
            <h2>📋 Correction Complète</h2>
            <p><strong>Étudiant:</strong> ${paper.student_name}</p>
            <p><strong>Note:</strong> ${paper.score}/20</p>
            <h4>Correction détaillée:</h4>
            <div style="white-space: pre-wrap; background: #f8fafc; padding: 15px; max-height: 400px; overflow-y: auto;">${paper.grade}</div>
            <button class="btn btn-secondary mt-2" onclick="closeModal()">Fermer</button>
        `, '800px');
    } catch (error) {
        showAlert('Erreur: ' + error.message, 'error');
    } finally {
        showLoader(false);
    }
}
// ============================================================================
// RÉCLAMATIONS
// ============================================================================
async function loadReclamations() {
    if (window.event && window.event.target) setActiveTab(window.event.target);
    showLoader(true);
    try {
        const response = await authenticatedFetch('/api/reclamations');
        if (!response.ok) {
            throw new Error(await response.text());
        }
        const reclamations = await response.json();
        let reclamationsHTML = reclamations.map(r => {
            const statusClass = { 'pending': 'warning', 'resolved': 'success', 'rejected': 'danger' }[r.status] || 'secondary';
            const statusLabel = { 'pending': '⏳ En attente', 'resolved': '✅ Acceptée', 'rejected': '❌ Rejetée' }[r.status];
            const hasIAProposal = r.ia_proposed_status && r.status === 'pending';

            return `
                <div class="reclamation-item ${r.status}">
                    <div class="reclamation-header">
                        <div>
                            <strong>${r.student_name}</strong> - ${r.subject_title}
                            <br><small>${new Date(r.created_at).toLocaleDateString('fr-FR')}</small>
                            ${hasIAProposal ? `<br><span style="color:#f59e0b; font-weight:bold;"><i class="fa fa-lightbulb"></i> Proposition IA disponible</span>` : ''}
                        </div>
                        <span class="status-badge ${statusClass}">${statusLabel}</span>
                    </div>
                    <p><strong><i class="fa fa-comment"></i> Raison:</strong> ${r.reason}</p>
                    ${r.response ? `<p><strong><i class="fa fa-reply"></i> Réponse:</strong> ${r.response}</p>` : ''}
                    ${r.ia_proposed_reason ? `<p><strong><i class="fa fa-robot"></i> Proposition IA:</strong> ${r.ia_proposed_reason}</p>` : ''}
                    ${currentUser.role !== 'student' && r.status === 'pending' ?
                        `<button class="btn btn-sm btn-primary" onclick="showRespondReclamationModal(${r.id})"><i class="fa fa-reply"></i> Répondre</button>
                         <button class="btn btn-sm btn-info" onclick="processReclamationIA(${r.id})"><i class="fa fa-brain"></i> Traiter IA</button>` : ''}
                </div>
            `;
        }).join('');
        document.getElementById('main-content').innerHTML = `
            <div class="page-header"><h2><i class="fa fa-triangle-exclamation"></i> Réclamations</h2><p>${reclamations.length} réclamation(s)</p></div>
            <div class="card">${reclamationsHTML || '<p>Aucune réclamation</p>'}</div>
        `;
    } catch (error) {
        showAlert('Erreur lors du chargement des réclamations: ' + error.message, 'error');
        document.getElementById('main-content').innerHTML = `
            <div class="page-header"><h2><i class="fa fa-triangle-exclamation"></i> Réclamations</h2></div>
            <div class="alert alert-error">Erreur de chargement des données. Veuillez vérifier la base de données ou réessayer.</div>
        `;
    } finally {
        showLoader(false);
    }
}
function loadMyReclamations() {
    loadReclamations();
}
function showCreateReclamationModal(paperId) {
    const modalContent = `
        <h2>⚠️ Créer une Réclamation</h2>
        <form id="create-reclamation-form">
            <div class="form-group">
                <label>Raison *</label>
                <textarea id="reclamation-reason" rows="5" required></textarea>
            </div>
            <div class="d-flex gap-2 mt-2">
                <button type="submit" class="btn btn-warning">Soumettre</button>
                <button type="button" class="btn btn-secondary" onclick="closeModal()">Annuler</button>
            </div>
        </form>
    `;
    showModal(modalContent);
    document.getElementById('create-reclamation-form').addEventListener('submit', async (e) => {
        e.preventDefault();
        showLoader(true);
        try {
            const response = await authenticatedFetch('/api/reclamations', {
                method: 'POST',
                body: JSON.stringify({
                    paper_id: paperId,
                    reason: document.getElementById('reclamation-reason').value
                })
            });
            const data = await response.json();
            if (data.success) {
                showAlert('Réclamation soumise!', 'success');
                closeModal();
                loadDashboard();
            } else {
                showAlert('Erreur: ' + data.error, 'error');
            }
        } catch (error) {
            showAlert('Erreur: ' + error.message, 'error');
        } finally {
            showLoader(false);
        }
    });
}
async function showRespondReclamationModal(reclamationId) {
    const modalContent = `
        <h2>📝 Répondre à la Réclamation</h2>
        <form id="respond-reclamation-form">
            <div class="form-group">
                <label>Décision *</label>
                <select id="reclamation-status" required>
                    <option value="">-- Choisir --</option>
                    <option value="resolved">✅ Accepter</option>
                    <option value="rejected">❌ Rejeter</option>
                </select>
            </div>
            <div class="form-group">
                <label>Réponse *</label>
                <textarea id="reclamation-response" rows="5" required></textarea>
            </div>
            <div class="form-group" id="new-score-group" style="display: none;">
                <label>Nouvelle note (sur 20)</label>
                <input type="number" id="reclamation-new-score" min="0" max="20" step="0.1">
            </div>
            <div class="d-flex gap-2 mt-2">
                <button type="submit" class="btn btn-primary">Envoyer</button>
                <button type="button" class="btn btn-secondary" onclick="closeModal()">Annuler</button>
            </div>
        </form>
    `;
    showModal(modalContent);
    document.getElementById('reclamation-status').addEventListener('change', (e) => {
        document.getElementById('new-score-group').style.display = e.target.value === 'resolved' ? 'block' : 'none';
    });
    document.getElementById('respond-reclamation-form').addEventListener('submit', async (e) => {
        e.preventDefault();
        showLoader(true);
        const responseData = {
            status: document.getElementById('reclamation-status').value,
            response: document.getElementById('reclamation-response').value
        };
        const newScore = document.getElementById('reclamation-new-score').value;
        if (newScore && responseData.status === 'resolved') {
            responseData.new_score = parseFloat(newScore);
        }
        try {
            const response = await authenticatedFetch(`/api/reclamations/${reclamationId}`, {
                method: 'PUT',
                body: JSON.stringify(responseData)
            });
            const data = await response.json();
            if (data.success) {
                showAlert('Réponse envoyée!', 'success');
                closeModal();
                loadReclamations();
            } else {
                showAlert('Erreur: ' + data.error, 'error');
            }
        } catch (error) {
            showAlert('Erreur: ' + error.message, 'error');
        } finally {
            showLoader(false);
        }
    });
}
// ============================================================================
// FONCTIONS UTILITAIRES
// ============================================================================
function showLoader(show) {
    document.getElementById('loader').style.display = show ? 'flex' : 'none';
}
function showAlert(message, type = 'info') {
    const alertDiv = document.createElement('div');
    alertDiv.className = `alert alert-${type}`;
    alertDiv.innerHTML = `<i class="fa fa-info-circle" style="margin-right:8px;"></i> ${message}`;
    alertDiv.style.cssText = 'position: fixed; top: 20px; right: 20px; z-index: 10000; min-width: 300px; max-width: 500px;';
    document.body.appendChild(alertDiv);
    setTimeout(() => alertDiv.remove(), 5000);
}
function showModal(content, width = '600px') {
    const modal = document.getElementById('modal');
    document.getElementById('modal-body').innerHTML = content;
    modal.style.display = 'block';
    document.querySelector('.modal-content').style.maxWidth = width;
}
function closeModal() {
    document.getElementById('modal').style.display = 'none';
}
window.onclick = function(event) {
    if (event.target == document.getElementById('modal')) {
        closeModal();
    }
}

// Theme handling
function setTheme(theme) {
    document.body.classList.remove('theme-dark', 'theme-solar');
    if (theme === 'dark') document.body.classList.add('theme-dark');
    if (theme === 'solar') document.body.classList.add('theme-solar');
    localStorage.setItem('theme', theme);
}
function toggleTheme() {
    const current = localStorage.getItem('theme') || '';
    if (current === 'dark') setTheme('');
    else setTheme('dark');
}

// Apply saved theme on load
document.addEventListener('DOMContentLoaded', () => {
    const saved = localStorage.getItem('theme');
    if (saved) setTheme(saved);
    const themeBtn = document.getElementById('theme-toggle');
    if (themeBtn) themeBtn.addEventListener('click', toggleTheme);
});
// ============================================================================
// GESTION COMPLÈTE DE LA MAQUETTE PÉDAGOGIQUE
// À ajouter dans app.js
// ============================================================================
// ============================================================================
// CHARGEMENT MAQUETTE AVEC BOUTONS CRUD
// ============================================================================
async function loadMaquetteAdmin() {
    if (window.event && window.event.target) setActiveTab(window.event.target);
    showLoader(true);
    try {
        const response = await authenticatedFetch('/api/formations');
        const formations = await response.json();
        let html = `
            <div class="page-header">
                <h2>📚 Maquette Pédagogique - Gestion Complète</h2>
                <p>Gérez les formations, semestres, UEs et ECs</p>
                <div class="alert alert-info" style="margin-top: 10px;">
                    💡 <strong>Important:</strong> Pour lier des sujets à des ECs, créez d'abord :
                    <ol style="margin: 10px 0 0 20px;">
                        <li>Une Formation</li>
                        <li>Un Semestre (bouton ➕ Semestre)</li>
                        <li>Une UE (bouton "📖 Voir Semestres" puis "➕ UE")</li>
                        <li>Un EC (bouton "👁️ UEs" puis "👁️ ECs" puis "➕ EC")</li>
                    </ol>
                </div>
            </div>
            <div class="card mb-3">
                <div class="card-header">
                    <h3>🎓 Formations</h3>
                </div>
                <button class="btn btn-primary" onclick="showCreateFormationModal()">
                    ➕ Créer une Formation
                </button>
            </div>
        `;
        if (formations.length === 0) {
            html += '<div class="alert alert-info">Aucune formation. Créez-en une pour commencer.</div>';
        } else {
            formations.forEach(formation => {
                html += `
                    <div class="card mb-3">
                        <div class="card-header" style="display: flex; justify-content: space-between; align-items: center;">
                            <div>
                                <h3>🎓 ${formation.name}</h3>
                                <p style="color: #64748b; margin: 5px 0;">
                                    <strong>Code:</strong> ${formation.code} |
                                    <strong>Niveau:</strong> ${formation.level || 'N/A'} |
                                    <strong>Semestres:</strong> ${formation.semesters_count || 0}
                                </p>
                            </div>
                            <div style="display: flex; gap: 8px;">
                                <button class="btn btn-sm btn-success" onclick="showAddSemesterModal(${formation.id})">
                                    ➕ Semestre
                                </button>
                                <button class="btn btn-sm btn-primary" onclick="showEditFormationModal(${formation.id})">
                                    ✏️ Modifier
                                </button>
                                <button class="btn btn-sm btn-danger" onclick="deleteFormation(${formation.id})">
                                    🗑️ Supprimer
                                </button>
                            </div>
                        </div>
                        <div id="formation-${formation.id}-content" style="padding: 20px;">
                            <button class="btn btn-secondary" onclick="loadFormationSemesters(${formation.id})">
                                📖 Voir les Semestres
                            </button>
                        </div>
                    </div>
                `;
            });
        }
        document.getElementById('main-content').innerHTML = html;
    } catch (error) {
        showAlert('Erreur: ' + error.message, 'error');
    } finally {
        showLoader(false);
    }
}
// ============================================================================
// CHARGEMENT DES SEMESTRES D'UNE FORMATION
// ============================================================================
async function loadFormationSemesters(formationId) {
    showLoader(true);
   
    try {
        const response = await authenticatedFetch(`/api/formations/${formationId}/semesters`);
        const semesters = await response.json();
       
        let html = '<div style="margin-top: 20px;">';
       
        if (semesters.length === 0) {
            html += '<div class="alert alert-info">Aucun semestre. Ajoutez-en un.</div>';
        } else {
            semesters.forEach(semester => {
                html += `
                    <div class="card mb-2" style="margin-left: 20px;">
                        <div class="card-header" style="display: flex; justify-content: space-between; align-items: center; background: #f8fafc;">
                            <div>
                                <strong>📖 ${semester.name}</strong>
                                (${semester.total_credits} crédits) -
                                ${semester.ues_count || 0} UE(s)
                            </div>
                            <div style="display: flex; gap: 8px;">
                                <button class="btn btn-sm btn-success" onclick="showAddUEModal(${semester.id})">
                                    ➕ UE
                                </button>
                                <button class="btn btn-sm btn-primary" onclick="showEditSemesterModal(${semester.id})">
                                    ✏️
                                </button>
                                <button class="btn btn-sm btn-danger" onclick="deleteSemester(${semester.id})">
                                    🗑️
                                </button>
                                <button class="btn btn-sm btn-secondary" onclick="toggleSemesterUEs(${semester.id})">
                                    👁️ UEs
                                </button>
                            </div>
                        </div>
                        <div id="semester-${semester.id}-ues" style="display: none; padding: 15px; background: #f1f5f9;"></div>
                    </div>
                `;
            });
        }
       
        html += '</div>';
       
        document.getElementById(`formation-${formationId}-content`).innerHTML = html;
    } catch (error) {
        showAlert('Erreur: ' + error.message, 'error');
    } finally {
        showLoader(false);
    }
}
// ============================================================================
// CHARGEMENT DES UEs D'UN SEMESTRE
// ============================================================================
async function toggleSemesterUEs(semesterId) {
    const container = document.getElementById(`semester-${semesterId}-ues`);
   
    if (container.style.display === 'none') {
        showLoader(true);
       
        try {
            const response = await authenticatedFetch(`/api/semesters/${semesterId}/ues`);
            const ues = await response.json();
           
            let html = '';
           
            if (ues.length === 0) {
                html = '<div class="alert alert-info">Aucune UE. Ajoutez-en une.</div>';
            } else {
                ues.forEach(ue => {
                    html += `
                        <div class="card mb-2" style="border-left: 4px solid #2563eb;">
                            <div style="padding: 12px; display: flex; justify-content: space-between; align-items: center;">
                                <div>
                                    <strong style="color: #2563eb;">${ue.code}:</strong> ${ue.name}
                                    (${ue.credits} crédits) - ${ue.ecs_count || 0} EC(s)
                                </div>
                                <div style="display: flex; gap: 8px;">
                                    <button class="btn btn-sm btn-success" onclick="showAddECModal(${ue.id})">
                                        ➕ EC
                                    </button>
                                    <button class="btn btn-sm btn-primary" onclick="showEditUEModal(${ue.id})">
                                        ✏️
                                    </button>
                                    <button class="btn btn-sm btn-danger" onclick="deleteUE(${ue.id})">
                                        🗑️
                                    </button>
                                    <button class="btn btn-sm btn-secondary" onclick="toggleUEECs(${ue.id})">
                                        👁️ ECs
                                    </button>
                                </div>
                            </div>
                            <div id="ue-${ue.id}-ecs" style="display: none; padding: 15px; background: white;"></div>
                        </div>
                    `;
                });
            }
           
            container.innerHTML = html;
            container.style.display = 'block';
        } catch (error) {
            showAlert('Erreur: ' + error.message, 'error');
        } finally {
            showLoader(false);
        }
    } else {
        container.style.display = 'none';
    }
}
// ============================================================================
// CHARGEMENT DES ECs D'UNE UE
// ============================================================================
async function toggleUEECs(ueId) {
    const container = document.getElementById(`ue-${ueId}-ecs`);
   
    if (container.style.display === 'none') {
        showLoader(true);
       
        try {
            const response = await authenticatedFetch(`/api/ues/${ueId}/ecs`);
            const ecs = await response.json();
           
            let html = '';
           
            if (ecs.length === 0) {
                html = `
                    <div class="alert alert-warning">
                        Aucun EC dans cette UE. Créez-en un pour pouvoir lier des sujets d'examen.
                    </div>
                    <button class="btn btn-success" onclick="showAddECModal(${ueId})">
                        ➕ Créer le premier EC
                    </button>
                `;
            } else {
                html = '<table style="width: 100%; font-size: 13px;"><thead><tr><th>Code</th><th>Nom</th><th>CM</th><th>TD</th><th>TP</th><th>TPE</th><th>VHT</th><th>Coef</th><th>Actions</th></tr></thead><tbody>';
               
                ecs.forEach(ec => {
                    html += `
                        <tr>
                            <td><strong>${ec.code}</strong></td>
                            <td>${ec.name}</td>
                            <td>${ec.cm}h</td>
                            <td>${ec.td}h</td>
                            <td>${ec.tp}h</td>
                            <td>${ec.tpe}h</td>
                            <td><strong>${ec.vht}h</strong></td>
                            <td>${ec.coefficient}</td>
                            <td>
                                <button class="btn btn-sm btn-primary" onclick="showEditECModal(${ec.id})">✏️</button>
                                <button class="btn btn-sm btn-danger" onclick="deleteEC(${ec.id})">🗑️</button>
                            </td>
                        </tr>
                    `;
                });
               
                html += '</tbody></table>';
                html += `
                    <div style="margin-top: 10px;">
                        <button class="btn btn-success btn-sm" onclick="showAddECModal(${ueId})">
                            ➕ Ajouter un autre EC
                        </button>
                    </div>
                `;
            }
           
            container.innerHTML = html;
            container.style.display = 'block';
        } catch (error) {
            showAlert('Erreur: ' + error.message, 'error');
        } finally {
            showLoader(false);
        }
    } else {
        container.style.display = 'none';
    }
}
// ============================================================================
// MODALS CRÉATION - FORMATION
// ============================================================================
function showCreateFormationModal() {
    const modalContent = `
        <h2>➕ Créer une Formation</h2>
        <form id="create-formation-form">
            <div class="form-group">
                <label>Code Formation *</label>
                <input type="text" id="formation-code" required placeholder="Ex: MASTER_TR_CYBER">
            </div>
            <div class="form-group">
                <label>Nom Complet *</label>
                <input type="text" id="formation-name" required placeholder="Ex: Master Télécommunications & Réseaux">
            </div>
            <div class="form-group">
                <label>Niveau</label>
                <select id="formation-level">
                    <option value="Master 1">Master 1</option>
                    <option value="Master 2">Master 2</option>
                    <option value="Licence 3">Licence 3</option>
                </select>
            </div>
            <div class="form-group">
                <label>Département</label>
                <input type="text" id="formation-department" placeholder="Ex: Tronc Commun">
            </div>
            <div class="form-group">
                <label>Description</label>
                <textarea id="formation-description" rows="3"></textarea>
            </div>
            <div class="d-flex gap-2 mt-2">
                <button type="submit" class="btn btn-primary">Créer</button>
                <button type="button" class="btn btn-secondary" onclick="closeModal()">Annuler</button>
            </div>
        </form>
    `;
   
    showModal(modalContent);
   
    document.getElementById('create-formation-form').addEventListener('submit', async (e) => {
        e.preventDefault();
        showLoader(true);
       
        try {
            const response = await authenticatedFetch('/api/admin/formations', {
                method: 'POST',
                body: JSON.stringify({
                    code: document.getElementById('formation-code').value,
                    name: document.getElementById('formation-name').value,
                    level: document.getElementById('formation-level').value,
                    department: document.getElementById('formation-department').value,
                    description: document.getElementById('formation-description').value
                })
            });
           
            const data = await response.json();
           
            if (data.success) {
                showAlert('Formation créée!', 'success');
                closeModal();
                loadMaquetteAdmin();
            } else {
                showAlert('Erreur: ' + data.error, 'error');
            }
        } catch (error) {
            showAlert('Erreur: ' + error.message, 'error');
        } finally {
            showLoader(false);
        }
    });
}
// ============================================================================
// MODALS CRÉATION - SEMESTRE
// ============================================================================
function showAddSemesterModal(formationId) {
    const modalContent = `
        <h2>➕ Ajouter un Semestre</h2>
        <form id="create-semester-form">
            <div class="form-group">
                <label>Numéro *</label>
                <input type="number" id="semester-number" required min="1" max="10" value="1">
            </div>
            <div class="form-group">
                <label>Nom *</label>
                <input type="text" id="semester-name" required placeholder="Ex: Semestre 1">
            </div>
            <div class="form-group">
                <label>Crédits Totaux *</label>
                <input type="number" id="semester-credits" required value="30">
            </div>
            <div class="d-flex gap-2 mt-2">
                <button type="submit" class="btn btn-primary">Créer</button>
                <button type="button" class="btn btn-secondary" onclick="closeModal()">Annuler</button>
            </div>
        </form>
    `;
   
    showModal(modalContent);
   
    document.getElementById('create-semester-form').addEventListener('submit', async (e) => {
        e.preventDefault();
        showLoader(true);
       
        try {
            const response = await authenticatedFetch('/api/admin/semesters', {
                method: 'POST',
                body: JSON.stringify({
                    formation_id: formationId,
                    number: parseInt(document.getElementById('semester-number').value),
                    name: document.getElementById('semester-name').value,
                    total_credits: parseInt(document.getElementById('semester-credits').value)
                })
            });
           
            const data = await response.json();
           
            if (data.success) {
                showAlert('Semestre créé!', 'success');
                closeModal();
                loadFormationSemesters(formationId);
            } else {
                showAlert('Erreur: ' + data.error, 'error');
            }
        } catch (error) {
            showAlert('Erreur: ' + error.message, 'error');
        } finally {
            showLoader(false);
        }
    });
}
// ============================================================================
// MODALS CRÉATION - UE
// ============================================================================
function showAddUEModal(semesterId) {
    const modalContent = `
        <h2>➕ Ajouter une UE</h2>
        <form id="create-ue-form">
            <div class="form-group">
                <label>Code UE *</label>
                <input type="text" id="ue-code" required placeholder="Ex: UEM111">
            </div>
            <div class="form-group">
                <label>Nom *</label>
                <input type="text" id="ue-name" required placeholder="Ex: Informatique générale">
            </div>
            <div class="form-group">
                <label>Crédits *</label>
                <input type="number" id="ue-credits" required value="6" min="1">
            </div>
            <div class="d-flex gap-2 mt-2">
                <button type="submit" class="btn btn-primary">Créer</button>
                <button type="button" class="btn btn-secondary" onclick="closeModal()">Annuler</button>
            </div>
        </form>
    `;
   
    showModal(modalContent);
   
    document.getElementById('create-ue-form').addEventListener('submit', async (e) => {
        e.preventDefault();
        showLoader(true);
       
        try {
            const response = await authenticatedFetch('/api/admin/ues', {
                method: 'POST',
                body: JSON.stringify({
                    semester_id: semesterId,
                    code: document.getElementById('ue-code').value,
                    name: document.getElementById('ue-name').value,
                    credits: parseInt(document.getElementById('ue-credits').value)
                })
            });
           
            const data = await response.json();
           
            if (data.success) {
                showAlert('UE créée!', 'success');
                closeModal();
                // Recharger les UEs du semestre
                toggleSemesterUEs(semesterId);
                toggleSemesterUEs(semesterId); // Pour forcer le rechargement
            } else {
                showAlert('Erreur: ' + data.error, 'error');
            }
        } catch (error) {
            showAlert('Erreur: ' + error.message, 'error');
        } finally {
            showLoader(false);
        }
    });
}
// ============================================================================
// MODALS CRÉATION - EC
// ============================================================================
function showAddECModal(ueId) {
    const modalContent = `
        <h2>➕ Ajouter un EC</h2>
        <form id="create-ec-form">
            <div class="form-group">
                <label>Code EC *</label>
                <input type="text" id="ec-code" required placeholder="Ex: M1111">
            </div>
            <div class="form-group">
                <label>Nom *</label>
                <input type="text" id="ec-name" required placeholder="Ex: Bases de données">
            </div>
            <div class="grid" style="grid-template-columns: repeat(2, 1fr);">
                <div class="form-group">
                    <label>CM (heures)</label>
                    <input type="number" id="ec-cm" value="0" min="0">
                </div>
                <div class="form-group">
                    <label>TD (heures)</label>
                    <input type="number" id="ec-td" value="0" min="0">
                </div>
                <div class="form-group">
                    <label>TP (heures)</label>
                    <input type="number" id="ec-tp" value="0" min="0">
                </div>
                <div class="form-group">
                    <label>TPE (heures)</label>
                    <input type="number" id="ec-tpe" value="0" min="0">
                </div>
            </div>
            <div class="form-group">
                <label>VHT Total (heures) *</label>
                <input type="number" id="ec-vht" required value="40" min="1">
            </div>
            <div class="form-group">
                <label>Coefficient *</label>
                <input type="number" id="ec-coefficient" required value="1" min="1">
            </div>
            <div class="d-flex gap-2 mt-2">
                <button type="submit" class="btn btn-primary">Créer</button>
                <button type="button" class="btn btn-secondary" onclick="closeModal()">Annuler</button>
            </div>
        </form>
    `;
   
    showModal(modalContent, '700px');
   
    document.getElementById('create-ec-form').addEventListener('submit', async (e) => {
        e.preventDefault();
        showLoader(true);
       
        try {
            const response = await authenticatedFetch('/api/admin/ecs', {
                method: 'POST',
                body: JSON.stringify({
                    ue_id: ueId,
                    code: document.getElementById('ec-code').value,
                    name: document.getElementById('ec-name').value,
                    cm: parseInt(document.getElementById('ec-cm').value),
                    td: parseInt(document.getElementById('ec-td').value),
                    tp: parseInt(document.getElementById('ec-tp').value),
                    tpe: parseInt(document.getElementById('ec-tpe').value),
                    vht: parseInt(document.getElementById('ec-vht').value),
                    coefficient: parseInt(document.getElementById('ec-coefficient').value)
                })
            });
           
            const data = await response.json();
           
            if (data.success) {
                showAlert('EC créé!', 'success');
                closeModal();
                // Recharger les ECs de l'UE
                toggleUEECs(ueId);
                toggleUEECs(ueId); // Pour forcer le rechargement
            } else {
                showAlert('Erreur: ' + data.error, 'error');
            }
        } catch (error) {
            showAlert('Erreur: ' + error.message, 'error');
        } finally {
            showLoader(false);
        }
    });
}
// ============================================================================
// FONCTIONS DE SUPPRESSION
// ============================================================================
async function deleteFormation(formationId) {
    if (!confirm('⚠️ Supprimer cette formation supprimera TOUS ses semestres, UEs et ECs. Confirmer?')) return;
   
    showLoader(true);
    try {
        const response = await authenticatedFetch(`/api/admin/formations/${formationId}`, {
            method: 'DELETE'
        });
        const data = await response.json();
       
        if (data.success) {
            showAlert('Formation supprimée!', 'success');
            loadMaquetteAdmin();
        } else {
            showAlert('Erreur: ' + data.error, 'error');
        }
    } catch (error) {
        showAlert('Erreur: ' + error.message, 'error');
    } finally {
        showLoader(false);
    }
}
async function deleteSemester(semesterId) {
    if (!confirm('⚠️ Supprimer ce semestre supprimera toutes ses UEs et ECs. Confirmer?')) return;
   
    showLoader(true);
    try {
        const response = await authenticatedFetch(`/api/admin/semesters/${semesterId}`, {
            method: 'DELETE'
        });
        const data = await response.json();
       
        if (data.success) {
            showAlert('Semestre supprimé!', 'success');
            loadMaquetteAdmin();
        } else {
            showAlert('Erreur: ' + data.error, 'error');
        }
    } catch (error) {
        showAlert('Erreur: ' + error.message, 'error');
    } finally {
        showLoader(false);
    }
}
async function deleteUE(ueId) {
    if (!confirm('⚠️ Supprimer cette UE supprimera tous ses ECs. Confirmer?')) return;
   
    showLoader(true);
    try {
        const response = await authenticatedFetch(`/api/admin/ues/${ueId}`, {
            method: 'DELETE'
        });
        const data = await response.json();
       
        if (data.success) {
            showAlert('UE supprimée!', 'success');
            loadMaquetteAdmin();
        } else {
            showAlert('Erreur: ' + data.error, 'error');
        }
    } catch (error) {
        showAlert('Erreur: ' + error.message, 'error');
    } finally {
        showLoader(false);
    }
}
async function deleteEC(ecId) {
    if (!confirm('Confirmer la suppression de cet EC?')) return;
   
    showLoader(true);
    try {
        const response = await authenticatedFetch(`/api/admin/ecs/${ecId}`, {
            method: 'DELETE'
        });
        const data = await response.json();
       
        if (data.success) {
            showAlert('EC supprimé!', 'success');
            loadMaquetteAdmin();
        } else {
            showAlert('Erreur: ' + data.error, 'error');
        }
    } catch (error) {
        showAlert('Erreur: ' + error.message, 'error');
    } finally {
        showLoader(false);
    }
}
// ============================================================================
// BOUTON EXPORT PDF DANS LE DASHBOARD ÉTUDIANT
// ============================================================================
function addExportButtonToPaper(paperId) {
    return `<button class="btn btn-sm btn-success" onclick="exportPaperPDF(${paperId})">
        📄 Exporter PDF
    </button>`;
}
async function exportPaperPDF(paperId) {
    showLoader(true);
    try {
        const response = await fetch(`/api/papers/${paperId}/export`, {
            headers: { 'Authorization': `Bearer ${authToken}` }
        });
       
        if (response.ok) {
            const blob = await response.blob();
            const url = window.URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            a.download = `copie_${paperId}.pdf`;
            document.body.appendChild(a);
            a.click();
            window.URL.revokeObjectURL(url);
            document.body.removeChild(a);
            showAlert('PDF téléchargé!', 'success');
        } else {
            showAlert('Erreur lors de l\'export', 'error');
        }
    } catch (error) {
        showAlert('Erreur: ' + error.message, 'error');
    } finally {
        showLoader(false);
    }
}
// MODIFICATION: Mettre à jour loadMaquette() pour utiliser la nouvelle fonction
function loadMaquette() {
    if (currentUser.role === 'admin') {
        loadMaquetteAdmin();
    } else {
        // Version lecture seule pour les autres rôles
        loadMaquetteReadOnly();
    }
}
async function loadMaquetteReadOnly() {
    // Garder l'ancienne fonction pour les non-admins
    if (window.event && window.event.target) setActiveTab(window.event.target);
    showLoader(true);
    try {
        const response = await authenticatedFetch('/api/formations');
        const formations = await response.json();
        let formationsHTML = '';
        for (const formation of formations) {
            formationsHTML += `
                <div class="card mb-3">
                    <div class="card-header">
                        <h3>🎓 ${formation.name}</h3>
                        <p><strong>Code:</strong> ${formation.code} | <strong>Niveau:</strong> ${formation.level}</p>
                    </div>
                    <button class="btn btn-primary btn-sm" onclick="loadFormationDetails(${formation.id})">📚 Voir les semestres</button>
                </div>
            `;
        }
        document.getElementById('main-content').innerHTML = `
            <div class="page-header">
                <h2>📚 Maquette Pédagogique</h2>
                <p>Consultation des formations, UE et EC</p>
            </div>
            ${formationsHTML}
        `;
    } catch (error) {
        showAlert('Erreur: ' + error.message, 'error');
    } finally {
        showLoader(false);
    }
}
// ============================================================================
// AFFECTATIONS EC
// ============================================================================
async function loadECAssignments() {
    if (window.event && window.event.target) setActiveTab(window.event.target);
    showLoader(true);
    try {
        // Charger les ECs et les utilisateurs
        const ecsResponse = await authenticatedFetch('/api/ecs');
        const ecs = await ecsResponse.json();
        
        const usersResponse = await authenticatedFetch('/api/admin/users');
        const allUsers = await usersResponse.json();
        
        // Filtrer UNIQUEMENT les professeurs
        const professors = allUsers.filter(u => u.role === 'professor');
        
        let html = `
            <div class="page-header">
                <h2>🔗 Affectations EC aux Professeurs</h2>
                <p>Assignez les ECs aux professeurs responsables</p>
            </div>
            <div class="card">
                <div class="card-header"><h3>📚 Liste des ECs</h3></div>
                <table>
                    <thead>
                        <tr>
                            <th>Code EC</th>
                            <th>Nom</th>
                            <th>UE</th>
                            <th>Professeur Assigné</th>
                            <th>Actions</th>
                        </tr>
                    </thead>
                    <tbody>
        `;
        
        // Créer les options de professeurs
        let professorsOptions = '<option value="">-- Sélectionner un professeur --</option>';
        professors.forEach(prof => {
            professorsOptions += `<option value="${prof.id}">${prof.full_name}</option>`;
        });
        
        if (ecs.length === 0) {
            html += '<tr><td colspan="5">Aucun EC disponible</td></tr>';
        } else {
            ecs.forEach(ec => {
                html += `
                    <tr>
                        <td><strong>${ec.code}</strong></td>
                        <td>${ec.name}</td>
                        <td>${ec.ue_code}</td>
                        <td>
                            <select id="ec-professor-${ec.id}" class="ec-professor-select" data-ec-id="${ec.id}">
                                ${professorsOptions}
                            </select>
                        </td>
                        <td>
                            <button class="btn btn-sm btn-primary" onclick="assignECToProfessor(${ec.id})">✏️ Assigner</button>
                        </td>
                    </tr>
                `;
            });
        }
        
        html += `
                    </tbody>
                </table>
            </div>
        `;
        
        document.getElementById('main-content').innerHTML = html;
    } catch (error) {
        showAlert('Erreur: ' + error.message, 'error');
        document.getElementById('main-content').innerHTML = `
            <div class="page-header"><h2>🔗 Affectations EC</h2></div>
            <div class="alert alert-error">Erreur de chargement des données.</div>
        `;
    } finally {
        showLoader(false);
    }
}

async function assignECToProfessor(ecId) {
    const select = document.getElementById(`ec-professor-${ecId}`);
    const professorId = select.value;
    
    if (!professorId) {
        showAlert('Veuillez sélectionner un professeur', 'warning');
        return;
    }
    
    showLoader(true);
    try {
        // Essayer d'abord le nouvel endpoint
        let response = await authenticatedFetch(`/api/admin/ecs/${ecId}/assign`, {
            method: 'POST',
            body: JSON.stringify({ professor_id: professorId })
        });
        
        // Si 404, essayer l'endpoint alternatif
        if (response.status === 404) {
            response = await authenticatedFetch(`/api/ecs/${ecId}/assign-professor`, {
                method: 'POST',
                body: JSON.stringify({ professor_id: professorId })
            });
        }
        
        if (response.ok) {
            const data = await response.json();
            showAlert('EC assigné au professeur!', 'success');
            loadECAssignments();
        } else {
            const errorText = await response.text();
            showAlert('Erreur: ' + response.status + ' - ' + errorText, 'error');
        }
    } catch (error) {
        showAlert('Erreur: ' + error.message, 'error');
    } finally {
        showLoader(false);
    }
}

// ============================================================================
// INSCRIPTIONS UE
// ============================================================================
async function loadStudentEnrollments() {
    if (window.event && window.event.target) setActiveTab(window.event.target);
    showLoader(true);
    try {
        // Charger les formations et semesters pour récupérer les UEs
        const formationsResponse = await authenticatedFetch('/api/formations');
        const formations = await formationsResponse.json();
        
        // Récupérer tous les utilisateurs et filtrer les étudiants
        const usersResponse = await authenticatedFetch('/api/admin/users');
        const allUsers = await usersResponse.json();
        const students = allUsers.filter(u => u.role === 'student');
        
        // Collecter toutes les UEs depuis les formations/semesters
        let ues = [];
        for (const formation of formations) {
            try {
                const semestersResponse = await authenticatedFetch(`/api/formations/${formation.id}/semesters`);
                const semesters = await semestersResponse.json();
                for (const semester of semesters) {
                    try {
                        const uesResponse = await authenticatedFetch(`/api/semesters/${semester.id}/ues`);
                        const uesData = await uesResponse.json();
                        ues = ues.concat(uesData);
                    } catch (e) {
                        // Ignorer les erreurs pour ce semestre
                    }
                }
            } catch (e) {
                // Ignorer les erreurs pour cette formation
            }
        }
        
        let html = `
            <div class="page-header">
                <h2>📋 Inscriptions UE des Étudiants</h2>
                <p>Gérez les inscriptions aux UEs</p>
            </div>
            <div class="card">
                <div class="card-header"><h3>👨‍🎓 Étudiants</h3></div>
                <table>
                    <thead>
                        <tr>
                            <th>Nom Étudiant</th>
                            <th>Email</th>
                            <th>UE Sélectionnée</th>
                            <th>Actions</th>
                        </tr>
                    </thead>
                    <tbody>
        `;
        
        // Créer les options d'UEs
        let uesOptions = '<option value="">-- Sélectionner une UE --</option>';
        ues.forEach(ue => {
            uesOptions += `<option value="${ue.id}">${ue.code}: ${ue.name}</option>`;
        });
        
        if (students.length === 0) {
            html += '<tr><td colspan="4">Aucun étudiant disponible</td></tr>';
        } else {
            students.forEach(student => {
                html += `
                    <tr>
                        <td><strong>${student.full_name}</strong></td>
                        <td>${student.email}</td>
                        <td>
                            <select id="student-ue-${student.id}" class="student-ue-select" data-student-id="${student.id}">
                                ${uesOptions}
                            </select>
                        </td>
                        <td>
                            <button class="btn btn-sm btn-primary" onclick="enrollStudentToUE(${student.id})">📝 Inscrire</button>
                        </td>
                    </tr>
                `;
            });
        }
        
        html += `
                    </tbody>
                </table>
            </div>
        `;
        
        document.getElementById('main-content').innerHTML = html;
    } catch (error) {
        showAlert('Erreur: ' + error.message, 'error');
        document.getElementById('main-content').innerHTML = `
            <div class="page-header"><h2>📋 Inscriptions UE</h2></div>
            <div class="alert alert-error">Erreur de chargement des données.</div>
        `;
    } finally {
        showLoader(false);
    }
}

async function enrollStudentToUE(studentId) {
    const select = document.getElementById(`student-ue-${studentId}`);
    const ueId = select.value;
    
    if (!ueId) {
        showAlert('Veuillez sélectionner une UE', 'warning');
        return;
    }
    
    showLoader(true);
    try {
        // Essayer d'abord le nouvel endpoint
        let response = await authenticatedFetch(`/api/admin/students/${studentId}/enroll`, {
            method: 'POST',
            body: JSON.stringify({ ue_id: ueId })
        });
        
        // Si 404, essayer l'endpoint alternatif
        if (response.status === 404) {
            response = await authenticatedFetch(`/api/students/${studentId}/enroll-ue`, {
                method: 'POST',
                body: JSON.stringify({ ue_id: ueId })
            });
        }
        
        if (response.ok) {
            const data = await response.json();
            showAlert('Étudiant inscrit à l\'UE!', 'success');
            loadStudentEnrollments();
        } else {
            const errorText = await response.text();
            showAlert('Erreur: ' + response.status + ' - ' + errorText, 'error');
        }
    } catch (error) {
        showAlert('Erreur: ' + error.message, 'error');
    } finally {
        showLoader(false);
    }
}

// ============================================================================
// TRAITEMENT IA DES RÉCLAMATIONS
// ============================================================================
async function processReclamationIA(reclamationId) {
    showLoader(true);
    try {
        const response = await authenticatedFetch(`/api/reclamations/${reclamationId}/process_ia`, { method: 'POST' });
        const data = await response.json();
        if (data.success) {
            // Récupérer la réclamation à jour pour afficher la proposition IA
            const allResp = await authenticatedFetch('/api/reclamations');
            const allData = await allResp.json();
            const rec = allData.find(r => r.id === reclamationId);
            const iaText = data.ia_response || (rec && rec.ia_decision) || 'Aucune réponse IA disponible';

            // Construire le modal pour montrer la proposition IA
            let modalHtml = `<h2>🤖 Proposition IA</h2>
                <div style="max-height: 400px; overflow:auto; white-space: pre-wrap; background:#f8fafc; padding:12px; border-radius:8px;">${iaText}</div>`;

            // Si la proposition existe et que l'utilisateur est professeur propriétaire ou admin, afficher actions
            const canAct = (currentUser && (currentUser.role === 'admin' || (currentUser.role === 'professor' && rec && rec.subject_title && rec.responder_name === null)));

            // Note: backend vérifie les permissions lors de l'application
            if (currentUser && (currentUser.role === 'admin' || currentUser.role === 'professor')) {
                modalHtml += `<div style="margin-top:12px; display:flex; gap:8px;">
                    <button class="btn btn-success" onclick="applyAIProposal(${reclamationId})">✅ Appliquer la proposition</button>
                    <button class="btn btn-danger" onclick="rejectAIProposal(${reclamationId})">❌ Rejeter la proposition</button>
                </div>`;
            }

            showModal(modalHtml, '800px');
            loadReclamations();
        } else {
            showAlert('Erreur: ' + data.error, 'error');
        }
    } catch (error) {
        showAlert('Erreur: ' + error.message, 'error');
    } finally {
        showLoader(false);
    }
}

async function applyAIProposal(reclamationId) {
    if (!confirm('Appliquer la proposition IA ?')) return;
    showLoader(true);
    try {
        const response = await authenticatedFetch(`/api/reclamations/${reclamationId}/apply_proposal`, { method: 'POST' });
        const data = await response.json();
        if (data.success) {
            showAlert('Proposition IA appliquée avec succès', 'success');
            closeModal();
            loadReclamations();
        } else {
            showAlert('Erreur: ' + data.error, 'error');
        }
    } catch (error) {
        showAlert('Erreur: ' + error.message, 'error');
    } finally {
        showLoader(false);
    }
}

async function rejectAIProposal(reclamationId) {
    if (!confirm('Rejeter la proposition IA ?')) return;
    showLoader(true);
    try {
        const response = await authenticatedFetch(`/api/reclamations/${reclamationId}/reject_proposal`, { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({response: 'Rejeté par le professeur'}) });
        const data = await response.json();
        if (data.success) {
            showAlert('Proposition IA rejetée', 'success');
            closeModal();
            loadReclamations();
        } else {
            showAlert('Erreur: ' + data.error, 'error');
        }
    } catch (error) {
        showAlert('Erreur: ' + error.message, 'error');
    } finally {
        showLoader(false);
    }
}