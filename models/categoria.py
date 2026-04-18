class Categoria:
    def __init__(self, nombre, descripcion):
        self.nombre = nombre
        self.descripcion = descripcion
    
    def to_dict(self):
        return {
            'nombre': self.nombre,
            'descripcion': self.descripcion
        }
