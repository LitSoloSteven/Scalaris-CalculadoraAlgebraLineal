"""Regresión del banco final con resultados de referencia independientes."""

from fractions import Fraction
import json
from pathlib import Path

import pytest

from src.backend.constantes import SIN_SOLUCION, SOLUCION_UNICA, SOLUCIONES_INFINITAS
from src.backend.modelos.matriz import Matriz
from src.backend.resolutores.operaciones_matrices.expresiones.evaluador import EvaluadorExpresionesMatriciales
from src.backend.resolutores.operaciones_matrices.inversa.inversa import ResolutorInversa
from src.backend.resolutores.operaciones_matrices.inversa.inversa_adjunta import calcular_inversa_adjunta
from src.backend.resolutores.operaciones_vectores.independencia.independencia import analizar_independencia
from src.backend.resolutores.sistemas_lineales.eliminacion.gauss import ResolutorGauss
from src.backend.resolutores.sistemas_lineales.eliminacion.gauss_jordan import ResolutorGaussJordan
from src.frontend.controladores.raices.biseccion.ejecucion.controlador import resolver_captura as biseccion
from src.frontend.controladores.raices.metodos_abiertos import resolver_captura as abierto
from src.frontend.controladores.raices.regla_falsa.ejecucion.controlador import resolver_captura as regla_falsa

BANCO = json.loads(Path(__file__).with_name("banco_evaluacion_final.json").read_text(encoding="utf-8"))
DETERMINANTES = (-146, -54, 348, -99, 342, 844, 728, 75, 55, -654)
RAICES = (
    2.7065279544979, 0.9100075724887, 0.5177573636825, 1.7632228343519,
    1.9471229667070, 0.9569892366626, 0.9430917183151, 0.6823278038280,
    0.2591711018191, 2.0859345838066, 1.2754495800797, 1.3323901985536,
    2.0226001972014, 2.6730630410819, 2.1646088424287, 2.2191071489137,
    0, 1.5423960061489, 0.4605194802566, -4,
)
RESOLUTORES_RAICES = {
    "biseccion": biseccion, "regla_falsa": regla_falsa, "newton": abierto, "secante": abierto,
}
TOLERANCIA = 1e-6


def _producto_escalar(izquierda, derecha):
    return sum(a * b for a, b in zip(izquierda, derecha, strict=True))


def _matriz(filas):
    return Matriz(len(filas), len(filas[0]), filas)


@pytest.mark.parametrize("numero", (*range(1, 20), *range(50, 55)))
@pytest.mark.parametrize("resolutor", (ResolutorGauss, ResolutorGaussJordan))
def test_sistemas_del_banco(numero, resolutor):
    """Comprueba clasificación, sustitución exacta y direcciones de la solución."""
    caso = BANCO[str(numero)]
    matriz = _matriz(caso["filas"])
    resultado = resolutor(matriz).resolver()
    libres = caso["libres"]
    analisis = resultado["analisis_sistema"]
    if libres is None:
        assert resultado["estado"] == SIN_SOLUCION
        assert analisis["rango_aumentada"] > analisis["rango_a"]
        assert resultado["parametros_solucion"] is None
        return

    assert resultado["estado"] == (SOLUCIONES_INFINITAS if libres else SOLUCION_UNICA)
    parametros = resultado["parametros_solucion"]
    assert len(parametros["columnas_libres"]) == len(parametros["direcciones"]) == libres
    for fila in matriz.datos:
        assert _producto_escalar(fila[:-1], parametros["particular"]) == fila[-1]
        assert all(_producto_escalar(fila[:-1], direccion) == 0 for direccion in parametros["direcciones"])
    for indice, direccion in enumerate(parametros["direcciones"]):
        assert [direccion[columna] for columna in parametros["columnas_libres"]] == [
            int(indice == otro) for otro in range(libres)
        ]


@pytest.mark.parametrize("numero", range(20, 30))
@pytest.mark.parametrize("invertir", (ResolutorInversa().resolver, calcular_inversa_adjunta))
def test_inversas_del_banco(numero, invertir):
    """Contrasta el determinante exacto y comprueba A por su inversa."""
    matriz = _matriz(BANCO[str(numero)])
    resultado = invertir(matriz)
    assert resultado["estado"] == "EXITO"
    assert resultado["determinante"] == DETERMINANTES[numero - 20]
    columnas_inversa = tuple(zip(*resultado["inversa"].datos, strict=True))
    for indice, fila in enumerate(matriz.datos):
        assert [_producto_escalar(fila, columna) for columna in columnas_inversa] == [
            int(indice == columna) for columna in range(matriz.columnas)
        ]


@pytest.mark.parametrize("numero", range(30, 50))
def test_raices_del_banco(numero):
    """Comprueba la aproximación y la traza según el método y el criterio activo."""
    expresion, metodo, inferior, superior = BANCO[str(numero)]
    captura = {
        "expresion": expresion, "metodo": metodo, "decimales": 6,
        "extremo_izquierdo": inferior, "extremo_derecho": superior,
        "x0": inferior, "x1": superior, "tolerancia": TOLERANCIA, "limite_iteraciones": 100,
    }
    if metodo == "biseccion":
        captura["criterio"] = {"tipo": "ancho", "parametro": TOLERANCIA}
    resultado = RESOLUTORES_RAICES[metodo](captura)
    assert resultado["estado"] == "EXITO", resultado.get("mensaje")
    clave = "raiz" if metodo in ("newton", "secante") else "aproximacion"
    assert resultado[clave] == pytest.approx(RAICES[numero - 30], abs=TOLERANCIA)
    _comprobar_parada(metodo, numero, resultado)


def _comprobar_parada(metodo, numero, resultado):
    if numero in (46, 49):
        assert resultado["motivo_parada"] == ("raiz_en_extremo" if numero == 46 else "raiz_exacta")
        assert not resultado["iteraciones"]
        return
    assert resultado["iteraciones"]
    if metodo == "biseccion":
        assert resultado["motivo_parada"] == "ancho_menor_que_E"
    elif metodo == "regla_falsa":
        assert resultado["motivo_parada"] == "tolerancia_residuo"
    else:
        assert resultado["codigo_diagnostico"] in ("TOLERANCIA_RESIDUO", "TOLERANCIA_CAMBIO")


@pytest.mark.parametrize("numero", range(55, 60))
def test_operaciones_rectangulares_del_banco(numero):
    """Verifica todas las expresiones con combinaciones exactas celda por celda."""
    caso = BANCO[str(numero)]
    matrices = {nombre: _matriz(datos) for nombre, datos in caso["matrices"].items()}
    forma = next(iter(matrices.values()))
    for expresion, factores in caso["operaciones"].items():
        resultado = EvaluadorExpresionesMatriciales().evaluar(expresion, matrices)
        assert resultado["estado"] == "EXITO", expresion
        esperado = [
            [
                _producto_escalar(factores, (matriz.datos[fila][columna] for matriz in matrices.values()))
                for columna in range(forma.columnas)
            ]
            for fila in range(forma.filas)
        ]
        assert resultado["matriz_resultado"].datos == esperado, expresion


@pytest.mark.parametrize(("numero", "nulidad"), ((60, 1), (61, 1), (62, 1), (63, 1), (64, 1)))
def test_independencia_del_banco(numero, nulidad):
    """Comprueba independencia y sustituye las relaciones no triviales."""
    vectores = BANCO[str(numero)]
    columnas = [_matriz([[componente] for componente in vector]) for vector in vectores]
    resultado = analizar_independencia(columnas)
    assert resultado["es_independiente"] is (nulidad == 0)
    assert len(resultado["relaciones"]) == nulidad
    for relacion in resultado["relaciones"]:
        coeficientes = [Fraction(valor) for valor in relacion["coeficientes"]]
        assert any(coeficientes)
        assert all(_producto_escalar(fila, coeficientes) == 0 for fila in zip(*vectores, strict=True))
