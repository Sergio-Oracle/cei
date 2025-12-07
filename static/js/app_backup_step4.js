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
            <button class="nav-tab active" onclick="loadDashboard()">📊 Dashboard</button>
            <button class="nav-tab" onclick="loadUsers()">👥 Utilisateurs</button>
            <button class="nav-tab" onclick="loadSubjects()">📝 Sujets</button>
            <button class="nav-tab" onclick="loadReclamations()">⚠️ Réclamations</button>
        </div>`;
    } else if (currentUser.role === 'professor') {
        tabs = `<div class="nav-tabs">
            <button class="nav-tab active" onclick="loadDashboard()">📊 Dashboard</button>
            <button class="nav-tab" onclick="loadCreateSubject()">➕ Créer Sujet</button>
            <button class="nav-tab" onclick="loadCorrectPapers()">✍️ Corriger</button>
            <button class="nav-tab" onclick="loadMySubjects()">📚 Mes Sujets</button>
            <button class="nav-tab" onclick="loadViewResults()">📊 Résultats</button>
            <button class="nav-tab" onclick="loadReclamations()">⚠️ Réclamations</button>
        </div>`;
    } else {
        tabs = `<div class="nav-tabs">
            <button class="nav-tab active" onclick="loadDashboard()">📊 Mes Notes</button>
            <button class="nav-tab" onclick="loadMyReclamations()">⚠️ Mes Réclamations</button>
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
        const data = await response.json();
        document.getElementById('main-content').innerHTML = `
            <div class="page-header"><h2>📊 Tableau de Bord Administrateur</h2></div>
            <div class="grid">
                <div class="stat-card"><div class="stat-label">Total Utilisateurs</div><div class="stat-value">${data.total_users}</div></div>
                <div class="stat-card"><div class="stat-label">Étudiants</div><div class="stat-value">${data.total_students}</div></div>
                <div class="stat-card"><div class="stat-label">Professeurs</div><div class="stat-value">${data.total_professors}</div></div>
                <div class="stat-card"><div class="stat-label">Sujets</div><div class="stat-value">${data.total_subjects}</div></div>
                <div class="stat-card"><div class="stat-label">Copies</div><div class="stat-value">${data.total_papers}</div></div>
                <div class="stat-card"><div class="stat-label">Réclamations</div><div class="stat-value">${data.pending_reclamations}</div></div>
            </div>
        `;
    } catch (error) {
        showAlert('Erreur: ' + error.message, 'error');
    } finally {
        showLoader(false);
    }
}

async function loadProfessorDashboard() {
    showLoader(true);
    try {
        const response = await authenticatedFetch('/api/professor/dashboard');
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

async function loadStudentDashboard() {
    showLoader(true);
    try {
        const response = await authenticatedFetch('/api/student/papers');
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
                    <td>${paper.score ? `<button class="btn btn-sm btn-warning" onclick="showCreateReclamationModal(${paper.id})">⚠️ Réclamer</button>` : ''}</td>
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

// CRÉATION DE SUJET PROFESSEUR
async function loadCreateSubject() {
    if (window.event && window.event.target) setActiveTab(window.event.target);
    document.getElementById('main-content').innerHTML = `
        <div class="page-header">
            <h2>📝 Créer un Sujet d'Examen</h2>
            <p>Uploadez un fichier PDF, DOCX ou TXT contenant le sujet</p>
        </div>
        <div class="card">
            <form id="create-subject-form">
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
}

async function handleCreateSubject(e) {
    e.preventDefault();
    showLoader(true);
    const title = document.getElementById('subject-title').value;
    const fileInput = document.getElementById('subject-file');
    const file = fileInput.files[0];
    if (!file) {
        showAlert('Veuillez sélectionner un fichier', 'error');
        showLoader(false);
        return;
    }
    const formData = new FormData();
    formData.append('title', title);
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

// CORRECTION DE COPIES PROFESSEUR
async function loadCorrectPapers() {
    if (window.event && window.event.target) setActiveTab(window.event.target);
    showLoader(true);
    try {
        const subjectsResponse = await authenticatedFetch('/api/subjects');
        const subjects = await subjectsResponse.json();
        const subjectsOptions = subjects.map(s => `<option value="${s.id}">${s.title}</option>`).join('');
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
                    <button type="submit" class="btn btn-primary">✍️ Corriger cette Copie</button>
                </form>
            </div>
            <div class="card">
                <div class="card-header"><h3>📚 Correction en Lot (Plusieurs Copies)</h3></div>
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
                        <input type="file" id="batch-papers-files" accept=".pdf,.docx,.doc,.txt" multiple required>
                        <small class="form-help">💡 Nommez vos fichiers avec le nom de l'étudiant (ex: copie_jean_dupont.pdf)</small>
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
    const formData = new FormData();
    formData.append('subject_id', subjectId);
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

// Gestion des utilisateurs (Admin)
async function loadUsers() {
    if (window.event && window.event.target) setActiveTab(window.event.target);
    showLoader(true);
    try {
        const response = await authenticatedFetch('/api/admin/users');
        const users = await response.json();
        let usersHTML = users.map(user => `
            <tr>
                <td>${user.full_name}</td>
                <td>${user.email}</td>
                <td><span class="badge">${getRoleLabel(user.role)}</span></td>
                <td>${user.is_active ? '✅ Actif' : '❌ Inactif'}</td>
                <td>
                    <button class="btn btn-sm btn-primary" onclick="showEditUserModal(${user.id})">✏️ Modifier</button>
                    <button class="btn btn-sm btn-danger" onclick="deleteUser(${user.id})">🗑️ Supprimer</button>
                </td>
            </tr>
        `).join('');
        document.getElementById('main-content').innerHTML = `
            <div class="page-header"><h2>👥 Gestion des Utilisateurs</h2><p>${users.length} utilisateur(s)</p></div>
            <div class="card mb-3">
                <button class="btn btn-primary" onclick="showCreateUserModal('student')">➕ Créer Étudiant</button>
                <button class="btn btn-success" onclick="showCreateUserModal('professor')">➕ Créer Professeur</button>
            </div>
            <div class="card">
                <table><thead><tr><th>Nom</th><th>Email</th><th>Rôle</th><th>Statut</th><th>Actions</th></tr></thead><tbody>${usersHTML}</tbody></table>
            </div>
        `;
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

// Sujets
async function loadSubjects() {
    if (window.event && window.event.target) setActiveTab(window.event.target);
    showLoader(true);
    try {
        const response = await authenticatedFetch('/api/subjects');
        const subjects = await response.json();
        let subjectsHTML = subjects.map(s => `
            <tr>
                <td>${s.title}</td>
                <td>${s.creator_name || 'N/A'}</td>
                <td>${new Date(s.created_at).toLocaleDateString('fr-FR')}</td>
                <td>${s.is_active ? '✅' : '❌'}</td>
                <td>
                    <button class="btn btn-sm btn-primary" onclick="viewSubjectDetail(${s.id})">👁️ Voir</button>
                    ${currentUser.role === 'admin' ? `<button class="btn btn-sm btn-danger" onclick="deleteSubject(${s.id})">🗑️</button>` : ''}
                </td>
            </tr>
        `).join('');
        document.getElementById('main-content').innerHTML = `
            <div class="page-header"><h2>📝 Gestion des Sujets</h2><p>${subjects.length} sujet(s)</p></div>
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
        showModal(`
            <h2>📝 ${subject.title}</h2>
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

// Réclamations
async function loadReclamations() {
    if (window.event && window.event.target) setActiveTab(window.event.target);
    showLoader(true);
    try {
        const response = await authenticatedFetch('/api/reclamations');
        const reclamations = await response.json();
        let reclamationsHTML = reclamations.map(r => {
            const statusClass = { 'pending': 'warning', 'resolved': 'success', 'rejected': 'danger' }[r.status] || 'secondary';
            const statusLabel = { 'pending': '⏳ En attente', 'resolved': '✅ Acceptée', 'rejected': '❌ Rejetée' }[r.status];
            return `
                <div class="reclamation-item ${r.status}">
                    <div class="reclamation-header">
                        <div><strong>${r.student_name}</strong> - ${r.subject_title}<br><small>${new Date(r.created_at).toLocaleDateString('fr-FR')}</small></div>
                        <span class="status-badge ${statusClass}">${statusLabel}</span>
                    </div>
                    <p><strong>Raison:</strong> ${r.reason}</p>
                    ${r.response ? `<p><strong>Réponse:</strong> ${r.response}</p>` : ''}
                    ${currentUser.role !== 'student' && r.status === 'pending' ?
                        `<button class="btn btn-sm btn-primary" onclick="showRespondReclamationModal(${r.id})">📝 Répondre</button>` : ''}
                </div>
            `;
        }).join('');
        document.getElementById('main-content').innerHTML = `
            <div class="page-header"><h2>⚠️ Réclamations</h2><p>${reclamations.length} réclamation(s)</p></div>
            <div class="card">${reclamationsHTML || '<p>Aucune réclamation</p>'}</div>
        `;
    } catch (error) {
        showAlert('Erreur: ' + error.message, 'error');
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

// Visualiser les résultats et stats pour professeurs
async function loadViewResults() {
    if (window.event && window.event.target) setActiveTab(window.event.target);
    showLoader(true);
    try {
        const subjectsResponse = await authenticatedFetch('/api/subjects');
        const subjects = await subjectsResponse.json();
        const subjectsOptions = subjects.map(s => `<option value="${s.id}">${s.title}</option>`).join('');
        document.getElementById('main-content').innerHTML = `
            <div class="page-header">
                <h2>📊 Résultats et Statistiques</h2>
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
        // Charger les statistiques avec les bons noms de propriétés (camelCase)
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
            <div style="white-space: pre-wrap; background: #f8fafc; padding: 15px; max-height: 400px; overflow-y: auto;">${paper.grade}</div>
            <button class="btn btn-secondary mt-2" onclick="closeModal()">Fermer</button>
        `, '800px');
    } catch (error) {
        showAlert('Erreur: ' + error.message, 'error');
    } finally {
        showLoader(false);
    }
}

// Utilitaires
function showLoader(show) {
    document.getElementById('loader').style.display = show ? 'flex' : 'none';
}

function showAlert(message, type = 'info') {
    const alertDiv = document.createElement('div');
    alertDiv.className = `alert alert-${type}`;
    alertDiv.textContent = message;
    alertDiv.style.cssText = 'position: fixed; top: 20px; right: 20px; z-index: 10000; min-width: 300px;';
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
