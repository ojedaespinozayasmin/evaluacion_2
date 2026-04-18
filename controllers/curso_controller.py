from flask import jsonify, request
from datetime import datetime
from bson import ObjectId
import json

# Clase para convertir ObjectId a string
class JSONEncoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, ObjectId):
            return str(obj)
        if isinstance(obj, datetime):
            return obj.isoformat()
        return super().default(obj)

class CursoController:
    def __init__(self, db):
        self.db = db
        self.collection = db.cursos
    
    def listar_cursos(self):
        try:
            cursos = list(self.collection.find())
            
            # Convertir ObjectId a string manualmente
            for curso in cursos:
                curso['_id'] = str(curso['_id'])
                if isinstance(curso.get('fecha_creacion'), datetime):
                    curso['fecha_creacion'] = curso['fecha_creacion'].isoformat()
            
            return jsonify({
                'success': True,
                'data': cursos,
                'count': len(cursos)
            }), 200
            
        except Exception as e:
            print(f"Error: {e}")
            return jsonify({'success': False, 'error': str(e)}), 500
    
    def crear_curso(self):
        try:
            data = request.get_json()
            print(f"Datos recibidos: {data}")
            
            if not data or not data.get('nombre'):
                return jsonify({'success': False, 'error': 'El nombre es requerido'}), 400
            
            # Crear curso
            curso = {
                'nombre': data['nombre'],
                'descripcion': data.get('descripcion', ''),
                'categorias': data.get('categorias', []),
                'precio': float(data.get('precio', 0)),
                'fecha_creacion': datetime.now()
            }
            
            result = self.collection.insert_one(curso)
            
            return jsonify({
                'success': True,
                'message': 'Curso creado exitosamente',
                'id': str(result.inserted_id)
            }), 201
            
        except Exception as e:
            print(f"Error: {e}")
            return jsonify({'success': False, 'error': str(e)}), 500
    
    def obtener_curso(self, id):
        try:
            curso = self.collection.find_one({'_id': ObjectId(id)})
            if curso:
                curso['_id'] = str(curso['_id'])
                if isinstance(curso.get('fecha_creacion'), datetime):
                    curso['fecha_creacion'] = curso['fecha_creacion'].isoformat()
                return jsonify({'success': True, 'data': curso}), 200
            return jsonify({'success': False, 'error': 'No encontrado'}), 404
        except Exception as e:
            return jsonify({'success': False, 'error': str(e)}), 400
    
    def actualizar_curso(self, id):
        try:
            data = request.get_json()
            result = self.collection.update_one(
                {'_id': ObjectId(id)}, 
                {'$set': data}
            )
            if result.modified_count > 0:
                return jsonify({'success': True, 'message': 'Curso actualizado'}), 200
            return jsonify({'success': False, 'error': 'No se pudo actualizar'}), 400
        except Exception as e:
            return jsonify({'success': False, 'error': str(e)}), 400
    
    def eliminar_curso(self, id):
        try:
            result = self.collection.delete_one({'_id': ObjectId(id)})
            if result.deleted_count > 0:
                return jsonify({'success': True, 'message': 'Curso eliminado'}), 200
            return jsonify({'success': False, 'error': 'No encontrado'}), 404
        except Exception as e:
            return jsonify({'success': False, 'error': str(e)}), 400
