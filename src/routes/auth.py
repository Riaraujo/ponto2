from flask import Blueprint, request, jsonify, session
from src.models.user import db, User
from datetime import datetime

auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/login', methods=['POST'])
def login():
    try:
        data = request.get_json()
        matricula = data.get('matricula')
        senha = data.get('senha')

        if not matricula or not senha:
            return jsonify({'error': 'Matrícula e senha são obrigatórios'}), 400

        user = User.query.filter_by(matricula=matricula).first()

        if not user or not user.check_password(senha):
            return jsonify({'error': 'Matrícula ou senha inválidos'}), 401

        if not user.ativo:
            return jsonify({'error': 'Usuário inativo'}), 401

        # Salvar informações do usuário na sessão
        session['user_id'] = user.id
        session['matricula'] = user.matricula
        session['tipo_usuario'] = user.tipo_usuario

        return jsonify({
            'message': 'Login realizado com sucesso',
            'user': user.to_dict()
        }), 200

    except Exception as e:
        return jsonify({'error': str(e)}), 500

@auth_bp.route('/logout', methods=['POST'])
def logout():
    try:
        session.clear()
        return jsonify({'message': 'Logout realizado com sucesso'}), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@auth_bp.route('/me', methods=['GET'])
def get_current_user():
    try:
        if 'user_id' not in session:
            return jsonify({'error': 'Usuário não autenticado'}), 401

        user = User.query.get(session['user_id'])
        if not user:
            return jsonify({'error': 'Usuário não encontrado'}), 404

        return jsonify({'user': user.to_dict()}), 200

    except Exception as e:
        return jsonify({'error': str(e)}), 500

def require_auth(f):
    """Decorator para verificar autenticação"""
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return jsonify({'error': 'Usuário não autenticado'}), 401
        return f(*args, **kwargs)
    decorated_function.__name__ = f.__name__
    return decorated_function

def require_admin(f):
    """Decorator para verificar se o usuário é admin (RH, Supervisor, Gerente)"""
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return jsonify({'error': 'Usuário não autenticado'}), 401
        
        if session.get('tipo_usuario') not in ['rh', 'supervisor', 'gerente']:
            return jsonify({'error': 'Acesso negado'}), 403
        
        return f(*args, **kwargs)
    decorated_function.__name__ = f.__name__
    return decorated_function

