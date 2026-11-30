"""Paridad de los cuatro métodos, la previa y el planteamiento de una ecuación."""
import pytest

from src.frontend.controladores.raices.biseccion.ejecucion.controlador import resolver_captura as biseccion
from src.frontend.controladores.raices.biseccion.presentacion.presentacion import construir_pasos
from src.frontend.controladores.raices.compartido.exploracion.vista_previa_raices import preparar_vista_previa
from src.frontend.controladores.raices.compartido.formato.formato_funcion_real import datos_ecuacion, formatear_expresion
from src.frontend.controladores.raices.metodos_abiertos import resolver_captura as abierto
from src.frontend.controladores.raices.regla_falsa.ejecucion.controlador import resolver_captura as regla_falsa


@pytest.mark.parametrize(("metodo", "resolver"), [
    ("biseccion", biseccion), ("regla_falsa", regla_falsa), ("newton", abierto), ("secante", abierto),
])
@pytest.mark.parametrize(("ecuacion", "residual", "superior"), [
    ("ln(x)+sin(x)=1.2", "(ln(x)+sin(x))-(1.2)", 2),
    ("exp(-x)+cos(x)=0.5", "(exp(-x)+cos(x))-(0.5)", 2),
    ("ln(x+3)+cos(x)=x/2", "(ln(x+3)+cos(x))-(x/2)", 3),
])
def test_trazas_y_paradas_equivalentes(metodo, resolver, ecuacion, residual, superior):
    """La ecuación y la resta explícita producen exactamente la misma salida numérica."""
    captura = {
        "metodo": metodo, "decimales": 6, "extremo_izquierdo": 1, "extremo_derecho": superior,
        "x0": 1.5 if metodo == "newton" else 1, "x1": superior, "limite_iteraciones": 100,
    }
    resultado = resolver({**captura, "expresion": ecuacion})
    referencia = resolver({**captura, "expresion": residual})
    assert resultado["estado"] == referencia["estado"] == "EXITO"
    assert resultado["entrada"]["expresion"] == ecuacion
    assert resultado["iteraciones"] == referencia["iteraciones"]
    for clave in ("aproximacion", "raiz", "motivo_parada", "codigo_diagnostico", "derivada_expresion"):
        assert resultado.get(clave) == referencia.get(clave)


def test_previa_y_procedimiento_muestran_original_y_residuo():
    """La curva corresponde a la diferencia y el planteamiento conserva la igualdad."""
    ecuacion = "x^2 = 2"
    datos = datos_ecuacion(ecuacion)
    captura = {"x_min": 1, "x_max": 2, "expresion": ecuacion}
    previa = preparar_vista_previa(captura)
    assert previa["muestra"] == preparar_vista_previa(
        {**captura, "expresion": datos["expresion_residual"]})["muestra"]
    assert previa["entrada"]["expresion"] == ecuacion
    assert previa["entrada"]["expresion_residual"] == "(x**2)-(2)"
    respuesta = biseccion({"expresion": ecuacion, "extremo_izquierdo": 1, "extremo_derecho": 2,
                          "decimales": 6, "limite_iteraciones": 100})
    pasos, _ = construir_pasos(respuesta)
    assert pasos[0].descripcion.startswith(ecuacion)
    expresion = formatear_expresion(ecuacion)
    assert r"x^{2} = 2" in expresion["latex"]
    assert r"f(x) = x^{2} - 2" in expresion["latex"]
    assert formatear_expresion("x^2-2")["latex"] == r"f(x) = x^{2} - 2"
    assert datos_ecuacion("x^2-2") == {}
