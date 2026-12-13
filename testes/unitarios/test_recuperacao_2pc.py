import asyncio
import importlib
import uuid
from contextlib import asynccontextmanager
from unittest.mock import AsyncMock

import pytest


@pytest.fixture
def protocolo(monkeypatch):
    monkeypatch.setenv("PG_SENHA_TRANSACCOES", "teste")
    monkeypatch.setenv("PG_SENHA_COORDENADOR", "teste")
    tpc = importlib.import_module("coordenador.dois_fases")
    monkeypatch.setattr(tpc, "evento", AsyncMock())
    monkeypatch.setattr(tpc, "estado_participante", AsyncMock())
    return tpc


class Ligacao:
    def __init__(self):
        self.comandos = []

    @asynccontextmanager
    async def connection(self):
        yield self

    async def execute(self, comando, parametros=None):
        self.comandos.append(comando if isinstance(comando, str) else comando.as_string())
        return self

    async def fetchone(self):
        return (1,)


def test_regista_preparacao_antes_de_enviar_prepare(protocolo, monkeypatch):
    regional = Ligacao()
    monkeypatch.setitem(protocolo.pools_preparar, "europa", regional)
    tid = uuid.uuid4()

    async def queda(nome, _tid):
        if nome == "apos_prepare_europa":
            assert regional.comandos[-1].startswith("PREPARE TRANSACTION")
            protocolo.estado_participante.assert_awaited_once_with(tid, "europa", "A_PREPARAR")
            raise SystemExit(137)

    async def registar(_tid, _no, estado):
        assert estado == "A_PREPARAR"
        assert not any(c.startswith("PREPARE TRANSACTION") for c in regional.comandos)

    monkeypatch.setattr(protocolo, "ponto", queda)
    protocolo.estado_participante.side_effect = registar
    with pytest.raises(SystemExit):
        asyncio.run(protocolo.preparar("europa", {"id": tid}, []))


@pytest.mark.parametrize("estado", ["A_PREPARAR", "POR_PREPARAR"])
def test_aborto_consulta_e_liberta_preparacao_incerta(protocolo, monkeypatch, estado):
    regional = Ligacao()
    monkeypatch.setitem(protocolo.pools_decidir, "europa", regional)
    tid = uuid.uuid4()
    gid = protocolo.gid_de(tid, "europa")
    assert asyncio.run(protocolo._aplicar_no(tid, "ABORT", {"no": "europa", "gid": gid, "estado": estado}))
    assert "pg_advisory_lock" in regional.comandos[0]
    assert "pg_prepared_xacts" in regional.comandos[1]
    assert regional.comandos[2] == f"ROLLBACK PREPARED '{gid}'"
    protocolo.estado_participante.assert_awaited_once_with(tid, "europa", "DESFEITO")
