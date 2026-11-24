"""Logotipo ASCII y teoremas clave del módulo de Newton-Raphson.

Propósito: contenido académico de la opción «0. Ver Teoremas Clave del Módulo» (GUI y consola).
Unidad: Álgebra Lineal (MTM0120), Programa 9: método abierto de Newton-Raphson.
Autores (Grupo 3, UAM): Andrés Eduardo Mejía Castro, José Andrés Zepeda Grijalba,
Eddy Alfonso Almendárez Ruiz y Brandon Javier Rocha Varela.
"""

LOGO_NEWTON = r"""
  +---------------------------------------------------+
  |   UAM - GRUPO 3 - NEWTON-RAPHSON                  |
  |                                                   |
  |   x(i+1) = x(i) - f(x(i)) / f'(x(i))              |
  |   ea(%)  = | (x(i+1) - x(i)) / x(i+1) | * 100     |
  |                                                   |
  |   Parar si  ea <= es   o   i = maximo             |
  +---------------------------------------------------+
"""

TEOREMAS_NEWTON = (
    ("Idea geométrica",
     "En (xᵢ, f(xᵢ)) se traza la recta tangente y = f(xᵢ) + f'(xᵢ)(x − xᵢ). Donde esa recta corta el eje x (y = 0) "
     "está la nueva aproximación: x₍ᵢ₊₁₎ = xᵢ − f(xᵢ)/f'(xᵢ). x₀ es el punto de partida que elige el usuario."),
    ("Deducción por la serie de Taylor",
     "f(x₍ᵢ₊₁₎) ≈ f(xᵢ) + f'(xᵢ)(x₍ᵢ₊₁₎ − xᵢ). Si se pide f(x₍ᵢ₊₁₎) = 0 y se despeja x₍ᵢ₊₁₎, se obtiene la fórmula de "
     "Newton-Raphson. Es la linealización de f alrededor de xᵢ."),
    ("Convergencia cuadrática",
     "Si r es una raíz simple (f(r) = 0 y f'(r) ≠ 0), f'' es continua y x₀ está suficientemente cerca de r, entonces "
     "|r − x₍ᵢ₊₁₎| ≈ |f''(r) / (2f'(r))| · |r − xᵢ|²: en cada iteración la cantidad de cifras correctas casi se duplica."),
    ("Error relativo aproximado y tolerancia",
     "εa = |(x₍ᵢ₊₁₎ − xᵢ)/x₍ᵢ₊₁₎| · 100 %. Se detiene cuando εa ≤ εs. Con εs = (0.5 × 10²⁻ⁿ) % se aseguran al menos n "
     "cifras significativas (criterio de Scarborough). Si x₍ᵢ₊₁₎ = 0 no se divide: se usa |x₍ᵢ₊₁₎ − xᵢ|."),
    ("Error pequeño no es lo mismo que raíz",
     "εa mide cuánto cambió la aproximación, no cuánto vale f. Por eso se informa también el residuo |f(x)|: una "
     "aproximación es aceptable cuando el error cumple la tolerancia y el residuo es pequeño."),
    ("Derivada nula o cercana a cero",
     "Si f'(xᵢ) = 0 la tangente es horizontal y no corta el eje x: la fórmula dividiría entre cero. Si f'(xᵢ) es muy "
     "pequeña, x₍ᵢ₊₁₎ salta muy lejos. El programa se detiene, explica el motivo y sugiere otro x₀."),
    ("Comportamientos de fallo",
     "Newton-Raphson puede oscilar en un ciclo (x³ − 2x + 2 desde x₀ = 0), divergir (arctan x desde x₀ = 1.5) o "
     "converger lentamente en raíces múltiples (x² = 0), donde f y f' se anulan juntas y la convergencia es lineal."),
    ("Método abierto frente a método cerrado",
     "La bisección (cerrado) necesita un intervalo con cambio de signo y siempre converge, pero lentamente. "
     "Newton-Raphson (abierto) solo necesita x₀ y converge mucho más rápido, sin garantía de convergencia."),
)


def texto_teoremas_newton():
    """Une los teoremas del módulo de Newton-Raphson en un texto numerado para la consola o la GUI.

    Salida: cadena con un teorema por bloque.
    """
    return "\n\n".join(f"{numero}. {titulo}\n{texto}" for numero, (titulo, texto) in enumerate(TEOREMAS_NEWTON, 1))
