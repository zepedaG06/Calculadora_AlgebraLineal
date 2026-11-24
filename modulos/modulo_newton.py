"""Método abierto de Newton-Raphson para aproximar una raíz de f(x) = 0 a partir de un valor inicial x₀.

Propósito: interpretar f con SymPy, obtener f'(x) simbólica, iterar con NumPy, controlar el error, la derivada nula
y los valores no finitos, organizar la tabla con Pandas y graficar con Matplotlib. Sin input() ni print().
Unidad: Álgebra Lineal (MTM0120), Programa 9: método abierto de Newton-Raphson.
Autores (Grupo 3, UAM): Andrés Eduardo Mejía Castro, José Andrés Zepeda Grijalba,
Eddy Alfonso Almendárez Ruiz y Brandon Javier Rocha Varela.
"""
import re
import warnings
from tokenize import TokenError

import numpy as np
import pandas as pd
import sympy as sp
from sympy.parsing.sympy_parser import (convert_xor, implicit_multiplication_application, parse_expr,
                                        standard_transformations)

from modulos.pasos import condicion, etapa

X = sp.Symbol("x", real=True)
TOLERANCIA_PREDETERMINADA = 1e-4        # εs en porcentaje (%)
MAX_ITERACIONES_PREDETERMINADO = 50
LIMITE_ITERACIONES = 500
UMBRAL_DERIVADA = 1e-10                 # |f'(xᵢ)| menor que esto se considera nula
UMBRAL_RESIDUO = 1e-6                   # residuo aceptable para llamar «raíz aproximada» al resultado
LIMITE_MAGNITUD = 1e150                 # |x| mayor que esto se trata como divergencia
ETAPAS_DE_ITERACION_VISIBLES = 60

ESTADOS = {
    "convergencia": "Convergencia alcanzada",
    "derivada_nula": "Derivada nula o cercana a cero",
    "max_iteraciones": "Máximo de iteraciones sin cumplir la tolerancia",
    "no_finito": "Valores no finitos (función no definida o divergencia)",
}

# Nombres que se aceptan en f(x); cualquier otro símbolo o función se rechaza.
_NOMBRES_PERMITIDOS = {
    "x": X, "e": sp.E, "E": sp.E, "pi": sp.pi,
    "sin": sp.sin, "cos": sp.cos, "tan": sp.tan, "sec": sp.sec, "csc": sp.csc, "cot": sp.cot,
    "asin": sp.asin, "acos": sp.acos, "atan": sp.atan, "arcsin": sp.asin, "arccos": sp.acos, "arctan": sp.atan,
    "sinh": sp.sinh, "cosh": sp.cosh, "tanh": sp.tanh,
    "sen": sp.sin, "tg": sp.tan, "exp": sp.exp, "log": sp.log, "ln": sp.log, "sqrt": sp.sqrt,
    "abs": sp.Abs, "Abs": sp.Abs,
}
_GLOBALES_SEGUROS = {"__builtins__": {}, "Integer": sp.Integer, "Float": sp.Float, "Rational": sp.Rational,
                     "Symbol": sp.Symbol, "Function": sp.Function}
_TRANSFORMACIONES = standard_transformations + (implicit_multiplication_application, convert_xor)
_REEMPLAZOS = str.maketrans({"−": "-", "–": "-", "·": "*", "×": "*", "÷": "/", "²": "^2", "³": "^3",
                             "π": "pi", "√": "sqrt", "[": "(", "]": ")"})
_CARACTERES_VALIDOS = re.compile(r"^[0-9A-Za-z_+\-*/^().\s]*$")


def formatear(valor, cifras=10):
    """Escribe un número con una cantidad razonable de cifras significativas, sin precisión excesiva.

    Entrada: número (o None) y cifras significativas. Salida: cadena.
    """
    if valor is None:
        return "—"
    valor = float(valor)
    if np.isnan(valor):
        return "no definido"
    if np.isinf(valor):
        return "∞" if valor > 0 else "−∞"
    texto = f"{valor:.{cifras}g}"
    return "0" if texto in ("-0", "0") else texto.replace("-", "−")


def interpretar_funcion(texto):
    """Convierte el texto de f(x) en una expresión de SymPy y valida que solo dependa de x.

    Entrada: texto como «x^3 - 2x + 1» o «cos(x) - x». Salida: expresión de SymPy; lanza ValueError si no es válida.
    """
    limpio = str(texto).strip().translate(_REEMPLAZOS)
    if not limpio:
        raise ValueError("Escribe la función f(x).")
    if "=" in limpio or "<" in limpio or ">" in limpio:
        raise ValueError("Escribe solo la expresión f(x), sin «=»: por ejemplo, para x² = 4 escribe x^2 - 4.")
    if not _CARACTERES_VALIDOS.match(limpio) or "__" in limpio:
        raise ValueError("f(x) solo admite números, x, + − * / ^, paréntesis y funciones como sin, cos, exp, log o sqrt.")
    desconocidos = sorted({nombre for nombre in re.findall(r"[A-Za-z_]+", limpio) if nombre not in _NOMBRES_PERMITIDOS})
    if desconocidos:
        raise ValueError(f"Nombre desconocido en f(x): {', '.join(desconocidos)}. Usa x, sin, cos, tan, exp, log, ln, sqrt, abs, pi o e "
                         "(separa con * o espacios: escribe x*sin(x), no xsin(x)).")
    try:
        expresion = parse_expr(limpio, local_dict=dict(_NOMBRES_PERMITIDOS), global_dict=dict(_GLOBALES_SEGUROS),
                               transformations=_TRANSFORMACIONES)
    except (SyntaxError, TypeError, ValueError, AttributeError, NameError, sp.SympifyError, TokenError) as error:
        raise ValueError(f"No se pudo interpretar «{texto}»: revisa los paréntesis y los operadores.") from error
    if not isinstance(expresion, sp.Expr) or expresion.is_Relational:
        raise ValueError("f(x) debe ser una expresión, no una ecuación ni una comparación (escribe solo el lado f(x)).")
    desconocidos = sorted(str(s) for s in expresion.free_symbols if s != X)
    if desconocidos:
        raise ValueError(f"f(x) solo puede depender de x; sobra: {', '.join(desconocidos)}.")
    funciones = sorted({str(f.func) for f in expresion.atoms(sp.core.function.AppliedUndef)})
    if funciones:
        raise ValueError(f"Función desconocida: {', '.join(funciones)}. Usa sin, cos, tan, exp, log, ln, sqrt o abs.")
    if X not in expresion.free_symbols:
        raise ValueError("f(x) debe depender de x: una constante no tiene raíces que aproximar.")
    if expresion.has(sp.I, sp.zoo, sp.nan, sp.oo):
        raise ValueError("f(x) debe ser una función real.")
    return expresion


def leer_real(texto, nombre="valor"):
    """Lee un número real; admite expresiones constantes como pi/2, sqrt(2) o 1e-6.

    Entrada: texto y nombre del dato (para el mensaje). Salida: float finito; lanza ValueError si no es válido.
    """
    limpio = str(texto).strip().replace(",", ".").translate(_REEMPLAZOS)
    if not limpio:
        raise ValueError(f"Falta {nombre}.")
    try:
        return float(limpio)
    except ValueError:
        pass
    if not _CARACTERES_VALIDOS.match(limpio) or "__" in limpio:
        raise ValueError(f"{nombre} debe ser un número (por ejemplo 1.5, -2, pi/2 o 1e-6).")
    try:
        expresion = parse_expr(limpio, local_dict=dict(_NOMBRES_PERMITIDOS), global_dict=dict(_GLOBALES_SEGUROS),
                               transformations=_TRANSFORMACIONES)
        if not isinstance(expresion, sp.Expr) or expresion.free_symbols:
            raise ValueError
        numero = complex(expresion.evalf())
    except (SyntaxError, TypeError, ValueError, AttributeError, NameError, sp.SympifyError, TokenError):
        raise ValueError(f"{nombre} debe ser un número (por ejemplo 1.5, -2, pi/2 o 1e-6).") from None
    if numero.imag != 0 or not np.isfinite(numero.real):
        raise ValueError(f"{nombre} debe ser un número real finito.")
    return numero.real


def derivar(expresion):
    """Obtiene la derivada analítica f'(x) con SymPy y la simplifica.

    Entrada: expresión f(x) de SymPy. Salida: expresión f'(x).
    """
    return sp.simplify(sp.diff(expresion, X))


def validar_parametros(tolerancia, max_iteraciones):
    """Valida la tolerancia (en %) y el máximo de iteraciones.

    Entrada: tolerancia y máximo (números o textos). Salida: (tolerancia float, máximo int); lanza ValueError.
    """
    tolerancia = leer_real(tolerancia, "La tolerancia") if isinstance(tolerancia, str) else float(tolerancia)
    if not tolerancia > 0:
        raise ValueError("La tolerancia debe ser mayor que 0.")
    if tolerancia >= 100:
        raise ValueError("La tolerancia es un porcentaje: debe ser menor que 100 %.")
    try:
        maximo = int(str(max_iteraciones).strip()) if isinstance(max_iteraciones, str) else int(max_iteraciones)
    except ValueError:
        raise ValueError("El máximo de iteraciones debe ser un número entero.") from None
    if not 1 <= maximo <= LIMITE_ITERACIONES:
        raise ValueError(f"El máximo de iteraciones debe estar entre 1 y {LIMITE_ITERACIONES}.")
    return tolerancia, maximo


def _evaluador(expresion):
    """Convierte una expresión de SymPy en una función numérica de NumPy que nunca lanza excepciones.

    Entrada: expresión en x. Salida: función x → float (NaN si no está definida o no es real).
    """
    numerica = sp.lambdify(X, expresion, "numpy")

    def evaluar(x):
        """Evalúa la expresión en un punto o en un arreglo.

        Entrada: número o arreglo de NumPy. Salida: float o arreglo con NaN donde no está definida.
        """
        with np.errstate(all="ignore"), warnings.catch_warnings():
            warnings.simplefilter("ignore")
            try:
                y = np.asarray(numerica(np.asarray(x, dtype=float)))
            except (ZeroDivisionError, OverflowError, ValueError, TypeError, FloatingPointError):
                y = np.full(np.shape(x), np.nan)
            if np.iscomplexobj(y):
                y = np.where(np.abs(y.imag) > 0, np.nan, y.real)
            y = np.broadcast_to(y.astype(float), np.shape(x))
        return float(y) if np.ndim(y) == 0 else np.array(y)
    return evaluar


def _finito(*valores):
    """Indica si todos los valores son números finitos y no exceden el límite de magnitud.

    Entrada: números. Salida: True o False.
    """
    return all(v is not None and np.isfinite(v) and abs(v) <= LIMITE_MAGNITUD for v in valores)


def error_aproximado(x_nuevo, x_anterior):
    """Calcula el error relativo aproximado porcentual; si x₍ᵢ₊₁₎ = 0 usa el error absoluto.

    Entrada: x₍ᵢ₊₁₎ y xᵢ. Salida: (error, tipo) con tipo «relativo» (en %) o «absoluto».
    """
    if x_nuevo != 0:
        return abs((x_nuevo - x_anterior) / x_nuevo) * 100, "relativo"
    return abs(x_nuevo - x_anterior), "absoluto"


def _cumple_tolerancia(error, tipo, tolerancia):
    """Aplica el criterio de parada: εa(%) ≤ εs, o |x₍ᵢ₊₁₎ − xᵢ| ≤ εs/100 cuando x₍ᵢ₊₁₎ = 0.

    Entrada: error, tipo de error y tolerancia en %. Salida: True o False.
    """
    return error <= (tolerancia if tipo == "relativo" else tolerancia / 100)


def _hay_ciclo(xs, x_nuevo):
    """Detecta si x₍ᵢ₊₁₎ repite (casi) un valor ya visitado distinto del último: el método oscila.

    Entrada: lista de x ya calculados y x₍ᵢ₊₁₎. Salida: True o False.
    """
    margen = 1e-9 * abs(x_nuevo) if x_nuevo != 0 else 0.0
    return any(abs(x_nuevo - x) <= margen for x in xs[:-1])


def _diagnosticar(filas, x0, estado):
    """Explica comportamientos típicos de fallo: divergencia o raíz múltiple (f y f' casi nulas).

    Entrada: filas de iteración, x₀ y estado. Salida: lista de advertencias.
    """
    advertencias = []
    magnitudes = [abs(fila["x_nuevo"]) for fila in filas if fila["x_nuevo"] is not None and np.isfinite(fila["x_nuevo"])]
    if (len(magnitudes) >= 3 and magnitudes[-1] > 1e3 * max(1.0, abs(x0))
            and all(b > a for a, b in zip(magnitudes[-3:], magnitudes[-2:]))):
        advertencias.append("Las aproximaciones se alejan cada vez más de x₀ (|x| crece en cada iteración): "
                            "el método diverge desde este valor inicial.")
    if estado == "derivada_nula" and filas and abs(filas[-1]["fx"]) <= UMBRAL_RESIDUO:
        advertencias.append("f(x) también es casi cero en ese punto: x podría estar cerca de una raíz múltiple, donde f y f' "
                            "se anulan a la vez y Newton-Raphson converge lentamente (solo de forma lineal).")
    return advertencias


def newton_raphson(funcion, x0, tolerancia=TOLERANCIA_PREDETERMINADA, max_iteraciones=MAX_ITERACIONES_PREDETERMINADO,
                   umbral_derivada=UMBRAL_DERIVADA):
    """Aplica Newton-Raphson y registra cada iteración, el error, el residuo y el motivo de parada.

    Entrada: f(x) (texto o expresión), x₀, tolerancia en %, máximo de iteraciones y umbral de |f'|.
    Salida: informe con filas, estado, aproximación, procedimiento y verificación; lanza ValueError si los datos no son válidos.
    """
    expresion = funcion if isinstance(funcion, sp.Expr) else interpretar_funcion(funcion)
    x0 = leer_real(x0, "El valor inicial x₀") if isinstance(x0, str) else float(x0)
    if not _finito(x0):
        raise ValueError("El valor inicial x₀ debe ser un número real finito.")
    tolerancia, max_iteraciones = validar_parametros(tolerancia, max_iteraciones)
    umbral_derivada = float(umbral_derivada)
    derivada = derivar(expresion)
    f, df = _evaluador(expresion), _evaluador(derivada)

    # Iteraciones: xᵢ₊₁ = xᵢ − f(xᵢ)/f'(xᵢ), deteniéndose ante cualquier condición de fallo
    filas, x, estado, motivo, advertencias, visitados = [], x0, None, "", [], [x0]
    for i in range(max_iteraciones):
        fx, dfx = f(x), df(x)
        if not _finito(fx, dfx):
            estado = "no_finito"
            motivo = (f"f o f' no están definidas (o no son finitas) en x{_sub(i)} = {formatear(x)}: "
                      f"f(x{_sub(i)}) = {formatear(fx)}, f'(x{_sub(i)}) = {formatear(dfx)}.")
            filas.append(_fila(i, x, fx, dfx))
            break
        if fx == 0:
            estado = "convergencia"
            motivo = f"f(x{_sub(i)}) = 0 en aritmética de punto flotante: x{_sub(i)} ya satisface la ecuación."
            filas.append(_fila(i, x, fx, dfx, x, 0.0, "absoluto", 0.0))
            break
        if abs(dfx) < umbral_derivada:
            estado = "derivada_nula"
            motivo = (f"f'(x{_sub(i)}) = {formatear(dfx)} es cero o está demasiado cerca de cero (|f'| < {formatear(umbral_derivada)}): "
                      "la recta tangente es casi horizontal y no corta el eje x en un punto útil, así que no se puede dividir.")
            filas.append(_fila(i, x, fx, dfx))
            break
        x_nuevo = x - fx / dfx
        if not _finito(x_nuevo):
            estado = "no_finito"
            motivo = f"x{_sub(i + 1)} = {formatear(x_nuevo)} no es finito: las aproximaciones divergen."
            filas.append(_fila(i, x, fx, dfx, x_nuevo))
            break
        error, tipo = error_aproximado(x_nuevo, x)
        residuo = abs(f(x_nuevo))
        filas.append(_fila(i, x, fx, dfx, x_nuevo, error, tipo, residuo))
        if _hay_ciclo(visitados, x_nuevo) and not any("oscila" in a for a in advertencias):
            advertencias.append(f"En la iteración {i} el método volvió a un valor ya visitado ({formatear(x_nuevo)}): "
                                "las aproximaciones oscilan en un ciclo y no se acercan a una raíz.")
        visitados.append(x_nuevo)
        x = x_nuevo
        if _cumple_tolerancia(error, tipo, tolerancia):
            estado = "convergencia"
            criterio = (f"εa = {formatear(error, 4)} % ≤ εs = {formatear(tolerancia)} %" if tipo == "relativo" else
                        f"x{_sub(i + 1)} = 0, así que se usa el error absoluto |x{_sub(i + 1)} − x{_sub(i)}| = {formatear(error, 4)} ≤ εs/100")
            motivo = f"Se cumplió el criterio de parada: {criterio}."
            break
    else:
        estado = "max_iteraciones"
        motivo = (f"Se realizaron las {max_iteraciones} iteraciones permitidas y el error aproximado "
                  f"({formatear(filas[-1]['error'], 4)}{' %' if filas[-1]['tipo_error'] == 'relativo' else ''}) "
                  f"sigue siendo mayor que la tolerancia: el método no alcanzó el criterio de convergencia.")
    if estado != "convergencia":
        advertencias += _diagnosticar(filas, x0, estado)

    return _armar_informe(expresion, derivada, x0, tolerancia, max_iteraciones, umbral_derivada, filas, estado, motivo, advertencias)


def _sub(numero):
    """Escribe un índice con subíndices Unicode (x₀, x₁, …).

    Entrada: entero. Salida: cadena.
    """
    return str(numero).translate(str.maketrans("0123456789", "₀₁₂₃₄₅₆₇₈₉"))


def _fila(i, x, fx, dfx, x_nuevo=None, error=None, tipo=None, residuo=None):
    """Construye el registro de una iteración.

    Entrada: índice, xᵢ, f(xᵢ), f'(xᵢ), x₍ᵢ₊₁₎, error, tipo de error y residuo. Salida: diccionario.
    """
    return {"i": i, "x": float(x), "fx": float(fx), "dfx": float(dfx),
            "x_nuevo": None if x_nuevo is None else float(x_nuevo),
            "error": None if error is None else float(error), "tipo_error": tipo,
            "residuo": None if residuo is None else float(residuo)}


def _armar_informe(expresion, derivada, x0, tolerancia, max_iteraciones, umbral, filas, estado, motivo, advertencias):
    """Reúne el resultado, el estado, el procedimiento y la verificación del método.

    Entrada: datos, filas de iteración, estado, motivo y advertencias. Salida: diccionario de informe.
    """
    f = _evaluador(expresion)
    convergio = estado == "convergencia"
    completas = [fila for fila in filas if fila["x_nuevo"] is not None]
    aproximacion = completas[-1]["x_nuevo"] if completas else (filas[-1]["x"] if filas else x0)
    residuo = abs(f(aproximacion)) if _finito(aproximacion) else float("nan")
    error_final = completas[-1]["error"] if completas else None
    tipo_error = completas[-1]["tipo_error"] if completas else None
    n = len(completas)
    if convergio and not (np.isfinite(residuo) and residuo <= UMBRAL_RESIDUO):
        advertencias.append(f"El error aproximado cumplió la tolerancia, pero el residuo |f(x)| = {formatear(residuo, 4)} es mayor que "
                            f"{formatear(UMBRAL_RESIDUO)}: un error aproximado pequeño no garantiza por sí solo que x sea una raíz.")
    elif convergio and n >= 8 and filas[-1]["fx"] != 0 and abs(derivada.subs(X, aproximacion).evalf()) < 1e-6:
        advertencias.append("f'(x) también es casi cero en la aproximación: la raíz parece múltiple y la convergencia es solo lineal.")

    if convergio:
        titulo = f"Raíz aproximada: x ≈ {formatear(aproximacion)}"
        conclusion = (f"Aproximación obtenida en {n} iteraciones con error aproximado {texto_error(error_final, tipo_error)} "
                      f"y residuo |f(x)| = {formatear(residuo, 4)}. {motivo}")
    elif estado == "derivada_nula":
        titulo = "Proceso detenido: derivada nula o cercana a cero"
        conclusion = motivo + " Prueba con otro valor inicial x₀."
    elif estado == "no_finito":
        titulo = "Proceso detenido: valores no finitos"
        conclusion = motivo + " No se reporta una raíz."
    else:
        titulo = "No se alcanzó el criterio de convergencia"
        conclusion = (motivo + f" El último valor calculado, {formatear(aproximacion)}, no se presenta como raíz "
                      f"(su residuo es |f(x)| = {formatear(residuo, 4)}).")

    informe = {
        "definido": convergio, "estado": estado, "estado_texto": ESTADOS[estado], "motivo": motivo,
        "funcion": expresion, "funcion_texto": texto_funcion(expresion), "derivada": derivada,
        "derivada_texto": texto_funcion(derivada), "x0": x0, "tolerancia": tolerancia, "max_iteraciones": max_iteraciones,
        "umbral_derivada": umbral, "filas": filas, "n": n, "aproximacion": aproximacion if convergio else None,
        "ultimo_valor": aproximacion, "error_final": error_final, "tipo_error_final": tipo_error, "residuo": residuo,
        "advertencias": advertencias, "titulo": titulo, "conclusion": conclusion,
    }
    informe["procedimiento"] = _procedimiento(informe)
    informe["verificacion"] = verificar_newton(informe)
    return informe


def texto_funcion(expresion):
    """Escribe una expresión de SymPy con la notación de la calculadora (^ para potencias).

    Entrada: expresión. Salida: cadena.
    """
    return sp.sstr(expresion).replace("**", "^")


def texto_error(error, tipo):
    """Escribe un error aproximado con su unidad.

    Entrada: error y tipo («relativo» o «absoluto»). Salida: cadena.
    """
    if error is None:
        return "—"
    return f"εa = {formatear(error, 4)} %" if tipo == "relativo" else f"|Δx| = {formatear(error, 4)} (absoluto)"


def criterio_de_parada(tolerancia, max_iteraciones):
    """Describe el criterio de parada que usa el programa.

    Entrada: tolerancia en % y máximo de iteraciones. Salida: cadena.
    """
    return (f"Parar cuando εa = |(x₍ᵢ₊₁₎ − xᵢ)/x₍ᵢ₊₁₎|·100 ≤ εs = {formatear(tolerancia)} % "
            f"(si x₍ᵢ₊₁₎ = 0: |x₍ᵢ₊₁₎ − xᵢ| ≤ εs/100), o al llegar a {max_iteraciones} iteraciones.")


def _procedimiento(informe):
    """Construye las etapas explicadas del procedimiento para la GUI.

    Entrada: informe. Salida: lista de etapas.
    """
    etapas = [
        etapa("Datos del problema", "Se busca x con f(x) = 0 partiendo del valor inicial x₀.",
              formula=f"f(x) = {informe['funcion_texto']}",
              calculos=[f"x₀ = {formatear(informe['x0'])}", f"Tolerancia εs = {formatear(informe['tolerancia'])} %",
                        f"Máximo de iteraciones = {informe['max_iteraciones']}",
                        f"Umbral de derivada nula: |f'(x)| < {formatear(informe['umbral_derivada'])}"]),
        etapa("Derivada analítica con SymPy", "SymPy deriva f simbólicamente; no se usa una aproximación numérica de la derivada.",
              formula=f"f'(x) = {informe['derivada_texto']}"),
        etapa("Fórmula iterativa y criterio de parada",
              "La recta tangente en (xᵢ, f(xᵢ)) corta el eje x en la nueva aproximación.",
              formula="x₍ᵢ₊₁₎ = xᵢ − f(xᵢ) / f'(xᵢ)",
              calculos=[criterio_de_parada(informe["tolerancia"], informe["max_iteraciones"]),
                        "Antes de dividir se comprueba que f'(xᵢ) no sea cero ni casi cero, y que todos los valores sean finitos.",
                        "Al final se informa el residuo |f(x)|: cumplir la tolerancia no garantiza por sí solo que x sea raíz."]),
    ]
    filas = informe["filas"]
    for fila in filas[:ETAPAS_DE_ITERACION_VISIBLES]:
        i = fila["i"]
        calculos = [f"f(x{_sub(i)}) = {formatear(fila['fx'])}", f"f'(x{_sub(i)}) = {formatear(fila['dfx'])}"]
        if fila["x_nuevo"] is not None and _finito(fila["x_nuevo"]):
            calculos.append(f"x{_sub(i + 1)} = {formatear(fila['x'])} − ({formatear(fila['fx'])}) / ({formatear(fila['dfx'])}) "
                            f"= {formatear(fila['x_nuevo'])}")
            if fila["error"] is not None:
                calculos.append(f"Error aproximado: {texto_error(fila['error'], fila['tipo_error'])}")
                calculos.append(f"Residuo: |f(x{_sub(i + 1)})| = {formatear(fila['residuo'], 4)}")
        etapas.append(etapa(f"Iteración {i}", f"Se parte de x{_sub(i)} = {formatear(fila['x'])}.", calculos=calculos))
    if len(filas) > ETAPAS_DE_ITERACION_VISIBLES:
        etapas.append(etapa("Iteraciones restantes", f"Las {len(filas) - ETAPAS_DE_ITERACION_VISIBLES} iteraciones restantes "
                                                     "aparecen completas en la tabla de resultados."))
    resultado = [f"Estado: {informe['estado_texto']}", f"Iteraciones realizadas: {informe['n']}",
                 f"Error alcanzado: {texto_error(informe['error_final'], informe['tipo_error_final'])}",
                 f"Residuo |f(x)| = {formatear(informe['residuo'], 4)}"]
    formula = f"x ≈ {formatear(informe['aproximacion'])}" if informe["definido"] else f"Último valor: {formatear(informe['ultimo_valor'])}"
    etapas.append(etapa("Criterio de parada y resultado", informe["motivo"], formula=formula, calculos=resultado,
                        conclusion=informe["titulo"] if informe["definido"] else ""))
    return etapas


def verificar_newton(informe):
    """Comprueba el resultado de forma independiente: SymPy de alta precisión, derivada numérica y fórmula de cada fila.

    Entrada: informe de newton_raphson. Salida: diccionario con correcto, etapas, chequeos y, si no aplica, motivo.
    """
    expresion = interpretar_funcion(informe["funcion_texto"])
    derivada = sp.diff(expresion, X)
    f = _evaluador(expresion)
    chequeos, etapas = [], []

    def registrar(nombre, correcto):
        """Anota una comprobación con su resultado.

        Entrada: nombre y correcto (bool). Salida: None.
        """
        chequeos.append({"nombre": nombre, "correcto": bool(correcto)})

    # 1. La derivada simbólica coincide con una diferencia central en x₀
    x0, h = informe["x0"], 1e-6 * max(1.0, abs(informe["x0"]))
    simbolica = float(sp.N(derivada.subs(X, sp.Float(x0, 30)), 20)) if _finito(f(x0)) else float("nan")
    central = (f(x0 + h) - f(x0 - h)) / (2 * h)
    deriv_ok = (not np.isfinite(simbolica) or not np.isfinite(central)
                or abs(simbolica - central) <= 1e-4 * max(1.0, abs(simbolica)))
    registrar("Derivada simbólica frente a diferencia central", deriv_ok)
    etapas.append(etapa("Derivada analítica", "Se compara f'(x₀) de SymPy con la diferencia central (f(x₀+h) − f(x₀−h))/2h.",
                        formula=f"f'(x) = {texto_funcion(derivada)}",
                        calculos=[f"h = {formatear(h, 3)}", f"f'(x₀) simbólica = {formatear(simbolica)}",
                                  f"Diferencia central = {formatear(central)}"],
                        condiciones=[condicion("Coinciden (diferencia relativa ≤ 10⁻⁴).", deriv_ok)]))

    # 2. Cada fila aplica la fórmula de Newton-Raphson y su error está bien calculado
    completas = [fila for fila in informe["filas"] if fila["x_nuevo"] is not None and fila["error"] is not None]
    formula_ok = all(abs(fila["x_nuevo"] - (fila["x"] - fila["fx"] / fila["dfx"])) <= 1e-12 * max(1.0, abs(fila["x_nuevo"]))
                     for fila in completas)
    errores_ok = all(abs(fila["error"] - error_aproximado(fila["x_nuevo"], fila["x"])[0]) <= 1e-9 * max(1.0, fila["error"])
                     for fila in completas)
    registrar("x₍ᵢ₊₁₎ = xᵢ − f(xᵢ)/f'(xᵢ) en cada fila", formula_ok)
    registrar("Error aproximado recalculado", errores_ok)
    etapas.append(etapa("Fórmula y error de cada iteración", "Se recalculan x₍ᵢ₊₁₎ y εa con los valores de la tabla.",
                        condiciones=[condicion(f"La fórmula se cumple en las {len(completas)} filas.", formula_ok),
                                     condicion("El error aproximado coincide en todas las filas.", errores_ok)]))

    if not informe["definido"]:
        motivo = f"{informe['estado_texto']}: {informe['motivo']}"
        return {"aplicable": False, "correcto": False, "motivo": motivo, "etapas": etapas, "chequeos": chequeos}

    # 3. Residuo recalculado con SymPy en alta precisión, independiente de NumPy
    x = informe["aproximacion"]
    residuo_sympy = abs(complex(sp.N(expresion.subs(X, sp.Float(x, 30)), 30)))
    coincide = abs(residuo_sympy - informe["residuo"]) <= 1e-9 * max(1.0, residuo_sympy) + 1e-12
    pequeno = residuo_sympy <= UMBRAL_RESIDUO
    criterio = _cumple_tolerancia(informe["error_final"], informe["tipo_error_final"], informe["tolerancia"])
    registrar("Residuo recalculado con SymPy", coincide)
    registrar("Residuo pequeño", pequeno)
    registrar("Criterio de parada cumplido", criterio)
    delta = max(abs(completas[-1]["x_nuevo"] - completas[-1]["x"]) if completas else 0.0, 1e-9 * max(1.0, abs(x)))
    izquierda, derecha = f(x - delta), f(x + delta)
    cambia = np.isfinite(izquierda) and np.isfinite(derecha) and np.sign(izquierda) * np.sign(derecha) <= 0
    etapas.append(etapa("Sustituir la aproximación en f", "Se vuelve a evaluar f con SymPy a 30 cifras, sin usar la tabla.",
                        formula=f"x ≈ {formatear(x, 14)}",
                        calculos=[f"|f(x)| con SymPy = {formatear(residuo_sympy, 4)}", f"|f(x)| del procedimiento = {formatear(informe['residuo'], 4)}"],
                        condiciones=[condicion("Ambos residuos coinciden.", coincide),
                                     condicion(f"El residuo es menor o igual que {formatear(UMBRAL_RESIDUO)}.", pequeno),
                                     condicion(f"Se cumple el criterio de parada ({texto_error(informe['error_final'], informe['tipo_error_final'])}).", criterio)]))
    etapas.append(etapa("Cambio de signo alrededor de x (informativo)",
                        "Si f cambia de signo entre x − δ y x + δ hay una raíz en ese intervalo; si no cambia, puede ser una raíz de multiplicidad par.",
                        calculos=[f"δ = {formatear(delta, 3)}", f"f(x − δ) = {formatear(izquierda, 4)}", f"f(x + δ) = {formatear(derecha, 4)}",
                                  "f cambia de signo: hay una raíz en [x − δ, x + δ]." if cambia else
                                  "f no cambia de signo: la raíz puede ser múltiple (como en x² = 0)."]))
    correcto = all(c["correcto"] for c in chequeos)
    etapas.append(etapa("Interpretación", conclusion="Se cumple" if correcto else "No se cumple: revisa las condiciones marcadas con ✗."))
    return {"aplicable": True, "correcto": correcto, "etapas": etapas, "chequeos": chequeos, "residuo_sympy": residuo_sympy}


def tabla_iteraciones(informe):
    """Organiza las iteraciones en un DataFrame de Pandas.

    Entrada: informe. Salida: DataFrame con i, xᵢ, f(xᵢ), f'(xᵢ), x₍ᵢ₊₁₎, error aproximado y residuo.
    """
    filas = [{"i": fila["i"], "x_i": fila["x"], "f(x_i)": fila["fx"], "f'(x_i)": fila["dfx"],
              "x_(i+1)": fila["x_nuevo"], "Error aprox.": fila["error"],
              "Tipo de error": {"relativo": "εa (%)", "absoluto": "|Δx| (abs.)"}.get(fila["tipo_error"], "—"),
              "|f(x_(i+1))|": fila["residuo"]} for fila in informe["filas"]]
    columnas = ["i", "x_i", "f(x_i)", "f'(x_i)", "x_(i+1)", "Error aprox.", "Tipo de error", "|f(x_(i+1))|"]
    return pd.DataFrame(filas, columns=columnas)


def tabla_formateada(informe, cifras=10):
    """Convierte la tabla en filas de texto con cifras razonables (para la consola y la GUI).

    Entrada: informe y cifras significativas. Salida: (encabezados, filas de cadenas).
    """
    tabla = tabla_iteraciones(informe)
    encabezados = ["i", "xᵢ", "f(xᵢ)", "f'(xᵢ)", "xᵢ₊₁", "Error aprox.", "|f(xᵢ₊₁)|"]
    filas = []
    for _, fila in tabla.iterrows():
        error = fila["Error aprox."]
        if pd.isna(error):
            texto = "—"
        else:
            texto = f"{formatear(error, 4)} %" if fila["Tipo de error"] == "εa (%)" else f"{formatear(error, 4)} abs"
        filas.append([str(int(fila["i"])), formatear(fila["x_i"], cifras), formatear(fila["f(x_i)"], 6), formatear(fila["f'(x_i)"], 6),
                      "—" if pd.isna(fila["x_(i+1)"]) else formatear(fila["x_(i+1)"], cifras), texto,
                      "—" if pd.isna(fila["|f(x_(i+1))|"]) else formatear(fila["|f(x_(i+1))|"], 4)])
    return encabezados, filas


def texto_tabla(informe, cifras=10):
    """Escribe la tabla de iteraciones como texto alineado, con ayuda de Pandas.

    Entrada: informe y cifras significativas. Salida: cadena.
    """
    encabezados, filas = tabla_formateada(informe, cifras)
    return pd.DataFrame(filas, columns=encabezados).to_string(index=False)


def formatear_newton(informe):
    """Arma las líneas de texto del resultado para la consola.

    Entrada: informe. Salida: lista de cadenas.
    """
    lineas = ["MÉTODO DE NEWTON-RAPHSON", f"  f(x)  = {informe['funcion_texto']}", f"  f'(x) = {informe['derivada_texto']}  (derivada con SymPy)",
              f"  x₀ = {formatear(informe['x0'])}   ·   tolerancia εs = {formatear(informe['tolerancia'])} %   ·   "
              f"máximo de iteraciones = {informe['max_iteraciones']}",
              f"  Criterio: {criterio_de_parada(informe['tolerancia'], informe['max_iteraciones'])}", "",
              "TABLA DE ITERACIONES", texto_tabla(informe), "", "RESULTADO",
              f"  Estado: {informe['estado_texto']}", f"  {informe['titulo']}"]
    if not informe["definido"]:
        lineas.append(f"  Último valor calculado (no es una raíz aceptada): {formatear(informe['ultimo_valor'])}")
    lineas += [f"  Iteraciones realizadas: {informe['n']}",
               f"  Error alcanzado: {texto_error(informe['error_final'], informe['tipo_error_final'])}",
               f"  Residuo |f(x)| = {formatear(informe['residuo'], 4)}", f"  {informe['conclusion']}"]
    for advertencia in informe["advertencias"]:
        lineas.append(f"  Advertencia: {advertencia}")
    verificacion = informe["verificacion"]
    if verificacion["aplicable"]:
        lineas.append(f"  Verificación independiente: {'superada' if verificacion['correcto'] else 'con diferencias'}.")
    return lineas


def _rango_grafica(informe):
    """Elige el intervalo de x de la gráfica para que se vean x₀, las aproximaciones y la curva.

    Entrada: informe. Salida: (x_min, x_max).
    """
    xs = [informe["x0"]] + [fila["x"] for fila in informe["filas"]] + [fila["x_nuevo"] for fila in informe["filas"] if fila["x_nuevo"] is not None]
    xs = [x for x in xs if _finito(x)]
    centro = informe["x0"]
    escala = 10 * max(1.0, abs(centro))
    xs = [x for x in xs if abs(x - centro) <= escala] or [centro]
    menor, mayor = min(xs), max(xs)
    ancho = mayor - menor if mayor > menor else 2.0
    return menor - 0.35 * ancho, mayor + 0.35 * ancho


def graficar_newton(informe, figura, hasta=None, oscuro=True):
    """Dibuja f(x), el eje x, las aproximaciones y las rectas tangentes, y debajo la evolución del error.

    Entrada: informe, figura de Matplotlib, última iteración a mostrar (None = todas) y tema. Salida: la figura.
    """
    fondo, texto, rejilla = ("#0F2F31", "#F4FBFB", "#1F5457") if oscuro else ("#FFFFFF", "#0B1B1C", "#BFEBEA")
    curva, tangente, punto, final = "#04A7AD", "#F5A623", "#C8E7E6" if oscuro else "#4F5B5C", "#2ED573"
    figura.clear()
    figura.set_facecolor(fondo)
    ejes, ejes_error = figura.subplots(2, 1, gridspec_kw={"height_ratios": [3, 1.25]})
    for eje in (ejes, ejes_error):
        eje.set_facecolor(fondo)
        eje.tick_params(colors=texto, labelsize=8)
        for borde in eje.spines.values():
            borde.set_color(rejilla)
        eje.grid(True, color=rejilla, linewidth=0.6, alpha=0.7)

    # Curva de f con cortes en las discontinuidades
    f = _evaluador(informe["funcion"])
    x_min, x_max = _rango_grafica(informe)
    xs = np.linspace(x_min, x_max, 900)
    ys = np.asarray(f(xs), dtype=float)
    finitos = ys[np.isfinite(ys)]
    if finitos.size:
        bajo, alto = np.percentile(finitos, [3, 97])
        relevantes = [fila["fx"] for fila in informe["filas"] if _finito(fila["fx"]) and x_min <= fila["x"] <= x_max]
        bajo, alto = min([bajo, 0.0, *relevantes]), max([alto, 0.0, *relevantes])
        margen = 0.12 * (alto - bajo if alto > bajo else 1.0)
        bajo, alto = bajo - margen, alto + margen
        saltos = np.abs(np.diff(ys)) > 0.6 * (alto - bajo)
        ys[1:][saltos] = np.nan
        ejes.set_ylim(bajo, alto)
    ejes.plot(xs, ys, color=curva, linewidth=2.2, label=f"f(x) = {informe['funcion_texto']}")
    ejes.axhline(0, color=texto, linewidth=0.9, alpha=0.8)
    ejes.set_xlim(x_min, x_max)

    # Rectas tangentes: de (xᵢ, f(xᵢ)) hasta el corte con el eje en x₍ᵢ₊₁₎
    filas = informe["filas"] if hasta is None else informe["filas"][:hasta]
    rotulados, separacion = [], 0.04 * (x_max - x_min)
    for k, fila in enumerate(filas):
        x, fx, dfx = fila["x"], fila["fx"], fila["dfx"]
        if not _finito(x, fx, dfx) or not x_min <= x <= x_max:
            continue
        ejes.plot([x], [fx], "o", color=punto, markersize=5, zorder=4)
        ejes.plot([x, x], [0, fx], ":", color=punto, linewidth=0.9, alpha=0.8)
        if fila["x_nuevo"] is not None and _finito(fila["x_nuevo"]):
            extremos = np.array([x, fila["x_nuevo"]])
            ejes.plot(extremos, fx + dfx * (extremos - x), color=tangente, linewidth=1.4, alpha=0.9,
                      label="Rectas tangentes" if k == 0 else None)
            ejes.plot([fila["x_nuevo"]], [0], "o", markerfacecolor="none", markeredgecolor=tangente, markersize=6, zorder=4)
        else:
            ejes.plot([x_min, x_max], [fx, fx], "--", color=tangente, linewidth=1.2,
                      label="Tangente casi horizontal (f' ≈ 0)" if abs(dfx) < informe["umbral_derivada"] else None)
        if all(abs(x - otro) > separacion for otro in rotulados):
            rotulados.append(x)
            ejes.annotate(f"x{_sub(fila['i'])}", (x, 0), textcoords="offset points", xytext=(0, -14), ha="center", color=texto, fontsize=8)
    if informe["definido"] and (hasta is None or hasta >= len(informe["filas"])):
        ejes.plot([informe["aproximacion"]], [0], "*", color=final, markersize=14, zorder=5,
                  label=f"Raíz aproximada ≈ {formatear(informe['aproximacion'], 8)}")
    ejes.set_title(f"Newton-Raphson · {informe['estado_texto']}", color=texto, fontsize=11)
    ejes.set_xlabel("x", color=texto, fontsize=9)
    ejes.set_ylabel("f(x)", color=texto, fontsize=9)
    leyenda = ejes.legend(loc="best", fontsize=8, facecolor=fondo, edgecolor=rejilla)
    for linea in leyenda.get_texts():
        linea.set_color(texto)

    # Error aproximado por iteración en escala logarítmica, con la tolerancia como referencia
    errores = [(fila["i"], fila["error"]) for fila in informe["filas"][: len(filas)] if fila["error"] is not None and fila["tipo_error"] == "relativo"]
    positivos = [(i, e) for i, e in errores if e > 0]
    if positivos:
        ejes_error.semilogy([i for i, _ in positivos], [e for _, e in positivos], "o-", color=curva, linewidth=1.6, markersize=4,
                            label="εa (%)")
        ejes_error.axhline(informe["tolerancia"], color=final, linestyle="--", linewidth=1, label=f"εs = {formatear(informe['tolerancia'])} %")
        leyenda = ejes_error.legend(loc="best", fontsize=7, facecolor=fondo, edgecolor=rejilla)
        for linea in leyenda.get_texts():
            linea.set_color(texto)
    else:
        ejes_error.set_xticks([])
        ejes_error.set_yticks([])
        ejes_error.text(0.5, 0.5, "No hay errores aproximados que graficar: el proceso se detuvo antes de completar una iteración."
                        if not any(fila["error"] is not None for fila in filas) else "Sin errores relativos que graficar", transform=ejes_error.transAxes, ha="center", va="center", color=texto, fontsize=9)
    ejes_error.set_xlabel("Iteración i", color=texto, fontsize=9)
    ejes_error.set_ylabel("Error aprox. (%)", color=texto, fontsize=9)
    figura.tight_layout()
    return figura


CASOS_DE_PRUEBA = {
    "Caso 1. Convergencia: x³ − x − 2, x₀ = 1": {
        "funcion": "x^3 - x - 2", "x0": "1", "tolerancia": "0.0001", "max_iteraciones": "50",
        "objetivo": "Newton-Raphson converge rápidamente (convergencia cuadrática) a la raíz real cercana a 1.52.",
    },
    "Caso 2. Derivada nula: x³ − 3x + 1, x₀ = 1": {
        "funcion": "x^3 - 3x + 1", "x0": "1", "tolerancia": "0.0001", "max_iteraciones": "50",
        "objetivo": "f'(1) = 3·1² − 3 = 0: la tangente es horizontal, así que el programa se detiene sin dividir entre cero.",
    },
    "Caso 3. No converge (ciclo): x³ − 2x + 2, x₀ = 0": {
        "funcion": "x^3 - 2x + 2", "x0": "0", "tolerancia": "0.0001", "max_iteraciones": "20",
        "objetivo": "Las aproximaciones oscilan 0 → 1 → 0 → 1… y llegan al máximo de iteraciones sin cumplir la tolerancia.",
    },
}
