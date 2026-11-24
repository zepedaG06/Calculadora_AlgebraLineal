"""Pruebas de los requisitos del Programa 9 (método abierto de Newton-Raphson).

Comprueba la interpretación de f con SymPy, la derivada analítica, la fórmula iterativa, el error relativo (y el
error absoluto cuando x₍ᵢ₊₁₎ = 0), las condiciones de fallo, el residuo, la tabla de Pandas, la gráfica de
Matplotlib, los tres casos de prueba obligatorios, el menú de consola y la opción de la GUI.
Unidad: Álgebra Lineal (MTM0120), Programa 9.
Autores (Grupo 3, UAM): Andrés Eduardo Mejía Castro, José Andrés Zepeda Grijalba,
Eddy Alfonso Almendárez Ruiz y Brandon Javier Rocha Varela.
"""
import ast
import time
import unittest
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import main  # noqa: E402
from matplotlib.figure import Figure  # noqa: E402
from modulos import modulo_newton as nw  # noqa: E402
from teoremas.teoremas_newton import LOGO_NEWTON, TEOREMAS_NEWTON  # noqa: E402

RAIZ = Path(__file__).resolve().parent
CASO_1, CASO_2, CASO_3 = list(nw.CASOS_DE_PRUEBA.values())


def resolver(caso, **cambios):
    """Aplica Newton-Raphson a un caso de prueba con los cambios indicados."""
    datos = {**caso, **cambios}
    return nw.newton_raphson(datos["funcion"], datos["x0"], datos["tolerancia"], datos["max_iteraciones"])


def sesion_consola(funcion, respuestas):
    """Ejecuta una función de consola con respuestas simuladas y retorna (resultado, texto mostrado)."""
    pendientes, mostrado = iter(respuestas), []
    resultado = funcion(entrada=lambda mensaje: (mostrado.append(mensaje), next(pendientes))[1],
                        salida=lambda texto="": mostrado.append(str(texto)))
    return resultado, "\n".join(mostrado)


class Entrada(unittest.TestCase):
    """Lectura y validación de f(x), x₀, tolerancia y máximo de iteraciones."""

    def test_interpreta_notacion_habitual(self):
        """Comprueba ^, multiplicación implícita, e, ln y funciones trigonométricas."""
        x = nw.X
        self.assertEqual(nw.interpretar_funcion("x^3 - 2x + 1"), x**3 - 2 * x + 1)
        self.assertEqual(nw.interpretar_funcion("e^x - 3x"), nw.sp.exp(x) - 3 * x)
        self.assertEqual(nw.interpretar_funcion("ln(x) − 1"), nw.sp.log(x) - 1)
        self.assertEqual(nw.interpretar_funcion("x sin(x)"), x * nw.sp.sin(x))

    def test_rechaza_expresiones_invalidas_con_mensaje(self):
        """Comprueba que una ecuación, otra variable, una función desconocida, una constante o código se rechazan."""
        for texto, fragmento in (("x^2 = 4", "sin «=»"), ("x + y", "y"), ("foo(x)", "foo"), ("3", "depender de x"),
                                 ("__import__('os')", "solo admite"), ("(x + 1", "paréntesis"), ("", "Escribe")):
            with self.subTest(texto=texto), self.assertRaises(ValueError) as contexto:
                nw.interpretar_funcion(texto)
            self.assertIn(fragmento, str(contexto.exception))

    def test_valida_datos_numericos(self):
        """Comprueba x₀ con expresiones, y que la tolerancia y el máximo inválidos se rechacen."""
        self.assertAlmostEqual(nw.leer_real("pi/2"), 1.5707963267948966)
        self.assertEqual(nw.leer_real("1,5"), 1.5)
        for tolerancia, maximo in (("0", "10"), ("-1", "10"), ("100", "10"), ("1e-4", "0"), ("1e-4", "2.5"), ("1e-4", "9999")):
            with self.subTest(tolerancia=tolerancia, maximo=maximo), self.assertRaises(ValueError):
                nw.validar_parametros(tolerancia, maximo)
        with self.assertRaises(ValueError):
            nw.leer_real("abc", "x₀")


class Metodo(unittest.TestCase):
    """Fundamento matemático: derivada, fórmula, error, criterio de parada y residuo."""

    def test_derivada_analitica_con_sympy(self):
        """Comprueba que f'(x) se obtiene simbólicamente."""
        informe = resolver(CASO_1)
        self.assertEqual(informe["derivada"], 3 * nw.X**2 - 1)
        self.assertEqual(informe["derivada_texto"], "3*x^2 - 1")

    def test_formula_y_error_en_cada_fila(self):
        """Comprueba x₍ᵢ₊₁₎ = xᵢ − f(xᵢ)/f'(xᵢ) y εa = |(x₍ᵢ₊₁₎ − xᵢ)/x₍ᵢ₊₁₎|·100 en todas las filas."""
        for fila in resolver(CASO_1)["filas"]:
            self.assertAlmostEqual(fila["x_nuevo"], fila["x"] - fila["fx"] / fila["dfx"])
            self.assertAlmostEqual(fila["error"], abs((fila["x_nuevo"] - fila["x"]) / fila["x_nuevo"]) * 100)
            self.assertEqual(fila["tipo_error"], "relativo")

    def test_error_absoluto_si_la_nueva_aproximacion_es_cero(self):
        """Comprueba que no se divide entre cero cuando x₍ᵢ₊₁₎ = 0."""
        self.assertEqual(nw.error_aproximado(0.0, 1.0), (1.0, "absoluto"))
        filas = resolver(CASO_3)["filas"]
        self.assertEqual(filas[1]["x_nuevo"], 0.0)
        self.assertEqual(filas[1]["tipo_error"], "absoluto")

    def test_criterio_de_parada_y_residuo(self):
        """Comprueba que se detiene al cumplir εs y que informa el residuo |f(x)|."""
        informe = resolver(CASO_1)
        self.assertLessEqual(informe["error_final"], informe["tolerancia"])
        self.assertGreater(informe["filas"][-2]["error"], informe["tolerancia"])
        self.assertAlmostEqual(informe["aproximacion"], 1.5213797068045676, places=9)
        self.assertLessEqual(informe["residuo"], nw.UMBRAL_RESIDUO)

    def test_no_afirma_raiz_exacta(self):
        """Comprueba que el resultado se presenta como aproximación y no como raíz exacta."""
        texto = "\n".join(nw.formatear_newton(resolver(CASO_1)))
        self.assertIn("Raíz aproximada", texto)
        self.assertNotIn("raíz exacta", texto.lower())

    def test_valores_no_finitos_y_divergencia(self):
        """Comprueba que f no definida en x₀ y una sucesión que diverge se detienen con su explicación."""
        informe = nw.newton_raphson("ln(x)", "-1")
        self.assertEqual(informe["estado"], "no_finito")
        self.assertIsNone(informe["aproximacion"])
        divergente = nw.newton_raphson("atan(x)", "1.5")
        self.assertFalse(divergente["definido"])
        self.assertTrue(any("diverge" in a for a in divergente["advertencias"]))

    def test_residuo_grande_genera_advertencia(self):
        """Comprueba que un error pequeño con residuo grande no se acepta sin advertencia."""
        informe = nw._armar_informe(nw.X - 1, nw.sp.Integer(1), 0.0, 1e-4, 50, 1e-10,
                                    [nw._fila(0, 0.0, -1.0, 1.0, 0.5, 1e-9, "relativo", 0.5)], "convergencia", "prueba", [])
        self.assertTrue(any("residuo" in a for a in informe["advertencias"]))
        self.assertFalse(informe["verificacion"]["correcto"])


class CasosDePrueba(unittest.TestCase):
    """Los tres casos obligatorios de la guía."""

    def test_caso_1_convergencia(self):
        """Comprueba convergencia con aproximación, error, residuo y verificación independiente."""
        informe = resolver(CASO_1)
        self.assertEqual(informe["estado"], "convergencia")
        self.assertTrue(informe["definido"])
        self.assertTrue(informe["verificacion"]["correcto"])
        self.assertIn("Raíz aproximada", informe["titulo"])

    def test_caso_2_derivada_nula(self):
        """Comprueba que se detiene de forma controlada, sin dividir entre cero, con un mensaje comprensible."""
        informe = resolver(CASO_2)
        self.assertEqual(informe["estado"], "derivada_nula")
        self.assertEqual(informe["filas"][-1]["dfx"], 0.0)
        self.assertIsNone(informe["filas"][-1]["x_nuevo"])
        self.assertIn("no se puede dividir", informe["conclusion"])
        cercana = nw.newton_raphson("x^2 - 4", "1e-12")
        self.assertEqual(cercana["estado"], "derivada_nula")

    def test_caso_3_no_alcanza_el_criterio(self):
        """Comprueba que llega al máximo de iteraciones, informa el ciclo y no presenta un resultado engañoso."""
        informe = resolver(CASO_3)
        self.assertEqual(informe["estado"], "max_iteraciones")
        self.assertEqual(informe["n"], int(CASO_3["max_iteraciones"]))
        self.assertIsNone(informe["aproximacion"])
        self.assertIn("no alcanzó el criterio de convergencia", informe["conclusion"])
        self.assertTrue(any("oscilan" in a for a in informe["advertencias"]))
        self.assertFalse(informe["verificacion"]["aplicable"])


class TablaYGrafica(unittest.TestCase):
    """Salida: tabla de Pandas y gráfica de Matplotlib."""

    def test_tabla_de_pandas(self):
        """Comprueba que la tabla tiene i, xᵢ, f(xᵢ), f'(xᵢ), x₍ᵢ₊₁₎, error y residuo."""
        tabla = nw.tabla_iteraciones(resolver(CASO_1))
        self.assertEqual(list(tabla.columns)[:6], ["i", "x_i", "f(x_i)", "f'(x_i)", "x_(i+1)", "Error aprox."])
        self.assertEqual(len(tabla), resolver(CASO_1)["n"])
        self.assertIn("xᵢ₊₁", nw.texto_tabla(resolver(CASO_1)))

    def test_grafica_con_tangentes(self):
        """Comprueba que la gráfica dibuja f, el eje, las tangentes y la evolución del error en cada caso."""
        for caso in (CASO_1, CASO_2, CASO_3):
            with self.subTest(caso=caso["funcion"]):
                figura = nw.graficar_newton(resolver(caso), Figure())
                ejes = figura.axes[0]
                etiquetas = [linea.get_label() for linea in ejes.get_lines()]
                self.assertTrue(any(e.startswith("f(x) =") for e in etiquetas))
                self.assertTrue(any("angente" in e for e in etiquetas))
                self.assertEqual(len(figura.axes), 2)
        parcial = nw.graficar_newton(resolver(CASO_1), Figure(), hasta=1)
        self.assertNotIn("Raíz aproximada", " ".join(l.get_label() for l in parcial.axes[0].get_lines()))


class ConsolaYGUI(unittest.TestCase):
    """Integración en el menú de la calculadora."""

    def test_menu_de_consola(self):
        """Comprueba la opción del menú principal, los casos de prueba, los teoremas y la reentrada de datos inválidos."""
        self.assertIn(("7", "Método de Newton-Raphson"), main.OPCIONES_MENU_PRINCIPAL)
        _, texto = sesion_consola(main.menu_newton, ["2", "N", "0", "9", "V"])
        self.assertIn(LOGO_NEWTON.strip().splitlines()[0], texto)
        self.assertIn("Raíz aproximada", texto)
        self.assertIn(TEOREMAS_NEWTON[0][0], texto)
        self.assertIn("Opción no válida", texto)
        informe, texto = sesion_consola(main.ejecutar_newton, ["x^2 = 2", "x^2 - 2", "abc", "1", "", "", "N"])
        self.assertIn("sin «=»", texto)
        self.assertIn("f'(x) = 2*x", texto)
        self.assertAlmostEqual(informe["aproximacion"], 2 ** 0.5, places=9)

    def test_scipy_no_sustituye_la_implementacion(self):
        """Comprueba que el módulo no llama a scipy.optimize.newton."""
        arbol = ast.parse((RAIZ / "modulos" / "modulo_newton.py").read_text(encoding="utf-8"))
        importados = {alias.name for nodo in ast.walk(arbol) if isinstance(nodo, (ast.Import, ast.ImportFrom))
                      for alias in nodo.names} | {nodo.module for nodo in ast.walk(arbol) if isinstance(nodo, ast.ImportFrom)}
        self.assertFalse({n for n in importados if n and n.startswith("scipy")})

    def test_opcion_en_la_gui(self):
        """Comprueba con widgets reales que «5. Newton-Raphson» resuelve sus ejemplos y muestra la gráfica."""
        gui = main.cargar_aplicacion()
        if gui.ctk is None:
            self.skipTest("CustomTkinter no disponible")
        try:
            app = gui.AplicacionAlgebraLineal()
        except gui.tk.TclError as error:
            self.skipTest(f"Pantalla Tk no disponible: {error}")
        errores = []
        app.report_callback_exception = lambda *args: errores.append(args)
        app.withdraw()

        def bombear(segundos=0.4):
            """Procesa los eventos de Tk durante un instante."""
            fin = time.monotonic() + segundos
            while time.monotonic() < fin:
                app.update()
                time.sleep(0.005)
        try:
            pagina = app.ir_a("numericos")
            pagina.cambiar_opcion("5. Newton-Raphson")
            opcion = pagina.opcion
            for nombre in opcion.EJEMPLOS:
                with self.subTest(ejemplo=nombre):
                    opcion.cargar_ejemplo(nombre)
                    bombear(0.3)
                    self.assertIsNotNone(opcion.informe)
                    self.assertTrue(pagina.panel_pasos.pasos)
            opcion.cargar_ejemplo(next(iter(opcion.EJEMPLOS)))
            bombear(0.2)
            self.assertTrue(opcion.informe["definido"])
            self.assertTrue(opcion.informe["verificacion"]["correcto"])
            self.assertEqual(len(opcion.figura.axes), 2)
            opcion._ir_a(1)
            opcion._mover(1)
            self.assertEqual(opcion.paso, 2)
            pagina.mostrar_teoremas()
            opcion.fijar_campos({"funcion": "x^2 = 4"})
            pagina.resolver()
            bombear(0.2)
            self.assertEqual(errores, [])
        finally:
            app.destroy()


if __name__ == "__main__":
    unittest.main()
