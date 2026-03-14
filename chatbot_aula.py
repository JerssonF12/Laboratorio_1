import time
import queue
import threading
import pyttsx3
import ollama
from vision_detector import estado_actual

VOICE_ID = r"HKEY_LOCAL_MACHINE\SOFTWARE\Microsoft\Speech\Voices\Tokens\TTS_MS_ES-MX_SABINA_11.0"
cola_voz = queue.Queue()

def worker_voz():
    engine = pyttsx3.init()
    engine.setProperty('voice', VOICE_ID)
    engine.setProperty('rate', 155)
    engine.setProperty('volume', 1.0)

    while True:
        texto = cola_voz.get()
        if texto is None:
            break
        try:
            texto_limpio = texto.replace("*","").replace("#","").replace("```","")
            engine.say(texto_limpio)
            engine.runAndWait()
        except Exception as e:
            print(f"[VOZ error] {e}")
        cola_voz.task_done()

hilo_voz = threading.Thread(target=worker_voz, daemon=True)
hilo_voz.start()

def hablar(texto: str):
    cola_voz.put(texto)

#  CHATBOT CON OLLAMA
historial = []

SYSTEM_PROMPT = """Eres un asistente educativo inteligente en un aula de clase.
Tienes acceso a una cámara que detecta objetos, colores y figuras geométricas en tiempo real.
Responde siempre en español, de forma clara y didáctica.
Cuando el estudiante pregunte qué ve la cámara, usa el contexto que se te da.
Puedes explicar figuras geométricas, colores, electrónica, programación y cualquier tema educativo.
Sé amigable, paciente y motivador con los estudiantes.
Responde de forma concisa, máximo 3 oraciones, para que la voz no sea muy larga."""


def obtener_contexto_camara() -> str:
    fig  = estado_actual["objeto"]
    col  = estado_actual["color"]
    cant = estado_actual["cantidad"]
    segs = int(time.time() - estado_actual["ts"]) if estado_actual["ts"] else 0

    if fig == "NINGUNA" and col == "NINGUNO":
        return "La cámara no detecta ningún objeto en este momento."
    return (f"La cámara detecta actualmente: {cant} objeto(s). "
            f"El principal es un {fig} de color {col} "
            f"(detectado hace {segs} segundos).")


def responder_ollama(pregunta: str) -> str:
    global historial

    contexto = obtener_contexto_camara()
    mensaje_completo = f"[Contexto cámara: {contexto}]\n\nPregunta del estudiante: {pregunta}"
    historial.append({"role": "user", "content": mensaje_completo})

    try:
        respuesta = ollama.chat(
            model="llama3.2:3b",
            messages=[{"role": "system", "content": SYSTEM_PROMPT}] + historial,
        )
        texto = respuesta["message"]["content"]
        historial.append({"role": "assistant", "content": texto})

        if len(historial) > 10:
            historial = historial[-10:]

        return texto

    except Exception as e:
        return f"Error con Ollama: {e}"


def run_chatbot():
    print("=" * 50)
    print("  CHATBOT DEL AULA  — Ollama + Voz Sabina")
    print("  Escribe 'salir' para terminar")
    print("=" * 50)
    print("  Cargando modelo, un momento...")

    try:
        ollama.chat(model="llama3.2:3b",
                    messages=[{"role": "user", "content": "hola"}])
        print("  Modelo listo!\n")
        hablar("Sistema de reconocimiento en el aula listo.")
    except Exception as e:
        print(f"  [ERROR] No se pudo cargar Ollama: {e}")
        return

    while True:
        try:
            pregunta = input("\n🧑 Tú: ").strip()
        except (EOFError, KeyboardInterrupt):
            break

        if not pregunta:
            continue

        if pregunta.lower() in ["salir", "exit", "bye", "adios", "adiós"]:
            msg = "Hasta luego. Fue un placer ayudarte."
            print(f"\n🤖 Asistente: {msg}")
            hablar(msg)
            time.sleep(3)
            break

        print("\n🤖 Asistente: ", end="", flush=True)
        respuesta = responder_ollama(pregunta)
        print(respuesta)
        hablar(respuesta)


if __name__ == "__main__":
    run_chatbot()
