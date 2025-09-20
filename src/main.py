import os
import sys
# DON'T CHANGE THIS !!!
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from flask import Flask, send_from_directory
from flask_cors import CORS
from src.models.user import db, User
from src.routes.user import user_bp
from src.routes.auth import auth_bp
from src.routes.ponto import ponto_bp
from src.routes.export import export_bp

app = Flask(__name__, static_folder=os.path.join(os.path.dirname(__file__), 'static'))
from dotenv import load_dotenv

load_dotenv()

app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'asdf#FGSgvasgf$5$WGT')

# Habilitar CORS
CORS(app)

# Registrar blueprints
app.register_blueprint(user_bp, url_prefix='/api')
app.register_blueprint(auth_bp, url_prefix='/api/auth')
app.register_blueprint(ponto_bp, url_prefix='/api/ponto')
app.register_blueprint(export_bp, url_prefix='/api/ponto')

# Configuração do banco de dados
app.config['SQLALCHEMY_DATABASE_URI'] = os.getenv('DATABASE_URL', f"sqlite:///{os.path.join(os.path.dirname(__file__), 'database', 'app.db')}")
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db.init_app(app)

def init_database():
    """Inicializar banco de dados com usuários padrão"""
    with app.app_context():
        db.create_all()
        
        # Verificar se já existem usuários
        if User.query.count() == 0:
            # Criar usuários padrão baseados no Excel
            usuarios_padrao = [
                {'matricula': '103', 'nome': 'Funcionário 103', 'email': 'func103@empresa.com', 'tipo': 'funcionario'},
                {'matricula': '116', 'nome': 'Funcionário 116', 'email': 'func116@empresa.com', 'tipo': 'funcionario'},
                {'matricula': '121', 'nome': 'Funcionário 121', 'email': 'func121@empresa.com', 'tipo': 'funcionario'},
                {'matricula': '126', 'nome': 'Funcionário 126', 'email': 'func126@empresa.com', 'tipo': 'funcionario'},
                {'matricula': '127', 'nome': 'Funcionário 127', 'email': 'func127@empresa.com', 'tipo': 'funcionario'},
                {'matricula': '123', 'nome': 'Funcionário 123', 'email': 'func123@empresa.com', 'tipo': 'funcionario'},
                {'matricula': '109', 'nome': 'Funcionário 109', 'email': 'func109@empresa.com', 'tipo': 'funcionario'},
                {'matricula': '118', 'nome': 'Funcionário 118', 'email': 'func118@empresa.com', 'tipo': 'funcionario'},
                {'matricula': '122', 'nome': 'Funcionário 122', 'email': 'func122@empresa.com', 'tipo': 'funcionario'},
                # Usuários administrativos
                {'matricula': 'RH001', 'nome': 'Recursos Humanos', 'email': 'rh@empresa.com', 'tipo': 'rh'},
                {'matricula': 'SUP001', 'nome': 'Supervisor Geral', 'email': 'supervisor@empresa.com', 'tipo': 'supervisor'},
                {'matricula': 'GER001', 'nome': 'Gerente Geral', 'email': 'gerente@empresa.com', 'tipo': 'gerente'},
            ]
            
            for user_data in usuarios_padrao:
                user = User(
                    matricula=user_data['matricula'],
                    nome=user_data['nome'],
                    email=user_data['email'],
                    tipo_usuario=user_data['tipo']
                )
                user.set_password('123')  # Senha padrão
                db.session.add(user)
            
            db.session.commit()
            print("Usuários padrão criados com sucesso!")

@app.route('/', defaults={'path': ''})
@app.route('/<path:path>')
def serve(path):
    static_folder_path = app.static_folder
    if static_folder_path is None:
            return "Static folder not configured", 404

    if path != "" and os.path.exists(os.path.join(static_folder_path, path)):
        return send_from_directory(static_folder_path, path)
    else:
        index_path = os.path.join(static_folder_path, 'index.html')
        if os.path.exists(index_path):
            return send_from_directory(static_folder_path, 'index.html')
        else:
            return "index.html not found", 404


if __name__ == '__main__':
    init_database()
    app.run(host='0.0.0.0', port=5000, debug=True)

