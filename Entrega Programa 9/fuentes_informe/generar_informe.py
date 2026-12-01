"""Genera el informe PDF del Programa 9 (Newton-Raphson) con ReportLab."""
import os
import sys

import matplotlib
from PIL import Image
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (Image as RLImage, KeepTogether, PageBreak, Paragraph, Preformatted, SimpleDocTemplate,
                                Spacer, Table, TableStyle)

SCRATCH = os.path.dirname(os.path.abspath(__file__))
CAPTURAS = os.path.join(SCRATCH, "informe9")
SALIDA = sys.argv[1]

SUP = "/System/Library/Fonts/Supplemental/"
pdfmetrics.registerFont(TTFont("Times", SUP + "Times New Roman.ttf"))
pdfmetrics.registerFont(TTFont("Times-B", SUP + "Times New Roman Bold.ttf"))
pdfmetrics.registerFont(TTFont("Times-I", SUP + "Times New Roman Italic.ttf"))
pdfmetrics.registerFont(TTFont("Times-BI", SUP + "Times New Roman Bold Italic.ttf"))
pdfmetrics.registerFontFamily("Times", normal="Times", bold="Times-B", italic="Times-I", boldItalic="Times-BI")
MPL = os.path.join(matplotlib.get_data_path(), "fonts/ttf/")
pdfmetrics.registerFont(TTFont("Mono", MPL + "DejaVuSansMono.ttf"))
pdfmetrics.registerFont(TTFont("Sans", MPL + "DejaVuSans.ttf"))

TEAL = colors.HexColor("#04A7AD")
OSCURO = colors.HexColor("#0B3B3D")
GRIS = colors.HexColor("#555555")

base = ParagraphStyle("base", fontName="Times", fontSize=12, leading=17, alignment=TA_JUSTIFY, spaceAfter=7)
centro = ParagraphStyle("centro", parent=base, alignment=TA_CENTER)
h1 = ParagraphStyle("h1", parent=base, fontName="Times-B", fontSize=16, leading=20, textColor=OSCURO, spaceBefore=6, spaceAfter=10,
                    alignment=0)
h2 = ParagraphStyle("h2", parent=base, fontName="Times-B", fontSize=13, leading=17, textColor=OSCURO, spaceBefore=8, spaceAfter=5,
                    alignment=0, keepWithNext=1)
pie = ParagraphStyle("pie", parent=base, fontName="Times-I", fontSize=10, leading=13, alignment=TA_CENTER, textColor=GRIS,
                     spaceBefore=3, spaceAfter=12)
formula = ParagraphStyle("formula", parent=base, alignment=TA_CENTER, fontSize=13, leading=19, spaceBefore=3, spaceAfter=9)
vineta = ParagraphStyle("vineta", parent=base, leftIndent=16, bulletIndent=4, spaceAfter=4)
consola = ParagraphStyle("consola", fontName="Mono", fontSize=7.2, leading=9.2, textColor=colors.HexColor("#E8F6F6"))
celda = ParagraphStyle("celda", parent=base, fontSize=10.5, leading=13, alignment=0, spaceAfter=0)
celda_b = ParagraphStyle("celda_b", parent=celda, fontName="Times-B", textColor=colors.white)

ANCHO = letter[0] - 5 * cm


def P(texto, estilo=base):
    """Párrafo con el estilo indicado."""
    return Paragraph(texto, estilo)


def vinetas(items):
    """Lista con viñetas."""
    return [Paragraph(t, vineta, bulletText="•") for t in items]


RECORTES = {"datos": (515, 380, 2880, 1660), "panel": (1095, 380, 2850, 1660), "completa": None}


def captura(nombre, texto, ancho=None, recorte="completa"):
    """Inserta una captura (recortada y reducida a JPEG) con su pie de figura."""
    ancho = ancho or (13.6 * cm if recorte == "panel" else ANCHO)
    origen = os.path.join(CAPTURAS, nombre + ".png")
    destino = os.path.join(CAPTURAS, nombre + "_" + recorte + ".jpg")
    im = Image.open(origen).convert("RGB")
    if RECORTES[recorte]:
        im = im.crop(RECORTES[recorte])
    im.thumbnail((2000, 2000))
    im.save(destino, quality=88)
    alto = ancho * im.size[1] / im.size[0]
    return KeepTogether([RLImage(destino, width=ancho, height=alto), P(texto, pie)])


def tabla(datos, anchos, encabezado=True):
    """Tabla con encabezado turquesa."""
    filas = [[Paragraph(str(c), celda_b if (encabezado and i == 0) else celda) for c in fila] for i, fila in enumerate(datos)]
    t = Table(filas, colWidths=anchos, hAlign="CENTER")
    estilo = [("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#9FD9DA")), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
              ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]
    if encabezado:
        estilo.append(("BACKGROUND", (0, 0), (-1, 0), OSCURO))
    t.setStyle(TableStyle(estilo))
    return t


def numerar(lienzo, doc):
    """Número de página (sin número en la portada)."""
    if doc.page == 1:
        return
    lienzo.saveState()
    lienzo.setFont("Times", 10)
    lienzo.setFillColor(GRIS)
    lienzo.drawString(2.5 * cm, 1.4 * cm, "Programa 9 · Newton-Raphson · Grupo 3")
    lienzo.drawRightString(letter[0] - 2.5 * cm, 1.4 * cm, str(doc.page))
    lienzo.setStrokeColor(TEAL)
    lienzo.setLineWidth(0.6)
    lienzo.line(2.5 * cm, 1.8 * cm, letter[0] - 2.5 * cm, 1.8 * cm)
    lienzo.restoreState()


x_i, x_n = "x<sub>i</sub>", "x<sub>i+1</sub>"
historia = []

# ---------------- Portada
historia += [Spacer(1, 0.6 * cm), RLImage(os.path.join(SCRATCH, "logo_uam.png"), width=3.4 * cm, height=3.4 * cm * 262 / 227),
             Spacer(1, 0.5 * cm),
             P("<b>UNIVERSIDAD AMERICANA</b>", ParagraphStyle("u", parent=centro, fontSize=20, leading=24)),
             P("Facultad de Ingeniería y Arquitectura (FIA)", ParagraphStyle("f", parent=centro, fontSize=14, leading=18)),
             Spacer(1, 1.4 * cm),
             P("Asignatura: <b>Álgebra Lineal (MTM0120)</b>", ParagraphStyle("a", parent=centro, fontSize=14, leading=18)),
             Spacer(1, 0.4 * cm),
             P("<b>INFORME DEL PROGRAMA 9</b>", ParagraphStyle("t", parent=centro, fontSize=18, leading=22, textColor=OSCURO)),
             P("Método abierto: búsqueda de raíces por Newton-Raphson<br/>Calculadora de Álgebra Lineal",
               ParagraphStyle("s", parent=centro, fontSize=14, leading=19)),
             Spacer(1, 1.6 * cm),
             P("<b>Docente:</b> José Andrés Munguía Cortez", ParagraphStyle("d", parent=centro, fontSize=13)),
             Spacer(1, 0.5 * cm),
             P("<b>Integrantes (Grupo 3):</b>", ParagraphStyle("i", parent=centro, fontSize=13)),
             P("Andrés Eduardo Mejía Castro<br/>José Andrés Zepeda Grijalba<br/>Eddy Alfonso Almendárez Ruiz<br/>Brandon Javier Rocha Varela",
               ParagraphStyle("n", parent=centro, fontSize=13, leading=19)),
             Spacer(1, 1.6 * cm),
             P("Tercer corte evaluativo", ParagraphStyle("c", parent=centro, fontSize=12)),
             P("Managua, 23 de noviembre de 2026", ParagraphStyle("m", parent=centro, fontSize=12)),
             PageBreak()]

# ---------------- 1. Descripción del algoritmo
historia += [P("1. Descripción del algoritmo", h1),
             P("El módulo <font face='Mono' size='10'>modulos/modulo_newton.py</font> aproxima una raíz de una función no lineal "
               "f(x) = 0 a partir de un valor inicial x<sub>0</sub>. El método está programado por el equipo: SymPy se usa para "
               "interpretar la función y obtener su derivada, NumPy para evaluarlas, Pandas para organizar la tabla y Matplotlib "
               "para las gráficas. No se llama a <i>scipy.optimize.newton</i>."),
             P("1.1 Entrada y validación de datos", h2),
             P("El usuario escribe f(x) como texto, con la misma notación del resto de la calculadora: <i>x^3 - x - 2</i>, "
               "<i>cos(x) - x</i>, <i>e^x - 3x</i> o <i>ln(x) - 1</i>. Se aceptan la potencia con ^, la multiplicación implícita "
               "(2x = 2·x), las constantes e y π y las funciones sin, cos, tan, exp, log, ln, sqrt y abs. La expresión se rechaza, "
               "con un mensaje que explica el motivo, si contiene «=», otra variable, una función desconocida o si no depende de x. "
               "El valor inicial admite expresiones constantes (pi/2, sqrt(2)). La tolerancia εs se pide en porcentaje y debe "
               "cumplir 0 &lt; εs &lt; 100 % (predeterminada: 0.0001 %), y el máximo de iteraciones debe ser un entero entre 1 y 500 "
               "(predeterminado: 50). Ambos valores predeterminados se muestran al usuario. Si un dato no es válido, el programa lo "
               "explica y lo vuelve a pedir sin cerrarse."),
             P("1.2 Derivación simbólica", h2),
             P("Se define la variable simbólica x y SymPy calcula la derivada analítica f'(x) = d f/dx, que luego se simplifica. "
               "Por ejemplo, para f(x) = x<super>3</super> − x − 2 se obtiene f'(x) = 3x<super>2</super> − 1. Después, f y f' se "
               "convierten en funciones numéricas de NumPy para evaluarlas en cada iteración."),
             P("1.3 Fórmula iterativa", h2),
             P("En el punto (x<sub>i</sub>, f(x<sub>i</sub>)) se traza la recta tangente y = f(x<sub>i</sub>) + f'(x<sub>i</sub>)(x − x<sub>i</sub>). "
               "Donde esa recta corta el eje x está la nueva aproximación:"),
             P(f"{x_n} = {x_i} − f({x_i}) / f'({x_i})", formula),
             P("Antes de dividir, el programa comprueba que f(x<sub>i</sub>) y f'(x<sub>i</sub>) sean valores finitos y que "
               "|f'(x<sub>i</sub>)| no sea menor que 10<super>−10</super>. Después de calcular x<sub>i+1</sub>, comprueba que también sea finito."),
             P("1.4 Cálculo del error aproximado", h2),
             P(f"ε<sub>a</sub>(%) = | ({x_n} − {x_i}) / {x_n} | × 100", formula),
             P(f"Si {x_n} = 0 no se divide entre cero: se usa el error absoluto |{x_n} − {x_i}| y se compara con εs/100, para que el "
               "criterio quede en la misma escala que el error relativo."),
             KeepTogether([P("1.5 Criterio de parada y condiciones de fallo", h2), P("Las iteraciones se detienen en el primer caso que ocurra:"), tabla([["Estado", "Condición", "Qué informa el programa"],
                    ["Convergencia alcanzada", "ε<sub>a</sub> ≤ εs (o f(x<sub>i</sub>) = 0)", "Raíz aproximada, iteraciones, error y residuo"],
                    ["Derivada nula o cercana a cero", "|f'(x<sub>i</sub>)| &lt; 10<super>−10</super>",
                     "Que la tangente es horizontal y no se puede dividir; sugiere otro x<sub>0</sub>"],
                    ["Valores no finitos", "f, f' o el nuevo x no definidos, infinitos o mayores que 10<super>150</super> en valor absoluto",
                     "Que la función no está definida o que las aproximaciones divergen"],
                    ["Máximo de iteraciones", "Se llegó al máximo sin cumplir εs",
                     "Que el método no alcanzó el criterio de convergencia; el último valor no se presenta como raíz"]],
                   [4.2 * cm, 5.4 * cm, ANCHO - 9.6 * cm])]),
             Spacer(1, 0.3 * cm),
             P("Además, el programa detecta y explica tres comportamientos típicos de fallo: un <b>ciclo</b> (x<sub>i+1</sub> repite un valor "
               "ya visitado), una <b>divergencia</b> (|x| crece en cada iteración) y una posible <b>raíz múltiple</b> (f y f' son casi cero a la vez)."),
             P("1.6 Residuo y verificación", h2),
             P("Cumplir el criterio de error aproximado no garantiza por sí solo que se haya encontrado una raíz, porque ε<sub>a</sub> mide cuánto "
               "cambió la aproximación y no cuánto vale f. Por eso siempre se informa el residuo |f(x<sub>aprox</sub>)|. Si el error cumple la "
               "tolerancia pero el residuo supera 10<super>−6</super>, se muestra una advertencia. La pestaña Verificación comprueba el resultado "
               "por otro camino: vuelve a evaluar f con SymPy a 30 cifras, compara f'(x<sub>0</sub>) con una diferencia central "
               "(f(x<sub>0</sub>+h) − f(x<sub>0</sub>−h))/2h y recalcula la fórmula y el error de cada fila de la tabla."),
             P("1.7 Salida: tabla y gráfica", h2),
             P("La tabla de iteraciones se organiza con un DataFrame de Pandas, con las columnas i, x<sub>i</sub>, f(x<sub>i</sub>), "
               "f'(x<sub>i</sub>), x<sub>i+1</sub>, error aproximado y |f(x<sub>i+1</sub>)|, y se puede exportar a CSV. Los valores se "
               "muestran con un máximo de 10 cifras significativas, para no presentar una precisión excesiva. La gráfica de Matplotlib "
               "dibuja f(x), el eje horizontal, los puntos (x<sub>i</sub>, f(x<sub>i</sub>)), las rectas tangentes hasta su corte con el eje "
               "y, debajo, el error ε<sub>a</sub> por iteración en escala logarítmica junto con la tolerancia. La estrella de «raíz aproximada» "
               "solo aparece cuando hay convergencia; el resultado nunca se rotula como raíz exacta."),
             PageBreak()]

# ---------------- 2. Casos de prueba
historia += [P("2. Casos de prueba", h1),
             P("Los tres casos están precargados en la calculadora (menú «Ejemplos» de la opción 5. Newton-Raphson y opciones 2 a 4 del "
               "submenú de consola). Las capturas se tomaron de la interfaz gráfica del programa. En todas, la columna izquierda muestra "
               "los datos de entrada.")]


def datos(f, x0, tol, maximo):
    """Tabla de datos de entrada de un caso."""
    return tabla([["Dato", "Valor"], ["Función", f], ["Valor inicial x<sub>0</sub>", x0],
                  ["Tolerancia εs", tol], ["Máximo de iteraciones", maximo]], [5 * cm, ANCHO - 5 * cm])


historia += [P("Caso 1. Convergencia", h2),
             datos("f(x) = x<super>3</super> − x − 2  (f'(x) = 3x<super>2</super> − 1)", "1", "0.0001 %", "50"),
             Spacer(1, 0.3 * cm),
             P("<b>Interpretación.</b> El método converge en 6 iteraciones a la <b>raíz aproximada x ≈ 1.521379707</b>. El error aproximado "
               "baja 50 % → 22.22 % → 6.924 % → 0.5883 % → 0.004059 % → 1.925 × 10<super>−7</super> %, y en cada paso las cifras correctas "
               "casi se duplican, como corresponde a la convergencia cuadrática de una raíz simple. El proceso se detiene porque "
               "ε<sub>a</sub> = 1.925 × 10<super>−7</super> % ≤ εs = 0.0001 %. El residuo |f(x)| = 0 significa que, en doble precisión, f se "
               "anula en ese número de máquina; no se afirma que sea la raíz exacta. La verificación independiente con SymPy es superada."),
             captura("caso1_grafica", "Figura 1. Caso 1: datos de entrada, gráfica de f(x), rectas tangentes, raíz aproximada y evolución del error.", recorte="datos"),
             captura("caso1_resultado", "Figura 2. Caso 1: mensaje final, indicadores, función, derivada y criterio de parada.", recorte="panel"),
             captura("caso1_tabla", "Figura 3. Caso 1: tabla de iteraciones.", recorte="panel"),
             PageBreak(),
             P("Caso 2. Derivada nula", h2),
             datos("f(x) = x<super>3</super> − 3x + 1  (f'(x) = 3x<super>2</super> − 3)", "1", "0.0001 %", "50"),
             Spacer(1, 0.3 * cm),
             P("<b>Interpretación.</b> En x<sub>0</sub> = 1 se tiene f(1) = −1 y f'(1) = 3·1<super>2</super> − 3 = 0. La fórmula dividiría entre "
               "cero, así que el programa no calcula x<sub>1</sub>: se detiene con el estado «Derivada nula o cercana a cero» y el mensaje "
               "«f'(x<sub>0</sub>) = 0 es cero o está demasiado cerca de cero (|f'| &lt; 10<super>−10</super>): la recta tangente es casi "
               "horizontal y no corta el eje x en un punto útil, así que no se puede dividir. Prueba con otro valor inicial x<sub>0</sub>». "
               "No se reporta ninguna raíz. La misma condición se activa con derivadas muy pequeñas, por ejemplo f(x) = x<super>2</super> − 4 "
               "con x<sub>0</sub> = 10<super>−12</super>."),
             captura("caso2_grafica", "Figura 4. Caso 2: datos de entrada; en x<sub>0</sub> = 1 la tangente es horizontal (f'(1) = 0) y no corta el eje x.", recorte="datos"),
             captura("caso2_resultado", "Figura 5. Caso 2: el programa se detiene de forma controlada y explica el motivo.", recorte="panel"),
             captura("caso2_tabla", "Figura 6. Caso 2: la única fila registra f'(x<sub>0</sub>) = 0, sin calcular x<sub>1</sub>.", recorte="panel"),
             PageBreak(),
             P("Caso 3. No alcanza el criterio de parada", h2),
             datos("f(x) = x<super>3</super> − 2x + 2  (f'(x) = 3x<super>2</super> − 2)", "0", "0.0001 %", "20"),
             Spacer(1, 0.3 * cm),
             P("<b>Interpretación.</b> Desde x<sub>0</sub> = 0 se obtiene x<sub>1</sub> = 0 − 2/(−2) = 1 y luego x<sub>2</sub> = 1 − 1/1 = 0: "
               "las aproximaciones oscilan 0 → 1 → 0 → 1 indefinidamente. El error alterna entre ε<sub>a</sub> = 100 % y el error absoluto "
               "|Δx| = 1 (este último porque x<sub>i+1</sub> = 0), y nunca baja de la tolerancia. Al completar las 20 iteraciones el programa "
               "informa «No se alcanzó el criterio de convergencia», advierte que las aproximaciones forman un ciclo y aclara que el último "
               "valor (0, con residuo |f(x)| = 2) no se presenta como raíz. La raíz real de esta función está cerca de x = −1.7693 y se "
               "obtiene, por ejemplo, partiendo de x<sub>0</sub> = −2: el resultado de Newton-Raphson depende del valor inicial."),
             captura("caso3_grafica", "Figura 7. Caso 3: datos de entrada; las tangentes llevan de x = 0 a x = 1 y de vuelta a x = 0 (ciclo).", recorte="datos"),
             captura("caso3_resultado", "Figura 8. Caso 3: el método llega al máximo de iteraciones sin cumplir la tolerancia.", recorte="panel"),
             captura("caso3_tabla", "Figura 9. Caso 3: tabla de iteraciones; el error no disminuye.", recorte="panel"),
             PageBreak()]

# ---------------- 3. Evidencia de integración
texto_consola = open(os.path.join(SCRATCH, "consola.txt"), encoding="utf-8").read()
fin = texto_consola.index("¿Mostrar la gráfica")
texto_consola = texto_consola[:fin + len("¿Mostrar la gráfica de f(x) y las tangentes? (S/N) [S]: N")]
import textwrap
texto_consola = "\n".join(textwrap.fill(linea, 104, subsequent_indent="      ", drop_whitespace=False) if len(linea) > 104 else linea
                           for linea in texto_consola.splitlines())
bloque = Table([[Preformatted(texto_consola, consola)]], colWidths=[ANCHO])
bloque.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#0F2F31")), ("LEFTPADDING", (0, 0), (-1, -1), 8),
                            ("TOPPADDING", (0, 0), (-1, -1), 8), ("BOTTOMPADDING", (0, 0), (-1, -1), 8)]))
historia += [P("3. Evidencia de integración", h1),
             P("El módulo se integró a la calculadora sin cambiar la organización de los programas anteriores: el cálculo vive en "
               "<font face='Mono' size='10'>modulos/modulo_newton.py</font> (funciones puras, sin input() ni print()), los teoremas en "
               "<font face='Mono' size='10'>teoremas/teoremas_newton.py</font>, la interfaz gráfica en "
               "<font face='Mono' size='10'>Programa 1_Grupo3.py</font> y el menú de consola en <font face='Mono' size='10'>main.py</font>."),
             P("3.1 Interfaz gráfica", h2),
             P("En la sección <b>Métodos Numéricos</b> se agregó la opción <b>5. Newton-Raphson</b>, junto a Bisección, Graficador, Notación "
               "posicional y Errores numéricos. Tiene las pestañas Animación (gráfica con las tangentes, que se reproducen una por una), "
               "Resultado, Procedimiento (cada iteración explicada) y Verificación, y el botón «0. Ver Teoremas Clave del Módulo»."),
             captura("00_menu_opcion", "Figura 10. Acceso al módulo: Métodos Numéricos → 5. Newton-Raphson."),
             captura("caso1_procedimiento", "Figura 11. Pestaña Procedimiento: datos, derivada con SymPy y fórmula iterativa.", recorte="panel"),
             captura("caso1_verificacion", "Figura 12. Pestaña Verificación del caso 1.", recorte="panel"),
             P("3.2 Menú de consola", h2),
             P("Con <font face='Mono' size='10'>python3 main.py --consola</font> el menú principal incluye la opción <b>7. Método de "
               "Newton-Raphson</b>, que abre un submenú para ingresar datos propios, ejecutar los tres casos de prueba o ver los teoremas. "
               "Esta es la salida real de la consola al elegir 7 y luego el caso 1:"),
             bloque,
             P("Figura 13. Salida de la consola: menú principal, submenú de Newton-Raphson y ejecución del caso 1.", pie),
             P("3.3 Ejecución y pruebas", h2),
             P("Las librerías se instalan con <font face='Mono' size='10'>pip install -r requirements.txt</font> (customtkinter, pillow, "
               "sympy, numpy, pandas y matplotlib). La interfaz se abre con <font face='Mono' size='10'>python3 main.py</font>. El archivo "
               "<font face='Mono' size='10'>test_tarea9.py</font> contiene 18 pruebas automáticas de este programa: validación de datos, "
               "derivada simbólica, fórmula y error de cada fila, error absoluto cuando x<sub>i+1</sub> = 0, derivada nula, valores no finitos, "
               "máximo de iteraciones, residuo, tabla de Pandas, gráfica de Matplotlib, los tres casos, el menú de consola y la opción de la "
               "interfaz. Junto con las pruebas de los programas anteriores, pasan las 282 pruebas del proyecto.")]

doc = SimpleDocTemplate(SALIDA, pagesize=letter, leftMargin=2.5 * cm, rightMargin=2.5 * cm, topMargin=2.3 * cm, bottomMargin=2.4 * cm,
                        title="Informe Programa 9 - Newton-Raphson - Grupo 3", author="Grupo 3 - UAM",
                        subject="Álgebra Lineal (MTM0120)")
doc.build(historia, onFirstPage=numerar, onLaterPages=numerar)
print("PDF:", SALIDA)
