"""Executa o cenário 12 em dois projectos Compose no mesmo Docker Desktop."""
import argparse
import subprocess
from pathlib import Path

import cenarios


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("projecto_a")
    parser.add_argument("projecto_b")
    parser.add_argument("destino", type=Path)
    args = parser.parse_args()
    args.destino.mkdir(parents=True, exist_ok=False)

    def executar(*comando):
        # O cenário 12 só opera sobre api-1, api-2, coordenador e nfs.
        lado = "b" if "api-2" in comando else "a"
        projecto = args.projecto_b if lado == "b" else args.projecto_a
        cmd = ["docker", "compose", "-p", projecto, "-f", f"distribuido/pc-{lado}.yml",
               "--env-file", ".env", "--env-file", "distribuido/enderecos.env", *comando]
        return subprocess.check_output(cmd, cwd=cenarios.RAIZ, text=True, encoding="utf-8").strip()

    cenarios.EVID = args.destino
    ana = cenarios.cliente("ana", [cenarios.API1])
    transferencia = ana.transferir("EU-1001", "US-2001", "1.00")
    transferencia.raise_for_status()
    cenarios.CONTEXTO["tid_c01"] = transferencia.json()["id"]
    try:
        evidencia = cenarios.c12_dfs("127.0.0.1", executar)
    finally:
        executar("start", "nfs")
    evidencia.gravar()
    return 0 if evidencia.passou else 1


if __name__ == "__main__":
    raise SystemExit(main())
