# Demostración de inversa por adjunta

## Revisión y arranque

La prueba del 28 de noviembre de 2026 usó `c29fd4f3` en `feature/semana-16-inversa-adjunta-ui`. El directorio del motor de inversa coincide con `5678ddf1`, la revisión de referencia del motor. La rama remota `develop` apuntaba a `99a96a75`, cuya copia local carece de `inversa_adjunta.py`.

Desde la raíz de la revisión que quieras comprobar, ejecuta:

```powershell
.\venv\Scripts\python.exe -m src.main
```

Abre `/algebra-lineal/inversa` en la dirección anunciada por NiceGUI, normalmente `http://localhost:8080`. La demostración usó la misma composición de la aplicación en `http://127.0.0.1:8097/algebra-lineal/inversa` con esta variante de arranque:

```powershell
@'
from nicegui import ui
from src.frontend.aplicacion import inicializar_aplicacion, resolver_secreto_almacenamiento

inicializar_aplicacion()
ui.run(host="127.0.0.1", port=8097, show=False, reload=False,
       title="Scalaris", language="es", storage_secret=resolver_secreto_almacenamiento({}))
'@ | .\venv\Scripts\python.exe -
```

## Recorrido y resultados

1. Comprueba que **Gauss-Jordan sobre [A | I]** esté seleccionado. Pulsa **Quitar fila y columna** hasta obtener una cuadrícula de 2 × 2 y escribe `[[1,2],[3,4]]` por filas. Pulsa **Calcular inversa** y usa **Copiar resultado** para cotejar el determinante y las fracciones exactas.
2. Selecciona **Matriz adjunta por menores y cofactores**. La pantalla vuelve a **Listo para invertir**. Pulsa **Calcular inversa** sin volver a escribir la matriz. Se observó el mismo resultado exacto y el paso inicial mostró las dos filas de la captura original.
3. Abre **Índice de pasos por fases**. Para esta captura, ve al paso 2 para el primer menor y su cofactor, al 7 para la matriz de cofactores, al 8 para la transposición y pulsa **Paso siguiente** para llegar a la división. El paso 11 mostró `A · A⁻¹ = I` con las filas `[1,0]` y `[0,1]`.
4. Edita la primera celda de `1` a `5`. Apareció el aviso **Resultado anterior. Los datos cambiaron**. **Exportar PDF** quedó deshabilitado. **Copiar resultado** conservó el aspecto de botón habilitado, pero al pulsarlo el texto de control del portapapeles quedó intacto. Al recalcular, el determinante pasó a `14` y la inversa a `[[2/7,-1/7],[-3/14,5/14]]`.
5. Repite con las capturas de la tabla. Usa **Añadir fila y columna** o **Quitar fila y columna** para cambiar de tamaño y el selector para contrastar los métodos.

| Captura | Resultado esperado y observado en ambos métodos |
| --- | --- |
| `[[1,2],[3,4]]` | Determinante `-2`. Inversa exacta `[[-2,1],[3/2,-1/2]]`. |
| `[[2]]` | Determinante `2`. Inversa `[[1/2]]`. Adjunta explicó que el determinante del menor vacío vale 1. |
| `[[0]]` | Determinante `0`. «Matriz singular: no tiene inversa». Adjunta explicó por qué se omite la división. |
| `[[1,2],[2,4]]` | Determinante `0`. Mismo diagnóstico de singularidad y procedimiento disponible. |
| `[[1/2,1/3],[2/3,3/4]]` | Determinante `11/72`. Inversa exacta `[[54/11,-24/11],[-48/11,36/11]]`. |

**VERIFICADO.** Recorrido en el navegador integrado, incluida una inspección visual de la tarjeta de Adjunta y de las fracciones en el tema Papel. Las pruebas dirigidas confirmaron también el contrato del controlador, el historial, la vigencia durante cálculos, la exportación y las fórmulas accesibles.

**NO PROBADO visualmente.** En esta sesión quedó pendiente la inspección en Marea y Medianoche, a 320 px, con zoom al 200 % y con lector de pantalla. Para repetirla, aplica cada tema desde **Configuración**, vuelve a calcular la matriz fraccionaria y recorre el selector y el índice con el teclado. Comprueba el foco y que el desplazamiento horizontal quede dentro de las fórmulas. En **Exportar PDF**, abre el archivo y coteja método, captura, procedimiento, resultado y productos de comprobación. La generación y la estructura del PDF sí se probaron de forma automatizada.

## Pruebas y revisión

```powershell
.\venv\Scripts\python.exe -m pytest -q tests/test_controlador_inversa_metodos.py tests/test_inversa_adjunta_presentacion.py tests/test_inversa_selector_adjunta.py tests/test_inversa_adjunta_vigencia.py tests/test_inversa_adjunta_pdf.py
.\venv\Scripts\python.exe -m pytest -q
.\venv\Scripts\python.exe -m compileall -q src tests
git diff --check
git diff --quiet 5678ddf1 HEAD -- src/backend/resolutores/operaciones_matrices/inversa
git ls-remote origin refs/heads/develop refs/heads/feature/semana-16-inversa-adjunta-ui
```

Pasaron las 63 pruebas dirigidas, las 7.069 de la suite completa, la compilación y las comprobaciones locales de Git. La suite emitió un aviso de obsolescencia de `httpx` con `starlette.testclient`. Las pruebas existentes ya cubren los escenarios del recorrido y se conservaron.

La revisión documental de seguridad, regresiones y mantenibilidad fue directa. Queda un hallazgo de interfaz de severidad baja en `src/frontend/vistas/algebra/operaciones_inversas/piezas/_tarjeta_inversa.py`: después de editar, **Copiar resultado** sigue disponible como control aunque la acción se rechaza. El aviso de vigencia y la protección contra la copia se verificaron en el navegador.

## Evidencia para GitHub

| Issue | Evidencia local | Condición para el cierre |
| --- | --- | --- |
| [#107 · Motor de adjunta](https://github.com/LitSoloSteven/Scalaris-CalculadoraAlgebraLineal/issues/107) | Motor de referencia y pruebas del controlador con aritmética exacta, trazas y casos singulares. | Verificar el motor en `develop`. |
| [#108 · Interfaz de adjunta](https://github.com/LitSoloSteven/Scalaris-CalculadoraAlgebraLineal/issues/108) | Selector, vigencia, procedimiento y PDF en las pruebas dirigidas. Recorrido comprobado en el navegador. | Repetir el recorrido sobre el candidato integrado en `develop`. |
| [#109 · Demostración](https://github.com/LitSoloSteven/Scalaris-CalculadoraAlgebraLineal/issues/109) | Capturas, pasos de reproducción y resultados en este documento. | Incorporar la demostración y comprobar sus referencias en `develop`. |
| [#101 · Inversa por adjunta](https://github.com/LitSoloSteven/Scalaris-CalculadoraAlgebraLineal/issues/101) | Selector, determinante, menores, cofactores, transposición, división e identidad. Las pruebas dirigidas y la tabla documentan la exactitud y los casos 1 × 1, fraccionarios y singulares. | Volver a comprobar estos criterios y el estado de los tres subissues tras la integración. |

La consulta remota del 28 de noviembre devolvió `develop` en `99a96a75` y ninguna referencia para la rama local de la interfaz. En esa fecha, los cuatro issues figuraban abiertos en la API de GitHub. La verificación sobre `develop` y los cierres quedan pendientes de la integración.
