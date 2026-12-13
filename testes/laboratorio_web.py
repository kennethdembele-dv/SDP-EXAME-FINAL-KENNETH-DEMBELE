"""Verifica os quatro ensaios no navegador, com o projecto a correr."""
from argparse import ArgumentParser
from pathlib import Path

from playwright.sync_api import expect, sync_playwright


def testar(pagina, capturas):
    def abrir(nome):
        pagina.locator(f"[data-ensaio={nome}]").click()

    def texto(seletor, valor):
        expect(pagina.locator(seletor)).to_contain_text(valor, timeout=40_000)

    def foto(nome):
        if capturas:
            pagina.screenshot(path=str(capturas / f"laboratorio_{nome}.png"), animations="disabled")

    def transaccao(cenario, valor="25"):
        pagina.locator("#lab-reset").click()
        pagina.locator("#lab-cenario").select_option(cenario)
        pagina.locator("#lab-montante").fill(valor)
        pagina.locator("#lab-iniciar").click()

    avancar = pagina.locator("#lab-avancar")
    transaccao("normal")
    for _ in range(3):
        avancar.click()
    texto("#lab-estado", "CONCLUIDA")
    texto("#lab-saldo-eu", "75,00")
    texto("#lab-saldo-us", "65,00")
    transaccao("normal", "101")
    avancar.click()
    texto("#lab-estado", "ABORTADA")
    texto("#lab-diario", "saldo insuficiente")
    transaccao("aborto")
    avancar.click()
    texto("#lab-estado", "ABORTADA")
    texto("#lab-saldo-eu", "100,00")
    texto("#lab-saldo-us", "40,00")
    transaccao("falha")
    avancar.click()
    pagina.locator("#lab-concorrente").click()
    texto("#lab-diario", "bloqueada")
    avancar.click()
    avancar.click()
    texto("#lab-estado", "COMMIT_DECIDIDO")
    texto("#lab-total", "crédito a confirmar")
    texto("#lab-saldo-us", "40,00")
    foto("2pc")
    avancar.click()
    pagina.locator("#lab-repetir").click()
    texto("#lab-estado", "CONCLUIDA")
    texto("#lab-saldo-eu", "75,00")
    texto("#lab-saldo-us", "65,00")
    texto("#lab-total", "140,00")
    texto("#lab-diario", "A mesma chave")
    print("2PC: confirmação, aborto, recuperação, concorrência e idempotência verificadas.")

    abrir("seguranca")
    pagina.locator("#lab-assinar").click()
    texto("#lab-resultado-assinatura", "Assinatura válida")
    texto("#lab-hash", "SHA-256")
    pagina.locator("#lab-integridade").click()
    texto("#lab-resultado-assinatura", "Assinatura inválida")
    pagina.locator("#lab-acesso").click()
    texto("#lab-resultado-acesso", "HTTP 401")
    foto("seguranca")
    print("Segurança: assinatura válida, alteração rejeitada e consulta protegida por JWT.")

    abrir("interoperabilidade")
    enviar = pagina.get_by_role("button", name="Enviar ao parceiro")
    enviar.click()
    texto("#lab-estado-xml", "HTTP 200")
    texto("#lab-xml-resposta", "VALIDADA")
    texto("#lab-xml-enviado", "<montanteCentimos>2500</montanteCentimos>")
    foto("xml")
    pagina.locator("#lab-contrato").select_option("sem_moeda")
    enviar.click()
    texto("#lab-estado-xml", "HTTP 400")
    texto("#lab-xml-resposta", "falta o campo moeda")
    print("Interoperabilidade: pedidos XML aceite e recusado pelo serviço Java real.")

    abrir("fragmentos")
    consultar = pagina.get_by_role("button", name="Consultar fragmento")
    pagina.locator("#lab-conta").select_option("US-9010")
    consultar.click()
    texto("#lab-resultado-bd", "US-9010 → db-america")
    texto("#lab-tls", "verify-full")
    pagina.locator("#lab-bd-falha").check()
    consultar.click()
    texto("#lab-resultado-bd", "consulta bloqueada")
    pagina.locator("#lab-conta").select_option("EU-9010")
    consultar.click()
    texto("#lab-resultado-bd", "EU-9010 → db-europa")
    texto("#lab-tls", "verify-full")
    foto("fragmentos")
    print("Sharding: roteamento, TLS real nos dois fragmentos e queda regional simulada.")


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="https://localhost:8001/")
    parser.add_argument("--capturas", type=Path)
    args = parser.parse_args()
    if args.capturas:
        args.capturas.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as playwright:
        navegador = playwright.chromium.launch(channel="msedge")
        pagina = navegador.new_page(ignore_https_errors=True, viewport={"width": 1360, "height": 970})
        erros = []
        pagina.on("pageerror", lambda erro: erros.append(str(erro)))
        pagina.goto(args.url, timeout=45_000)
        pagina.get_by_role("link", name="Abrir laboratório de demonstração").click(timeout=30_000)
        expect(pagina.get_by_role("heading", name="Laboratório de sistemas distribuídos")).to_be_visible()
        testar(pagina, args.capturas)
        assert not erros, erros
        navegador.close()


if __name__ == "__main__":
    main()
