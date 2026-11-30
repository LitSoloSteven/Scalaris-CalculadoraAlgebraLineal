"""Registro de regiones y armado de figuras a partir de imágenes verificadas."""
from io import BytesIO

from reportlab.platypus import Image, KeepTogether
from src.frontend.nucleo import constantes as medidas
from src.frontend.nucleo.textos import textos
from src.frontend.controladores.exportacion_pdf.recursos.estilos import parrafo
from src.frontend.controladores.exportacion_pdf.recursos.imagenes import ImagenValidada, validar_imagenes
from src.frontend.controladores.exportacion_pdf.documento.secuencia import registro_secuencia


_METODOS_INVERSA_PDF = {'gauss_jordan': 'Gauss-Jordan', 'adjunta': 'Adjunta'}


def _metodo_inversa_pdf(herramienta: str, resultado: dict) -> str | None:
    """Devuelve el nombre legible del método en inversa cuando está disponible."""
    if herramienta != 'inversa':
        return None
    nombre = resultado.get('metodo_nombre')
    if nombre in ('Gauss-Jordan', 'Adjunta'):
        return nombre
    return _METODOS_INVERSA_PDF.get(resultado.get('metodo'))


def _sufijo_descripcion(herramienta: str, resultado: dict, estado: str) -> str:
    """Compone el estado del resultado y el método legible cuando aplica."""
    sufijo = textos.PDF_DESCRIPCION_ESTADO.format(estado=estado)
    metodo = _metodo_inversa_pdf(herramienta, resultado)
    if metodo:
        sufijo += textos.PDF_DESCRIPCION_METODO.format(metodo=metodo)
    return sufijo


def preparar_figuras(herramienta: str, resultado: dict, capturas: list) -> list[dict]:
    """Asocia PNG con títulos registrados; rechaza claves desconocidas mediante ValueError."""
    estados = textos.PDF_ESTADOS_POR_HERRAMIENTA.get(herramienta, {})
    if resultado.get('estado') not in estados:
        raise ValueError(textos.PDF_ERROR_OBSOLETO)
    registro = _elegir_registro(herramienta, capturas)
    imagenes = validar_imagenes(capturas, tuple(registro))
    por_clave = {imagen.clave: imagen for imagen in imagenes}
    obligatorias = textos.PDF_REGIONES_OBLIGATORIAS.get(herramienta, (f'{herramienta}-resumen',))
    if herramienta == 'inversa' and resultado.get('comprobaciones'):
        obligatorias = (*obligatorias, 'inversa-comprobaciones')
    if any(clave not in por_clave for clave in obligatorias):
        raise ValueError(textos.PDF_ERROR_IMAGEN)
    sufijo = _sufijo_descripcion(herramienta, resultado, estados[resultado['estado']])
    figuras = []
    for clave, (titulo, descripcion) in registro.items():
        if clave in por_clave:
            figuras.append({'titulo': titulo, 'descripcion': descripcion + sufijo,
                            'imagen': por_clave[clave]})
    return figuras


def _elegir_registro(herramienta: str, capturas: list) -> dict:
    secuencia = isinstance(capturas, list) and any(
        isinstance(captura, dict) and captura.get('clave') == f'{herramienta}-entrada' for captura in capturas)
    return (registro_secuencia(herramienta) if secuencia
            else textos.PDF_REGIONES_POR_HERRAMIENTA[herramienta])


def construir_figura(figura: dict, numero: int, estilos: dict, espacio: tuple) -> tuple[KeepTogether, bool]:
    """Escala sin deformar y mantiene cita, rótulos, imagen y nota juntos; avisa reducciones."""
    ancho_util, alto_util = espacio
    imagen: ImagenValidada = figura['imagen']
    descripcion = figura['descripcion']
    cita = descripcion[:1].lower() + descripcion[1:]
    bloques = [parrafo(textos.PDF_CITA.format(numero=numero, descripcion=cita), estilos['cuerpo']),
               parrafo(textos.PDF_FIGURA.format(numero=numero), estilos['nivel2']),
               parrafo(figura['titulo'], estilos['cursiva'])]
    nota = parrafo(descripcion, estilos['figura'], nota=True)
    aviso = parrafo(textos.PDF_AVISO_REDUCCION, estilos['figura'])
    alto_textos = sum(bloque.wrap(ancho_util, alto_util)[1] for bloque in (*bloques, nota, aviso))
    alto_maximo = alto_util - max(alto_textos, medidas.PDF_RESERVA_FIGURA_PUNTOS)
    escala_ancho = min(1, ancho_util / imagen.ancho)
    escala = min(escala_ancho, alto_maximo / imagen.alto)
    reducida = escala < escala_ancho
    bloques.append(Image(BytesIO(imagen.datos), width=imagen.ancho * escala,
                         height=imagen.alto * escala, hAlign='CENTER'))
    bloques.append(nota)
    if reducida:
        bloques.append(aviso)
    return KeepTogether(bloques), reducida
