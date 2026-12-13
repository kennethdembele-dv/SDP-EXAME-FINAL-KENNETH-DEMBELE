# Validação da revisão de 13 de Dezembro de 2026

Usou-se um clone Git local, projectos Docker de ensaio e materiais TLS gerados para cada instalação. As portas das APIs foram isoladas em 39001 e 39002 e as sub-redes foram alteradas apenas na configuração de teste, para coexistir com os outros projectos Docker. A instalação limpa tinha zero contas nos dois fragmentos, antes de se iniciarem os cenários.

| Verificação | Resultado observado | Evidência |
|---|---|---|
| Testes unitários | 37 passaram, incluindo três verificações de preparação incerta e registos legados | `python -m pytest testes/unitarios -q` |
| Cadastro concorrente | HTTP 201 e 409 para o mesmo utilizador. Clientes nas duas regiões com saldo zero e hash scrypt. JWT aceite pela outra instância. HTTP 403 na leitura de conta alheia | [Primeira etapa do cenário 14](14_cadastro_recuperacao.md) |
| Queda abrupta do coordenador | GID preparado no PostgreSQL enquanto o registo central permanecia A_PREPARAR. Após reiniciar, ABORTADA, saldos intactos e pg_prepared_xacts vazio. A mesma conta voltou a transferir com um débito e um crédito | [Log do coordenador](117_recuperacao_coordenador.log) · [Consultas após reiniciar](118_recuperacao_completa.md) |
| Compatibilidade dos registos antigos | Uma preparação persistente com registo POR_PREPARAR foi desfeita pelo coordenador. Saldo e movimentos intactos | [Preparação legada](116_residuo_2pc.md) |
| Identidade do cliente junto do banco Java | Sete verificações passaram. Certificados válidos autorizam apenas as operações da identidade reconhecida | [Resultado mTLS](115_mtls.md) |
| Interface Web | Entrada e cadastro no Edge, confirmação no painel, uma transferência concluída e a recuperação de outra após a paragem do nó América | [Capturas](../../docs/relatorio/capturas/) |
| Cifragem em repouso | Após fechar e reabrir LUKS2, a API 2 recuperou a transferência de 1,25 EUR, a referência BP-000001 e o mesmo CSV | [Ensaio integrado](101_luks_integrado.md) |
| DFS concorrente | Onze verificações na instalação de 5 de Dezembro, com escrita e leitura concorrentes em dois projectos Docker no mesmo computador | [Cenário NFS](../windows-20261205/12_dfs_nfs.md) |

O Docker Compose excedeu o tempo de espera ao iniciar o coordenador na primeira etapa do cenário 14. O contentor foi iniciado directamente e o ensaio prosseguiu com consultas aos dois PostgreSQL. O total medido imediatamente antes e depois da nova ordem foi de **11 900,00 EUR**.

Os cenários de Novembro e a revisão de 5 de Dezembro permanecem nas respectivas pastas. O ensaio em dois computadores físicos e a medição NTP em ambos exigem os anfitriões do laboratório, conforme o [roteiro de defesa](../../docs/DOIS_COMPUTADORES.md).

Num segundo clone limpo do código de entrega, o gerador criou novos materiais locais, os 37 testes unitários voltaram a passar e a reexportação OpenAPI coincidiu com os ficheiros versionados.
