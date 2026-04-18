from flask import jsonify, request
from datetime import datetime
from bson import ObjectId

class CategoriaController:
    def __init__(self, db):
        self.db = db
        self.collection = db.categorias
    
    def crear_categoria(self):
        try:
            data = request.get_json()
            print(f"Datos categoría: {data}")
            
            if not data or not data.get('nombre'):
                return jsonify({'success': False, 'error': 'El nombre es requerido'}), 400
            
            # Verificar si ya existe
            existe = self.collection.find_one({'nombre': data['nombre']})
            if existe:
                return jsonify({'success': False, 'error': 'La categoría ya existe'}), 400
            
            # Crear categoría
            categoria = {
                'nombre': data['nombre'],
                'descripcion': data.get('descripcion', ''),
                'fecha_creacion': datetime.now()
            }
            
            result = self.collection.insert_one(categoria)
            
            return jsonify({
                'success': True,
                'message': 'Categoría creada exitosamente',
                'id': str(result.inserted_id)
            }), 201
            
        except Exception as e:
            print(f"Error: {e}")
            return jsonify({'success': False, 'error': str(e)}), 500
    
    def listar_categorias(self):
        try:
            categorias = list(self.collection.find())
            for c in categorias:
                c['_id'] = str(c['_id'])
                if isinstance(c.get('fecha_creacion'), datetime):
                    c['fecha_creacion'] = c['fecha_creacion'].isoformat()
            return jsonify({'success': True, 'data': categorias}), 200
        except Exception as e:
            return jsonify({'success': False, 'error': str(e)}), 500
