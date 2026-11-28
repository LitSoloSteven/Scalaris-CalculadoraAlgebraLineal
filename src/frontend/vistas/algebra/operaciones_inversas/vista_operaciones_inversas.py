"""Composicion de la vista de matriz inversa."""
from __future__ import annotations

from nicegui import ui
from src.backend.constantes import DIMENSION_MAXIMA_COFACTORES, DIMENSION_MAXIMA_INVERSA
from src.backend.resolutores.operaciones_matrices.determinante.cofactores import MAXIMO_NODOS_COFACTORES
from src.backend.utilidades.captura.estado_captura import captura_vacia
from src.frontend.controladores.algebra.operaciones_inversas.calculo.metodos import (
    METODO_ADJUNTA,
    METODO_GAUSS_JORDAN,
    construir_captura_inversa,
    validar_metodo_inversa,
)
from src.frontend.controladores.algebra.operaciones_inversas.contexto.contexto import obtener_contexto_inversa, obtener_senales_inversa
from src.frontend.controladores.compartido.sesion.sesion_matricial import invalidar_resultado

from src.frontend.componentes.aplicacion.controles.selector_opciones import SelectorOpciones
from src.frontend.componentes.glosa.panel.panel_ia import PanelIA
from src.frontend.componentes.captura.paneles.calculadora import PanelCalculadora
from src.frontend.componentes.aplicacion.controles.estructura_aplicacion import crear_estructura_aplicacion
from src.frontend.navegacion import ruta_de
from src.frontend.componentes.captura.paneles.panel_matriz_cuadrada import PanelMatrizCuadrada
from src.frontend.componentes.captura.nucleo.cuadricula_base import ubicar_celda_matriz
from src.frontend.vistas.algebra.operaciones_inversas.mixins.mixin_historial import MixinHistorialOperacionesInversas
from src.frontend.vistas.algebra.operaciones_inversas.mixins.mixin_resultados import MixinResultadosOperacionesInversas
from src.frontend.vistas.algebra.operaciones_inversas.mixins.mixin_pasos import MixinPasosOperacionesInversas

NOMBRE_SELECTOR_INVERSA = 'Método para calcular la inversa'
OPCIONES_METODOS_INVERSA = (
    (METODO_GAUSS_JORDAN, 'Gauss-Jordan', 'Gauss-Jordan sobre [A | I]'),
    (METODO_ADJUNTA, 'Adjunta', 'Matriz adjunta por menores y cofactores'),
)


class VistaOperacionesInversas(MixinResultadosOperacionesInversas, MixinPasosOperacionesInversas, MixinHistorialOperacionesInversas):
    """Controlador de vista modular para el cálculo de la Matriz Inversa."""

    def __init__(self):
        self.panel_matriz_cuadrada = PanelMatrizCuadrada()
        self.calculadora = PanelCalculadora()
        self.selector_metodo: SelectorOpciones | None = None

        self.contenedor_resultados: ui.column | None = None
        self.pestanas_herramientas: ui.tabs | None = None
        self.contenedor_vista_previa: ui.column | None = None
        self.tarea_vista_previa = None
        self.historial: list[dict] = []
        self.contenedor_historial: ui.column | None = None
        self.ultimo_resultado: dict | None = None

        self.reproductor_pasos = None
        self._huella_resultado: str | None = None
        self._revision_resultado: int | None = None
        self._identificador_calculo: int = 0
        self._revision_captura: int = 0

    def construir(self, token_transferencia: str = ''):
        """Construye la interfaz completa de la vista."""
        self._registrar_desmontaje()
        self.panel_ia = PanelIA(self)
        crear_estructura_aplicacion(self, ruta_activa=ruta_de('inversa'))

        self.panel_matriz_cuadrada.inyectar_recursos_cliente()
        self.panel_matriz_cuadrada.al_cambiar_datos = self._al_cambiar_matriz
        self.calculadora.inyectar_recursos_cliente()

        with ui.column().classes('w-full max-w-7xl mx-auto p-6 mt-4 vista-raiz disposicion-herramienta sesion-vista'):
            self.contenedor_transferencia = ui.column().classes('w-full')
            self._renderizar_cabecera()

            with ui.element('div').classes('disposicion-captura-fila mb-2'):
                self._renderizar_columna_captura()
                self._renderizar_columna_herramientas()

            self.contenedor_resultados = ui.column().classes(
                'disposicion-resultados panel-tarjeta p-6 items-center justify-center min-h-[280px]'
            ).props('id="inversa-resultados"')
            self.restablecer_resultados()

        self.panel_ia.construir()
        self._procesar_transferencia_inicial(token_transferencia)

    def _renderizar_cabecera(self) -> None:
        """Renderiza título y subtítulo de la herramienta."""
        with ui.column().classes('mb-2'):
            ui.label('Matriz inversa').classes('text-2xl font-bold texto-principal').props('role="heading" aria-level="1"')
            ui.label('Gauss-Jordan sobre [A | I] o matriz adjunta, con aritmética exacta.').classes(
                'fuente-pequena texto-secundario uppercase sesion-subtitulo'
            )

    def _renderizar_columna_captura(self) -> None:
        """Renderiza el selector de método, la cuadrícula de captura y los botones de acción."""
        with ui.column().classes('disposicion-panel'):
            self.selector_metodo = SelectorOpciones(
                OPCIONES_METODOS_INVERSA,
                METODO_GAUSS_JORDAN,
                self._al_cambiar_metodo,
                NOMBRE_SELECTOR_INVERSA,
            )
            self._renderizar_regiones_metodo()
            self.panel_matriz_cuadrada.construir_contenedor()
            with ui.row().classes('w-full mt-6 gap-4'):
                self._construir_boton_limpieza()

                ui.button(
                    'Calcular inversa',
                    on_click=lambda evento: self.calcular(evento.sender),
                    color=None,
                ).classes('boton-principal flex-[2] py-3').props('ripple=false')

    def _renderizar_regiones_metodo(self) -> None:
        region_gj = ui.column().classes('w-full mt-2 mb-3')
        with region_gj:
            ui.label(
                f'Eliminación sobre [A | I], hasta {DIMENSION_MAXIMA_INVERSA}×{DIMENSION_MAXIMA_INVERSA}.'
            ).classes('text-xs texto-secundario')
        self.selector_metodo.asociar_contenido(METODO_GAUSS_JORDAN, region_gj)

        region_adj = ui.column().classes('w-full mt-2 mb-3')
        with region_adj:
            ui.label(
                f'Menores y cofactores exactos, hasta {DIMENSION_MAXIMA_COFACTORES}×{DIMENSION_MAXIMA_COFACTORES} '
                f'(máximo {MAXIMO_NODOS_COFACTORES} nodos).'
            ).classes('text-xs texto-secundario')
        self.selector_metodo.asociar_contenido(METODO_ADJUNTA, region_adj)

    def metodo_actual(self) -> str:
        """Devuelve el método de inversión seleccionado actualmente."""
        if self.selector_metodo is not None and self.selector_metodo.value:
            return self.selector_metodo.value
        return METODO_GAUSS_JORDAN

    def seleccionar_metodo(self, metodo: str) -> None:
        """Cambia el método activo cuando el valor es válido sin iniciar cálculo."""
        metodo_valido, mensaje = validar_metodo_inversa(metodo)
        if mensaje is not None or metodo_valido is None or self.selector_metodo is None:
            return
        self.selector_metodo.set_value(metodo_valido)

    def obtener_captura_canonica(self) -> dict:
        """Devuelve la captura normalizada con dimensión, celdas y método vigente."""
        return construir_captura_inversa(
            self.panel_matriz_cuadrada.dimension,
            self.panel_matriz_cuadrada.obtener_datos_matriz(),
            self.metodo_actual(),
        )

    def _cargar_desde_transferencia(self, datos: list[list[str]]) -> None:
        invalidar_resultado(self)
        self._revision_resultado = None
        self.panel_matriz_cuadrada.cargar_matriz(datos, conservar_ceros=True)

    def _procesar_transferencia_inicial(self, token_transferencia: str) -> None:
        """Recupera la matriz desde navegación entrante si existe token."""
        from src.frontend.componentes.resultados.acciones.transferencia import recibir_matriz
        recibir_matriz(
            token_transferencia, "inversa",
            self._cargar_desde_transferencia,
            self.contenedor_transferencia,
        )

    def obtener_contexto_ia(self):
        """Delega la serializacion de captura y resultado al controlador."""
        return obtener_contexto_inversa(self)

    def obtener_senales_ia(self):
        """Delega las senales y coordenadas invalidas al controlador."""
        return obtener_senales_inversa(self)

    def enfocar_celda(self, coordenada: tuple[int, int]):
        """Enfoca la coordenada indicada para revisar una celda inválida."""
        if coordenada and hasattr(self, 'panel_matriz_cuadrada'):
            ubicar_celda_matriz("A", *coordenada)

    def esta_completamente_vacio(self) -> bool:
        """Consulta la presencia de texto en el panel matricial."""
        return captura_vacia(self.panel_matriz_cuadrada.cache.values(), considerar_cero=False)

    def _campos_visuales_limpieza(self) -> list:
        return [self.panel_matriz_cuadrada.contenedor_cuadricula]
