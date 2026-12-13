"""Grava e verifica uma transferência e um extracto antes/depois de reabrir o disco cifrado."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import uuid

from cenarios import API2, cliente, esperar


def prova(cliente_api, tid, nome):
    detalhes = esperar(
        lambda: (r := cliente_api.pedido("GET", f"/api/v1/transferencias/{tid}")).is_success
        and (t := r.json())["estado"] == "CONCLUIDA" and t["parceiro"]["estado"] == "CONFIRMADA" and t,
        timeout=45, descricao="transferência concluída e confirmada pelo parceiro",
    )
    parceiro = cliente_api.pedido("GET", f"/api/v1/parceiro/transferencias/{tid}")
    parceiro.raise_for_status()
    extracto = cliente_api.pedido("GET", "/api/v1/relatorios/" + nome)
    extracto.raise_for_status()
    assert extracto.headers["X-Lido-Por"] == "api-2"
    assert parceiro.json()["registo"]["referenciaParceiro"] == detalhes["parceiro"]["referencia"]
    assert "EU-1001" in extracto.text and "DEBITO" in extracto.text
    return {"id": tid, "estado": detalhes["estado"], "montante": detalhes["montante"],
            "parceiro": parceiro.json()["registo"]["referenciaParceiro"], "extracto": nome,
            "lido_por": extracto.headers["X-Lido-Por"], "sha256_csv": sha256(extracto.content).hexdigest()}


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("etapa", choices=["gravar", "verificar"])
    parser.add_argument("registo", type=Path)
    args = parser.parse_args()
    leitura = cliente("ana", apis=[API2])
    if args.etapa == "gravar":
        escrita = cliente("ana")
        operacao = escrita.transferir("EU-1001", "US-2001", "1.25", chave="luks-" + uuid.uuid4().hex)
        operacao.raise_for_status()
        tid = operacao.json()["id"]
        esperar(lambda: escrita.pedido("GET", f"/api/v1/transferencias/{tid}").json()["estado"] == "CONCLUIDA",
                timeout=45, descricao="conclusão antes de gerar o extracto")
        extracto = escrita.pedido("POST", "/api/v1/relatorios/extracto", json={"conta": "EU-1001"})
        extracto.raise_for_status()
        observacao = prova(leitura, tid, extracto.json()["nome"])
        args.registo.write_text(json.dumps(observacao, indent=2) + "\n", encoding="utf-8")
    else:
        anterior = json.loads(args.registo.read_text(encoding="utf-8"))
        observacao = prova(leitura, anterior["id"], anterior["extracto"])
        assert observacao == anterior, (anterior, observacao)
    print(json.dumps(observacao, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
