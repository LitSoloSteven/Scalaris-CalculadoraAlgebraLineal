"""Auxiliares de montaje de campos, acciones y ciclo de vida en métodos abiertos."""
from nicegui import ui

from src.frontend.componentes.aplicacion.base.simbolos import habilitar_simbolos
from src.frontend.componentes.captura.ecuaciones.limpieza_captura import crear_boton_limpieza
from src.frontend.controladores.compartido.sesion.actualizacion_cancelable import cancelar_actualizacion
from src.frontend.controladores.raices.metodos_abiertos import LONGITUD_MAXIMA_NUMERICA
from src.frontend.vistas.raices.metodos_abiertos.grafica.figura import crear_figura_metodos_abiertos


def asignar_campos_restaurados(vista, captura: dict) -> None:
    """Rellena los campos restaurados desde un historial sin activar el recálculo."""
    mapa = (
        ("expresion", vista.expresion),
        ("x0", vista.x0),
        ("x1", vista.x1),
        ("tolerancia", vista.tolerancia),
        ("limite_iteraciones", vista.limite),
    )
    for clave, campo in mapa:
        if clave in captura and captura[clave] is not None:
            campo.set_value(str(captura[clave]))


def restablecer_valores_captura(vista, tolerancia: str, limite: str) -> None:
    """Devuelve los controles de captura de métodos abiertos a sus valores iniciales."""
    vista.metodo.set_value("newton")
    for campo, valor in (
        (vista.expresion, ""),
        (vista.x0, ""),
        (vista.x1, ""),
        (vista.tolerancia, tolerancia),
        (vista.limite, limite),
    ):
        campo.set_value(valor)


def restaurar_captura_vista(vista, captura: dict) -> None:
    """Restaura método, campos y previas de la vista sin ejecutar el cálculo."""
    vista._restaurando = True
    try:
        if vista.previa is not None:
            vista.previa.cancelar_seleccion()
        metodo = captura.get("metodo")
        if metodo in ("newton", "secante"):
            vista.metodo.set_value(metodo)
        asignar_campos_restaurados(vista, captura)
        vista.x1.set_visibility(vista.metodo.value == "secante")
        vista.invalidar_resultado()
        if vista.previa_formula is not None:
            vista.previa_formula.refrescar(vista.expresion.value or "")
        if vista.previa is not None:
            vista.previa.reiniciar_encuadre()
            vista.previa.programar()
    finally:
        vista._restaurando = False


def limpiar_captura_vista(vista, tolerancia: str, limite: str) -> None:
    """Restablece la captura completa, las previas y el estado de selección."""
    vista._restaurando = True
    try:
        if vista.previa is not None:
            vista.previa.cancelar_seleccion()
        restablecer_valores_captura(vista, tolerancia, limite)
        vista.x1.set_visibility(False)
        vista.invalidar_resultado()
        if vista.previa_formula is not None:
            vista.previa_formula.refrescar("")
        if vista.previa is not None:
            vista.previa.reiniciar_encuadre()
            vista.previa.programar()
    finally:
        vista._restaurando = False


def construir_campos(vista) -> None:
    """Crea los campos numéricos de semillas, tolerancia y límite de iteraciones."""
    with ui.row().classes("metodos-raices-campos w-full"):
        vista.x0 = _crear_campo_numerico("Punto inicial x0", "")
        vista.x1 = _crear_campo_numerico("Segundo punto x1", "")
        vista.tolerancia = _crear_campo_numerico("Tolerancia ε", "1e-6")
        vista.limite = _crear_campo_numerico("Máximo de iteraciones", "100", "entero")


def construir_acciones(vista) -> None:
    """Monta el botón principal de cálculo y el control compartido de limpieza."""
    with ui.row().classes("metodos-raices-acciones w-full flex-wrap items-center"):
        ui.button("Calcular raíz", on_click=vista.calcular).classes(
            "boton-principal metodos-raices-calcular").props("ripple=false")
        vista.limpieza = crear_boton_limpieza(
            vista, lambda: not vista.resultados.is_deleted,
            lambda: [vista.expresion, vista.x0, vista.x1, vista.tolerancia, vista.limite],
            campo_foco=vista.expresion,
        )
        vista.limpieza.boton.classes(remove="flex-1 py-3", add="metodos-raices-limpieza")


def vincular_ciclo_vida(vista) -> None:
    """Suspende y reanuda la previa matemática y Glosa con la conexión del cliente."""
    def _cerrar() -> None:
        vista._cerrada = True
        if vista.previa_formula is not None:
            vista.previa_formula.cerrar()
        if vista.panel_ia is not None:
            cancelar_actualizacion(getattr(vista.panel_ia, "_tarea_actualizacion", None))
            vista.panel_ia.foco_explicacion = None
            vista.panel_ia.contexto_adjuntado = ""

    def _reabrir() -> None:
        if not vista._cerrada or vista.resultados is None or vista.resultados.is_deleted:
            return
        vista._cerrada = False
        if vista.previa_formula is not None:
            vista.previa_formula.reabrir(vista.expresion.value or "")
        if vista.panel_ia is not None:
            vista.panel_ia.limpiar_foco_explicacion()
            vista.panel_ia.limpiar_contexto()
            vista.panel_ia.programar_actualizacion_contexto()

    cliente = ui.context.client
    cliente.on_disconnect(_cerrar)
    cliente.on_delete(_cerrar)
    cliente.on_connect(_reabrir)


def _crear_campo_numerico(etiqueta: str, valor: str, perfil: str = "real"):
    campo = ui.input(etiqueta, value=valor).props(
        f"maxlength={LONGITUD_MAXIMA_NUMERICA} autocomplete=off").classes("matriz-entrada min-w-0 flex-1")
    habilitar_simbolos(campo, perfil)
    return campo


def actualizar_figura_vista(vista, fila: dict | None) -> None:
    """Genera y publica la figura vigente de métodos abiertos en el nodo Plotly."""
    if vista.grafica is None or vista.grafica.is_deleted:
        return
    previa = vista.previa
    opciones = (
        {"rango_camara": previa.rango_camara, "identidad": previa.identidad,
         "revision_vista": previa.revision_vista, "puntos_borrador": previa.puntos_borrador}
        if previa is not None else None
    )
    figura = crear_figura_metodos_abiertos(
        previa.respuesta if previa is not None else None,
        vista.ultimo_resultado, fila, opciones_vista=opciones,
    )
    vista.grafica.update_figure(figura)
