## Descripción General

Sistema integrado de visión por computadora para el aula que:

- **Detecta objetos y colores** en tiempo real usando la cámara del PC
- **Enciende LEDs** en un Arduino UNO según lo que detecta
- **Responde preguntas** del estudiante mediante un chatbot con inteligencia artificial
- **Habla en voz alta** usando síntesis de voz en español

---

## La arquitectura del sistema es la siguiente:

Cámara PC
    ↓
Python (OpenCV + YOLO)  ←→  Chatbot (Ollama + Voz)
    ↓
Serial USB (COM3)
    ↓
Arduino UNO
    ↓
LEDs Indicadores (Pines 6-12)

## Las conexiones son de la siguiente manera

```
Arduino UNO          Protoboard
-----------          ----------
Pin 8   ────────── R330Ω ── LED ROJO (+) ── GND
Pin 9   ────────── R330Ω ── LED VERDE (+) ── GND
Pin 10  ────────── R330Ω ── LED AZUL (+) ── GND
Pin 6  ────────── R330Ω ── LED AMARILLO (+) ── GND
Pin 12  ────────── R330Ω ── LED BLANCO (+) ── GND
GND     ────────── Linea negativa de protoboard
```

## Software utilizados

- [Anaconda](https://www.anaconda.com/download) (Python 3.10)
- [Arduino IDE 2.x](https://www.arduino.cc/en/software)
- [Ollama](https://ollama.com/download)

## Instalación Paso a Paso

## 1. Crear entorno virtual en Anaconda

conda create -n aula_cv python=3.10
conda activate aula_cv

### 2. Instalar dependencias Python

pip install opencv-python pyserial numpy ultralytics pyttsx3 ollama

### 3. Instalar y configurar Ollama

# Descargar de modelo de lenguaje
ollama pull llama3.2:3b

# Para verificar que funciona
ollama run llama3.2:3b
# Se debe escribir "hola" y debe responder en español
# Para salir se oprime crtl + D

### 4. Cargar del codigo al Arduino

### 5. Configurar el puerto COM

### 6. Ejecutar el sistema

conda activate aula_cv
cd ProyectoAula
python main_sistema.py

## Explicación De los archivos subidos al repositorio

### `sistema_aula.ino` — Arduino UNO

## ¿Qué hace?
Recibe comandos de 1 carácter desde Python por USB Serial y enciende el LED correspondiente.

## Lógica principal

## Define qué pin controla cada LED
const int LED_ROJO     = 8;
const int LED_VERDE    = 9;
const int LED_AZUL     = 10;
const int LED_AMARILLO = 6;
const int LED_BLANCO   = 12;
```

En `setup()` se configuran todos los pines como salida y se ejecuta una secuencia de inicio para confirmar que el sketch cargó correctamente.

En `loop()` el Arduino espera continuamente por un carácter en el puerto serial:

void loop() {
  if (Serial.available() > 0) {   // ¿Llegó un carácter?
    char cmd = Serial.read();      // Leer el carácter
    procesarComando(cmd);          // Ejecutar acción
  }
}
```

## Tabla de comandos

| Comando | Acción |
|---|---|
| `R` | LED Rojo ON |
| `G` | LED Verde ON |
| `B` | LED Azul ON |
| `Y` | LED Amarillo ON |
| `O` | LED Rojo + Amarillo (Naranja) |
| `C` | Parpadeo Blanco 3x (círculo) |
| `Q` | Parpadeo Amarillo 2x (cuadrado) |
| `T` | Parpadeo Verde 3x (triángulo) |
| `N` | Todos los LEDs OFF |

La función `procesarComando()` usa un `switch/case` para evaluar el carácter recibido y ejecutar `digitalWrite(pin, HIGH)` o `parpadear()` según corresponda. Antes de encender cualquier LED siempre llama a `apagarTodos()` para asegurar que solo un LED esté activo a la vez.

---

### `vision_detector.py` — Detección con OpenCV + YOLO

#### ¿Qué hace?
Captura video de la cámara, detecta objetos usando YOLO, identifica su color con HSV, y envía comandos al Arduino.

#### Carga del modelo YOLO

```python
from ultralytics import YOLO
modelo = YOLO("yolo11n.pt")
```

YOLO (You Only Look Once) es una red neuronal que analiza toda la imagen de una sola pasada y devuelve las cajas delimitadoras de los objetos detectados con su nombre y porcentaje de confianza. La versión `yolo11n` (nano) está optimizada para correr en CPU sin GPU dedicada.

#### Detección de color por HSV

```python
COLORES_HSV = {
    "ROJO":     {"bajo": (0,   100, 80),  "alto": (10,  255, 255)},
    "VERDE":    {"bajo": (35,  80,  60),  "alto": (85,  255, 255)},
    "AZUL":     {"bajo": (100, 100, 60),  "alto": (130, 255, 255)},
    "AMARILLO": {"bajo": (22,  120, 120), "alto": (38,  255, 255)},
    ...
}
```

HSV (Hue, Saturation, Value) es un espacio de color más robusto que RGB para detectar colores bajo distintas condiciones de iluminación. H define el tono del color, S la saturación y V el brillo. La función `detectar_color_region()` convierte la región del objeto detectado a HSV y cuenta cuántos píxeles caen dentro del rango de cada color. El color con más píxeles gana.

#### Lógica de prioridad para los LEDs

```python
def elegir_comando(nombre_objeto, color_objeto):
    # Prioridad 1: si detecta un color claro → LED por color
    if color_objeto and color_objeto in COLORES_CMD:
        return COLORES_CMD[color_objeto], f"COLOR:{color_objeto}"

    # Prioridad 2: si no hay color claro → LED por tipo de objeto
    if nombre_objeto in OBJETOS_CMD:
        return OBJETOS_CMD[nombre_objeto], f"OBJETO:{nombre_objeto}"

    # Prioridad 3: nada reconocido → apagar
    return "N", "NADA"
```

Esta función decide qué LED encender con el siguiente criterio: primero intenta identificar el color del objeto (más específico), y si no logra reconocerlo con suficiente confianza, usa el tipo de objeto como referencia.

#### Bucle principal de visión

```python
while True:
    ret, frame = cap.read()                          # Capturar frame
    resultados = modelo(frame, conf=0.5)             # Detectar con YOLO
    
    for r in resultados:
        for box in r.boxes:
            nombre = modelo.names[int(box.cls[0])]   # Nombre del objeto
            region = frame[y1:y2, x1:x2]             # Recortar región
            color  = detectar_color_region(region)   # Detectar color
    
    cmd, razon = elegir_comando(nombre, color)        # Decidir LED
    enviar_comando(cmd)                               # Enviar al Arduino
```

El sistema actualiza `estado_actual` en cada frame, un diccionario compartido que el chatbot lee para saber qué está viendo la cámara en tiempo real.

---

## `chatbot_aula.py` — Chatbot con Ollama y Voz

## ¿Qué hace?
Recibe preguntas de la persona, consulta el modelo de lenguaje Ollama con contexto de lo que ve la cámara, y responde en texto y voz.

## Sistema de voz con cola de mensajes

```python
cola_voz = queue.Queue()  # Cola thread-safe

def worker_voz():
    engine = pyttsx3.init()
    engine.setProperty('voice', VOICE_ID)  # Voz Sabina
    engine.setProperty('rate', 155)        # Velocidad natural
    
    while True:
        texto = cola_voz.get()    # Esperar texto en la cola
        engine.say(texto)         # Sintetizar voz
        engine.runAndWait()       # Reproducir audio

```

## Contexto de la cámara en tiempo real

```python
def obtener_contexto_camara() -> str:
    obj  = estado_actual["objeto"]    # Objeto detectado por YOLO
    col  = estado_actual["color"]     # Color del objeto
    cant = estado_actual["cantidad"]  # Cantidad de objetos
    
    return f"La cámara detecta {cant} objeto(s): {obj} de color {col}."
```

Esta función lee el estado actual de la cámara y lo convierte en texto que se inyecta en cada prompt enviado a Ollama, permitiendo que el chatbot responda preguntas como "¿qué ves?" con información real y actualizada.

#### Comunicación con Ollama

```python
respuesta = ollama.chat(
    model="llama3.2:3b",
    messages=[
        {"role": "system", "content": SYSTEM_PROMPT},
        *historial,                                      
        {"role": "user", "content": mensaje_completo}   
    ]
)
```
---

## `main_sistema.py` — Punto de Entrada

## ¿Qué hace?
Orquesta todos los módulos lanzando la visión en un hilo separado y el chatbot en el hilo principal.

```python
import threading

# Visión en hilo separado para no bloquear la consola
hilo = threading.Thread(target=run_vision, daemon=True)
hilo.start()

time.sleep(1.5)  # Esperar que la cámara inicie

# Chatbot en hilo principal usando powershell
run_chatbot()
```

Se usa `daemon=True` en el hilo de visión para que se cierre automáticamente cuando el programa principal termina. El `time.sleep(1.5)` da tiempo a que la cámara y el modelo YOLO carguen antes de que el chatbot empiece a pedir input al usuario.

---

## Uso del Sistema

Una vez ejecutado `python main_sistema.py`:

**Ventana de cámara:**
- Muestra el video en tiempo real con las cajas de detección
- Cada objeto detectado muestra su nombre, confianza y color
- El LED correspondiente enciende automáticamente

**Consola (chatbot):**
```
🧑 Usuario: ¿Qué ves en la cámara?
🤖 Asistente: Detecto 1 objeto: una persona de color desconocido...

🧑 Usuario: ¿Qué es un triángulo?
🤖 Asistente: Un triángulo es una figura geométrica con 3 lados...

🧑 Usuario: salir
🤖 Asistente: ¡Hasta luego!
```

## Dependencias (librerias)

```txt
opencv-python
pyserial
numpy
ultralytics
pyttsx3
ollama
```

Instalar todas de una vez:
```bash
pip install opencv-python pyserial numpy ultralytics pyttsx3 ollama
```

---

## Plus: Posibles Mejoras Futuras

- [ ] Detección de emociones en rostros
- [ ] Interfaz gráfica con Tkinter
- [ ] Reconocimiento de voz para hacer preguntas sin teclado
- [ ] Base de datos de objetos detectados con timestamps
- [ ] Dashboard web en tiempo real

---

## 👨‍💻 Autor

Jersson Farid Jimenez Galindo