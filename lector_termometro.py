import serial
import time

# --- CONFIGURACIÓN ---
# Reemplaza 'COM3' con el puerto de tu Arduino.
# Búscalo en el IDE de Arduino > Herramientas > Puerto.
PUERTO_SERIAL = 'COM5'
BAUDIOS = 9600

print("Iniciando conexión con Arduino...")

try:
    # Intenta establecer la conexión serial
    arduino = serial.Serial(PUERTO_SERIAL, BAUDIOS, timeout=1)
    # Espera 2 segundos para que la conexión se establezca firmemente
    time.sleep(2)
    print(f"Conexión exitosa en el puerto {PUERTO_SERIAL}")

    # Lee una línea de datos del Arduino
    linea_de_datos = arduino.readline().decode('utf-8').strip()

    # Cierra la conexión
    arduino.close()

    # Verifica si se recibió algo
    if linea_de_datos:
        print("\n--- LECTURA RECIBIDA ---")
        print(f"El Arduino envió el valor: {linea_de_datos}")
        print("------------------------")
    else:
        print("No se recibieron datos. ¿El Arduino está enviando información?")

except serial.SerialException as e:
    print(f"Error: No se pudo abrir el puerto serial '{PUERTO_SERIAL}'.")
    print("1. ¿Está el Arduino conectado?")
    print("2. ¿Es el puerto COM correcto?")
    print("3. ¿No tienes el Monitor Serie del IDE de Arduino abierto?")
    print(f"Detalle del error: {e}")
