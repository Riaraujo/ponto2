// Estado da aplicação
let currentUser = null;
let currentSection = 'ponto';

// Elementos DOM
const loginScreen = document.getElementById('loginScreen');
const mainScreen = document.getElementById('mainScreen');
const loginForm = document.getElementById('loginForm');
const logoutBtn = document.getElementById('logoutBtn');
const userName = document.getElementById('userName');
const currentDateEl = document.getElementById('currentDate');
const loadingOverlay = document.getElementById('loadingOverlay');
const toastContainer = document.getElementById('toastContainer');

// Inicialização
document.addEventListener('DOMContentLoaded', function() {
    initializeApp();
    setupEventListeners();
    updateCurrentDate();
});

function initializeApp() {
    // Verificar se há sessão ativa
    checkSession();
}

function setupEventListeners() {
    // Login
    loginForm.addEventListener('submit', handleLogin);
    
    // Logout
    logoutBtn.addEventListener('click', handleLogout);
    
    // Navigation
    document.querySelectorAll('.nav-btn').forEach(btn => {
        btn.addEventListener('click', (e) => {
            const section = e.target.closest('.nav-btn').dataset.section;
            switchSection(section);
        });
    });
    
    // Ponto buttons
    document.querySelectorAll('.ponto-btn').forEach(btn => {
        btn.addEventListener('click', handlePontoRegistro);
    });
    
    // Filtros
    document.getElementById('filtrarBtn').addEventListener('click', loadHistorico);
    
    // Export
    document.getElementById('exportarBtn').addEventListener('click', showExportModal);
    document.getElementById('closeExportModal').addEventListener('click', hideExportModal);
    document.getElementById('exportExcelBtn').addEventListener('click', () => exportData('excel'));
    document.getElementById('exportPdfBtn').addEventListener('click', () => exportData('pdf'));
    
    // Modal close on background click
    document.getElementById('exportModal').addEventListener('click', (e) => {
        if (e.target.id === 'exportModal') {
            hideExportModal();
        }
    });
}

// Autenticação
async function handleLogin(e) {
    e.preventDefault();
    
    const matricula = document.getElementById('matricula').value;
    const senha = document.getElementById('senha').value;
    
    if (!matricula || !senha) {
        showToast('Por favor, preencha todos os campos', 'error');
        return;
    }
    
    showLoading(true);
    
    try {
        const response = await fetch('/api/auth/login', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ matricula, senha })
        });
        
        const data = await response.json();
        
        if (response.ok) {
            currentUser = data.user;
            showMainScreen();
            showToast('Login realizado com sucesso!', 'success');
            loadPontoHoje();
        } else {
            showToast(data.error || 'Erro no login', 'error');
        }
    } catch (error) {
        showToast('Erro de conexão', 'error');
        console.error('Login error:', error);
    } finally {
        showLoading(false);
    }
}

async function handleLogout() {
    showLoading(true);
    
    try {
        await fetch('/api/auth/logout', {
            method: 'POST'
        });
        
        currentUser = null;
        showLoginScreen();
        showToast('Logout realizado com sucesso!', 'success');
    } catch (error) {
        showToast('Erro no logout', 'error');
        console.error('Logout error:', error);
    } finally {
        showLoading(false);
    }
}

async function checkSession() {
    try {
        const response = await fetch('/api/auth/me');
        
        if (response.ok) {
            const data = await response.json();
            currentUser = data.user;
            showMainScreen();
            loadPontoHoje();
        } else {
            showLoginScreen();
        }
    } catch (error) {
        showLoginScreen();
        console.error('Session check error:', error);
    }
}

// Navegação
function showLoginScreen() {
    loginScreen.classList.add('active');
    mainScreen.classList.remove('active');
    document.getElementById('loginForm').reset();
}

function showMainScreen() {
    loginScreen.classList.remove('active');
    mainScreen.classList.add('active');
    
    if (currentUser) {
        userName.textContent = currentUser.nome;
        
        // Mostrar/ocultar elementos admin
        const isAdmin = ['rh', 'supervisor', 'gerente'].includes(currentUser.tipo_usuario);
        document.querySelectorAll('.admin-only').forEach(el => {
            el.style.display = isAdmin ? 'block' : 'none';
        });
        
        if (isAdmin) {
            loadUsuarios();
        }
    }
}

function switchSection(section) {
    currentSection = section;
    
    // Update navigation
    document.querySelectorAll('.nav-btn').forEach(btn => {
        btn.classList.remove('active');
    });
    document.querySelector(`[data-section="${section}"]`).classList.add('active');
    
    // Update content
    document.querySelectorAll('.content-section').forEach(section => {
        section.classList.remove('active');
    });
    document.getElementById(`${section}Section`).classList.add('active');
    
    // Load section data
    if (section === 'historico') {
        loadHistorico();
    } else if (section === 'usuarios') {
        loadUsuarios();
    }
}

// Ponto
async function handlePontoRegistro(e) {
    const tipo = e.target.closest('.ponto-btn').dataset.tipo;
    
    showLoading(true);
    
    try {
        const response = await fetch('/api/ponto/registrar', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ tipo })
        });
        
        const data = await response.json();
        
        if (response.ok) {
            showToast(data.message, 'success');
            loadPontoHoje();
        } else {
            showToast(data.error || 'Erro ao registrar ponto', 'error');
        }
    } catch (error) {
        showToast('Erro de conexão', 'error');
        console.error('Ponto registro error:', error);
    } finally {
        showLoading(false);
    }
}

async function loadPontoHoje() {
    try {
        const response = await fetch('/api/ponto/hoje');
        const data = await response.json();
        
        if (response.ok) {
            updatePontoStatus(data.registro);
        }
    } catch (error) {
        console.error('Load ponto hoje error:', error);
    }
}

function updatePontoStatus(registro) {
    const elements = {
        entrada: document.getElementById('entradaTime'),
        saida_almoco: document.getElementById('saidaAlmocoTime'),
        volta_almoco: document.getElementById('voltaAlmocoTime'),
        saida: document.getElementById('saidaTime')
    };
    
    const buttons = {
        entrada: document.getElementById('entradaBtn'),
        saida_almoco: document.getElementById('saidaAlmocoBtn'),
        volta_almoco: document.getElementById('voltaAlmocoBtn'),
        saida: document.getElementById('saidaBtn')
    };
    
    // Reset
    Object.values(elements).forEach(el => el.textContent = '--:--');
    Object.values(buttons).forEach(btn => btn.disabled = false);
    
    if (registro) {
        // Update times
        if (registro.entrada) {
            elements.entrada.textContent = registro.entrada;
            buttons.entrada.disabled = true;
        } else {
            buttons.saida_almoco.disabled = true;
            buttons.volta_almoco.disabled = true;
            buttons.saida.disabled = true;
        }
        
        if (registro.saida_almoco) {
            elements.saida_almoco.textContent = registro.saida_almoco;
            buttons.saida_almoco.disabled = true;
        } else {
            buttons.volta_almoco.disabled = true;
        }
        
        if (registro.volta_almoco) {
            elements.volta_almoco.textContent = registro.volta_almoco;
            buttons.volta_almoco.disabled = true;
        }
        
        if (registro.saida) {
            elements.saida.textContent = registro.saida;
            buttons.saida.disabled = true;
        }
    } else {
        // No registro today
        buttons.saida_almoco.disabled = true;
        buttons.volta_almoco.disabled = true;
        buttons.saida.disabled = true;
    }
}

// Histórico
async function loadHistorico() {
    showLoading(true);
    
    try {
        const params = new URLSearchParams();
        
        const matricula = document.getElementById('filtroMatricula')?.value;
        const dataInicio = document.getElementById('dataInicio').value;
        const dataFim = document.getElementById('dataFim').value;
        
        if (matricula) params.append('matricula', matricula);
        if (dataInicio) params.append('data_inicio', dataInicio);
        if (dataFim) params.append('data_fim', dataFim);
        
        const response = await fetch(`/api/ponto/historico?${params}`);
        const data = await response.json();
        
        if (response.ok) {
            updateHistoricoTable(data.registros);
        } else {
            showToast(data.error || 'Erro ao carregar histórico', 'error');
        }
    } catch (error) {
        showToast('Erro de conexão', 'error');
        console.error('Load historico error:', error);
    } finally {
        showLoading(false);
    }
}

function updateHistoricoTable(registros) {
    const tbody = document.getElementById('historicoTableBody');
    tbody.innerHTML = '';
    
    registros.forEach(registro => {
        const row = document.createElement('tr');
        
        const totalHoras = calculateTotalHours(registro);
        
        row.innerHTML = `
            <td>${formatDate(registro.data)}</td>
            <td>${registro.entrada || '--:--'}</td>
            <td>${registro.saida_almoco || '--:--'}</td>
            <td>${registro.volta_almoco || '--:--'}</td>
            <td>${registro.saida || '--:--'}</td>
            <td>${totalHoras}</td>
        `;
        
        tbody.appendChild(row);
    });
}

function calculateTotalHours(registro) {
    if (!registro.entrada || !registro.saida) {
        return '--:--';
    }
    
    const entrada = parseTime(registro.entrada);
    const saida = parseTime(registro.saida);
    const saidaAlmoco = registro.saida_almoco ? parseTime(registro.saida_almoco) : null;
    const voltaAlmoco = registro.volta_almoco ? parseTime(registro.volta_almoco) : null;
    
    let totalMinutes = saida - entrada;
    
    // Subtract lunch break
    if (saidaAlmoco && voltaAlmoco) {
        totalMinutes -= (voltaAlmoco - saidaAlmoco);
    }
    
    const hours = Math.floor(totalMinutes / 60);
    const minutes = totalMinutes % 60;
    
    return `${hours.toString().padStart(2, '0')}:${minutes.toString().padStart(2, '0')}`;
}

function parseTime(timeStr) {
    const [hours, minutes] = timeStr.split(':').map(Number);
    return hours * 60 + minutes;
}

// Usuários
async function loadUsuarios() {
    if (!['rh', 'supervisor', 'gerente'].includes(currentUser?.tipo_usuario)) {
        return;
    }
    
    showLoading(true);
    
    try {
        const response = await fetch('/api/ponto/usuarios');
        const data = await response.json();
        
        if (response.ok) {
            updateUsuariosGrid(data.usuarios);
            updateFiltroMatricula(data.usuarios);
        } else {
            showToast(data.error || 'Erro ao carregar usuários', 'error');
        }
    } catch (error) {
        showToast('Erro de conexão', 'error');
        console.error('Load usuarios error:', error);
    } finally {
        showLoading(false);
    }
}

function updateUsuariosGrid(usuarios) {
    const grid = document.getElementById('usuariosGrid');
    grid.innerHTML = '';
    
    usuarios.forEach(usuario => {
        const card = document.createElement('div');
        card.className = 'usuario-card';
        
        card.innerHTML = `
            <h3>${usuario.nome}</h3>
            <p><strong>Matrícula:</strong> ${usuario.matricula}</p>
            <p><strong>Email:</strong> ${usuario.email}</p>
            <p><strong>Tipo:</strong> ${usuario.tipo_usuario}</p>
            <p><strong>Status:</strong> ${usuario.ativo ? 'Ativo' : 'Inativo'}</p>
        `;
        
        grid.appendChild(card);
    });
}

function updateFiltroMatricula(usuarios) {
    const select = document.getElementById('filtroMatricula');
    if (!select) return;
    
    // Clear existing options except first
    select.innerHTML = '<option value="">Todos os usuários</option>';
    
    usuarios.forEach(usuario => {
        const option = document.createElement('option');
        option.value = usuario.matricula;
        option.textContent = `${usuario.matricula} - ${usuario.nome}`;
        select.appendChild(option);
    });
}

// Export
function showExportModal() {
    document.getElementById('exportModal').classList.add('active');
}

function hideExportModal() {
    document.getElementById('exportModal').classList.remove('active');
}

async function exportData(format) {
    showLoading(true);
    hideExportModal();
    
    try {
        const params = new URLSearchParams();
        
        const matricula = document.getElementById('filtroMatricula')?.value;
        const dataInicio = document.getElementById('dataInicio').value;
        const dataFim = document.getElementById('dataFim').value;
        
        if (matricula) params.append('matricula', matricula);
        if (dataInicio) params.append('data_inicio', dataInicio);
        if (dataFim) params.append('data_fim', dataFim);
        params.append('format', format);
        
        const response = await fetch(`/api/ponto/export?${params}`);
        
        if (response.ok) {
            const blob = await response.blob();
            const url = window.URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            a.download = `relatorio_ponto.${format === 'excel' ? 'xlsx' : 'pdf'}`;
            document.body.appendChild(a);
            a.click();
            document.body.removeChild(a);
            window.URL.revokeObjectURL(url);
            
            showToast('Relatório exportado com sucesso!', 'success');
        } else {
            const data = await response.json();
            showToast(data.error || 'Erro na exportação', 'error');
        }
    } catch (error) {
        showToast('Erro de conexão', 'error');
        console.error('Export error:', error);
    } finally {
        showLoading(false);
    }
}

// Utilities
function updateCurrentDate() {
    const now = new Date();
    const options = { 
        weekday: 'long', 
        year: 'numeric', 
        month: 'long', 
        day: 'numeric' 
    };
    currentDateEl.textContent = now.toLocaleDateString('pt-BR', options);
}

function formatDate(dateStr) {
    const date = new Date(dateStr);
    return date.toLocaleDateString('pt-BR');
}

function showLoading(show) {
    loadingOverlay.classList.toggle('active', show);
}

function showToast(message, type = 'info') {
    const toast = document.createElement('div');
    toast.className = `toast ${type}`;
    toast.textContent = message;
    
    toastContainer.appendChild(toast);
    
    setTimeout(() => {
        toast.remove();
    }, 5000);
}

// Update current time every second
setInterval(() => {
    updateCurrentDate();
}, 60000);

