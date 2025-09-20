from flask import Blueprint, request, jsonify, session
from src.models.user import db, User, RegistroPonto
from src.routes.auth import require_auth, require_admin
from datetime import datetime, date, time
from sqlalchemy import and_

ponto_bp = Blueprint('ponto', __name__)

@ponto_bp.route('/registrar', methods=['POST'])
@require_auth
def registrar_ponto():
    try:
        data = request.get_json()
        tipo_registro = data.get('tipo')  # 'entrada', 'saida_almoco', 'volta_almoco', 'saida'
        
        if tipo_registro not in ['entrada', 'saida_almoco', 'volta_almoco', 'saida']:
            return jsonify({'error': 'Tipo de registro inválido'}), 400

        user_id = session['user_id']
        hoje = date.today()
        agora = datetime.now().time()

        # Buscar ou criar registro do dia
        registro = RegistroPonto.query.filter_by(
            user_id=user_id,
            data=hoje
        ).first()

        if not registro:
            registro = RegistroPonto(
                user_id=user_id,
                data=hoje
            )
            db.session.add(registro)

        # Atualizar o campo correspondente
        if tipo_registro == 'entrada':
            if registro.entrada:
                return jsonify({'error': 'Entrada já registrada hoje'}), 400
            registro.entrada = agora
        elif tipo_registro == 'saida_almoco':
            if not registro.entrada:
                return jsonify({'error': 'Registre a entrada primeiro'}), 400
            if registro.saida_almoco:
                return jsonify({'error': 'Saída para almoço já registrada'}), 400
            registro.saida_almoco = agora
        elif tipo_registro == 'volta_almoco':
            if not registro.saida_almoco:
                return jsonify({'error': 'Registre a saída para almoço primeiro'}), 400
            if registro.volta_almoco:
                return jsonify({'error': 'Volta do almoço já registrada'}), 400
            registro.volta_almoco = agora
        elif tipo_registro == 'saida':
            if not registro.entrada:
                return jsonify({'error': 'Registre a entrada primeiro'}), 400
            if registro.saida:
                return jsonify({'error': 'Saída já registrada hoje'}), 400
            registro.saida = agora

        registro.updated_at = datetime.utcnow()
        db.session.commit()

        return jsonify({
            'message': f'{tipo_registro.replace("_", " ").title()} registrada com sucesso',
            'registro': registro.to_dict()
        }), 200

    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@ponto_bp.route('/hoje', methods=['GET'])
@require_auth
def ponto_hoje():
    try:
        user_id = session['user_id']
        hoje = date.today()

        registro = RegistroPonto.query.filter_by(
            user_id=user_id,
            data=hoje
        ).first()

        if not registro:
            return jsonify({'registro': None}), 200

        return jsonify({'registro': registro.to_dict()}), 200

    except Exception as e:
        return jsonify({'error': str(e)}), 500

@ponto_bp.route('/historico', methods=['GET'])
@require_auth
def historico_ponto():
    try:
        user_id = session['user_id']
        tipo_usuario = session['tipo_usuario']
        
        # Parâmetros de filtro
        matricula_filtro = request.args.get('matricula')
        data_inicio = request.args.get('data_inicio')
        data_fim = request.args.get('data_fim')
        
        # Se for admin e especificar matrícula, buscar por outro usuário
        if tipo_usuario in ['rh', 'supervisor', 'gerente'] and matricula_filtro:
            user_filtro = User.query.filter_by(matricula=matricula_filtro).first()
            if not user_filtro:
                return jsonify({'error': 'Usuário não encontrado'}), 404
            user_id = user_filtro.id

        # Construir query
        query = RegistroPonto.query.filter_by(user_id=user_id)

        if data_inicio:
            try:
                data_inicio_obj = datetime.strptime(data_inicio, '%Y-%m-%d').date()
                query = query.filter(RegistroPonto.data >= data_inicio_obj)
            except ValueError:
                return jsonify({'error': 'Formato de data inválido para data_inicio'}), 400

        if data_fim:
            try:
                data_fim_obj = datetime.strptime(data_fim, '%Y-%m-%d').date()
                query = query.filter(RegistroPonto.data <= data_fim_obj)
            except ValueError:
                return jsonify({'error': 'Formato de data inválido para data_fim'}), 400

        registros = query.order_by(RegistroPonto.data.desc()).all()

        return jsonify({
            'registros': [registro.to_dict() for registro in registros]
        }), 200

    except Exception as e:
        return jsonify({'error': str(e)}), 500

@ponto_bp.route('/usuarios', methods=['GET'])
@require_admin
def listar_usuarios():
    try:
        usuarios = User.query.filter_by(ativo=True).all()
        return jsonify({
            'usuarios': [user.to_dict() for user in usuarios]
        }), 200

    except Exception as e:
        return jsonify({'error': str(e)}), 500

