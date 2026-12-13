# Ensaios no laboratório Web

Os 37 testes unitários passaram. Os quatro percursos foram também verificados no Microsoft Edge, com as duas APIs e o banco Java activos no Docker.

| Aspecto | Resultado |
|---|---|
| Transacções distribuídas | A simulação confirmou uma ordem, abortou quando o saldo era insuficiente ou quando houve um voto NÃO, mostrou o bloqueio de uma ordem concorrente e recuperou a América depois de COMMIT. A repetição da chave preservou os saldos finais de 75,00 e 65,00 EUR. |
| Técnicas de segurança | O navegador verificou a assinatura RSA-PSS da ordem de 25,00 EUR. A mesma assinatura falhou na amostra de 30,00 EUR. A rota de contas respondeu HTTP 401 ao pedido sem JWT. |
| Interoperabilidade | A API Python enviou XML por HTTPS ao Java. O parceiro devolveu HTTP 200 para o contrato completo e HTTP 400 quando faltava a moeda. |
| Base de dados distribuída | As consultas chegaram a db-europa e db-america por TLS. Ao simular a queda da América, a interface recusou a consulta dessa amostra e continuou a consultar a Europa. |

Para repetir a verificação, execute o comando com o sistema activo e o Playwright instalado.

```sh
python testes/laboratorio_web.py --capturas docs/relatorio/capturas
```
