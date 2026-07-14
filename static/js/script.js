const socket = io();

const el = {
  statusDot: document.getElementById("status-dot"),
  statusText: document.getElementById("status-text"),
  nome1: document.getElementById("nome1"),
  nome2: document.getElementById("nome2"),
  pontos1: document.getElementById("pontos1"),
  pontos2: document.getElementById("pontos2"),
  vitorias1: document.getElementById("vitorias1"),
  vitorias2: document.getElementById("vitorias2"),
  flash1: document.getElementById("flash1"),
  flash2: document.getElementById("flash2"),
  historicoLista: document.getElementById("historico-lista"),
  historicoVazio: document.getElementById("historico-vazio"),
  toast: document.getElementById("toast"),
};

let pontosAnteriores = { 1: 0, 2: 0 };
let editando = { 1: false, 2: false };

// ---------------- Conexão ----------------
socket.on("connect", () => {
  el.statusDot.classList.add("online");
  el.statusText.textContent = "ao vivo";
});

socket.on("disconnect", () => {
  el.statusDot.classList.remove("online");
  el.statusText.textContent = "reconectando…";
});

// ---------------- Estado recebido do servidor ----------------
socket.on("estado_atual", (dados) => {
  atualizarPlacar(dados.placar);
  atualizarHistorico(dados.historico);
});

function atualizarPlacar(p) {
  if (!editando[1]) el.nome1.value = p.nome1;
  if (!editando[2]) el.nome2.value = p.nome2;

  if (p.pontos1 > pontosAnteriores[1]) flash(el.flash1);
  if (p.pontos2 > pontosAnteriores[2]) flash(el.flash2);
  pontosAnteriores = { 1: p.pontos1, 2: p.pontos2 };

  el.pontos1.textContent = String(p.pontos1).padStart(2, "0");
  el.pontos2.textContent = String(p.pontos2).padStart(2, "0");
  el.vitorias1.textContent = p.vitorias1;
  el.vitorias2.textContent = p.vitorias2;
}

function flash(readout) {
  readout.classList.add("flash");
  setTimeout(() => readout.classList.remove("flash"), 400);
}

function atualizarHistorico(lista) {
  el.historicoLista.querySelectorAll(".historico__item").forEach((n) => n.remove());

  if (!lista || lista.length === 0) {
    el.historicoVazio.style.display = "block";
    return;
  }
  el.historicoVazio.style.display = "none";

  lista.forEach((partida) => {
    const item = document.createElement("div");
    item.className = "historico__item";
    item.innerHTML = `
      <span class="historico__vencedor">🏆 ${escapeHtml(partida.vencedor)}</span>
      <span class="historico__placar">${partida.placar_vencedor} – ${partida.placar_perdedor}</span>
      <span class="historico__perdedor">${escapeHtml(partida.perdedor)}</span>
      <span class="historico__data">${partida.data_hora}</span>
    `;
    el.historicoLista.appendChild(item);
  });
}

function escapeHtml(str) {
  const d = document.createElement("div");
  d.textContent = str;
  return d.innerHTML;
}

// ---------------- Botões de ponto ----------------
document.querySelectorAll(".btn").forEach((btn) => {
  btn.addEventListener("click", () => {
    const jogador = Number(btn.dataset.jogador);
    const acao = btn.dataset.acao;
    if (acao === "adicionar") {
      socket.emit("adicionar_ponto", { jogador });
    } else {
      socket.emit("remover_ponto", { jogador });
    }
  });
});

// ---------------- Nomes editáveis ----------------
function configurarNome(input, jogador) {
  input.addEventListener("focus", () => (editando[jogador] = true));
  input.addEventListener("blur", () => {
    editando[jogador] = false;
    const nome = input.value.trim() || `Jogador ${jogador}`;
    input.value = nome;
    socket.emit("atualizar_nome", { jogador, nome });
  });
  input.addEventListener("keydown", (e) => {
    if (e.key === "Enter") input.blur();
  });
}
configurarNome(el.nome1, 1);
configurarNome(el.nome2, 2);

// ---------------- Ações de reset ----------------
document.getElementById("btn-zerar-pontos").addEventListener("click", () => {
  socket.emit("zerar_pontuacao");
  mostrarToast("Pontuação zerada");
});

document.getElementById("btn-zerar-vitorias").addEventListener("click", () => {
  if (confirm("Zerar o total de vitórias de ambos os jogadores?")) {
    socket.emit("zerar_vitorias");
    mostrarToast("Vitórias zeradas");
  }
});

document.getElementById("btn-reiniciar").addEventListener("click", () => {
  if (confirm("Isso vai zerar pontuação e vitórias. Continuar?")) {
    socket.emit("reiniciar_tudo");
    mostrarToast("Placar reiniciado");
  }
});

document.getElementById("btn-limpar-historico").addEventListener("click", () => {
  if (confirm("Apagar todo o histórico de partidas?")) {
    socket.emit("limpar_historico");
    mostrarToast("Histórico apagado");
  }
});

// ---------------- Toast ----------------
let toastTimeout;
function mostrarToast(msg) {
  el.toast.textContent = msg;
  el.toast.classList.add("show");
  clearTimeout(toastTimeout);
  toastTimeout = setTimeout(() => el.toast.classList.remove("show"), 2200);
}
