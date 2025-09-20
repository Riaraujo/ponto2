from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    matricula = db.Column(db.String(20), unique=True, nullable=False)
    nome = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    senha_hash = db.Column(db.String(255), nullable=False)
    tipo_usuario = db.Column(db.String(20), nullable=False)  # 'funcionario', 'supervisor', 'gerente', 'rh'
    ativo = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Relacionamento com registros de ponto
    registros_ponto = db.relationship('RegistroPonto', backref='usuario', lazy=True)

    def __repr__(self):
        return f'<User {self.matricula} - {self.nome}>'

    def set_password(self, password):
        self.senha_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.senha_hash, password)

    def to_dict(self):
        return {
            'id': self.id,
            'matricula': self.matricula,
            'nome': self.nome,
            'email': self.email,
            'tipo_usuario': self.tipo_usuario,
            'ativo': self.ativo,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }

class RegistroPonto(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    data = db.Column(db.Date, nullable=False)
    entrada = db.Column(db.Time, nullable=True)
    saida_almoco = db.Column(db.Time, nullable=True)
    volta_almoco = db.Column(db.Time, nullable=True)
    saida = db.Column(db.Time, nullable=True)
    observacoes = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def __repr__(self):
        return f'<RegistroPonto {self.user_id} - {self.data}>'

    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'data': self.data.isoformat() if self.data else None,
            'entrada': self.entrada.strftime('%H:%M') if self.entrada else None,
            'saida_almoco': self.saida_almoco.strftime('%H:%M') if self.saida_almoco else None,
            'volta_almoco': self.volta_almoco.strftime('%H:%M') if self.volta_almoco else None,
            'saida': self.saida.strftime('%H:%M') if self.saida else None,
            'observacoes': self.observacoes,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }

