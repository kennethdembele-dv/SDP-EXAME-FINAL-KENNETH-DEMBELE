"""A API serve a interface Web (sem bases de dados: so ficheiros estaticos e rotas)."""
import importlib
import os
from concurrent.futures import ThreadPoolExecutor

from fastapi.testclient import TestClient


def _app():
    os.environ.update({"INSTANCIA": "api-1", "PORTA": "8001", "PG_SENHA_LEITURA": "x"})
    return importlib.import_module("api.main").app


def test_raiz_redirecciona_para_a_interface():
    r = TestClient(_app()).get("/", follow_redirects=False)
    assert r.status_code in (302, 307) and r.headers["location"] == "/app/"


def test_ficheiros_da_interface():
    c = TestClient(_app())
    pagina = c.get("/app/")
    assert pagina.status_code == 200 and "Global-Scale" in pagina.text and 'src="app.js"' in pagina.text
    assert c.get("/app/app.js").status_code == 200 and c.get("/app/app.css").status_code == 200
    assert pagina.headers["X-Instancia"] == "api-1"


def test_estado_do_sistema_exige_token():
    assert TestClient(_app()).get("/api/v1/sistema/estado").status_code == 401


def test_extractos_do_mesmo_segundo_sao_distintos_e_legiveis(tmp_path, monkeypatch):
    _app()
    api = importlib.import_module("api.main")
    monkeypatch.setattr(api.config, "DFS", tmp_path)
    monkeypatch.setattr(api.assinatura, "agora_utc", lambda: "2026-12-05T12:00:00Z")
    monkeypatch.setattr(api, "conta_autorizada", lambda *_: ("EU-1001", "ana", "EUR", 500))
    monkeypatch.setattr(api, "historico", lambda *_: {"movimentos": []})
    pedido = api.PedidoExtracto(conta="EU-1001")

    with ThreadPoolExecutor(max_workers=2) as executor:
        primeiro = executor.submit(api.gerar_extracto, pedido, None)
        segundo = executor.submit(api.gerar_extracto, pedido, None)
        nomes = {primeiro.result()["nome"], segundo.result()["nome"]}

    assert len(nomes) == 2
    assert {f.name for f in (tmp_path / "relatorios").iterdir()} == nomes
    for nome in nomes:
        assert b"EU-1001,ana,5.00,api-1" in api.ler_relatorio(nome, None).body

    legado = "EU-1001_20261119T010735Z_api-1.csv"
    (tmp_path / "relatorios" / legado).write_text("relatorio anterior", encoding="utf-8")
    assert api.ler_relatorio(legado, None).body == b"relatorio anterior"
