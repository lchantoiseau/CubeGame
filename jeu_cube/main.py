import pygame
import sys
import random
import math
import time
import os

pygame.init()
pygame.mixer.init()

# Assets helper (use file paths relative to this script)
BASE_DIR = os.path.dirname(__file__)
ASSETS_DIR = os.path.join(BASE_DIR, "assets")
def asset_path(name):
    return os.path.join(ASSETS_DIR, name)

# =====================
# ÉCRAN
# =====================
screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
WIDTH, HEIGHT = screen.get_size()
pygame.display.set_caption("Cube Game v0.0.7")
clock = pygame.time.Clock()

pygame.mouse.set_visible(True)

# =====================
# COULEURS
# =====================
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
DARK = (20, 20, 30)
BLUE = (80, 160, 255)
RED = (220, 60, 60)
GRAY = (160, 160, 160)
YELLOW = (255, 220, 120)
ORANGE = (255, 140, 0)

# =====================
# AUDIO
# =====================
def load_sound(path):
    # accept either a filename (relative to assets/) or an absolute path
    p = path if os.path.isabs(path) else asset_path(path)
    try:
        return pygame.mixer.Sound(p) if os.path.exists(p) else None
    except Exception:
        return None

# load sounds from the assets folder (robust to cwd)
shoot_sound = load_sound("gun-shot.mp3")
hit_sound = load_sound("hit.wav")
death_sound = load_sound("death.wav")

# fallback candidates for common sound filenames/formats
def _find_fallback(candidates):
    for c in candidates:
        s = load_sound(c)
        if s:
            return s
    return None

if shoot_sound is None:
    shoot_sound = _find_fallback(["shoot.wav", "shoot.mp3", "gun-shot.wav", "gun-shot.ogg"])
if hit_sound is None:
    hit_sound = _find_fallback(["hit.wav", "hit.mp3", "hit.ogg"])
if death_sound is None:
    death_sound = _find_fallback(["death.wav", "death.mp3", "death.ogg"])

music_file = asset_path("sic.mp3")
if os.path.exists(music_file):
    try:
        pygame.mixer.music.load(music_file)
        pygame.mixer.music.set_volume(0.4)
        pygame.mixer.music.play(-1)
    except Exception:
        pass

# =====================
# SETTINGS (persistés)
# =====================
import json

SETTINGS_FILE = "settings.json"
default_keybindings = {
    "up": pygame.K_z,
    "down": pygame.K_s,
    "left": pygame.K_q,
    "right": pygame.K_d,
    "shoot": pygame.K_SPACE,
    "pause": pygame.K_p,
}

settings = {
    "music_volume": 0.4,
    "sfx_volume": 0.8,
    "fullscreen": True,
    "keybindings": default_keybindings.copy(),
}

def load_settings():
    global settings, screen, WIDTH, HEIGHT
    if os.path.exists(SETTINGS_FILE):
        try:
            with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
                s = json.load(f)
                settings.update(s)
        except Exception:
            pass
    # apply volumes
    if pygame.mixer.music.get_busy():
        pygame.mixer.music.set_volume(settings.get("music_volume", 0.4))
    for snd in (shoot_sound, hit_sound, death_sound):
        if snd:
            snd.set_volume(settings.get("sfx_volume", 0.8))
    # apply fullscreen
    if settings.get("fullscreen", True):
        screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
    else:
        screen = pygame.display.set_mode((800, 600))
    WIDTH, HEIGHT = screen.get_size()

def save_settings():
    try:
        with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
            json.dump(settings, f)
    except Exception:
        pass

load_settings()

# =====================
# POLICES
# =====================
title_font = pygame.font.SysFont(None, 90)
font = pygame.font.SysFont(None, 36)
button_font = pygame.font.SysFont(None, 40)
small_font = pygame.font.SysFont(None, 26)

# HUD layout
HUD_X = 20
HUD_Y = 20
HUD_SPACING = 40

# =====================
# JOUEUR
# =====================
PLAYER_SIZE = 25
PLAYER_SPEED = 5
MAX_HP = 3
player_hp = MAX_HP
player_pos = pygame.Vector2(WIDTH // 2, HEIGHT // 2)

player_invincible = False
invincible_start = 0
INVINCIBLE_TIME = 1.2
player_hit_flash = 0

# =====================
# BALLES
# =====================
BULLET_SPEED = 14
bullets = []

# Enemy bullets (projectiles fired by shooter enemies)
enemy_bullets = []
# Player grenades
grenades = []  # dict: {pos, vel, start, explode_at}
explosions = []  # dict: {pos, r, ttl, max_r}

# Grenade tuning
GRENADE_COOLDOWN = 10.0
GRENADE_FUSE = 2.2
GRENADE_SPEED = 10.0
GRENADE_MAX_DIST = 360
GRENADE_RADIUS = 90
GRENADE_DAMAGE = 1
last_grenade_time = time.time() - GRENADE_COOLDOWN
# =====================
# ENNEMIS
# =====================
ENEMY_SIZE = 25
ENEMY_SPEED = 2
MIN_SPAWN_DISTANCE = 200
# Enemies now use a dict structure: {'rect': Rect, 'type': str, 'hp': int, 'speed': float, 'is_shooter': bool}
enemies = []
# Shooter enemies meta and their bullets
shooter_enemies = []  # list of dicts: {'enemy': enemy_dict, 'last_shot': float, 'rof': float}
enemy_bullets = []

# Shooter tuning: rare spawn, slow fire rate
SHOOTER_CHANCE = 0.08  # 8% chance per spawned enemy to be a shooter
SHOOTER_ROF = 2.5      # seconds between shots
SHOOTER_BULLET_SPEED = 6
SHOOTER_DETECTION_RADIUS = 500

# Additional enemy types
TANK_SIZE = 44
TANK_HP = 3
TANK_SPEED = 1.2
FAST_SIZE = 16
FAST_SPEED = 6.0
EXPLODER_SIZE = 24
EXPLODER_HP = 1
EXPLODER_RADIUS = 80

# Probabilities for extra types (per spawn)
TANK_CHANCE = 0.06
FAST_CHANCE = 0.12
EXPLODER_CHANCE = 0.10

# =====================
# EFFETS
# =====================
particles = []
shoot_flashes = []
hit_marks = []  # petits cercles d'impact
collision_flashes = []  # flashes pour lisibilité collisions
confirmations = []  # messages courts (ttl frames) pour retours visuels

# Notify about missing audio assets so it's visible in-game (helps debugging)
missing = []
# helper to report missing vs present-but-not-loadable
def _report_asset(fname, loaded_var):
    p = asset_path(fname)
    if os.path.exists(p):
        if loaded_var is None:
            return f"{fname} (présent mais non pris en charge)"
        return None
    else:
        return f"{fname} (manquant)"

for fn, var in [("gun-shot.mp3", shoot_sound), ("hit.wav", hit_sound), ("death.wav", death_sound)]:
    r = _report_asset(fn, var)
    if r:
        missing.append(r)

# music
if not os.path.exists(music_file):
    missing.append("sic.mp3 (manquant)")

if missing:
    confirmations.append({"text": "Audio: " + ", ".join(missing), "ttl": 300})

# =====================
# FOND ANIMÉ
# =====================
background_particles = [
    [random.randint(0, WIDTH), random.randint(0, HEIGHT), random.randint(1, 3)]
    for _ in range(120)
]

# =====================
# JEU
# =====================
score = 0
best_score = 0
wave = 1
MAX_WAVES = float('inf')  # Infinite waves
in_menu = True
menu_state = "main"
paused = False
pause_show_options = False
# Spawn manager (groups + delays between waves)
spawning = False
spawn_remaining = 0
spawn_group_size = 3
spawn_group_interval = 0.6  # seconds between groups
spawn_delay_between_waves = 2.0  # seconds delay before starting next wave
spawn_next_group_at = 0
wave_msg_ttl = 0.0
wave_msg_text = ""



# =====================
# ARMES
# =====================
# weapon ids: 1 = Pistolet (default, single shot), 2 = MG (mitraillette, automatic), 3 = Laser
weapons = {
    1: {"name": "Pistolet", "auto": False, "rof": 0.0},
    2: {"name": "Mitraillette", "auto": True, "rof": 0.08},
    3: {"name": "Laser", "auto": True, "rof": 0.0, "duration": 2.0, "cooldown": 15.0},
}
current_weapon = 1
is_shooting = False
last_shot_time = 0.0

# Laser weapon state
laser_active = False
laser_start_time = 0.0
laser_targets = []  # list of hit enemies during laser duration
laser_last_deactivate = 0.0  # time when laser finished/was deactivated

def set_weapon(wid):
    global current_weapon
    if wid in weapons:
        current_weapon = wid
        confirmations.append({"text": f"Arme: {weapons[wid]['name']}", "ttl": 120})

# =====================
# BOUTONS
# =====================
BTN_W, BTN_H = 260, 60
BTN_X = WIDTH // 2 - BTN_W // 2

btn_play = pygame.Rect(BTN_X, HEIGHT//2 - 40, BTN_W, BTN_H)
btn_options = pygame.Rect(BTN_X, HEIGHT//2 + 40, BTN_W, BTN_H)
btn_quit = pygame.Rect(BTN_X, HEIGHT//2 + 120, BTN_W, BTN_H)
btn_back = pygame.Rect(40, HEIGHT - 80, 180, 50)
# Pause buttons
pause_btn_w = 360
pause_btn_h = 60
pause_btn_x = WIDTH // 2 - pause_btn_w // 2
btn_resume = pygame.Rect(pause_btn_x, HEIGHT//2 - 100, pause_btn_w, pause_btn_h)
btn_pause_options = pygame.Rect(pause_btn_x, HEIGHT//2 - 20, pause_btn_w, pause_btn_h)
btn_pause_menu = pygame.Rect(pause_btn_x, HEIGHT//2 + 60, pause_btn_w, pause_btn_h)
btn_pause_quit = pygame.Rect(pause_btn_x, HEIGHT//2 + 140, pause_btn_w, pause_btn_h)

# Options UI rects (updated by update_layout)
vol_music_minus = pygame.Rect(0,0,40,40)
vol_music_plus = pygame.Rect(0,0,40,40)
vol_sfx_minus = pygame.Rect(0,0,40,40)
vol_sfx_plus = pygame.Rect(0,0,40,40)
fullscreen_toggle = pygame.Rect(0,0,260,50)
controls_button = pygame.Rect(0,0,260,50)

waiting_for_key = None
options_page = "main"  # or 'controls'

# =====================
# FONCTIONS
# =====================
def draw_button(rect, text):
    mouse = pygame.mouse.get_pos()
    color = (200, 200, 200) if rect.collidepoint(mouse) else (150, 150, 150)
    pygame.draw.rect(screen, color, rect, border_radius=10)
    pygame.draw.rect(screen, (50, 50, 50), rect, 2, border_radius=10)

    txt = button_font.render(text, True, (20, 20, 20))
    screen.blit(txt, (rect.centerx - txt.get_width()//2,
                      rect.centery - txt.get_height()//2))

def draw_menu():
    screen.fill(DARK)
    title = title_font.render("CUBE GAME", True, WHITE)
    screen.blit(title, (WIDTH//2 - title.get_width()//2, 120))

    draw_button(btn_play, "Nouvelle partie")
    draw_button(btn_options, "Options")
    draw_button(btn_quit, "Quitter")

    s = font.render(f"Meilleur score : {best_score}", True, WHITE)
    screen.blit(s, (WIDTH//2 - s.get_width()//2, HEIGHT//2 + 200))

def draw_pause_menu():
    # overlay
    overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    overlay.fill((10, 10, 15, 180))
    screen.blit(overlay, (0, 0))
    title = title_font.render("PAUSE", True, WHITE)
    screen.blit(title, (WIDTH//2 - title.get_width()//2, 120))

    draw_button(btn_resume, "Reprendre")
    draw_button(btn_pause_options, "Options")
    draw_button(btn_pause_menu, "Menu principal")
    draw_button(btn_pause_quit, "Quitter")

def update_layout():
    global BTN_X, btn_play, btn_options, btn_quit, btn_back
    global pause_btn_x, btn_resume, btn_pause_options, btn_pause_menu, btn_pause_quit
    global vol_music_minus, vol_music_plus, vol_sfx_minus, vol_sfx_plus, fullscreen_toggle, controls_button
    BTN_X = WIDTH // 2 - BTN_W // 2
    btn_play = pygame.Rect(BTN_X, HEIGHT//2 - 40, BTN_W, BTN_H)
    btn_options = pygame.Rect(BTN_X, HEIGHT//2 + 40, BTN_W, BTN_H)
    btn_quit = pygame.Rect(BTN_X, HEIGHT//2 + 120, BTN_W, BTN_H)
    btn_back = pygame.Rect(40, HEIGHT - 80, 180, 50)
    pause_btn_x = WIDTH // 2 - pause_btn_w // 2
    btn_resume = pygame.Rect(pause_btn_x, HEIGHT//2 - 100, pause_btn_w, pause_btn_h)
    btn_pause_options = pygame.Rect(pause_btn_x, HEIGHT//2 - 20, pause_btn_w, pause_btn_h)
    btn_pause_menu = pygame.Rect(pause_btn_x, HEIGHT//2 + 60, pause_btn_w, pause_btn_h)
    btn_pause_quit = pygame.Rect(pause_btn_x, HEIGHT//2 + 140, pause_btn_w, pause_btn_h)
    # align +/- buttons near the bar and avoid overlap
    vol_music_minus = pygame.Rect(WIDTH//2 - 92, 160, 40, 40)
    vol_music_plus = pygame.Rect(WIDTH//2 + 232, 160, 40, 40)
    vol_sfx_minus = pygame.Rect(WIDTH//2 - 92, 230, 40, 40)
    vol_sfx_plus = pygame.Rect(WIDTH//2 + 232, 230, 40, 40)
    fullscreen_toggle = pygame.Rect(WIDTH//2 - 130, 300, 260, 50)
    controls_button = pygame.Rect(WIDTH//2 - 160, 380, 320, 50)

    # control rects mapping for controls menu
    global control_rects
    control_rects = {"up":None, "down":None, "left":None, "right":None, "shoot":None, "pause":None}

# call once to set positions
update_layout()

def draw_options_menu(origin="main"):
    screen.fill(DARK)
    title = title_font.render("OPTIONS", True, WHITE)
    screen.blit(title, (WIDTH//2 - title.get_width()//2, 80))

    # Music volume
    screen.blit(font.render("Musique", True, WHITE), (WIDTH//2 - 300, 168))
    # draw a bar between minus and plus
    bar_x = vol_music_minus.right + 8
    bar_w = vol_music_plus.left - (vol_music_minus.right + 16)
    bar_rect = pygame.Rect(bar_x, vol_music_minus.y, max(60, bar_w), vol_music_minus.h)
    pygame.draw.rect(screen, (100,100,100), bar_rect, border_radius=6)
    draw_button(vol_music_minus, "-")
    draw_button(vol_music_plus, "+")
    mv = settings.get("music_volume", 0.4)
    screen.blit(font.render(f"{int(mv*100)}%", True, WHITE), (bar_rect.centerx - 20, bar_rect.y + 6))

    # SFX volume
    screen.blit(font.render("Sons (SFX)", True, WHITE), (WIDTH//2 - 300, 238))
    bar_x2 = vol_sfx_minus.right + 8
    bar_w2 = vol_sfx_plus.left - (vol_sfx_minus.right + 16)
    bar_rect2 = pygame.Rect(bar_x2, vol_sfx_minus.y, max(60, bar_w2), vol_sfx_minus.h)
    pygame.draw.rect(screen, (100,100,100), bar_rect2, border_radius=6)
    draw_button(vol_sfx_minus, "-")
    draw_button(vol_sfx_plus, "+")
    sv = settings.get("sfx_volume", 0.8)
    screen.blit(font.render(f"{int(sv*100)}%", True, WHITE), (bar_rect2.centerx - 20, bar_rect2.y + 6))

    # Fullscreen
    txt = "Plein écran : ON" if settings.get("fullscreen", True) else "Plein écran : OFF"
    pygame.draw.rect(screen, (120,120,120), fullscreen_toggle, border_radius=8)
    t = font.render(txt, True, WHITE)
    screen.blit(t, (fullscreen_toggle.centerx - t.get_width()//2, fullscreen_toggle.centery - t.get_height()//2))

    # Controls button (shorter label to avoid overflow)
    draw_button(controls_button, "Touches")

    draw_button(btn_back, "Retour")
    # Waiting for key overlay
    if waiting_for_key:
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((0,0,0,180))
        screen.blit(overlay, (0,0))
        t = title_font.render("Appuyez sur une touche...", True, WHITE)
        screen.blit(t, (WIDTH//2 - t.get_width()//2, HEIGHT//2 - t.get_height()//2))

def draw_controls_menu():
    screen.fill(DARK)
    title = title_font.render("CONTROLS", True, WHITE)
    screen.blit(title, (WIDTH//2 - title.get_width()//2, 60))

    kb = settings.get("keybindings", {})
    actions = ["up","down","left","right","shoot","pause"]
    y = 160
    for a in actions:
        label = a.upper()
        keyname = pygame.key.name(kb.get(a, 0))
        r = pygame.Rect(WIDTH//2 - 260, y, 520, 48)
        pygame.draw.rect(screen, (80,80,80), r, border_radius=8)
        screen.blit(font.render(label, True, WHITE), (r.x+12, r.y+12))
        krect = pygame.Rect(r.right - 140, r.y+6, 120, 36)
        pygame.draw.rect(screen, (150,150,150), krect, border_radius=6)
        screen.blit(font.render(keyname, True, (20,20,20)), (krect.centerx - font.size(keyname)[0]//2, krect.centery - font.size(keyname)[1]//2))
        # store clickable area in a dict on the rect so event handling can pick it up
        control_rects[a] = krect
        y += 72

    draw_button(btn_back, "Retour")
    if waiting_for_key:
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((0,0,0,180))
        screen.blit(overlay, (0,0))
        t = title_font.render("Appuyez sur une touche...", True, WHITE)
        screen.blit(t, (WIDTH//2 - t.get_width()//2, HEIGHT//2 - t.get_height()//2))

def get_binding_name(b):
    if isinstance(b, int) and b < 0:
        # mouse buttons use negative encoding: -1 left, -2 middle, -3 right
        m = -b
        names = {1: "Mouse L", 2: "Mouse M", 3: "Mouse R", 4: "Mouse 4", 5: "Mouse 5"}
        return names.get(m, f"Mouse {m}")
    try:
        return pygame.key.name(b)
    except Exception:
        return str(b)


def spawn_enemies(amount):
    # legacy: spawn all at once (kept for compatibility) — spawn basic enemies
    enemies.clear()
    for _ in range(amount):
        while True:
            x = random.randint(0, WIDTH - ENEMY_SIZE)
            y = random.randint(0, HEIGHT - ENEMY_SIZE)
            r = pygame.Rect(x, y, ENEMY_SIZE, ENEMY_SIZE)
            if pygame.Vector2(r.center).distance_to(player_pos) > MIN_SPAWN_DISTANCE:
                enemy = {"rect": r, "pos": pygame.Vector2(r.center), "type": "basic", "hp": 1, "speed": ENEMY_SPEED, "is_shooter": False}
                enemies.append(enemy)
                break

def schedule_spawn(amount, delay=None, group_size=None):
    """Schedule a wave spawn: will spawn `amount` enemies in groups after `delay` seconds."""
    global spawning, spawn_remaining, spawn_group_size, spawn_next_group_at, wave_msg_ttl, wave_msg_text
    if delay is None:
        delay = spawn_delay_between_waves
    if group_size is None:
        group_size = spawn_group_size
    spawn_remaining = amount
    spawn_group_size = group_size
    spawning = True
    spawn_next_group_at = time.time() + delay
    wave_msg_text = f"Vague {wave}"
    wave_msg_ttl = 2.0

def spawn_group(n):
    """Spawn up to n enemies immediately (used by the group spawner)."""
    spawned = 0
    for _ in range(n):
        attempts = 0
        while attempts < 300:
            # choose a type
            rroll = random.random()
            if rroll < TANK_CHANCE:
                size = TANK_SIZE
                etype = "tank"
                hp = TANK_HP
                speed = TANK_SPEED
            elif rroll < TANK_CHANCE + FAST_CHANCE:
                size = FAST_SIZE
                etype = "fast"
                hp = 1
                speed = FAST_SPEED
            elif rroll < TANK_CHANCE + FAST_CHANCE + EXPLODER_CHANCE:
                size = EXPLODER_SIZE
                etype = "exploder"
                hp = EXPLODER_HP
                speed = ENEMY_SPEED
            else:
                size = ENEMY_SIZE
                etype = "basic"
                hp = 1
                speed = ENEMY_SPEED

            x = random.randint(0, WIDTH - size)
            y = random.randint(0, HEIGHT - size)

            r = pygame.Rect(x, y, size, size)

            if pygame.Vector2(r.center).distance_to(player_pos) > MIN_SPAWN_DISTANCE:
                enemy = {"rect": r, "pos": pygame.Vector2(r.center), "type": etype, "hp": hp, "speed": speed, "is_shooter": False}
                enemies.append(enemy)
                spawned += 1
                # small chance to make this enemy a shooter (rare)
                if random.random() < SHOOTER_CHANCE:
                    enemy["is_shooter"] = True
                    shooter_enemies.append({"enemy": enemy, "last_shot": time.time(), "rof": SHOOTER_ROF})
                break
            attempts += 1
    return spawned

def separate_enemies(max_iters=2):
    """Resolve enemy-enemy overlaps by shifting them apart along the smallest overlap axis.
    Runs up to `max_iters` passes to reduce chaining overlaps."""
    for _ in range(max_iters):
        moved = False
        for i in range(len(enemies)):
            for j in range(i+1, len(enemies)):
                e1 = enemies[i]["rect"]
                e2 = enemies[j]["rect"]
                if e1.colliderect(e2):
                    dx = e1.centerx - e2.centerx
                    dy = e1.centery - e2.centery
                    # avoid zero vector
                    if dx == 0 and dy == 0:
                        dx = random.uniform(-1, 1)
                        dy = random.uniform(-1, 1)
                    if abs(dx) > abs(dy):
                        overlap = (e1.w/2 + e2.w/2) - abs(dx)
                        if overlap > 0:
                            shift = math.ceil(overlap / 2)
                            sign = 1 if dx >= 0 else -1
                            e1.move_ip(sign * shift, 0)
                            e2.move_ip(-sign * shift, 0)
                            moved = True
                    else:
                        overlap = (e1.h/2 + e2.h/2) - abs(dy)
                        if overlap > 0:
                            shift = math.ceil(overlap / 2)
                            sign = 1 if dy >= 0 else -1
                            e1.move_ip(0, sign * shift)
                            e2.move_ip(0, -sign * shift)
                            moved = True
                    # clamp to screen
                    e1.x = max(0, min(e1.x, WIDTH - e1.w))
                    e1.y = max(0, min(e1.y, HEIGHT - e1.h))
                    e2.x = max(0, min(e2.x, WIDTH - e2.w))
                    e2.y = max(0, min(e2.y, HEIGHT - e2.h))
        if not moved:
            break
    # ensure floating positions follow the rects after separation
    for e in enemies:
        e["pos"] = pygame.Vector2(e.get("rect").center)

def reset_game():
    global score, wave, player_hp, player_invincible, last_grenade_time, laser_active, laser_last_deactivate
    bullets.clear()
    particles.clear()
    enemy_bullets.clear()
    shooter_enemies.clear()
    grenades.clear()
    explosions.clear()
    last_grenade_time = time.time() - GRENADE_COOLDOWN
    laser_active = False
    laser_last_deactivate = 0.0
    score = 0
    wave = 1
    player_hp = MAX_HP
    player_invincible = False
    player_pos.update(WIDTH//2, HEIGHT//2)
    enemies.clear()
    schedule_spawn(5, delay=0.4)

def shoot(mouse_pos):
    center = pygame.Vector2(player_pos.x + PLAYER_SIZE//2,
                            player_pos.y + PLAYER_SIZE//2)
    d = mouse_pos - center
    if d.length() == 0:
        return
    bullets.append({"pos": center.copy(), "dir": d.normalize()})
    shoot_flashes.append([center.copy(), 6])
    if shoot_sound: shoot_sound.play()

def add_particles(pos, color):
    # Accepte `pos` comme tuple ou Vector2
    pos = pygame.Vector2(pos)
    for _ in range(14):
        angle = random.uniform(0, math.pi*2)
        speed = random.uniform(2, 5)
        particles.append([pos.copy(),
                          pygame.Vector2(math.cos(angle), math.sin(angle)) * speed,
                          20, color])

def laser_activate():
    """Activate the laser weapon."""
    global laser_active, laser_start_time, laser_targets, laser_last_deactivate
    now = time.time()
    laser_cooldown = weapons[3]["cooldown"]
    
    # Check if laser is on cooldown
    if now - laser_last_deactivate < laser_cooldown:
        return
    
    laser_active = True
    laser_start_time = now
    laser_targets = []

# =====================
# BOUCLE PRINCIPALE
# =====================
while True:
    clock.tick(60)
    dt = clock.get_time() / 1000.0

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            pygame.quit(); sys.exit()
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            pygame.quit(); sys.exit()
        # if waiting for a key binding, allow mouse buttons too
        if event.type == pygame.MOUSEBUTTONDOWN and waiting_for_key is not None:
            settings.setdefault("keybindings", {})[waiting_for_key] = -event.button
            save_settings()
            confirmations.append({"text": f"{waiting_for_key.upper()} => {get_binding_name(-event.button)}", "ttl": 90})
            waiting_for_key = None
            continue
        if event.type == pygame.KEYDOWN:
            # Escape handled above
            if waiting_for_key is not None:
                # assign key
                settings.setdefault("keybindings", {})[waiting_for_key] = event.key
                save_settings()
                confirmations.append({"text": f"{waiting_for_key.upper()} => {get_binding_name(event.key)}", "ttl": 90})
                waiting_for_key = None
            else:
                # Weapon selection (1 = Pistolet, 2 = Mitraillette, 3 = Laser)
                if event.key == pygame.K_1:
                    set_weapon(1)
                elif event.key == pygame.K_2:
                    set_weapon(2)
                elif event.key == pygame.K_3:
                    set_weapon(3)
                # Laser weapon activation (.)
                if event.key == pygame.K_PERIOD and not in_menu and not paused and current_weapon == 3:
                    laser_activate()
                # Grenade test key (E)
                if event.key == pygame.K_e and not in_menu and not paused:
                    now = time.time()
                    cd = now - last_grenade_time
                    if cd >= GRENADE_COOLDOWN:
                        center = pygame.Vector2(player_pos.x + PLAYER_SIZE//2,
                                                player_pos.y + PLAYER_SIZE//2)
                        d = pygame.Vector2(pygame.mouse.get_pos()) - center
                        if d.length() == 0:
                            d = pygame.Vector2(1, 0)
                        vel = d.normalize() * GRENADE_SPEED
                        grenades.append({"pos": center.copy(), "vel": vel, "start": center.copy(), "explode_at": now + GRENADE_FUSE})
                        last_grenade_time = now
                        confirmations.append({"text": "Grenade lancée !", "ttl": 120})
                    else:
                        left = int(math.ceil(GRENADE_COOLDOWN - cd))
                        confirmations.append({"text": f"Grenade dispo dans {left}s", "ttl": 90})
                # pause key from settings
                if event.key == settings.get("keybindings", {}).get("pause", pygame.K_p) and not in_menu:
                    paused = not paused
                    if paused:
                        is_shooting = False
                # shoot key
                sk = settings.get("keybindings", {}).get("shoot", pygame.K_SPACE)
                if event.key == sk and not in_menu and not paused:
                    # automatic weapons: start firing while key held
                    if weapons[current_weapon]["auto"]:
                        is_shooting = True
                        # immediate shot attempt handled by update loop
                    else:
                        shoot(pygame.Vector2(pygame.mouse.get_pos()))

        if event.type == pygame.KEYUP:
            # stop automatic firing when shoot key is released
            sk = settings.get("keybindings", {}).get("shoot", pygame.K_SPACE)
            if event.key == sk:
                is_shooting = False

        if in_menu:
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if btn_play.collidepoint(event.pos):
                    reset_game()
                    in_menu = False
                    paused = False
                elif btn_quit.collidepoint(event.pos):
                    pygame.quit(); sys.exit()
                elif btn_options.collidepoint(event.pos):
                    menu_state = "options"
                    options_page = "main"
                elif menu_state == "options" and event.type == pygame.MOUSEBUTTONDOWN and btn_back.collidepoint(event.pos):
                    if options_page == "controls":
                        options_page = "main"
                    else:
                        menu_state = "main"
                        options_page = "main"
                # interactions when in the options submenu (main menu)
                if menu_state == "options" and options_page == "main":
                    if vol_music_minus.collidepoint(event.pos):
                        settings["music_volume"] = max(0.0, settings.get("music_volume",0.4)-0.1)
                        if pygame.mixer.music.get_busy(): pygame.mixer.music.set_volume(settings["music_volume"])
                        save_settings()
                    elif vol_music_plus.collidepoint(event.pos):
                        settings["music_volume"] = min(1.0, settings.get("music_volume",0.4)+0.1)
                        if pygame.mixer.music.get_busy(): pygame.mixer.music.set_volume(settings["music_volume"])
                        save_settings()
                    elif vol_sfx_minus.collidepoint(event.pos):
                        settings["sfx_volume"] = max(0.0, settings.get("sfx_volume",0.8)-0.1)
                        for snd in (shoot_sound, hit_sound, death_sound):
                            if snd: snd.set_volume(settings["sfx_volume"])
                        save_settings()
                    elif vol_sfx_plus.collidepoint(event.pos):
                        settings["sfx_volume"] = min(1.0, settings.get("sfx_volume",0.8)+0.1)
                        for snd in (shoot_sound, hit_sound, death_sound):
                            if snd: snd.set_volume(settings["sfx_volume"])
                        save_settings()
                    elif fullscreen_toggle.collidepoint(event.pos):
                        settings["fullscreen"] = not settings.get("fullscreen", True)
                        save_settings()
                        if settings["fullscreen"]:
                            screen = pygame.display.set_mode((0,0), pygame.FULLSCREEN)
                        else:
                            screen = pygame.display.set_mode((800,600))
                        WIDTH, HEIGHT = screen.get_size()
                        update_layout()
                    elif controls_button.collidepoint(event.pos):
                        options_page = "controls"
                elif menu_state == "options" and options_page == "controls":
                    for a, r in control_rects.items():
                        if r and r.collidepoint(event.pos):
                            waiting_for_key = a
                            break
        else:
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                # If paused, handle pause menu clicks
                if paused:
                    if pause_show_options:
                        if btn_back.collidepoint(event.pos):
                            pause_show_options = False
                            options_page = "main"
                    else:
                        if btn_resume.collidepoint(event.pos):
                            paused = False
                        elif btn_pause_options.collidepoint(event.pos):
                            pause_show_options = True
                            options_page = "main"
                        elif btn_pause_menu.collidepoint(event.pos):
                            # go to main menu
                            in_menu = True
                            paused = False
                            is_shooting = False
                        elif btn_pause_quit.collidepoint(event.pos):
                            pygame.quit(); sys.exit()
                # handle mouse buttons while not in the main menu
                else:
                    if event.type == pygame.MOUSEBUTTONDOWN:
                        # LEFT CLICK: shooting or pause menu interaction
                        if event.button == 1:
                            if paused:
                                if pause_show_options:
                                    if btn_back.collidepoint(event.pos):
                                        pause_show_options = False
                                        options_page = "main"
                                else:
                                    if btn_resume.collidepoint(event.pos):
                                        paused = False
                                    elif btn_pause_options.collidepoint(event.pos):
                                        pause_show_options = True
                                        options_page = "main"
                                    elif btn_pause_menu.collidepoint(event.pos):
                                        # go to main menu
                                        in_menu = True
                                        paused = False
                                        is_shooting = False
                                    elif btn_pause_quit.collidepoint(event.pos):
                                        pygame.quit(); sys.exit()
                            else:
                                # allow shoot binding to be mouse buttons too
                                sb = settings.get("keybindings", {}).get("shoot", pygame.K_SPACE)
                                is_mouse_shoot = False
                                if isinstance(sb, int) and sb < 0:
                                    if sb == -event.button:
                                        is_mouse_shoot = True
                                else:
                                    # default: left click shoots
                                    if event.button == 1:
                                        is_mouse_shoot = True

                                if is_mouse_shoot:
                                    if current_weapon == 3:
                                        # Laser weapon: activate on click
                                        laser_activate()
                                    elif weapons[current_weapon]["auto"]:
                                        is_shooting = True
                                    else:
                                        shoot(pygame.Vector2(pygame.mouse.get_pos()))

                        # RIGHT CLICK: throw grenade (special item)
                        elif event.button == 3:
                            if not paused and not in_menu:
                                now = time.time()
                                cd = now - last_grenade_time
                                if cd >= GRENADE_COOLDOWN:
                                    # throw grenade towards mouse position
                                    center = pygame.Vector2(player_pos.x + PLAYER_SIZE//2,
                                                            player_pos.y + PLAYER_SIZE//2)
                                    d = pygame.Vector2(pygame.mouse.get_pos()) - center
                                    if d.length() == 0:
                                        d = pygame.Vector2(1, 0)
                                    vel = d.normalize() * GRENADE_SPEED
                                    grenades.append({"pos": center.copy(), "vel": vel, "start": center.copy(), "explode_at": now + GRENADE_FUSE})
                                    last_grenade_time = now
                                    confirmations.append({"text": "Grenade lancée !", "ttl": 120})
                                else:
                                    left = int(math.ceil(GRENADE_COOLDOWN - cd))
                                    confirmations.append({"text": f"Grenade dispo dans {left}s", "ttl": 90})
            # options when pausing
            if not in_menu and pause_show_options and event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if options_page == "main":
                    if vol_music_minus.collidepoint(event.pos):
                        settings["music_volume"] = max(0.0, settings.get("music_volume",0.4)-0.1)
                        if pygame.mixer.music.get_busy(): pygame.mixer.music.set_volume(settings["music_volume"])
                        save_settings()
                    elif vol_music_plus.collidepoint(event.pos):
                        settings["music_volume"] = min(1.0, settings.get("music_volume",0.4)+0.1)
                        if pygame.mixer.music.get_busy(): pygame.mixer.music.set_volume(settings["music_volume"])
                        save_settings()
                    elif vol_sfx_minus.collidepoint(event.pos):
                        settings["sfx_volume"] = max(0.0, settings.get("sfx_volume",0.8)-0.1)
                        for snd in (shoot_sound, hit_sound, death_sound):
                            if snd: snd.set_volume(settings["sfx_volume"])
                        save_settings()
                    elif vol_sfx_plus.collidepoint(event.pos):
                        settings["sfx_volume"] = min(1.0, settings.get("sfx_volume",0.8)+0.1)
                        for snd in (shoot_sound, hit_sound, death_sound):
                            if snd: snd.set_volume(settings["sfx_volume"])
                        save_settings()
                    elif fullscreen_toggle.collidepoint(event.pos):
                        settings["fullscreen"] = not settings.get("fullscreen", True)
                        save_settings()
                        # apply immediately
                        if settings["fullscreen"]:
                            screen = pygame.display.set_mode((0,0), pygame.FULLSCREEN)
                        else:
                            screen = pygame.display.set_mode((800,600))
                        WIDTH, HEIGHT = screen.get_size()
                        update_layout()
                    elif controls_button.collidepoint(event.pos):
                        options_page = "controls"
                elif options_page == "controls":
                    for a, r in control_rects.items():
                        if r and r.collidepoint(event.pos):
                            waiting_for_key = a
                            break
        if event.type == pygame.MOUSEBUTTONUP:
            # stop shooting when mouse shoot button released
            sb = settings.get("keybindings", {}).get("shoot", pygame.K_SPACE)
            if isinstance(sb, int) and sb < 0:
                if sb == -event.button:
                    is_shooting = False
            else:
                if event.button == 1:
                    is_shooting = False
            # stop laser when mouse button released
            if current_weapon == 3 and event.button == 1:
                laser_active = False
                laser_last_deactivate = time.time()

    # =====================
    # FOND
    # =====================
    screen.fill(DARK)
    for p in background_particles:
        p[1] += p[2]
        if p[1] > HEIGHT:
            p[0] = random.randint(0, WIDTH)
            p[1] = 0
        pygame.draw.circle(screen, (40, 40, 60), (p[0], p[1]), p[2])

    if in_menu:
        if menu_state == "main":
            draw_menu()
        elif menu_state == "options":
            if options_page == "main":
                draw_options_menu(origin="main")
            else:
                draw_controls_menu()
    else:
        # MISE A JOUR (désactivée si pause)
        if not paused:
            # JOUEUR (utilise keybindings)
            keys = pygame.key.get_pressed()
            kb = settings.get("keybindings", {})
            up_k = kb.get("up", pygame.K_z)
            down_k = kb.get("down", pygame.K_s)
            left_k = kb.get("left", pygame.K_q)
            right_k = kb.get("right", pygame.K_d)
            if keys[up_k]: player_pos.y -= PLAYER_SPEED
            if keys[down_k]: player_pos.y += PLAYER_SPEED
            if keys[left_k]: player_pos.x -= PLAYER_SPEED
            if keys[right_k]: player_pos.x += PLAYER_SPEED

            player_rect = pygame.Rect(player_pos.x, player_pos.y,
                                      PLAYER_SIZE, PLAYER_SIZE)

            # ENNEMIS
            for enemy in enemies[:]:
                rect = enemy.get("rect")
                pos = enemy.setdefault("pos", pygame.Vector2(rect.center))
                d = pygame.Vector2(player_rect.center) - pos
                if d.length() != 0:
                    pos += d.normalize() * enemy.get("speed", ENEMY_SPEED)
                    rect.center = (int(pos.x), int(pos.y))

                # apply damage when touching the player
                if rect.colliderect(player_rect) and not player_invincible:
                    player_hp -= 1
                    player_invincible = True
                    invincible_start = time.time()
                    player_hit_flash = 10
                    add_particles(player_rect.center, RED)
                    # petit effect visuel 'hit'
                    hit_marks.append({"pos":pygame.Vector2(player_rect.center), "r":6, "alpha":200, "ttl":12, "color":RED})
                    collision_flashes.append({"p_rect":player_rect.copy(), "e_rect":rect.copy(), "ttl":18})
                    if hit_sound: hit_sound.play()

                # resolve overlap so enemies don't stay on top of the player
                if rect.colliderect(player_rect):
                    dx = rect.centerx - player_rect.centerx
                    dy = rect.centery - player_rect.centery
                    # avoid zero vector
                    if dx == 0 and dy == 0:
                        dx = random.uniform(-1, 1)
                        dy = random.uniform(-1, 1)
                    if abs(dx) > abs(dy):
                        overlap = (rect.w/2 + player_rect.w/2) - abs(dx)
                        if overlap > 0:
                            shift = math.ceil(overlap)
                            sign = 1 if dx >= 0 else -1
                            rect.move_ip(sign * shift, 0)
                    else:
                        overlap = (rect.h/2 + player_rect.h/2) - abs(dy)
                        if overlap > 0:
                            shift = math.ceil(overlap)
                            sign = 1 if dy >= 0 else -1
                            rect.move_ip(0, sign * shift)
                    # clamp to screen
                    rect.x = max(0, min(rect.x, WIDTH - rect.w))
                    rect.y = max(0, min(rect.y, HEIGHT - rect.h))
                    # sync float position
                    pos.update(rect.center)

            # Séparation ennemis-ennemis (résolution améliorée)
            separate_enemies()

            # Shooter enemies: occasional firing (low cadence)
            for s in shooter_enemies[:]:
                enemy_obj = s.get("enemy")
                if enemy_obj not in enemies:
                    shooter_enemies.remove(s)
                    continue
                r = enemy_obj["rect"]
                # fire only when player is within detection radius
                if time.time() - s.get("last_shot", 0) >= s.get("rof", SHOOTER_ROF):
                    if pygame.Vector2(r.center).distance_to(player_pos) <= SHOOTER_DETECTION_RADIUS:
                        d = pygame.Vector2(player_rect.center) - pygame.Vector2(r.center)
                        if d.length() != 0:
                            enemy_bullets.append({"pos": pygame.Vector2(r.center), "dir": d.normalize(), "speed": SHOOTER_BULLET_SPEED})
                            s["last_shot"] = time.time()

            # BALLES
            for b in bullets[:]:
                b["pos"] += b["dir"] * BULLET_SPEED
                if not screen.get_rect().collidepoint(b["pos"]):
                    bullets.remove(b)

            for b in bullets[:]:
                for e in enemies[:]:
                    rect = e.get("rect")
                    if rect.collidepoint(b["pos"]):
                        bullets.remove(b)
                        # damage enemy
                        e["hp"] -= 1
                        if e["hp"] <= 0:
                            # handle death
                            enemies.remove(e)
                            # if this enemy was a shooter, remove its meta entry
                            for s in shooter_enemies[:]:
                                if s.get("enemy") == e:
                                    shooter_enemies.remove(s)
                                    break
                            # if exploder, create explosion on death
                            if e.get("type") == "exploder":
                                explosions.append({"pos": pygame.Vector2(rect.center), "r": 6, "ttl": 18, "max_r": EXPLODER_RADIUS})
                                # damage nearby enemies
                                for ee in enemies[:]:
                                    if pygame.Vector2(ee.get("rect").center).distance_to(rect.center) <= EXPLODER_RADIUS:
                                        enemies.remove(ee)
                                        for s in shooter_enemies[:]:
                                            if s.get("enemy") == ee:
                                                shooter_enemies.remove(s)
                                                break
                                        score += 1
                                        add_particles(ee.get("rect").center, YELLOW)
                                        collision_flashes.append({"e_rect": ee.get("rect").copy(), "ttl": 18})
                                # damage player if inside radius
                                if pygame.Vector2(player_rect.center).distance_to(rect.center) <= EXPLODER_RADIUS and not player_invincible:
                                    player_hp -= 1
                                    player_invincible = True
                                    invincible_start = time.time()
                                    player_hit_flash = 12
                                    add_particles(player_rect.center, RED)
                                    collision_flashes.append({"p_rect": player_rect.copy(), "ttl": 18})
                                    if hit_sound: hit_sound.play()
                            score += 1
                            add_particles(b["pos"], YELLOW)
                            collision_flashes.append({"e_rect":rect.copy(), "ttl":12})
                            if hit_sound: hit_sound.play()
                        else:
                            # still alive: small hit feedback
                            add_particles(b["pos"], YELLOW)
                            collision_flashes.append({"e_rect": rect.copy(), "ttl": 8})
                        break

            # Enemy bullets update and collision with player
            for eb in enemy_bullets[:]:
                eb["pos"] += eb["dir"] * eb["speed"]
                if not screen.get_rect().collidepoint(eb["pos"]):
                    enemy_bullets.remove(eb)
                    continue
                if player_rect.collidepoint(eb["pos"]) and not player_invincible:
                    player_hp -= 1
                    player_invincible = True
                    invincible_start = time.time()
                    player_hit_flash = 10
                    add_particles(eb["pos"], RED)
                    collision_flashes.append({"p_rect": player_rect.copy(), "ttl": 12})
                    if hit_sound: hit_sound.play()
                    try:
                        enemy_bullets.remove(eb)
                    except ValueError:
                        pass
        else:
            # still need player_rect for drawing when paused
            player_rect = pygame.Rect(player_pos.x, player_pos.y,
                                      PLAYER_SIZE, PLAYER_SIZE)

        # PARTICULES
        for p in particles[:]:
            p[0] += p[1]
            p[2] -= 1
            if p[2] <= 0:
                particles.remove(p)

        # Grenades update: movement, collision, fuse, explosion
        for g in grenades[:]:
            prev = g["pos"].copy()
            g["pos"] += g["vel"]
            new = g["pos"]

            exploded = False
            # check collision with enemies along segment (prev -> new)
            for e in enemies[:]:
                rect = e.get("rect")
                if rect.collidepoint(new) or rect.clipline((int(prev.x), int(prev.y)), (int(new.x), int(new.y))):
                    # explode on contact
                    explosions.append({"pos": new.copy(), "r": 6, "ttl": 18, "max_r": GRENADE_RADIUS})
                    # damage enemies in radius
                    for ee in enemies[:]:
                        rect = ee.get("rect")
                        if pygame.Vector2(rect.center).distance_to(new) <= GRENADE_RADIUS:
                            # if the killed enemy is an exploder, make it explode (chain reaction)
                            if ee.get("type") == "exploder":
                                explosions.append({"pos": pygame.Vector2(rect.center), "r": 6, "ttl": 18, "max_r": EXPLODER_RADIUS})
                                # damage nearby enemies from that explosion
                                for eee in enemies[:]:
                                    if pygame.Vector2(eee.get("rect").center).distance_to(rect.center) <= EXPLODER_RADIUS:
                                        if eee in enemies:
                                            enemies.remove(eee)
                                            for s in shooter_enemies[:]:
                                                if s.get("enemy") == eee:
                                                    shooter_enemies.remove(s)
                                                    break
                                            score += 1
                                            add_particles(eee.get("rect").center, YELLOW)
                                            collision_flashes.append({"e_rect": eee.get("rect").copy(), "ttl": 18})
                                # damage player if inside exploder radius
                                if pygame.Vector2(player_rect.center).distance_to(rect.center) <= EXPLODER_RADIUS and not player_invincible:
                                    player_hp -= 1
                                    player_invincible = True
                                    invincible_start = time.time()
                                    player_hit_flash = 12
                                    add_particles(player_rect.center, RED)
                                    collision_flashes.append({"p_rect": player_rect.copy(), "ttl": 18})
                                    if hit_sound: hit_sound.play()
                            # now remove the enemy hit by grenade itself
                            if ee in enemies:
                                enemies.remove(ee)
                                for s in shooter_enemies[:]:
                                    if s.get("enemy") == ee:
                                        shooter_enemies.remove(s)
                                        break
                                score += 1
                                add_particles(rect.center, YELLOW)
                                collision_flashes.append({"e_rect": rect.copy(), "ttl": 18})
                    # damage player if inside radius
                    if pygame.Vector2(player_rect.center).distance_to(new) <= GRENADE_RADIUS and not player_invincible:
                        player_hp -= GRENADE_DAMAGE
                        player_invincible = True
                        invincible_start = time.time()
                        player_hit_flash = 12
                        add_particles(player_rect.center, RED)
                        collision_flashes.append({"p_rect": player_rect.copy(), "ttl": 18})
                        if hit_sound: hit_sound.play()
                    try:
                        grenades.remove(g)
                    except ValueError:
                        pass
                    exploded = True
                    break

            if exploded:
                continue

            # explode on fuse timeout or after reaching max distance
            if time.time() >= g.get("explode_at") or g["pos"].distance_to(g["start"]) >= GRENADE_MAX_DIST:
                # explosion effect
                explosions.append({"pos": g["pos"].copy(), "r": 6, "ttl": 18, "max_r": GRENADE_RADIUS})
                # damage enemies in radius
                for e in enemies[:]:
                    rect = e.get("rect")
                    if pygame.Vector2(rect.center).distance_to(g["pos"]) <= GRENADE_RADIUS:
                        enemies.remove(e)
                        # remove shooter meta if present
                        for s in shooter_enemies[:]:
                            if s.get("enemy") == e:
                                shooter_enemies.remove(s)
                                break
                        score += 1
                        add_particles(rect.center, YELLOW)
                        collision_flashes.append({"e_rect": rect.copy(), "ttl": 18})
                # damage player if inside radius
                if pygame.Vector2(player_rect.center).distance_to(g["pos"]) <= GRENADE_RADIUS and not player_invincible:
                    player_hp -= GRENADE_DAMAGE
                    player_invincible = True
                    invincible_start = time.time()
                    player_hit_flash = 12
                    add_particles(player_rect.center, RED)
                    collision_flashes.append({"p_rect": player_rect.copy(), "ttl": 18})
                    if hit_sound: hit_sound.play()
                try:
                    grenades.remove(g)
                except ValueError:
                    pass

        # Explosions visual update
        for ex in explosions[:]:
            ex["ttl"] -= 1
            ex["r"] = int(ex["r"] + (ex["max_r"] - 6) / 18)
            if ex["ttl"] <= 0:
                explosions.remove(ex)

        # Mise à jour des hit_marks
        for hm in hit_marks[:]:
            hm["r"] += 2
            hm["alpha"] -= 18
            hm["ttl"] -= 1
            if hm["ttl"] <= 0 or hm["alpha"] <= 0:
                hit_marks.remove(hm)

        # Mise à jour des collision flashes
        for cf in collision_flashes[:]:
            cf["ttl"] -= 1
            if cf["ttl"] <= 0:
                collision_flashes.remove(cf)

        # Mise à jour des confirmations
        for c in confirmations[:]:
            c["ttl"] -= 1
            if c["ttl"] <= 0:
                confirmations.remove(c)

        # Update wave message timer
        if wave_msg_ttl > 0:
            wave_msg_ttl -= dt

        # FLASH DÉGÂTS
        if player_hit_flash > 0:
            overlay = pygame.Surface((WIDTH, HEIGHT))
            overlay.set_alpha(80)
            overlay.fill((180, 0, 0))
            screen.blit(overlay, (0, 0))
            player_hit_flash -= 1

        # INVINCIBILITÉ (doit toujours être vérifiée, même en pause)
        if player_invincible and time.time() - invincible_start > INVINCIBLE_TIME:
            player_invincible = False

        # Handle laser weapon (MUST be before wave check so enemies killed by laser are detected)
        if laser_active:
            now = time.time()
            laser_duration = 2.0  # Max duration of 2 seconds
            elapsed = now - laser_start_time
            
            # Auto-stop laser after 2 seconds
            if elapsed >= laser_duration:
                laser_active = False
                laser_last_deactivate = now
            else:
                # Laser is active: damage enemies in its path
                center = pygame.Vector2(player_pos.x + PLAYER_SIZE//2,
                                       player_pos.y + PLAYER_SIZE//2)
                mouse_pos = pygame.Vector2(pygame.mouse.get_pos())
                laser_dir = mouse_pos - center
                
                if laser_dir.length() > 0:
                    laser_dir = laser_dir.normalize()
                    laser_length = max(WIDTH, HEIGHT) * 2
                    laser_end = center + laser_dir * laser_length
                    
                    # Check collisions with enemies
                    for e in enemies[:]:
                        rect = e.get("rect")
                        enemy_center = pygame.Vector2(rect.center)
                        enemy_radius = rect.w / 2
                        
                        # Calculate closest point on laser line to enemy center
                        # Vector from laser start to enemy
                        to_enemy = enemy_center - center
                        # Project onto laser direction
                        projection = to_enemy.dot(laser_dir)
                        
                        # Clamp projection to laser length
                        projection = max(0, min(laser_length, projection))
                        
                        # Closest point on laser
                        closest_point = center + laser_dir * projection
                        
                        # Distance from enemy center to closest point
                        dist = enemy_center.distance_to(closest_point)
                        
                        # Check if enemy is hit (laser width is 8, plus enemy radius)
                        if dist <= enemy_radius + 8:
                            if e not in laser_targets:
                                # First hit this frame
                                laser_targets.append(e)
                                e["hp"] -= 1.5  # Initial damage
                                add_particles(closest_point, ORANGE)
                                collision_flashes.append({"e_rect": rect.copy(), "ttl": 6})
                                if hit_sound: hit_sound.play()
                            else:
                                # Already hit this burst, continuous damage
                                e["hp"] -= 1.0
                                if random.random() < 0.4:
                                    add_particles(closest_point, ORANGE)
                            
                            # Check if enemy died
                            if e["hp"] <= 0:
                                enemies.remove(e)
                                for s in shooter_enemies[:]:
                                    if s.get("enemy") == e:
                                        shooter_enemies.remove(s)
                                        break
                                # Handle exploder death
                                if e.get("type") == "exploder":
                                    explosions.append({"pos": pygame.Vector2(rect.center), "r": 6, "ttl": 18, "max_r": EXPLODER_RADIUS})
                                    for ee in enemies[:]:
                                        if pygame.Vector2(ee.get("rect").center).distance_to(rect.center) <= EXPLODER_RADIUS:
                                            enemies.remove(ee)
                                            for s in shooter_enemies[:]:
                                                if s.get("enemy") == ee:
                                                    shooter_enemies.remove(s)
                                                    break
                                            score += 1
                                            add_particles(ee.get("rect").center, YELLOW)
                                            collision_flashes.append({"e_rect": ee.get("rect").copy(), "ttl": 18})
                                    if pygame.Vector2(player_rect.center).distance_to(rect.center) <= EXPLODER_RADIUS and not player_invincible:
                                        player_hp -= 1
                                        player_invincible = True
                                        invincible_start = time.time()
                                        player_hit_flash = 12
                                        add_particles(player_rect.center, RED)
                                        collision_flashes.append({"p_rect": player_rect.copy(), "ttl": 18})
                                        if hit_sound: hit_sound.play()
                                score += 1
                                add_particles(rect.center, YELLOW)
                                collision_flashes.append({"e_rect": rect.copy(), "ttl": 12})
                
                # Remove enemies from laser_targets if they've been killed
                laser_targets = [e for e in laser_targets if e in enemies]

        # VAGUES: si plus d'ennemis et pas de spawn en cours, avancer de vague ou retourner au menu
        if not enemies and not spawning:
            if wave < MAX_WAVES:
                wave += 1
                # schedule a wave (more enemies each time)
                schedule_spawn(5 + (wave-1)*3)
            else:
                best_score = max(best_score, score)
                in_menu = True

        # handle automatic weapon firing
        if is_shooting and not paused and not in_menu:
            now = time.time()
            weapon = weapons[current_weapon]
            if now - last_shot_time >= weapon["rof"]:
                shoot(pygame.Vector2(pygame.mouse.get_pos()))
                last_shot_time = now

        # Grouped spawning logic (spawn groups over time)
        if spawning and time.time() >= spawn_next_group_at:
            # spawn a group now
            to_spawn = min(spawn_group_size, spawn_remaining)
            spawned = spawn_group(to_spawn)
            spawn_remaining -= spawned
            # schedule next group if needed
            if spawn_remaining > 0:
                spawn_next_group_at = time.time() + spawn_group_interval
            else:
                spawning = False

        # FIN
        if player_hp <= 0:
            best_score = max(best_score, score)
            if death_sound: death_sound.play()
            in_menu = True

        # DESSIN
        if not player_invincible or int(time.time()*10) % 2 == 0:
            pygame.draw.rect(screen, BLUE, player_rect)

        for e in enemies:
            rect = e.get("rect")
            etype = e.get("type")
            color = RED
            if etype == "tank":
                color = (140, 30, 30)
            elif etype == "fast":
                color = (160, 80, 200)
            elif etype == "exploder":
                color = (200, 30, 200)
            # draw base rect
            pygame.draw.rect(screen, color, rect)

            # draw small HP (omit for tanks)
            if e.get("hp", 1) > 1 and etype != "tank":
                hp_txt = small_font.render(str(e.get("hp")), True, WHITE)
                screen.blit(hp_txt, (rect.centerx - hp_txt.get_width()//2, rect.y - hp_txt.get_height() - 4))

        for b in bullets:
            pygame.draw.line(screen, YELLOW,
                             b["pos"] - b["dir"]*8,
                             b["pos"], 2)

        for p in particles:
            pygame.draw.circle(screen, p[3], p[0], 2)

        # Draw grenades (small dark circle)
        for g in grenades:
            pygame.draw.circle(screen, (60,60,60), (int(g["pos"].x), int(g["pos"].y)), 6)

        # Draw enemy bullets
        for eb in enemy_bullets:
            # small orange projectile
            pygame.draw.line(screen, ORANGE, eb["pos"] - eb["dir"]*6, eb["pos"], 3)

        # Draw explosions (expanding circles)
        for ex in explosions:
            surf = pygame.Surface((ex["r"]*2+6, ex["r"]*2+6), pygame.SRCALPHA)
            pygame.draw.circle(surf, (255,160,60,120), (surf.get_width()//2, surf.get_height()//2), ex["r"])
            screen.blit(surf, (ex["pos"].x - surf.get_width()//2, ex["pos"].y - surf.get_height()//2))

        # Draw laser beam if active
        if laser_active:
            center = pygame.Vector2(player_pos.x + PLAYER_SIZE//2,
                                   player_pos.y + PLAYER_SIZE//2)
            mouse_pos = pygame.Vector2(pygame.mouse.get_pos())
            laser_dir = mouse_pos - center
            
            if laser_dir.length() > 0:
                laser_dir = laser_dir.normalize()
                laser_length = max(WIDTH, HEIGHT) * 2
                laser_end = center + laser_dir * laser_length
                
                # Draw multiple layers for impressive laser effect
                
                # Layer 1: Dark core (innermost)
                pygame.draw.line(screen, (0, 100, 200), center, laser_end, 3)
                
                # Layer 2: Bright cyan core (main beam)
                pygame.draw.line(screen, (0, 255, 255), center, laser_end, 8)
                
                # Layer 3: Outer glow (semi-transparent)
                glow_surf = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
                pygame.draw.line(glow_surf, (0, 200, 255, 80), center, laser_end, 20)
                screen.blit(glow_surf, (0, 0))
                
                # Layer 4: Energy pulses along beam (bright spots)
                num_pulses = 8
                for i in range(num_pulses):
                    pulse_pos = center + laser_dir * (laser_length * (i / num_pulses))
                    pulse_surf = pygame.Surface((60, 60), pygame.SRCALPHA)
                    pulse_alpha = int(200 * (0.5 + 0.5 * math.sin(time.time() * 10 + i)))
                    pygame.draw.circle(pulse_surf, (0, 255, 255, pulse_alpha), (30, 30), 20)
                    pygame.draw.circle(pulse_surf, (100, 255, 255, pulse_alpha//2), (30, 30), 30)
                    screen.blit(pulse_surf, (pulse_pos.x - 30, pulse_pos.y - 30))
                
                # Layer 5: Intense tip effect
                tip_surf = pygame.Surface((80, 80), pygame.SRCALPHA)
                pygame.draw.circle(tip_surf, (0, 255, 255, 200), (40, 40), 25)
                pygame.draw.circle(tip_surf, (100, 255, 255, 150), (40, 40), 35)
                pygame.draw.circle(tip_surf, (0, 200, 255, 80), (40, 40), 45)
                screen.blit(tip_surf, (laser_end.x - 40, laser_end.y - 40))
                
                # Layer 6: Shockwave/halo at laser source
                source_surf = pygame.Surface((100, 100), pygame.SRCALPHA)
                pulse_ring = int(30 * (0.5 + 0.5 * math.sin(time.time() * 8)))
                pygame.draw.circle(source_surf, (100, 255, 255, 150), (50, 50), pulse_ring)
                pygame.draw.circle(source_surf, (0, 255, 255, 100), (50, 50), pulse_ring + 10)
                screen.blit(source_surf, (center.x - 50, center.y - 50))

        # Dessin des hits (cercles) et des flashes de collision
        for hm in hit_marks:
            s = pygame.Surface((hm["r"]*2+4, hm["r"]*2+4), pygame.SRCALPHA)
            c = hm["color"] + (max(0, hm["alpha"]),)
            pygame.draw.circle(s, c, (s.get_width()//2, s.get_height()//2), hm["r"])
            screen.blit(s, (hm["pos"].x - s.get_width()//2, hm["pos"].y - s.get_height()//2))

        for cf in collision_flashes:
            alpha = int(180 * (cf["ttl"]/18)) if cf.get("ttl") else 120
            if cf.get("p_rect"):
                r = cf["p_rect"]
                s = pygame.Surface((r.w+4, r.h+4), pygame.SRCALPHA)
                pygame.draw.rect(s, (255,255,255,alpha), s.get_rect(), 3, border_radius=3)
                screen.blit(s, (r.x-2, r.y-2))
            if cf.get("e_rect"):
                r = cf["e_rect"]
                s = pygame.Surface((r.w+4, r.h+4), pygame.SRCALPHA)
                pygame.draw.rect(s, (255,255,255,alpha), s.get_rect(), 3, border_radius=3)
                screen.blit(s, (r.x-2, r.y-2))
        # Dessin des confirmations (toasts)
        if confirmations:
            # draw last confirmation at top-center
            c = confirmations[-1]
            txt = small_font.render(c["text"], True, WHITE)
            pad = 10
            r = pygame.Rect(WIDTH//2 - (txt.get_width()//2) - pad, 20, txt.get_width()+pad*2, txt.get_height()+pad)
            s = pygame.Surface((r.w, r.h), pygame.SRCALPHA)
            pygame.draw.rect(s, (0,0,0,180), s.get_rect(), border_radius=6)
            s.blit(txt, (pad, pad//2))
            screen.blit(s, (r.x, r.y))

        # Wave message (small, top-center)
        if wave_msg_ttl > 0 and wave_msg_text:
            t = small_font.render(wave_msg_text, True, WHITE)
            screen.blit(t, (WIDTH//2 - t.get_width()//2, 10))
            # if spawning, show countdown to next group under the wave message
            if spawning and spawn_remaining > 0:
                cd = max(0.0, spawn_next_group_at - time.time())
                txt = font.render(f"Spawn dans {cd:.1f}s — {spawn_remaining} restants", True, WHITE)
                screen.blit(txt, (WIDTH//2 - txt.get_width()//2, 10 + t.get_height() + 6))

        screen.blit(font.render(f"PV : {player_hp}", True, WHITE), (HUD_X, HUD_Y))
        screen.blit(font.render(f"Score : {score}", True, WHITE), (HUD_X, HUD_Y + HUD_SPACING))
        screen.blit(font.render(f"Vague : {wave} (∞)", True, WHITE), (HUD_X, HUD_Y + HUD_SPACING*2))
        # Ennemis restants (actifs + à spawn)
        total_enemies = len(enemies) + (spawn_remaining if spawning else 0)
        screen.blit(font.render(f"Ennemis : {total_enemies}", True, WHITE), (HUD_X, HUD_Y + HUD_SPACING*3))
        # Arme actuelle
        screen.blit(font.render(f"Arme : {weapons[current_weapon]['name']}", True, WHITE), (HUD_X, HUD_Y + HUD_SPACING*4))
        # Grenade cooldown/status
        gg = max(0.0, last_grenade_time + GRENADE_COOLDOWN - time.time())
        if gg <= 0:
            screen.blit(font.render("Grenade : prête", True, WHITE), (HUD_X, HUD_Y + HUD_SPACING*5))
        else:
            screen.blit(font.render(f"Grenade : {gg:.0f}s", True, WHITE), (HUD_X, HUD_Y + HUD_SPACING*5))
        
        # Laser status (only show if weapon 3 is available)
        if current_weapon == 3:
            if laser_active:
                now = time.time()
                elapsed = now - laser_start_time
                remaining = max(0, 3.0 - elapsed)
                screen.blit(font.render(f"Laser : {remaining:.1f}s", True, (0, 255, 255)), (HUD_X, HUD_Y + HUD_SPACING*6))
            else:
                now = time.time()
                laser_cooldown = weapons[3]["cooldown"]
                cooldown_elapsed = now - laser_last_deactivate
                remaining = max(0, laser_cooldown - cooldown_elapsed)
                if remaining > 0:
                    screen.blit(font.render(f"Laser : {remaining:.1f}s", True, YELLOW), (HUD_X, HUD_Y + HUD_SPACING*6))
                else:
                    screen.blit(font.render("Laser : PRET", True, (0, 255, 255)), (HUD_X, HUD_Y + HUD_SPACING*6))

    # Si en pause, dessine le menu pause par-dessus
    if not in_menu and paused:
        if pause_show_options:
            # Show either the main options or the controls page depending on state
            if options_page == "main":
                draw_options_menu(origin="pause")
            else:
                draw_controls_menu()
        else:
            draw_pause_menu()

    pygame.display.flip()
