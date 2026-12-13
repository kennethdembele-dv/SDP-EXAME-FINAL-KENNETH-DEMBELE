"""Carrega dados fictícios para os cenários históricos num projecto Docker de laboratório."""
import subprocess
from pathlib import Path


RAIZ = Path(__file__).resolve().parents[1]


if __name__ == "__main__":
    for regiao, porta in (("europa", "5433"), ("america", "5434")):
        dados = Path(__file__).with_name(f"dados-{regiao}.sql").read_bytes()
        subprocess.run(["docker", "compose", "exec", "-T", f"db-{regiao}", "psql", "-U", "postgres",
                        "-p", porta, "-d", "globalscale", "-v", "ON_ERROR_STOP=1"],
                       input=dados, cwd=RAIZ, check=True)
