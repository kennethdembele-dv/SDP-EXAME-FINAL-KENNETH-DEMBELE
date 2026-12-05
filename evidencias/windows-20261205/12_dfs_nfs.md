# Cenario 12: Escrita e leitura dos ficheiros partilhados (NFS)

**Resultado: PASSOU** (11/11 verificacoes, 38.4 s, executado em 2026-12-05 22:28:00)

**Objectivo:** api-1 escreve um relatorio no NFS e api-2 le-o; os eventos de auditoria de varios servicos ficam no mesmo DFS; com o NFS em baixo os eventos ficam em espera e sao publicados depois.

**Dois computadores:** Com dois PCs, o servidor NFS esta no PC A e o api-2 do PC B monta-o pela rede.

## Procedimento executado

1. `22:27:26` api-1: POST /api/v1/relatorios/extracto (EU-1001)
2. `22:27:26` api-2: GET /api/v1/relatorios/EU-1001_20261205T202726Z_17a086ff1faf47599eebf2e7f9617b46_api-1.csv
3. `22:27:28` Dois pedidos simultaneos de extracto da mesma conta pela api-1
4. `22:27:30` api-2 le os extractos em paralelo e valida o CSV completo
5. `22:27:32` Falha do DFS: docker compose stop nfs; nova transferencia
6. `22:27:47` docker compose start nfs; esperar que os eventos sejam publicados

## Montagens de /mnt/dfs (/proc/mounts)

```
api-1: :/dfs /mnt/dfs nfs4 rw,relatime,vers=4.0,rsize=1048576,wsize=1048576,namlen=255,soft,fatal_neterrors=none,proto=tcp,timeo=50,retrans=2,sec=sys,clientaddr=127.0.0.1,local_lock=none,addr=127.0.0.1 0 0
api-2: :/dfs /mnt/dfs nfs4 rw,relatime,vers=4.0,rsize=1048576,wsize=1048576,namlen=255,soft,fatal_neterrors=none,proto=tcp,timeo=50,retrans=2,sec=sys,clientaddr=127.0.0.1,local_lock=none,addr=127.0.0.1 0 0
coordenador: :/dfs /mnt/dfs nfs4 rw,relatime,vers=4.0,rsize=1048576,wsize=1048576,namlen=255,soft,fatal_neterrors=none,proto=tcp,timeo=50,retrans=2,sec=sys,clientaddr=127.0.0.1,local_lock=none,addr=127.0.0.1 0 0
```

## Relatorio escrito por api-1 e lido por api-2

```
{'nome': 'EU-1001_20261205T202726Z_17a086ff1faf47599eebf2e7f9617b46_api-1.csv', 'caminho_dfs': '/mnt/dfs/relatorios/EU-1001_20261205T202726Z_17a086ff1faf47599eebf2e7f9617b46_api-1.csv', 'escrito_por': 'api-1', 'movimentos': 1}

lido por api-2:
conta,titular,saldo_actual,gerado_por
EU-1001,ana,4999.00,api-1

data,tipo,montante,saldo_apos,contraparte,transferencia_id
2026-12-05T20:27:19.572243+00:00,DEBITO,1.00,4999.00,US-2001,92efdd0b-f848-456d-b4d5-0fd40d29c011


No disco do servidor NFS:
total 4
-rw-r--r-- 1 root root 227 Dec  5 20:27 EU-1001_20261205T202726Z_17a086ff1faf47599eebf2e7f9617b46_api-1.csv
```

## Resultado de gravacao e leitura concorrentes

```
{
  "escritas": [
    201,
    201
  ],
  "nomes": [
    "EU-1001_20261205T202729Z_3b79063e64bc4a55b73cf985bbda2fac_api-1.csv",
    "EU-1001_20261205T202729Z_03c33318400449318f92a43febcef962_api-1.csv"
  ],
  "leituras": [
    200,
    200
  ],
  "lido_por": [
    "api-2",
    "api-2"
  ],
  "csv": [
    "conta,titular,saldo_actual,gerado_por\nEU-1001,ana,4999.00,api-1\n\ndata,tipo,montante,saldo_apos,contraparte,transferencia_id\n2026-12-05T20:27:19.572243+00:00,DEBITO,1.00,4999.00,US-2001,92efdd0b-f848-456d-b4d5-0fd40d29c011\n",
    "conta,titular,saldo_actual,gerado_por\nEU-1001,ana,4999.00,api-1\n\ndata,tipo,montante,saldo_apos,contraparte,transferencia_id\n2026-12-05T20:27:19.572243+00:00,DEBITO,1.00,4999.00,US-2001,92efdd0b-f848-456d-b4d5-0fd40d29c011\n"
  ],
  "sha256_http": [
    "f098e9802a5777252c9f300bb93da8407a000e30603f3bb9f7a6447cd64b4d14",
    "f098e9802a5777252c9f300bb93da8407a000e30603f3bb9f7a6447cd64b4d14"
  ]
}
```

## Auditoria da transferencia do cenario 1, lida por api-2

```
2026-12-05T20:27:19.441+00:00  coordenador  INICIADA               REGISTADA  (2026-12-05/20261205T202719441835Z_92efdd0b-f848-456d-b4d5-0fd40d29c011_coordenador_INICIADA_8c9cc5.json)
2026-12-05T20:27:19.768+00:00  coordenador  PREPARADO              europa: PREPARE TRANSACTION 'gs-92efdd0b-f848-456d-b4d5-0fd4  (2026-12-05/20261205T202719768590Z_92efdd0b-f848-456d-b4d5-0fd40d29c011_coordenador_PREPARADO_528634.json)
2026-12-05T20:27:20.220+00:00  coordenador  PREPARADO              america: PREPARE TRANSACTION 'gs-92efdd0b-f848-456d-b4d5-0fd  (2026-12-05/20261205T202720220857Z_92efdd0b-f848-456d-b4d5-0fd40d29c011_coordenador_PREPARADO_732b37.json)
2026-12-05T20:27:20.444+00:00  coordenador  DECISAO_COMMIT         COMMIT  (2026-12-05/20261205T202720444066Z_92efdd0b-f848-456d-b4d5-0fd40d29c011_coordenador_DECISAO_COMMIT_47e6e5.json)
2026-12-05T20:27:20.925+00:00  coordenador  CONFIRMADO             europa: COMMIT PREPARED 'gs-92efdd0b-f848-456d-b4d5-0fd40d29  (2026-12-05/20261205T202720925789Z_92efdd0b-f848-456d-b4d5-0fd40d29c011_coordenador_CONFIRMADO_ad7bda.json)
2026-12-05T20:27:20.996+00:00  coordenador  CONFIRMADO             america: COMMIT PREPARED 'gs-92efdd0b-f848-456d-b4d5-0fd40d2  (2026-12-05/20261205T202720996436Z_92efdd0b-f848-456d-b4d5-0fd40d29c011_coordenador_CONFIRMADO_005e66.json)
2026-12-05T20:27:21.276+00:00  coordenador  CONCLUIDA              decisao aplicada em todos os participantes  (2026-12-05/20261205T202721276030Z_92efdd0b-f848-456d-b4d5-0fd40d29c011_coordenador_CONCLUIDA_abd9e8.json)
2026-12-05T20:27:21.934+00:00  api-1        ORDEM_ENVIADA          CONCLUIDA  (2026-12-05/20261205T202721934351Z_92efdd0b-f848-456d-b4d5-0fd40d29c011_api-1_ORDEM_ENVIADA_7d8bdf.json)
2026-12-05T20:27:25.474+00:00  coordenador  PARCEIRO_CONFIRMOU     referencia BP-000001 (HTTP 201)  (2026-12-05/20261205T202725474147Z_92efdd0b-f848-456d-b4d5-0fd40d29c011_coordenador_PARCEIRO_CONFIRMOU_47d7e8.json)
```

## Ficheiros de auditoria no servidor NFS (um ficheiro por evento)

```
ficheiros: 9
temporarios: 0
api-1: 1
api-2: 0
coordenador: 8
```

## Eventos da transferencia feita com o NFS em baixo, ja no DFS

```
20261205T202734816993Z_c58361b4-b9d2-4ffc-bf39-c15b9095e023_coordenador_INICIADA_947a18.json
20261205T202735569829Z_c58361b4-b9d2-4ffc-bf39-c15b9095e023_coordenador_PREPARADO_7eecc4.json
20261205T202736844611Z_c58361b4-b9d2-4ffc-bf39-c15b9095e023_coordenador_PREPARADO_311c75.json
20261205T202738717058Z_c58361b4-b9d2-4ffc-bf39-c15b9095e023_coordenador_DECISAO_COMMIT_393ddb.json
20261205T202739841318Z_c58361b4-b9d2-4ffc-bf39-c15b9095e023_coordenador_CONFIRMADO_194505.json
20261205T202740247950Z_c58361b4-b9d2-4ffc-bf39-c15b9095e023_coordenador_CONFIRMADO_eb3d79.json
20261205T202741476992Z_c58361b4-b9d2-4ffc-bf39-c15b9095e023_coordenador_CONCLUIDA_420f0a.json
20261205T202741957968Z_c58361b4-b9d2-4ffc-bf39-c15b9095e023_api-1_ORDEM_ENVIADA_98a01e.json
20261205T202743178808Z_c58361b4-b9d2-4ffc-bf39-c15b9095e023_coordenador_PARCEIRO_CONFIRMOU_277b31.json
```

## Verificacoes

- [x] os tres servicos montam 127.0.0.1:/dfs em /mnt/dfs por nfs4
- [x] escrito por api-1 e lido por api-2 (transparencia de localizacao)
- [x] o ficheiro esta no disco do servidor NFS
- [x] os dois pedidos simultaneos pela api-1 criam nomes distintos
- [x] a api-2 le os dois CSV completos e iguais
- [x] eventos escritos por servicos diferentes (api-1 e coordenador) no mesmo DFS
- [x] cada evento tem id da transferencia, data UTC, servico e resultado
- [x] nenhum ficheiro incompleto (.tmp) no DFS
- [x] com o NFS em baixo a transferencia conclui (HTTP 201)
- [x] eventos guardados na pasta de espera local do coordenador (8)
- [x] os eventos foram publicados no DFS depois de o NFS voltar
