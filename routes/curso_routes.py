from flask import Blueprint
from controllers.curso_controller import CursoController

curso_bp = Blueprint('cursos', __name__)

def init_curso_routes(db):
    controller = CursoController(db)
    
    @curso_bp.route('/cursos', methods=['GET'])
    def listar_cursos():
        return controller.listar_cursos()
    
    @curso_bp.route('/cursos', methods=['POST'])
    def crear_curso():
        return controller.crear_curso()
    
    @curso_bp.route('/cursos/<id>', methods=['GET'])
    def obtener_curso(id):
        return controller.obtener_curso(id)
    
    @curso_bp.route('/cursos/<id>', methods=['PUT'])
    def actualizar_curso(id):
        return controller.actualizar_curso(id)
    
    @curso_bp.route('/cursos/<id>', methods=['DELETE'])
    def eliminar_curso(id):
        return controller.eliminar_curso(id)
    
    return curso_bp
