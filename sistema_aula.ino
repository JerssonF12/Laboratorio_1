// ── Pines de los LEDs ──
const int LED_ROJO     = 8;
const int LED_VERDE    = 9;
const int LED_AZUL     = 10;
const int LED_AMARILLO = 6;
const int LED_BLANCO   = 12;

const int LEDS[] = {8, 9, 10, 6, 12};
const int NUM_LEDS = 5;

void setup() {
  Serial.begin(9600);

  // Configuración pines
  for (int i = 0; i < NUM_LEDS; i++) {
    pinMode(LEDS[i], OUTPUT);
    digitalWrite(LEDS[i], LOW);
  }

  // Inicio
  secuenciaInicio();

  Serial.println("READY");
}

void loop() {
  if (Serial.available() > 0) {
    char cmd = Serial.read();
    procesarComando(cmd);
  }
}

// ─────────────────────────────────────────────
void procesarComando(char cmd) {
  apagarTodos();

  switch (cmd) {
    case 'R':
      digitalWrite(LED_ROJO, HIGH);
      Serial.println("ACK:ROJO");
      break;

    case 'G':
      digitalWrite(LED_VERDE, HIGH);
      Serial.println("ACK:VERDE");
      break;

    case 'B':
      digitalWrite(LED_AZUL, HIGH);
      Serial.println("ACK:AZUL");
      break;

    case 'Y':
      digitalWrite(LED_AMARILLO, HIGH);
      Serial.println("ACK:AMARILLO");
      break;

    case 'O':  // Naranja = Rojo + Amarillo
      digitalWrite(LED_ROJO, HIGH);
      digitalWrite(LED_AMARILLO, HIGH);
      Serial.println("ACK:NARANJA");
      break;

    case 'C':  // Círculo → parpadeo blanco 3x
      parpadear(LED_BLANCO, 3, 150);
      Serial.println("ACK:CIRCULO");
      break;

    case 'Q':  // Cuadrado → parpadeo amarillo 2x
      parpadear(LED_AMARILLO, 2, 200);
      Serial.println("ACK:CUADRADO");
      break;

    case 'T':  // Triángulo → parpadeo verde 3x rápido
      parpadear(LED_VERDE, 3, 100);
      Serial.println("ACK:TRIANGULO");
      break;

    case 'N':  // Nada
      Serial.println("ACK:OFF");
      break;
  }
}

void apagarTodos() {
  for (int i = 0; i < NUM_LEDS; i++) {
    digitalWrite(LEDS[i], LOW);
  }
}

void parpadear(int pin, int veces, int ms) {
  for (int i = 0; i < veces; i++) {
    digitalWrite(pin, HIGH);
    delay(ms);
    digitalWrite(pin, LOW);
    delay(ms);
  }
}

void secuenciaInicio() {
  for (int i = 0; i < NUM_LEDS; i++) {
    digitalWrite(LEDS[i], HIGH);
    delay(120);
    digitalWrite(LEDS[i], LOW);
  }
  delay(200);
}
