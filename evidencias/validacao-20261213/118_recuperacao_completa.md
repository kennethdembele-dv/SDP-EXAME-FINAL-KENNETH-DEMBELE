# Continuação do ensaio de queda real do coordenador

O contentor foi reiniciado directamente depois de a chamada Docker Compose exceder o tempo de espera. Os estados e saldos foram consultados no PostgreSQL. A segunda ordem usou o JWT do mesmo cliente fictício emitido com os materiais deste ambiente de ensaio e uma chave de idempotência própria.

~~~json
{
  "ordem_interrompida": "0977f863-2ae9-4e89-9453-72ec13e57738",
  "estado_apos_reinicio": {
    "estado": "ABORTADA",
    "decisao": "ABORT",
    "codigo_erro": "RECUPERACAO",
    "parceiro": "NAO_APLICAVEL",
    "participantes": {
      "europa": "DESFEITO",
      "america": "DESFEITO"
    }
  },
  "saldos_originais_centimos": {
    "EU-3006": 5000,
    "US-3001": 0
  },
  "saldos_apos_aborto_centimos": {
    "EU-3006": 5000,
    "US-3001": 0
  },
  "pg_prepared_xacts_apos_aborto": {
    "europa": [],
    "america": []
  },
  "movimentos_ordem_abortada": [],
  "nova_ordem": "30e9e143-a78a-4479-9c6e-d510f5b55068",
  "saldos_apos_nova_ordem_centimos": {
    "EU-3006": 4875,
    "US-3001": 125
  },
  "movimentos_nova_ordem": [
    [
      "europa",
      "DEBITO",
      "EU-3006",
      125
    ],
    [
      "america",
      "CREDITO",
      "US-3001",
      125
    ]
  ],
  "total_antes_da_nova_ordem_centimos": 1190000,
  "total_final_centimos": 1190000
}
~~~
