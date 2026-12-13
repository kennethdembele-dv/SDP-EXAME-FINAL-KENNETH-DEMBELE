"""Servico emissor de tokens (no de autenticacao).

Verifica a palavra-passe no no regional onde o utilizador esta guardado e devolve um JWT
assinado com a chave privada RS256. E o unico servico que tem essa chave.
"""
import os
from contextlib import asynccontextmanager

import psycopg
from fastapi import FastAPI, HTTPException
from psycopg_pool import NullConnectionPool, PoolTimeout

from comum import bd, config, palavras_passe, servidor, tokens
from comum.credenciais import ClienteCadastrado, Credenciais, PedidoCadastro, proteger_validacao

CHAVE_PRIVADA = config.ler_segredo("jwt-privada.pem")
SENHA_LEITURA = os.environ["PG_SENHA_LEITURA"]

# Um pool por no regional: no maximo 3 ligacoes simultaneas, abertas por pedido (pool "nulo"),
# para a autenticacao voltar a funcionar logo que um no regresse de uma falha.
pools = {no: NullConnectionPool(bd.dsn_no(no, "gs_leitura", SENHA_LEITURA), max_size=3, timeout=10, open=False)
         for no in config.NOS}
pools_cadastro = {
    no: NullConnectionPool(bd.dsn_no(no, "gs_cadastro", os.environ["PG_SENHA_CADASTRO"]),
                           max_size=3, timeout=10, open=False)
    for no in config.NOS
}
SUFIXOS = {"EU": ".eu", "US": ".us"}

@asynccontextmanager
async def ciclo_de_vida(app):
    for p in (*pools.values(), *pools_cadastro.values()):
        p.open(wait=False)      # nao bloqueia o arranque se um no estiver em baixo
    yield
    for p in (*pools.values(), *pools_cadastro.values()):
        p.close()


app = FastAPI(title="Global-Scale: autenticacao", lifespan=ciclo_de_vida,
              description="Emissor de JWT RS256. As APIs validam os tokens com a chave publica.")


proteger_validacao(app)


@app.post("/api/v1/autenticacao/cadastro", status_code=201, response_model=ClienteCadastrado,
          responses={409: {"description": "Utilizador já cadastrado na região"},
                     503: {"description": "Fragmento indisponível ou capacidade esgotada"}})
def cadastrar(pedido: PedidoCadastro):
    """Cria a identidade e uma conta EUR com saldo inicial zero no mesmo fragmento."""
    no = config.PREFIXOS[pedido.regiao]
    utilizador = pedido.utilizador + SUFIXOS[pedido.regiao]
    try:
        with pools_cadastro[no].connection() as c:
            conta = c.execute("SELECT cadastrar_cliente(%s, %s, %s, %s)",
                              (utilizador, pedido.nome, pedido.regiao,
                               palavras_passe.gerar_hash(pedido.palavra_passe))).fetchone()[0]
    except psycopg.errors.UniqueViolation:
        raise HTTPException(409, "Este utilizador já está cadastrado nesta região. Entre com a sua conta.") from None
    except psycopg.errors.SequenceGeneratorLimitExceeded:
        raise HTTPException(503, "Capacidade de cadastro atingida nesta região.") from None
    except (PoolTimeout, psycopg.OperationalError):
        raise HTTPException(503, "O cadastro nesta região está temporariamente indisponível.") from None
    return ClienteCadastrado(utilizador=utilizador, nome=pedido.nome, regiao=pedido.regiao,
                             conta=conta, moeda=config.MOEDA, saldo_centimos=0)


def procurar(utilizador: str):
    """Procura o utilizador nos dois fragmentos. Devolve (linha, nos_indisponiveis)."""
    indisponiveis = []
    regiao = next((r for r, sufixo in SUFIXOS.items() if utilizador.endswith(sufixo)), None)
    nos = (config.PREFIXOS[regiao],) if regiao else config.NOS
    for no in nos:
        pool = pools[no]
        try:
            with pool.connection() as c:
                linha = c.execute("SELECT id, nome, regiao, hash_palavra_passe FROM utilizadores WHERE id = %s",
                                  (utilizador,)).fetchone()
        except (PoolTimeout, psycopg.OperationalError):   # no em baixo: tenta o outro
            indisponiveis.append(no)
            continue
        if linha:
            return linha, indisponiveis
    return None, indisponiveis


@app.post("/api/v1/autenticacao/token")
def emitir_token(cred: Credenciais):
    linha, indisponiveis = procurar(cred.utilizador.strip().lower())
    if linha is None:
        palavras_passe.verificar(cred.palavra_passe, palavras_passe.HASH_FICTICIO)  # mesmo tempo de resposta
        if indisponiveis:
            raise HTTPException(503, f"no(s) {', '.join(indisponiveis)} indisponivel(is); tente mais tarde")
        raise HTTPException(401, "utilizador ou palavra-passe errados")
    uid, nome, regiao, h = linha
    if not palavras_passe.verificar(cred.palavra_passe, h):
        raise HTTPException(401, "utilizador ou palavra-passe errados")
    token = tokens.emitir(CHAVE_PRIVADA, uid, nome, regiao)
    return {"access_token": token, "token_type": "bearer", "expires_in": config.JWT_VALIDADE_S,
            "utilizador": uid, "regiao": regiao}


@app.get("/saude")
def saude():
    return {"servico": "auth", "estado": "ok"}


if __name__ == "__main__":
    servidor.arrancar(app, "auth", 8000)
