"use strict";

const elemento = (id) => document.getElementById(id);
const moeda = new Intl.NumberFormat("pt-PT", { style: "currency", currency: "EUR" });
const euros = (centimos) => moeda.format(centimos / 100);
const centimos = (id) => Math.round(elemento(id).valueAsNumber * 100);
const escrever = (id, mensagem) => { elemento(id).textContent = mensagem; };

const amostra = Object.freeze({ "EU-9010": 10000, "US-9010": 4000 });
const totalInicial = amostra["EU-9010"] + amostra["US-9010"];
let saldos;
let ordem;

function mostrarEnsaio(nome) {
  document.querySelectorAll("[data-ensaio]").forEach((botao) => {
    const activo = botao.dataset.ensaio === nome;
    botao.setAttribute("aria-pressed", String(activo));
    elemento(botao.dataset.ensaio).hidden = !activo;
  });
}

document.querySelectorAll("[data-ensaio]").forEach((botao) => {
  botao.addEventListener("click", () => mostrarEnsaio(botao.dataset.ensaio));
});

function registar(mensagem) {
  const item = document.createElement("li");
  item.textContent = mensagem;
  elemento("lab-diario").append(item);
}

function mostrarTransaccao() {
  const pendente = ordem?.fase === "em_falta";
  const emTransito = pendente ? ordem.valor : 0;
  const totalVisivel = saldos["EU-9010"] + saldos["US-9010"];
  escrever("lab-estado", ordem?.estado ?? "À espera de uma ordem");
  escrever("lab-chave", ordem ? `Chave de idempotência · ${ordem.chave}` : "");
  escrever("lab-saldo-eu", euros(saldos["EU-9010"]));
  escrever("lab-saldo-us", euros(saldos["US-9010"]));
  escrever("lab-voto-eu", ordem?.europa ?? "Disponível");
  escrever("lab-voto-us", ordem?.america ?? "Disponível");
  escrever("lab-total", pendente
    ? `Total visível ${euros(totalVisivel)} · crédito a confirmar ${euros(emTransito)} · total da operação ${euros(totalVisivel + emTransito)}`
    : `Total dos fragmentos ${euros(totalVisivel)} · total inicial ${euros(totalInicial)}`);
  elemento("lab-iniciar").disabled = Boolean(ordem);
  elemento("lab-cenario").disabled = Boolean(ordem);
  elemento("lab-montante").disabled = Boolean(ordem);
  elemento("lab-avancar").disabled = !ordem || ordem.fase === "fim";
  elemento("lab-concorrente").disabled = !["decidir", "confirmar"].includes(ordem?.fase);
  elemento("lab-repetir").disabled = !ordem;
  escrever("lab-avancar", pendente ? "Restabelecer América e recuperar" : "Avançar fase");
}

function concluirCredito() {
  saldos["US-9010"] += ordem.valor;
  ordem.america = "COMMIT PREPARED";
  ordem.estado = "CONCLUIDA";
  ordem.fase = "fim";
  registar(`América confirmou o crédito de ${euros(ordem.valor)}. Um débito e um crédito aplicados.`);
}

function avancar() {
  switch (ordem.fase) {
    case "preparar":
      if (ordem.valor > saldos["EU-9010"] || ordem.cenario === "aborto") {
        const semSaldo = ordem.valor > saldos["EU-9010"];
        ordem.europa = semSaldo ? "NÃO · saldo insuficiente" : "ROLLBACK PREPARED";
        ordem.america = semSaldo ? "Sem voto" : "NÃO · indisponível";
        ordem.estado = "ABORTADA";
        ordem.fase = "fim";
        registar(semSaldo
          ? "Europa recusou a preparação por saldo insuficiente. O coordenador decidiu ABORT."
          : "Europa preparou. América votou NÃO. O coordenador decidiu ABORT e desfez a preparação europeia.");
        break;
      }
      ordem.europa = "PREPARED · bloqueado";
      ordem.america = "PREPARED · bloqueado";
      ordem.estado = "PREPARADA";
      ordem.fase = "decidir";
      registar("Os dois fragmentos votaram SIM e ficaram preparados. Os saldos visíveis continuam iguais.");
      break;
    case "decidir":
      ordem.estado = "COMMIT_DECIDIDO";
      ordem.fase = "confirmar";
      registar("O coordenador gravou COMMIT antes de enviar a decisão aos participantes.");
      break;
    case "confirmar":
      saldos["EU-9010"] -= ordem.valor;
      ordem.europa = "COMMIT PREPARED";
      registar(`Europa confirmou o débito de ${euros(ordem.valor)}.`);
      if (ordem.cenario === "falha") {
        ordem.america = "Indisponível · preparada";
        ordem.fase = "em_falta";
        registar("A ligação à América caiu. COMMIT permanece decidido e o crédito está pendente.");
      } else {
        concluirCredito();
      }
      break;
    case "em_falta":
      registar("A América voltou. A recuperação repetiu a decisão COMMIT gravada.");
      concluirCredito();
      break;
  }
  mostrarTransaccao();
}

function repor() {
  saldos = { ...amostra };
  ordem = null;
  elemento("lab-diario").replaceChildren();
  mostrarTransaccao();
}

elemento("lab-form-2pc").addEventListener("submit", (evento) => {
  evento.preventDefault();
  if (ordem) return;
  ordem = {
    chave: crypto.randomUUID(), valor: centimos("lab-montante"), cenario: elemento("lab-cenario").value,
    estado: "INICIADA", fase: "preparar", europa: "Aguardando", america: "Aguardando",
  };
  registar("Ordem recebida pelo coordenador. Aguarda preparação dos participantes.");
  mostrarTransaccao();
});
elemento("lab-avancar").addEventListener("click", avancar);
elemento("lab-reset").addEventListener("click", repor);
elemento("lab-concorrente").addEventListener("click", () => {
  registar("Uma segunda ordem tentou debitar EU-9010. A conta preparada está bloqueada até à resolução da primeira.");
});
elemento("lab-repetir").addEventListener("click", () => {
  registar(`A mesma chave devolveu ${ordem.estado}. Foram reaproveitados a ordem e os movimentos existentes.`);
});
repor();

const codificar = new TextEncoder();
const pss = { name: "RSA-PSS", saltLength: 32 };
const amostraAssinada = (valor) => codificar.encode(JSON.stringify({
  origem: "EU-9010", destino: "US-9010", centimos: valor,
}));
let prova;

async function comBotao(botao, erro, executar) {
  botao.disabled = true;
  try {
    await executar();
  } catch (e) {
    escrever(erro, e.message);
  } finally {
    botao.disabled = false;
  }
}

elemento("lab-assinar").addEventListener("click", (evento) => {
  comBotao(evento.currentTarget, "lab-resultado-assinatura", async () => {
    prova = null;
    elemento("lab-integridade").disabled = true;
    escrever("lab-resultado-assinatura", "A gerar a chave de ensaio…");
    escrever("lab-hash", "");
    const chaves = await crypto.subtle.generateKey({
      name: "RSA-PSS", modulusLength: 2048, publicExponent: new Uint8Array([1, 0, 1]), hash: "SHA-256",
    }, false, ["sign", "verify"]);
    const mensagem = amostraAssinada(2500);
    const assinatura = await crypto.subtle.sign(pss, chaves.privateKey, mensagem);
    if (!await crypto.subtle.verify(pss, chaves.publicKey, assinatura, mensagem)) {
      throw new Error("A verificação da assinatura original falhou.");
    }
    const hash = await crypto.subtle.digest("SHA-256", mensagem);
    escrever("lab-hash", `SHA-256 · ${Array.from(new Uint8Array(hash), b => b.toString(16).padStart(2, "0")).join("")}`);
    escrever("lab-resultado-assinatura", "Assinatura válida · ordem de 25,00 EUR aceite pelo verificador local.");
    prova = { chave: chaves.publicKey, assinatura };
    elemento("lab-integridade").disabled = false;
  });
});

elemento("lab-integridade").addEventListener("click", (evento) => {
  comBotao(evento.currentTarget, "lab-resultado-assinatura", async () => {
    const { chave, assinatura } = prova;
    const valida = await crypto.subtle.verify(pss, chave, assinatura, amostraAssinada(3000));
    escrever("lab-resultado-assinatura", valida
      ? "Resultado inesperado · assinatura aceite." : "Assinatura inválida · ordem de 30,00 EUR rejeitada pelo verificador local.");
  });
});

elemento("lab-acesso").addEventListener("click", (evento) => {
  comBotao(evento.currentTarget, "lab-resultado-acesso", async () => {
    const resposta = await fetch("/api/v1/contas", { credentials: "omit", cache: "no-store" });
    escrever("lab-resultado-acesso", resposta.status === 401
      ? "HTTPS · HTTP 401 · a API exigiu um token JWT para consultar contas."
      : `Resultado inesperado na verificação de acesso · HTTP ${resposta.status}.`);
  });
});

async function obterJson(url, opcoes) {
  const resposta = await fetch(url, { ...opcoes, cache: "no-store" });
  const dados = await resposta.json();
  if (!resposta.ok) throw new Error(typeof dados.detail === "string" ? dados.detail : `HTTP ${resposta.status}`);
  return dados;
}

elemento("lab-form-xml").addEventListener("submit", (evento) => {
  evento.preventDefault();
  comBotao(evento.submitter, "lab-estado-xml", async () => {
    const pedido = { montante_centimos: centimos("lab-valor-xml"), contrato: elemento("lab-contrato").value };
    escrever("lab-json", JSON.stringify(pedido, null, 2));
    escrever("lab-xml-enviado", "—");
    escrever("lab-xml-resposta", "—");
    escrever("lab-estado-xml", "A contactar o parceiro Java…");
    const dados = await obterJson("/api/v1/laboratorio/interoperabilidade", {
      method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(pedido),
    });
    escrever("lab-xml-enviado", dados.enviado);
    escrever("lab-xml-resposta", dados.recebido);
    escrever("lab-estado-xml", `${dados.api} → ${dados.parceiro} · HTTP ${dados.http_parceiro} · ${dados.http_parceiro === 200 ? "contrato aceite" : "contrato recusado"}`);
  });
});

elemento("lab-bd-falha").addEventListener("change", (evento) => {
  escrever("lab-bd-us", evento.currentTarget.checked ? "US · queda simulada" : "Prefixo US");
});

elemento("lab-form-bd").addEventListener("submit", (evento) => {
  evento.preventDefault();
  comBotao(evento.submitter, "lab-resultado-bd", async () => {
    const conta = elemento("lab-conta").value;
    const regiao = conta.slice(0, 2);
    escrever("lab-tls", "");
    if (regiao === "US" && elemento("lab-bd-falha").checked) {
      escrever("lab-resultado-bd", `${conta} → db-america · consulta bloqueada pela queda simulada. O fragmento Europa continua consultável.`);
      return;
    }
    escrever("lab-resultado-bd", `A consultar o fragmento ${regiao}…`);
    const dados = await obterJson(`/api/v1/laboratorio/fragmentos/${regiao}`);
    escrever("lab-resultado-bd", `${conta} → ${dados.no} · saldo fictício ${euros(amostra[conta])}`);
    escrever("lab-tls", `Consulta real ao PostgreSQL · base ${dados.base} · ${dados.tls} · ${dados.validacao_certificado} · ${dados.tempo_ms} ms`);
  });
});

document.querySelector(".lab").inert = false;
