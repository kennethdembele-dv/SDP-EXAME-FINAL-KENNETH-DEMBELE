# Recuperação de preparação com estado legado

O ensaio em PostgreSQL real reconstruiu o estado que uma versão anterior podia deixar no disco
entre PREPARE TRANSACTION e o registo PREPARADO. Usou-se SQL administrativo apenas nos volumes
isolados de validação; a resolução foi feita pelo coordenador em execução.

- Transferência: 994d367d-5504-4ca2-bc4a-819c4d75a1f4.
- GID observado em pg_prepared_xacts: gs-994d367d-5504-4ca2-bc4a-819c4d75a1f4-europa; proprietário gs_transaccoes.
- Estado inicial do participante Europa: POR_PREPARAR. Decisão inicial ausente.
- Resultado: ABORTADA, decisão ABORT, participante Europa DESFEITO.
- Saldo da conta EU-1002: 150000 cêntimos antes e 150000 depois.
- O GID deixou de constar em pg_prepared_xacts e a ordem ficou sem movimentos.
