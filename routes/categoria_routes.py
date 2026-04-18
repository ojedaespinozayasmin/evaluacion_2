from flask import Blueprint
from controllers.categoria_controller import CategoriaController

categoria_bp = Blueprint('categorias', __name__)

def init_categoria_routes(db):
    controller = CategoriaController(db)
    
    @categoria_bp.route('/categorias', methods=['POST'])
    def crear_categoria():
        return controller.crear_categoria()
    
    @categoria_bp.route('/categorias', methods=['GET'])
    def listar_categorias():
        return controller.listar_categorias()
    
    return categoria_bp
