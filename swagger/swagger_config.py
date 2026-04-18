SWAGGER_TEMPLATE = {
    "swagger": "2.0",
    "info": {
        "title": "API Gestión de Cursos",
        "description": "API completa para gestionar cursos y categorías",
        "version": "1.0.0"
    },
    "basePath": "/api",
    "schemes": ["http"],
    "paths": {
        "/cursos": {
            "get": {
                "summary": "Listar todos los cursos",
                "parameters": [
                    {
                        "name": "categoria",
                        "in": "query",
                        "type": "string"
                    },
                    {
                        "name": "fecha_inicio",
                        "in": "query",
                        "type": "string",
                        "format": "date"
                    },
                    {
                        "name": "fecha_fin",
                        "in": "query",
                        "type": "string",
                        "format": "date"
                    }
                ]
            },
            "post": {
                "summary": "Crear un nuevo curso"
            }
        },
        "/categorias": {
            "post": {
                "summary": "Crear una nueva categoría"
            }
        }
    }
}
