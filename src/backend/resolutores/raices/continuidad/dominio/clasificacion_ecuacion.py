"""Clasificación conservadora de ecuaciones sin una raíz aislada."""
import ast

from ...funcion_real.evaluacion.entrada_funcion import leer_entrada_funcion
from ...funcion_real.evaluacion.gramatica_funcion import analizar_expresion
from .dominio_intervalo import argumento_afin

_IDENTIDAD = "La ecuación es una identidad donde ambos miembros están definidos. No hay una raíz aislada."


def comprobar_ecuacion_resoluble(expresion: str) -> None:
    """Rechaza igualdades sin raíz aislada cuando la estructura permite certificarlo."""
    if "=" not in expresion:
        return
    residual = analizar_expresion(expresion, conservar_calculo=True).body
    entrada = leer_entrada_funcion(expresion)
    if entrada.izquierda == entrada.derecha:
        raise ValueError(_IDENTIDAD)
    if _contiene_decimales(residual):
        return
    if ast.dump(residual.left) == ast.dump(residual.right):
        raise ValueError(_IDENTIDAD)
    afin = _afin_exacto(residual)
    if afin is None or afin[0] != 0:
        return
    if afin[1] == 0:
        raise ValueError(_IDENTIDAD)
    raise ValueError("La ecuación es una contradicción: la diferencia entre los miembros es constante y distinta de cero.")


def _contiene_decimales(arbol: ast.AST) -> bool:
    return any(isinstance(nodo, ast.Constant) and type(nodo.value) is not int for nodo in ast.walk(arbol))


def _afin_exacto(arbol: ast.AST):
    if any(isinstance(nodo, ast.Name) and nodo.id != "x" for nodo in ast.walk(arbol)):
        return None
    return argumento_afin(arbol)
