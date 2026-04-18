// API URL
const API_URL = window.location.origin;

// Estado global
let cursos = [];
let editandoId = null;

// Elementos del DOM
const cursoForm = document.getElementById('cursoForm');
const cursosList = document.getElementById('cursosList');
const modal = document.getElementById('modal');
const modalTitle = document.getElementById('modalTitle');
const searchInput = document.getElementById('searchInput');
const categoriaFilter = document.getElementById('categoriaFilter');
const fechaInicio = document.getElementById('fechaInicio');
const fechaFin = document.getElementById('fechaFin');
const alertContainer = document.getElementById('alertContainer');

// Inicializar
document.addEventListener('DOMContentLoaded', () => {
    cargarCursos();
    cargarCategorias();
    setupEventListeners();
});

function setupEventListeners() {
    if (cursoForm) {
        cursoForm.addEventListener('submit', guardarCurso);
    }
    if (searchInput) {
        searchInput.addEventListener('input', filtrarCursos);
    }
    if (categoriaFilter) {
        categoriaFilter.addEventListener('change', filtrarCursos);
    }
    if (fechaInicio) {
        fechaInicio.addEventListener('change', filtrarCursos);
    }
    if (fechaFin) {
        fechaFin.addEventListener('change', filtrarCursos);
    }
}

async function cargarCursos() {
    try {
        mostrarLoading();
        const response = await fetch(`${API_URL}/api/cursos`);
        const data = await response.json();
        
        if (data.success) {
            cursos = data.data;
            actualizarEstadisticas();
            renderizarCursos(cursos);
        } else {
            mostrarAlerta('Error al cargar cursos', 'error');
        }
    } catch (error) {
        console.error('Error:', error);
        mostrarAlerta('Error de conexión', 'error');
    }
}

function renderizarCursos(cursosFiltrados) {
    if (!cursosList) return;
    
    if (cursosFiltrados.length === 0) {
        cursosList.innerHTML = '<tr><td colspan="6" style="text-align: center; padding: 40px;"><p>📚 No hay cursos disponibles</p><button class="btn btn-primary btn-sm" onclick="abrirModalCrear()">➕ Crear primer curso</button></td></tr>';
        return;
    }
    
    let html = '';
    for (const curso of cursosFiltrados) {
        html += `
            <tr>
                <td><strong>${escapeHtml(curso.nombre)}</strong></td>
                <td>${escapeHtml(curso.descripcion?.substring(0, 50) || '-')}</td>
                <td>${curso.categorias?.map(cat => `<span class="badge badge-primary">${escapeHtml(cat)}</span>`).join(' ') || '-'}</td>
                <td><span class="badge badge-success">$${curso.precio}</span></td>
                <td>${new Date(curso.fecha_creacion).toLocaleDateString()}</td>
                <td class="acciones">
                    <button class="btn btn-warning btn-sm" onclick="editarCurso('${curso._id}')">✏️ Editar</button>
                    <button class="btn btn-danger btn-sm" onclick="eliminarCurso('${curso._id}')">🗑️ Eliminar</button>
                </td>
            </tr>
        `;
    }
    cursosList.innerHTML = html;
}

async function guardarCurso(e) {
    e.preventDefault();
    
    const formData = new FormData(cursoForm);
    const data = {
        nombre: formData.get('nombre'),
        descripcion: formData.get('descripcion') || '',
        categorias: [formData.get('categoria')],
        precio: parseFloat(formData.get('precio'))
    };
    
    console.log('Enviando datos:', data);
    
    try {
        let response;
        if (editandoId) {
            response = await fetch(`${API_URL}/api/cursos/${editandoId}`, {
                method: 'PUT',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(data)
            });
        } else {
            response = await fetch(`${API_URL}/api/cursos`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(data)
            });
        }
        
        const result = await response.json();
        console.log('Respuesta:', result);
        
        if (result.success) {
            mostrarAlerta(editandoId ? '✅ Curso actualizado' : '✅ Curso creado', 'success');
            cerrarModal();
            cursoForm.reset();
            editandoId = null;
            await cargarCursos();
            await cargarCategorias();
        } else {
            mostrarAlerta('❌ Error: ' + (result.error || 'Error desconocido'), 'error');
        }
    } catch (error) {
        console.error('Error:', error);
        mostrarAlerta('❌ Error de conexión', 'error');
    }
}

async function eliminarCurso(id) {
    if (!confirm('¿Estás seguro de eliminar este curso?')) return;
    
    try {
        const response = await fetch(`${API_URL}/api/cursos/${id}`, {
            method: 'DELETE'
        });
        
        const result = await response.json();
        
        if (result.success) {
            mostrarAlerta('✅ Curso eliminado', 'success');
            await cargarCursos();
            await cargarCategorias();
        } else {
            mostrarAlerta('❌ Error al eliminar: ' + result.error, 'error');
        }
    } catch (error) {
        console.error('Error:', error);
        mostrarAlerta('❌ Error de conexión', 'error');
    }
}

async function editarCurso(id) {
    try {
        const response = await fetch(`${API_URL}/api/cursos/${id}`);
        const result = await response.json();
        
        if (result.success) {
            const curso = result.data;
            editandoId = id;
            
            document.getElementById('nombre').value = curso.nombre;
            document.getElementById('descripcion').value = curso.descripcion || '';
            document.getElementById('categoria').value = curso.categorias?.[0] || '';
            document.getElementById('precio').value = curso.precio;
            
            modalTitle.textContent = '✏️ Editar Curso';
            modal.classList.add('active');
        } else {
            mostrarAlerta('Error al cargar curso', 'error');
        }
    } catch (error) {
        console.error('Error:', error);
        mostrarAlerta('Error de conexión', 'error');
    }
}

async function cargarCategorias() {
    try {
        const response = await fetch(`${API_URL}/api/cursos`);
        const data = await response.json();
        
        if (data.success && data.data) {
            const categorias = [...new Set(data.data.flatMap(c => c.categorias || []))];
            const select = document.getElementById('categoria');
            const filterSelect = document.getElementById('categoriaFilter');
            
            if (select) {
                let options = '<option value="">Selecciona una categoría</option>';
                for (const cat of categorias) {
                    options += `<option value="${escapeHtml(cat)}">${escapeHtml(cat)}</option>`;
                }
                select.innerHTML = options;
            }
            
            if (filterSelect) {
                let options = '<option value="">Todas las categorías</option>';
                for (const cat of categorias) {
                    options += `<option value="${escapeHtml(cat)}">${escapeHtml(cat)}</option>`;
                }
                filterSelect.innerHTML = options;
            }
        }
    } catch (error) {
        console.error('Error cargando categorías:', error);
    }
}

function filtrarCursos() {
    let filtrados = [...cursos];
    
    const searchTerm = searchInput?.value.toLowerCase() || '';
    const categoria = categoriaFilter?.value || '';
    const fechaInicioVal = fechaInicio?.value;
    const fechaFinVal = fechaFin?.value;
    
    if (searchTerm) {
        filtrados = filtrados.filter(c => 
            c.nombre.toLowerCase().includes(searchTerm) ||
            c.descripcion?.toLowerCase().includes(searchTerm)
        );
    }
    
    if (categoria) {
        filtrados = filtrados.filter(c => c.categorias?.includes(categoria));
    }
    
    if (fechaInicioVal) {
        filtrados = filtrados.filter(c => new Date(c.fecha_creacion) >= new Date(fechaInicioVal));
    }
    
    if (fechaFinVal) {
        filtrados = filtrados.filter(c => new Date(c.fecha_creacion) <= new Date(fechaFinVal));
    }
    
    renderizarCursos(filtrados);
}

function actualizarEstadisticas() {
    const totalCursos = document.getElementById('totalCursos');
    const totalCategorias = document.getElementById('totalCategorias');
    const precioPromedio = document.getElementById('precioPromedio');
    
    if (totalCursos) totalCursos.textContent = cursos.length;
    
    const categoriasUnicas = [...new Set(cursos.flatMap(c => c.categorias || []))];
    if (totalCategorias) totalCategorias.textContent = categoriasUnicas.length;
    
    const promedio = cursos.reduce((sum, c) => sum + (c.precio || 0), 0) / (cursos.length || 1);
    if (precioPromedio) precioPromedio.textContent = `$${promedio.toFixed(2)}`;
}

function mostrarAlerta(mensaje, tipo) {
    const alert = document.createElement('div');
    alert.className = `alert alert-${tipo} show`;
    alert.innerHTML = `<strong>${tipo === 'success' ? '✓' : '⚠'}</strong> ${mensaje}`;
    
    if (alertContainer) {
        alertContainer.appendChild(alert);
    }
    
    setTimeout(() => alert.remove(), 3000);
}

function abrirModalCrear() {
    editandoId = null;
    if (cursoForm) cursoForm.reset();
    if (modalTitle) modalTitle.textContent = '📝 Crear Nuevo Curso';
    if (modal) modal.classList.add('active');
}

function cerrarModal() {
    if (modal) modal.classList.remove('active');
    editandoId = null;
    if (cursoForm) cursoForm.reset();
}

// Cerrar modal con ESC
document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape' && modal?.classList.contains('active')) {
        cerrarModal();
    }
});

function escapeHtml(text) {
    if (!text) return '';
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

function mostrarLoading() {
    if (cursosList) {
        cursosList.innerHTML = '<tr><td colspan="6" style="text-align: center; padding: 40px;"><div class="loading"></div><p>Cargando cursos...</p></td></tr>';
    }
}
