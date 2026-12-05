# Verificações da revisão

Registo de 5 de Dezembro de 2026. Os ficheiros numerados e as capturas do relatório
correspondem ao ensaio original de 19 de Novembro de 2026.

## Extractos concorrentes

- `python -m pytest testes/unitarios -q`: **34 testes passaram**.
- Num ensaio controlado com os endpoints REST das duas instâncias, um JWT válido e um
  directório temporário partilhado, foram enviados dois pedidos de extracto de EU-1001
  para a api-1 com a mesma hora. Ambos devolveram HTTP 201 com nomes distintos.
- Dois pedidos simultâneos à api-2 devolveram HTTP 200, o cabeçalho `X-Lido-Por: api-2`
  e os dois CSV completos. O teste unitário confirma também a leitura do formato anterior.

```text
HTTP escrita: 201, 201
EU-1001_20261205T120000Z_bb4717e5399f4c60a2c586fd35f72ca4_api-1.csv
EU-1001_20261205T120000Z_c07b515f0be64dbcaf1eecb42dc1efda_api-1.csv
HTTP leitura: 200, 200
Instância de leitura: api-2, api-2
Linha de dados dos dois CSV: EU-1001,ana,5.00,api-1
```

O cenário 12 foi ampliado para verificar este fluxo sobre a montagem NFS do Docker.
O ensaio dos endpoints desta revisão usou um sistema de ficheiros local e valores de conta
controlados.

## Rede, PostgreSQL e hora

Os três nós PostgreSQL arrancaram e ficaram saudáveis em Docker. A partir de db-europa,
o cliente PostgreSQL ligou aos dois fragmentos por nome e com `sslmode=verify-full`.

```text
db-europa UTC: 2026-12-05T19:14:40Z
db-america UTC: 2026-12-05T19:14:40Z
Endereço     | TLS | Versão | Saldo inicial em cêntimos
172.30.2.10  | t   | TLSv1.3 | 680000
172.30.2.11  | t   | TLSv1.3 | 380000
```

O total dos dados iniciais foi de 10 600,00 EUR. As duas leituras de hora registam o
comportamento dos contentores no mesmo anfitrião. O roteiro explica como confirmar
o serviço de sincronização no anfitrião durante a apresentação.

## Cifragem em repouso

O Compose validou o cenário local, as duas configurações do ensaio distribuído e o
perfil de cifragem. A configuração resultante aponta oito volumes persistentes para
subdirectórios da montagem. O cliente `dfs` conserva a montagem NFSv4. O script
recusou o directório normal da área de trabalho como montagem cifrada.

O teste de cifragem usou uma imagem LUKS de 2 MiB, com um CSV de demonstração e um
marcador conhecido. O `qemu-img` executou a cifragem e a descifragem em espaço de utilizador.

```text
qemu-img 10.0.13
Formato: LUKS
Cifrado: sim
Algoritmo: AES-256-XTS
Chave errada: recusada ao tentar descifrar os dados
Marcador em claro na imagem cifrada: ausente
Comparação entre a imagem de origem e a recuperação: ficheiros idênticos
SHA-256 de ambos: 1ed53efde44a111a7e7ee24f953f15fbcf247b00ded6c93fd89fc9e00c60efc5
```

## Âmbito da integração

O servidor NFS-Ganesha iniciou em Docker. A montagem do volume NFSv4 pelo cliente
gerido devolveu `no such device`. O arranque dos nove contentores também encontrou
o limite de espaço do ambiente de execução. A validação integrada do cenário 12
revisto e da aplicação completa sobre a montagem LUKS requer um anfitrião com suporte
às duas montagens. As evidências originais conservam os resultados integrados da
versão inicialmente demonstrada.

## Ensaio integrado em Windows, 5 de Dezembro de 2026

O cenário 12 revisto passou **11/11 verificações em 38,4 s**. O Docker Desktop executou os projectos Compose `gs-rev-a` e `gs-rev-b` no mesmo computador. Usaram-se as imagens já presentes no motor, com o código Python revisto montado em modo de leitura. A api-1 e o NFS correram no nó A e a api-2 no nó B. As duas APIs e o coordenador montaram a exportação `:/dfs` por NFSv4.0 em `/mnt/dfs`, através da porta 2049.

Às 20:27:29 UTC, dois pedidos simultâneos para EU-1001 devolveram HTTP 201 com UUID distintos. As duas leituras pela api-2 devolveram HTTP 200 e o cabeçalho `X-Lido-Por: api-2`. Ambos os extractos continham o saldo de 4 999,00 EUR e o movimento de débito de 1,00 EUR. Os dois ficheiros de 227 bytes copiados da exportação têm o mesmo SHA-256. A leitura HTTP converteu CRLF em LF e preservou todas as linhas. Durante a interrupção do NFS, o coordenador reteve oito eventos. A fila esvaziou após o regresso do serviço.

A exportação estava em ext4 sobre `/dev/sda1`. Os oito volumes persistentes estavam sob `/var/lib/docker/volumes`. O Hyper-V confirmou que a DockerDesktopVM usava `D:\Docker\Dados\DockerDesktop.vhdx`. Na unidade D:, o BitLocker indicou `Fully Decrypted`, 0,0% cifrado, método `None` e `Protection Off`. Os dados do ensaio ficaram sem protecção BitLocker em repouso.

O [registo do cenário](windows-20261205/12_dfs_nfs.md) contém os pedidos, os CSV e as verificações. A [comparação dos extractos](windows-20261205/comparacao.json) identifica os ficheiros preservados. O [inventário Docker](windows-20261205/volumes.txt), as [montagens após a recuperação](windows-20261205/depois-da-recuperacao.txt), o [disco da máquina virtual](windows-20261205/hyperv.txt) e o [estado BitLocker](windows-20261205/bitlocker-D.txt) documentam a localização dos dados.

Com os dois projectos de laboratório saudáveis e os endereços configurados para o ensaio num PC, a execução pode ser repetida com uma pasta de saída nova:

```powershell
python testes/cenario12_dois_nos.py gs-rev-a gs-rev-b evidencias/nova-execucao
```

O ensaio efectua transferências de demonstração e interrompe temporariamente o NFS do nó A.
