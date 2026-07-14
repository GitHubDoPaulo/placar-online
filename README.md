# Placar Ao Vivo

Aplicação web de placar em tempo real (Flask + Flask-SocketIO + SQLAlchemy).
Vários navegadores conectados na mesma URL veem qualquer alteração instantaneamente, sem recarregar a página.

## O que já está pronto no código

- Placar de 2 jogadores/equipes com nomes editáveis
- Pontuação até 30 (configurável em `PONTOS_PARA_VENCER` no `app.py`)
- Ao chegar em 30, a vitória é registrada automaticamente e a pontuação zera para a próxima partida
- Contagem de vitórias por jogador
- Botões: +ponto, -ponto, zerar pontuação, zerar vitórias, reiniciar tudo, limpar histórico
- Histórico de partidas (vencedor, placar final, data/hora) salvo no banco
- Atualização em tempo real via WebSocket (Socket.IO) para todos os navegadores conectados
- Interface responsiva (funciona em celular e desktop)
- Banco de dados: SQLite por padrão, com suporte a PostgreSQL via variável de ambiente (recomendado em produção)

---

## 1. Rodar no seu computador (passo a passo)

Pré-requisitos: Python 3.10+ instalado.

```bash
# 1. Entre na pasta do projeto
cd placar_online

# 2. Crie um ambiente virtual (recomendado)
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

# 3. Instale as dependências
pip install -r requirements.txt

# 4. Rode a aplicação
python app.py
```

Abra `http://localhost:5000` no navegador. Para testar o tempo real, abra a mesma URL em duas abas ou em outro dispositivo na mesma rede (`http://SEU_IP_LOCAL:5000`).

O banco `placar.db` (SQLite) é criado automaticamente na primeira execução — não é preciso rodar nenhum comando SQL manualmente, as tabelas são geradas pelo próprio `app.py` (`db.create_all()`).

---

## 2. Estrutura do projeto

```
placar_online/
├── app.py                  # backend Flask + SocketIO + modelos do banco
├── requirements.txt
├── templates/
│   └── index.html
└── static/
    ├── css/style.css
    └── js/script.js
```

---

## 3. Colocar a aplicação na internet (passo a passo)

Recomendo o **Render.com** por ter plano gratuito simples e suportar WebSocket sem configuração extra. Os passos abaixo também servem, com pequenas adaptações, para Railway.app ou Fly.io.

### Passo 1 — Subir o código para o GitHub

```bash
cd placar_online
git init
git add .
git commit -m "Placar online inicial"
```

Crie um repositório vazio em https://github.com/new, depois:

```bash
git remote add origin https://github.com/SEU_USUARIO/placar-online.git
git branch -M main
git push -u origin main
```

### Passo 2 — Criar o serviço no Render

1. Crie uma conta em https://render.com (dá para logar com GitHub)
2. Clique em **New +** → **Web Service**
3. Selecione o repositório `placar-online` que você acabou de subir
4. Preencha:
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `gunicorn -k gthread --threads 8 -w 1 app:app`
   - **Instance Type**: Free
5. Clique em **Create Web Service**

Em poucos minutos o Render te dará uma URL pública, tipo `https://placar-online.onrender.com` — é essa URL que você compartilha com quem vai acompanhar o placar.

> **Por que `-w 1` (um único worker)?** O estado do placar em memória/WebSocket precisa estar no mesmo processo que recebe as conexões. Se você aumentar para vários workers sem um "message queue" (Redis), cada worker teria sua própria visão do placar e a sincronização quebraria. Para esse projeto, 1 worker é suficiente mesmo com vários usuários conectados.

### Passo 3 — Persistência do banco de dados (importante)

O plano gratuito do Render **apaga o disco a cada novo deploy** (SQLite seria perdido). Você tem duas opções:

**Opção A — Simples, aceitando que o histórico reseta a cada deploy**
Não faça nada, o SQLite funciona, mas some quando você atualizar o código.

**Opção B — Recomendada: usar PostgreSQL gratuito do Render**
1. No painel do Render, clique em **New +** → **PostgreSQL** (plano Free)
2. Depois de criado, copie a **Internal Database URL**
3. No seu Web Service, vá em **Environment** → **Add Environment Variable**:
   - Key: `DATABASE_URL`
   - Value: (cole a Internal Database URL)
4. Clique em **Manual Deploy** → **Deploy latest commit**

O `app.py` já está preparado para ler `DATABASE_URL` automaticamente — nenhuma alteração de código é necessária.

---

## 4. Alterações que você pode querer fazer

- **Mudar a pontuação máxima**: edite `PONTOS_PARA_VENCER = 30` em `app.py`
- **Mudar cores/fonte**: edite as variáveis no topo de `static/css/style.css` (bloco `:root`)
- **Trocar a chave secreta em produção**: defina a variável de ambiente `SECRET_KEY` no Render em vez de deixar o valor padrão do código

---

## 5. Resumo do que fica por sua conta

| Tarefa | Onde fazer |
|---|---|
| Instalar Python 3.10+ | seu computador |
| Criar conta no GitHub e no Render | navegador |
| Rodar os comandos `git` para subir o código | terminal, na pasta do projeto |
| Criar o Web Service no Render e (opcional) o banco Postgres | painel do Render |
| Compartilhar a URL pública gerada | com quem for acompanhar o placar |

Todo o código-fonte (backend, frontend, modelos de banco) já está pronto nos arquivos deste projeto — não é necessário escrever nem rodar comandos SQL manualmente.
