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
    const labels = { 
        'admin': 'Administrateur', 
        'professor': 'Professeur', 
        'student': 'Étudiant' 
    };
    return labels[role] || role;
}

// Navigation
function loadNavigation() {
    const nav = document.getElementById('main-nav');
    let tabs = '';
    if (currentUser.role === 'admin') {
        tabs = `<div class="nav-tabs">
            <button class="nav-tab active" onclick="loadDashboard()">
                <i class="fas fa-chart-line"></i> Dashboard
            </button>
            <button class="nav-tab" onclick="loadUsers()">
                <i class="fas fa-users"></i> Utilisateurs
            </button>
            <button class="nav-tab" onclick="loadSubjects()">
                <i class="fas fa-file-alt"></i> Sujets
            </button>
            <button class="nav-tab" onclick="loadMaquette()">
                <i class="fas fa-layer-group"></i> Maquette
            </button>
            <button class="nav-tab" onclick="loadECAssignments()">
                <i class="fas fa-link"></i> Affectations EC
            </button>
            <button class="nav-tab" onclick="loadStudentEnrollments()">
                <i class="fas fa-user-graduate"></i> Inscriptions UE
            </button>
            <button class="nav-tab" onclick="loadReclamations()">
                <i class="fas fa-exclamation-triangle"></i> Réclamations
            </button>
        </div>`;
    } else if (currentUser.role === 'professor') {
        tabs = `<div class="nav-tabs">
            <button class="nav-tab active" onclick="loadDashboard()">
                <i class="fas fa-chart-line"></i> Dashboard
            </button>
            <button class="nav-tab" onclick="loadCreateSubject()">
                <i class="fas fa-plus-circle"></i> Créer Sujet
            </button>
            <button class="nav-tab" onclick="loadCorrectPapers()">
                <i class="fas fa-pencil-alt"></i> Corriger
            </button>
            <button class="nav-tab" onclick="loadMySubjects()">
                <i class="fas fa-book"></i> Mes Sujets
            </button>
            <button class="nav-tab" onclick="loadViewResults()">
                <i class="fas fa-chart-bar"></i> Résultats
            </button>
            <button class="nav-tab" onclick="loadReclamations()">
                <i class="fas fa-exclamation-triangle"></i> Réclamations
            </button>
        </div>`;
    } else {
        tabs = `<div class="nav-tabs">
            <button class="nav-tab active" onclick="loadDashboard()">
                <i class="fas fa-chart-bar"></i> Mes Notes
            </button>
            <button class="nav-tab" onclick="loadMyReclamations()">
                <i class="fas fa-exclamation-circle"></i> Mes Réclamations
            </button>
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
            <div class="page-header">
                <h2><i class="fas fa-chart-line"></i> Tableau de Bord Administrateur</h2>
            </div>
            <div class="grid">
                <div class="stat-card">
                    <div class="stat-label"><i class="fas fa-users"></i> Total Utilisateurs</div>
                    <div class="stat-value">${data.total_users || 0}</div>
                </div>
                <div class="stat-card">
                    <div class="stat-label"><i class="fas fa-user-graduate"></i> Étudiants</div>
                    <div class="stat-value">${data.total_students || 0}</div>
                </div>
                <div class="stat-card">
                    <div class="stat-label"><i class="fas fa-chalkboard-teacher"></i> Professeurs</div>
                    <div class="stat-value">${data.total_professors || 0}</div>
                </div>
                <div class="stat-card">
                    <div class="stat-label"><i class="fas fa-file-alt"></i> Sujets</div>
                    <div class="stat-value">${data.total_subjects || 0}</div>
                </div>
                <div class="stat-card">
                    <div class="stat-label"><i class="fas fa-file"></i> Copies</div>
                    <div class="stat-value">${data.total_papers || 0}</div>
                </div>
                <div class="stat-card">
                    <div class="stat-label"><i class="fas fa-check-circle"></i> Copies Corrigées</div>
                    <div class="stat-value">${data.total_corrected_papers || 0}</div>
                </div>
                <div class="stat-card">
                    <div class="stat-label"><i class="fas fa-exclamation-triangle"></i> Réclamations</div>
                    <div class="stat-value">${data.pending_reclamations || 0}</div>
                </div>
            </div>
            <div style="margin-top:16px;">
                <button class="btn btn-primary" onclick="loadAdminCorrectedPapers()">
                    <i class="fas fa-file-pdf"></i> Voir copies corrigées récentes
                </button>
            </div>
        `;
    } catch (error) {
        showAlert('Erreur lors du chargement du dashboard: ' + error.message, 'error');
        document.getElementById('main-content').innerHTML = `
            <div class="page-header">
                <h2><i class="fas fa-chart-line"></i> Tableau de Bord Administrateur</h2>
            </div>
            <div class="alert alert-error">
                <i class="fas fa-exclamation-circle"></i>
                <div>Erreur de chargement des données. Veuillez vérifier la base de données ou réessayer.</div>
            </div>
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
                <h2><i class="fas fa-chart-line"></i> Tableau de Bord Professeur</h2>
                <p>Bienvenue ${currentUser.full_name}</p>
            </div>
            <div class="grid">
                <div class="stat-card">
                    <div class="stat-label"><i class="fas fa-book"></i> Mes Sujets</div>
                    <div class="stat-value">${data.my_subjects}</div>
                </div>
                <div class="stat-card">
                    <div class="stat-label"><i class="fas fa-check-circle"></i> Copies Corrigées</div>
                    <div class="stat-value">${data.papers_corrected}</div>
                </div>
            </div>
            <div class="card mt-3">
                <div class="card-header">
                    <h3><i class="fas fa-rocket"></i> Actions Rapides</h3>
                </div>
                <div class="d-flex gap-2">
                    <button class="btn btn-primary" onclick="loadCreateSubject()">
                        <i class="fas fa-plus-circle"></i> Créer un Sujet
                    </button>
                    <button class="btn btn-success" onclick="loadCorrectPapers()">
                        <i class="fas fa-pencil-alt"></i> Corriger des Copies
                    </button>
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
        let html = `<div class="page-header">
            <h2><i class="fas fa-file-pdf"></i> Copies corrigées récentes</h2>
        </div>`;
        if (!data.papers || data.papers.length === 0) {
            html += `<div class="alert alert-info">
                <i class="fas fa-info-circle"></i>
                <div>Aucune copie corrigée récemment.</div>
            </div>`;
        } else {
            html += `<div class="card">
                <table class="user-table">
                    <thead>
                        <tr>
                            <th><i class="fas fa-user"></i> Étudiant</th>
                            <th><i class="fas fa-envelope"></i> Email</th>
                            <th><i class="fas fa-file-alt"></i> Sujet</th>
                            <th><i class="fas fa-star"></i> Note</th>
                            <th><i class="fas fa-calendar"></i> Date</th>
                            <th><i class="fas fa-cog"></i> Actions</th>
                        </tr>
                    </thead>
                    <tbody>`;
            data.papers.forEach(p => {
                html += `<tr>
                    <td>${p.student_name}</td>
                    <td>${p.student_email}</td>
                    <td>${p.subject_title}</td>
                    <td>${p.score !== null ? p.score + '/20' : 'N/A'}</td>
                    <td>${p.corrected_at ? new Date(p.corrected_at).toLocaleString('fr-FR') : 'N/A'}</td>
                    <td>
                        <button class="btn btn-sm btn-primary" onclick="viewPaperDetail(${p.id})">
                            <i class="fas fa-eye"></i> Détail
                        </button>
                    </td>
                </tr>`;
            });
            html += `</tbody></table></div>`;
        }
        document.getElementById('main-content').innerHTML = html;
    } catch (error) {
        showAlert('Erreur: ' + error.message, 'error');
    } finally {
        showLoader(false);
    }
}

// Continuation de app.js - Partie 2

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
                <div class="page-header">
                    <h2><i class="fas fa-chart-bar"></i> Mes Notes</h2>
                    <p>Bienvenue ${currentUser.full_name}</p>
                </div>
                <div class="alert alert-info">
                    <i class="fas fa-info-circle"></i>
                    <div>Vous n'avez pas encore de copies corrigées.</div>
                </div>
            `;
        } else {
            const scores = papers.filter(p => p.score).map(p => p.score);
            const average = scores.length > 0 ? (scores.reduce((a, b) => a + b, 0) / scores.length).toFixed(2) : 0;

            let papersHTML = papers.map(paper => {
                const scoreClass = paper.score >= 10 ? 'success' : 'danger';
                return `<tr>
                    <td>${paper.subject_title}</td>
                    <td><span class="status-badge ${scoreClass}">
                        <i class="fas ${paper.score >= 10 ? 'fa-check' : 'fa-times'}"></i>
                        ${paper.score ? paper.score + '/20' : 'En attente'}
                    </span></td>
                    <td><i class="fas fa-calendar"></i> ${new Date(paper.created_at).toLocaleDateString('fr-FR')}</td>
                    <td>
                        ${paper.score ? `
                            <button class="btn btn-sm btn-success" onclick="exportPaperPDF(${paper.id})" title="Télécharger la copie corrigée">
                                <i class="fas fa-file-pdf"></i> Export PDF
                            </button>
                            <button class="btn btn-sm btn-warning" onclick="showCreateReclamationModal(${paper.id})" title="Contester la note">
                                <i class="fas fa-exclamation-triangle"></i> Réclamer
                            </button>
                        ` : '<span style="color: #94a3b8;"><i class="fas fa-clock"></i> En attente de correction</span>'}
                    </td>
                </tr>`;
            }).join('');

            content.innerHTML = `
                <div class="page-header">
                    <h2><i class="fas fa-chart-bar"></i> Mes Notes</h2>
                    <p>Bienvenue ${currentUser.full_name}</p>
                </div>
                <div class="grid">
                    <div class="stat-card">
                        <div class="stat-label"><i class="fas fa-file"></i> Copies</div>
                        <div class="stat-value">${papers.length}</div>
                    </div>
                    <div class="stat-card">
                        <div class="stat-label"><i class="fas fa-star"></i> Moyenne</div>
                        <div class="stat-value">${average}/20</div>
                    </div>
                </div>
                <div class="card mt-3">
                    <div class="card-header">
                        <h3><i class="fas fa-file-alt"></i> Mes Copies</h3>
                    </div>
                    <table>
                        <thead>
                            <tr>
                                <th><i class="fas fa-book"></i> Sujet</th>
                                <th><i class="fas fa-star"></i> Note</th>
                                <th><i class="fas fa-calendar"></i> Date</th>
                                <th><i class="fas fa-cog"></i> Actions</th>
                            </tr>
                        </thead>
                        <tbody>${papersHTML}</tbody>
                    </table>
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
// GESTION DES UTILISATEURS
// ============================================================================
async function loadUsers() {
    if (window.event && window.event.target) setActiveTab(window.event.target);
    showLoader(true);
   
    try {
        const response = await authenticatedFetch('/api/admin/users');
        const users = await response.json();
       
        const students = users.filter(u => u.role === 'student');
        const professors = users.filter(u => u.role === 'professor');
        const admins = users.filter(u => u.role === 'admin');
       
        let html = `
        <div class="user-management">
            <div class="user-header">
                <h2>Gestion des Utilisateurs</h2>
                <div class="user-stats">
                    <span>${admins.length} admin(s)</span>
                    <span>${professors.length} professeur(s)</span>
                    <span>${students.length} étudiant(s)</span>
                </div>
            </div>
            <div class="create-buttons">
                <button onclick="showCreateUserModal('student')" class="btn btn-primary">
                    ➕ Créer Étudiant
                </button>
                <button onclick="showCreateUserModal('professor')" class="btn btn-primary">
                    ➕ Créer Professeur
                </button>
                <button onclick="showImportUsersModal()" class="btn btn-success">
                    📥 Import CSV Bulk
                </button>
            </div>
    `;
        // Section ADMINISTRATEURS
        if (admins.length > 0) {
            html += `
                <div class="user-section">
                    <h3><i class="fas fa-crown"></i> Administrateurs (${admins.length})</h3>
                    <table class="user-table">
                        <thead>
                            <tr>
                                <th><i class="fas fa-user"></i> Nom</th>
                                <th><i class="fas fa-envelope"></i> Email</th>
                                <th><i class="fas fa-check-circle"></i> Statut</th>
                                <th><i class="fas fa-cog"></i> Actions</th>
                            </tr>
                        </thead>
                        <tbody>
            `;
           
            admins.forEach(user => {
                html += `
                    <tr>
                        <td>${user.full_name}</td>
                        <td>${user.email}</td>
                        <td>${user.is_active ? '<i class="fas fa-check-circle" style="color: var(--success)"></i> Actif' : '<i class="fas fa-times-circle" style="color: var(--danger)"></i> Inactif'}</td>
                        <td>
                            <button onclick="showEditUserModal(${user.id})" class="btn-icon-sm btn-primary">
                                <i class="fas fa-edit"></i> Modifier
                            </button>
                        </td>
                    </tr>
                `;
            });
           
            html += `</tbody></table></div>`;
        }
       
        // Section PROFESSEURS
        html += `
            <div class="user-section">
                <h3><i class="fas fa-chalkboard-teacher"></i> Professeurs (${professors.length})</h3>
        `;
       
        if (professors.length === 0) {
            html += `<p class="empty-message"><i class="fas fa-inbox"></i> Aucun professeur pour le moment</p>`;
        } else {
            html += `
                <table class="user-table">
                    <thead>
                        <tr>
                            <th><i class="fas fa-user"></i> Nom</th>
                            <th><i class="fas fa-envelope"></i> Email</th>
                            <th><i class="fas fa-check-circle"></i> Statut</th>
                            <th><i class="fas fa-cog"></i> Actions</th>
                        </tr>
                    </thead>
                    <tbody>
            `;
           
            professors.forEach(user => {
                html += `
                    <tr>
                        <td>${user.full_name}</td>
                        <td>${user.email}</td>
                        <td>${user.is_active ? '<i class="fas fa-check-circle" style="color: var(--success)"></i> Actif' : '<i class="fas fa-times-circle" style="color: var(--danger)"></i> Inactif'}</td>
                        <td>
                            <button onclick="showEditUserModal(${user.id})" class="btn-icon-sm btn-primary">
                                <i class="fas fa-edit"></i> Modifier
                            </button>
                            <button onclick="deleteUser(${user.id})" class="btn-icon-sm btn-danger">
                                <i class="fas fa-trash"></i> Supprimer
                            </button>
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
                <h3><i class="fas fa-user-graduate"></i> Étudiants (${students.length})</h3>
        `;
       
        if (students.length === 0) {
            html += `<p class="empty-message"><i class="fas fa-inbox"></i> Aucun étudiant pour le moment</p>`;
        } else {
            html += `
                <table class="user-table">
                    <thead>
                        <tr>
                            <th><i class="fas fa-user"></i> Nom</th>
                            <th><i class="fas fa-envelope"></i> Email</th>
                            <th><i class="fas fa-check-circle"></i> Statut</th>
                            <th><i class="fas fa-cog"></i> Actions</th>
                        </tr>
                    </thead>
                    <tbody>
            `;
           
            students.forEach(user => {
                html += `
                    <tr>
                        <td>${user.full_name}</td>
                        <td>${user.email}</td>
                        <td>${user.is_active ? '<i class="fas fa-check-circle" style="color: var(--success)"></i> Actif' : '<i class="fas fa-times-circle" style="color: var(--danger)"></i> Inactif'}</td>
                        <td>
                            <button onclick="showEditUserModal(${user.id})" class="btn-icon-sm btn-primary">
                                <i class="fas fa-edit"></i> Modifier
                            </button>
                            <button onclick="deleteUser(${user.id})" class="btn-icon-sm btn-danger">
                                <i class="fas fa-trash"></i> Supprimer
                            </button>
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
        <h2><i class="fas fa-user-plus"></i> Créer un ${role === 'professor' ? 'Professeur' : 'Étudiant'}</h2>
        <form id="create-user-form">
            <div class="form-group">
                <label><i class="fas fa-user"></i> Nom Complet *</label>
                <input type="text" id="new-user-name" required>
            </div>
            <div class="form-group">
                <label><i class="fas fa-envelope"></i> Email *</label>
                <input type="email" id="new-user-email" required>
            </div>
            <div class="form-group">
                <label><i class="fas fa-lock"></i> Mot de Passe *</label>
                <input type="password" id="new-user-password" required>
            </div>
            <div class="form-group">
                <label><i class="fas fa-user-tag"></i> Rôle</label>
                <select id="new-user-role">
                    <option value="student" ${role === 'student' ? 'selected' : ''}>Étudiant</option>
                    <option value="professor" ${role === 'professor' ? 'selected' : ''}>Professeur</option>
                </select>
            </div>
            <div class="d-flex gap-2 mt-2">
                <button type="submit" class="btn btn-primary">
                    <i class="fas fa-check"></i> Créer
                </button>
                <button type="button" class="btn btn-secondary" onclick="closeModal()">
                    <i class="fas fa-times"></i> Annuler
                </button>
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

// ============================================================================
// FONCTION MANQUANTE : MODIFIER UTILISATEUR
// ============================================================================

async function showEditUserModal(userId) {
    showLoader(true);
    try {
        // Récupérer les données de l'utilisateur
        const response = await authenticatedFetch('/api/admin/users');
        const users = await response.json();
        const user = users.find(u => u.id === userId);

        if (!user) {
            showAlert('Utilisateur non trouvé', 'error');
            showLoader(false);
            return;
        }

        const modalContent = `
            <h2><i class="fas fa-user-edit"></i> Modifier l'Utilisateur</h2>
            <form id="edit-user-form">
                <div class="form-group">
                    <label><i class="fas fa-user"></i> Nom Complet *</label>
                    <input type="text" id="edit-user-name" required value="${user.full_name}">
                </div>
                <div class="form-group">
                    <label><i class="fas fa-envelope"></i> Email *</label>
                    <input type="email" id="edit-user-email" required value="${user.email}">
                </div>
                <div class="form-group">
                    <label><i class="fas fa-lock"></i> Nouveau Mot de Passe (laisser vide pour ne pas changer)</label>
                    <input type="password" id="edit-user-password" placeholder="Nouveau mot de passe (optionnel)">
                </div>
                <div class="form-group">
                    <label><i class="fas fa-user-tag"></i> Rôle</label>
                    <select id="edit-user-role">
                        <option value="student" ${user.role === 'student' ? 'selected' : ''}>Étudiant</option>
                        <option value="professor" ${user.role === 'professor' ? 'selected' : ''}>Professeur</option>
                        <option value="admin" ${user.role === 'admin' ? 'selected' : ''}>Administrateur</option>
                    </select>
                </div>
                <div class="form-group">
                    <label>
                        <input type="checkbox" id="edit-user-active" ${user.is_active ? 'checked' : ''}>
                        Compte actif
                    </label>
                </div>
                <div class="d-flex gap-2 mt-2">
                    <button type="submit" class="btn btn-primary">
                        <i class="fas fa-check"></i> Enregistrer
                    </button>
                    <button type="button" class="btn btn-secondary" onclick="closeModal()">
                        <i class="fas fa-times"></i> Annuler
                    </button>
                </div>
            </form>
        `;
        
        showModal(modalContent);
        showLoader(false);

        // Gestionnaire de soumission
        document.getElementById('edit-user-form').addEventListener('submit', async (e) => {
            e.preventDefault();
            showLoader(true);
            
            try {
                const updateData = {
                    full_name: document.getElementById('edit-user-name').value,
                    email: document.getElementById('edit-user-email').value,
                    role: document.getElementById('edit-user-role').value,
                    is_active: document.getElementById('edit-user-active').checked
                };

                // Ajouter le mot de passe seulement s'il a été rempli
                const password = document.getElementById('edit-user-password').value;
                if (password) {
                    updateData.password = password;
                }

                const response = await authenticatedFetch(`/api/admin/users/${userId}`, {
                    method: 'PUT',
                    body: JSON.stringify(updateData)
                });

                const data = await response.json();
                
                if (data.success) {
                    showAlert('Utilisateur modifié avec succès!', 'success');
                    closeModal();
                    loadUsers(); // Recharger la liste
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
        showAlert('Erreur lors du chargement des données: ' + error.message, 'error');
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
// GESTION DES SUJETS
// ============================================================================
async function loadSubjects() {
    if (window.event && window.event.target) setActiveTab(window.event.target);
    showLoader(true);
    try {
        const response = await authenticatedFetch('/api/subjects');
        const subjects = await response.json();
        if (subjects.length === 0) {
            document.getElementById('main-content').innerHTML = `
                <div class="page-header">
                    <h2><i class="fas fa-file-alt"></i> Gestion des Sujets</h2>
                </div>
                <div class="alert alert-info">
                    <i class="fas fa-info-circle"></i>
                    <div>
                        ${currentUser.role === 'professor' ?
                            'Vous n\'avez créé aucun sujet. <button class="btn btn-primary" onclick="loadCreateSubject()"><i class="fas fa-plus"></i> Créer un Sujet</button>' :
                            'Aucun sujet disponible.'
                        }
                    </div>
                </div>
            `;
            showLoader(false);
            return;
        }
        let subjectsHTML = subjects.map(s => {
            const ecInfo = s.ec_code ? `<br><small><i class="fas fa-book"></i> ${s.ec_code}: ${s.ec_name}</small>` : '';
            return `
            <tr>
                <td>${s.title}${ecInfo}</td>
                <td>${s.creator_name || 'N/A'}</td>
                <td><i class="fas fa-calendar"></i> ${new Date(s.created_at).toLocaleDateString('fr-FR')}</td>
                <td>${s.is_active ? '<i class="fas fa-check-circle" style="color: var(--success)"></i>' : '<i class="fas fa-times-circle" style="color: var(--danger)"></i>'}</td>
                <td>
                    <button class="btn btn-sm btn-primary" onclick="viewSubjectDetail(${s.id})">
                        <i class="fas fa-eye"></i> Voir
                    </button>
                    ${currentUser.role === 'admin' || (currentUser.role === 'professor' && s.creator_id === currentUser.id) ?
                        `<button class="btn btn-sm btn-danger" onclick="deleteSubject(${s.id})"><i class="fas fa-trash"></i></button>` : ''}
                </td>
            </tr>
        `}).join('');
        document.getElementById('main-content').innerHTML = `
            <div class="page-header">
                <h2><i class="fas fa-file-alt"></i> Gestion des Sujets</h2>
                <p>${subjects.length} sujet(s) ${currentUser.role === 'professor' ? '(vos sujets uniquement)' : ''}</p>
            </div>
            <div class="card">
                <table>
                    <thead>
                        <tr>
                            <th><i class="fas fa-heading"></i> Titre</th>
                            <th><i class="fas fa-user"></i> Créateur</th>
                            <th><i class="fas fa-calendar"></i> Date</th>
                            <th><i class="fas fa-check-circle"></i> Statut</th>
                            <th><i class="fas fa-cog"></i> Actions</th>
                        </tr>
                    </thead>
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

// ============================================================================
// UTILITAIRES
// ============================================================================
function showLoader(show) {
    document.getElementById('loader').style.display = show ? 'flex' : 'none';
}

function showAlert(message, type = 'info') {
    const icons = {
        'info': 'fa-info-circle',
        'success': 'fa-check-circle',
        'warning': 'fa-exclamation-triangle',
        'error': 'fa-exclamation-circle'
    };
    const alertDiv = document.createElement('div');
    alertDiv.className = `alert alert-${type}`;
    alertDiv.innerHTML = `
        <i class="fas ${icons[type]}"></i>
        <div>${message}</div>
    `;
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

// Continuation de app.js - Partie 3 (Fonctions restantes)

// ============================================================================
// CRÉATION DE SUJET
// ============================================================================
async function loadCreateSubject() {
    if (window.event && window.event.target) setActiveTab(window.event.target);
    showLoader(true);
    try {
        const ecsResponse = await authenticatedFetch('/api/ecs');
        const ecs = await ecsResponse.json();
        let ecsOptions = '<option value="">-- Optionnel: Lier à un EC --</option>';
        ecs.forEach(ec => {
            ecsOptions += `<option value="${ec.id}">${ec.ue_code} - ${ec.code}: ${ec.name}</option>`;
        });
        document.getElementById('main-content').innerHTML = `
            <div class="page-header">
                <h2><i class="fas fa-plus-circle"></i> Créer un Sujet d'Examen</h2>
                <p>Uploadez un fichier PDF, DOCX ou TXT contenant le sujet</p>
            </div>
            <div class="card">
                <form id="create-subject-form">
                    <div class="form-group">
                        <label><i class="fas fa-layer-group"></i> Élément Constitutif (EC)</label>
                        <select id="subject-ec">${ecsOptions}</select>
                        <small class="form-help"><i class="fas fa-info-circle"></i> Associez ce sujet à un EC de la maquette pédagogique</small>
                    </div>
                    <div class="form-group">
                        <label><i class="fas fa-heading"></i> Titre du Sujet *</label>
                        <input type="text" id="subject-title" required placeholder="Ex: Examen Blockchain">
                    </div>
                    <div class="form-group">
                        <label><i class="fas fa-file-upload"></i> Fichier du Sujet (PDF, DOCX, TXT) *</label>
                        <input type="file" id="subject-file" accept=".pdf,.docx,.doc,.txt" required>
                        <small class="form-help"><i class="fas fa-lightbulb"></i> Le système analysera automatiquement le sujet et générera un barème de notation</small>
                    </div>
                    <div class="d-flex gap-2">
                        <button type="submit" class="btn btn-primary">
                            <i class="fas fa-plus-circle"></i> Créer le Sujet
                        </button>
                        <button type="button" class="btn btn-secondary" onclick="loadDashboard()">
                            <i class="fas fa-times"></i> Annuler
                        </button>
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
// CORRECTION DE COPIES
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
                    <h2><i class="fas fa-pencil-alt"></i> Corriger des Copies</h2>
                </div>
                <div class="alert alert-warning">
                    <i class="fas fa-exclamation-triangle"></i>
                    <div>
                        Vous n'avez créé aucun sujet. Veuillez d'abord créer un sujet d'examen.
                        <br><br>
                        <button class="btn btn-primary" onclick="loadCreateSubject()">
                            <i class="fas fa-plus-circle"></i> Créer un Sujet
                        </button>
                    </div>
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
                <h2><i class="fas fa-pencil-alt"></i> Corriger des Copies</h2>
                <p>Correction automatique avec IA</p>
            </div>
            <div class="card mb-3">
                <div class="card-header">
                    <h3><i class="fas fa-file"></i> Correction d'une Seule Copie</h3>
                </div>
                <form id="single-correction-form">
                    <div class="form-group">
                        <label><i class="fas fa-book"></i> Sujet d'Examen *</label>
                        <select id="single-subject" required>
                            <option value="">-- Choisir un sujet --</option>
                            ${subjectsOptions}
                        </select>
                    </div>
                    <div class="form-group">
                        <label><i class="fas fa-user"></i> Nom de l'Étudiant *</label>
                        <input type="text" id="single-student-name" placeholder="Ex: Jean Dupont" required>
                    </div>
                    <div class="form-group">
                        <label><i class="fas fa-file-upload"></i> Copie de l'Étudiant (PDF, DOCX, TXT) *</label>
                        <input type="file" id="single-paper-file" accept=".pdf,.docx,.doc,.txt" required>
                    </div>
                    <button type="submit" class="btn btn-primary">
                        <i class="fas fa-check"></i> Corriger cette Copie
                    </button>
                </form>
            </div>
            <div class="card">
                <div class="card-header">
                    <h3><i class="fas fa-folder-open"></i> Correction en Lot (Plusieurs Copies)</h3>
                    <p style="color: #64748b; font-size: 14px; margin-top: 8px;">
                        <i class="fas fa-lightbulb"></i> Sélectionnez plusieurs fichiers à la fois ou glissez-déposez un dossier complet
                    </p>
                </div>
                <form id="batch-correction-form">
                    <div class="form-group">
                        <label><i class="fas fa-book"></i> Sujet d'Examen *</label>
                        <select id="batch-subject" required>
                            <option value="">-- Choisir un sujet --</option>
                            ${subjectsOptions}
                        </select>
                    </div>
                    <div class="form-group">
                        <label><i class="fas fa-folder"></i> Copies des Étudiants (PDF, DOCX, TXT) *</label>
                        <input type="file" id="batch-papers-files" accept=".pdf,.docx,.doc,.txt" multiple required
                               webkitdirectory directory>
                        <small class="form-help">
                            <i class="fas fa-info-circle"></i> <strong>Astuce:</strong> Nommez vos fichiers avec le nom de l'étudiant (ex: copie_jean_dupont.pdf)<br>
                            <i class="fas fa-folder-open"></i> Vous pouvez aussi sélectionner un dossier entier contenant toutes les copies
                        </small>
                    </div>
                    <div class="form-group">
                        <label>
                            <input type="checkbox" id="batch-auto-extract" checked> 
                            Extraire automatiquement les noms depuis les copies et envoyer les emails aux étudiants (si adresse valide)
                        </label>
                    </div>
                    <button type="submit" class="btn btn-success">
                        <i class="fas fa-check-double"></i> Corriger Toutes les Copies
                    </button>
                </form>
            </div>
            <div id="correction-results" class="card mt-3" style="display: none;">
                <div class="card-header">
                    <h3><i class="fas fa-chart-bar"></i> Résultats</h3>
                </div>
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
            const statusLabel = { 
                'pending': '<i class="fas fa-clock"></i> En attente', 
                'resolved': '<i class="fas fa-check-circle"></i> Acceptée', 
                'rejected': '<i class="fas fa-times-circle"></i> Rejetée' 
            }[r.status];
            const hasIAProposal = r.ia_proposed_status && r.status === 'pending';

            return `
                <div class="reclamation-item ${r.status}">
                    <div class="reclamation-header">
                        <div>
                            <strong><i class="fas fa-user"></i> ${r.student_name}</strong> - ${r.subject_title}
                            <br><small><i class="fas fa-calendar"></i> ${new Date(r.created_at).toLocaleDateString('fr-FR')}</small>
                            ${hasIAProposal ? `<br><span style="color:#f59e0b; font-weight:bold;"><i class="fas fa-lightbulb"></i> Proposition IA disponible</span>` : ''}
                        </div>
                        <span class="status-badge ${statusClass}">${statusLabel}</span>
                    </div>
                    <p><strong><i class="fas fa-comment"></i> Raison:</strong> ${r.reason}</p>
                    ${r.response ? `<p><strong><i class="fas fa-reply"></i> Réponse:</strong> ${r.response}</p>` : ''}
                    ${r.ia_proposed_reason ? `<p><strong><i class="fas fa-robot"></i> Proposition IA:</strong> ${r.ia_proposed_reason}</p>` : ''}
                    ${currentUser.role !== 'student' && r.status === 'pending' ?
                        `<button class="btn btn-sm btn-primary" onclick="showRespondReclamationModal(${r.id})">
                            <i class="fas fa-reply"></i> Répondre
                        </button>
                         <button class="btn btn-sm btn-info" onclick="processReclamationIA(${r.id})">
                            <i class="fas fa-brain"></i> Traiter IA
                        </button>` : ''}
                </div>
            `;
        }).join('');
        document.getElementById('main-content').innerHTML = `
            <div class="page-header">
                <h2><i class="fas fa-exclamation-triangle"></i> Réclamations</h2>
                <p>${reclamations.length} réclamation(s)</p>
            </div>
            <div class="card">${reclamationsHTML || '<p><i class="fas fa-inbox"></i> Aucune réclamation</p>'}</div>
        `;
    } catch (error) {
        showAlert('Erreur lors du chargement des réclamations: ' + error.message, 'error');
        document.getElementById('main-content').innerHTML = `
            <div class="page-header">
                <h2><i class="fas fa-exclamation-triangle"></i> Réclamations</h2>
            </div>
            <div class="alert alert-error">
                <i class="fas fa-exclamation-circle"></i>
                <div>Erreur de chargement des données. Veuillez vérifier la base de données ou réessayer.</div>
            </div>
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
        <h2><i class="fas fa-exclamation-triangle"></i> Créer une Réclamation</h2>
        <form id="create-reclamation-form">
            <div class="form-group">
                <label><i class="fas fa-comment"></i> Raison *</label>
                <textarea id="reclamation-reason" rows="5" required></textarea>
            </div>
            <div class="d-flex gap-2 mt-2">
                <button type="submit" class="btn btn-warning">
                    <i class="fas fa-paper-plane"></i> Soumettre
                </button>
                <button type="button" class="btn btn-secondary" onclick="closeModal()">
                    <i class="fas fa-times"></i> Annuler
                </button>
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

// ============================================================================
// AFFECTATIONS EC
// ============================================================================
async function loadECAssignments() {
    if (window.event && window.event.target) setActiveTab(window.event.target);
    showLoader(true);
    try {
        const ecsResponse = await authenticatedFetch('/api/ecs');
        const ecs = await ecsResponse.json();
        
        const usersResponse = await authenticatedFetch('/api/admin/users');
        const allUsers = await usersResponse.json();
        const professors = allUsers.filter(u => u.role === 'professor');
        
        let html = `
            <div class="page-header">
                <h2><i class="fas fa-link"></i> Affectations EC aux Professeurs</h2>
                <p>Assignez les ECs aux professeurs responsables</p>
            </div>
            <div class="card">
                <div class="card-header">
                    <h3><i class="fas fa-layer-group"></i> Liste des ECs</h3>
                </div>
                <table>
                    <thead>
                        <tr>
                            <th><i class="fas fa-tag"></i> Code EC</th>
                            <th><i class="fas fa-book"></i> Nom</th>
                            <th><i class="fas fa-layer-group"></i> UE</th>
                            <th><i class="fas fa-user"></i> Professeur Assigné</th>
                            <th><i class="fas fa-cog"></i> Actions</th>
                        </tr>
                    </thead>
                    <tbody>
        `;
        
        let professorsOptions = '<option value="">-- Sélectionner un professeur --</option>';
        professors.forEach(prof => {
            professorsOptions += `<option value="${prof.id}">${prof.full_name}</option>`;
        });
        
        if (ecs.length === 0) {
            html += '<tr><td colspan="5"><i class="fas fa-inbox"></i> Aucun EC disponible</td></tr>';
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
                            <button class="btn btn-sm btn-primary" onclick="assignECToProfessor(${ec.id})">
                                <i class="fas fa-link"></i> Assigner
                            </button>
                        </td>
                    </tr>
                `;
            });
        }
        
        html += `</tbody></table></div>`;
        document.getElementById('main-content').innerHTML = html;
    } catch (error) {
        showAlert('Erreur: ' + error.message, 'error');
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
        let response = await authenticatedFetch(`/api/admin/ecs/${ecId}/assign`, {
            method: 'POST',
            body: JSON.stringify({ professor_id: professorId })
        });
        if (response.ok) {
            showAlert('EC assigné au professeur!', 'success');
            loadECAssignments();
        } else {
            showAlert('Erreur lors de l\'affectation', 'error');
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
        const formationsResponse = await authenticatedFetch('/api/formations');
        const formations = await formationsResponse.json();
        
        const usersResponse = await authenticatedFetch('/api/admin/users');
        const allUsers = await usersResponse.json();
        const students = allUsers.filter(u => u.role === 'student');
        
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
                    } catch (e) {}
                }
            } catch (e) {}
        }
        
        let html = `
            <div class="page-header">
                <h2><i class="fas fa-user-graduate"></i> Inscriptions UE des Étudiants</h2>
                <p>Gérez les inscriptions aux UEs</p>
            </div>
            <div class="card">
                <div class="card-header">
                    <h3><i class="fas fa-users"></i> Étudiants</h3>
                </div>
                <table>
                    <thead>
                        <tr>
                            <th><i class="fas fa-user"></i> Nom Étudiant</th>
                            <th><i class="fas fa-envelope"></i> Email</th>
                            <th><i class="fas fa-layer-group"></i> UE Sélectionnée</th>
                            <th><i class="fas fa-cog"></i> Actions</th>
                        </tr>
                    </thead>
                    <tbody>
        `;
        
        let uesOptions = '<option value="">-- Sélectionner une UE --</option>';
        ues.forEach(ue => {
            uesOptions += `<option value="${ue.id}">${ue.code}: ${ue.name}</option>`;
        });
        
        if (students.length === 0) {
            html += '<tr><td colspan="4"><i class="fas fa-inbox"></i> Aucun étudiant disponible</td></tr>';
        } else {
            students.forEach(student => {
                html += `
                    <tr>
                        <td><strong>${student.full_name}</strong></td>
                        <td>${student.email}</td>
                        <td>
                            <select id="student-ue-${student.id}" class="student-ue-select">
                                ${uesOptions}
                            </select>
                        </td>
                        <td>
                            <button class="btn btn-sm btn-primary" onclick="enrollStudentToUE(${student.id})">
                                <i class="fas fa-check"></i> Inscrire
                            </button>
                        </td>
                    </tr>
                `;
            });
        }
        
        html += `</tbody></table></div>`;
        document.getElementById('main-content').innerHTML = html;
    } catch (error) {
        showAlert('Erreur: ' + error.message, 'error');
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
        const response = await authenticatedFetch(`/api/admin/students/${studentId}/enroll`, {
            method: 'POST',
            body: JSON.stringify({ ue_id: ueId })
        });
        if (response.ok) {
            showAlert('Étudiant inscrit à l\'UE!', 'success');
            loadStudentEnrollments();
        } else {
            showAlert('Erreur lors de l\'inscription', 'error');
        }
    } catch (error) {
        showAlert('Erreur: ' + error.message, 'error');
    } finally {
        showLoader(false);
    }
}

// ============================================================================
// GESTION DE LA MAQUETTE PÉDAGOGIQUE COMPLÈTE
// ============================================================================

async function loadMaquette() {
    if (window.event && window.event.target) setActiveTab(window.event.target);
    showLoader(true);
    try {
        const response = await authenticatedFetch('/api/formations');
        const formations = await response.json();
        
        let html = `
            <div class="page-header">
                <h2><i class="fas fa-layer-group"></i> Maquette Pédagogique - Gestion Complète</h2>
                <p>Gérez les formations, semestres, UEs et ECs</p>
                <div class="alert alert-info" style="margin-top: 10px;">
                    <strong><i class="fas fa-info-circle"></i> Important:</strong> Pour lier des sujets à des ECs, créez d'abord :
                    <ol style="margin: 10px 0 0 20px;">
                        <li>Une Formation</li>
                        <li>Un Semestre (bouton ➕ Semestre)</li>
                        <li>Une UE (bouton "📖 Voir Semestres" puis "➕ UE")</li>
                        <li>Un EC (bouton "👁️ UEs" puis "👁️ ECs" puis "➕ EC")</li>
                    </ol>
                </div>
            </div>
            
            <div class="card">
                <div class="card-header">
                    <h3><i class="fas fa-university"></i> Formations</h3>
                </div>
                <div style="display: flex; gap: 12px; margin-bottom: 16px;">
                    <button class="btn btn-primary" onclick="showCreateFormationModal()">
                        <i class="fas fa-plus"></i> Nouvelle Formation
                    </button>
                    <button class="btn btn-success" onclick="showImportMaquetteModal()">
                        <i class="fas fa-file-csv"></i> Import CSV Bulk
                    </button>
                </div>
        `;
        
        if (formations.length === 0) {
            html += `<p class="empty-message"><i class="fas fa-inbox"></i> Aucune formation créée</p>`;
        } else {
            html += `<div class="formations-list">`;
            
            for (const formation of formations) {
                // Récupérer les semestres de cette formation
                const semestersResponse = await authenticatedFetch(`/api/formations/${formation.id}/semesters`);
                const semesters = await semestersResponse.json();
                
                html += `
                    <div class="formation-card">
                        <div class="formation-header">
                            <div>
                                <h4>
                                    <i class="fas fa-graduation-cap"></i> 
                                    ${formation.code} - ${formation.name}
                                </h4>
                                <p style="color: #64748b; margin: 5px 0;">
                                    ${formation.level || 'N/A'} | ${formation.department || 'N/A'}
                                </p>
                                <small style="color: #94a3b8;">
                                    <i class="fas fa-book"></i> ${formation.semesters_count || 0} semestre(s)
                                </small>
                            </div>
                            <div class="formation-actions">
                                <button class="btn btn-sm btn-primary" onclick="showEditFormationModal(${formation.id})">
                                    <i class="fas fa-edit"></i>
                                </button>
                                <button class="btn btn-sm btn-success" onclick="showCreateSemesterModal(${formation.id})">
                                    <i class="fas fa-plus"></i> Semestre
                                </button>
                                <button class="btn btn-sm btn-danger" onclick="deleteFormation(${formation.id})">
                                    <i class="fas fa-trash"></i>
                                </button>
                            </div>
                        </div>
                        
                        <div class="semesters-container">
                `;
                
                if (semesters.length > 0) {
                    for (const semester of semesters) {
                        // Récupérer les UEs de ce semestre
                        const uesResponse = await authenticatedFetch(`/api/semesters/${semester.id}/ues`);
                        const ues = await uesResponse.json();
                        
                        html += `
                            <div class="semester-card">
                                <div class="semester-header">
                                    <div>
                                        <strong><i class="fas fa-calendar-alt"></i> Semestre ${semester.number}</strong>
                                        ${semester.name ? `- ${semester.name}` : ''}
                                        <span style="color: #64748b; margin-left: 10px;">
                                            <i class="fas fa-star"></i> ${semester.total_credits} crédits
                                        </span>
                                    </div>
                                    <div>
                                        <button class="btn btn-sm btn-primary" onclick="showEditSemesterModal(${semester.id})">
                                            <i class="fas fa-edit"></i>
                                        </button>
                                        <button class="btn btn-sm btn-success" onclick="showCreateUEModal(${semester.id})">
                                            <i class="fas fa-plus"></i> UE
                                        </button>
                                        <button class="btn btn-sm btn-danger" onclick="deleteSemester(${semester.id})">
                                            <i class="fas fa-trash"></i>
                                        </button>
                                    </div>
                                </div>
                                
                                <div class="ues-container">
                        `;
                        
                        if (ues.length > 0) {
                            for (const ue of ues) {
                                // Récupérer les ECs de cette UE
                                const ecsResponse = await authenticatedFetch(`/api/ues/${ue.id}/ecs`);
                                const ecs = await ecsResponse.json();
                                
                                html += `
                                    <div class="ue-card">
                                        <div class="ue-header">
                                            <div>
                                                <strong><i class="fas fa-book-open"></i> ${ue.code}</strong> - ${ue.name}
                                                <span style="color: #64748b; margin-left: 10px;">
                                                    <i class="fas fa-award"></i> ${ue.credits} crédits
                                                </span>
                                            </div>
                                            <div>
                                                <button class="btn btn-sm btn-primary" onclick="showEditUEModal(${ue.id})">
                                                    <i class="fas fa-edit"></i>
                                                </button>
                                                <button class="btn btn-sm btn-success" onclick="showCreateECModal(${ue.id})">
                                                    <i class="fas fa-plus"></i> EC
                                                </button>
                                                <button class="btn btn-sm btn-danger" onclick="deleteUE(${ue.id})">
                                                    <i class="fas fa-trash"></i>
                                                </button>
                                            </div>
                                        </div>
                                        
                                        <div class="ecs-list">
                                `;
                                
                                if (ecs.length > 0) {
                                    ecs.forEach(ec => {
                                        html += `
                                            <div class="ec-item">
                                                <div>
                                                    <strong>${ec.code}</strong> - ${ec.name}
                                                    <br>
                                                    <small style="color: #64748b;">
                                                        CM: ${ec.cm}h | TD: ${ec.td}h | TP: ${ec.tp}h | Coef: ${ec.coefficient}
                                                    </small>
                                                </div>
                                                <div>
                                                    <button class="btn btn-sm btn-primary" onclick="showEditECModal(${ec.id})">
                                                        <i class="fas fa-edit"></i>
                                                    </button>
                                                    <button class="btn btn-sm btn-danger" onclick="deleteEC(${ec.id})">
                                                        <i class="fas fa-trash"></i>
                                                    </button>
                                                </div>
                                            </div>
                                        `;
                                    });
                                } else {
                                    html += `<p class="empty-message"><i class="fas fa-inbox"></i> Aucun EC</p>`;
                                }
                                
                                html += `
                                        </div>
                                    </div>
                                `;
                            }
                        } else {
                            html += `<p class="empty-message"><i class="fas fa-inbox"></i> Aucune UE</p>`;
                        }
                        
                        html += `
                                </div>
                            </div>
                        `;
                    }
                } else {
                    html += `<p class="empty-message"><i class="fas fa-inbox"></i> Aucun semestre</p>`;
                }
                
                html += `
                        </div>
                    </div>
                `;
            }
            
            html += `</div>`;
        }
        
        html += `</div>`;
        
        document.getElementById('main-content').innerHTML = html;
    } catch (error) {
        showAlert('Erreur: ' + error.message, 'error');
    } finally {
        showLoader(false);
    }
}

// ============================================================================
// MODALS POUR FORMATIONS
// ============================================================================

function showCreateFormationModal() {
    const modalContent = `
        <h2><i class="fas fa-plus"></i> Créer une Formation</h2>
        <form id="create-formation-form">
            <div class="form-group">
                <label><i class="fas fa-code"></i> Code *</label>
                <input type="text" id="formation-code" required placeholder="Ex: M2-TELCO">
            </div>
            <div class="form-group">
                <label><i class="fas fa-graduation-cap"></i> Nom *</label>
                <input type="text" id="formation-name" required placeholder="Ex: Master 2 Télécommunications">
            </div>
            <div class="form-group">
                <label><i class="fas fa-layer-group"></i> Niveau</label>
                <input type="text" id="formation-level" placeholder="Ex: Master 2, Licence 3">
            </div>
            <div class="form-group">
                <label><i class="fas fa-building"></i> Département</label>
                <input type="text" id="formation-department" placeholder="Ex: Génie Électrique">
            </div>
            <div class="form-group">
                <label><i class="fas fa-align-left"></i> Description</label>
                <textarea id="formation-description" rows="3"></textarea>
            </div>
            <div class="d-flex gap-2 mt-2">
                <button type="submit" class="btn btn-primary">
                    <i class="fas fa-check"></i> Créer
                </button>
                <button type="button" class="btn btn-secondary" onclick="closeModal()">
                    <i class="fas fa-times"></i> Annuler
                </button>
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
                loadMaquette();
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

async function showEditFormationModal(formationId) {
    showLoader(true);
    try {
        const response = await authenticatedFetch(`/api/formations`);
        const formations = await response.json();
        const formation = formations.find(f => f.id === formationId);
        
        if (!formation) {
            showAlert('Formation non trouvée', 'error');
            return;
        }
        
        const modalContent = `
            <h2><i class="fas fa-edit"></i> Modifier la Formation</h2>
            <form id="edit-formation-form">
                <div class="form-group">
                    <label><i class="fas fa-code"></i> Code *</label>
                    <input type="text" id="edit-formation-code" required value="${formation.code}">
                </div>
                <div class="form-group">
                    <label><i class="fas fa-graduation-cap"></i> Nom *</label>
                    <input type="text" id="edit-formation-name" required value="${formation.name}">
                </div>
                <div class="form-group">
                    <label><i class="fas fa-layer-group"></i> Niveau</label>
                    <input type="text" id="edit-formation-level" value="${formation.level || ''}">
                </div>
                <div class="form-group">
                    <label><i class="fas fa-building"></i> Département</label>
                    <input type="text" id="edit-formation-department" value="${formation.department || ''}">
                </div>
                <div class="form-group">
                    <label><i class="fas fa-align-left"></i> Description</label>
                    <textarea id="edit-formation-description" rows="3">${formation.description || ''}</textarea>
                </div>
                <div class="form-group">
                    <label>
                        <input type="checkbox" id="edit-formation-active" ${formation.is_active ? 'checked' : ''}>
                        Formation active
                    </label>
                </div>
                <div class="d-flex gap-2 mt-2">
                    <button type="submit" class="btn btn-primary">
                        <i class="fas fa-check"></i> Modifier
                    </button>
                    <button type="button" class="btn btn-secondary" onclick="closeModal()">
                        <i class="fas fa-times"></i> Annuler
                    </button>
                </div>
            </form>
        `;
        showModal(modalContent);
        showLoader(false);
        
        document.getElementById('edit-formation-form').addEventListener('submit', async (e) => {
            e.preventDefault();
            showLoader(true);
            try {
                const response = await authenticatedFetch(`/api/admin/formations/${formationId}`, {
                    method: 'PUT',
                    body: JSON.stringify({
                        code: document.getElementById('edit-formation-code').value,
                        name: document.getElementById('edit-formation-name').value,
                        level: document.getElementById('edit-formation-level').value,
                        department: document.getElementById('edit-formation-department').value,
                        description: document.getElementById('edit-formation-description').value,
                        is_active: document.getElementById('edit-formation-active').checked
                    })
                });
                const data = await response.json();
                if (data.success) {
                    showAlert('Formation modifiée!', 'success');
                    closeModal();
                    loadMaquette();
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
        showLoader(false);
    }
}

async function deleteFormation(formationId) {
    if (!confirm('Supprimer cette formation et tous ses semestres/UEs/ECs?')) return;
    showLoader(true);
    try {
        const response = await authenticatedFetch(`/api/admin/formations/${formationId}`, {
            method: 'DELETE'
        });
        const data = await response.json();
        if (data.success) {
            showAlert('Formation supprimée!', 'success');
            loadMaquette();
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
// MODALS POUR SEMESTRES
// ============================================================================

function showCreateSemesterModal(formationId) {
    const modalContent = `
        <h2><i class="fas fa-plus"></i> Créer un Semestre</h2>
        <form id="create-semester-form">
            <div class="form-group">
                <label><i class="fas fa-sort-numeric-up"></i> Numéro *</label>
                <input type="number" id="semester-number" required min="1" max="12" placeholder="Ex: 1">
            </div>
            <div class="form-group">
                <label><i class="fas fa-heading"></i> Nom</label>
                <input type="text" id="semester-name" placeholder="Ex: Semestre 1">
            </div>
            <div class="form-group">
                <label><i class="fas fa-star"></i> Crédits totaux</label>
                <input type="number" id="semester-credits" value="30" min="1">
            </div>
            <div class="d-flex gap-2 mt-2">
                <button type="submit" class="btn btn-primary">
                    <i class="fas fa-check"></i> Créer
                </button>
                <button type="button" class="btn btn-secondary" onclick="closeModal()">
                    <i class="fas fa-times"></i> Annuler
                </button>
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
                loadMaquette();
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

async function showEditSemesterModal(semesterId) {
    showLoader(true);
    try {
        // Récupérer les infos du semestre
        const response = await authenticatedFetch('/api/formations');
        const formations = await response.json();
        let semester = null;
        
        for (const formation of formations) {
            const semResponse = await authenticatedFetch(`/api/formations/${formation.id}/semesters`);
            const semesters = await semResponse.json();
            semester = semesters.find(s => s.id === semesterId);
            if (semester) break;
        }
        
        if (!semester) {
            showAlert('Semestre non trouvé', 'error');
            return;
        }
        
        const modalContent = `
            <h2><i class="fas fa-edit"></i> Modifier le Semestre</h2>
            <form id="edit-semester-form">
                <div class="form-group">
                    <label><i class="fas fa-sort-numeric-up"></i> Numéro *</label>
                    <input type="number" id="edit-semester-number" required value="${semester.number}">
                </div>
                <div class="form-group">
                    <label><i class="fas fa-heading"></i> Nom</label>
                    <input type="text" id="edit-semester-name" value="${semester.name || ''}">
                </div>
                <div class="form-group">
                    <label><i class="fas fa-star"></i> Crédits totaux</label>
                    <input type="number" id="edit-semester-credits" value="${semester.total_credits}">
                </div>
                <div class="form-group">
                    <label>
                        <input type="checkbox" id="edit-semester-active" ${semester.is_active ? 'checked' : ''}>
                        Semestre actif
                    </label>
                </div>
                <div class="d-flex gap-2 mt-2">
                    <button type="submit" class="btn btn-primary">
                        <i class="fas fa-check"></i> Modifier
                    </button>
                    <button type="button" class="btn btn-secondary" onclick="closeModal()">
                        <i class="fas fa-times"></i> Annuler
                    </button>
                </div>
            </form>
        `;
        showModal(modalContent);
        showLoader(false);
        
        document.getElementById('edit-semester-form').addEventListener('submit', async (e) => {
            e.preventDefault();
            showLoader(true);
            try {
                const response = await authenticatedFetch(`/api/admin/semesters/${semesterId}`, {
                    method: 'PUT',
                    body: JSON.stringify({
                        number: parseInt(document.getElementById('edit-semester-number').value),
                        name: document.getElementById('edit-semester-name').value,
                        total_credits: parseInt(document.getElementById('edit-semester-credits').value),
                        is_active: document.getElementById('edit-semester-active').checked
                    })
                });
                const data = await response.json();
                if (data.success) {
                    showAlert('Semestre modifié!', 'success');
                    closeModal();
                    loadMaquette();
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
        showLoader(false);
    }
}

async function deleteSemester(semesterId) {
    if (!confirm('Supprimer ce semestre et toutes ses UEs/ECs?')) return;
    showLoader(true);
    try {
        const response = await authenticatedFetch(`/api/admin/semesters/${semesterId}`, {
            method: 'DELETE'
        });
        const data = await response.json();
        if (data.success) {
            showAlert('Semestre supprimé!', 'success');
            loadMaquette();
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
// MODALS POUR UEs
// ============================================================================

function showCreateUEModal(semesterId) {
    const modalContent = `
        <h2><i class="fas fa-plus"></i> Créer une UE</h2>
        <form id="create-ue-form">
            <div class="form-group">
                <label><i class="fas fa-code"></i> Code *</label>
                <input type="text" id="ue-code" required placeholder="Ex: UE11">
            </div>
            <div class="form-group">
                <label><i class="fas fa-book-open"></i> Nom *</label>
                <input type="text" id="ue-name" required placeholder="Ex: Systèmes de Communication">
            </div>
            <div class="form-group">
                <label><i class="fas fa-award"></i> Crédits</label>
                <input type="number" id="ue-credits" value="6" min="1">
            </div>
            <div class="d-flex gap-2 mt-2">
                <button type="submit" class="btn btn-primary">
                    <i class="fas fa-check"></i> Créer
                </button>
                <button type="button" class="btn btn-secondary" onclick="closeModal()">
                    <i class="fas fa-times"></i> Annuler
                </button>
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
                loadMaquette();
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

async function showEditUEModal(ueId) {
    showLoader(true);
    try {
        // Récupérer l'UE
        const response = await authenticatedFetch('/api/formations');
        const formations = await response.json();
        let ue = null;
        
        for (const formation of formations) {
            const semResponse = await authenticatedFetch(`/api/formations/${formation.id}/semesters`);
            const semesters = await semResponse.json();
            for (const semester of semesters) {
                const ueResponse = await authenticatedFetch(`/api/semesters/${semester.id}/ues`);
                const ues = await ueResponse.json();
                ue = ues.find(u => u.id === ueId);
                if (ue) break;
            }
            if (ue) break;
        }
        
        if (!ue) {
            showAlert('UE non trouvée', 'error');
            return;
        }
        
        const modalContent = `
            <h2><i class="fas fa-edit"></i> Modifier l'UE</h2>
            <form id="edit-ue-form">
                <div class="form-group">
                    <label><i class="fas fa-code"></i> Code *</label>
                    <input type="text" id="edit-ue-code" required value="${ue.code}">
                </div>
                <div class="form-group">
                    <label><i class="fas fa-book-open"></i> Nom *</label>
                    <input type="text" id="edit-ue-name" required value="${ue.name}">
                </div>
                <div class="form-group">
                    <label><i class="fas fa-award"></i> Crédits</label>
                    <input type="number" id="edit-ue-credits" value="${ue.credits}">
                </div>
                <div class="form-group">
                    <label>
                        <input type="checkbox" id="edit-ue-active" ${ue.is_active ? 'checked' : ''}>
                        UE active
                    </label>
                </div>
                <div class="d-flex gap-2 mt-2">
                    <button type="submit" class="btn btn-primary">
                        <i class="fas fa-check"></i> Modifier
                    </button>
                    <button type="button" class="btn btn-secondary" onclick="closeModal()">
                        <i class="fas fa-times"></i> Annuler
                    </button>
                </div>
            </form>
        `;
        showModal(modalContent);
        showLoader(false);
        
        document.getElementById('edit-ue-form').addEventListener('submit', async (e) => {
            e.preventDefault();
            showLoader(true);
            try {
                const response = await authenticatedFetch(`/api/admin/ues/${ueId}`, {
                    method: 'PUT',
                    body: JSON.stringify({
                        code: document.getElementById('edit-ue-code').value,
                        name: document.getElementById('edit-ue-name').value,
                        credits: parseInt(document.getElementById('edit-ue-credits').value),
                        is_active: document.getElementById('edit-ue-active').checked
                    })
                });
                const data = await response.json();
                if (data.success) {
                    showAlert('UE modifiée!', 'success');
                    closeModal();
                    loadMaquette();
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
        showLoader(false);
    }
}

async function deleteUE(ueId) {
    if (!confirm('Supprimer cette UE et tous ses ECs?')) return;
    showLoader(true);
    try {
        const response = await authenticatedFetch(`/api/admin/ues/${ueId}`, {
            method: 'DELETE'
        });
        const data = await response.json();
        if (data.success) {
            showAlert('UE supprimée!', 'success');
            loadMaquette();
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
// MODALS POUR ECs
// ============================================================================

function showCreateECModal(ueId) {
    const modalContent = `
        <h2><i class="fas fa-plus"></i> Créer un EC</h2>
        <form id="create-ec-form">
            <div class="form-group">
                <label><i class="fas fa-code"></i> Code *</label>
                <input type="text" id="ec-code" required placeholder="Ex: EC111">
            </div>
            <div class="form-group">
                <label><i class="fas fa-book"></i> Nom *</label>
                <input type="text" id="ec-name" required placeholder="Ex: Théorie de l'Information">
            </div>
            <div class="form-row">
                <div class="form-group">
                    <label><i class="fas fa-chalkboard-teacher"></i> CM (h)</label>
                    <input type="number" id="ec-cm" value="0" min="0">
                </div>
                <div class="form-group">
                    <label><i class="fas fa-users"></i> TD (h)</label>
                    <input type="number" id="ec-td" value="0" min="0">
                </div>
                <div class="form-group">
                    <label><i class="fas fa-flask"></i> TP (h)</label>
                    <input type="number" id="ec-tp" value="0" min="0">
                </div>
            </div>
            <div class="form-row">
                <div class="form-group">
                    <label><i class="fas fa-home"></i> TPE (h)</label>
                    <input type="number" id="ec-tpe" value="0" min="0">
                </div>
                <div class="form-group">
                    <label><i class="fas fa-clock"></i> VHT (h)</label>
                    <input type="number" id="ec-vht" value="0" min="0">
                </div>
                <div class="form-group">
                    <label><i class="fas fa-balance-scale"></i> Coefficient</label>
                    <input type="number" id="ec-coefficient" value="1" min="1">
                </div>
            </div>
            <div class="d-flex gap-2 mt-2">
                <button type="submit" class="btn btn-primary">
                    <i class="fas fa-check"></i> Créer
                </button>
                <button type="button" class="btn btn-secondary" onclick="closeModal()">
                    <i class="fas fa-times"></i> Annuler
                </button>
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
                loadMaquette();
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

async function showEditECModal(ecId) {
    showLoader(true);
    try {
        // Récupérer l'EC
        const response = await authenticatedFetch('/api/ecs');
        const ecs = await response.json();
        const ec = ecs.find(e => e.id === ecId);
        
        if (!ec) {
            showAlert('EC non trouvé', 'error');
            return;
        }
        
        const modalContent = `
            <h2><i class="fas fa-edit"></i> Modifier l'EC</h2>
            <form id="edit-ec-form">
                <div class="form-group">
                    <label><i class="fas fa-code"></i> Code *</label>
                    <input type="text" id="edit-ec-code" required value="${ec.code}">
                </div>
                <div class="form-group">
                    <label><i class="fas fa-book"></i> Nom *</label>
                    <input type="text" id="edit-ec-name" required value="${ec.name}">
                </div>
                <div class="form-row">
                    <div class="form-group">
                        <label><i class="fas fa-chalkboard-teacher"></i> CM (h)</label>
                        <input type="number" id="edit-ec-cm" value="${ec.cm}" min="0">
                    </div>
                    <div class="form-group">
                        <label><i class="fas fa-users"></i> TD (h)</label>
                        <input type="number" id="edit-ec-td" value="${ec.td}" min="0">
                    </div>
                    <div class="form-group">
                        <label><i class="fas fa-flask"></i> TP (h)</label>
                        <input type="number" id="edit-ec-tp" value="${ec.tp}" min="0">
                    </div>
                </div>
                <div class="form-row">
                    <div class="form-group">
                        <label><i class="fas fa-home"></i> TPE (h)</label>
                        <input type="number" id="edit-ec-tpe" value="${ec.tpe}" min="0">
                    </div>
                    <div class="form-group">
                        <label><i class="fas fa-clock"></i> VHT (h)</label>
                        <input type="number" id="edit-ec-vht" value="${ec.vht}" min="0">
                    </div>
                    <div class="form-group">
                        <label><i class="fas fa-balance-scale"></i> Coefficient</label>
                        <input type="number" id="edit-ec-coefficient" value="${ec.coefficient}" min="1">
                    </div>
                </div>
                <div class="form-group">
                    <label>
                        <input type="checkbox" id="edit-ec-active" ${ec.is_active ? 'checked' : ''}>
                        EC actif
                    </label>
                </div>
                <div class="d-flex gap-2 mt-2">
                    <button type="submit" class="btn btn-primary">
                        <i class="fas fa-check"></i> Modifier
                    </button>
                    <button type="button" class="btn btn-secondary" onclick="closeModal()">
                        <i class="fas fa-times"></i> Annuler
                    </button>
                </div>
            </form>
        `;
        showModal(modalContent, '700px');
        showLoader(false);
        
        document.getElementById('edit-ec-form').addEventListener('submit', async (e) => {
            e.preventDefault();
            showLoader(true);
            try {
                const response = await authenticatedFetch(`/api/admin/ecs/${ecId}`, {
                    method: 'PUT',
                    body: JSON.stringify({
                        code: document.getElementById('edit-ec-code').value,
                        name: document.getElementById('edit-ec-name').value,
                        cm: parseInt(document.getElementById('edit-ec-cm').value),
                        td: parseInt(document.getElementById('edit-ec-td').value),
                        tp: parseInt(document.getElementById('edit-ec-tp').value),
                        tpe: parseInt(document.getElementById('edit-ec-tpe').value),
                        vht: parseInt(document.getElementById('edit-ec-vht').value),
                        coefficient: parseInt(document.getElementById('edit-ec-coefficient').value),
                        is_active: document.getElementById('edit-ec-active').checked
                    })
                });
                const data = await response.json();
                if (data.success) {
                    showAlert('EC modifié!', 'success');
                    closeModal();
                    loadMaquette();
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
        showLoader(false);
    }
}

async function deleteEC(ecId) {
    if (!confirm('Supprimer cet EC?')) return;
    showLoader(true);
    try {
        const response = await authenticatedFetch(`/api/admin/ecs/${ecId}`, {
            method: 'DELETE'
        });
        const data = await response.json();
        if (data.success) {
            showAlert('EC supprimé!', 'success');
            loadMaquette();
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
// EXPORT PDF
// ============================================================================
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

// ============================================================================
// IMPORT CSV - UTILISATEURS
// ============================================================================

function showImportUsersModal() {
    const modalContent = `
        <h2>📥 Import Bulk Utilisateurs</h2>
        <p>Importez plusieurs utilisateurs à la fois via un fichier CSV</p>
        
        <div class="alert alert-info">
            <strong>📋 Instructions :</strong>
            <ol style="margin: 10px 0 0 20px;">
                <li>Téléchargez le template CSV</li>
                <li>Remplissez-le avec les données (full_name, email, password, role)</li>
                <li>Rôles possibles : <code>student</code>, <code>professor</code>, <code>admin</code></li>
                <li>Uploadez le fichier</li>
            </ol>
        </div>
        
        <div style="display: flex; gap: 12px; margin: 20px 0;">
            <button class="btn btn-info" onclick="downloadUsersTemplate()">
                <i class="fa fa-download"></i> Télécharger Template CSV
            </button>
        </div>
        
        <form id="import-users-form">
            <div class="form-group">
                <label>Fichier CSV *</label>
                <input type="file" id="users-csv-file" accept=".csv" required>
            </div>
            <div class="d-flex gap-2 mt-2">
                <button type="submit" class="btn btn-success">
                    <i class="fa fa-upload"></i> Importer
                </button>
                <button type="button" class="btn btn-secondary" onclick="closeModal()">Annuler</button>
            </div>
        </form>
        
        <div id="import-results" style="display: none; margin-top: 20px;"></div>
    `;
    
    showModal(modalContent, '700px');
    
    document.getElementById('import-users-form').addEventListener('submit', handleImportUsers);
}

async function downloadUsersTemplate() {
    showLoader(true);
    try {
        const response = await authenticatedFetch('/api/admin/users/csv-template');
        
        if (response.ok) {
            const blob = await response.blob();
            const url = window.URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            a.download = `template_utilisateurs_${new Date().toISOString().split('T')[0]}.csv`;
            document.body.appendChild(a);
            a.click();
            window.URL.revokeObjectURL(url);
            document.body.removeChild(a);
            showAlert('Template téléchargé!', 'success');
        } else {
            showAlert('Erreur lors du téléchargement', 'error');
        }
    } catch (error) {
        showAlert('Erreur: ' + error.message, 'error');
    } finally {
        showLoader(false);
    }
}

async function handleImportUsers(e) {
    e.preventDefault();
    showLoader(true);
    
    const fileInput = document.getElementById('users-csv-file');
    const file = fileInput.files[0];
    
    if (!file) {
        showAlert('Veuillez sélectionner un fichier', 'error');
        showLoader(false);
        return;
    }
    
    const formData = new FormData();
    formData.append('file', file);
    
    try {
        const response = await fetch('/api/admin/users/import-csv', {
            method: 'POST',
            headers: { 'Authorization': `Bearer ${authToken}` },
            body: formData
        });
        
        const data = await response.json();
        
        if (data.success) {
             let resultsHTML = `
                 <div class="alert alert-success">
                     <strong>✅ ${data.created} utilisateur(s) créé(s)</strong>
                     ${data.emails_sent > 0 ? `<br>📧 ${data.emails_sent} email(s) de notification envoyé(s)` : ''}
                     ${data.emails_sent < data.created ? '<br>⚠️ Certains emails n\'ont pas pu être envoyés (timeout SMTP)' : ''}
                 </div>
         `;
            
            if (data.users && data.users.length > 0) {
                resultsHTML += '<h4>Utilisateurs créés :</h4><ul>';
                data.users.forEach(u => {
                    resultsHTML += `<li><strong>${u.full_name}</strong> (${u.email}) - ${u.role}</li>`;
                });
                resultsHTML += '</ul>';
            }
            
            if (data.errors > 0) {
                resultsHTML += `
                    <div class="alert alert-warning mt-2">
                        <strong>⚠️ ${data.errors} erreur(s)</strong>
                        <ul style="margin: 10px 0 0 20px;">
                            ${data.error_details.map(err => `<li>${err}</li>`).join('')}
                        </ul>
                    </div>
                `;
            }
            
            document.getElementById('import-results').innerHTML = resultsHTML;
            document.getElementById('import-results').style.display = 'block';
            
            showAlert(`Import terminé: ${data.created} créé(s), ${data.errors} erreur(s)`, 'success');
            
            // Recharger la liste après 2 secondes
            setTimeout(() => {
                closeModal();
                loadUsers();
            }, 2000);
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
// IMPORT CSV - MAQUETTE
// ============================================================================

function showImportMaquetteModal() {
    const modalContent = `
        <h2>📥 Import Bulk Maquette</h2>
        <p>Importez formations, semestres, UEs et ECs via CSV</p>
        
        <div class="alert alert-info">
            <strong>📋 Instructions :</strong>
            <ol style="margin: 10px 0 0 20px;">
                <li>Téléchargez le template CSV</li>
                <li>Remplissez ligne par ligne : d'abord formations, puis semestres, puis UEs, puis ECs</li>
                <li>Respectez l'ordre hiérarchique</li>
                <li>Uploadez le fichier</li>
            </ol>
        </div>
        
        <div style="display: flex; gap: 12px; margin: 20px 0;">
            <button class="btn btn-info" onclick="downloadMaquetteTemplate()">
                <i class="fa fa-download"></i> Télécharger Template CSV
            </button>
        </div>
        
        <form id="import-maquette-form">
            <div class="form-group">
                <label>Fichier CSV *</label>
                <input type="file" id="maquette-csv-file" accept=".csv" required>
            </div>
            <div class="d-flex gap-2 mt-2">
                <button type="submit" class="btn btn-success">
                    <i class="fa fa-upload"></i> Importer
                </button>
                <button type="button" class="btn btn-secondary" onclick="closeModal()">Annuler</button>
            </div>
        </form>
        
        <div id="maquette-import-results" style="display: none; margin-top: 20px;"></div>
    `;
    
    showModal(modalContent, '700px');
    
    document.getElementById('import-maquette-form').addEventListener('submit', handleImportMaquette);
}

async function downloadMaquetteTemplate() {
    showLoader(true);
    try {
        const response = await authenticatedFetch('/api/admin/maquette/csv-template');
        
        if (response.ok) {
            const blob = await response.blob();
            const url = window.URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            a.download = `template_maquette_${new Date().toISOString().split('T')[0]}.csv`;
            document.body.appendChild(a);
            a.click();
            window.URL.revokeObjectURL(url);
            document.body.removeChild(a);
            showAlert('Template téléchargé!', 'success');
        } else {
            showAlert('Erreur lors du téléchargement', 'error');
        }
    } catch (error) {
        showAlert('Erreur: ' + error.message, 'error');
    } finally {
        showLoader(false);
    }
}

async function handleImportMaquette(e) {
    e.preventDefault();
    showLoader(true);
    
    const fileInput = document.getElementById('maquette-csv-file');
    const file = fileInput.files[0];
    
    if (!file) {
        showAlert('Veuillez sélectionner un fichier', 'error');
        showLoader(false);
        return;
    }
    
    const formData = new FormData();
    formData.append('file', file);
    
    try {
        const response = await fetch('/api/admin/maquette/import-csv', {
            method: 'POST',
            headers: { 'Authorization': `Bearer ${authToken}` },
            body: formData
        });
        
        const data = await response.json();
        
        if (data.success) {
            let resultsHTML = `
                <div class="alert alert-success">
                    <strong>✅ Import réussi !</strong><br>
                    • Formations: ${data.created.formations || 0}<br>
                    • Semestres: ${data.created.semesters || 0}<br>
                    • UEs: ${data.created.ues || 0}<br>
                    • ECs: ${data.created.ecs || 0}
                </div>
            `;
            
            if (data.errors && data.errors.length > 0) {
                resultsHTML += `
                    <div class="alert alert-warning mt-2">
                        <strong>⚠️ ${data.errors.length} erreur(s)</strong>
                        <ul style="margin: 10px 0 0 20px;">
                            ${data.errors.map(err => `<li>${err}</li>`).join('')}
                        </ul>
                    </div>
                `;
            }
            
            document.getElementById('maquette-import-results').innerHTML = resultsHTML;
            document.getElementById('maquette-import-results').style.display = 'block';
            
            showAlert('Import terminé avec succès!', 'success');
            
            // Recharger la maquette après 2 secondes
            setTimeout(() => {
                closeModal();
                loadMaquette();
            }, 2000);
        } else {
            showAlert('Erreur: ' + data.error, 'error');
        }
    } catch (error) {
        showAlert('Erreur: ' + error.message, 'error');
    } finally {
        showLoader(false);
    }
}