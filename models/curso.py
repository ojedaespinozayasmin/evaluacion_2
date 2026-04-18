from datetime import datetime

class Curso:
    def __init__(self, nombre, descripcion, categorias, precio, fecha_creacion=None):
        self.nombre = nombre
        self.descripcion = descripcion
        self.categorias = categorias
        self.precio = precio
        self.fecha_creacion = fecha_creacion or datetime.now()
    
    def to_dict(self):
        return {
            'nombre': self.nombre,
            'descripcion': self.descripcion,
            'categorias': self.categorias,
            'precio': self.precio,
            'fecha_creacion': self.fecha_creacion
        }
