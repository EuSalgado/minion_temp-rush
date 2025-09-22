import pygame
import random
import time
import os
import serial
import serial.tools.list_ports

# --- CONFIGURACIÓN INICIAL ---
BAUDIOS = 9600
arduino = 'None'


def encontrar_puerto_arduino():
    """Busca automáticamente un puerto serial que parezca ser un Arduino."""
    puertos = serial.tools.list_ports.comports()
    for puerto in puertos:
        # La descripción puede variar, pero 'Arduino' o 'COM' son comunes.
        if "Arduino" in puerto.description or "COM" in puerto.description:
            print(f"Arduino encontrado en el puerto: {puerto.device}")
            return puerto.device
    return None


PUERTO_SERIAL = encontrar_puerto_arduino()

if PUERTO_SERIAL:
    try:
        arduino = serial.Serial(PUERTO_SERIAL, BAUDIOS, timeout=0.1)
        time.sleep(2)  # Espera para que la conexión se establezca
        print(f"Conexión con Arduino exitosa en {PUERTO_SERIAL}.")
    except serial.SerialException:
        arduino = None  # Falla silenciosa si el puerto está ocupado

if not arduino:
    print(
        f"ADVERTENCIA: No se pudo conectar con Arduino. El juego usará temperatura simulada.")

# Inicialización de Pygame
pygame.init()
pygame.mixer.init()

# --- PANTALLA COMPLETA ---
info_pantalla = pygame.display.Info()
ANCHO_PANTALLA, ALTO_PANTALLA = info_pantalla.current_w, info_pantalla.current_h
PANTALLA = pygame.display.set_mode(
    (ANCHO_PANTALLA, ALTO_PANTALLA), pygame.FULLSCREEN)
pygame.display.set_caption("Termómetro Minion Interactivo")

# --- COLORES Y FUENTES ---
COLOR_BLANCO = (255, 255, 255)
COLOR_ROJO = (200, 0, 0)
COLOR_AMARILLO = (253, 233, 16)
COLOR_NEGRO = (0, 0, 0)
COLOR_SOMBRA = (40, 40, 40)
FUENTE_TITULO = pygame.font.Font(None, 150)
FUENTE_GRANDE = pygame.font.Font(None, 80)
FUENTE_NORMAL = pygame.font.Font(None, 55)
FUENTE_PEQUENA = pygame.font.Font(None, 40)

# --- CARGAR ASSETS (IMÁGENES Y SONIDOS) ---
try:
    # Imágenes (con tamaños aumentados)
    fondo_img = pygame.image.load('background.jpg').convert()
    fondo_img = pygame.transform.scale(
        fondo_img, (ANCHO_PANTALLA, ALTO_PANTALLA))

    # --- Animación del Jugador ---
    jugador_idle_img = pygame.transform.scale(
        pygame.image.load('minion.png').convert_alpha(), (150, 192))
    jugador_walk_1_img = pygame.transform.scale(
        pygame.image.load('minion_walk_1.png').convert_alpha(), (150, 192))
    jugador_frames = [jugador_idle_img, jugador_walk_1_img]
    jugador_img = jugador_idle_img  # Imagen inicial

    vida_img = pygame.transform.scale(jugador_idle_img, (75, 96))
    banana_img = pygame.image.load('banana.png').convert_alpha()
    banana_img = pygame.transform.scale(banana_img, (75, 117))
    enemigo_img = pygame.image.load('purple_minion.png').convert_alpha()
    enemigo_img = pygame.transform.scale(enemigo_img, (165, 202))
    # --- Nuevo Enemigo ---
    enemigo_zig_img = pygame.image.load(
        'purple_minion_zig.png').convert_alpha()
    enemigo_zig_img = pygame.transform.scale(enemigo_zig_img, (165, 202))

    # --- Power-up ---
    reloj_hielo_img = pygame.image.load('ice_clock.png').convert_alpha()
    reloj_hielo_img = pygame.transform.scale(reloj_hielo_img, (80, 80))

    # --- Título ---
    title_img = pygame.image.load('title.png').convert_alpha()
    # Escalar el título a un tamaño razonable
    title_ratio = title_img.get_height() / title_img.get_width()
    title_width = 800
    title_img = pygame.transform.scale(
        title_img, (title_width, int(title_width * title_ratio)))

    # Sonidos
    sonido_start = pygame.mixer.Sound(os.path.join('sound', 'start.wav'))
    sonidos_banana = [pygame.mixer.Sound(os.path.join(
        'sound', 'banana', f'banana_{i}.wav')) for i in range(1, 4)]
    sonidos_pierde_vida = [pygame.mixer.Sound(os.path.join(
        'sound', 'lose_life', f'lose_life_{i}.wav')) for i in range(1, 5)]
    pygame.mixer.music.load(os.path.join('sound', 'music.mp3'))
    sonido_temperaturas = pygame.mixer.Sound(
        os.path.join('sound', 'temperaturas.wav'))
    pygame.mixer.music.set_volume(0.3)
except Exception as e:
    print(f"Error fatal al cargar los assets: {e}")
    exit()

# --- SISTEMA DE HIGH-SCORE ---


def cargar_highscore():
    try:
        with open("highscore.txt", "r") as f:
            return int(f.read())
    except (FileNotFoundError, ValueError):
        return 0


def guardar_highscore(nuevo_score):
    with open("highscore.txt", "w") as f:
        f.write(str(nuevo_score))


high_score = cargar_highscore()

# --- VARIABLES GLOBALES DEL JUEGO ---
reloj = pygame.time.Clock()
temperatura_c = 22.0
OFFSET_CALIBRACION = 0.30
DURACION_PARTIDA = 300  # 5 minutos en segundos

# --- FUNCIONES AUXILIARES ---


def mapear(valor, de_min, de_max, a_min, a_max):
    valor = max(de_min, min(valor, de_max))
    return (valor - de_min) * (a_max - a_min) / (de_max - de_min) + a_min


def leer_temperatura():
    global temperatura_c
    if arduino and arduino.in_waiting > 0:
        lectura_valida = None
        try:
            linea = arduino.readline().decode('utf-8').strip()
            if linea:
                temp_cruda = float(linea)
                temperatura_c = temp_cruda + OFFSET_CALIBRACION
                lectura_valida = temperatura_c
        except (ValueError, UnicodeDecodeError):
            pass
        return lectura_valida


def draw_text_with_shadow(text, font, color, x, y):
    text_surface = font.render(text, True, COLOR_SOMBRA)
    PANTALLA.blit(text_surface, (x + 4, y + 4))  # Sombra
    text_surface = font.render(text, True, color)
    PANTALLA.blit(text_surface, (x, y))  # Texto principal

# --- CLASES DEL JUEGO ---


class Jugador(pygame.sprite.Sprite):
    def __init__(self):
        super().__init__()
        self.idle_image = jugador_idle_img
        self.walk_frames = jugador_frames
        self.image = self.idle_image
        self.rect = self.image.get_rect(midbottom=(
            ANCHO_PANTALLA / 2, ALTO_PANTALLA - 20))
        self.velocidad = 14
        self.anim_index = 0
        self.anim_timer = 0

    def update(self):
        self.anim_timer += 1
        is_moving = False
        teclas = pygame.key.get_pressed()
        if (teclas[pygame.K_LEFT] or teclas[pygame.K_a]) and self.rect.left > 0:
            self.rect.x -= self.velocidad
            is_moving = True
        if (teclas[pygame.K_RIGHT] or teclas[pygame.K_d]) and self.rect.right < ANCHO_PANTALLA:
            self.rect.x += self.velocidad
            is_moving = True

        if is_moving:
            # Cambia a la imagen de caminar solo si se está moviendo
            # Asume que walk_frames[1] es minion_walk_1.png
            self.image = self.walk_frames[1]
        else:
            self.image = self.idle_image


class ObjetoCae(pygame.sprite.Sprite):
    def __init__(self, image):
        super().__init__()
        self.image = image
        self.rect = self.image.get_rect(
            center=(random.randint(50, ANCHO_PANTALLA - 50), -50)
        )

    def update(self, velocidad_caida):
        self.rect.y += velocidad_caida
        if self.rect.top > ALTO_PANTALLA:
            self.kill()  # Elimina el sprite si sale de la pantalla
            # --- NUEVA MECÁNICA: PERDER VIDA SI SE CAE UNA BANANA ---
            if isinstance(self, Banana):
                # Accedemos a la instancia de Juego a través de una referencia
                if bucle_juego.juego_actual:
                    bucle_juego.juego_actual.perder_vida_por_banana()


class Banana(ObjetoCae):
    def __init__(self):
        super().__init__(banana_img)

    def al_recoger(self, juego):
        juego.score += 1
        juego.crear_particulas(self.rect.center)
        random.choice(sonidos_banana).play()
        self.kill()


class Enemigo(ObjetoCae):
    def __init__(self):
        super().__init__(enemigo_img)

    def al_recoger(self, juego):
        juego.vidas -= 1
        random.choice(sonidos_pierde_vida).play()
        self.kill()
        if juego.vidas <= 0:  # Se delega la llamada a la clase Juego
            juego.reiniciar_por_muerte()


class EnemigoZigzag(Enemigo):
    def __init__(self):
        super().__init__()
        self.image = enemigo_zig_img
        self.velocidad_x = random.choice([-5, 5])
        self.limite_movimiento = 100
        self.movimiento_actual = 0

    def update(self, velocidad_caida):
        super().update(velocidad_caida)  # Llama al update del padre (caída vertical)
        self.rect.x += self.velocidad_x
        if self.rect.left <= 0 or self.rect.right >= ANCHO_PANTALLA:
            self.velocidad_x *= -1


class RelojHielo(ObjetoCae):
    def __init__(self):
        super().__init__(reloj_hielo_img)

    def al_recoger(self, juego):
        juego.activar_ralentizacion()
        # Aquí podrías añadir un sonido de power-up
        self.kill()


class Particula(pygame.sprite.Sprite):
    def __init__(self, pos):
        super().__init__()
        self.x, self.y = pos
        self.color = COLOR_AMARILLO
        self.velocidad_x = random.uniform(-3, 3)
        self.velocidad_y = random.uniform(-5, -1)
        self.tamano = random.randint(4, 10)
        self.vida = 20  # Duración de la partícula en frames

    def update(self):
        self.x += self.velocidad_x
        self.y += self.velocidad_y
        self.vida -= 1
        self.tamano -= 0.3
        if self.vida <= 0 or self.tamano <= 0:
            self.kill()

    def draw(self, surface):
        pygame.draw.circle(surface, self.color, (int(
            self.x), int(self.y)), int(self.tamano))


def mostrar_temperaturas(x, y_start, font):
    temp_f = (temperatura_c * 9.0 / 5.0) + 32
    temp_k = temperatura_c + 273.15
    temp_r = (temperatura_c + 273.15) * 9.0 / 5.0

    draw_text_with_shadow(f"{temperatura_c:.2f} C",
                          font, COLOR_BLANCO, x, y_start)
    draw_text_with_shadow(f"{temp_f:.2f} F", font,
                          COLOR_BLANCO, x, y_start + 45)
    draw_text_with_shadow(f"{temp_k:.2f} K", font,
                          COLOR_BLANCO, x, y_start + 90)
    draw_text_with_shadow(f"{temp_r:.2f} R", font,
                          COLOR_BLANCO, x, y_start + 135)


class Juego:
    def __init__(self):
        self.score = 0
        self.vidas = 5  # Vidas iniciales aumentadas a 5
        self.jugador = Jugador()
        self.jugador_sprite = pygame.sprite.GroupSingle(self.jugador)
        self.bananas = pygame.sprite.Group()
        self.enemigos = pygame.sprite.Group()
        self.powerups = pygame.sprite.Group()
        self.particulas = pygame.sprite.Group()
        self.tiempo_ralentizacion_fin = 0

    def reiniciar_por_muerte(self):  # Ahora recibe el tiempo restante
        pygame.mixer.music.pause()

        # Bucle de 2.5 segundos que sigue dibujando la UI
        tiempo_inicio_pausa = pygame.time.get_ticks()
        while pygame.time.get_ticks() - tiempo_inicio_pausa < 2500:
            PANTALLA.blit(fondo_img, (0, 0))

            # Mostrar UI: Tiempo y Temperatura
            tiempo_restante = DURACION_PARTIDA - \
                ((pygame.time.get_ticks() - bucle_juego.start_time_ref) / 1000)
            mins, secs = divmod(int(max(0, tiempo_restante)), 60)
            draw_text_with_shadow(f"Tiempo: {mins:02d}:{secs:02d}", FUENTE_NORMAL, COLOR_BLANCO,
                                  ANCHO_PANTALLA/2 - FUENTE_NORMAL.size(f"Tiempo: 00:00")[0]/2, 20)
            mostrar_temperaturas(20, 80, FUENTE_PEQUENA)

            draw_text_with_shadow("¡Auch! Intenta de nuevo", FUENTE_GRANDE, COLOR_ROJO, ANCHO_PANTALLA /
                                  2 - FUENTE_GRANDE.size("¡Auch! Intenta de nuevo")[0]/2, ALTO_PANTALLA/2 - 50)
            pygame.display.flip()
            reloj.tick(60)  # Mantener el refresco de pantalla

        self.score = 0
        self.vidas = 5
        pygame.mixer.music.unpause()

    def crear_particulas(self, pos):
        for _ in range(15):  # Crear 15 partículas
            self.particulas.add(Particula(pos))

    def activar_ralentizacion(self):
        self.tiempo_ralentizacion_fin = pygame.time.get_ticks() + 5000  # 5 segundos

    def esta_ralentizado(self):
        return pygame.time.get_ticks() < self.tiempo_ralentizacion_fin

    def perder_vida_por_banana(self):
        self.vidas -= 1
        random.choice(sonidos_pierde_vida).play()
        if self.vidas <= 0:
            self.reiniciar_por_muerte()


# --- MÁQUINA DE ESTADOS ---
class GameState:
    def __init__(self):
        self.done = False
        self.next_state = None
        self.quit = False

    def handle_events(self, events):
        for event in events:
            if event.type == pygame.QUIT or (event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE):
                self.quit = True

    def update(self):
        pass

    def draw(self, surface):
        pass


class InicioState(GameState):
    def __init__(self):
        super().__init__()
        sonido_start.play()

    def handle_events(self, events):
        super().handle_events(events)
        for event in events:
            if event.type == pygame.KEYDOWN and event.key == pygame.K_SPACE:
                self.done = True
                self.next_state = "JUEGO"

    def update(self):
        leer_temperatura()

    def draw(self, surface):
        surface.blit(fondo_img, (0, 0))
        surface.blit(title_img, (ANCHO_PANTALLA/2 -
                     title_img.get_width()/2, ALTO_PANTALLA/4 - 200))
        draw_text_with_shadow("Presiona ESPACIO para empezar", FUENTE_GRANDE, COLOR_BLANCO,
                              ANCHO_PANTALLA/2 - FUENTE_GRANDE.size("Presiona ESPACIO para empezar")[0]/2, ALTO_PANTALLA/2)
        draw_text_with_shadow(f"High Score: {high_score}", FUENTE_NORMAL, COLOR_AMARILLO, ANCHO_PANTALLA /
                              2 - FUENTE_NORMAL.size(f"High Score: {high_score}")[0]/2, ALTO_PANTALLA/2 + 100)
        draw_text_with_shadow("Temperatura Actual:", FUENTE_GRANDE,
                              COLOR_BLANCO, ANCHO_PANTALLA - 600, ALTO_PANTALLA - 300)
        mostrar_temperaturas(ANCHO_PANTALLA - 550,
                             ALTO_PANTALLA - 240, FUENTE_NORMAL)


class JuegoState(GameState):
    def __init__(self):
        super().__init__()
        self.juego = Juego()
        bucle_juego.juego_actual = self.juego
        self.start_time = pygame.time.get_ticks()
        bucle_juego.start_time_ref = self.start_time
        pygame.mixer.music.play(-1)
        # Lista para acumular lecturas (timestamp, temp)
        self.lecturas_temperatura = []

    def update(self):
        global high_score
        tiempo_transcurrido = (
            pygame.time.get_ticks() - self.start_time) / 1000
        self.tiempo_restante = DURACION_PARTIDA - tiempo_transcurrido

        if self.tiempo_restante <= 0:
            pygame.mixer.music.stop()
            if self.juego.score > high_score:
                high_score = self.juego.score
                guardar_highscore(high_score)
            self.done = True
            self.next_state = "GAMEOVER"

            # --- ANÁLISIS DE TEMPERATURA FINAL ---
            tiempo_limite_analisis = self.start_time + \
                (DURACION_PARTIDA - 30) * 1000
            lecturas_finales = [
                lectura[1] for lectura in self.lecturas_temperatura if lectura[0] >= tiempo_limite_analisis]

            if len(lecturas_finales) > 1:
                # Siempre calcular el promedio de las lecturas finales
                promedio = sum(lecturas_finales) / len(lecturas_finales)
                game_over_state.resultado_temp = f"Promedio: {promedio:.2f} C"
            else:
                # Si no hay suficientes datos, se indica
                game_over_state.resultado_temp = "Pocos datos"

            game_over_state.score_final = self.juego.score
            return

        nueva_lectura = leer_temperatura()
        if nueva_lectura is not None:
            self.lecturas_temperatura.append(
                (pygame.time.get_ticks(), nueva_lectura))

        velocidad_base = int(mapear(self.juego.score, 0, 150, 5, 15))
        velocidad_caida = velocidad_base
        if self.juego.esta_ralentizado():
            velocidad_caida = max(2, int(velocidad_base * 0.3))

        max_enemigos = int(mapear(self.juego.score, 20, 200, 1, 4))
        frecuencia_enemigo = int(mapear(self.juego.score, 0, 200, 180, 60))
        frecuencia_powerup = 800

        self.juego.jugador_sprite.update()
        self.juego.bananas.update(velocidad_caida)
        self.juego.enemigos.update(velocidad_caida)
        self.juego.powerups.update(velocidad_caida)
        self.juego.particulas.update()

        if len(self.juego.bananas) == 0:
            self.juego.bananas.add(Banana())
        if random.randint(1, frecuencia_enemigo) == 1 and len(self.juego.enemigos) < max_enemigos:
            # Probabilidad de que sea un enemigo zigzag
            if random.random() < 0.25:  # 25% de probabilidad
                self.juego.enemigos.add(EnemigoZigzag())
            else:
                self.juego.enemigos.add(Enemigo())
        if random.randint(1, frecuencia_powerup) == 1 and len(self.juego.powerups) < 1:
            self.juego.powerups.add(RelojHielo())

        colisiones_bananas = pygame.sprite.spritecollide(
            self.juego.jugador, self.juego.bananas, False)
        for banana in colisiones_bananas:
            banana.al_recoger(self.juego)

        colisiones_enemigos = pygame.sprite.spritecollide(
            self.juego.jugador, self.juego.enemigos, False)
        for enemigo in colisiones_enemigos:
            enemigo.al_recoger(self.juego)

        colisiones_powerups = pygame.sprite.spritecollide(
            self.juego.jugador, self.juego.powerups, False)
        for powerup in colisiones_powerups:
            powerup.al_recoger(self.juego)

    def draw(self, surface):
        surface.blit(fondo_img, (0, 0))
        self.juego.jugador_sprite.draw(surface)
        self.juego.bananas.draw(surface)
        self.juego.enemigos.draw(surface)
        self.juego.powerups.draw(surface)
        for particula in self.juego.particulas:
            particula.draw(surface)

        draw_text_with_shadow(
            f"Score: {self.juego.score}", FUENTE_NORMAL, COLOR_BLANCO, 20, 20)
        mins, secs = divmod(int(self.tiempo_restante), 60)
        draw_text_with_shadow(f"Tiempo: {mins:02d}:{secs:02d}", FUENTE_NORMAL, COLOR_BLANCO,
                              ANCHO_PANTALLA/2 - FUENTE_NORMAL.size(f"Tiempo: 00:00")[0]/2, 20)
        for i in range(self.juego.vidas):
            surface.blit(vida_img, (ANCHO_PANTALLA - 100 - (i * 85), 20))
        mostrar_temperaturas(20, 80, FUENTE_PEQUENA)


class GameOverState(GameState):
    def __init__(self):
        super().__init__()
        self.score_final = 0
        self.resultado_temp = "Calculando..."
        self.razon = "¡Medición Completada!"
        self.ancho_panel = 600
        self.alto_panel = 300
        self.panel_temp_rect = pygame.Rect(
            (ANCHO_PANTALLA - self.ancho_panel) / 2, ALTO_PANTALLA / 2 - 50, self.ancho_panel, self.alto_panel)
        self.boton_reiniciar = pygame.Rect(
            ANCHO_PANTALLA/2 - 350, self.panel_temp_rect.bottom + 50, 300, 80)
        self.boton_salir = pygame.Rect(
            ANCHO_PANTALLA/2 + 50, self.panel_temp_rect.bottom + 50, 300, 80)
        self.panel_surface = pygame.Surface(
            (self.ancho_panel, self.alto_panel), pygame.SRCALPHA)
        self.panel_surface.fill((20, 20, 20, 180))

    def startup(self):
        sonido_temperaturas.play()

    def handle_events(self, events):
        super().handle_events(events)
        for event in events:
            if event.type == pygame.MOUSEBUTTONDOWN:
                if self.boton_reiniciar.collidepoint(event.pos):
                    self.done = True
                    self.next_state = "INICIO"
                if self.boton_salir.collidepoint(event.pos):
                    self.quit = True

    def draw(self, surface):
        surface.blit(fondo_img, (0, 0))
        draw_text_with_shadow(self.razon, FUENTE_TITULO, COLOR_AMARILLO,
                              ANCHO_PANTALLA/2 - FUENTE_TITULO.size(self.razon)[0]/2, 100)
        draw_text_with_shadow(f"Score Final: {self.score_final}", FUENTE_GRANDE, COLOR_BLANCO,
                              ANCHO_PANTALLA/2 - FUENTE_GRANDE.size(f"Score Final: {self.score_final}")[0]/2, 250)
        draw_text_with_shadow(f"High Score: {high_score}", FUENTE_NORMAL, COLOR_AMARILLO,
                              ANCHO_PANTALLA/2 - FUENTE_NORMAL.size(f"High Score: {high_score}")[0]/2, 330)

        # Panel de temperaturas rediseñado para mostrar el resultado del análisis
        surface.blit(self.panel_surface, self.panel_temp_rect.topleft)
        draw_text_with_shadow("Resultado de Medición", FUENTE_NORMAL, COLOR_BLANCO, self.panel_temp_rect.centerx -
                              FUENTE_NORMAL.size("Resultado de Medición")[0]/2, self.panel_temp_rect.top + 40)

        if "Promedio" in self.resultado_temp:
            draw_text_with_shadow(self.resultado_temp, FUENTE_GRANDE, COLOR_AMARILLO, self.panel_temp_rect.centerx -
                                  FUENTE_GRANDE.size(self.resultado_temp)[0]/2, self.panel_temp_rect.centery - 40)
            draw_text_with_shadow("¡Medición precisa!", FUENTE_PEQUENA, COLOR_BLANCO, self.panel_temp_rect.centerx -
                                  FUENTE_PEQUENA.size("¡Medición precisa!")[0]/2, self.panel_temp_rect.centery + 40)
        else:  # Pocos datos
            draw_text_with_shadow(self.resultado_temp, FUENTE_GRANDE, COLOR_ROJO, self.panel_temp_rect.centerx -
                                  FUENTE_GRANDE.size(self.resultado_temp)[0]/2, self.panel_temp_rect.centery - 40)
            draw_text_with_shadow("No se pudieron obtener suficientes datos", FUENTE_PEQUENA, COLOR_BLANCO, self.panel_temp_rect.centerx -
                                  FUENTE_PEQUENA.size("No se pudieron obtener suficientes datos")[0]/2, self.panel_temp_rect.centery + 40)

        pygame.draw.rect(surface, COLOR_AMARILLO,
                         self.boton_reiniciar, border_radius=20)
        texto_boton = FUENTE_NORMAL.render("Jugar de Nuevo", True, COLOR_ROJO)
        surface.blit(texto_boton, (self.boton_reiniciar.centerx - texto_boton.get_width() /
                     2, self.boton_reiniciar.centery - texto_boton.get_height()/2))

        pygame.draw.rect(surface, COLOR_ROJO,
                         self.boton_salir, border_radius=20)
        draw_text_with_shadow("Salir", FUENTE_NORMAL, COLOR_BLANCO, self.boton_salir.centerx -
                              FUENTE_NORMAL.size("Salir")[0]/2, self.boton_salir.centery - FUENTE_NORMAL.size("Salir")[1]/2)


class StateMachine:
    def __init__(self):
        self.states = {
            "INICIO": InicioState(),
            # "JUEGO" se creará dinámicamente
            "GAMEOVER": GameOverState()
        }
        self.current_state_name = "INICIO"
        self.current_state = self.states[self.current_state_name]

    def run(self):
        while not self.current_state.quit:
            events = pygame.event.get()
            self.current_state.handle_events(events)
            self.current_state.update()
            self.current_state.draw(PANTALLA)
            pygame.display.flip()

            if self.current_state.done:
                self.flip_state()

            reloj.tick(60)

    def flip_state(self):
        previous_state = self.current_state_name
        self.current_state_name = self.current_state.next_state
        self.current_state.done = False
        # Si el estado es JUEGO, crea una nueva instancia para reiniciar todo
        if self.current_state_name == "JUEGO":
            self.current_state = JuegoState()
            self.states["JUEGO"] = self.current_state
        else:
            self.current_state = self.states[self.current_state_name]
        # Si el nuevo estado tiene un método startup, lo llamamos (después de asignarlo)
        if hasattr(self.current_state, 'startup'):
            self.current_state.startup()


# --- SALIDA DEL PROGRAMA ---
bucle_juego = type('obj', (object,), {
                   'juego_actual': None, 'start_time_ref': 0})()

game_over_state = GameOverState()  # Instancia para pasar datos

sm = StateMachine()
sm.states["GAMEOVER"] = game_over_state
sm.run()

if arduino:
    arduino.close()
pygame.quit()
