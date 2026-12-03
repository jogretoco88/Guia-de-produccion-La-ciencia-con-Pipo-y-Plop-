# Pipo y Plop · personajes vectoriales por capas

Ilustraciones 2D (no 3D) de **Pipo** (azul) y **Plop** (verde), vectorizadas desde las imágenes originales y separadas en **43 piezas anatómicas** cada uno, listas para animación de recortes (cut‑out).

![Pipo](Pipo.png) ![Plop](Plop.png)

## Archivos

| Archivo | Qué es |
|---|---|
| `Pipo_vector.svg`, `Plop_vector.svg` | Ilustración completa. Capas por color (piel, chaleco o pajarita, botones, ojos, pupilas), contornos y textura. Es la versión más limpia para usar como imagen fija. |
| `Pipo_layers.svg`, `Plop_layers.svg` | El personaje montado, con **una capa por pieza** en orden de profundidad. Cada capa trae su pivote (`data-pivote`) y su padre (`data-padre`). Incluye las capas ocultas «GUIA · pivotes» y, dentro de cada pieza, la zona reconstruida con IA (`__zona_reconstruida_IA`, oculta por defecto). |
| `Pipo.png`, `Plop.png` | Vista previa a resolución original con fondo transparente. |
| `partes/Pipo/`, `partes/Plop/` | Un **SVG y un PNG por pieza** (86 archivos por personaje). El SVG conserva las coordenadas del lienzo original, así que las piezas encajan solas al importarlas. |
| `rig/*_rig.json` | Jerarquía, pivotes, orden z, cajas, archivos de cada pieza, zonas reconstruidas y prueba de articulaciones. |
| `rig/*_control_calidad.json` | Métricas de fidelidad y de estructura. |
| `vistas/*_despiece.png` / `.svg` | Todas las piezas separadas y rotuladas. Rayado magenta = zona reconstruida. Cruz roja = pivote. |
| `vistas/*_explosionado.png` | El personaje con las piezas separadas en su sitio. |
| `vistas/*_prueba_pose.png` / `.svg` y `vistas/*_prueba_pose_2.png` / `.svg` | Dos poses de prueba (brazos hacia fuera y brazos pegados al cuerpo con codos doblados): hombros, codos, muñecas, dedos, cabeza, piernas, pupilas y antenas u orejas giradas, sin huecos en las juntas. |
| `vistas/*_comparacion.png` | Original, `_vector.svg`, `_layers.svg` y mapa de diferencias (×3). |
| `vistas/*_guias_IA_pivotes.png` | Montaje con las zonas reconstruidas y los pivotes visibles. |
| `animacion/Pipo_y_Plop_animacion.mp4` / `.gif` | Animación corta en bucle hecha solo con las piezas y pivotes de `_layers.svg`: Pipo saluda y Plop le responde; cabeza, mirada, orejas, antenas y pajarita en movimiento. El MP4 dura 12 s (el bucle de 6 s dos veces, 24 fps); el GIF repite el bucle sin fin. |
| `originales/` | Las dos imágenes de partida. |
| `herramientas/` | El proceso completo en Python (reproducible: vuelve a generar exactamente los mismos archivos). |

## Las 43 piezas de cada personaje

Lados: `_D` es la **derecha del personaje** (la izquierda de la imagen) y `_I` es su izquierda.

- **Cabeza:** `cabeza`, `antena_D/_I` (Plop) u `oreja_D/_I` (Pipo).
- **Rostro:** `ojo_D/_I` (esclerótica y contorno), `pupila_D/_I` (con brillo y una máscara de recorte del ojo, para moverla sin que se salga), `parpado_superior_D/_I`, `parpado_inferior_D/_I`, `boca`, `menton`.
- **Tronco:** `torso`.
- **Brazos (×2):** `brazo_superior`, `antebrazo`, `mano` (palma), `pulgar`, `dedo_1` (junto al pulgar), `dedo_2`, `dedo_3`.
- **Piernas (×2):** `muslo`, `pierna`, `pie`, `dedo_pie_1` (el grande), `dedo_pie_2`, `dedo_pie_3`.
- **Accesorios:** Plop lleva `pajarita_lazo_D`, `pajarita_lazo_I` y `pajarita_nudo`. Pipo lleva `chaleco`, `boton_1` y `boton_2`.

Cada pieza tiene esta estructura: `__relleno` (color base), `__sombras` (2 o 3 niveles anidados), `__luces` (1 o 2 niveles), `__textura_raster` (opcional) y `__lineas` (contorno). Todo menos la textura son trazados Bézier rellenos y editables.

Jerarquía: `torso` → `cabeza` → rasgos; `torso` → `brazo_superior` → `antebrazo` → `mano` → `pulgar` y dedos; `torso` → `muslo` → `pierna` → `pie` → dedos del pie; `torso` → accesorios.

## Cómo se hizo

1. **Silueta y línea.** Se separan el fondo, el contorno marrón oscuro y el negro puro de las pupilas.
2. **Piezas.** Una segmentación por cuencas (*watershed*) en dos pasadas usa las líneas del dibujo como fronteras. Donde el dibujo no tiene línea (codo, muñeca, rodilla, tobillo, raíz de dedos y pulgar) se usan cortes perpendiculares al hueso. Los rasgos de la cara usan zonas fijas y trazos completos.
3. **Vector.** Cada pieza se traza con **potrace**, que da curvas Bézier optimizadas, sin un nodo por píxel. El tono se reparte en capas anidadas de sombra y de luz, con colores tomados de la paleta real de cada material. El contorno es una sola forma rellena por pieza.
4. **Textura.** El grano pictórico del original va en una capa PNG aparte por pieza, en blanco y negro semitransparente, a resolución completa. Se puede ocultar y el vector sigue completo.
5. **Articulaciones.** La pieza de encima solapa el interior de la de abajo con sus propios píxeles originales. La de abajo recibe una tapa redonda oculta bajo la junta: en codo, muñeca, rodilla y tobillo es una media luna que abarca todo el ancho del miembro, y el pivote de la pieza va en su centro, así el borde sigue tangente al doblar. Así giran sin abrir huecos.
6. **Costuras.** Donde dos piezas se tocan sin línea en el dibujo (la axila de Plop) se fija la frontera a lo largo del pliegue y cada pieza recibe su propio trazo, para que el contorno siga continuo al separarlas.

## Revisión 2 · correcciones

**Plop**
- **Axila.** Los picos entre el antebrazo y la axila venían de la piel del pecho que se colaba en el brazo. Ahora una costura sigue el pliegue de la axila, como en Pipo: el torso y el brazo quedan separados limpiamente y cada uno lleva su propio contorno.
- **Hombro.** El pivote del hombro se movió a la esquina del hombro, y la tapa oculta se recorta por arriba para que no asome junto al cuello. Al subir o bajar el brazo, el hombro se ve completo.
- **Ojo.** La banda de párpado verde que se quedaba encima del ojo ya no pertenece al ojo: el párpado tapa la esclerótica y la pupila queda por debajo.

**Pipo**
- **Cejas y párpados.** El contorno de la ceja y del párpado es ahora continuo, sin el pico que formaba con el borde de la cabeza ni la línea suelta debajo.
- **Chaleco y cuello.** El chaleco ya no tiene una franja reconstruida bajo la barbilla, solo sus dos esquinas redondeadas. El cuello azul (parte del torso) es más alto, así que al inclinar la cabeza se ve cuello y no chaleco, y el chaleco conserva su borde.

**Ambos**
- **Ojos.** El anillo oscuro del iris va con la pupila: al moverla, el anillo se desplaza con ella y no se queda pintado en el ojo.
- **Líneas.** El contorno es algo más fino y más fiel al trazo original.
- **Articulaciones.** Codos, muñecas, rodillas y tobillos tienen extremos en media luna con el pivote centrado, así que al doblarlos no se abren ranuras.
- **Segunda pose.** Hay una segunda pose de prueba: `vistas/*_prueba_pose_2`.

Comparación antes/ahora en la pose de prueba: `vistas/Pipo_antes_ahora.png` y `vistas/Plop_antes_ahora.png`.

## Control de calidad

Comparación del render de cada SVG con la imagen original, a resolución completa:

| | Pipo_vector | Pipo_layers | Plop_vector | Plop_layers |
|---|---|---|---|---|
| Error medio por píxel (0–255) | 3.94 | 3.96 | 3.91 | 4.14 |
| PSNR (dB) | 28.12 | 27.95 | 27.88 | 27.08 |
| SSIM (1 = idéntico) | 0.9401 | 0.9397 | 0.9428 | 0.9345 |
| Coincidencia de silueta (IoU) | 0.9942 | 0.9947 | 0.9929 | 0.9936 |
| Trazados Bézier | 24 | 299 | 20 | 297 |
| Nodos Bézier | 11911 | 16469 | 13646 | 18379 |
| Imágenes raster (solo textura) | 5 | 39 | 4 | 39 |
| Tamaño (KB) | 997 | 1216 | 1198 | 1442 |

- **Silueta.** Coincide entre un 99,3 % y un 99,5 % (IoU), medido sobre la imagen completa. La diferencia está casi toda en el borde rugoso del trazo de cera, que el vector deja liso.
- **Dedos independientes.** Cada personaje tiene 2 pulgares, 6 dedos de mano y 6 dedos de pie, cada uno en su capa, con su archivo y su pivote.
- **Articulaciones.** Se probaron las 22 de cada personaje girándolas ±30° (±20° los dedos) sobre su pivote real. El peor hueco fue del 0.41 % del disco de la junta en Pipo y del 0.68 % en Plop: unos pocos píxeles en la raíz del dedo exterior y del pulgar, invisibles a tamaño normal. El detalle por junta está en `rig/*_rig.json`.
- **Poses.** Además se revisaron a ojo los hombros (brazo subido 40° y bajado 30°), los codos (doblados ±20° y 35°), el cuello con la cabeza inclinada ±8° y las pupilas movidas en tres direcciones.
- **SVG de verdad.** Las formas, sombras, luces y contornos son elementos `<path>` con curvas `C` (Bézier). El único raster es la textura opcional.

## Zonas reconstruidas con IA (no existen en el dibujo original)

Todas quedan **ocultas en la pose original**, bajo la pieza de encima. Solo se ven al mover las piezas. En `*_layers.svg` cada pieza trae su zona en la subcapa `__zona_reconstruida_IA` (oculta). En el despiece aparecen rayadas en magenta. Se rellenaron con el color de la propia pieza y, donde hacía falta, con un contorno que continúa el original.

### Pipo
| Pieza | % de la pieza | Qué se reconstruyó |
|---|---|---|
| `oreja_D` | 40.0 % | base de la oreja prolongada bajo la cabeza |
| `oreja_I` | 35.8 % | base de la oreja prolongada bajo la cabeza |
| `brazo_superior_D` | 39.5 % | hombro prolongado bajo el torso y tapa redonda del codo bajo el antebrazo |
| `antebrazo_D` | 21.2 % | tapa redonda de la muñeca bajo la mano |
| `mano_D` | 26.9 % | tapas redondas bajo el pulgar y bajo la raíz de cada dedo |
| `brazo_superior_I` | 37.8 % | hombro prolongado bajo el torso y tapa redonda del codo bajo el antebrazo |
| `antebrazo_I` | 22.7 % | tapa redonda de la muñeca bajo la mano |
| `mano_I` | 25.4 % | tapas redondas bajo el pulgar y bajo la raíz de cada dedo |
| `muslo_D` | 62.9 % | cadera prolongada bajo el torso y tapa redonda de la rodilla |
| `pierna_D` | 41.5 % | tapa redonda del tobillo bajo el pie |
| `pie_D` | 23.0 % | tapas redondas bajo la raíz de cada dedo del pie |
| `muslo_I` | 62.5 % | cadera prolongada bajo el torso y tapa redonda de la rodilla |
| `pierna_I` | 41.4 % | tapa redonda del tobillo bajo el pie |
| `pie_I` | 23.7 % | tapas redondas bajo la raíz de cada dedo del pie |
| `torso` | 69.6 % | pecho completo bajo el chaleco y cuello bajo la cabeza |
| `chaleco` | 5.8 % | chaleco bajo los botones y esquinas superiores redondeadas bajo la barbilla |
| `cabeza` | 18.6 % | piel bajo ojos, párpados, boca y mentón |
| `ojo_D` | 62.5 % | esclerótica completa bajo el párpado y detrás de la pupila |
| `ojo_I` | 63.4 % | esclerótica completa bajo el párpado y detrás de la pupila |

### Plop
| Pieza | % de la pieza | Qué se reconstruyó |
|---|---|---|
| `antena_D` | 18.8 % | base del tallo prolongada bajo la cabeza |
| `antena_I` | 16.2 % | base del tallo prolongada bajo la cabeza |
| `brazo_superior_D` | 28.5 % | hombro prolongado bajo el torso y tapa redonda del codo bajo el antebrazo |
| `antebrazo_D` | 24.3 % | tapa redonda de la muñeca bajo la mano |
| `mano_D` | 21.6 % | tapas redondas bajo el pulgar y bajo la raíz de cada dedo |
| `brazo_superior_I` | 32.9 % | hombro prolongado bajo el torso y tapa redonda del codo bajo el antebrazo |
| `antebrazo_I` | 22.2 % | tapa redonda de la muñeca bajo la mano |
| `mano_I` | 19.3 % | tapas redondas bajo el pulgar y bajo la raíz de cada dedo |
| `muslo_D` | 71.3 % | cadera prolongada bajo el torso y tapa redonda de la rodilla |
| `pierna_D` | 47.1 % | tapa redonda del tobillo bajo el pie |
| `pie_D` | 22.3 % | tapas redondas bajo la raíz de cada dedo del pie |
| `muslo_I` | 73.4 % | cadera prolongada bajo el torso y tapa redonda de la rodilla |
| `pierna_I` | 45.2 % | tapa redonda del tobillo bajo el pie |
| `pie_I` | 23.0 % | tapas redondas bajo la raíz de cada dedo del pie |
| `torso` | 24.2 % | cuello y pecho bajo la cabeza y la pajarita |
| `cabeza` | 23.7 % | piel bajo ojos, párpados, boca y mentón; borde inferior de la cabeza bajo la pajarita (curva interpolada desde el contorno visible) |
| `ojo_D` | 70.5 % | esclerótica completa bajo el párpado y detrás de la pupila |
| `pupila_D` | 15.5 % | resto del óvalo de la pupila y de su anillo oculto bajo el párpado |
| `ojo_I` | 70.4 % | esclerótica completa bajo el párpado y detrás de la pupila |
| `pupila_I` | 32.4 % | resto del óvalo de la pupila y de su anillo oculto bajo el párpado |
| `pajarita_lazo_D` | 22.9 % | lazo continuado bajo el nudo |
| `pajarita_lazo_I` | 23.7 % | lazo continuado bajo el nudo |

No se ha inventado ninguna parte anatómica nueva: solo se prolongan bajo la pieza vecina las que ya existen. Los solapes de articulación que usan píxeles originales no cuentan como reconstrucción.

## Limitaciones

- **Textura.** El grano del pincel no se puede vectorizar con fidelidad sin miles de nodos, así que va en raster (permitido en el encargo). Sin esa capa, el personaje se ve como una ilustración vectorial de tintas planas con sombras escalonadas.
- **Contornos.** Los bordes son lisos. El borde granulado de la cera del original se pierde en parte.
- **Sombras.** Son escalonadas (de 2 a 5 niveles) en vez de degradados continuos. Por eso el SSIM se queda entre 0,93 y 0,94, y no en 1.
- **Programas.** Inkscape lee las capas tal cual. Illustrator, Affinity y Figma las abren como grupos con el mismo nombre, y el pivote queda en el atributo `data-pivote` y en el JSON. Para Spine, Moho, Toon Boom, DragonBones o After Effects (Duik), usa los PNG o SVG de `partes/` con los pivotes de `rig/*_rig.json`.
- **Herramientas.** No había Illustrator ni Inkscape en la nube. Todo se hizo con Python, OpenCV, potrace y librsvg, y el resultado es SVG estándar.

## Regenerar

```bash
pip install -r herramientas/requisitos.txt   # y: apt install potrace librsvg2-bin
mkdir trabajo && cd trabajo
python3 ../herramientas/segment.py pipo && python3 ../herramientas/build.py pipo && python3 ../herramientas/finalize.py pipo
python3 ../herramientas/segment.py plop && python3 ../herramientas/build.py plop && python3 ../herramientas/finalize.py plop
python3 ../herramientas/anim.py out/animacion   # animación (opcional: fps segundos ancho)
# resultado en trabajo/out/
```

Las semillas, cortes, pivotes y zonas de cada pieza están en `herramientas/specs.py`.
