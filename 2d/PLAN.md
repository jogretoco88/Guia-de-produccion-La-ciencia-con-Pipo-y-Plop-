# La ciencia con Pipo y Plop · Migración a serie animada 2D

Decisión tomada en diciembre de 2026. Este documento manda sobre los planes anteriores (`3d/README.md` queda como referencia).

## Qué cambia y por qué

El canal pasa de **videos cortos de ciencia** a una **serie de televisión animada educativa en 2D**, hecha en Blender (Grease Pencil) en la PC del estudio, con Claude Code automatizando con Python todo lo que se pueda.

Por qué, con los datos corregidos:

- La etiqueta de YouTube de **contenido alterado o sintético es para contenido que parece real**. El contenido claramente animado está exento. No es la razón principal del cambio.
- El riesgo real es la política de monetización de **contenido no auténtico**: contenido producido en masa, con plantillas y poca variación entre videos. Se aplica a todo el canal.
- Los padres desconfían del contenido vacío hecho en masa. Una serie con historia, variedad entre episodios y autoría visible responde a las dos cosas.
- El 2D en Blender permite **escenarios abiertos, ángulos de cámara libres** (los dibujos viven en una escena 3D), personajes más expresivos y render casi instantáneo.

## Reglas que no cambian

- **Nada de video ni imágenes generados por IA.** Todo se dibuja, se construye o se anima en Blender.
- **Contenido para 5 años o más:** nada peligroso que se pueda imitar, sin sangre ni heridas, lo de dentro del cuerpo siempre como juguete o maqueta.
- **Sin texto en pantalla:** un solo video sirve para los 5 idiomas (ES, EN, FR, PT, HI). Todo lo dice la voz.
- **Ciencia verificada:** cada episodio conserva su ficha científica, lo que simplifica y su nivel de certeza (`src/episodios/epNN.js`).
- **Efectos de sonido realistas:** fuentes físicas reales, nada de sonidos de caricatura. Ver `3d/audio/biblioteca.py`.

## Lo que se conserva del trabajo anterior

| Recurso | Dónde está |
|---|---|
| Los 52 temas con guion, ficha científica, objetos y reto | `src/episodios/epNN.js` |
| Voces de ElevenLabs: Pipo `PykNIA7IVxUBZpRkQ3cS`, Plop `M46kPfoaSFdeaL0sLmqQ` | `3d/config.json` → `idioma.voces` |
| Pipoplés: el idioma inventado de Pipo y Plop, con 20 reacciones | `3d/config.json` → `idioma` |
| Narrador: la voz clonada del canal, en 5 idiomas | ElevenLabs |
| Biblioteca de 208 efectos realistas; los 69 de la temporada 1 ya generados | `3d/audio/biblioteca.json`, `3d/audio/temporada1.json` |
| Scripts de acabado de voz y efectos | `3d/audio/masterizar.py`, `3d/audio/acabado_efectos.py` |
| Biblioteca de movimientos y zonas | `3d/config.json`, `3d/exportar.mjs` |

Los audios no están en git: el dueño del proyecto los tiene en zips y en los flujos de ElevenLabs («Pipo y Plop · Reacciones en pipoplés», «Efectos Temporada 1»).

Se reemplaza el estilo de plastilina 3D.

## Formato de la serie

- **Episodios de 11 minutos.** Cada uno combina una aventura (trama A) con un misterio científico que la resuelve.
- **El laboratorio es la base.** Cada episodio sale a un mundo distinto: feria, bosque, playa, volcán, espacio, cuerpo humano (siempre como maqueta), cocina.
- **Pipo y Plop hablan pipoplés entre ellos** y el **narrador explica la ciencia** en cada idioma.
- **Temporada 1: 13 episodios** con los temas 1 a 13 de `src/episodios/`.
- **Cada episodio debe ser distinto en estructura y lugar**, para no caer en contenido de plantilla.

## Enfoque técnico

- **PC:** Intel i7-14700F, NVIDIA RTX 5060 Ti 8 GB, 32 GB de RAM, Windows.
- **Blender:** versión estable reciente (4.3 o posterior), con **Grease Pencil v3**. Su API de Python cambió entre versiones, así que hay que revisar las notas de la versión instalada antes de escribir scripts.
- **Personajes como títeres recortados (cutout) con esqueleto,** generados con Python a partir de sus formas geométricas (`WHO.P.p` y `WHO.L.p` en `src/comun.js`):
  - **Pipo:** cabeza de frijol, cuerpo de pera, azul verdoso, chaleco mostaza.
  - **Plop:** verde lima, torso segmentado, pajarita naranja.
  - **Ambos:** brazos de manopla y piernas de pilar.
  - Mismo personaje en todos los episodios; se anima moviendo huesos.
- **2D dentro de 3D:** los personajes y los fondos en capas se colocan en una escena 3D con cámara real (paralaje, travellings, ángulos).
- **Automatización:** Claude Code ejecuta Blender en segundo plano (`blender --background --python script.py`). Un servidor MCP para Blender es opcional, para trabajar en vivo.
- **Sincronía de labios:** Rhubarb Lip Sync a partir del audio en pipoplés.
- **Salida:** 1920×1080, 24 fps.

## Estructura de carpetas

```
2d/
  PLAN.md          este documento
  personajes/      scripts que construyen los títeres
  fondos/          fondos y mundos
  escenas/         planos de prueba y episodios
  render/          salidas (no van a git)
```

## Fases

### Fase 0 · Preparar la PC
1. Ejecutar `3d/herramientas/revisar_pc.ps1` y revisar el informe: RAM a su velocidad (XMP), driver NVIDIA Studio reciente, espacio libre.
2. Instalar Blender (estable), Python 3, FFmpeg y Rhubarb Lip Sync. Comprobar que Blender reconoce la RTX 5060 Ti.

### Fase 1 · Prueba de estilo (la primera tarea)
1. Construir con Python a **Pipo** como títere 2D recortado con esqueleto, con sus colores y proporciones. Después, a Plop.
2. Un fondo exterior sencillo en capas (por ejemplo, un parque o una playa).
3. Un plano de 5 a 10 segundos: Pipo camina o reacciona, con un movimiento de cámara que muestre la profundidad.
4. Render a 1080p y 24 fps. Medir el tiempo por fotograma.
5. Mostrar el resultado al dueño del proyecto para aprobar el estilo antes de seguir.

### Fase 2 · Biblia de la serie
Premisa, personajes, mundos, tono, estructura de un episodio de 11 minutos y los 13 episodios de la temporada 1 convertidos en aventuras.

### Fase 3 · Episodio piloto
Ep. 1 (palomitas) completo. Medir horas de animación por minuto de serie.

## Confianza de los padres

- Detrás de cámaras en Shorts: timelapses de animación en Blender.
- Créditos reales en cada episodio, con un asesor científico con nombre.
- Guía para padres y docentes en PDF por episodio, generada desde `src/episodios/`.
- Una línea honesta en la descripción sobre las herramientas usadas.
