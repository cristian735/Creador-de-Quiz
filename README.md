# QuizLab

Aplicación local que genera vídeos verticales tipo YouTube Shorts para 3º de ESO. El resultado es un MP4 de 1080 × 1920, H.264 y 30 fps, con gancho inicial de 3,5 segundos, voz neural en español, fondo violeta neón, cinco segundos para pensar con un tic cada segundo y barra continua, y 3,5 segundos para revelar cada respuesta con una campanilla. El preset de cinco preguntas dura aproximadamente 46 segundos contando el gancho.

## Diseño del vídeo

Se han estudiado patrones, sin copiar sus diseños: [Kahoot!](https://kahoot.com/schools/) combina preguntas visuales y opciones diferenciadas; [JetPunk](https://www.jetpunk.com/quizzes/how-many-countries-can-you-name) utiliza retos temáticos y progreso; [Blooket](https://www.blooket.com/) destaca el feedback; y [TriviaMaker](https://triviamaker.com/) emplea retos cronometrados. El vídeo adapta esas ideas mediante una pregunta por escena, cuatro opciones identificables, progreso, cuenta atrás y revelación de la correcta.

Cuando la pregunta describe una entidad visible, como una ciudad, país, río, estrecho, planeta, animal o monumento, la aplicación consulta Wikipedia y Wikimedia Commons. También tiene asociaciones directas para preguntas conocidas y evita imágenes en temas abstractos como gramática o reglas científicas sin representación clara. Solo se descarga una fotografía si está identificada como dominio público o CC0 y procede de los servidores oficiales de Wikimedia. Consulta la [información de reutilización de Wikimedia Commons](https://commons.wikimedia.org/wiki/Commons:Reusing_content_outside_Wikimedia). Si falta conexión, no existe una correspondencia fiable o la licencia no es compatible, el vídeo utiliza el fondo temático sin una fotografía potencialmente engañosa.

El generador incluye tres niveles: **Fácil para 3º ESO**, **Medio para 4º ESO** y **Difícil para 1º Bachillerato**. La clasificación del banco offline usa subtemas y conceptos de esos niveles; con OpenAI, el nivel se indica directamente al modelo. Esta graduación toma como referencia el [Real Decreto 217/2022 de ESO](https://www.boe.es/buscar/act.php?id=BOE-A-2022-4975) y el currículo oficial de Bachillerato; debe revisarse si se añade contenido nuevo. El resultado es un vídeo, no un juego interactivo: las respuestas del espectador y su puntuación no pueden registrarse en el MP4.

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

4. Opcionalmente, configura una clave de OpenAI para generar preguntas nuevas. Sin esta variable se utiliza el banco offline incluido:

   ```powershell
   $env:API_KEY = "tu-clave-de-OpenAI"
   ```

   El modelo se puede cambiar mediante `OPENAI_MODEL`; por defecto se usa `gpt-4o-mini`. La clave solo se lee en el backend.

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
- `edge-tts` necesita conexión a internet para sintetizar la voz. La generación de preguntas sí funciona sin clave ni conexión a OpenAI.
- Si OpenAI no está disponible o devuelve una respuesta inválida, la aplicación recurre automáticamente al banco local.
- Las preguntas usadas se guardan en `data/question_history.json`; las siguientes generaciones evitan repetirlas. Sin API, el banco local tiene 20 preguntas por asignatura y vuelve a rotar al agotarse; cada materia dispone de 30 subtemas para orientar la variedad cuando se usa OpenAI.
- Los vídeos se guardan en `static/videos/` y se sirven desde la propia aplicación.
- El render usa `static/quiz_background.png` como fondo en todas las escenas y lo ajusta a 9:16 sin deformarlo. Si ese archivo no existe, usa el fondo generado integrado.