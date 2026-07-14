import os
from datetime import datetime

from flask import Flask, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_socketio import SocketIO

# ----------------------------------------------------------------------
# Configuração básica
# ----------------------------------------------------------------------
PONTOS_PARA_VENCER = 30

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "troque-esta-chave-em-producao")

# Por padrão usa SQLite local (arquivo placar.db). Em produção você pode
# apontar DATABASE_URL para um Postgres, por exemplo, para garantir que os
# dados nunca se percam entre deploys.
db_url = os.environ.get("DATABASE_URL", "sqlite:///placar.db")
# Render/Heroku às vezes fornecem a URL antiga "postgres://", o SQLAlchemy
# moderno exige "postgresql://"
if db_url.startswith("postgres://"):
    db_url = db_url.replace("postgres://", "postgresql://", 1)

app.config["SQLALCHEMY_DATABASE_URI"] = db_url
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)
socketio = SocketIO(app, cors_allowed_origins="*", async_mode="threading")


# ----------------------------------------------------------------------
# Modelos
# ----------------------------------------------------------------------
class Placar(db.Model):
    """Guarda o estado atual da partida em andamento (linha única, id=1)."""

    id = db.Column(db.Integer, primary_key=True)
    nome1 = db.Column(db.String(60), nullable=False, default="Jogador 1")
    nome2 = db.Column(db.String(60), nullable=False, default="Jogador 2")
    pontos1 = db.Column(db.Integer, nullable=False, default=0)
    pontos2 = db.Column(db.Integer, nullable=False, default=0)
    vitorias1 = db.Column(db.Integer, nullable=False, default=0)
    vitorias2 = db.Column(db.Integer, nullable=False, default=0)

    def to_dict(self):
        return {
            "nome1": self.nome1,
            "nome2": self.nome2,
            "pontos1": self.pontos1,
            "pontos2": self.pontos2,
            "vitorias1": self.vitorias1,
            "vitorias2": self.vitorias2,
            "meta": PONTOS_PARA_VENCER,
        }


class Partida(db.Model):
    """Histórico de partidas já finalizadas."""

    id = db.Column(db.Integer, primary_key=True)
    vencedor = db.Column(db.String(60), nullable=False)
    perdedor = db.Column(db.String(60), nullable=False)
    placar_vencedor = db.Column(db.Integer, nullable=False)
    placar_perdedor = db.Column(db.Integer, nullable=False)
    data_hora = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "vencedor": self.vencedor,
            "perdedor": self.perdedor,
            "placar_vencedor": self.placar_vencedor,
            "placar_perdedor": self.placar_perdedor,
            "data_hora": self.data_hora.strftime("%d/%m/%Y %H:%M"),
        }


def get_placar():
    """Sempre retorna a linha única (id=1) de placar, criando se não existir."""
    placar = Placar.query.get(1)
    if placar is None:
        placar = Placar(id=1)
        db.session.add(placar)
        db.session.commit()
    return placar


def estado_completo():
    placar = get_placar()
    historico = (
        Partida.query.order_by(Partida.data_hora.desc()).limit(50).all()
    )
    return {
        "placar": placar.to_dict(),
        "historico": [p.to_dict() for p in historico],
    }


with app.app_context():
    db.create_all()


# ----------------------------------------------------------------------
# Rotas HTTP
# ----------------------------------------------------------------------
@app.route("/")
def index():
    from flask import render_template

    return render_template("index.html")


@app.route("/api/estado")
def api_estado():
    with app.app_context():
        return jsonify(estado_completo())


# ----------------------------------------------------------------------
# Eventos WebSocket
# ----------------------------------------------------------------------
@socketio.on("connect")
def on_connect():
    # Ao conectar, o cliente recebe o estado completo (placar + histórico)
    socketio.emit("estado_atual", estado_completo(), room=None, include_self=True)


def broadcast_estado():
    socketio.emit("estado_atual", estado_completo())


@socketio.on("adicionar_ponto")
def adicionar_ponto(data):
    jogador = data.get("jogador")
    placar = get_placar()

    if jogador == 1:
        placar.pontos1 = min(placar.pontos1 + 1, PONTOS_PARA_VENCER)
    elif jogador == 2:
        placar.pontos2 = min(placar.pontos2 + 1, PONTOS_PARA_VENCER)
    else:
        return

    venceu = None
    if placar.pontos1 >= PONTOS_PARA_VENCER:
        venceu = 1
    elif placar.pontos2 >= PONTOS_PARA_VENCER:
        venceu = 2

    if venceu:
        if venceu == 1:
            partida = Partida(
                vencedor=placar.nome1,
                perdedor=placar.nome2,
                placar_vencedor=placar.pontos1,
                placar_perdedor=placar.pontos2,
            )
            placar.vitorias1 += 1
        else:
            partida = Partida(
                vencedor=placar.nome2,
                perdedor=placar.nome1,
                placar_vencedor=placar.pontos2,
                placar_perdedor=placar.pontos1,
            )
            placar.vitorias2 += 1

        db.session.add(partida)
        placar.pontos1 = 0
        placar.pontos2 = 0

    db.session.commit()
    broadcast_estado()


@socketio.on("remover_ponto")
def remover_ponto(data):
    jogador = data.get("jogador")
    placar = get_placar()

    if jogador == 1:
        placar.pontos1 = max(placar.pontos1 - 1, 0)
    elif jogador == 2:
        placar.pontos2 = max(placar.pontos2 - 1, 0)
    else:
        return

    db.session.commit()
    broadcast_estado()


@socketio.on("atualizar_nome")
def atualizar_nome(data):
    jogador = data.get("jogador")
    nome = (data.get("nome") or "").strip()[:60]
    if not nome:
        return

    placar = get_placar()
    if jogador == 1:
        placar.nome1 = nome
    elif jogador == 2:
        placar.nome2 = nome
    else:
        return

    db.session.commit()
    broadcast_estado()


@socketio.on("zerar_pontuacao")
def zerar_pontuacao():
    placar = get_placar()
    placar.pontos1 = 0
    placar.pontos2 = 0
    db.session.commit()
    broadcast_estado()


@socketio.on("zerar_vitorias")
def zerar_vitorias():
    placar = get_placar()
    placar.vitorias1 = 0
    placar.vitorias2 = 0
    db.session.commit()
    broadcast_estado()


@socketio.on("reiniciar_tudo")
def reiniciar_tudo():
    placar = get_placar()
    placar.pontos1 = 0
    placar.pontos2 = 0
    placar.vitorias1 = 0
    placar.vitorias2 = 0
    db.session.commit()
    broadcast_estado()


@socketio.on("limpar_historico")
def limpar_historico():
    Partida.query.delete()
    db.session.commit()
    broadcast_estado()


# ----------------------------------------------------------------------
# Execução local
# ----------------------------------------------------------------------
if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    socketio.run(app, host="0.0.0.0", port=port, debug=True)
