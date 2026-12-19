# QuizLab

Aplicación local que genera vídeos verticales tipo YouTube Shorts para 3º de ESO. El resultado es un MP4 de 1080 × 1920, H.264 y 30 fps, con voz neural en español a velocidad natural, fondo violeta neón con interrogaciones en relieve, halos, circuitos luminosos y una zona central despejada para el contenido, cinco segundos para pensar con un tic cada segundo y una barra continua, y 3,5 segundos para revelar cada respuesta con una campanilla. El preset de cinco preguntas limita la duración total a 42,5 segundos; los presets de tres y diez mantienen su duración habitual.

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
- La dirección es local: solo funciona en este ordenador mientras esté encendido. No se publica en Google ni queda accesible desde otros dispositivos.

## Notas

- `imageio-ffmpeg` proporciona el ejecutable FFmpeg utilizado para renderizar; no hace falta instalarlo por separado.
- `edge-tts` necesita conexión a internet para sintetizar la voz. La generación de preguntas sí funciona sin clave ni conexión a OpenAI.
- Si OpenAI no está disponible o devuelve una respuesta inválida, la aplicación recurre automáticamente al banco local.
- Las preguntas usadas se guardan en `data/question_history.json`; las siguientes generaciones evitan repetirlas. Sin API, el banco local contiene 20 preguntas y vuelve a rotar cuando se agota.
- Los vídeos se guardan en `static/videos/` y se sirven desde la propia aplicación.
- El render usa `static/quiz_background.png` como fondo en todas las escenas y lo ajusta a 9:16 sin deformarlo. Si ese archivo no existe, usa el fondo generado integrado.