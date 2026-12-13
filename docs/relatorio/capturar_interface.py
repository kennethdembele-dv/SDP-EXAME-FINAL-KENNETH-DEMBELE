"""Recolhe capturas e verifica a interface em Chromium (Edge), com serviços Docker activos.

Por omissão usa as portas do Compose local. GS_APIS e GS_COORD permitem escolher
o ambiente. --falhas suspende temporariamente o fragmento americano.
"""
import os
import secrets
import sys
import uuid
from pathlib import Path

import httpx
from playwright.sync_api import expect, sync_playwright

RAIZ = Path(__file__).resolve().parents[2]
CAPTURAS = Path(os.environ.get("GS_CAPTURAS", Path(__file__).with_name("capturas")))
sys.path.insert(0, str(RAIZ / "testes"))
from cenarios import API1, CA, compose, esperar, esperar_saudavel, pausa, psql


def foto(pagina, nome):
    destino = CAPTURAS / f"rev_{nome}.png"
    pagina.screenshot(path=str(destino), animations="disabled")
    print(destino.name, flush=True)


def mudar(pagina, vista):
    pagina.locator(f"#menu a[data-vista={vista}]").click()
    expect(pagina.locator(f"#v-{vista}")).to_be_visible()


def receber_conta(regiao, nome, utilizador, senha):
    r = httpx.post(API1 + "/api/v1/autenticacao/cadastro", verify=CA, timeout=50,
                   json=dict(nome=nome, utilizador=utilizador, palavra_passe=senha, regiao=regiao))
    r.raise_for_status()
    return r.json()["conta"]


def transferir(pagina, conta, montante):
    mudar(pagina, "transferir")
    pagina.locator("#t-destino").fill(conta)
    pagina.locator("#t-montante").fill(montante)
    pagina.locator("#b-nova-chave").click()
    pagina.locator("#b-transferir").click()


def main():
    CAPTURAS.mkdir(parents=True, exist_ok=True)
    erros = []
    sufixo = uuid.uuid4().hex[:5]
    utilizador = "mariana-" + sufixo
    senha = secrets.token_urlsafe(18)
    destino = receber_conta("US", "Lucas Pereira", "lucas-" + sufixo, senha)
    with sync_playwright() as p:
        navegador = p.chromium.launch(channel=os.environ.get("GS_NAVEGADOR", "msedge"))
        contexto = navegador.new_context(ignore_https_errors=True, viewport={"width": 1360, "height": 900},
                                         device_scale_factor=1, locale="pt-PT", timezone_id="Africa/Maputo")
        pg = contexto.new_page()
        pg.on("pageerror", lambda erro: erros.append(str(erro)))
        pg.goto(API1 + "/")
        expect(pg.locator("#form-entrada")).to_be_visible()
        foto(pg, "01_entrada")
        pg.locator("#b-cadastro").click()
        pg.locator("#cad-nome").fill("Mariana Costa")
        pg.locator("#cad-utilizador").fill(utilizador)
        foto(pg, "02_cadastro")
        pg.locator("#cad-senha").fill(senha)
        with pg.expect_response(lambda r: r.url.endswith("/autenticacao/cadastro") and r.request.method == "POST") as resposta:
            pg.locator("#cad-submit").click()
        assert resposta.value.status == 201, resposta.value.status
        origem = resposta.value.json()["conta"]
        expect(pg.locator("#e-cadastrado")).to_contain_text(origem)
        foto(pg, "03_cadastro_confirmado")
        expect(pg.locator("#e-utilizador")).to_have_value(utilizador + ".eu")
        pg.locator("#e-senha").fill(senha)
        pg.locator("#e-submit").click()
        expect(pg.locator("#p-contas")).to_contain_text(origem, timeout=20000)
        expect(pg.locator("#k-saldo")).to_contain_text("0,00")
        foto(pg, "04_painel")
        # O cadastro abre com saldo zero. O operador de laboratório provisiona fundos para a demonstração.
        psql("db-europa", 5433, f"UPDATE contas SET saldo_centimos=125000 WHERE id='{origem}'")
        pg.reload()
        expect(pg.locator("#k-saldo")).to_contain_text("250,00", timeout=20000)

        transferir(pg, destino, "125,50")
        expect(pg.locator("#t-linha")).to_contain_text("BP-", timeout=40000)
        foto(pg, "05_transferencia")
        pg.locator("#t-linha [data-detalhe]").click()
        pg.locator("#g-b-parceiro").click()
        expect(pg.locator("#g-parceiro pre")).to_be_visible()
        pg.locator("#g-b-auditoria").click()
        expect(pg.locator("#g-auditoria table")).to_be_visible()
        pg.locator(".gaveta-painel").screenshot(path=str(CAPTURAS / "rev_06_xml_auditoria.png"), animations="disabled")
        pg.keyboard.press("Escape")

        if "--falhas" in sys.argv:
            pausa("antes_commit_america", 45)
            transferir(pg, destino, "10,00")
            esperar(lambda: psql("db-europa", 5433, "SELECT saldo_centimos FROM contas WHERE id = '" + origem + "'") == [["111450"]],
                    30, .25, "débito aplicado antes do crédito")
            try:
                compose("stop", "db-america", timeout=35)
                mudar(pg, "transferencias")
                ordem = pg.locator("#m-tabela tbody tr").filter(has_text="10,00")
                expect(ordem.locator(".e-COMMIT_DECIDIDO")).to_be_visible(timeout=55000)
                foto(pg, "07_commit_pendente")
            finally:
                compose("start", "db-america")
            esperar_saudavel("db-america")
            expect(ordem.locator(".e-CONCLUIDA")).to_be_visible(timeout=90000)
            foto(pg, "08_commit_recuperado")

        mudar(pg, "relatorios")
        pg.locator("#r-conta").select_option(origem)
        pg.locator("#b-gerar").click()
        expect(pg.locator("#r-conteudo table").first).to_be_visible(timeout=45000)
        foto(pg, "09_extracto_dfs")
        mudar(pg, "sistema")
        expect(pg.locator("#s-topologia .no").first).to_be_visible()
        foto(pg, "10_sistema")

        movel = navegador.new_page(
            ignore_https_errors=True, viewport={"width": 390, "height": 844}, locale="pt-PT")
        movel.on("pageerror", lambda erro: erros.append(str(erro)))
        movel.goto(API1 + "/")
        movel.locator("#b-cadastro").click()
        expect(movel.locator("#cad-submit")).to_be_visible()
        assert movel.evaluate("document.documentElement.scrollWidth === innerWidth")
        foto(movel, "11_cadastro_movel")
        navegador.close()
    if erros:
        raise RuntimeError("Erros de JavaScript: " + " | ".join(erros))
    print("Capturas concluídas sem erros de JavaScript.", flush=True)


if __name__ == "__main__":
    main()
