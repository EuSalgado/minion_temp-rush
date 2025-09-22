#include <OneWire.h>
#include <DallasTemperature.h>

// Se establece el pin 2 como bus OneWire
OneWire ourWire(2);

// Se declara una variable u objeto para nuestro sensor
DallasTemperature sensors(&ourWire);


void setup() {
  // Inicia la comunicación serial a 9600 bps
  Serial.begin(9600);
  // Inicia el sensor
  sensors.begin();
}

void loop() {
  // Pide la temperatura al sensor
  sensors.requestTemperatures();
  
  // Obtiene la lectura cruda en Celsius
  float tempC_cruda = sensors.getTempCByIndex(0);
  
  
  // Envía ÚNICAMENTE el valor numérico crudo
  // println() añade un "salto de línea" al final que Python usará para saber cuándo termina el número.
  Serial.println(tempC_cruda);
  
  // Espera un segundo antes de la siguiente lectura
  delay(1000);
}