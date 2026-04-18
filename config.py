import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    MONGO_URI = os.getenv('MONGO_URI', 'mongodb://localhost:27017/')
    DB_NAME = 'gestion_cursos'
    PORT = 5001  # Cambiado de 5000 a 5001
    DEBUG = True
