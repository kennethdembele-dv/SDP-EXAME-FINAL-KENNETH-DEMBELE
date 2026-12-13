#!/usr/bin/env bash
set -euo pipefail

if (( $# < 2 )); then
    printf 'Uso: bash scripts/compose-cifrado.sh <montagem LUKS> <comando Compose> [argumentos]\n' >&2
    exit 2
fi

GS_CIPHER_DIR=$(realpath -e -- "$1")
shift

if ! origem=$(findmnt --noheadings --mountpoint "$GS_CIPHER_DIR" --output SOURCE) ||
   [[ ! -b "$origem" ]] ||
   [[ $(lsblk --nodeps --noheadings --raw --output TYPE "$origem") != crypt ]]; then
    printf 'A pasta %s deve ser um ponto de montagem de um dispositivo cifrado.\n' "$GS_CIPHER_DIR" >&2
    exit 1
fi

# Uma pasta já existente nao pode encaminhar dados para outro sistema de ficheiros.
for volume in dados-europa dados-america dados-coordenador dados-parceiro \
              nfs-exportacao espera-api-1 espera-api-2 espera-coordenador; do
    destino="$GS_CIPHER_DIR/$volume"
    if [[ -L "$destino" ]] || mountpoint -q -- "$destino"; then
        printf 'O destino %s deve ser um directorio na montagem cifrada.\n' "$destino" >&2
        exit 1
    fi
    mkdir -p -- "$destino"
done

printf 'Armazenamento cifrado detectado: %s em %s\n' "$origem" "$GS_CIPHER_DIR"
export GS_CIPHER_DIR
raiz=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
cd -- "$raiz"
exec docker compose -p global-scale-cifrado -f docker-compose.yml -f docker-compose.cifrado.yml "$@"
