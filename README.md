# QuizLab

## QuizLab 2.0

Abre [Producción y Laboratorio](http://127.0.0.1:5000/lab). El generador rápido de la portada sigue disponible como control. El panel registra las nuevas exportaciones del control y los trabajos 2.0 en `data/lab/`. Los borradores del Estudio Shorts tienen su propio historial.

| Ritmo | Preguntas | Objetivo |
|---|---:|---:|
| Express | 4 | 20–25 s |
| Dinámico | 5 | 28–35 s |
| Estándar | 6 | 40–50 s |
| Extendido | 9 | 60–90 s |

El primer enunciado se lee en pantalla. El resto puede usar Edge TTS. Si la voz supera el margen, se detiene el trabajo con un aviso. El selector de tema se aplica a Progresivo y Verdadero o falso. Los demás formatos usan bancos específicos. El modelo opcional de Ollama debe estar instalado y servido en localhost, puerto 11434. Solo elige la segunda pregunta entre candidatas existentes.

Prueba el borrador a 360p, selecciona el resultado en la biblioteca y pulsa Generar en 1080p. Revisa las soluciones y las referencias antes de aprobar. Los enlaces de los bancos son generales y los acertijos y pistas son de elaboración local. Los vídeos no se publican automáticamente.

Para una semana variada utiliza Reto sorpresa sin marcar bancos individuales. Si restringes las categorías, elige suficientes conceptos para 21 vídeos. El modo Dinámico requiere 105 conceptos. La cola procesa un vídeo a la vez. Al reabrir el laboratorio tras una interrupción vuelve a comenzar el vídeo incompleto. Puedes cancelar o reanudar por vídeo o por lote. El ZIP requiere aprobar todos los vídeos. Los MP4 y ZIP se conservan en disco. En un servidor remoto utiliza almacenamiento persistente y un único proceso de aplicación. Usa la herramienta en un entorno privado, sin exponerla a terceros.

### Medición

El laboratorio acepta datos acumulados durante las primeras 24 o 48 horas desde la publicación. Introduce los porcentajes en escala 0–100 y el tiempo medio en segundos. r5, r10, r20 y r30 corresponden a retención en esos segundos. Deja vacíos los puntos no disponibles. El CSV usa UTF-8 y la cabecera que muestra el formulario. Cada fila reemplaza la medición del mismo vídeo y ventana.

Para probar la caída observada entre los segundos 5 y 19, crea una variante de reloj manteniendo las preguntas y la voz. Compara r5, r10 y r20 a las 24 horas y repite a las 48. Contrasta también el porcentaje medio visto con el objetivo del 70 %. No se han cargado observaciones históricas sin identificador y ventana. El laboratorio muestra medias sin ponderar y tamaños de muestra.

El arranque inmediato se inspira en la [entrevista de YouTube sobre Shorts](https://blog.youtube/creator-and-artist-stories/youtube-shorts-deep-dive/). El ajuste por complejidad sigue el principio de [temporización de Kahoot](https://kahoot.com/files/2021/06/StarterGuide_0621.pdf). Revisa las [políticas de originalidad de YouTube](https://support.google.com/youtube/answer/1311392?hl=es) antes de utilizar lotes. Variar la paleta por sí solo no garantiza contenido original.

## Temáticas en español

En **Jugar quiz** o **Crear vídeo**, selecciona **Clásico** o **Verdadero o falso** y abre **Temática**. También puedes usar los bancos en **Vídeo largo** y **Estudio Shorts**. Los modos de imágenes conservan su propio catálogo. **Reto sorpresa** combina los 57 bancos con temas distintos en cada partida corta mientras haya suficientes temas sin agotar.

Los 42 temas de `data/temas.txt` contienen 25 asociaciones cada uno. Los 15 de `retos.py` generan otras 2.688 mediante fórmulas. Cada asociación admite preguntas en ambos sentidos. Los vídeos largos usan 50 conceptos distintos cuando hay suficientes y dos rondas de 25 en sentidos opuestos en los bancos pequeños. El nivel prioriza distintos tramos del banco y en difícil se eligen distractores cercanos. En el estudio el historial de exportaciones descarta ambas direcciones de un concepto usado. Los enlaces son referencias generales, sin verificación automática de cada afirmación.

## Estudio Shorts

Abre [Estudio Shorts](http://127.0.0.1:5000/studio) para personalizar un vídeo vertical de 1 a 10 preguntas. Puedes elegir cuántos segundos hay para responder y leer la explicación, el número de opciones, el estilo, los colores, la tipografía, las transiciones, la música, los efectos y la voz. Pulsa **Generar vista previa** para comprobar el MP4, las respuestas y los créditos. Selecciona el público y confirma la revisión para descargar. El título, la descripción y el público se trasladan manualmente a la plataforma. No se publica automáticamente.

El primer fotograma muestra la pregunta y las opciones completas, con el reloj en marcha. La primera locución, si se activa, es la respuesta. El cálculo del total redondea al tiempo viable más próximo por pregunta e incluye un gancho de 3 segundos antes de la última pregunta y un cierre de 2 segundos. Con una sola pregunta se omite el gancho. El ajuste inicial de tres preguntas dura 32 segundos.

El estudio ofrece cálculo, orden planetario según [NASA](https://science.nasa.gov/solar-system/planets/), banderas del catálogo local y mezcla en español o inglés. Usa plantillas y operaciones locales. No necesita claves ni IA generativa. La voz opcional requiere Internet. Los niveles son orientativos. Los bancos son finitos y los temas pueden agotarse. El historial de exportaciones se guarda en `data/studio/history.sqlite`. Los borradores de más de 24 horas se limpian al generar otro. La aprobación controla el botón de descarga, aunque la previsualización ya contiene el MP4 completo.

Consulta [referencias y límites del análisis](REFERENCIAS.md). El control técnico no sustituye la verificación humana de derechos, respuestas, originalidad, audio y superposiciones en cada plataforma. Las modalidades anteriores siguen disponibles por separado y conservan sus propios controles.

## Crear vídeo

El generador rápido prepara un MP4 vertical de 1080 × 1920, H.264 y 30 fps. Arranca directamente con la primera pregunta, sin presentación ni locución. El reloj da 5 segundos para pensar, cambia de color en los 2 últimos y marca un tic cada segundo. La estrella avanza por las preguntas. Una campanilla y un breve zoom acompañan la solución, visible al menos 3,5 segundos. El gancho de 3 segundos precede a la última pregunta.

Elvira o Álvaro empiezan a hablar al revelar la primera respuesta. Después leen los enunciados con las opciones en pantalla. Si una pregunta necesita más de 5 segundos de lectura, el reloj comienza al terminar la voz. La segunda respuesta incluye una invitación breve a suscribirse. **Sin voz** conserva el reloj y la campanilla y permite generar el audio sin conexión.

## Diseño del vídeo

Se han estudiado patrones, sin copiar sus diseños: [Kahoot!](https://kahoot.com/schools/) combina preguntas visuales y opciones diferenciadas; [JetPunk](https://www.jetpunk.com/quizzes/how-many-countries-can-you-name) utiliza retos temáticos y progreso; [Blooket](https://www.blooket.com/) destaca el feedback; y [TriviaMaker](https://triviamaker.com/) emplea retos cronometrados. El vídeo adapta esas ideas mediante una pregunta por escena, cuatro opciones identificables, progreso, cuenta atrás y revelación de la correcta.

Cuando la pregunta describe una entidad visible, como una ciudad, país, río, estrecho, planeta, animal o monumento, la aplicación consulta Wikipedia y Wikimedia Commons. También tiene asociaciones directas para preguntas conocidas y evita imágenes en temas abstractos como gramática o reglas científicas sin representación clara. Solo se descarga una fotografía si está identificada como dominio público o CC0 y procede de los servidores oficiales de Wikimedia. El vídeo no imprime esa fuente sobre la imagen; el juego interactivo sí muestra el crédito. Consulta la [información de reutilización de Wikimedia Commons](https://commons.wikimedia.org/wiki/Commons:Reusing_content_outside_Wikimedia). Si falta conexión, no existe una correspondencia fiable o la licencia no es compatible, el vídeo utiliza el fondo temático sin una fotografía potencialmente engañosa.



En **Crear vídeo** se puede elegir entre los mismos ocho tipos que en el juego, incluidos verdadero o falso y los formatos visuales. Los catálogos de fotografías, lugares y animales son fijos y no varían con la dificultad. Banderas sí cambia: el nivel fácil muestra banderas conocidas como pregunta, el medio mezcla preguntas y respuestas, y el difícil usa banderas parecidas como opciones. Los formatos visuales cargan 20 fotos y 85 banderas de dominio público o CC0 desde `static/quiz/`. Las fuentes, autores y licencias están en `data/visuals.json`. Preguntas con imágenes usa un banco local por asignatura vinculado a las fotos. En los modos de identificación solo se usa la pista si el archivo no se puede cargar.

## Estructura

```text
Creador de quiz/
├── app.py
├── requirements.txt
├── data/
│   ├── questions.json
│   └── question_history.json  # Se crea al generar videos
├── templates/
│   └── index.html
└── static/
   ├── quiz_background.png  # Fondo personalizado de las escenas
   └── videos/              # Se crea automáticamente; aquí quedan los MP4
```

## Instalación y uso en Windows

1. Instala Python 3.10 o posterior y abre PowerShell en la carpeta del proyecto.
2. Crea y activa un entorno virtual:

   ```powershell
   py -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

3. Instala las dependencias:

   ```powershell
   pip install -r requirements.txt
   ```


4. El contenido se genera en local. La narración en línea requiere Internet.

5. Arranca el servidor:

   ```powershell
   python app.py
   ```

6. Abre [http://127.0.0.1:5000](http://127.0.0.1:5000), selecciona cantidad, tema y voz, y pulsa **Crear vídeo quiz**. Al terminar podrás reproducir el resultado o descargar el MP4.

### Abrir QuizLab con un clic o al iniciar Windows

- Para iniciarlo manualmente, haz doble clic en `iniciar_quiz.bat`. El script inicia el servidor si todavía no está activo y abre Google Chrome en QuizLab.
- Para que se abra al iniciar sesión, pulsa `Win + R`, escribe `shell:startup` y pulsa Enter. En la carpeta que aparece, crea un acceso directo a `iniciar_quiz.bat`. La próxima vez que inicies sesión, Windows abrirá QuizLab automáticamente.
- Para que se abra automáticamente al abrir la carpeta en VS Code, acepta **Allow Automatic Tasks** si VS Code lo pregunta y marca la carpeta como confiable. La tarea `QuizLab: iniciar y abrir` ya está configurada en `.vscode/tasks.json`.
- La dirección es local: solo funciona en este ordenador mientras esté encendido. No se publica en Google ni queda accesible desde otros dispositivos.

## Notas

- `imageio-ffmpeg` proporciona el ejecutable FFmpeg utilizado para renderizar; no hace falta instalarlo por separado.
- El generador rápido y el horizontal usan carpetas temporales dentro de `data/` en la unidad del proyecto y guardan el resultado en `static/videos/`. El estudio usa `data/studio/`. Si Windows mantiene abierto un borrador caducado, el estudio aplaza su limpieza y continúa con el nuevo vídeo.
- El estilo Órbita admite una imagen propia en `static/quiz_background.png`, integrada en el fondo vertical.
