"""Clasificación conservadora de ecuaciones sin una raíz aislada."""
import ast

from ...funcion_real.evaluacion.gramatica_funcion import analizar_expresion
from .dominio_intervalo import argumento_afin

_IDENTIDAD = "La ecuación es una identidad donde ambos miembros están definidos. No hay una raíz aislada."


def comprobar_ecuacion_resoluble(expresion: str) -> None:
    """Rechaza igualdades sin raíz aislada cuando la estructura permite certificarlo."""
    if "=" not in expresion:
        return
    residual = analizar_expresion(expresion, conservar_calculo=True).body
    if ast.dump(residual.left) == ast.dump(residual.right):
        raise ValueError(_IDENTIDAD)
    afin = argumento_afin(residual)
    if afin is None or afin[0] != 0:
        return
    if afin[1] == 0:
        raise ValueError(_IDENTIDAD)
    raise ValueError("La ecuación es una contradicción: la diferencia entre los miembros es constante y distinta de cero.")
