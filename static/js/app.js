const API_URL = window.location.origin;
let cursos = [];
let token = localStorage.getItem('token');
let currentUser = null;

// Elementos DOM
const loginSection = document.getElementById('loginSection');
const appSection = document.getElementById('appSection');
const cursosList = document.getElementById('cursosList');
const alertContainer = document.getElementById('alertContainer');

// Verificar autenticación al cargar
document.addEventListener('DOMContentLoaded', () => {
    if (token) {
        verificarToken();
    } else {
        mostrarLogin();
    }
});

async function verificarToken() {
    try {
        const response = await fetch(`${API_URL}/api/me`, {
            headers: { 'Authorization': `Bearer ${token}` }
        });
        if (response.ok) {
            const data = await response.json();
            currentUser = data.user;
            mostrarApp();
            cargarCursos();
            cargarCategorias();
        } else {
            localStorage.removeItem('token');
            mostrarLogin();
        }
    } catch (error) {
        mostrarLogin();
    }
}

function mostrarLogin() {
    loginSection.classList.remove('hidden');
    appSection.classList.add('hidden');
}

function mostrarApp() {
    loginSection.classList.add('hidden');
    appSection.classList.remove('hidden');
    document.getElementById('userName').textContent = currentUser?.name || currentUser?.email || 'Usuario';
}

// Login
document.getElementById('loginForm')?.addEventListener('submit', async (e) => {
    e.preventDefault();
    const email = document.getElementById('loginEmail').value;
    const password = document.getElementById('loginPassword').value;
    
    try {
        const response = await fetch(`${API_URL}/api/login`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ email, password })
        });
        const data = await response.json();
        if (data.success) {
            token = data.token;
            localStorage.setItem('token', token);
            currentUser = data.user;
            mostrarApp();
            cargarCursos();
            cargarCategorias();
            mostrarAlerta('✅ Login exitoso', 'success');
        } else {
            mostrarAlerta('❌ ' + data.error, 'error');
        }
    } catch (error) {
        mostrarAlerta('❌ Error de conexión', 'error');
    }
});

// Registro
document.getElementById('registerForm')?.addEventListener('submit', async (e) => {
    e.preventDefault();
    const nombre = document.getElementById('regName').value;
    const email = document.getElementById('regEmail').value;
    const password = document.getElementById('regPassword').value;
    
    try {
        const response = await fetch(`${API_URL}/api/register`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ nombre, email, password })
        });
        const data = await response.json();
        if (data.success) {
            mostrarAlerta('✅ Registro exitoso. Ahora inicia sesión', 'success');
            document.getElementById('registerForm').reset();
            document.querySelector('[data-tab="login"]').click();
        } else {
            mostrarAlerta('❌ ' + data.error, 'error');
        }
    } catch (error) {
        mostrarAlerta('❌ Error de conexión', 'error');
    }
});

// Logout
function logout() {
    localStorage.removeItem('token');
    token = null;
    currentUser = null;
    mostrarLogin();
    mostrarAlerta('👋 Sesión cerrada', 'success');
}

// Tabs
function showTab(tab) {
    document.getElementById('loginTab').classList.toggle('hidden', tab !== 'login');
    document.getElementById('registerTab').classList.toggle('hidden', tab !== 'register');
}

// Cargar cursos
async function cargarCursos() {
    try {
        const response = await fetch(`${API_URL}/api/cursos`);
        const data = await response.json();
        if (data.success) {
            cursos = data.data;
            actualizarStats();
            renderizarCursos(cursos);
        }
    } catch (error) {
        mostrarAlerta('Error al cargar cursos', 'error');
    }
}

function renderizarCursos(cursosLista) {
    if (!cursosList) return;
    
    if (cursosLista.length === 0) {
        cursosList.innerHTML = '<tr><td colspan="6" style="text-align: center; padding: 40px;">📚 No hay cursos registrados</td></tr>';
        return;
    }
    
    cursosList.innerHTML = cursosLista.map(curso => `
        <tr>
            <td><strong>${escapeHtml(curso.nombre)}</strong></td>
            <td>${escapeHtml(curso.descripcion?.substring(0, 50) || '-')}${curso.descripcion?.length > 50 ? '...' : ''}</td>
            <td><span class="badge badge-primary">${escapeHtml(curso.categoria_nombre || '-')}</span></td>
            <td><span style="color: #10b981; font-weight: bold;">$${curso.precio}</span></td>
            <td>${new Date(curso.created_at).toLocaleDateString()}</td>
            <td>
                <button class="btn btn-warning btn-sm" onclick="editarCurso(${curso.id})">✏️</button>
                <button class="btn btn-danger btn-sm" onclick="eliminarCurso(${curso.id})">🗑️</button>
            </td>
        </tr>
    `).join('');
}

// Crear curso
document.getElementById('cursoForm')?.addEventListener('submit', async (e) => {
    e.preventDefault();
    const data = {
        nombre: document.getElementById('nombre').value,
        descripcion: document.getElementById('descripcion').value,
        categoria_id: parseInt(document.getElementById('categoria').value),
        precio: parseFloat(document.getElementById('precio').value)
    };
    
    try {
        const response = await fetch(`${API_URL}/api/cursos`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${token}`
            },
            body: JSON.stringify(data)
        });
        const result = await response.json();
        if (result.success) {
            mostrarAlerta('✅ Curso creado', 'success');
            document.getElementById('cursoForm').reset();
            cargarCursos();
        } else {
            mostrarAlerta('❌ ' + result.error, 'error');
        }
    } catch (error) {
        mostrarAlerta('❌ Error de conexión', 'error');
    }
});

// Eliminar curso
async function eliminarCurso(id) {
    if (!confirm('¿Eliminar este curso?')) return;
    try {
        const response = await fetch(`${API_URL}/api/cursos/${id}`, {
            method: 'DELETE',
            headers: { 'Authorization': `Bearer ${token}` }
        });
        if (response.ok) {
            mostrarAlerta('✅ Curso eliminado', 'success');
            cargarCursos();
        }
    } catch (error) {
        mostrarAlerta('Error al eliminar', 'error');
    }
}

// Cargar categorías
async function cargarCategorias() {
    try {
        const response = await fetch(`${API_URL}/api/categorias`);
        const data = await response.json();
        if (data.success) {
            const select = document.getElementById('categoria');
            select.innerHTML = '<option value="">Selecciona una categoría</option>' +
                data.data.map(cat => `<option value="${cat.id}">${escapeHtml(cat.nombre)}</option>`).join('');
        }
    } catch (error) {
        console.error('Error:', error);
    }
}

function actualizarStats() {
    document.getElementById('totalCursos').textContent = cursos.length;
    const totalPrecio = cursos.reduce((sum, c) => sum + (c.precio || 0), 0);
    const promedio = cursos.length ? (totalPrecio / cursos.length).toFixed(2) : 0;
    document.getElementById('precioPromedio').textContent = `$${promedio}`;
}

function mostrarAlerta(mensaje, tipo) {
    const alert = document.createElement('div');
    alert.className = `alert alert-${tipo}`;
    alert.innerHTML = mensaje;
    alertContainer.appendChild(alert);
    setTimeout(() => alert.remove(), 3000);
}

function escapeHtml(text) {
    if (!text) return '';
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}
