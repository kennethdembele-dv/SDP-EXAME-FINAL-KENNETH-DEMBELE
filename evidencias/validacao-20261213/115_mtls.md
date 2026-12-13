# Validação da identidade TLS do cliente no serviço Java

Ensaio de 13 de Dezembro de 2026, contra o contentor real do banco parceiro.
Consultou-se um UUID inexistente e enviou-se XML sem os campos obrigatórios. Os casos autorizados chegaram à validação do recurso ou do documento.

| Identidade TLS | Operação | HTTP observado | HTTP esperado |
|---|---|---|---|
| sem certificado | GET | 403 | 403 |
| sem certificado | POST | 403 | 403 |
| auth | GET | 403 | 403 |
| api-1 | GET | 404 | 404 |
| api-2 | GET | 404 | 404 |
| api-2 | POST | 403 | 403 |
| coordenador | POST | 400 | 400 |
