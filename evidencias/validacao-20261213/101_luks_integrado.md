# Persistência da aplicação em LUKS2

Ensaio de 13 de Dezembro de 2026 na máquina Linux do Docker Desktop em Windows.
O perfil cifrado usou oito directórios numa montagem ext4 sobre LUKS2.
A aplicação gravou uma transferência e um extracto no NFS. Pararam-se os nove contentores, fechou-se o dispositivo e o teste confirmou o estado inactive. O dispositivo foi reaberto antes de voltar a iniciar os serviços.

O arranque inicial do contentor que mantém a montagem excedeu o tempo limite do comando. A montagem foi confirmada pelo Docker e os serviços voltaram a ficar disponíveis.
A API 2 recuperou a mesma transferência, a referência do parceiro e o CSV com o mesmo SHA-256.

## Montagem reaberta

~~~text
/dev/dm-1 ext4 /audit-luks
/dev/mapper/gs-entrega-20261213-luks-hczkbrml is active and is in use.
  type:    LUKS2
  cipher:  aes-xts-plain64
  keysize: 512 [bits]
  key location: keyring
  device:  /dev/loop1
  loop:    /image/disposable.luks
  sector size:  4096 [bytes]
  offset:  32768 [512-byte units] (16777216 [bytes])
  size:    2064384 [512-byte units] (1056964608 [bytes])
  mode:    read/write
dados-europa => /var/lib/docker/volumes/gs-entrega-20261213-luks-mount/_data/dados-europa
dados-america => /var/lib/docker/volumes/gs-entrega-20261213-luks-mount/_data/dados-america
dados-coordenador => /var/lib/docker/volumes/gs-entrega-20261213-luks-mount/_data/dados-coordenador
dados-parceiro => /var/lib/docker/volumes/gs-entrega-20261213-luks-mount/_data/dados-parceiro
nfs-exportacao => /var/lib/docker/volumes/gs-entrega-20261213-luks-mount/_data/nfs-exportacao
espera-api-1 => /var/lib/docker/volumes/gs-entrega-20261213-luks-mount/_data/espera-api-1
espera-api-2 => /var/lib/docker/volumes/gs-entrega-20261213-luks-mount/_data/espera-api-2
espera-coordenador => /var/lib/docker/volumes/gs-entrega-20261213-luks-mount/_data/espera-coordenador
~~~

## Antes do fecho

~~~json
{
  "id": "a9c6ba6d-5972-4ed4-bc5e-d789ce7f9faf",
  "estado": "CONCLUIDA",
  "montante": "1.25",
  "parceiro": "BP-000001",
  "extracto": "EU-1001_20261213T134942Z_f5cb9199e627404ba5bb9664feb67e60_api-1.csv",
  "lido_por": "api-2",
  "sha256_csv": "de2346df3b576132d27ab351500c16488bcc07726b0394ade563a3e029198cc7"
}
~~~

## Depois da reabertura

~~~json
{
  "id": "a9c6ba6d-5972-4ed4-bc5e-d789ce7f9faf",
  "estado": "CONCLUIDA",
  "montante": "1.25",
  "parceiro": "BP-000001",
  "extracto": "EU-1001_20261213T134942Z_f5cb9199e627404ba5bb9664feb67e60_api-1.csv",
  "lido_por": "api-2",
  "sha256_csv": "de2346df3b576132d27ab351500c16488bcc07726b0394ade563a3e029198cc7"
}
~~~

## Representação do CSV

O SHA-256 comparado antes e depois refere-se aos bytes devolvidos por HTTPS pela API 2. O ficheiro no NFS usa terminações CRLF e a leitura textual da API converte-as em LF. A leitura textual a partir do contentor da API 2 reproduziu o SHA-256 medido por HTTPS. A consulta directa ao PostgreSQL também confirmou CONCLUIDA, 125 cêntimos e BP-000001.
