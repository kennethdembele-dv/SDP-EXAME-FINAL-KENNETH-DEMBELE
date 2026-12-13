"""Valida o cadastro e a queda entre PREPARE regional e PREPARADO no coordenador."""
import concurrent.futures
import secrets
import subprocess
import uuid

import httpx

from cenarios import (API1, API2, CA, EVID, RAIZ, Evidencia, esperar, esperar_saudavel,
                      estado_bd, movimentos, pausa, preparadas, psql, saldos)

CADASTRO = "/api/v1/autenticacao/cadastro"
TOKEN = "/api/v1/autenticacao/token"
TRANSFERENCIAS = "/api/v1/transferencias"


def cadastrar_e_testar(ev):
    nome = "ensaio-" + uuid.uuid4().hex[:8]
    senha = secrets.token_urlsafe(18)
    pedido = {"nome": "Cliente de ensaio", "utilizador": nome, "palavra_passe": senha, "regiao": "EU"}
    ev.passo("Cadastrar o mesmo identificador em paralelo nas duas APIs e abrir um cliente na América")
    with httpx.Client(verify=CA, timeout=40) as http, concurrent.futures.ThreadPoolExecutor(2) as executor:
        original = [executor.submit(http.post, api + CADASTRO, json=pedido) for api in (API1, API2)]
        respostas = [tarefa.result() for tarefa in original]
        ev.bloco("Estados HTTP do cadastro concorrente", [r.status_code for r in respostas])
        ev.verificar("cadastro concorrente: um HTTP 201 e um HTTP 409", sorted(r.status_code for r in respostas) == [201, 409])
        europa = next(r.json() for r in respostas if r.status_code == 201)
        r = http.post(API2 + CADASTRO, json=pedido | {"regiao": "US"})
        r.raise_for_status()
        america = r.json()
        ev.bloco("Identidades e contas criadas", [europa, america])
        ev.verificar("a região faz parte do login", europa["utilizador"] == nome + ".eu" and america["utilizador"] == nome + ".us")
        for cliente, no, porta in ((europa, "europa", 5433), (america, "america", 5434)):
            regiao, conta = cliente["regiao"], cliente["conta"]
            dados = psql(f"db-{no}", porta,
                         f"SELECT u.regiao, c.saldo_centimos, u.hash_palavra_passe LIKE 'scrypt$%' "
                         f"FROM utilizadores u JOIN contas c ON c.titular = u.id WHERE c.id = '{conta}'")
            ev.verificar(f"{regiao}: fragmento correcto, saldo zero e hash scrypt", dados == [[regiao, "0", "t"]])
        invalido = http.post(API1 + CADASTRO, json=pedido | {"regiao": "XX"})
        ev.verificar("HTTP 422 para região inválida, sem devolver palavra-passe",
                     invalido.status_code == 422 and senha not in invalido.text)
        login = http.post(API1 + TOKEN, json={"utilizador": europa["utilizador"], "palavra_passe": senha})
        login.raise_for_status()
        autorizacao = {"Authorization": "Bearer " + login.json()["access_token"]}
        contas = http.get(API2 + "/api/v1/contas", headers=autorizacao)
        contas.raise_for_status()
        ev.verificar("login na API 1, sessão aceite pela API 2 e acesso só à própria conta",
                     [c["id"] for c in contas.json()["contas"]] == [europa["conta"]])
        alheia = http.get(API2 + f"/api/v1/contas/{america['conta']}/saldo", headers=autorizacao)
        ev.verificar("saldo de outro titular protegido", alheia.status_code == 403)
    return europa["conta"], america["conta"], autorizacao


def testar_recuperacao(ev, origem, destino, autorizacao):
    ev.passo("Provisionar 50,00 EUR via SQL administrativo, exclusivamente neste ensaio")
    psql("db-europa", 5433, f"UPDATE contas SET saldo_centimos = 5000 WHERE id = '{origem}'")
    antes = saldos()
    ev.saldos("Antes", antes, [origem, destino])
    dados = {"conta_origem": origem, "conta_destino": destino, "montante": "1.25"}
    chave = "crash-prepare-" + uuid.uuid4().hex
    coordenador = subprocess.check_output(["docker", "compose", "ps", "-q", "coordenador"],
                                         cwd=RAIZ, text=True, timeout=60).strip()
    if not coordenador:
        raise RuntimeError("O contentor do coordenador do projecto de ensaio não está activo.")
    with httpx.Client(verify=CA, timeout=45) as http, concurrent.futures.ThreadPoolExecutor(1) as executor:
        ev.passo("Pausar após o PREPARE regional e antes de gravar PREPARADO; derrubar o coordenador")
        pausa("apos_prepare_europa", 60)
        envio = executor.submit(http.post, API1 + TRANSFERENCIAS, json=dados,
                                headers=autorizacao | {"Idempotency-Key": chave})
        def janela_critica():
            gids = psql("db-europa", 5433, "SELECT gid FROM pg_prepared_xacts WHERE gid LIKE 'gs-%'")
            for (gid,) in gids:
                tid = gid[3:39]
                estado = estado_bd(tid)
                if estado.get("participantes", {}).get("europa") == "A_PREPARAR":
                    return tid, gid, estado
            return None

        tid, gid, estado = esperar(janela_critica, 45, .2, "PREPARE antes da confirmação do voto")
        try:
            subprocess.run(["docker", "kill", coordenador], check=True, capture_output=True, timeout=120)
            ev.bloco("Estado observado imediatamente antes da queda",
                     estado | {"pg_prepared_xacts_europa": [gid]})
            ev.verificar("GID presente no PostgreSQL e sem decisão durável no coordenador", estado["decisao"] is None)
        finally:
            subprocess.run(["docker", "start", coordenador], check=True, capture_output=True, timeout=180)
        ev.bloco("Resposta ao pedido durante a queda", {"HTTP": envio.result().status_code})
        esperar_saudavel("coordenador", timeout=240)
        esperar(lambda: estado_bd(tid)["estado"] == "ABORTADA", 40, .5, "ABORTADA")
        depois = saldos()
        ev.saldos("Após recuperar", depois, [origem, destino])
        ev.bloco("Estado recuperado", estado_bd(tid) | {"pg_prepared_xacts": preparadas(), "movimentos": movimentos(tid)})
        ev.verificar("saldos intactos e nenhum movimento para a ordem abortada", antes == depois and not movimentos(tid))
        ev.verificar("pg_prepared_xacts vazio nos dois nós", not any(preparadas().values()))
        ev.passo("Transferir novamente das mesmas contas com uma nova chave")
        r = http.post(API2 + TRANSFERENCIAS, json=dados,
                      headers=autorizacao | {"Idempotency-Key": "seguinte-" + uuid.uuid4().hex})
        r.raise_for_status()
        seguinte = r.json()["id"]
        esperar(lambda: estado_bd(seguinte)["estado"] == "CONCLUIDA", 40, .5, "CONCLUIDA")
        final = saldos()
        ev.saldos("Após novo pedido", final, [origem, destino])
        ev.bloco("Movimentos e total final", {"movimentos": movimentos(seguinte),
                                             "total_inicial": sum(antes.values()), "total_final": sum(final.values())})
        ev.verificar("a conta aceita outra transferência, com um débito e um crédito",
                     final[origem] == antes[origem] - 125 and final[destino] == antes[destino] + 125
                     and len(movimentos(seguinte)) == 2)
        ev.verificar("total conservado após recuperação e nova transferência", sum(antes.values()) == sum(final.values()))


if __name__ == "__main__":
    EVID.mkdir(parents=True, exist_ok=True)
    evidencia = Evidencia(14, "cadastro_recuperacao", "Cadastro regional e recuperação da preparação incerta",
                          "Verificar atomicidade do cadastro e recuperação após queda no intervalo crítico do 2PC.")
    try:
        testar_recuperacao(evidencia, *cadastrar_e_testar(evidencia))
    except Exception:
        evidencia.verificar("o cenário percorreu todos os passos", False)
        raise
    finally:
        evidencia.gravar()
    raise SystemExit(0 if evidencia.passou else 1)
