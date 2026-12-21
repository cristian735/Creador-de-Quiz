# QuizLab

## Estudio Shorts

Abre [Estudio Shorts](http://127.0.0.1:5000/studio) tras iniciar o reiniciar el servidor. Configura el reto y pulsa **Generar vista previa**. El total se redondea al tiempo viable más próximo por pregunta. Revisa el MP4 y los créditos, selecciona el público y confirma la revisión para descargar. El público y el texto de publicación se trasladan manualmente a la plataforma. No se publica automáticamente.

El estudio ofrece cálculo, orden planetario según [NASA](https://science.nasa.gov/solar-system/planets/), banderas del catálogo local y mezcla en español o inglés. Usa plantillas y operaciones locales. No necesita claves ni IA generativa. La voz opcional requiere Internet. Los niveles son orientativos. Los bancos son finitos y los temas pueden agotarse. El historial de exportaciones se guarda en `data/studio/history.sqlite`. Los borradores de más de 24 horas se limpian al generar otro. La aprobación controla el botón de descarga, aunque la previsualización ya contiene el MP4 completo.

Consulta [referencias y límites del análisis](REFERENCIAS.md). El control técnico no sustituye la verificación humana de derechos, respuestas, originalidad, audio y superposiciones en cada plataforma. Las modalidades anteriores siguen disponibles por separado y conservan sus propios controles.

## Modalidades anteriores

Aplicación local que genera vídeos verticales tipo YouTube Shorts para 3º de ESO. El resultado es un MP4 de 1080 × 1920, H.264 y 30 fps, con gancho inicial de 3,5 segundos, voz neural en español, fondo radial azul y tipografía con contorno, cinco segundos para pensar con un tic cada segundo y barra continua, y 3,5 segundos para revelar cada respuesta con una campanilla. Al revelar la pregunta 2, la escena dura 3,5 segundos más y la voz pide like y suscripción. El preset de cinco preguntas dura aproximadamente 49,5 segundos contando el gancho.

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


4. El contenido se genera en local. La narración de los modos anteriores requiere Internet.

5. Arranca el servidor:

   ```powershell
   python app.py
   ```

6. Abre [http://127.0.0.1:5000](http://127.0.0.1:5000), selecciona cantidad, tema y voz, y pulsa **Crear Vídeo Quiz (3º ESO)**. Al terminar podrás reproducir el resultado o descargar el MP4.

### Abrir QuizLab con un clic o al iniciar Windows

- Para iniciarlo manualmente, haz doble clic en `iniciar_quiz.bat`. El script inicia el servidor si todavía no está activo y abre Google Chrome en QuizLab.
- Para que se abra al iniciar sesión, pulsa `Win + R`, escribe `shell:startup` y pulsa Enter. En la carpeta que aparece, crea un acceso directo a `iniciar_quiz.bat`. La próxima vez que inicies sesión, Windows abrirá QuizLab automáticamente.
- Para que se abra automáticamente al abrir la carpeta en VS Code, acepta **Allow Automatic Tasks** si VS Code lo pregunta y marca la carpeta como confiable. La tarea `QuizLab: iniciar y abrir` ya está configurada en `.vscode/tasks.json`.
- La dirección es local: solo funciona en este ordenador mientras esté encendido. No se publica en Google ni queda accesible desde otros dispositivos.

## Notas

- `imageio-ffmpeg` proporciona el ejecutable FFmpeg utilizado para renderizar; no hace falta instalarlo por separado.
- Los vídeos se guardan en `static/videos/` y se sirven desde la propia aplicación.
- El estilo Órbita admite una imagen propia en `static/quiz_background.png`, integrada en el fondo vertical.
