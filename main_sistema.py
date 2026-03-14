import threading
import time
from vision_detector import run_vision
from chatbot_aula    import run_chatbot


def main():
    print("=" * 55)
    print("  SISTEMA DE RECONOCIMIENTO EN EL AULA")
    print("  OpenCV + Arduino UNO + Chatbot")
    print("=" * 55)
    print()
    print("  [1] Abriendo cámara...")
    print("  [2] Iniciando chatbot en consola...")
    print("  [3] Arduino: revisa el puerto en vision_detector.py")
    print()
    print("  Presiona Q en la ventana de la cámara para salir.")
    print()

    hilo = threading.Thread(target=run_vision, daemon=True)
    hilo.start()

    time.sleep(1.5)  # tiempo de inicio de camara
    
    run_chatbot()

    print("\n[SISTEMA] Cerrando... adiós 👋")


if __name__ == "__main__":
    main()
