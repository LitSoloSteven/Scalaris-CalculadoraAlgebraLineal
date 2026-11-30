"""Exportación del planteamiento y resultado vigente de los métodos de raíces."""
from types import SimpleNamespace

from src.ai.huellas import calcular_huella
from src.frontend.componentes.exportacion_pdf.montaje.boton import renderizar_boton_pdf
from src.frontend.componentes.exportacion_pdf.montaje.integracion import identificador_raiz
from src.frontend.controladores.exportacion_pdf.documento.vigencia import EnlacePDF
from src.frontend.controladores.raices.compartido.formato.formato_funcion_real import datos_ecuacion


def entrada_documental_raices(metodo: str, entrada: dict) -> dict:
    """Devuelve el enunciado y, si hay una igualdad, la función usada por el método."""
    expresion = entrada["expresion"]
    datos = datos_ecuacion(expresion) or {"expresion": expresion}
    parametros = {
        "extremo_izquierdo": "Extremo izquierdo", "extremo_derecho": "Extremo derecho",
        "x0": "Punto inicial x₀", "x1": "Segundo punto x₁", "unidad_angular": "Unidad angular",
        "decimales": "Decimales", "tolerancia": "Tolerancia", "limite_iteraciones": "Máximo de iteraciones",
    }
    return {"metodo": metodo, **datos, **{
        etiqueta: entrada[clave] for clave, etiqueta in parametros.items() if entrada.get(clave) is not None
    }}


def montar_exportacion_raices(metodo: str, resultado: dict, contenedor, resumen, resultado_actual) -> None:
    """Ofrece el PDF del resultado mientras sigan montados su resumen y su captura."""
    if resultado.get("estado") != "EXITO" or not resultado.get("entrada"):
        return
    entrada = entrada_documental_raices(metodo, resultado["entrada"])
    documento = SimpleNamespace(_huella_resultado=calcular_huella(entrada))

    def leer_estado() -> tuple:
        """Entrega el resultado solo mientras su región original siga visible."""
        vigente = not resumen.is_deleted and resultado_actual() is resultado
        return contenedor, resultado if vigente else None, 0, resumen.id

    enlace = EnlacePDF(documento, lambda: entrada, identificador_raiz(contenedor), leer_estado=leer_estado)
    renderizar_boton_pdf("raices", resultado, enlace)
