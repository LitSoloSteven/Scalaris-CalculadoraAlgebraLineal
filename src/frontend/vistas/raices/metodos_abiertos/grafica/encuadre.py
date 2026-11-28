"""Validación de semillas del borrador y cálculo de encuadre visual en métodos abiertos."""
import math

from src.frontend.controladores.raices.compartido.formato.captura_real import real_capturado
from src.frontend.controladores.raices.metodos_abiertos import LONGITUD_MAXIMA_NUMERICA


def rango_ventana_abscisas(puntos: list[float]) -> tuple[float, float] | None:
    """Calcula un rango X con margen proporcional alrededor de las abscisas dadas."""
    validos = [float(abscisa) for abscisa in puntos if abscisa is not None and math.isfinite(float(abscisa))]
    if not validos:
        return None
    minimo, maximo = min(validos), max(validos)
    escala = max(abs(minimo), abs(maximo))
    margen = max((maximo - minimo) * 0.3, min(0.5, escala * 0.04), 0.05)
    inferior, superior = minimo - margen, maximo + margen
    if not (math.isfinite(inferior) and math.isfinite(superior) and math.isfinite(superior - inferior)):
        return None
    return (inferior, superior) if inferior < superior else None


def validar_semillas_borrador(metodo: str, x0: object, x1: object = None) -> tuple[float, ...]:
    """Valida las semillas del borrador conservando el orden elegido por el usuario."""
    primero = _parsear_semilla(x0, "el punto inicial x0")
    if metodo != "secante":
        return (primero,)
    segundo = _parsear_semilla(x1, "el segundo punto x1")
    if primero == segundo:
        raise ValueError("Secante requiere dos puntos iniciales distintos.")
    return (primero, segundo)


def encuadre_semillas(metodo: str, x0: object, x1: object = None) -> tuple[float, float]:
    """Devuelve el rango X para encuadrar la semilla de Newton o el intervalo de Secante."""
    semillas = validar_semillas_borrador(metodo, x0, x1)
    if metodo != "secante":
        rango = rango_ventana_abscisas([semillas[0]])
        if rango is None:
            raise ValueError("El rango alrededor de x0 no se puede representar. Usa un valor más cercano al origen.")
        return rango
    inferior, superior = sorted(semillas)
    if not math.isfinite(superior - inferior) or inferior >= superior:
        raise ValueError("El rango entre x0 y x1 no se puede representar. Usa valores más cercanos.")
    return inferior, superior


def _parsear_semilla(valor: object, etiqueta: str) -> float:
    if valor is None or (isinstance(valor, str) and not valor.strip()):
        raise ValueError(f"Ingresa {etiqueta} para continuar.")
    if isinstance(valor, str) and len(valor) > LONGITUD_MAXIMA_NUMERICA:
        raise ValueError(f"El texto de {etiqueta} supera {LONGITUD_MAXIMA_NUMERICA} caracteres.")
    numero = real_capturado(valor, etiqueta.capitalize())
    if not math.isfinite(numero):
        raise ValueError(f"{etiqueta.capitalize()} debe ser un número real finito.")
    return numero
