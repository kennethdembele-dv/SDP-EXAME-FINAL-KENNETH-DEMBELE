#!/usr/bin/env python3
"""Gera o relatorio tecnico em Word (docs/Relatorio_Tecnico_Global-Scale.docx).

    python -m pip install python-docx playwright
    python docs/relatorio/gerar_relatorio.py
    powershell -ExecutionPolicy Bypass -File docs/relatorio/exportar_pdf.ps1

As evidencias de evidencias/*.json (gravadas por testes/cenarios.py) e as capturas de ecra reais de
docs/relatorio/capturas/ (feitas por capturar_ecra.py) entram automaticamente.
"""
import json
import os
import pathlib
import re
import sys

from playwright.sync_api import sync_playwright
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from word import (AZUL, caixa, campo, codigo, configurar_estilos, contorno_primeira_pagina,  # noqa: E402
                  figura, par, tabela as inserir_tabela, topicos)

AQUI = pathlib.Path(__file__).resolve().parent
RAIZ = AQUI.parent.parent
EVID = pathlib.Path(os.environ.get("GS_EVIDENCIAS", RAIZ / "evidencias"))
CONSTRUIR = RAIZ / "docs" / "relatorio" / ".construir"
DATA = os.environ.get("GS_DATA_ENTREGA", "13 de Dezembro de 2026")
VERSAO = os.environ.get("GS_VERSAO", "")
VALIDACAO = EVID / "validacao-20261213"
REPOSITORIO = "https://github.com/kennethdembele-dv/SDP-EXAME-FINAL-KENNETH-DEMBELE"


# ------------------------------------------------------------------ imagens (SVG e capturas -> PNG)
def png_de_svg(svg: str, nome: str, largura=1800) -> str:
    vb = [float(x) for x in re.search(r'viewBox="([^"]+)"', svg).group(1).split()]
    altura = int(largura * vb[3] / vb[2])
    png = CONSTRUIR / f"{nome}.png"
    with sync_playwright() as playwright:
        navegador = playwright.chromium.launch(channel=os.environ.get("GS_NAVEGADOR", "msedge"))
        pagina = navegador.new_page(viewport={"width": largura, "height": altura})
        pagina.set_content("<style>html,body{margin:0}svg{display:block;width:100%;font-family:Calibri,Arial,sans-serif}</style>" + svg)
        pagina.locator("svg").screenshot(path=str(png), animations="disabled")
        navegador.close()
    return str(png)


# ------------------------------------------------------------------ diagramas
SVG_ARQ = """<svg viewBox="0 0 960 600" xmlns="http://www.w3.org/2000/svg">
<defs><marker id="s" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto"><path d="M0,0 L8,4 L0,8 z" fill="#333"/></marker>
<style>.c{font-size:13.5px;font-weight:700}.t{font-size:11px}.p{font-size:10.5px;fill:#7a1f1f;font-weight:700}.l{stroke:#333;stroke-width:1.4;fill:none;marker-end:url(#s)}.g{font-size:11.5px;font-weight:700;fill:#173b6c}</style></defs>
<rect x="5" y="70" width="950" height="160" rx="10" fill="#f4f8fd" stroke="#173b6c" stroke-dasharray="6 4"/>
<text x="16" y="88" class="g">rede frontal 172.30.1.0/24</text>
<rect x="5" y="240" width="950" height="355" rx="10" fill="#f7faf7" stroke="#17803d" stroke-dasharray="6 4"/>
<text x="16" y="258" class="g" fill="#17803d">rede interna 172.30.2.0/24 (DNS interno do Docker)</text>
<rect x="380" y="8" width="200" height="46" rx="6" fill="#fff" stroke="#555"/><text x="480" y="28" text-anchor="middle" class="c">Cliente</text><text x="480" y="44" text-anchor="middle" class="t">cliente.py, Swagger, curl</text>
<rect x="40" y="110" width="210" height="64" rx="6" fill="#fff6e3" stroke="#d9971e"/><text x="145" y="132" text-anchor="middle" class="c">auth (Python)</text><text x="145" y="148" text-anchor="middle" class="t">emite JWT RS256 (chave privada)</text><text x="145" y="164" text-anchor="middle" class="p">HTTPS :8000</text>
<rect x="330" y="110" width="200" height="64" rx="6" fill="#e8f0fb" stroke="#173b6c"/><text x="430" y="132" text-anchor="middle" class="c">api-1 (Python)</text><text x="430" y="148" text-anchor="middle" class="t">valida JWT, assina a ordem</text><text x="430" y="164" text-anchor="middle" class="p">HTTPS :8001</text>
<rect x="600" y="110" width="200" height="64" rx="6" fill="#e8f0fb" stroke="#173b6c"/><text x="700" y="132" text-anchor="middle" class="c">api-2 (Python)</text><text x="700" y="148" text-anchor="middle" class="t">mesma imagem, outra chave</text><text x="700" y="164" text-anchor="middle" class="p">HTTPS :8002</text>
<rect x="420" y="290" width="230" height="70" rx="6" fill="#f3faf6" stroke="#17803d"/><text x="535" y="312" text-anchor="middle" class="c">coordenador 2PC (Python)</text><text x="535" y="328" text-anchor="middle" class="t">asyncio, recuperação, idempotência</text><text x="535" y="346" text-anchor="middle" class="p">HTTPS :8100</text>
<rect x="760" y="290" width="180" height="70" rx="6" fill="#fdf0f0" stroke="#b3261e"/><text x="850" y="312" text-anchor="middle" class="c">banco-parceiro</text><text x="850" y="328" text-anchor="middle" class="t">Java 21, XML (legado)</text><text x="850" y="346" text-anchor="middle" class="p">HTTPS :8200</text>
<rect x="30" y="440" width="190" height="70" rx="6" fill="#e9eefb" stroke="#173b6c"/><text x="125" y="462" text-anchor="middle" class="c">db-europa</text><text x="125" y="478" text-anchor="middle" class="t">fragmento EU-xxxx</text><text x="125" y="496" text-anchor="middle" class="p">PostgreSQL 17 TLS :5433</text>
<rect x="260" y="440" width="190" height="70" rx="6" fill="#e9eefb" stroke="#173b6c"/><text x="355" y="462" text-anchor="middle" class="c">db-america</text><text x="355" y="478" text-anchor="middle" class="t">fragmento US-xxxx</text><text x="355" y="496" text-anchor="middle" class="p">PostgreSQL 17 TLS :5434</text>
<rect x="490" y="440" width="190" height="70" rx="6" fill="#e9eefb" stroke="#173b6c"/><text x="585" y="462" text-anchor="middle" class="c">db-coordenador</text><text x="585" y="478" text-anchor="middle" class="t">decisões 2PC (duráveis)</text><text x="585" y="496" text-anchor="middle" class="p">PostgreSQL 17 TLS :5435</text>
<rect x="740" y="440" width="190" height="70" rx="6" fill="#fff6e3" stroke="#d9971e"/><text x="835" y="462" text-anchor="middle" class="c">nfs (NFS-Ganesha)</text><text x="835" y="478" text-anchor="middle" class="t">auditoria/, relatorios/</text><text x="835" y="496" text-anchor="middle" class="p">NFSv4 :2049</text>
<path class="l" d="M440,54 L170,106"/><text x="250" y="64" class="t">1. login (HTTPS)</text>
<path class="l" d="M470,54 L440,106"/><text x="462" y="86" class="t">2. JWT</text>
<path class="l" d="M500,54 L680,106" stroke-dasharray="5 3"/><text x="610" y="64" class="t">failover</text>
<path class="l" d="M430,174 L500,286"/><path class="l" d="M700,174 L580,286"/><rect x="596" y="264" width="236" height="16" fill="#f7faf7"/><text x="600" y="276" class="t">ordem assinada (RSA-PSS/SHA-256) + JWT</text>
<path class="l" d="M470,360 L160,436"/><path class="l" d="M500,360 L370,436"/><rect x="226" y="396" width="200" height="16" fill="#f7faf7"/><text x="230" y="408" class="t">PREPARE / COMMIT PREPARED (TLS)</text>
<path class="l" d="M560,360 L580,436"/><text x="582" y="404" class="t">decisão</text>
<path class="l" d="M650,325 L756,325"/><text x="664" y="318" class="t">XML</text>
<path class="l" d="M620,360 C700,400 760,420 800,436"/><path class="l" d="M800,174 C900,250 900,380 880,436"/><text x="905" y="285" class="t">NFS</text>
<path class="l" d="M140,174 L130,436" stroke-dasharray="3 3"/><text x="40" y="320" class="t">leitura (TLS)</text>
<path class="l" d="M380,174 L180,436" stroke-dasharray="3 3"/><path class="l" d="M450,174 L360,436" stroke-dasharray="3 3"/>
<text x="20" y="540" class="t">Linhas tracejadas: leituras com o papel gs_leitura. HTTPS nos serviços Web, TLS no PostgreSQL e NFSv4 na rede interna.</text>
<text x="20" y="556" class="t">o PostgreSQL recusa ligações sem TLS (hostnossl ... reject) e os clientes verificam a CA e o nome do servidor (verify-full).</text>
<text x="20" y="580" class="t">Projecto A: auth, api-1, coordenador, db-europa, db-coordenador e nfs. Projecto B: db-america, api-2 e banco-parceiro.</text>
</svg>"""

SVG_2PC = """<svg viewBox="0 0 900 420" xmlns="http://www.w3.org/2000/svg">
<defs><marker id="m" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto"><path d="M0,0 L8,4 L0,8 z" fill="#333"/></marker>
<style>.h{font-size:12.5px;font-weight:700}.t{font-size:11px}.l{stroke:#333;stroke-width:1.3;fill:none;marker-end:url(#m)}.v{stroke:#17803d;stroke-width:1.3;fill:none;marker-end:url(#m)}</style></defs>
<g text-anchor="middle" class="h"><text x="90" y="18">api-1</text><text x="300" y="18">coordenador</text><text x="470" y="18">db-coordenador</text><text x="640" y="18">db-europa</text><text x="810" y="18">db-america</text></g>
<g stroke="#aaa"><path d="M90,26 V415"/><path d="M300,26 V415"/><path d="M470,26 V415"/><path d="M640,26 V415"/><path d="M810,26 V415"/></g>
<path class="l" d="M90,44 H296"/><text x="195" y="39" text-anchor="middle" class="t">ordem assinada + JWT</text>
<rect x="215" y="52" width="170" height="20" fill="#eef3fa" stroke="#173b6c"/><text x="300" y="66" text-anchor="middle" class="t">verifica assinatura e token</text>
<path class="l" d="M300,86 H466"/><text x="385" y="81" text-anchor="middle" class="t">INSERT INICIADA (chave UNIQUE)</text>
<text x="20" y="108" class="h" fill="#173b6c">Fase 1</text>
<path class="l" d="M300,118 H636"/><text x="470" y="113" text-anchor="middle" class="t">BEGIN; UPDATE débito (saldo ≥ m); INSERT movimento; PREPARE TRANSACTION</text>
<path class="v" d="M636,138 H304"/><text x="470" y="133" text-anchor="middle" class="t" fill="#17803d">voto SIM (ou NÃO → ABORT)</text>
<path class="l" d="M300,160 H806"/><text x="555" y="155" text-anchor="middle" class="t">BEGIN; UPDATE crédito; INSERT movimento; PREPARE TRANSACTION</text>
<path class="v" d="M806,180 H304"/><text x="555" y="175" text-anchor="middle" class="t" fill="#17803d">voto SIM</text>
<text x="20" y="214" class="h" fill="#b3261e">Decisão</text>
<path class="l" d="M300,210 H466"/><text x="385" y="205" text-anchor="middle" class="t">UPDATE decisao = COMMIT</text>
<rect x="390" y="218" width="160" height="34" fill="#fdf0f0" stroke="#b3261e"/><text x="470" y="232" text-anchor="middle" class="t">COMMIT local (fsync do WAL)</text><text x="470" y="246" text-anchor="middle" class="t">a partir daqui não muda</text>
<text x="20" y="280" class="h" fill="#173b6c">Fase 2</text>
<path class="l" d="M300,276 H636"/><text x="470" y="271" text-anchor="middle" class="t">COMMIT PREPARED 'gs-id-europa'</text>
<path class="l" d="M300,296 H806"/><text x="555" y="291" text-anchor="middle" class="t">COMMIT PREPARED 'gs-id-america' (em paralelo)</text>
<path class="l" d="M300,326 H466"/><text x="385" y="321" text-anchor="middle" class="t">estado CONCLUIDA</text>
<path class="l" d="M296,346 H94"/><text x="195" y="341" text-anchor="middle" class="t">201 CONCLUIDA</text>
<text x="310" y="378" class="t">Se um nó não responder na fase 2: estado COMMIT_DECIDIDO (HTTP 202) e a recuperação repete o COMMIT PREPARED</text>
<text x="310" y="394" class="t">a cada 5 s. Se o coordenador cair antes da decisão: abort presumido no arranque (ROLLBACK PREPARED).</text>
</svg>"""


# ------------------------------------------------------------------ evidencias
def carregar_evidencias() -> dict[int, dict]:
    res = {}
    for f in sorted(EVID.glob("[0-9]*.json")):
        try:
            d = json.loads(f.read_text(encoding="utf8"))
            res[d["cenario"]] = d | {"ficheiro": f.stem}
        except (ValueError, KeyError):
            pass
    return res


# ------------------------------------------------------------------ capa
def capa(doc, logo):
    def linha(texto="", tamanho=11, negrito=False, alinhar=WD_ALIGN_PARAGRAPH.LEFT, antes=0, depois=6):
        p = doc.add_paragraph()
        p.alignment = alinhar
        p.paragraph_format.space_before = Pt(antes)
        p.paragraph_format.space_after = Pt(depois)
        if texto:
            r = p.add_run(texto)
            r.font.size = Pt(tamanho)
            r.bold = negrito
        return p

    p = linha(alinhar=WD_ALIGN_PARAGRAPH.CENTER, antes=30, depois=14)
    p.add_run().add_picture(logo, width=Cm(5.2))
    linha("INSTITUTO SUPERIOR DE TRANSPORTES E COMUNICAÇÕES", 14, True, WD_ALIGN_PARAGRAPH.CENTER, depois=14)
    tema = linha("Tema: Exame Normal Prático Laboratorial — Global-Scale System: Plataforma de Transacções "
                 "Financeiras Distribuída e Resiliente", 13, True, WD_ALIGN_PARAGRAPH.CENTER, depois=0)
    caixa(tema)
    sub = tema.add_run("\nRelatório Técnico")
    sub.font.size = Pt(12)
    sub.bold = False
    linha(depois=30)
    for t in ("Cadeira: Sistemas Distribuídos e Paralelos", "Curso: Licenciatura em Engenharia e Ciência dos Computadores",
              "Turma: LECC31", "Ano lectivo: 2026", "Discente: Kenneth Dembele"):
        linha(t, 11, depois=8)
    linha("Repositório: " + REPOSITORIO, 10, depois=8)
    linha(depois=88)
    linha("Docente: Msc. Sérgio J. Sambo", 11, alinhar=WD_ALIGN_PARAGRAPH.RIGHT, depois=150)
    p = linha(f"Maputo, aos {DATA}", 11, True, WD_ALIGN_PARAGRAPH.CENTER, depois=0)
    p.add_run().add_break(WD_BREAK.PAGE)


# ------------------------------------------------------------------ conteudo
# Titulos e objectivos dos cenarios, com a acentuacao do relatorio (os ficheiros de evidencia sao ASCII).
CENARIOS = {
    0: ("Ambiente, rede, DNS e TLS",
        "Mostrar os nós, as redes, os endereços IP e as portas, e provar que as ligações ao PostgreSQL e às APIs usam "
        "TLS verificado: sem TLS ou com outro nome no certificado, a ligação é recusada.", ""),
    1: ("Transferência bem-sucedida entre Europa e América",
        "Transferir 125,50 EUR de EU-1001 (nó Europa) para US-2001 (nó América) com 2PC e confirmar um débito, um "
        "crédito, os comandos PREPARE TRANSACTION e COMMIT PREPARED nos dois nós e a confirmação do banco parceiro.",
        "Num só PC os dois nós são contentores diferentes; com distribuido/ o nó Europa corre no PC A e o nó América no PC B."),
    2: ("Saldo insuficiente e outras validações",
        "O bruno (EU-1003, 300,00) tenta transferir 1000,00: o nó Europa vota NÃO e a decisão é ABORT. Testam-se também "
        "conta inexistente, montante negativo, três casas decimais, origem igual ao destino e moeda diferente.", ""),
    3: ("Transferências concorrentes sobre a mesma conta",
        "Dez transferências simultâneas de 50,00 a partir de EU-1003, metade pela api-1 e metade pela api-2: só passam "
        "as que o saldo permite e o saldo nunca fica negativo.", ""),
    4: ("Repetição de um pedido com a mesma chave de idempotência",
        "O mesmo pedido enviado à api-1 e repetido na api-2 com a mesma Idempotency-Key produz uma só transferência; a "
        "mesma chave com outro montante é recusada (409); cinco pedidos simultâneos com a mesma chave criam uma só.", ""),
    5: ("Falha de um participante antes e durante a preparação",
        "(a) O nó Europa está em baixo quando chega uma transferência US-2001 → EU-1001: nenhum participante prepara e a "
        "decisão é ABORT. (b) O nó América cai depois de o Europa ter preparado: o Europa faz ROLLBACK PREPARED. "
        "Nenhum saldo muda.", "Com dois PCs pode desligar-se a rede do PC B em vez de parar o contentor."),
    6: ("Falha durante a confirmação e recuperação",
        "(a) A decisão COMMIT já está gravada e o Europa já confirmou quando o nó América cai: a transferência fica "
        "COMMIT_DECIDIDO, a transacção preparada sobrevive ao reinício do PostgreSQL e a recuperação conclui o COMMIT. "
        "(b) Falha de rede: o nó América fica sem responder (docker compose pause); o COMMIT esgota o tempo, a decisão "
        "não muda e a transferência conclui quando a rede volta.", "Com dois PCs pode desligar-se a rede do PC B durante a pausa."),
    7: ("Reinício do coordenador com transacções pendentes",
        "(a) O coordenador cai depois de gravar COMMIT: as linhas ficam bloqueadas e, ao reiniciar, conclui o COMMIT nos "
        "dois nós. (b) O coordenador cai depois de preparar mas antes de decidir: ao reiniciar faz abort presumido.", ""),
    8: ("Queda de uma instância da API e utilização da outra",
        "Com a api-1 parada, o cliente passa para a api-2. O token emitido antes continua válido porque a api-2 o valida "
        "localmente com a chave pública.", ""),
    9: ("Token inválido ou expirado e acesso sem autorização",
        "As APIs validam assinatura, expiração, emissor e destinatário do JWT e só deixam o titular consultar ou "
        "movimentar a conta; com o serviço de autenticação parado, um token válido continua aceite.", ""),
    10: ("Mensagem de transferência adulterada",
         "Um intermediário altera o montante de uma ordem assinada pela api-1. O coordenador verifica a assinatura "
         "RSA-PSS/SHA-256 antes de tocar nos saldos e recusa a ordem; recusa também uma chave desconhecida e uma ordem "
         "antiga, e aceita a ordem original intacta.", ""),
    11: ("Comunicação entre Python e Java (XML sobre HTTPS)",
         "O coordenador (Python) confirma cada transferência concluída no banco parceiro (Java) com XML e a API consulta "
         "esse registo. Testam-se a validação do XML no Java e a indisponibilidade do Java.", ""),
    12: ("Escrita e leitura dos ficheiros partilhados (NFS)",
         "A api-1 escreve um relatório no NFS e a api-2 lê-o; os eventos de auditoria de vários serviços ficam no mesmo "
         "DFS; com o NFS em baixo os eventos ficam em espera e são publicados depois.",
         "Com dois PCs, o servidor NFS está no PC A e a api-2 do PC B monta-o pela rede."),
}


CAPTURAS = AQUI / "capturas"
_figuras = []
_tabelas = []


def fig_numerada(doc, png, legenda, largura=16.0):
    numero = len(_figuras) + 1
    figura(doc, str(png), f"Figura {numero}. {legenda}", largura=largura)
    _figuras.append(doc.paragraphs[-1])
    return numero


def tabela(doc, titulo, cabecalho, linhas, larguras):
    p = doc.add_paragraph()
    p.paragraph_format.keep_with_next = True
    p.paragraph_format.space_before = Pt(5)
    r = p.add_run(f"Tabela {len(_tabelas) + 1}. {titulo}")
    r.italic = True
    r.font.size = Pt(9)
    _tabelas.append(p)
    return inserir_tabela(doc, cabecalho, linhas, larguras)


def titulo_pre_textual(doc, titulo, nova_pagina=True):
    p = doc.add_paragraph()
    p.paragraph_format.page_break_before = nova_pagina
    p.paragraph_format.keep_with_next = True
    r = p.add_run(titulo)
    r.bold, r.font.size, r.font.color.rgb = True, Pt(14), AZUL
    return p


def folha_de_rosto(doc):
    for texto, tamanho, antes in (
        ("INSTITUTO SUPERIOR DE TRANSPORTES E COMUNICAÇÕES", 14, 35),
        ("Licenciatura em Engenharia e Ciência dos Computadores", 11, 6),
        ("Sistemas Distribuídos e Paralelos", 11, 2),
        ("Global-Scale System", 21, 85),
        ("Plataforma de Transacções Financeiras Distribuída e Resiliente", 13, 0),
        ("Kenneth Dembele · LECC31", 12, 54),
        ("Docente: Msc. Sérgio J. Sambo", 11, 26),
        (f"Maputo, {DATA}", 11, 92),
    ):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(antes)
        p.add_run(texto).font.size = Pt(tamanho)


def indices_e_siglas(doc, antes):
    titulos = [p for p in doc.paragraphs if p.style.name in ("Heading 1", "Heading 2")]
    existentes = len(doc.paragraphs)
    grupos = (
        ("Índice geral", titulos, True),
        ("Índice de figuras", _figuras, True),
        ("Índice de tabelas", _tabelas, False),
    )
    caminho = os.environ.get("GS_PAGINAS")
    paginas = json.loads(pathlib.Path(caminho).read_text(encoding="utf8")) if caminho else {}
    numero = 0
    for titulo, alvos, nova_pagina in grupos:
        titulo_pre_textual(doc, titulo, nova_pagina)
        for alvo in alvos:
            numero += 1
            nome = f"GSIndice{numero}"
            inicio, fim = OxmlElement("w:bookmarkStart"), OxmlElement("w:bookmarkEnd")
            inicio.set(qn("w:name"), nome)
            for marca in (inicio, fim):
                marca.set(qn("w:id"), str(numero))
            alvo._p.insert(1 if alvo._p.pPr is not None else 0, inicio)
            alvo._p.append(fim)
            p = doc.add_paragraph(style="TOC 2" if alvo.style.name == "Heading 2" else "TOC 1")
            p.paragraph_format.tab_stops.add_tab_stop(Cm(16.6), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)
            p.add_run(alvo.text.strip().split(" Captura de ecrã")[0] + "\t")
            campo(p, f"PAGEREF {nome} \\h", str(paginas.get(nome, "–")))
    titulo_pre_textual(doc, "Lista de acrónimos e siglas")
    for sigla, significado in (
        ("2PC", "Two-Phase Commit, protocolo de confirmação em duas fases"),
        ("ACID", "Atomicidade, Consistência, Isolamento e Durabilidade"),
        ("API", "Interface de Programação de Aplicações"),
        ("CA", "Autoridade Certificadora"),
        ("CORBA", "Common Object Request Broker Architecture"),
        ("CSV", "Comma-Separated Values"),
        ("DFS", "Sistema de Ficheiros Distribuído"),
        ("DNS", "Domain Name System"),
        ("GIL", "Global Interpreter Lock"),
        ("HTTPS", "Hypertext Transfer Protocol Secure"),
        ("IDL", "Interface Definition Language"),
        ("JSON", "JavaScript Object Notation"),
        ("JWT", "JSON Web Token"),
        ("LUKS", "Linux Unified Key Setup"),
        ("mTLS", "TLS com autenticação mútua por certificados"),
        ("NFS", "Network File System"),
        ("NTP", "Network Time Protocol"),
        ("OMA", "Object Management Architecture"),
        ("OMG", "Object Management Group"),
        ("ORB", "Object Request Broker"),
        ("REST", "Representational State Transfer"),
        ("SAN", "Subject Alternative Name"),
        ("TLS", "Transport Layer Security"),
        ("UTC", "Tempo Universal Coordenado"),
        ("WAL", "Write-Ahead Log"),
        ("XML", "Extensible Markup Language"),
        ("XSD", "XML Schema Definition"),
    ):
        p = doc.add_paragraph(style="TOC 1")
        p.paragraph_format.tab_stops.add_tab_stop(Cm(2.0))
        p.add_run(sigla).bold = True
        p.add_run("\t" + significado)
    for p in doc.paragraphs[existentes:]:
        antes._p.addprevious(p._p)


def captura_real(doc, nome, legenda, largura=16.0):
    """Captura de ecra real (docs/relatorio/capturas), feita por capturar_ecra.py neste computador."""
    png = CAPTURAS / nome
    partes = [png.with_name(f"{png.stem}_{i}{png.suffix}") for i in (1, 2)]
    if not png.exists() and all(p.exists() for p in partes):
        # A saida nao coube numa janela: a mesma janela foi fotografada no inicio e no fim.
        fig_numerada(doc, partes[0], legenda + " Início da janela. Captura de ecrã real do computador de "
                                               "desenvolvimento.", largura)
        return fig_numerada(doc, partes[1], legenda + " Fim da mesma janela (continuação).", largura)
    if not png.exists():
        par(doc, f"**Captura em falta:** `{nome}` (gerar com `python docs/relatorio/capturar_ecra.py`).")
        return None
    return fig_numerada(doc, png, legenda + " Captura de ecrã real do computador de desenvolvimento.", largura)


def conteudo(doc, fig, ev):
    def H1(t):
        h = doc.add_heading(t, level=1)
        h.paragraph_format.page_break_before = True          # cada seccao principal na sua pagina
        return h
    H2 = lambda t: doc.add_heading(t, level=2)

    titulo_pre_textual(doc, "Resumo")
    par(doc, "O Global-Scale System é um protótipo de uma plataforma de transacções financeiras internacionais "
             "para a Global Scale Corporation. O sistema fragmenta as contas por região em dois nós PostgreSQL "
             "(Europa e América). O coordenador executa transferências entre regiões com o protocolo Two-Phase "
             "Commit (2PC), usando transacções preparadas, uma decisão durável e recuperação automática. "
             "Duas instâncias de uma API REST em Python validam tokens JWT e assinam as ordens com RSA-PSS "
             "e SHA-256. A integração com um banco parceiro em Java usa XML sobre HTTPS. "
             "As ligações ao PostgreSQL usam TLS e o NFSv4 partilha a auditoria e os extractos. "
             "No ensaio original em Docker Compose, treze cenários passaram. Os testes de indisponibilidade "
             "incluíram paragens de contentores e uma pausa do nó América durante a confirmação para simular "
             "a falta de resposta. Após a recuperação, o total dos saldos foi de 10 600,00 EUR. "
             "De dez pedidos simultâneos, seis foram concluídos, com uma mediana de 5,4 segundos entre os "
             "concluídos nesse ensaio. A revisão acrescentou cadastro regional, extractos concorrentes com nomes "
             "únicos, autenticação mútua com o parceiro e recuperação da preparação incerta. O relatório reúne "
             "as provas de cada ensaio, descreve o armazenamento cifrado e identifica a demonstração ainda "
             "dependente de dois computadores físicos.")

    # ---------------------------------------------------------------- 1
    inicio = H1("1. Introdução e enquadramento teórico")
    par(doc, "A Global Scale Corporation precisa de processar transferências internacionais com alta disponibilidade, "
             "consistência dos dados, interoperabilidade entre tecnologias e segurança "
             "(Instituto Superior de Transportes e Comunicações [ISUTC], 2026b).")
    par(doc, "**Objectivo geral.** Desenhar, implementar e avaliar uma plataforma distribuída de transferências "
             "financeiras que preserve os fundos após a recuperação de falhas parciais.")
    par(doc, "**Objectivos específicos.** Configurar a rede e o NFS entre contentores Linux. Fragmentar as contas "
             "em nós regionais e validar o 2PC, a concorrência e a recuperação. Integrar a API Python com o banco "
             "Java e verificar o TLS, a autenticação distribuída e a integridade das ordens.")
    par(doc, "A comparação arquitectural está na secção 2.1. O Docker Compose facilita a reprodução do ambiente "
             "Linux e o DNS local. O PostgreSQL oferece transacções preparadas, o Python integra as operações de "
             "rede e base de dados e o Java permite testar a interoperabilidade. A escolha das linguagens é "
             "desenvolvida na secção 3.6.")
    par(doc, "O relatório segue as quatro partes do enunciado: arquitectura, redes e sistemas operativos (secção 2); "
             "processamento, transacções e base de dados (secção 3); interoperabilidade e serviços Web, incluindo a "
             "análise OMA/OMG (secção 4); e técnicas de segurança (secção 5). A secção 6 apresenta as evidências, a "
             "secção 7 associa cada requisito à implementação e à prova, e a secção 8 enumera as limitações.")
    par(doc, "O README explica a instalação, o arranque e a recuperação. Os anexos reúnem o link do "
             "repositório e os ficheiros de configuração, de acordo com a estrutura e o guia do exame "
             "(ISUTC, 2026a, 2026c).")
    tabela(doc, "Mapeamento dos dez conteúdos da disciplina", ["Conteúdo da disciplina", "Secção", "Evidência prática"], [
        ["1. Redes, SO e linguagens", "2.3–2.4, 3.6", "Cenários 0 e 11: redes Docker, Linux, Python e Java"],
        ["2. Distribuído e centralizado", "2.1–2.2", "Figura 1 e cenário 8: topologia e comutação da API"],
        ["3. Transacções distribuídas", "3.2–3.5", "Cenários 1 e 5–7 e cenário 14 da revisão: 2PC, aborto e recuperação"],
        ["4. Segurança", "5.1–5.5", "Cenários 0, 9 e 10: TLS, JWT e RSA-PSS. Anexo B: cifragem em repouso"],
        ["5. Interoperabilidade", "4.2", "Cenário 11: mensagens XML entre Python e Java"],
        ["6. Bases de dados distribuídas", "3.1", "Cenário 1: contas em fragmentos Europa e América"],
        ["7. SO distribuídos", "2.3–2.5", "Cenários 0 e 12: processos, rede e montagem NFS. Relógio na secção 2.4"],
        ["8. DFS", "2.5", "windows-20261205/12_dfs_nfs.md: escrita e leitura concorrentes"],
        ["9. OMG/OMA", "4.3", "Comparação com DNS, OpenAPI/XSD e coordenador 2PC"],
        ["10. Serviços Web", "4.1, 4.4", "Swagger, cadastro e transferência na interface e contratos em docs/openapi/"],
    ], [5.1, 2.4, 9.1])

    # ---------------------------------------------------------------- 2
    H1("2. Parte 1: arquitectura, redes e sistemas operativos")
    H2("2.1 Sistema centralizado versus distribuído")
    par(doc, "Num sistema centralizado, um único servidor guarda todas as contas e processa todas as transferências. "
             "É mais simples (uma transacção local é ACID sem protocolo adicional), mas para uma empresa com clientes "
             "em vários continentes traz três limitações (Van Steen & Tanenbaum, 2023):")
    topicos(doc, [
        "**Latência.** Um cliente na América que fala com um servidor na Europa tem um tempo de ida e volta "
        "transatlântico em cada pedido. O protótipo encaminha leituras de saldo e histórico para o nó "
        "da conta. Os resultados medidos correspondem ao ambiente local da secção 6.",
        "**Ponto único de falha:** se o servidor cair, nenhum cliente opera. Na arquitectura adoptada há duas "
        "instâncias da API, com comutação comprovada no cenário 8. O cenário 5 demonstra o aborto seguro "
        "quando uma transferência precisa de um nó regional indisponível. O coordenador e o NFS são pontos únicos.",
        "**Escalabilidade:** um servidor só cresce verticalmente (mais CPU e memória), até um limite físico e com "
        "custo crescente. Fragmentar os dados por região e acrescentar instâncias da API escala horizontalmente.",
    ])
    par(doc, "A distribuição tem custos que este trabalho trata explicitamente: uma transferência entre regiões "
             "passa a envolver dois nós e precisa de um protocolo de transacção distribuída (secção 3); as falhas "
             "parciais (um nó em baixo, uma mensagem perdida) passam a ser normais e têm de ser recuperadas; e há "
             "mais superfície de ataque na rede, por isso os serviços Web e o PostgreSQL usam TLS (secção 5).")
    tabela(doc, "Comparação entre as arquitecturas", ["Aspecto", "Centralizado", "Global-Scale (distribuído)"], [
        ["Latência de leitura", "Igual para todos, alta para quem está longe", "Nó da região do cliente"],
        ["Falha de um servidor", "Sistema todo parado", "Impacto depende do nó e da operação. Coordenador e NFS únicos"],
        ["Escala", "Vertical", "Horizontal (mais nós e instâncias)"],
        ["Transferência", "Transacção local", "2PC entre dois nós (mais mensagens, bloqueio se o coordenador cair)"],
        ["Operação", "Simples", "Recuperação, idempotência, monitorização"],
    ], [3.6, 5.6, 7.4])

    H2("2.2 Arquitectura implementada")
    fig_numerada(doc, fig["arq"], "Arquitectura do Global-Scale System: nós, redes, protocolos e portas.", largura=16.6)
    tabela(doc, "Nós e tecnologias do protótipo", ["Nó", "Tecnologia", "Função"], [
        ["auth", "Python 3.12, FastAPI", "Nó emissor de tokens: verifica a palavra-passe e assina JWT RS256"],
        ["api-1, api-2", "Python 3.12, FastAPI", "API REST; validam o JWT localmente e assinam as ordens"],
        ["coordenador", "Python 3.12, FastAPI, asyncio", "Coordenador 2PC com estado persistente e recuperação"],
        ["db-europa, db-america", "PostgreSQL 17.12", "Participantes 2PC; fragmentos Europa e América"],
        ["db-coordenador", "PostgreSQL 17.12", "Registo durável das transferências e decisões"],
        ["banco-parceiro", "Java 21 (só JDK)", "Banco parceiro legado; contrato XML"],
        ["nfs", "NFS-Ganesha (NFSv4)", "Sistema de ficheiros distribuído"],
    ], [3.4, 4.4, 8.8])

    H2("2.3 Rede: endereços, portas e DNS local")
    par(doc, "O ambiente local é definido em `docker-compose.yml`. Há duas redes bridge com sub-redes fixas: a rede "
             "`frontal` (172.30.1.0/24) só tem os serviços que os clientes usam, e a rede `interna` (172.30.2.0/24) tem "
             "as bases de dados, o coordenador, o banco parceiro e o NFS. Cada contentor tem um IP fixo e é "
             "encontrado pelo nome através do DNS interno do Docker (Docker, s.d.-a). Os certificados TLS têm esses nomes no SAN, "
             "o que permite ao cliente verificar que fala com o servidor certo (secção 5.1).")
    tabela(doc, "Endereços, redes e portas do cenário local", ["Contentor", "IP frontal", "IP interno", "Porta", "No anfitrião"], [
        ["auth", "172.30.1.10", "172.30.2.50", "8000 HTTPS", "8000"],
        ["api-1 / api-2", "172.30.1.11 / .12", "172.30.2.51 / .52", "8001 / 8002 HTTPS", "8001 / 8002"],
        ["db-europa", "", "172.30.2.10", "5433 TLS", "não"],
        ["db-america", "", "172.30.2.11", "5434 TLS", "não"],
        ["db-coordenador", "", "172.30.2.12", "5435 TLS", "não"],
        ["coordenador", "", "172.30.2.20", "8100 HTTPS", "127.0.0.1 (testes)"],
        ["banco-parceiro", "", "172.30.2.30", "8200 HTTPS", "127.0.0.1 (testes)"],
        ["nfs", "", "172.30.2.40", "2049 NFSv4", "não"],
    ], [3.2, 3.2, 3.4, 3.4, 3.4])
    par(doc, "No ensaio com dois projectos Docker (`distribuido/pc-a.yml` e `pc-b.yml`), o projecto A corre "
             "o nó Europa, o coordenador, a autenticação, a api-1 e o NFS. O projecto B corre o nó América, a "
             "api-2 e o banco parceiro. Cada nó PostgreSQL tem uma porta própria. O `extra_hosts` associa os "
             "nomes dos serviços remotos ao endereço do anfitrião (Docker, s.d.-a). Os certificados continuam "
             "a ser verificados pelos nomes próprios dos serviços. O procedimento está em `docs/DOIS_COMPUTADORES.md`.")
    ensaio = EVID / "13_ensaio_dois_pcs.md"
    if ensaio.exists():
        texto = ensaio.read_text(encoding="utf8")
        par(doc, "Os dois ficheiros foram ensaiados num só computador, como dois projectos Docker que só comunicam "
                 "pelas portas publicadas (`IP_PC_A=IP_PC_B=host-gateway`), com o script `testes/ensaio_distribuido.py`. "
                 "O resultado está em `evidencias/13_ensaio_dois_pcs.md`: " +
                 ("todas as verificações passaram" if "**Resultado: PASSOU**" in texto else "há verificações por resolver") +
                 ". O coordenador do projecto A preparou e confirmou no db-america do projecto B por TLS 1.3. "
                 "A api-2 do projecto B montou o NFS do projecto A. O ensaio é uma simulação local com dois nós de BD.")
    captura_real(doc, "ambiente.png", "Contentores, imagens, portas e endereços IP nas duas redes (docker compose ps e "
                 "docker network inspect).", largura=14.0)
    captura_real(doc, "ensaio_dois_pcs.png", "Ensaio da configuração de dois computadores num só PC "
                 "(python testes/ensaio_distribuido.py).", largura=12.5)

    H2("2.4 Sistemas operativos e contentores")
    par(doc, "Cada serviço corre num contentor Linux: Alpine para o PostgreSQL e o Java, Debian slim para o Python e "
             "o NFS. O Docker isola os processos (namespaces), limita os recursos (cgroups: 128 a 256 MB por "
             "contentor, cerca de 1,5 GB no total, adequado a um computador académico) e liga os contentores em "
             "redes virtuais. Os dados persistentes ficam em volumes com nome (`dados-europa`, `dados-coordenador`, "
             "...), que sobrevivem à recriação dos contentores. Cada contentor tem uma verificação de saúde "
             "(`healthcheck`) e o arranque respeita as dependências (`depends_on` com `service_healthy`) (Docker, s.d.-a). "
             "Do ponto de vista dos sistemas operativos distribuídos, a camada Docker oferece transparência de "
             "localização (o serviço é um nome, não uma máquina) e de migração (o mesmo contentor corre no PC A ou "
             "no PC B sem alterar o código).")
    par(doc, "**Sincronização dos relógios.** Os contentores dos dois projectos partilham o relógio do kernel "
             "Linux do ambiente Docker. A sincronização do relógio é responsabilidade do anfitrião ou da sua VM, "
             "normalmente via NTP. As aplicações registam horas em UTC e usam o relógio para validar os JWT "
             "e a janela de 120 segundos das ordens assinadas. Na revisão, os dois nós devolveram "
             "19:14:40 UTC na comparação feita em 5 de Dezembro de 2026. O registo e o procedimento "
             "para consultar a sincronização do anfitrião estão no anexo B.")

    H2("2.5 Sistema de ficheiros distribuído (NFS)")
    par(doc, "O DFS é um servidor NFSv4 em espaço de utilizador, o NFS-Ganesha (NFS-Ganesha, s.d.), que exporta `/dfs`. O volume "
             "`dfs` do Docker é do tipo NFS: é montado pelo cliente NFS do kernel Linux do anfitrião Docker e "
             "aparece como `/mnt/dfs` na api-1, na api-2 e no coordenador. Guarda a auditoria (um ficheiro JSON por "
             "evento, com o identificador da transferência, a data UTC, o serviço de origem e o resultado) e os "
             "extractos de conta em CSV.")
    par(doc, "**Transparência de localização.** O código só conhece o caminho `/mnt/dfs`. Quem resolve onde estão os "
             "ficheiros é a camada de sistema operativo: o cliente NFS do kernel traduz cada `open`, `write` e "
             "`rename` em pedidos NFSv4 ao servidor, que pode estar no mesmo computador ou noutro (no modo de dois "
             "PCs, a api-2 do PC B monta o NFS do PC A pelo IP). No cenário 12, a api-1 escreve um relatório e a "
             "api-2 lê-o, sem que nenhuma saiba onde está o disco.")
    par(doc, "**Acesso concorrente.** Em vez de vários serviços acrescentarem linhas ao mesmo ficheiro (o que no NFS "
             "exigiria bloqueios distribuídos), cada evento é um ficheiro com nome único: "
             "`<data UTC>_<transferência>_<serviço>_<evento>_<sufixo aleatório>.json`. O ficheiro é escrito com um "
             "nome temporário, sincronizado com `fsync` e depois renomeado; o `rename` dentro da mesma pasta é "
             "atómico. Cada extracto CSV inclui um UUID no nome, preservando pedidos da mesma conta e instância "
             "feitos no mesmo segundo. Os extractos antigos continuam legíveis. O teste unitário fixa a hora e "
             "verifica dois ficheiros distintos. O cenário 12 revisto inclui pedidos concorrentes na api-1 e "
             "leitura dos dois CSV na api-2. A evidência original do cenário 12 regista escrita e leitura sequenciais.")
    par(doc, "**Falhas de escrita.** Os eventos financeiros não podem perder-se nem atrasar as transferências. Por isso "
             "cada serviço grava primeiro o evento numa pasta de espera local, num volume persistente, e uma thread "
             "publica-o no DFS. Se o NFS estiver em baixo, os eventos acumulam-se na pasta de espera e são publicados "
             "quando ele voltar (cenário 12); o registo do coordenador na base de dados mantém, além disso, o diário "
             "completo de cada transferência. **Limites:** o servidor NFS é único, por isso durante uma falha a "
             "auditoria não pode ser lida; a montagem `soft` devolve erro em vez de bloquear para sempre; e o NFS com "
             "`sec=sys` não autentica os clientes, devendo ficar numa rede fechada. Alternativas replicadas seriam "
             "GlusterFS ou CephFS.")

    # ---------------------------------------------------------------- 3
    H1("3. Parte 2: processamento, transacções e base de dados")
    H2("3.1 Base de dados distribuída e fragmentação")
    par(doc, "Os dados financeiros estão fragmentados horizontalmente por região: o nó `db-europa` guarda os "
             "utilizadores e as contas europeias (`EU-xxxx`) e o nó `db-america` as americanas (`US-xxxx`). Os dois têm "
             "o mesmo esquema (`bd/regional/01-esquema.sql`); cada um tem uma restrição que impede linhas da outra "
             "região (`CHECK (id LIKE 'EU-%')`). O encaminhamento é feito pelo prefixo da conta (`config.no_da_conta`). "
             "As migrações são ficheiros SQL numerados que o PostgreSQL aplica no primeiro arranque e incluem dados "
             "fictícios de demonstração (quatro utilizadores e cinco contas, 10 600,00 EUR no total).")
    tabela(doc, "Esquema de dados e restrições por nó", ["Tabela (nó)", "Colunas principais", "Restrições"], [
        ["utilizadores (regional)", "id, nome, regiao, hash_palavra_passe", "regiao do fragmento"],
        ["contas (regional)", "id, titular, moeda, saldo_centimos", "saldo_centimos >= 0; id do fragmento"],
        ["movimentos (regional)", "transferencia_id, conta_id, tipo, montante_centimos, saldo_apos", "UNIQUE (transferencia_id, tipo); montante > 0"],
        ["transferencias (coordenador)", "id, utilizador, chave_idempotencia, hash_pedido, estado, decisao", "UNIQUE (utilizador, chave_idempotencia)"],
        ["participantes (coordenador)", "transferencia_id, no, gid, estado", "gid UNIQUE"],
        ["eventos (coordenador)", "transferencia_id, evento, detalhe, em", "diário do protocolo"],
    ], [4.2, 7.0, 5.4])
    par(doc, "Os montantes são guardados em cêntimos inteiros (`BIGINT`): `float` não representa 0,10 exactamente e as "
             "somas acumulariam erros. A API recebe texto decimal (`\"125.50\"`), valida no máximo duas casas e um "
             "valor positivo, e converte com `Decimal`. A demonstração usa uma moeda comum (EUR); o campo `moeda` "
             "existe em contas, ordens e mensagens, e uma conta noutra moeda é recusada (`MOEDA_DIFERENTE`).")

    H2("3.2 Two-Phase Commit com transacções preparadas")
    par(doc, "Uma transferência de EU-1001 para US-2001 tem de debitar um nó e creditar o outro de forma atómica. O "
             "coordenador (`servicos/coordenador/dois_fases.py`) implementa o 2PC (Van Steen & Tanenbaum, 2023) sobre o mecanismo nativo do "
             "PostgreSQL: `PREPARE TRANSACTION` grava no disco todo o estado da transacção, que continua a manter os "
             "seus bloqueios e pode ser confirmada mesmo depois de uma queda do servidor (PostgreSQL Global Development Group, s.d.-e); `COMMIT PREPARED` e "
             "`ROLLBACK PREPARED` terminam-na a partir de qualquer sessão do mesmo utilizador (PostgreSQL Global Development Group, s.d.-a); e a vista "
             "`pg_prepared_xacts` lista as transacções preparadas e o seu identificador global (gid) (PostgreSQL Global Development Group, s.d.-d). O parâmetro "
             "`max_prepared_transactions` é 0 por omissão, o que desactiva a funcionalidade, e só pode ser alterado "
             "no arranque; está configurado com 40, igual a `max_connections`, como recomenda a documentação (PostgreSQL Global Development Group, s.d.-f).")
    fig_numerada(doc, fig["2pc"], "Sequência de uma transferência com 2PC.", largura=16.6)
    topicos(doc, [
        "**Fase 1 (preparação).** Para cada participante, por uma ordem fixa (primeiro Europa, depois América): "
        "`BEGIN`, `UPDATE` do saldo (o débito só se `saldo >= montante`), `INSERT` do movimento e `PREPARE "
        "TRANSACTION 'gs-<id>-<nó>'`. Um nó vota NÃO se a conta não existir, o saldo for insuficiente, a linha "
        "estiver bloqueada mais de 5 s ou não responder; nesse caso o nó seguinte nem é contactado.",
        "**Decisão.** Se todos prepararam, o coordenador grava `decisao = 'COMMIT'` no seu registo e confirma essa "
        "transacção local antes de enviar qualquer confirmação. O `UPDATE ... WHERE decisao IS NULL` garante que a "
        "primeira decisão é a única. Caso contrário grava ABORT.",
        "**Fase 2 (confirmação).** `COMMIT PREPARED` (ou `ROLLBACK PREPARED`) nos dois nós, em paralelo. Antes, "
        "consulta-se `pg_prepared_xacts`. Na recuperação de um COMMIT, se o gid estiver ausente, o coordenador "
        "procura o movimento gravado antes de considerar o participante confirmado.",
    ])
    codigo(doc, '''async def preparar(no, t, operacoes):
    async with pools_preparar[no].connection() as c:          # autocommit: BEGIN e PREPARE explicitos
        await c.execute("BEGIN")
        await c.execute("SET LOCAL lock_timeout = '5s'")
        for tipo, conta, contraparte in sorted(operacoes):       # ordem fixa das contas
            await _operacao(c, t, tipo, conta, contraparte)      # UPDATE condicional + INSERT
        gid = gid_de(t["id"], no)
        await estado_participante(t["id"], no, "A_PREPARAR")
        await bloquear_gid(c, gid)
        await c.execute(sql.SQL("PREPARE TRANSACTION {}").format(sql.Literal(gid)))

async def decidir(tid, decisao):                                  # gravada ANTES de ser comunicada
    UPDATE transferencias SET decisao = %s, estado = 'COMMIT_DECIDIDO' WHERE id = %s AND decisao IS NULL''')
    par(doc, "O psycopg 3 tem métodos de dois fases da DB-API (`tpc_begin`, `tpc_prepare`, `tpc_commit`) (Psycopg, s.d.-b); optou-se "
             "pelos comandos SQL explícitos para que cada passo do protocolo seja visível no código e nos logs dos "
             "nós PostgreSQL, onde a evidência do cenário 1 mostra os dois `PREPARE TRANSACTION` e os dois "
             "`COMMIT PREPARED`.")

    H2("3.3 Garantias ACID e visibilidade no 2PC")
    tabela(doc, "Garantias de transacção e visibilidade dos saldos", ["Propriedade", "Como é garantida"], [
        ["Atomicidade da decisão", "Todos os participantes recebem a mesma decisão durável. Um voto NÃO leva ao aborto e à "
                                  "reversão nos participantes preparados."],
        ["Consistência", "As restrições impedem valores negativos e movimentos duplicados. Após a recuperação o total "
                         "observado foi de 10 600,00 EUR."],
        ["Isolamento local", "Cada participante mantém os bloqueios de escrita até aplicar a decisão. Leituras de nós "
                            "diferentes podem observar estados confirmados em instantes diferentes."],
        ["Durabilidade", "A preparação fica no disco de cada nó (pg_twophase) e sobrevive a reinícios (cenário 6); a "
                         "decisão fica no WAL do db-coordenador, num volume persistente (cenário 7)."],
    ], [3.2, 13.4])
    par(doc, "No cenário 6, o nó Europa aplicou o COMMIT enquanto o nó América ainda estava preparado. "
             "Enquanto dura a indisponibilidade, a transferência fica `COMMIT_DECIDIDO` e um saldo regional "
             "pode já reflectir a alteração. Assim que o participante volta a responder, a recuperação repete "
             "a decisão comum. O estado passa a `CONCLUIDA` após a confirmação de todos os participantes.")

    H2("3.4 Falhas, recuperação e bloqueio")
    tabela(doc, "Comportamento e evidências perante falhas", ["Momento da falha", "Comportamento", "Prova"], [
        ["Nó em baixo antes da preparação", "O primeiro nó falha (NO_INDISPONIVEL); nenhum prepara; ABORT; HTTP 503", "Cenário 5a"],
        ["Nó cai durante a preparação", "Voto NÃO; os nós já preparados fazem ROLLBACK PREPARED; HTTP 503", "Cenário 5b"],
        ["Resposta ao PREPARE perdida", "Participante INCERTO; decisão ABORT; ROLLBACK PREPARED repetido até o nó responder", "Código"],
        ["Nó cai depois da decisão", "Estado COMMIT_DECIDIDO (HTTP 202, pendente_em); a recuperação repete COMMIT PREPARED a cada 5 s", "Cenário 6a"],
        ["Indisponibilidade simulada durante a confirmação", "O contentor é pausado. Quando volta a responder, a recuperação aplica o COMMIT pendente", "Cenário 6b"],
        ["Coordenador cai depois da decisão", "No arranque, repete a decisão gravada nos dois nós", "Cenário 7a"],
        ["Coordenador cai antes da decisão", "Abort presumido: sem decisão gravada ninguém confirmou, logo é seguro desfazer", "Cenário 7b"],
        ["Transacção preparada sem registo", "ROLLBACK PREPARED (órfã)", "Código"],
        ["Banco parceiro em baixo", "A transferência conclui; confirmação POR_ENVIAR e reenviada", "Cenário 11"],
    ], [4.4, 9.8, 2.4])
    par(doc, "**Timeout de comunicação versus decisão.** Um timeout significa \"não sei o que aconteceu\", nunca "
             "\"falhou\". Se o coordenador não responder à API, esta devolve HTTP 504 com \"resultado DESCONHECIDO\" "
             "e o cliente repete com a mesma chave de idempotência ou consulta `GET /transferencias?chave=` "
             "(cenário 7a). Dentro do coordenador, um timeout na fase 1 permite ainda decidir ABORT (não há decisão), "
             "mas um timeout na fase 2 nunca altera a decisão gravada: o nó fica pendente e o comando é repetido.")
    par(doc, "**Comportamento bloqueante.** Um participante preparado não sabe se os outros prepararam, por isso não "
             "pode confirmar nem desfazer sozinho. Se o coordenador cair entre a preparação e a fase 2, as linhas "
             "envolvidas ficam bloqueadas até ele voltar: o cenário 7a mostra um `UPDATE` directo na conta EU-1002 a "
             "falhar com `lock timeout` enquanto o coordenador está em baixo. A documentação do PostgreSQL alerta "
             "precisamente para não deixar transacções preparadas por muito tempo (PostgreSQL Global Development Group, s.d.-e). As condições para recuperar o "
             "progresso são: o registo do coordenador sobreviver (volume persistente), o coordenador voltar a "
             "arrancar e conseguir falar com os nós. O 3PC e os protocolos de consenso (Paxos, Raft) replicam o "
             "coordenador para reduzir este bloqueio, a custo de mais mensagens (Van Steen & Tanenbaum, 2023).")

    H2("3.5 Concorrência e idempotência")
    par(doc, "**Saldo nunca negativo.** O débito é `UPDATE contas SET saldo = saldo - m WHERE id = x AND titular = u AND "
             "saldo >= m`. O `UPDATE` bloqueia a linha; uma segunda transferência sobre a mesma conta espera e, quando "
             "a primeira termina, o PostgreSQL reavalia a condição com o saldo novo. A restrição `CHECK (saldo_centimos "
             ">= 0)` é a última defesa. No cenário 3, dez pedidos simultâneos de 50,00 sobre uma conta com saldo para "
             "um número limitado deles, metade pela api-1 e metade pela api-2, produzem exactamente esse número de "
             "transferências concluídas e um débito por cada uma.")
    par(doc, "**Bloqueio mútuo distribuído.** A primeira versão preparava os dois nós em paralelo. No teste de "
             "concorrência, 8 de 10 transferências abortaram por `lock_timeout`: uma transacção ficava com a linha no "
             "Europa e outra com a linha no América, cada uma à espera da outra, e nenhum PostgreSQL via o ciclo, "
             "porque cada um só conhece os seus bloqueios. A correcção foi adquirir os recursos por uma ordem global "
             "fixa (todos os nós pela ordem Europa, América, e as contas ordenadas dentro de cada nó), o que elimina "
             "os ciclos de espera. O `lock_timeout` de 5 s mantém-se como protecção.")
    par(doc, "**Idempotência.** O cliente envia `Idempotency-Key` com cada transferência. O coordenador insere a "
             "transferência com `INSERT ... ON CONFLICT (utilizador, chave_idempotencia) DO NOTHING`; a unicidade é "
             "garantida pelo PostgreSQL, por isso dois pedidos simultâneos com a mesma chave nunca criam duas "
             "transferências. Uma repetição devolve a transferência existente (`repetido: true`); a mesma chave com "
             "outros dados é detectada pela comparação do resumo SHA-256 dos campos do pedido e recusada com HTTP 409 "
             "(cenário 4).")

    H2("3.6 Linguagem de programação e concorrência")
    par(doc, "Os serviços principais estão em Python 3.12. No CPython, o GIL garante que só uma thread executa bytecode "
             "Python de cada vez, mas é libertado durante as operações de entrada e saída (Python Software Foundation, s.d.). Estes serviços passam "
             "quase todo o tempo à espera da rede e das bases de dados, por isso a concorrência é real. A "
             "implementação usa quatro mecanismos:")
    topicos(doc, [
        "**Threads (API e autenticação).** Os endpoints são funções normais; o FastAPI corre cada pedido numa thread de "
        "um pool. Enquanto uma thread espera pelo PostgreSQL, as outras avançam. A auditoria usa ainda uma thread "
        "dedicada que publica os eventos no DFS, acordada por um `threading.Event`.",
        "**Tarefas assíncronas (coordenador).** Um único ciclo de eventos asyncio atende muitas transferências ao mesmo "
        "tempo: em cada `await` (rede, base de dados) passa a outra tarefa. A fase 2 aplica a decisão nos dois nós em "
        "paralelo com `asyncio.gather`; a recuperação é uma tarefa permanente que corre a cada 5 s; os timeouts usam "
        "`asyncio.timeout`. O estado em memória (`em_curso`, pausas) só é tocado pelo ciclo de eventos, por isso não "
        "precisa de lock.",
        "**Conexões.** Cada serviço usa pools psycopg que limitam as ligações simultâneas por nó (os pedidos a mais "
        "esperam na fila). Escolheu-se o pool sem ligações em repouso (`NullConnectionPool`), que abre uma ligação nova "
        "por operação (Psycopg, s.d.-a): um pool normal, depois de falhas seguidas, espaça as novas tentativas em backoff "
        "exponencial (Psycopg, s.d.-a), e o ensaio mostrou que isso deixava o coordenador sem ligação ao nó América vários segundos "
        "depois de ele voltar. O coordenador tem ainda pools separados para preparar e para decidir, para que um "
        "`COMMIT PREPARED` nunca fique à espera de uma ligação ocupada por uma preparação bloqueada.",
        "**Bloqueios.** Na base de dados: bloqueios de linha do `UPDATE`, mantidos pelas transacções preparadas até à "
        "decisão, com `lock_timeout` de 5 s; e a restrição `UNIQUE` como bloqueio da idempotência. No Java, um pool de "
        "4 threads atende os pedidos e os registos ficam num `ConcurrentHashMap` com `computeIfAbsent` atómico.",
    ])
    par(doc, "Para trabalho intensivo de CPU, o GIL seria uma limitação e usar-se-iam processos (`multiprocessing`) ou "
             "mais instâncias, como as duas APIs. O Java e o Go têm threads ou corrotinas executadas em paralelo real, "
             "mas o Python foi preferido pela maturidade das bibliotecas usadas (FastAPI, psycopg, cryptography) e "
             "pela clareza do código, que é mais importante num protótipo que tem de ser explicado.")

    # ---------------------------------------------------------------- 4
    H1("4. Parte 3: interoperabilidade e serviços Web")
    H2("4.1 API REST")
    par(doc, "O núcleo expõe uma API REST com JSON sobre HTTPS, implementada em FastAPI, que gera automaticamente a "
             "especificação OpenAPI e a interface Swagger em `/docs`. As duas instâncias são a mesma imagem com "
             "identidades diferentes (`INSTANCIA=api-1` ou `api-2`, cada uma com a sua chave de assinatura) e "
             "devolvem o cabeçalho `X-Instancia`, que mostra qual respondeu.")
    tabela(doc, "Operações REST documentadas", ["Método e caminho", "Descrição"], [
        ["POST /api/v1/autenticacao/token (auth)", "Autenticação; devolve o JWT"],
        ["GET /api/v1/contas, /contas/{id}, /contas/{id}/saldo", "Contas e saldo (só o titular)"],
        ["GET /api/v1/contas/{id}/movimentos", "Histórico"],
        ["POST /api/v1/transferencias (Idempotency-Key)", "Transferência; 201, 202 (pendente), 409, 422, 503, 504"],
        ["GET /api/v1/transferencias[?chave=], /{id}", "Estado, participantes, confirmação do parceiro"],
        ["GET /api/v1/transferencias/{id}/auditoria", "Eventos da transferência no DFS"],
        ["GET /api/v1/parceiro/transferencias/{id}", "Consulta no banco parceiro (Java)"],
        ["POST /api/v1/relatorios/extracto, GET /api/v1/relatorios[/{nome}]", "Extractos CSV no DFS"],
    ], [8.2, 8.4])
    captura_real(doc, "rev_12_openapi.png", "Swagger da API financeira, com as rotas de cadastro e token. "
                 "A especificação está também em docs/openapi/.", largura=15.0)

    H2("4.2 Módulo legado em Java e contrato XML")
    par(doc, "O banco parceiro (`banco-parceiro/src/BancoParceiro.java`) simula o sistema de um banco externo. Está "
             "escrito em Java 21 só com a biblioteca padrão: `HttpsServer` para o HTTPS, `DocumentBuilderFactory` para "
             "o XML e um ficheiro de texto para persistir os registos. Integra-se numa operação concreta: quando uma "
             "transferência fica CONCLUIDA, o coordenador envia-lhe uma `<confirmacaoTransferencia>` e guarda a "
             "referência devolvida (`BP-000001`); a API pode consultar esse registo. O contrato está formalizado em "
             "`banco-parceiro/contrato.xsd`.")
    codigo(doc, '''<confirmacaoTransferencia versao="1">                     Python -> Java  (POST /legado/confirmacoes)
  <id>0b9d6f7e-...</id><contaOrigem>EU-1001</contaOrigem><contaDestino>US-2001</contaDestino>
  <montanteCentimos>12550</montanteCentimos><moeda>EUR</moeda><concluidaEm>2026-11-19T10:00:00.000Z</concluidaEm>
</confirmacaoTransferencia>
<registoParceiro versao="1"><id>0b9d6f7e-...</id><referenciaParceiro>BP-000001</referenciaParceiro>
  <estado>REGISTADA</estado>...<recebidaEm>...</recebidaEm></registoParceiro>          Java -> Python (201 / 200)''')
    par(doc, "**Validação.** O Java recusa DTD e entidades externas (protecção contra XXE), exige todos os campos e "
             "valida-os com expressões regulares e `Instant.parse`; um erro devolve HTTP 400 com `<erro>`. O Python "
             "valida a resposta (elemento raiz, campos obrigatórios, formato da referência e identificador igual ao "
             "enviado). **Idempotência:** o mesmo identificador devolve sempre a mesma referência. **Indisponibilidade:** "
             "o Java não participa no 2PC, por isso a sua queda não impede transferências; a confirmação fica "
             "`POR_ENVIAR` e o ciclo de recuperação reenvia-a; a consulta pela API devolve HTTP 503 (cenário 11).")

    H2("4.3 OMA/OMG, CORBA e os serviços Web actuais")
    par(doc, "A Object Management Architecture (OMA) do Object Management Group (OMG) organiza um sistema distribuído "
             "em objectos que comunicam através de um Object Request Broker (ORB). O CORBA é a sua concretização: uma "
             "arquitectura aberta e independente de fabricantes para interoperabilidade entre sistemas diferentes, em "
             "que o ORB é o mecanismo básico pelo qual os objectos fazem pedidos de forma transparente a outros "
             "objectos, locais ou remotos (Object Management Group, 2021). As "
             "interfaces são descritas numa linguagem neutra (IDL), compilada para stubs e skeletons em cada "
             "linguagem, e a OMA acrescenta serviços de objectos comuns (nomes, eventos, transacções, segurança).")
    tabela(doc, "Conceitos OMG/OMA e mecanismos do protótipo", ["Conceito OMA/CORBA", "Equivalente no Global-Scale", "Diferença"], [
        ["ORB (encaminha invocações, esconde a localização)", "HTTP/HTTPS + DNS do Docker; extra_hosts em dois PCs",
         "Não há broker central: cada serviço chama o outro pelo nome"],
        ["IDL (contrato neutro)", "OpenAPI gerado pelo FastAPI; XSD do contrato XML",
         "Descreve recursos e documentos, não métodos de objectos"],
        ["Stubs/skeletons gerados", "Modelos Pydantic; DOM no Java", "Contrato textual (JSON/XML) em vez de binário (GIOP/IIOP)"],
        ["Naming Service", "DNS interno do Docker", "Nomes de serviços, não de objectos"],
        ["Object Transaction Service", "Coordenador 2PC com registo durável", "Implementado na aplicação, sobre o PostgreSQL"],
        ["Security Service", "TLS, JWT RS256, assinaturas RSA-PSS", "Normas Web (RFC) em vez de especificação OMG"],
        ["Referência de objecto remoto com estado", "Pedidos sem estado com token", "REST é stateless (Fielding, 2000)"],
    ], [4.8, 5.8, 6.0])
    par(doc, "A influência é directa: a ideia de um contrato independente da linguagem (IDL) reaparece no OpenAPI e no "
             "Protocol Buffers do gRPC; a transparência de localização do ORB reaparece nos nomes de serviço, nos "
             "service meshes e nos gateways; e os serviços de objectos tornaram-se serviços de plataforma (descoberta, "
             "mensagens, identidade). As diferenças explicam a mudança: o CORBA acoplava cliente e servidor ao mesmo "
             "modelo de objectos e a um protocolo binário que atravessava mal firewalls; o REST impõe uma interface "
             "uniforme e comunicação sem estado, em que cada pedido contém toda a informação necessária (Fielding, 2000), o que "
             "facilita intermediários, cache e escala horizontal (as duas APIs aceitam qualquer pedido porque o token "
             "viaja em cada um). No projecto, o banco parceiro em Java integra-se sem partilhar nenhuma biblioteca com o "
             "Python: basta o contrato XML, o que num ambiente CORBA exigiria um ORB compatível dos dois lados.")

    # ---------------------------------------------------------------- 5
    # ---------------------------------------------------------------- 4.4 interface Web
    H2("4.4 Interface gráfica Web")
    par(doc, "O sistema tem uma interface Web para operar e demonstrar a plataforma, servida pelas próprias instâncias da "
             "API (`https://localhost:8001/` e `:8002/`, ficheiros em `servicos/api/web/`). É uma aplicação de página única "
             "em HTML, CSS e JavaScript sem bibliotecas externas, que usa apenas a API REST pública documentada em OpenAPI: "
             "a interface é mais um cliente do serviço Web, como o `cliente.py` ou o Swagger. O login é encaminhado pela API "
             "para o nó emissor de tokens, e a página guarda o JWT apenas durante a sessão do separador.")
    tabela(doc, "Vistas da interface Web e requisitos demonstrados", ["Vista", "Requisito do exame que demonstra"], [
        ["Entrada", "Autenticação distribuída: JWT RS256 emitido pelo nó auth (palavra-passe com scrypt)"],
        ["Painel", "Saldos lidos nos dois fragmentos; contagem de transferências concluídas, pendentes e abortadas"],
        ["Contas", "Fragmentação por região (EU-xxxx no db-europa, US-xxxx no db-america); histórico de movimentos"],
        ["Transferir", "2PC passo a passo: preparação em cada nó (gid), decisão durável, confirmação e banco parceiro; "
                       "idempotência (repetir com a mesma chave)"],
        ["Monitor 2PC", "Estado do coordenador coerente com o de cada participante, actualizado a cada 3 s; detalhe com o "
                        "XML do banco Java e a auditoria do NFS"],
        ["Relatórios (DFS)", "Extracto escrito no NFS por uma instância e lido por qualquer uma (transparência de localização)"],
        ["Estado do sistema", "Os oito componentes verificados a cada 3 s; um nó derrubado na demonstração fica vermelho"],
        ["Segurança", "JWT descodificado (iss, aud, exp, sub) e resumo SHA-256 da última ordem assinada com RSA-PSS"],
    ], [3.6, 13.0])
    par(doc, "**Tolerância a falhas na própria interface.** Cada pedido vai para a instância que serviu a página; se ela não "
             "aceitar a ligação, a página repete o pedido na outra instância e mostra qual respondeu (cabeçalho "
             "`X-Instancia`). Uma transferência repetida assim leva a mesma `Idempotency-Key`, por isso nunca é executada "
             "duas vezes. Quando uma transferência fica COMMIT_DECIDIDO, a vista Transferir consulta o estado a cada 2 s e "
             "mostra-a a passar para CONCLUIDA quando o nó volta.")
    H2("4.5 Cadastro regional e ciclo da conta")
    par(doc, "O formulário envia nome, utilizador, palavra-passe e região para "
             "`POST /api/v1/autenticacao/cadastro`. O auth normaliza o identificador, acrescenta "
             "`.eu` ou `.us` e encaminha directamente a operação para o fragmento escolhido. O sufixo torna "
             "o login inequívoco e permite autenticar uma conta nova consultando apenas o nó da sua região.")
    par(doc, "A função PostgreSQL de cadastro insere a identidade e a conta EUR com saldo inicial de zero "
             "na mesma transacção. Uma sequência regional aloca o número da conta; a chave primária "
             "do utilizador arbitra pedidos concorrentes. O pedido que perde a corrida recebe HTTP 409. "
             "O papel de cadastro pode executar a função e as APIs conservam o papel de leitura. "
             "A palavra-passe é guardada sob a forma de hash scrypt com sal e fica fora da resposta HTTP.")
    par(doc, "O fluxo de abertura devolve HTTP 201 e o número da conta. O cliente confirma a identidade "
             "no formulário de login e vê imediatamente a conta no painel. A instalação limpa começa sem "
             "clientes. Para ensaios já publicados, `testes/preparar_dados.py` carrega os dados fictícios.")
    for nome, legenda in [
        ("rev_02_cadastro.png", "Cadastro no navegador, com escolha do fragmento Europa."),
        ("rev_03_cadastro_confirmado.png", "Cadastro confirmado pelo serviço auth. A página mostra a conta e preenche o login regional."),
        ("rev_04_painel.png", "Painel do cliente cadastrado. A nova conta regional abre com saldo de 0,00 EUR."),
    ]:
        if (CAPTURAS / nome).exists():
            captura_real(doc, nome, legenda, 15.0)

    H2("4.6 Laboratório de demonstração na interface")
    par(doc, "O menu Laboratório reúne os quatro ensaios pedidos pelo docente. Pode ser aberto no ecrã inicial "
             "e no menu da plataforma. Os identificadores e os montantes são fictícios. As operações financeiras "
             "com contas cadastradas têm o seu próprio fluxo e monitor.")
    tabela(doc, "Ensaios acessíveis no navegador", ["Aspecto", "Procedimento e verificação"], [
        ["Processamento e transacções", "Avançar o 2PC fase a fase, testar concorrência, simular aborto ou a queda após COMMIT, "
         "recuperar o nó e repetir a chave. A interface mostra os saldos, o crédito pendente e o diário."],
        ["Técnicas de segurança", "Assinar uma amostra no navegador com RSA-PSS, comparar o SHA-256 e mudar o montante. "
         "A API também devolve HTTP 401 à consulta de contas sem JWT."],
        ["Interoperabilidade", "Enviar JSON à API Python, que encaminha XML ao Java por HTTPS com certificado de cliente. "
         "O banco valida o documento em memória e responde em XML com HTTP 200 ou 400."],
        ["Base de dados distribuída", "Consultar a ligação PostgreSQL real escolhida pelo prefixo da conta fictícia e "
         "ver o TLS verify-full. A interface simula a indisponibilidade da América e permite consultar a Europa."],
    ], [4.2, 12.4])
    for ficheiro, legenda in [
        ("laboratorio_2pc.png", "Laboratório. Decisão COMMIT com o crédito pendente e o total da operação preservado."),
        ("laboratorio_seguranca.png", "Laboratório. A assinatura é recusada ao mudar o montante e a consulta sem JWT recebe HTTP 401."),
        ("laboratorio_xml.png", "Laboratório. A API Python envia XML ao parceiro Java, que aceita o contrato."),
        ("laboratorio_fragmentos.png", "Laboratório. A Europa responde por TLS durante uma queda simulada da América."),
    ]:
        captura_real(doc, ficheiro, legenda, 15.0)

    H1("5. Parte 4: técnicas de segurança")
    H2("5.1 Cifragem do canal (TLS)")
    par(doc, "O script `seguranca/gerar_materiais.py` cria uma autoridade certificadora (CA) de laboratório e um "
             "certificado por serviço, com o nome DNS do serviço no SAN (mais `localhost` para os testes no próprio "
             "PC). Todos os serviços Web só aceitam HTTPS: o uvicorn (auth, APIs, coordenador) e o `HttpsServer` do "
             "Java, que lê o certificado em PKCS#12. Os clientes Python confiam apenas na CA do laboratório e "
             "verificam o nome do servidor. A confiança nos dois computadores instala-se com `certutil` (Windows) "
             "ou `update-ca-certificates` (Linux), como descrito em `docs/DOIS_COMPUTADORES.md`.")
    par(doc, "Nos nós PostgreSQL: `ssl=on`, versão mínima TLS 1.2 e um `pg_hba.conf` com `hostssl ... scram-sha-256`, que "
             "só aceita ligações TCP com TLS, seguido de `hostnossl ... reject`, que recusa as restantes (PostgreSQL Global Development Group, s.d.-c). Os "
             "clientes usam `sslmode=verify-full`, que verifica a cadeia até à CA e que o nome do servidor coincide "
             "com o certificado, protegendo contra intermediários (PostgreSQL Global Development Group, s.d.-b). O cenário 0 prova as três situações: a ligação "
             "sem TLS é recusada, a ligação ao IP (nome que não está no certificado) é recusada, e as ligações dos "
             "serviços aparecem em `pg_stat_ssl` com TLS 1.3.")
    par(doc, "O resultado está no cenário 0 (secção 6 e `evidencias/00_ambiente_rede_tls.md`).")

    H2("5.2 Autenticação distribuída com JWT")
    par(doc, "O serviço `auth` é o nó emissor de tokens: verifica a palavra-passe no nó regional do utilizador e emite "
             "um JWT assinado com RS256, isto é, RSASSA-PKCS1-v1_5 com SHA-256 e chave RSA de 2048 bits (Jones, 2015). O token "
             "tem `iss` (quem o emitiu), `aud` (a quem se destina), `sub`, `regiao`, `iat`, `nbf`, `exp` (15 minutos) e "
             "`jti` (Jones et al., 2015). A chave privada só é montada no `auth`. As duas APIs e o coordenador recebem apenas a chave "
             "pública e validam o token de forma independente: assinatura, expiração, emissor e destinatário, com a "
             "lista de algoritmos fixa (o que recusa `none` e HS256). O cenário 9 mostra que, com o `auth` parado, a "
             "api-2 continua a aceitar um token válido; e que tokens assinados com outra chave, expirados, para outro "
             "destinatário, de outro emissor ou adulterados recebem HTTP 401.")
    H2("5.3 Autorização e palavras-passe")
    par(doc, "Só o titular pode consultar ou movimentar uma conta: a API compara o titular com o `sub` do token (HTTP "
             "403) e o próprio `UPDATE` do débito no participante inclui `AND titular = utilizador`. O coordenador "
             "recusa ordens cujo utilizador não seja o do token. As palavras-passe são guardadas com scrypt (N=2^14, "
             "r=8, p=5, sal aleatório de 16 bytes), uma das configurações recomendadas pela OWASP (OWASP Foundation, s.d.), e comparadas "
             "em tempo constante; um utilizador inexistente também calcula um hash, para o tempo de resposta não "
             "revelar quais os nomes válidos. Nas bases de dados, cada serviço usa um papel com o mínimo de "
             "privilégios: `gs_leitura` (só SELECT) para as APIs e a autenticação, `gs_transaccoes` para o coordenador.")
    H2("5.4 Integridade das mensagens: assinatura digital e SHA-256")
    par(doc, "Cada ordem de transferência que uma API envia ao coordenador é assinada (`servicos/comum/assinatura.py`):")
    topicos(doc, [
        "**Representação determinística:** os campos relevantes (id, chave de idempotência, utilizador, contas, montante "
        "em cêntimos, moeda, `emitido_em` e instância) em JSON canónico, com chaves ordenadas, sem espaços e em UTF-8. "
        "Os mesmos dados produzem sempre os mesmos bytes, seja qual for a ordem dos campos.",
        "**SHA-256:** resume esses bytes em 32 bytes. Qualquer alteração, mesmo de um dígito no montante, produz um "
        "resumo completamente diferente (cenário 10).",
        "**RSA-PSS:** a API assina o resumo com a sua chave privada (RSASSA-PSS, esquema probabilístico com sal "
        "aleatório (Moriarty et al., 2016)). O coordenador verifica com a chave pública dessa instância antes de qualquer alteração "
        "financeira; se a verificação falhar, responde 401 e regista a recusa na auditoria.",
    ])
    par(doc, "O SHA-256 garante a integridade (detecta a alteração) e a assinatura garante a autenticidade (só quem "
             "tem a chave privada da api-1 ou da api-2 a consegue produzir). Um hash sozinho não bastaria, porque um "
             "atacante que alterasse o montante podia recalcular o hash. Para detectar repetições, a mensagem inclui "
             "`emitido_em` (o coordenador recusa mensagens com mais de 120 s) e a chave de idempotência (uma repetição "
             "dentro da janela devolve a transferência existente, sem a duplicar).")
    H2("5.5 Identidade dos serviços junto do parceiro Java")
    par(doc, "O servidor Java valida a CA e o nome DNS do certificado de cliente para cada operação. "
             "A rota de confirmação autoriza o coordenador. As duas APIs podem consultar a confirmação "
             "após verificarem o JWT e a titularidade da transferência. Um cliente sem certificado ou com "
             "uma identidade inadequada para a operação recebe HTTP 403. A rota de saúde responde por HTTPS.")
    if (VALIDACAO / "115_mtls.md").exists():
        par(doc, "Sete verificações no serviço Java confirmaram a rejeição das chamadas sem certificado e "
                 "dos certificados com identidade inadequada. Nos casos autorizados, a consulta de um UUID "
                 "desconhecido recebeu 404 e um documento incompleto recebido do coordenador recebeu 400. "
                 "Registo em `evidencias/validacao-20261213/115_mtls.md`.")
    H2("5.6 Segredos e dados em repouso")
    par(doc, "A versão de entrega inclui `.env.example` e o script que gera palavras-passe, certificados "
             "e chaves locais. O Docker monta apenas os segredos de que cada serviço precisa em `/run/secrets/` "
             "(Docker, s.d.-b). O nó de autenticação recebe a chave privada do JWT. A chave privada da CA "
             "permanece fora dos contentores. As palavras-passe dos utilizadores são protegidas por scrypt.")
    par(doc, "A configuração `docker-compose.cifrado.yml` coloca as três bases PostgreSQL, os registos do banco "
             "parceiro, a exportação do NFS e as três filas de auditoria numa montagem cifrada. "
             "`scripts/compose-cifrado.sh` verifica no Linux se o destino é um ponto de montagem associado a "
             "um dispositivo cifrado pelo sistema e prepara os directórios num projecto Compose separado. "
             "O cliente NFS continua a usar a mesma exportação. A cifragem protege os ficheiros persistidos "
             "com a unidade fechada. O NFS usa `sec=sys` na rede interna.")
    par(doc, "Os oito volumes ficam associados à montagem cifrada. O perfil protege os dados em disco "
             "quando o dispositivo está fechado. Os logs mantidos pelo motor do Docker exigem uma área "
             "de dados também cifrada. A medição de 5 de Dezembro identificou D:/Docker/Dados/DockerDesktop.vhdx "
             "como disco da VM Docker Desktop e registou 0,0% de cifragem BitLocker na unidade D:.")
    if (VALIDACAO / "101_luks_integrado.md").exists():
        par(doc, "A revisão demonstrou a persistência na VM Linux do Docker Desktop. Uma transferência e "
                 "o extracto CSV foram gravados com os oito volumes numa montagem ext4 sobre LUKS2. "
                 "Após parar a aplicação, fechar e reabrir o dispositivo cifrado, a transferência manteve "
                 "a referência do parceiro e o CSV lido pela API 2 preservou o SHA-256. Consulte "
                 "`evidencias/validacao-20261213/101_luks_integrado.md`.")
        if (CAPTURAS / "rev_13_luks.png").exists():
            captura_real(doc, "rev_13_luks.png", "Validação LUKS2 com a aplicação e os ficheiros restaurados após reabertura.", 15.0)
    else:
        par(doc, "O ensaio anterior validou uma imagem LUKS isolada. O procedimento para gravar e "
                 "recuperar dados da aplicação está em `docs/ARMAZENAMENTO_CIFRADO.md`.")

    # ---------------------------------------------------------------- 6
    H1("6. Evidências de funcionamento")
    par(doc, "A tabela apresenta os resultados originais de 19 de Novembro de 2026. Os treze cenários passaram "
             "numa instalação limpa e novamente durante a recolha das capturas. Os cenários de falha usaram "
             "`stop`, `kill` e `start`. No cenário 6b, `pause` suspendeu o contentor América para simular "
             "a indisponibilidade. O programa `testes/cenarios.py` lê saldos nos nós PostgreSQL e guarda as "
             "verificações em Markdown e JSON. O anexo B distingue o ensaio original das verificações da revisão.")
    prova = {
        0: "Redes, IP, DNS; TLS 1.3 nas ligações ao PostgreSQL; ligação sem TLS ou com outro nome recusada",
        1: "Débito no Europa e crédito no América; PREPARE e COMMIT PREPARED nos dois nós; referência do Java",
        2: "Voto NÃO por saldo insuficiente; validações de conta, montante, casas decimais e moeda",
        3: "10 pedidos simultâneos: passam só os que o saldo permite; nunca negativo",
        4: "A mesma chave devolve a mesma transferência; outra quantia com a mesma chave dá 409",
        5: "Nó em baixo antes e durante a preparação: ABORT e ROLLBACK PREPARED; saldos intactos",
        6: "Nó cai ou deixa de responder depois do COMMIT: transacção preparada sobrevive e conclui",
        7: "Coordenador cai: repete o COMMIT gravado ou faz abort presumido; linhas bloqueadas entretanto",
        8: "api-1 parada: o cliente usa a api-2 com o mesmo token",
        9: "Tokens forjados, expirados ou de outro destinatário: 401; conta de outro titular: 403",
        10: "Montante adulterado recusado (401) antes de tocar em saldos; ordem antiga recusada",
        11: "XML Python ↔ Java; XML inválido e XXE recusados; Java em baixo e confirmação reenviada",
        12: "api-1 escreve no NFS, api-2 lê; com o NFS em baixo os eventos esperam e são publicados",
    }
    linhas = []
    for n in range(0, 13):
        d = ev.get(n)
        ok = f"{sum(1 for _, o in d['verificacoes'] if o)}/{len(d['verificacoes'])}" if d else "-"
        linhas.append([str(n), CENARIOS[n][0], prova[n], ("PASSOU " if d and d["passou"] else "FALHOU ") + ok if d else "-"])
    d99 = ev.get(99)
    tabela(doc, "Resultados dos cenários no ensaio original", ["N.º", "Cenário", "Resultado observado", "Verificações"], linhas,
           [0.9, 4.3, 8.7, 2.7])
    if d99:
        saldos_finais = json.loads(d99["blocos"].get("Saldos finais", "{}") or "{}")
        par(doc, "**Verificação global no final da execução.** Resultado " +
                 ("PASSOU" if d99["passou"] else "FALHOU") + ". A soma de todos os saldos mantém-se em 10 600,00 EUR, "
                 "nenhum saldo é negativo, cada transferência CONCLUIDA tem exactamente um débito e um crédito, as "
                 "ABORTADA não têm movimentos e não fica nenhuma transacção preparada por resolver. Saldos finais: " +
                 ", ".join(f"{c} {v}" for c, v in saldos_finais.items()) + ".")
    par(doc, "No cenário 3, seis dos dez pedidos simultâneos foram confirmados. Os seis concluídos levaram "
             "entre 3,10 e 8,06 segundos, com uma mediana de 5,4 segundos no ambiente documentado. "
             "As capturas seguintes mostram a recuperação do nó América e do coordenador. O anexo B "
             "indica os ficheiros de prova por requisito.")
    par(doc, "Na revisão, os 34 testes unitários passaram. Dois pedidos REST simultâneos devolveram extractos "
             "distintos e a api-2 leu os dois CSV completos num ensaio com armazenamento local partilhado. "
             "Em Docker, os dois fragmentos PostgreSQL responderam por TLS 1.3 com verificação de certificado "
             "e nome. O registo completo está em `evidencias/REVISAO.md`.")
    par(doc, 'A 5 de Dezembro de 2026, o cenário 12 passou as 11 verificações em 38,4 s. Os nós A e B eram dois projectos Compose no mesmo computador. Às 20:27:29 UTC, a api-1 criou dois extractos de EU-1001 com nomes distintos (HTTP 201). A api-2 leu ambos em paralelo (HTTP 200). Cada CSV no servidor NFS tinha 227 bytes e registava o saldo de 4 999,00 EUR. Durante a paragem do NFS, a transferência concluiu e oito eventos ficaram na fila do coordenador. Com o regresso do NFS, a fila esvaziou e a auditoria ficou disponível. Os CSV e os registos da execução encontram-se em evidencias/windows-20261205/.')

    H2("6.1 Revisão do intervalo crítico do 2PC")
    par(doc, "Antes de enviar `PREPARE TRANSACTION`, o coordenador regista `A_PREPARAR` no seu diário durável. "
             "Ao recuperar uma decisão ABORT, pesquisa no PostgreSQL o GID de participantes incertos, "
             "incluindo registos antigos `POR_PREPARAR`. Um bloqueio consultivo de sessão ordena o "
             "envio do PREPARE e a consulta de recuperação. O coordenador repete a resolução quando o nó "
             "está indisponível, terminando a ordem em `ABORTADA` após confirmar que o GID ficou resolvido.")
    continuacao = VALIDACAO / "118_recuperacao_completa.json"
    if continuacao.exists():
        resultado = json.loads(continuacao.read_text(encoding="utf-8"))
        campos = ("saldos_originais_centimos", "saldos_apos_aborto_centimos", "saldos_apos_nova_ordem_centimos")
        tabela(doc, "Saldos lidos nos dois PostgreSQL após a queda (EUR)",
               ["Conta", "Antes", "Após aborto", "Após nova ordem"],
               [[conta, *(f"{resultado[campo][conta] / 100:.2f}".replace(".", ",") for campo in campos)]
                for conta in resultado[campos[0]]], [4.1, 4.1, 4.1, 4.3])
        total = f"{resultado['total_final_centimos'] / 100:,.2f}".replace(",", " ").replace(".", ",")
        par(doc, "O coordenador foi derrubado com o GID em `pg_prepared_xacts` e o participante Europa em "
                 "`A_PREPARAR`. O arranque por Compose excedeu o tempo de espera do script. O contentor foi "
                 "iniciado directamente e a continuação do ensaio confirmou que a ordem ficou ABORTADA, "
                 "sem movimentos, com saldos intactos e nenhuma preparação por resolver. Uma nova ordem de "
                 f"1,25 EUR das mesmas contas concluiu. O total global antes e depois dessa nova ordem foi {total} EUR.")
        par(doc, "O cenário 14 regista a queda e a primeira resposta HTTP. O log 117 contém o "
                 "`ROLLBACK PREPARED`. O ficheiro 118 documenta os estados e saldos consultados na "
                 "continuação. O ficheiro 116 mostra também a recuperação de um GID associado ao estado "
                 "legado `POR_PREPARAR`.")
    par(doc, "A suite local passou 37 testes unitários, incluindo três verificações do protocolo "
             "para a ordem da escrita durável e a resolução de preparações em estados novos e legados.")
    H2("6.2 Transferência, falha e recuperação")
    if (CAPTURAS / "rev_07_commit_pendente.png").exists() and (CAPTURAS / "rev_08_commit_recuperado.png").exists():
        par(doc, "As capturas foram obtidas no Microsoft Edge. O operador provisionou fundos de teste para "
                 "a transferência. Durante a paragem na fase de confirmação, a Europa já tinha aplicado o débito. "
                 "Ao regressar a América, a mesma ordem passou de COMMIT_DECIDIDO para CONCLUIDA.")
    else:
        par(doc, "O cenário 6 original documenta a visibilidade do débito europeu durante "
                 "COMMIT_DECIDIDO e a conservação dos saldos quando o crédito americano é confirmado.")
    for nome, legenda in [
        ("rev_05_transferencia.png", "Transferência Europa → América com os participantes confirmados e a referência do parceiro."),
        ("rev_07_commit_pendente.png", "Decisão COMMIT durável durante a indisponibilidade do fragmento América."),
        ("rev_08_commit_recuperado.png", "A mesma transferência após recuperar a confirmação na América."),
        ("rev_09_extracto_dfs.png", "Extracto CSV publicado no NFS com o saldo e os movimentos da conta."),
    ]:
        if (CAPTURAS / nome).exists():
            captura_real(doc, nome, legenda, 15.0)
    if (CAPTURAS / "rev_06_xml_auditoria.png").exists():
        captura_real(doc, "rev_06_xml_auditoria.png",
                     "Confirmação XML devolvida pelo banco Java e eventos da transferência lidos do DFS.", 9.0)
    if not (CAPTURAS / "rev_09_extracto_dfs.png").exists():
        captura_real(doc, "cenario_12_1.png", "Escrita e leitura no NFS, no ensaio original.", 15.0)
    if not (CAPTURAS / "rev_05_transferencia.png").exists():
        captura_real(doc, "ui_04_transferencia_2pc.png", "Ensaio original no Edge. Transferência confirmada nos dois fragmentos, com referência XML.", 15.0)
    if not (CAPTURAS / "rev_07_commit_pendente.png").exists():
        captura_real(doc, "cenario_06_1.png", "Ensaio original: paragem do fragmento América durante a confirmação.", 15.0)

    # ---------------------------------------------------------------- 7
    H1("7. Requisitos, implementação e validação")
    tabela(doc, "Proveniência das evidências por execução", ["Execução", "Ambiente", "Prova principal"], [
        ["Original, 19 de Novembro", "Docker Compose num anfitrião", "Cenários 0–12, invariantes e capturas históricas"],
        ["Revisão, 5 de Dezembro", "Dois projectos Compose no mesmo anfitrião Windows", "windows-20261205/12_dfs_nfs.md"],
        ["Revisão, 13 de Dezembro", "Clone de validação em Docker Desktop e Edge", "Cadastro, identidade TLS do parceiro e resumo de validação"],
        ["Demonstração física prevista", "Dois computadores, com relógios verificados por NTP", "Roteiro para desligar a rede do PC B e verificar COMMIT e saldos"],
    ], [4.0, 5.4, 7.2])
    tabela(doc, "Rastreabilidade dos requisitos e das evidências", ["Requisito", "Ficheiro ou configuração", "Evidência"], [
        ["Limitações do centralizado", "Secção 2.1", "-"],
        ["SO modernos em contentores, IP, portas, DNS", "docker-compose.yml (networks, ipv4_address)", "Cenário 0"],
        ["Dois nós regionais em projectos distintos", "distribuido/pc-a.yml, pc-b.yml", "Ensaio Docker local (evidência 13)"],
        ["Sincronização de relógios", "UTC partilhado nos contentores; medir NTP em ambos os anfitriões na defesa", "Secção 2.4. Ensaio físico previsto"],
        ["DFS (NFS) para auditoria e relatórios", "nfs/, volume dfs, comum/auditoria.py", "Cenário 12"],
        ["Instruções do servidor e clientes NFS", "docs/DOIS_COMPUTADORES.md (Servidor e clientes NFS)", "-"],
        ["Acesso concorrente no DFS", "Um ficheiro por evento, UUID nos CSV, rename atómico", "Revisão: windows-20261205/12_dfs_nfs.md"],
        ["BD fragmentada Europa/América", "bd/europa, bd/america, config.no_da_conta", "Cenário 1"],
        ["Transferência entre nós diferentes com 2PC", "coordenador/dois_fases.py", "Cenários 1, 5, 6, 7"],
        ["Falhas antes, durante a preparação e na confirmação", "preparar(), _aplicar_no(), recuperar()", "Originais 5 e 6; cenário 14 da revisão"],
        ["Timeout de comunicação distinto da decisão", "api/main.py (504 DESCONHECIDO), asyncio.timeout na fase 2", "Cenários 6b, 7a"],
        ["max_prepared_transactions", "docker-compose.yml (command do PostgreSQL)", "Cenário 0"],
        ["Decisão durável e recuperação", "decidir(), recuperar(), db-coordenador", "Cenários 6, 7"],
        ["Concorrência sem saldo negativo", "_operacao() (UPDATE condicional), CHECK", "Cenário 3"],
        ["Idempotência e reutilização da chave", "registar_ou_obter(), hash_pedido()", "Cenário 4"],
        ["Justificação da linguagem", "Secção 3.6", "-"],
        ["API REST/JSON com OpenAPI", "servicos/api/main.py, /docs, docs/openapi/*.json", "Todos os cenários"],
        ["Interface gráfica e cadastro", "servicos/api/web/, autenticacao/main.py e 03-cadastro.sh", "Secções 4.4–4.5, cenário 14 da revisão"],
        ["Módulo noutra tecnologia (Java) com XML e mTLS", "banco-parceiro/, comum/contrato_parceiro.py", "Cenário 11 e secção 5.5"],
        ["Análise OMA/OMG", "DNS, OpenAPI/XSD, 2PC", "Secção 4.3"],
        ["TLS nos serviços Web e na BD", "comum/servidor.py, bd/pg_hba.conf, comum/bd.py", "Cenário 0"],
        ["Nó emissor de tokens e validação independente", "autenticacao/main.py, comum/tokens.py", "Cenário 9"],
        ["Assinaturas/hashes nas mensagens", "comum/assinatura.py", "Cenário 10"],
        ["Cifragem em repouso", "docker-compose.cifrado.yml, scripts/compose-cifrado.sh", "Revisão: validacao-20261213/101_luks_integrado.md"],
        ["Credenciais geradas localmente", ".gitignore, .env.example, seguranca/gerar_materiais.py", "Conteúdo do pacote revisto"],
        ["Código, Compose e README", "Repositório de origem e pacote revisto", "Anexo A"],
        ["Demonstração: derrubar nós", "docs/ROTEIRO_DEFESA.md, testes/lab.py", "Cenários 5 a 8, 11, 12"],
    ], [5.8, 7.2, 3.6])

    # ---------------------------------------------------------------- 8
    H1("8. Limitações e trabalho futuro")
    topicos(doc, [
        "**Coordenador único.** Se cair depois de os nós prepararem, as linhas ficam bloqueadas até voltar (bloqueio do "
        "2PC). Replicar o registo do coordenador com consenso (Raft) ou usar 3PC reduziria esse tempo.",
        "**NFS único.** Durante uma falha do servidor NFS a auditoria não pode ser lida (os eventos ficam em espera). "
        "GlusterFS ou CephFS dariam replicação.",
        "**Sem replicação dos nós regionais.** A queda de um nó impede as transferências dessa região até ele voltar. "
        "Uma réplica em streaming por região aumentaria a disponibilidade das leituras.",
        "**Uma só moeda (EUR)** e sem conversão cambial.",
        "**Protecção dos volumes.** O perfil de cifragem requer uma montagem desbloqueada na máquina Linux "
        "que executa o Docker. O NFS usa `sec=sys` na rede interna.",
        "**Sem balanceador de carga:** o failover é feito pelo cliente; em produção usar-se-ia um balanceador replicado.",
        "**Ambiente de simulação.** Os dois nós regionais foram demonstrados em contentores Docker "
        "num único anfitrião (evidência 13). A demonstração em duas máquinas físicas inclui registar a fonte NTP "
        "e a hora UTC de cada anfitrião e interromper a ligação do PC B após a decisão COMMIT.",
    ])

    doc.add_heading("9. Conclusão", level=1)            # na mesma pagina das limitacoes
    par(doc, "A plataforma demonstrou transferências entre os fragmentos Europa e América, com interoperabilidade "
             "Python–Java, autenticação distribuída e auditoria partilhada. Os testes originais observaram "
             "aborto antes e durante a preparação, recuperação após falha na confirmação e reinício do "
             "coordenador antes e depois da decisão. Ao terminar a recuperação, o total manteve-se em 10 600,00 EUR. "
             "As dezasseis transferências concluídas tinham um débito e um crédito cada e as nove abortadas "
             "ficaram sem movimentos. A revisão corrigiu a colisão de extractos e acrescentou a configuração "
             "para armazenamento cifrado. Os ensaios documentam a janela de confirmação parcial e o bloqueio "
             "de operações enquanto um participante ou o coordenador está indisponível.")

    H1("Referências")
    refs = [
        ("Docker. (s.d.-a). ", "Compose file reference: Services.", " https://docs.docker.com/reference/compose-file/services/"),
        ("Docker. (s.d.-b). ", "Manage secrets securely in Docker Compose.", " https://docs.docker.com/compose/how-tos/use-secrets/"),
        ("Fielding, R. T. (2000). ", "Architectural styles and the design of network-based software architectures.",
         " [Tese de doutoramento, University of California, Irvine]. https://ics.uci.edu/~fielding/pubs/dissertation/rest_arch_style.htm"),
        ("Instituto Superior de Transportes e Comunicações. (2026a). ", "Estrutura do relatório de exame prático.", " [Guia da disciplina]."),
        ("Instituto Superior de Transportes e Comunicações. (2026b). ", "Exame normal: Prática.", " [Enunciado da disciplina]."),
        ("Instituto Superior de Transportes e Comunicações. (2026c). ", "Exame prático: O que o docente espera ver.", " [Guia da disciplina]."),
        ("Jones, M. (2015). ", "JSON Web Algorithms (JWA)", " (RFC 7518). Internet Engineering Task Force. https://doi.org/10.17487/RFC7518"),
        ("Jones, M., Bradley, J., & Sakimura, N. (2015). ", "JSON Web Token (JWT)", " (RFC 7519). Internet Engineering Task Force. https://doi.org/10.17487/RFC7519"),
        ("Moriarty, K., Kaliski, B., Jonsson, J., & Rusch, A. (2016). ", "PKCS #1: RSA cryptography specifications version 2.2",
         " (RFC 8017). Internet Engineering Task Force. https://doi.org/10.17487/RFC8017"),
        ("NFS-Ganesha. (s.d.). ", "NFS-Ganesha", " [Código-fonte]. GitHub. https://github.com/nfs-ganesha/nfs-ganesha"),
        ("Object Management Group. (2021). ", "Common Object Request Broker Architecture (CORBA)", " (Versão 3.4). https://www.omg.org/spec/CORBA/"),
        ("OWASP Foundation. (s.d.). ", "Password storage cheat sheet.", " https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html"),
        ("PostgreSQL Global Development Group. (s.d.-a). ", "COMMIT PREPARED.", " https://www.postgresql.org/docs/17/sql-commit-prepared.html"),
        ("PostgreSQL Global Development Group. (s.d.-b). ", "Libpq: SSL support.", " https://www.postgresql.org/docs/17/libpq-ssl.html"),
        ("PostgreSQL Global Development Group. (s.d.-c). ", "The pg_hba.conf file.", " https://www.postgresql.org/docs/17/auth-pg-hba-conf.html"),
        ("PostgreSQL Global Development Group. (s.d.-d). ", "pg_prepared_xacts.", " https://www.postgresql.org/docs/17/view-pg-prepared-xacts.html"),
        ("PostgreSQL Global Development Group. (s.d.-e). ", "PREPARE TRANSACTION.", " https://www.postgresql.org/docs/17/sql-prepare-transaction.html"),
        ("PostgreSQL Global Development Group. (s.d.-f). ", "Resource consumption.", " https://www.postgresql.org/docs/17/runtime-config-resource.html"),
        ("Psycopg. (s.d.-a). ", "Connection pools.", " https://www.psycopg.org/psycopg3/docs/advanced/pool.html"),
        ("Psycopg. (s.d.-b). ", "Transactions management.", " https://www.psycopg.org/psycopg3/docs/basic/transactions.html"),
        ("Python Software Foundation. (s.d.). ", "Glossary: Global interpreter lock.", " https://docs.python.org/3/glossary.html#term-global-interpreter-lock"),
        ("Van Steen, M., & Tanenbaum, A. S. (2023). ", "Distributed systems", " (4.ª ed.). https://www.distributed-systems.net/index.php/books/ds4/"),
    ]
    for autor_data, titulo, fonte in refs:
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Cm(1.27)
        p.paragraph_format.first_line_indent = Cm(-1.27)
        p.paragraph_format.space_after = Pt(4)
        p.paragraph_format.line_spacing = 1.05
        for texto, italico in ((autor_data, False), (titulo, True), (fonte, False)):
            r = p.add_run(texto)
            r.italic = italico
            r.font.size = Pt(9.5)

    H1("Anexos e apêndices")
    H2("Anexo A. Código e configuração")
    par(doc, "Repositório do Global-Scale System. " + REPOSITORIO)
    if VERSAO:
        par(doc, "Commit do código e dos procedimentos de validação associados a esta edição. "
                 + REPOSITORIO + "/commit/" + VERSAO)
    par(doc, "A revisão acompanha este relatório no pacote de código. Os ficheiros abaixo encontram-se na "
             "pasta do projecto e descrevem o ambiente e a sua reprodução.")
    topicos(doc, [
        "`README.md` e `docker-compose.yml` — dependências, arranque, redes bridge, portas, volumes e DNS.",
        "`distribuido/pc-a.yml`, `distribuido/pc-b.yml` e `docs/DOIS_COMPUTADORES.md` — ensaio em dois projectos Docker.",
        "`nfs/ganesha.conf` e `bd/pg_hba.conf` — exportação NFSv4 e filtragem de ligações PostgreSQL.",
        "`bd/europa/`, `bd/america/` e `bd/coordenador/` — dados e esquema dos nós do 2PC.",
        "`docker-compose.cifrado.yml`, `scripts/compose-cifrado.sh` e `docs/ARMAZENAMENTO_CIFRADO.md` — volumes cifrados.",
        "`docs/openapi/` e `banco-parceiro/contrato.xsd` — contratos das interfaces HTTP e XML.",
    ])
    H2("Anexo B. Evidências e reprodução da demonstração")
    tabela(doc, "Ficheiros de evidência e âmbito dos ensaios", ["Verificação", "Ficheiros na pasta evidencias/"], [
        ["Ambiente, DNS e TLS", "00_ambiente_rede_tls.md"],
        ["Transferência normal e concorrência", "01_transferencia_sucesso.md, 03_concorrencia.md"],
        ["Falha e recuperação do 2PC", "05_falha_na_preparacao.md, 06_falha_na_confirmacao.md, 07_reinicio_coordenador.md"],
        ["Comutação da API, JWT e assinaturas", "08_queda_da_api.md, 09_token_e_autorizacao.md, 10_mensagem_adulterada.md"],
        ["Python e Java em XML", "11_python_java.md"],
        ["DFS, ensaio original", "12_dfs_nfs.md"],
        ["DFS concorrente, revisão de 5 de Dezembro", "windows-20261205/12_dfs_nfs.md"],
        ["Simulação com dois projectos Compose", "13_ensaio_dois_pcs.md"],
        ["Cadastro e janela crítica do 2PC, revisão de 13 de Dezembro", "validacao-20261213/14_cadastro_recuperacao.md, 117_recuperacao_coordenador.log e 118_recuperacao_completa.md"],
        ["LUKS2 e persistência após reabertura", "validacao-20261213/101_luks_integrado.md"],
        ["Dois computadores físicos, prova prevista", "Roteiro em docs/DOIS_COMPUTADORES.md"],
        ["Verificação global e instalação limpa", "99_invariantes.md, REPRODUCAO_LIMPA.md"],
        ["Validações efectuadas na revisão", "REVISAO.md, validacao-20261213/RESUMO_VALIDACAO.md"],
    ], [5.7, 10.9])
    par(doc, "O roteiro em `docs/ROTEIRO_DEFESA.md` cobre a execução bem-sucedida, o estado pendente e a "
             "recuperação após parar e voltar a iniciar o nó América. Para a hora, o roteiro indica como "
             "comparar o tempo UTC de dois contentores e consultar a sincronização no anfitrião.")
    indices_e_siglas(doc, inicio)


def main():
    ev = carregar_evidencias()
    CONSTRUIR.mkdir(parents=True, exist_ok=True)
    logo = str(CONSTRUIR / "logo.png")
    pathlib.Path(logo).write_bytes((AQUI / "isutc.png").read_bytes())
    fig = {"arq": png_de_svg(SVG_ARQ, "arquitectura"), "2pc": png_de_svg(SVG_2PC, "sequencia_2pc")}

    doc = Document()
    configurar_estilos(doc)
    s = doc.sections[0]
    s.page_width, s.page_height = Cm(21), Cm(29.7)
    s.left_margin = s.right_margin = Cm(2.2)
    s.top_margin = Cm(2.0)
    s.bottom_margin = Cm(1.8)
    s.different_first_page_header_footer = True
    contorno_primeira_pagina(s)
    rodape = s.footer.paragraphs[0]
    rodape.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    r = rodape.add_run("Global-Scale System — Kenneth Dembele, LECC31  ·  página ")
    r.font.size = Pt(9)
    campo(rodape, "PAGE", "1")
    capa(doc, logo)
    folha_de_rosto(doc)
    conteudo(doc, fig, ev)
    destino = pathlib.Path(os.environ.get("GS_RELATORIO", RAIZ / "docs" / "Relatorio_Tecnico_Global-Scale.docx"))
    doc.save(str(destino))
    print(destino, f"({len(ev)} evidencias)")


if __name__ == "__main__":
    main()
