"""Representación de la notación de entrada de una función o ecuación real."""
import re
from dataclasses import dataclass

from ...compartido.limites_raices import LONGITUD_MAXIMA_EXPRESION
from .normalizacion_funcion import normalizar_expresion

_COMPARACION = re.compile(r"==|!=|[<>≤≥≠≡]")


@dataclass(frozen=True)
class EntradaFuncion:
    """Texto original y miembros con la notación de la gramática real."""

    original: str
    izquierda: str
    derecha: str | None = None

    @property
    def residual(self) -> str:
        """Devuelve la diferencia de miembros o la función original normalizada."""
        if self.derecha is None:
            return self.izquierda
        return f"({self.izquierda})-({self.derecha})"


def leer_entrada_funcion(texto: str) -> EntradaFuncion:
    """Normaliza los miembros y lanza ValueError si la notación excede los límites."""
    if not isinstance(texto, str) or len(texto) > LONGITUD_MAXIMA_EXPRESION:
        raise ValueError(f"La expresión admite hasta {LONGITUD_MAXIMA_EXPRESION} caracteres.")
    if _COMPARACION.search(texto):
        raise ValueError("Usa un solo signo = para la ecuación. No se admiten comparaciones ni desigualdades.")
    original = texto.strip()
    izquierda, igualdad, derecha = original.partition("=")
    if not igualdad:
        return EntradaFuncion(original, normalizar_expresion(izquierda))
    if "=" in derecha:
        raise ValueError("Escribe una sola igualdad, con un único signo =.")
    if not izquierda.strip() or not derecha.strip():
        raise ValueError("Escribe una expresión a cada lado del signo =.")
    izquierda = normalizar_expresion(izquierda)
    derecha = normalizar_expresion(derecha)
    if len(izquierda) + len(igualdad) + len(derecha) > LONGITUD_MAXIMA_EXPRESION:
        raise ValueError(f"La ecuación normalizada excede {LONGITUD_MAXIMA_EXPRESION} caracteres.")
    return EntradaFuncion(original, izquierda, derecha)
