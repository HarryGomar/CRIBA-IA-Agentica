from pathlib import Path
from reportlab.platypus import SimpleDocTemplate, Paragraph, Table, TableStyle, PageBreak, Spacer
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_CENTER
from reportlab.lib import colors
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parent
ASSETS = ROOT / 'assets'
OUTPUT = ROOT / 'Propuesta_Proyecto_Final_Grants_Agenticos.pdf'
OUTPUT.parent.mkdir(parents=True, exist_ok=True)

for name in ('Regular', 'SemiBold', 'Bold'):
    pdfmetrics.registerFont(TTFont(f'Lexend-{name}', str(ASSETS / f'Lexend-{name}.ttf')))
pdfmetrics.registerFontFamily('Lexend', normal='Lexend-Regular', bold='Lexend-Bold',
                              italic='Lexend-Regular', boldItalic='Lexend-Bold')

BODY = ParagraphStyle('body', fontName='Lexend-Regular', fontSize=9.65, leading=13.15,
                      spaceAfter=4.5, textColor=colors.black)
HEAD = ParagraphStyle('head', parent=BODY, fontName='Lexend-Bold', fontSize=11.0,
                      leading=14.8, spaceBefore=8, spaceAfter=5)
TITLE = ParagraphStyle('title', parent=BODY, fontName='Lexend-Bold', fontSize=17.4,
                       leading=22, alignment=TA_CENTER, spaceAfter=6)
SUBTITLE = ParagraphStyle('subtitle', parent=BODY, fontName='Lexend-SemiBold', fontSize=11.4,
                          leading=15, alignment=TA_CENTER, spaceAfter=5)
TEAM = ParagraphStyle('team', parent=BODY, fontSize=9.2, leading=12.5,
                      alignment=TA_CENTER, spaceAfter=8)
CELL = ParagraphStyle('cell', parent=BODY, fontSize=8.65, leading=11.5, spaceAfter=0)
SMALL = ParagraphStyle('small', parent=BODY, fontSize=7.5, leading=9.3, spaceAfter=2.5)
STORY = []

def para(text, style=BODY):
    return Paragraph(text, style)

def add(text, style=BODY):
    STORY.append(para(text, style))

def heading(text):
    add(text, HEAD)

def table(rows, widths):
    data = [[para(x, CELL) for x in row] for row in rows]
    result = Table(data, colWidths=widths, hAlign='LEFT')
    result.setStyle(TableStyle([
        ('GRID', (0, 0), (-1, -1), .55, colors.black),
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#EFEFEF')),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('LEFTPADDING', (0, 0), (-1, -1), 6),
        ('RIGHTPADDING', (0, 0), (-1, -1), 6),
        ('TOPPADDING', (0, 0), (-1, -1), 5),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
    ]))
    STORY.append(result)
    STORY.append(Spacer(1, 3))

add('Propuesta de Proyecto Final', TITLE)
add('Preparación de solicitudes de financiamiento', SUBTITLE)
add('<b>Equipo: Agénticos</b> · 29 de octubre de 2026', TEAM)

heading('1. Meta del ODS, organización y problema')
add('<b>Meta 4.4:</b> De aquí a 2030, aumentar considerablemente el número de jóvenes y adultos que tienen las competencias necesarias, en particular técnicas y profesionales, para acceder al empleo, el trabajo decente y el emprendimiento [1]. El sistema apoyará la obtención de financiamiento para programas de formación técnica; su contribución se medirá mediante la calidad y el tiempo de preparación de solicitudes.')
add('<b>Organización y usuario:</b> Per Scholas, organización estadounidense de formación tecnológica, y su equipo de Desarrollo y Relaciones Gubernamentales. Su descripción de puestos documenta la investigación y calificación de oportunidades, la preparación de solicitudes con Programa y Finanzas y el seguimiento de la cartera de financiamiento [2]. Se utilizará como organización de referencia, con información pública y expedientes sintéticos de prueba.')
add('<b>Proceso:</b> a partir de un proyecto de capacitación y sus documentos, investigar convocatorias, revisar versiones y requisitos, contrastarlos con evidencia y recomendar <b>descartar, aclarar o preparar</b>. Preparar significa recomendar trabajo de solicitud con pendientes registrados. El responsable de Desarrollo aprobará la creación del proyecto y sus tareas.')
add('<b>Problema en una oración:</b> revisar manualmente convocatorias extensas y modificadas dificulta priorizar solicitudes viables e identificar a tiempo requisitos o evidencias faltantes.')

heading('2. Dueños de cada agente')
table([
    ['<b>Agente</b>', '<b>Responsable</b>', '<b>Qué hace</b>'],
    ['Investigador de<br/>oportunidades', 'Luis Castro<br/><b>207932</b>',
     'Consulta Grants.gov, obtiene anuncios y anexos, identifica enmiendas y selecciona oportunidades para investigar.'],
    ['Investigador de<br/>elegibilidad', 'Rafael Harry<br/>Gomar Dawson<br/><b>208999</b>',
     'Relaciona requisitos con hechos y documentos, investiga excepciones y pide información cuando no puede justificar una conclusión.'],
    ['Revisor de<br/>la solicitud', 'Alejandro Soler<br/><b>209485</b>',
     'Contrasta conclusiones con las fuentes, verifica restricciones y anexos, y prepara el expediente para aprobación humana.'],
], [117, 132, 255])

heading('3. Evidencia del problema')
add('• <b>64.9%</b> de las organizaciones encuestadas con actividad de búsqueda de fondos reportó equipos de <b>una o dos personas</b> en 2024 [3, p. 2].<br/>• <b>12.5%</b> señaló como su principal dificultad encontrar oportunidades acordes con su misión, ubicación o programas [3, p. 5].<br/>• CEP reportó una mediana de <b>15 horas</b> para el proceso de propuesta en 2021-2022, frente a 20 antes de 2020; el estudio compara organizaciones beneficiarias de 61 financiadores estadounidenses [4, pp. 3-4].')
add('Son referencias sectoriales, no mediciones de Per Scholas. El ahorro del prototipo se evaluará frente a una revisión de referencia; no se presupone una mayor tasa de adjudicación.', SMALL)

STORY.append(PageBreak())

heading('4. ¿Por qué es agéntico?')
add('El sistema decide qué documento o hecho investigar, reconcilia enmiendas y pide evidencia antes de concluir. En el anuncio histórico YouthBuild 2025, el máximo general de US$2 millones baja a US$1.5 millones para categoría B [5, II.A]. Si los antecedentes no están probados, debe investigarlos o preguntar: un filtro por palabras clave o monto no basta.')
add('<b>Implementación:</b> Google ADK coordinará los agentes; el RAG aportará fragmentos con fuente, sección y versión. Las herramientas MCP buscarán convocatorias, leerán documentos y consultarán expedientes. Los verificadores comprobarán fechas, montos y condiciones explícitas; el estado compartido distinguirá hechos confirmados de pendientes.')
add('<b>Acción con aprobación:</b> el revisor presentará convocatoria, versión, presupuesto, tareas y pruebas faltantes. Tras la aprobación del responsable de Desarrollo, un ejecutor creará el proyecto interno y asignará sus tareas en SQLite. Cualquier cambio exigirá nueva aprobación y se evitarán registros duplicados. El alcance inicial será la preparación de la solicitud.')

heading('5. ¿Por qué varios agentes?')
add('La investigación de oportunidades puede avanzar en paralelo; elegibilidad requiere el contexto detallado del proyecto. El revisor contrastará ambas investigaciones y podrá devolverlas por falta de evidencia. Cada agente tendrá herramientas y permisos acotados, sin facultad de otorgarse aprobación. Cada integrante evaluará su agente y sus herramientas.')
add('Como extensión, se comparará memoria de casos con procedimientos reutilizables revisados, usando convocatorias reservadas y verificadores fijos.')

heading('6. Datos y evaluación')
table([
    ['<b>Conjunto y fuente</b>', '<b>Tamaño previsto</b>', '<b>Tipo y preparación</b>'],
    ['Convocatorias, anexos y enmiendas de Grants.gov [6].', '20 convocatorias candidatas; aprox. 40-60 documentos.',
     'Públicos. Conservar ID, URL, versión y fecha de corte; evaluar cada anuncio en su contexto temporal.'],
    ['Misión, programas y proceso de Per Scholas [2].', '5-8 páginas o documentos institucionales.',
     'Públicos. Separar hechos documentados y datos desconocidos.'],
    ['Expedientes de organización/proyecto y sus respaldos.', '30 casos: 15 de desarrollo y 15 de prueba.',
     'Sintéticos. Generador con semilla 11310; variar ubicación, antecedentes, montos y evidencia a partir de requisitos publicados.'],
], [174, 127, 203])
add('<b>Pruebas:</b> separar desarrollo y prueba por convocatoria. Incluir elegibilidad, exclusiones, enmiendas, topes, contrapartidas, vencimientos, evidencia faltante e instrucciones inyectadas. Una persona revisará las respuestas esperadas, ocultas al agente. Los expedientes ficticios no se atribuirán a Per Scholas.')
add('<b>Métricas:</b> acierto en descartar/aclarar/preparar, sustento de citas, evidencia faltante, tiempo, costo y escrituras sin aprobación (objetivo: cero). Comparar con un flujo fijo y un agente único con iguales herramientas. Se evaluará la recomendación, no la adjudicación.')

heading('Fuentes')
refs = [
 ('1', 'ONU. Meta 4.4.', 'https://unstats.un.org/sdgs/metadata/?Target=4.4'),
 ('2', 'Per Scholas. Director, Development - Metro DC Area. Funciones de investigación y solicitudes.', 'https://job-boards.greenhouse.io/perscholashires/jobs/4722085006'),
 ('3', 'GrantStation. 2025 State of Grantseeking: Key Findings, pp. 2 y 5 (actividad de 2024).', 'https://grantstation.com/sites/default/files/imageLibrary/SoG/2025/2025%20State%20of%20Grantseeking%20Report%20Key%20Findings.pdf'),
 ('4', 'CEP (2023). Before and After 2020, pp. 3-4 y metodología en p. 12.', 'https://cep.org/wp-content/uploads/2023/07/Before_and_After_2020.pdf'),
 ('5', 'DOL. YouthBuild 2025, FOA-ETA-26-38, sección II.A. Convocatoria histórica.', 'https://files.simpler.grants.gov/opportunities/e1f118fb-8e9d-4c86-b0c3-e9e5c5e0b59d/attachments/939d5bbe-33df-49e9-85b9-a9252b8ae9bb/YouthBuild_2025_FOA-ETA-26-38.pdf'),
 ('6', 'Grants.gov. API search2 y API fetchOpportunity; acceso público a anuncios y anexos.', 'https://www.grants.gov/api/common/fetchopportunity'),
]
for n, title, url in refs:
    add(f'[{n}] <link href="{url}" color="#000000">{title}</link>', SMALL)

def decorate(c, doc):
    c.saveState()
    c.setFillColor(colors.black)
    c.setFont('Lexend-SemiBold', 10)
    c.drawString(36, 749, 'COM-11310 IA Agéntica')
    c.drawImage(str(ASSETS/'itam_logo.png'), 506, 739, width=70, height=70*567/1500,
                preserveAspectRatio=True, mask='auto')
    c.setFont('Lexend-Regular', 7.5)
    c.drawString(54, 26, 'Equipo Agénticos')
    c.drawRightString(558, 26, f'{doc.page} de 2')
    c.restoreState()

doc = SimpleDocTemplate(str(OUTPUT), pagesize=(612, 792), leftMargin=54, rightMargin=54,
                        topMargin=80, bottomMargin=44, title='Propuesta de Proyecto Final - Preparación de solicitudes de financiamiento',
                        author='Rafael Harry Gomar Dawson; Luis Castro; Alejandro Soler', pageCompression=1)
doc.build(STORY, onFirstPage=decorate, onLaterPages=decorate)
r = PdfReader(OUTPUT)
print('OUTPUT', OUTPUT)
print('PAGES', len(r.pages))
for i, page in enumerate(r.pages):
    print('PAGE', i+1, 'CHARS', len(page.extract_text() or ''))
assert len(r.pages)==2, f'Expected 2 pages, got {len(r.pages)}'
