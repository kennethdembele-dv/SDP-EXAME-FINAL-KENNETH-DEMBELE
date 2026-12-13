# Cifragem em repouso

O perfil `docker-compose.cifrado.yml` coloca as três bases PostgreSQL, o disco exportado
por NFS, os dados do banco parceiro e as três filas de auditoria numa montagem cifrada.
O volume cliente `dfs` continua a montar por NFSv4 a exportação servida pelo NFS-Ganesha.
A cifragem actua abaixo dos sistemas de ficheiros das aplicações.
Os logs de consola que o Docker retém ficam na área de dados do próprio motor. Para
abranger também esses logs, verifica com `docker info --format '{{.DockerRootDir}}'`
que essa área está num volume cifrado do anfitrião.

## Usar uma montagem LUKS no Linux

Usa um anfitrião Linux com Docker Engine, cliente NFS e uma montagem LUKS já desbloqueada.
Substitui `/mnt/globalscale-cifrado` pelo ponto de montagem real. A conta que executa o
script tem de conseguir criar directórios nesse ponto de montagem. Usa um ambiente de
demonstração novo, pois o perfil cria um projecto Compose separado, com volumes próprios.
Os dois projectos usam as mesmas portas e sub-redes. Pára o projecto normal antes de arrancar
o projecto cifrado, se o primeiro estiver activo nesse anfitrião.

```sh
python seguranca/gerar_materiais.py
bash scripts/compose-cifrado.sh /mnt/globalscale-cifrado config --quiet
bash scripts/compose-cifrado.sh /mnt/globalscale-cifrado up -d --build
bash scripts/compose-cifrado.sh /mnt/globalscale-cifrado ps
```

O script verifica se a pasta é um ponto de montagem associado a um dispositivo cifrado.
Uma pasta no disco normal ou um destino redireccionado para fora da montagem é recusado.

### Criar uma imagem de laboratório

Se precisares de uma montagem temporária, os comandos seguintes criam **uma nova imagem**
em ficheiro, com uma palavra-passe definida durante o ensaio. Executa-os numa máquina
Linux com `cryptsetup`, `mkfs.ext4` e permissões para criar e montar o dispositivo.

```sh
GS_LUKS_IMAGE=$(mktemp --suffix=.luks)
GS_LUKS_MOUNT=$(mktemp -d)
GS_LUKS_MAP="gs-$(basename "$GS_LUKS_IMAGE" .luks)"
truncate -s 2G "$GS_LUKS_IMAGE"
sudo cryptsetup luksFormat --type luks2 "$GS_LUKS_IMAGE"
sudo cryptsetup open "$GS_LUKS_IMAGE" "$GS_LUKS_MAP"
sudo mkfs.ext4 "/dev/mapper/$GS_LUKS_MAP"
sudo mount "/dev/mapper/$GS_LUKS_MAP" "$GS_LUKS_MOUNT"
sudo chown "$(id -u):$(id -g)" "$GS_LUKS_MOUNT"
bash scripts/compose-cifrado.sh "$GS_LUKS_MOUNT" up -d --build
```

## Guardar evidência da demonstração

1. Regista a montagem cifrada e a ligação de cada volume Docker ao directório nessa montagem.

   ```sh
   findmnt --mountpoint "$GS_LUKS_MOUNT" --output TARGET,SOURCE,FSTYPE
   sudo cryptsetup status "$GS_LUKS_MAP"
   docker volume ls --filter label=com.docker.compose.project=global-scale-cifrado
   docker volume inspect global-scale-cifrado_dados-europa global-scale-cifrado_nfs-exportacao
   ```

2. Com os contentores saudáveis, executa os cenários no projecto cifrado e regista
   a resposta da transferência e a leitura do extracto. Conserva as evidências originais antes
   de voltar a gerar resultados na pasta `evidencias/`.

   ```sh
   export GS_CIPHER_DIR="$GS_LUKS_MOUNT"
   export COMPOSE_PROJECT_NAME=global-scale-cifrado
   export COMPOSE_FILE=docker-compose.yml:docker-compose.cifrado.yml
   python testes/preparar_dados.py
   python testes/persistencia_cifrada.py gravar prova-luks.json
   ```

3. Pára o projecto antes de desmontar a unidade. Reabre a mesma imagem e confirma que a
   transferência e o extracto ainda estão disponíveis quando os contentores voltam a arrancar.

   ```sh
   bash scripts/compose-cifrado.sh "$GS_LUKS_MOUNT" down
   sudo umount "$GS_LUKS_MOUNT"
   sudo cryptsetup close "$GS_LUKS_MAP"
   sudo cryptsetup open "$GS_LUKS_IMAGE" "$GS_LUKS_MAP"
   sudo mount "/dev/mapper/$GS_LUKS_MAP" "$GS_LUKS_MOUNT"
   bash scripts/compose-cifrado.sh "$GS_LUKS_MOUNT" up -d
   python testes/persistencia_cifrada.py verificar prova-luks.json
   ```

## Docker Desktop em Windows

O perfil LUKS é destinado ao Linux. Em Windows, a cifragem do anfitrião pode ser demonstrada
com BitLocker se o disco virtual de dados do Docker Desktop estiver efectivamente no volume
protegido. Verifica o caminho real do disco nas definições do Docker Desktop, confirma o estado
com `Get-BitLockerVolume` e documenta a correspondência entre o disco virtual e a unidade cifrada.

O ensaio registado em [REVISAO.md](../evidencias/REVISAO.md) valida separadamente a configuração
dos volumes e o ciclo de cifragem e recuperação numa imagem LUKS em espaço de utilizador.

## Ensaio integrado em LUKS2

A revisão de 13 de Dezembro gravou dados da aplicação numa montagem ext4 sobre LUKS2 na máquina virtual Linux do Docker Desktop. Após fechar e reabrir a unidade, a API 2 recuperou a ordem, a referência do parceiro e o extracto com o mesmo SHA-256. [Montagem, volumes e resultados da verificação](../evidencias/validacao-20261213/101_luks_integrado.md).
