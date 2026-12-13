# Cenario 14: Cadastro regional e recuperação da preparação incerta

**Resultado: FALHOU** (8/9 verificacoes, 278.8 s, executado em 2026-12-13 15:36:39)

**Objectivo:** Verificar atomicidade do cadastro e recuperação após queda no intervalo crítico do 2PC.

## Procedimento executado

1. `15:32:00` Cadastrar o mesmo identificador em paralelo nas duas APIs e abrir um cliente na América
2. `15:32:40` Provisionar 50,00 EUR via SQL administrativo, exclusivamente neste ensaio
3. `15:32:46` Pausar após o PREPARE regional e antes de gravar PREPARADO; derrubar o coordenador

## Saldos (lidos directamente nos nos PostgreSQL)

| Conta | Antes |
|---|---:|
| EU-3006 | 50.00 |
| US-3001 | 0.00 |

## Estados HTTP do cadastro concorrente

```
[
  409,
  201
]
```

## Identidades e contas criadas

```
[
  {
    "utilizador": "ensaio-bf552e39.eu",
    "nome": "Cliente de ensaio",
    "regiao": "EU",
    "conta": "EU-3006",
    "moeda": "EUR",
    "saldo_centimos": 0
  },
  {
    "utilizador": "ensaio-bf552e39.us",
    "nome": "Cliente de ensaio",
    "regiao": "US",
    "conta": "US-3001",
    "moeda": "EUR",
    "saldo_centimos": 0
  }
]
```

## Estado observado imediatamente antes da queda

```
{
  "estado": "INICIADA",
  "decisao": null,
  "codigo_erro": null,
  "parceiro": "NAO_APLICAVEL",
  "participantes": {
    "europa": "A_PREPARAR",
    "america": "POR_PREPARAR"
  },
  "pg_prepared_xacts_europa": [
    "gs-0977f863-2ae9-4e89-9453-72ec13e57738-europa"
  ]
}
```

## Resposta ao pedido durante a queda

```
{
  "HTTP": 504
}
```

## Verificacoes

- [x] cadastro concorrente: um HTTP 201 e um HTTP 409
- [x] a região faz parte do login
- [x] EU: fragmento correcto, saldo zero e hash scrypt
- [x] US: fragmento correcto, saldo zero e hash scrypt
- [x] HTTP 422 para região inválida, sem devolver palavra-passe
- [x] login na API 1, sessão aceite pela API 2 e acesso só à própria conta
- [x] saldo de outro titular protegido
- [x] GID presente no PostgreSQL e sem decisão durável no coordenador
- [ ] FALHOU: o cenário percorreu todos os passos
