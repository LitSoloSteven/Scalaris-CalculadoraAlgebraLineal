"""Renderizado detallado de la tarjeta de matriz inversa calculada exitosamente."""
from __future__ import annotations

from nicegui import ui
from src.frontend.componentes.aplicacion.base.sonido import notificar
from src.frontend.componentes.resultados.acciones.avisos_resultado import renderizar_aviso_resultado

from src.backend.constantes import DIMENSION_MAXIMA_SISTEMAS
from src.frontend.controladores.algebra.operaciones_inversas.calculo.metodos import (
    METODO_ADJUNTA,
    NOMBRES_METODOS_INVERSA,
)
from src.frontend.controladores.algebra.operaciones_inversas.contexto.presentacion import preparar_opciones_inversa
from src.backend.utilidades.formato.formateadores import formatear_fraccion_texto
from src.frontend.componentes.reproductor_pasos.formato.cuerpos import renderizar_latex
from src.frontend.componentes.reproductor_pasos.formato.html_tablas import html_tabla_matriz
from src.frontend.componentes.resultados.analisis.desarrollo_comprobacion import mostrar_desarrollo
from src.frontend.componentes.resultados.acciones.acciones_matriz import renderizar_acciones_matriz
from src.frontend.componentes.resultados.acciones.copia_resultado import renderizar_copia_resultado
from src.frontend.componentes.exportacion_pdf.montaje.integracion import region_pdf, completar_exportacion, identificador_raiz
from src.frontend.controladores.exportacion_pdf.documento.vigencia import EnlacePDF
from src.frontend.vistas.algebra.operaciones_inversas.piezas._resumen_adjunta import (
    renderizar_recuperacion_limite_adjunta,
    renderizar_resumen_matrices_adjunta,
    renderizar_singular_adjunta,
)


def renderizar_resultado_error(vista, resultado: dict) -> None:
    """Renderiza el mensaje de error, resalta celdas o ofrece cambio de método ante límites."""
    renderizar_aviso_resultado(resultado.get('mensaje', 'Error en los datos ingresados.'), 'error',
                              'items-center gap-2 px-4 py-2 distintivo-error mb-4 w-fit')
    if resultado.get('celda_error'):
        r, c = resultado['celda_error']
        vista.enfocar_celda((r, c))
        notificar(resultado.get('mensaje', 'Celda inválida'), type='negative')
    renderizar_recuperacion_limite_adjunta(vista, resultado)


def renderizar_resultado_singular(vista, resultado: dict, dimension: int) -> None:
    """Renderiza la información de matriz singular y pasos según el método activo."""
    with region_pdf('inversa-resumen'):
        renderizar_aviso_resultado('Matriz singular: no tiene inversa', 'warning',
                                  'items-center gap-2 px-4 py-2 distintivo-error mb-4 w-fit')
        with ui.row().classes('panel-tarjeta px-4 py-2 fuente-pequena items-center gap-4 flex-wrap mb-6 w-full'):
            ui.label(f"{dimension} × {dimension}").classes('font-bold texto-principal inversa-dato')
            ui.label(resultado.get('metodo_nombre', 'Gauss-Jordan')).classes('texto-principal inversa-dato')
            ui.label('det(A) = 0').classes('font-semibold texto-principal inversa-dato')
            total_pasos = resultado.get('estadisticas', {}).get('total')
            if total_pasos:
                ui.label(f"{total_pasos} pasos").classes('texto-secundario inversa-dato')
            tiempo = resultado.get('tiempo_transcurrido_segundos')
            if tiempo is not None:
                ui.label(f"calculado en {tiempo:.2f} s").classes('texto-secundario inversa-dato')

    if resultado.get('metodo') == METODO_ADJUNTA:
        renderizar_singular_adjunta(resultado, dimension)
    else:
        _renderizar_singular_gauss_jordan(resultado, dimension)

    if getattr(vista, 'panel_ia', None):
        vista.panel_ia.renderizar_sugerencias_en_linea()

    if resultado.get('pasos'):
        vista._renderizar_seccion_pasos(resultado)
    if resultado.get('comprobaciones'):
        _renderizar_comprobaciones(resultado, dimension)


def _renderizar_singular_gauss_jordan(resultado: dict, dimension: int) -> None:
    with ui.column().classes('panel-tarjeta p-6 w-full min-w-0 mb-6 gap-3').props('data-pdf-captura=inversa-resultado'):
        ui.label('Matriz Singular (det = 0)').classes('text-lg font-bold texto-principal')
        ui.label(
            'Una matriz cuadrada tiene inversa si y solo si det(A) ≠ 0. '
            'Aquí det(A) = 0, por lo tanto no es posible obtener un pivote en cada columna.'
        ).classes('text-sm texto-secundario')

        ui.label('Matriz evaluada A:').classes('text-sm font-semibold texto-principal mt-2')
        if preparar_opciones_inversa(dimension)['mostrar_latex'] and resultado.get('matriz_a_latex'):
            renderizar_latex(f"A = {resultado['matriz_a_latex']}", componer=False)
        elif resultado.get('matriz_a'):
            ui.html(html_tabla_matriz(resultado['matriz_a']))


def renderizar_resultado_exitoso(vista, resultado: dict, dimension: int, es_vigente=None) -> None:
    """Presenta estado, matrices, acciones y comprobaciones de la inversa recibida."""
    estadisticas = resultado.get('estadisticas', {})
    detalle_metodo = (
        f"{estadisticas.get('cofactores', 0)} cofactores"
        if resultado.get('metodo') == METODO_ADJUNTA
        else f"{estadisticas.get('intercambios', 0)} intercambios"
    )
    with region_pdf('inversa-resumen'):
        renderizar_aviso_resultado('Matriz invertible', 'check_circle',
                                  'items-center gap-2 px-4 py-2 distintivo-exito mb-4 w-fit')
        with ui.row().classes('panel-tarjeta px-4 py-2 fuente-pequena items-center gap-4 flex-wrap mb-6 w-full'):
            ui.label(f"{dimension} × {dimension}").classes('font-bold texto-principal inversa-dato')
            ui.label(resultado.get('metodo_nombre', 'Gauss-Jordan')).classes('texto-principal inversa-dato')
            ui.label(f"det(A) = {resultado['determinante_texto']} ≠ 0").classes('font-semibold texto-principal inversa-dato')
            ui.label(f"{estadisticas.get('total', 0)} pasos").classes('texto-secundario inversa-dato')
            ui.label(detalle_metodo).classes('texto-secundario inversa-dato')
            ui.label(f"calculado en {resultado['tiempo_transcurrido_segundos']:.2f} s").classes('texto-secundario inversa-dato')

    if getattr(vista, 'panel_ia', None):
        vista.panel_ia.renderizar_sugerencias_en_linea()

    _renderizar_tarjeta_matriz(resultado, dimension, es_vigente)
    _renderizar_comprobaciones(resultado, dimension)
    vista._renderizar_seccion_pasos(resultado)
    _renderizar_interpretacion(resultado)


def _renderizar_tarjeta_matriz(resultado: dict, dimension: int, es_vigente=None) -> None:
    """Dibuja la tarjeta con la representacion de A y A^-1 y botones de accion."""
    with ui.column().classes('panel-tarjeta p-6 w-full min-w-0 mb-6').props('data-pdf-captura=inversa-resultado'):
        ui.label('Resultado: A⁻¹').classes('text-lg font-bold texto-principal mb-4')

        if preparar_opciones_inversa(dimension)['mostrar_latex']:
            with ui.row().classes('items-center justify-center gap-6 flex-wrap w-full my-4'):
                renderizar_latex(f"A = {resultado['matriz_a_latex']}", componer=False)
                ui.icon('arrow_forward', size='md').classes('texto-secundario')
                renderizar_latex(f"A^{{-1}} = {resultado['inversa_latex']}", componer=False)
        else:
            _renderizar_matrices_tabulares(resultado)

        _agregar_botones_acciones(resultado, dimension, es_vigente)

        with ui.expansion('Ver A⁻¹ en decimales (≈4 cifras)', icon='numbers').classes(
            'w-full mt-3 panel-tarjeta'
        ).props('header-class="font-bold texto-principal text-sm"'):
            ui.html(html_tabla_matriz(resultado['inversa'], decimales=True))

        if resultado.get('metodo') == METODO_ADJUNTA:
            renderizar_resumen_matrices_adjunta(resultado, dimension)

        ui.label(
            'Cada columna j de A⁻¹ es la solución x de A·x = eⱼ (eⱼ = columna j de la identidad).'
        ).classes('texto-secundario fuente-pequena mt-3')


def _renderizar_matrices_tabulares(resultado):
    """Presenta la matriz de entrada y su inversa mediante tablas desplazables."""
    with ui.row().classes('items-start justify-center gap-8 flex-wrap w-full my-4'):
        with ui.column().classes('items-center disposicion-ajustada'):
            ui.label('A').classes('font-bold texto-principal mb-2')
            ui.html(html_tabla_matriz(resultado['matriz_a']))
        with ui.column().classes('items-center disposicion-ajustada'):
            ui.label('A⁻¹').classes('font-bold texto-principal mb-2')
            ui.html(html_tabla_matriz(resultado['inversa']))


def _agregar_botones_acciones(resultado: dict, dimension: int, es_vigente=None) -> None:
    """Ofrece la copia y transferencia de la matriz inversa con control de vigencia."""
    def ir_a_sistemas():
        """Transfiere la inversa calculada al editor de sistemas lineales si sigue vigente."""
        if es_vigente is not None and not es_vigente():
            return
        if not preparar_opciones_inversa(dimension)['transferir_sistema']:
            notificar(f"Sistemas de ecuaciones admite hasta {DIMENSION_MAXIMA_SISTEMAS}×{DIMENSION_MAXIMA_SISTEMAS}; tu matriz es de {dimension}×{dimension}.", type='warning')
            return
        datos = [[formatear_fraccion_texto(resultado['inversa'].obtener(r, c)) for c in range(dimension)] for r in range(dimension)]
        from src.frontend.componentes.resultados.acciones.transferencia import guardar_matriz, url_transferencia
        from src.frontend.navegacion import ruta_de
        token = guardar_matriz('inversa', datos)
        ui.navigate.to(url_transferencia(ruta_de('sistemas'), token))

    with (
        ui.row().classes('w-full justify-between items-center mt-4 flex-wrap gap-2').props('data-pdf-excluir'),
        ui.row().classes('gap-2 flex-wrap'),
    ):
        renderizar_copia_resultado(resultado, vigente=es_vigente)
        ui.button('Resolver A·x = b con esta A', on_click=ir_a_sistemas, color=None).classes('boton-discreto text-xs min-h-[44px]').props('ripple=false')


def _renderizar_comprobaciones(resultado: dict, dimension: int) -> None:
    """Muestra comprobaciones formales como expansion."""
    with (
        ui.expansion('Comprobaciones formales', icon='verified', value=True).classes(
        'w-full mb-6 panel-tarjeta'
        ).props('header-class="font-bold texto-principal" data-pdf-captura=inversa-comprobaciones'),
        ui.column().classes('w-full gap-4 p-2'),
    ):
        for comprobacion in resultado.get('comprobaciones', []):
            with ui.row().classes('w-full justify-between items-center gap-4 flex-wrap'):
                ui.label(comprobacion['titulo']).classes('font-bold texto-principal text-sm')
                clase_distintivo = 'distintivo-exito' if comprobacion['coincide'] else 'distintivo-error'
                texto_distintivo = 'Correcto' if comprobacion['coincide'] else 'Incorrecto'
                ui.badge(texto_distintivo, color=None).classes(clase_distintivo)
            if comprobacion.get('detalle_latex'):
                renderizar_latex(comprobacion['detalle_latex'], componer=False)
            mostrar_desarrollo(comprobacion.get('traza', []))
        if not preparar_opciones_inversa(dimension)['mostrar_latex']:
            ui.label('Verificado con aritmética exacta (fracciones).').classes(
                'texto-secundario fuente-pequena italic mt-2'
            )


def _renderizar_interpretacion(resultado: dict) -> None:
    """Bloque explicativo didactico."""
    texto_extra = (
        ' Con la matriz adjunta se obtiene A⁻¹ = (1 / det(A)) · adj(A), donde adj(A) = Cᵀ.'
        if resultado.get('metodo') == METODO_ADJUNTA
        else ''
    )
    with ui.expansion('¿Cómo interpretar este resultado?', icon='help_outline').classes(
        'w-full mt-6 panel-tarjeta'
    ).props('header-class="font-bold texto-principal"'):
        ui.label(
            'A⁻¹ cumple A·A⁻¹ = A⁻¹·A = I. Existe solo si det(A) ≠ 0. '
            'Todos los valores son exactos (fracciones). (Aᵀ)⁻¹ = (A⁻¹)ᵀ.' + texto_extra
        ).classes('texto-secundario text-sm p-3')


def _entrada_documental_inversa(proveedor_entrada) -> dict:
    """Traduce la captura canónica de inversa a etiquetas legibles para el PDF."""
    captura = proveedor_entrada()
    if 'celdas' not in captura:
        return captura
    metodo = captura.get('metodo')
    dimension = captura.get('dimension')
    etiqueta_dimension = (
        f'{dimension}×{dimension}'
        if isinstance(dimension, int) and not isinstance(dimension, bool) and dimension > 0
        else str(dimension or '')
    )
    return {
        'metodo': NOMBRES_METODOS_INVERSA.get(metodo, str(metodo or '')),
        'dimension': etiqueta_dimension,
        'matriz_a': captura['celdas'],
    }


def renderizar_resultado_inversa(vista, resultado: dict, datos_capturados: list[list[str]]):
    """Presenta el resultado exitoso, singular o erróneo de la matriz inversa."""
    vista.contenedor_resultados.clear()
    vista.contenedor_resultados.classes(
        remove='items-center justify-center', add='items-start justify-start'
    )

    estado = resultado.get("estado", "ERROR")
    dimension = resultado.get("dimension", vista.panel_matriz_cuadrada.dimension)
    es_vigente = (
        (lambda: vista.resultado_sigue_vigente(resultado))
        if hasattr(vista, 'resultado_sigue_vigente')
        else (lambda: getattr(vista, 'ultimo_resultado', None) is resultado)
    )

    with vista.contenedor_resultados:
        if estado == "ERROR":
            renderizar_resultado_error(vista, resultado)
        elif estado == "SINGULAR":
            renderizar_resultado_singular(vista, resultado, dimension)
        else:
            renderizar_resultado_exitoso(vista, resultado, dimension, es_vigente)
        if estado in ("EXITO", "SINGULAR"):
            renderizar_acciones_matriz("inversa", datos_capturados, vigente=es_vigente)
            proveedor_entrada = (
                vista.obtener_captura_canonica
                if hasattr(vista, 'obtener_captura_canonica')
                else (lambda: {'datos': vista.panel_matriz_cuadrada.obtener_datos_matriz()})
            )
            enlace = EnlacePDF(
                vista,
                proveedor_entrada,
                identificador_raiz(vista.contenedor_resultados),
                leer_entrada_documental=lambda: _entrada_documental_inversa(proveedor_entrada),
            )
            completar_exportacion(vista, 'inversa', resultado, enlace)
