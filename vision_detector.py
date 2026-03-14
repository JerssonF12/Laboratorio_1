import cv2
import numpy as np
import serial
import time
from ultralytics import YOLO

#  CONFIGURACIÓN

PUERTO_SERIAL = "COM3"
BAUDRATE      = 9600
CAMARA_INDEX  = 0
CONFIANZA_MIN = 0.5

#  CARGAR MODELO YOLO

print("[YOLO] Cargando modelo...")
modelo = YOLO("yolo11n.pt")
print("[YOLO] Modelo listo.")

arduino = None
try:
    arduino = serial.Serial(PUERTO_SERIAL, BAUDRATE, timeout=1)
    time.sleep(2)
    print(f"[OK] Arduino conectado en {PUERTO_SERIAL}")
except Exception as e:
    print(f"[WARN] Arduino no encontrado: {e}")

COLORES_CMD = {
    "ROJO":     "R",
    "VERDE":    "G",
    "AZUL":     "B",
    "AMARILLO": "Y",
    "NARANJA":  "O",
}

COLORES_HSV = {
    "ROJO":     {"bajo": (0,   100, 80),  "alto": (10,  255, 255)},
    "ROJO2":    {"bajo": (160, 100, 80),  "alto": (180, 255, 255)},
    "VERDE":    {"bajo": (35,  80,  60),  "alto": (85,  255, 255)},
    "AZUL":     {"bajo": (100, 100, 60),  "alto": (130, 255, 255)},
    "AMARILLO": {"bajo": (22,  120, 120), "alto": (38,  255, 255)},
    "NARANJA":  {"bajo": (10,  150, 120), "alto": (22,  255, 255)},
}

OBJETOS_CMD = {
    "person":     "R",
    "cell phone": "B",
    "book":       "G",
    "chair":      "Y",
    "laptop":     "B",
    "cup":        "G",
    "bottle":     "G",
    "mouse":      "B",
    "keyboard":   "B",
    "backpack":   "R",
    "scissors":   "Y",
    "clock":      "Y",
}

estado_actual = {
    "objeto":        "NINGUNO",
    "color":         "NINGUNO",
    "cantidad":      0,
    "objetos_lista": [],
    "ts":            0
}


def detectar_color_region(region_bgr):
    """Detecta el color dominante en una región BGR."""
    if region_bgr.size == 0:
        return None

    region_hsv    = cv2.cvtColor(region_bgr, cv2.COLOR_BGR2HSV)
    mejor_color   = None
    mejor_pixeles = 500

    for nombre, datos in COLORES_HSV.items():
        mascara = cv2.inRange(region_hsv,
                              np.array(datos["bajo"]),
                              np.array(datos["alto"]))
        pixeles = cv2.countNonZero(mascara)
        if pixeles > mejor_pixeles:
            mejor_pixeles = pixeles
            mejor_color   = "ROJO" if nombre == "ROJO2" else nombre

    return mejor_color


def elegir_comando(nombre_objeto, color_objeto):
    """
    Lógica de prioridad:
    1. Si detecta un color conocido → LED por color
    2. Si no → LED por tipo de objeto
    3. Si no → apagar (N)
    """
    if color_objeto and color_objeto in COLORES_CMD:
        return COLORES_CMD[color_objeto], f"COLOR:{color_objeto}"

    if nombre_objeto in OBJETOS_CMD:
        return OBJETOS_CMD[nombre_objeto], f"OBJETO:{nombre_objeto}"

    return "N", "NADA"


def enviar_comando(cmd):
    if arduino and arduino.is_open:
        try:
            arduino.write(cmd.encode())
        except Exception as e:
            print(f"[ERROR serial] {e}")


def run_vision():
    cap = cv2.VideoCapture(CAMARA_INDEX)
    if not cap.isOpened():
        print("[ERROR] No se pudo abrir la cámara.")
        return

    ultimo_cmd   = ""
    ultimo_envio = time.time()

    print("[VISION] Cámara activa. Presiona Q para salir.")

    while True:
        ret, frame = cap.read()
        if not ret:
            break
        resultados  = modelo(frame, conf=CONFIANZA_MIN, verbose=False)
        detecciones = []

        for r in resultados:
            for box in r.boxes:
                x1, y1, x2, y2 = map(int, box.xyxy[0])
                confianza = float(box.conf[0])
                clase_id  = int(box.cls[0])
                nombre    = modelo.names[clase_id]

                # Detectar color de la región del objeto
                region = frame[y1:y2, x1:x2]
                color  = detectar_color_region(region)

                detecciones.append({
                    "nombre":    nombre,
                    "confianza": confianza,
                    "color":     color,
                    "bbox":      (x1, y1, x2, y2),
                    "area":      (x2-x1) * (y2-y1)
                })

                color_label = color or nombre
                etiqueta = f"{nombre} {confianza:.0%}"
                if color:
                    etiqueta += f" | {color}"
                cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 100), 2)
                cv2.rectangle(frame, (x1, y1-22),
                              (x1 + len(etiqueta)*9, y1), (0, 255, 100), -1)
                cv2.putText(frame, etiqueta, (x1+2, y1-5),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 1)

        if detecciones:
            principal = max(detecciones, key=lambda d: d["area"])
            estado_actual.update({
                "objeto":        principal["nombre"],
                "color":         principal["color"] or "DESCONOCIDO",
                "cantidad":      len(detecciones),
                "objetos_lista": [d["nombre"] for d in detecciones],
                "ts":            time.time()
            })

            if (time.time() - ultimo_envio) > 0.8:
                cmd, razon = elegir_comando(principal["nombre"], principal["color"])

                if cmd != ultimo_cmd:
                    print(f"[LED] {razon} → '{cmd}'")
                    enviar_comando(cmd)
                    ultimo_cmd   = cmd
                    ultimo_envio = time.time()
        else:
            estado_actual.update({
                "objeto": "NINGUNO", "color": "NINGUNO",
                "cantidad": 0, "objetos_lista": [], "ts": time.time()
            })
            if ultimo_cmd != "N" and (time.time() - ultimo_envio) > 1.5:
                enviar_comando("N")
                ultimo_cmd   = "N"
                ultimo_envio = time.time()

        puerto_label = PUERTO_SERIAL if arduino else "DESCONECTADO"
        color_serial = (0, 255, 0) if arduino else (0, 0, 255)
        cv2.putText(frame, f"Arduino: {puerto_label}", (10, 28),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, color_serial, 2)
        cv2.putText(frame, f"Objetos: {len(detecciones)}", (10, 56),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)

        cv2.imshow("Sistema Aula - YOLO", frame)

        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    cap.release()
    cv2.destroyAllWindows()
    if arduino:
        enviar_comando("N")
        arduino.close()
    print("[VISION] Cerrado.")


if __name__ == "__main__":
    run_vision()
