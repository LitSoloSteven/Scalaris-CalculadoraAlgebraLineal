"""Preparacion del contexto y senales de la captura de matriz inversa."""
from copy import deepcopy
from src.ai.contexto.contexto import (
    ContextoIA, EstadoContexto, describir_matriz, generar_nota_ventana,
)
from src.frontend.controladores.algebra.operaciones_inversas.contexto.captura_contexto import (
    describir_captura,
    localizar_invalida,
    metodo_captura_vista,
)
from src.backend.constantes import DIMENSION_MAXIMA_CONTEXTO_INVERSA
from src.backend.utilidades.formato.formateadores import formatear_fraccion_texto
from src.frontend.presentacion.sugerencias import Senales


def _preparar_singular_contexto(resultado: dict) -> dict:
    datos: dict = {'estado': 'SINGULAR', 'mensaje': 'Matriz singular (det = 0).'}
    if resultado.get('metodo'):
        datos['metodo'] = resultado['metodo']
    datos_adjunta = resultado.get('datos_adjunta')
    if isinstance(datos_adjunta, dict) and datos_adjunta.get('adjunta') is not None:
        datos['tiene_adjunta'] = True
    return datos


def preparar_resultado_contexto(resultado: dict | None, dimension: int) -> dict | None:
    """Serializa el resultado vigente sin incluir matrices fuera de la ventana de IA."""
    if not resultado:
        return None
    estado = resultado.get('estado')
    if estado == 'SINGULAR':
        return _preparar_singular_contexto(resultado)
    if estado != 'EXITO':
        return {'estado': 'ERROR'}
    datos = {'estado': 'EXITO', 'determinante': resultado.get('determinante_texto'),
             'pasos_totales': resultado.get('estadisticas', {}).get('total', 0)}
    if resultado.get('metodo'):
        datos['metodo'] = resultado['metodo']
    inversa = resultado.get('inversa')
    if dimension <= DIMENSION_MAXIMA_CONTEXTO_INVERSA and inversa:
        datos['inversa'] = describir_matriz([[formatear_fraccion_texto(valor) for valor in fila] for fila in inversa.datos])
    else:
        datos['inversa_omitida'] = True
    return datos


def obtener_contexto_inversa(vista) -> ContextoIA:
    """Construye el contexto de Glosa omitiendo cualquier resultado desactualizado."""
    panel = vista.panel_matriz_cuadrada
    metodo = metodo_captura_vista(vista)
    if panel.esta_vacio():
        entrada = {'metodo': metodo} if metodo is not None else {}
        return ContextoIA(herramienta='inversa', vista='Matriz inversa', etiqueta='Matriz A', entrada=entrada, estado=EstadoContexto(vacio=True))
    descripcion, huella = describir_captura(vista)
    descripcion = deepcopy(descripcion)
    entrada = {'A': descripcion}
    if metodo is not None:
        entrada['metodo'] = metodo
    contexto = ContextoIA(herramienta='inversa', vista='Matriz inversa', etiqueta=f'A ({panel.dimension}×{panel.dimension})', entrada=entrada)
    contexto.nota_ventana = generar_nota_ventana(descripcion)
    huella_resultado = getattr(vista, '_huella_resultado', None)
    revision_resultado = getattr(vista, '_revision_resultado', None)
    revision_actual = getattr(vista, '_revision_captura', None)
    cambio_revision = revision_resultado is not None and revision_actual != revision_resultado
    cambio_huella = huella_resultado is not None and huella != huella_resultado
    contexto.desactualizado = cambio_revision or cambio_huella
    if not contexto.desactualizado:
        contexto.resultado = preparar_resultado_contexto(vista.ultimo_resultado, panel.dimension)
    return contexto


def obtener_senales_inversa(vista) -> Senales:
    """Devuelve coordenadas invalidas y el estado del resultado que sigue vigente."""
    invalida = deepcopy(localizar_invalida(vista))
    resultado = getattr(vista, 'ultimo_resultado', None)
    metodo = metodo_captura_vista(vista)
    banderas = frozenset({metodo}) if metodo is not None else frozenset()
    estado = 'sin_resultado'
    if resultado and not obtener_contexto_inversa(vista).desactualizado:
        estado = {'EXITO': 'exito', 'SINGULAR': 'singular'}.get(resultado.get('estado'), estado)
    return Senales(herramienta='inversa', estado=estado, banderas=banderas, invalida=invalida)
