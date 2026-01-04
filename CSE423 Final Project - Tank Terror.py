import sys
import math
import random
import time

# for smooth simultaneous input, no key-up callbacks 
IS_WINDOWS = sys.platform.startswith("win")
if IS_WINDOWS:
    import ctypes
    _user32 = ctypes.windll.user32
    def _vk_down(vk:int) -> bool:
        return (_user32.GetAsyncKeyState(vk) & 0x8000) != 0
    # Virtual-key codes we use
    VK_W, VK_A, VK_S, VK_D = 0x57, 0x41, 0x53, 0x44
    VK_SPACE = 0x20
    VK_5, VK_6 = 0x35, 0x36
    VK_Z, VK_X = 0x5A, 0x58
    VK_PRIOR, VK_NEXT = 0x21, 0x22  # Page Up / Page Down
    VK_UP, VK_DOWN, VK_LEFT, VK_RIGHT = 0x26, 0x28, 0x25, 0x27
    def _screen_size():
        try:
            return _user32.GetSystemMetrics(0), _user32.GetSystemMetrics(1)
        except Exception:
            return 1920, 1080
else:
    def _screen_size():
        return 1920, 1080
from OpenGL.GL import *
from OpenGL.GLU import *


def GL_Depth():
    """Enable depth testing (allowed by course guideline)."""
    glEnable(GL_DEPTH_TEST)
from OpenGL.GLUT import *

def _col_a(col, a):
    """Return RGB color scaled by factor a (used to mimic transparency without blending)."""
    return (col[0] * a, col[1] * a, col[2] * a)



#GLUT builds expose PageUp/PageDown as special keys.
KEY_PAGE_UP = globals().get('GLUT_KEY_PAGE_UP', 104)
KEY_PAGE_DOWN = globals().get('GLUT_KEY_PAGE_DOWN', 105)


WIN_W, WIN_H = 1000, 800


# orbit style camera etuku

# visual only
tank_camera = {
    "yaw": math.pi / 2.0,      # orbit around Y axis
    "pitch": 0.82,             # elevation angle (radians)
    "dist": 1240.0,            # distance from target
}
tank_cam_keys = {
    "yaw_left": False, "yaw_right": False,
    "pitch_up": False, "pitch_down": False,
    "zoom_in": False, "zoom_out": False,
}


MODE_MENU = 0
MODE_ONEVSONE = 2 
current_mode = MODE_MENU

# Character selection screen
MODE_CHARSELECT = 1

# Character types
CHAR_TANK = 0
CHAR_UTILITY = 1
CHAR_NAMES = {CHAR_TANK: "TANK", CHAR_UTILITY: "UTILITY"}

# Selected character for each player (default: tank)
selected_char = [CHAR_TANK, CHAR_TANK]  # index by RED/BLUE

# Short HUD message system
hud_message = ""
hud_message_timer = 0.0


# drawing utilities

def draw_text(x, y, text):
    glColor3f(1, 1, 1)
    glRasterPos2f(x, y)
    for ch in text:
        glutBitmapCharacter(GLUT_BITMAP_HELVETICA_18, ord(ch))


def draw_text_small(x, y, text):
    glColor3f(1, 1, 1)
    glRasterPos2f(x, y)
    for ch in text:
        glutBitmapCharacter(GLUT_BITMAP_HELVETICA_12, ord(ch))


def draw_text_3d(x, y, z, text):
    glPushMatrix()
    glTranslatef(x, y, z)
    glRasterPos2f(0.0, 0.0)
    for ch in text:
        glutBitmapCharacter(GLUT_BITMAP_8_BY_13, ord(ch))
    glPopMatrix()


def draw_manual_cube(size):
    half = size / 2.0
    glBegin(GL_QUADS)
    # Front face
    glVertex3f(-half, -half, half)
    glVertex3f(half, -half, half)
    glVertex3f(half, half, half)
    glVertex3f(-half, half, half)
    # Back face
    glVertex3f(-half, -half, -half)
    glVertex3f(-half, half, -half)
    glVertex3f(half, half, -half)
    glVertex3f(half, -half, -half)
    # Top face
    glVertex3f(-half, half, -half)
    glVertex3f(-half, half, half)
    glVertex3f(half, half, half)
    glVertex3f(half, half, -half)
    # Bottom face
    glVertex3f(-half, -half, -half)
    glVertex3f(half, -half, -half)
    glVertex3f(half, -half, half)
    glVertex3f(-half, -half, half)
    # Right face
    glVertex3f(half, -half, -half)
    glVertex3f(half, half, -half)
    glVertex3f(half, half, half)
    glVertex3f(half, -half, half)
    # Left face
    glVertex3f(-half, -half, -half)
    glVertex3f(-half, -half, half)
    glVertex3f(-half, half, half)
    glVertex3f(-half, half, -half)
    glEnd()

def draw_manual_sphere(radius, slices=16, stacks=16):
    for i in range(stacks):
        lat0 = math.pi * (-0.5 + float(i) / stacks)
        z0 = radius * math.sin(lat0)
        zr0 = radius * math.cos(lat0)
        
        lat1 = math.pi * (-0.5 + float(i + 1) / stacks)
        z1 = radius * math.sin(lat1)
        zr1 = radius * math.cos(lat1)
        
        glBegin(GL_QUAD_STRIP)
        for j in range(slices + 1):
            lng = 2 * math.pi * float(j) / slices
            x = math.cos(lng)
            y = math.sin(lng)
            
            glVertex3f(x * zr0, y * zr0, z0)
            glVertex3f(x * zr1, y * zr1, z1)
        glEnd()


def draw_shaded_box(w, h, d, base_col):
    """Draw a simple shaded box centered at origin (gives stronger 3D cues without lighting)."""
    hx, hy, hz = w * 0.5, h * 0.5, d * 0.5

    def col(mult):
        return (
            min(1.0, base_col[0] * mult),
            min(1.0, base_col[1] * mult),
            min(1.0, base_col[2] * mult),
        )

    glBegin(GL_QUADS)

    # Top (brighter)
    glColor3f(*col(1.18))
    glVertex3f(-hx,  hy, -hz)
    glVertex3f(-hx,  hy,  hz)
    glVertex3f( hx,  hy,  hz)
    glVertex3f( hx,  hy, -hz)

    # Bottom (darker)
    glColor3f(*col(0.62))
    glVertex3f(-hx, -hy, -hz)
    glVertex3f( hx, -hy, -hz)
    glVertex3f( hx, -hy,  hz)
    glVertex3f(-hx, -hy,  hz)

    # Front (+z)
    glColor3f(*col(0.95))
    glVertex3f(-hx, -hy,  hz)
    glVertex3f( hx, -hy,  hz)
    glVertex3f( hx,  hy,  hz)
    glVertex3f(-hx,  hy,  hz)

    # Back (-z)
    glColor3f(*col(0.78))
    glVertex3f(-hx, -hy, -hz)
    glVertex3f(-hx,  hy, -hz)
    glVertex3f( hx,  hy, -hz)
    glVertex3f( hx, -hy, -hz)

    # Right (+x)
    glColor3f(*col(0.86))
    glVertex3f( hx, -hy, -hz)
    glVertex3f( hx,  hy, -hz)
    glVertex3f( hx,  hy,  hz)
    glVertex3f( hx, -hy,  hz)

    # Left (-x)
    glColor3f(*col(0.74))
    glVertex3f(-hx, -hy, -hz)
    glVertex3f(-hx, -hy,  hz)
    glVertex3f(-hx,  hy,  hz)
    glVertex3f(-hx,  hy, -hz)

    glEnd()


def draw_manual_cylinder(radius, height, slices=16):
    half_height = height / 2.0
    
    glBegin(GL_QUAD_STRIP)
    for i in range(slices + 1):
        angle = 2.0 * math.pi * i / slices
        x = radius * math.cos(angle)
        y = radius * math.sin(angle)
        
        glVertex3f(x, y, -half_height)
        glVertex3f(x, y, half_height)
    glEnd()
    
    # Top Cap
    glBegin(GL_TRIANGLE_FAN)
    glVertex3f(0, 0, half_height)
    for i in range(slices + 1):
        angle = 2.0 * math.pi * i / slices
        x = radius * math.cos(angle)
        y = radius * math.sin(angle)
        glVertex3f(x, y, half_height)
    glEnd()
    
    # Bottom Cap
    glBegin(GL_TRIANGLE_FAN)
    glVertex3f(0, 0, -half_height)
    for i in range(slices + 1):
        angle = 2.0 * math.pi * (slices - i) / slices
        x = radius * math.cos(angle)
        y = radius * math.sin(angle)
        glVertex3f(x, y, -half_height)
    glEnd()

# MENU SYSTEM

def draw_manual_cone(radius, height, slices=16):
    """Simple cone pointing up along +Y."""
    half_h = height / 2.0

    # Side
    glBegin(GL_TRIANGLES)
    for i in range(slices):
        a0 = 2.0 * math.pi * i / slices
        a1 = 2.0 * math.pi * (i + 1) / slices
        x0, z0 = radius * math.cos(a0), radius * math.sin(a0)
        x1, z1 = radius * math.cos(a1), radius * math.sin(a1)

        glVertex3f(0, half_h, 0)
        glVertex3f(x1, -half_h, z1)
        glVertex3f(x0, -half_h, z0)
    glEnd()

    # Base
    glBegin(GL_TRIANGLE_FAN)
    glVertex3f(0, -half_h, 0)
    for i in range(slices + 1):
        a = 2.0 * math.pi * i / slices
        x, z = radius * math.cos(a), radius * math.sin(a)
        glVertex3f(x, -half_h, z)
    glEnd()

def draw_manual_pyramid(base_size, height):
    """Square pyramid centered at origin, pointing up along +Y."""
    half = base_size / 2.0
    tip_y = height / 2.0
    base_y = -height / 2.0

    glBegin(GL_TRIANGLES)
    # Front
    glVertex3f(0, tip_y, 0)
    glVertex3f(-half, base_y, half)
    glVertex3f(half, base_y, half)
    # Right
    glVertex3f(0, tip_y, 0)
    glVertex3f(half, base_y, half)
    glVertex3f(half, base_y, -half)
    # Back
    glVertex3f(0, tip_y, 0)
    glVertex3f(half, base_y, -half)
    glVertex3f(-half, base_y, -half)
    # Left
    glVertex3f(0, tip_y, 0)
    glVertex3f(-half, base_y, -half)
    glVertex3f(-half, base_y, half)
    glEnd()

    glBegin(GL_QUADS)
    glVertex3f(-half, base_y, half)
    glVertex3f(half, base_y, half)
    glVertex3f(half, base_y, -half)
    glVertex3f(-half, base_y, -half)
    glEnd()




def display_menu():
    glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
    glMatrixMode(GL_PROJECTION)
    glLoadIdentity()
    gluOrtho2D(0, WIN_W, 0, WIN_H)
    glMatrixMode(GL_MODELVIEW)
    glLoadIdentity()
    
    draw_text(420, 520, "MAIN MENU")
    draw_text(330, 470, "1. 1 vs 1 Tank Battle (Character Select)")
    draw_text(380, 440, "2. Exit")
    
    glutSwapBuffers()

def keyboard_menu(key, x, y):
    global current_mode
    if isinstance(key, bytes):
        key = key.decode('utf-8')
    
    if key == '1':
        current_mode = MODE_CHARSELECT
        setup_char_select()
    elif key == '2':
        sys.exit(0)


# --- CHARACTER SELECTION SCREEN ---

def setup_char_select():
    """Set GLUT callbacks for character selection."""
    glutDisplayFunc(display_char_select)
    glutKeyboardFunc(keyboard_char_select)
    glutIdleFunc(idle_char_select)

def idle_char_select():
    glutPostRedisplay()

def display_char_select():
    glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
    glMatrixMode(GL_PROJECTION)
    glLoadIdentity()
    gluOrtho2D(0, WIN_W, 0, WIN_H)
    glMatrixMode(GL_MODELVIEW)
    glLoadIdentity()

    draw_text(WIN_W//2 - 160, WIN_H - 120, "CHARACTER SELECTION")
    draw_text(140, WIN_H - 180, "RED:  Q = TANK,  W = UTILITY")
    draw_text(140, WIN_H - 210, "BLUE: O = TANK,  P = UTILITY")
    draw_text(140, WIN_H - 250, "ENTER = Start match (after both select)")
    draw_text(140, WIN_H - 280, "ESC   = Back to menu")

    # Current selections
    red_sel = CHAR_NAMES.get(selected_char[RED], "—")
    blue_sel = CHAR_NAMES.get(selected_char[BLUE], "—")
    draw_text(140, WIN_H - 340, f"RED selected:  {red_sel}")
    draw_text(140, WIN_H - 370, f"BLUE selected: {blue_sel}")

    glutSwapBuffers()

def keyboard_char_select(key, x, y):
    global current_mode

    if isinstance(key, bytes):
        key = key.decode('utf-8')

    # Back to menu
    if key == '\x1b':  # ESC
        current_mode = MODE_MENU
        glutDisplayFunc(display_menu)
        glutKeyboardFunc(keyboard_menu)
        glutIdleFunc(lambda: glutPostRedisplay())
        return

    # Red selection
    if key.lower() == 'q':
        selected_char[RED] = CHAR_TANK
    elif key.lower() == 'w':
        selected_char[RED] = CHAR_UTILITY

    # Blue selection
    if key.lower() == 'o':
        selected_char[BLUE] = CHAR_TANK
    elif key.lower() == 'p':
        selected_char[BLUE] = CHAR_UTILITY

    # ENTER starts the match
    if key == '\r' or key == '\n':
        current_mode = MODE_ONEVSONE
        setup_one_vs_one()

# 1 VS 1 TANK BATTLE GAME VARIABLES & CLASSES 

PLAYING = 1
GAME_OVER = 2

SHIELD = 0
SPEED_BOOST = 1
RAPID_FIRE = 2
MINE = 3
ENEMY_SPAWN = 4


POWERUP_CODES = {SHIELD: 'SH', SPEED_BOOST: 'SP', RAPID_FIRE: 'RF', MINE: 'MN', ENEMY_SPAWN: 'EN'}
POWERUP_NAMES = {SHIELD: 'Shield', SPEED_BOOST: 'Speed Boost', RAPID_FIRE: 'Rapid Fire', MINE: 'Mine', ENEMY_SPAWN: 'Minion Spawn'}


RED = 0
BLUE = 1

tank_game_state = PLAYING
tank_winner = None
tank_game_time = 0

tank_height = 12
tank_radius = 20
tank_speed = 120
tank_rotation_speed = 120
bullet_speed = 400
bullet_radius = 24
mine_radius = 60
barrel_length = 25

# Tank HP settings
MAX_HP = 100
MINION_DAMAGE_PER_SEC = 15
BULLET_DAMAGE = 25
MINE_DAMAGE = 50
SAFE_RESPAWN_DISTANCE = 300

# Utility character ability settings (used when a player selects UTILITY)
UTIL_SPEED_MULT = 1.35
UTIL_SPEED_DURATION = 3.0
UTIL_SPEED_COOLDOWN = 8.0

UTIL_BURN_DURATION = 3.0
UTIL_BURN_COOLDOWN = 8.0
UTIL_BURN_RANGE = 170.0
UTIL_BURN_HALF_ANGLE_DEG = 35.0   # cone half-angle (degrees)
UTIL_BURN_DPS = 10.0              # damage/sec to opponent while burn is active and aimed
UTIL_BURN_MINION_KILL_RANGE = 150.0  # strong vs minions

UTIL_VANISH_COOLDOWN = 10.0
UTIL_VANISH_DAMAGE = 30.0
UTIL_VANISH_OFFSET = 90.0  # teleport distance behind opponent

# AIR STRIKE (special attack)
AIRSTRIKE_COOLDOWN = 60.0         # seconds (>= 1 minute)
AIRSTRIKE_WARNING_TIME = 1.6      # delay before impact
AIRSTRIKE_RADIUS = 135.0          # area radius (reduced)
AIRSTRIKE_DMG_CENTER = 32.0       # damage at center (reduced)
AIRSTRIKE_DMG_EDGE = 14.0         # damage at edge (reduced)
AIRSTRIKE_FX_TIME = 0.9           # impact visual duration


tank_red_controls = {'forward': 0.0, 'backward': 0.0, 'left': 0.0, 'right': 0.0, 'fire': 0.0}
tank_blue_controls = {'forward': 0.0, 'backward': 0.0, 'left': 0.0, 'right': 0.0, 'fire': 0.0}

#  KEY HOLD (no key-up callbacks)

KEY_HOLD_TIMEOUT = 0.28
CONTROL_SMOOTH_RATE = 18.0  # seconds
_last_ascii = {}
_last_special = {}

def _mark_ascii(k):
    _last_ascii[k] = time.time()

def _mark_special(k):
    _last_special[k] = time.time()

def _held_strength(last_time, now):
    """Return a 0..1 strength based on how recently a key event was seen."""
    age = now - last_time
    if age >= KEY_HOLD_TIMEOUT:
        return 0.0
    
    return 1.0 - (age / KEY_HOLD_TIMEOUT)

def _held_ascii(k, now):
    return _held_strength(_last_ascii.get(k, -1e9), now)

def _held_special(k, now):
    return _held_strength(_last_special.get(k, -1e9), now)

def _smooth(prev, target, dt):
    """Exponential smoothing toward target; dt-safe."""
    
    rate = CONTROL_SMOOTH_RATE
    if dt <= 0.0:
        return prev
    a = 1.0 - math.exp(-rate * dt)
    return prev + (target - prev) * a

tank_tanks = [
    {
        'position': [-300, 0],
        'body_yaw': 0,
        'alive': True,
        'lives': 5,
        'hp': MAX_HP,
        'respawn_timer': 0,
        'invulnerable_timer': 0,
        'inventory': [],
        'selected_powerup': 0,
        'shield_time': 0,
        'speed_time': 0,
        'rapid_time': 0,
        'fire_cooldown': 0,
        'last_fire_time': 0,
        'enemy_cooldown': 0,
                'util_speed_time': 0,
        'util_speed_cd': 0,
        'burn_time': 0,
        'burn_cd': 0,
        'vanish_cd': 0,
        'air_cd': 0,
'char_type': selected_char[RED]
    },
    {
        'position': [300, 0],
        'body_yaw': 180,
        'alive': True,
        'lives': 5,
        'hp': MAX_HP,
        'respawn_timer': 0,
        'invulnerable_timer': 0,
        'inventory': [],
        'selected_powerup': 0,
        'shield_time': 0,
        'speed_time': 0,
        'rapid_time': 0,
        'fire_cooldown': 0.5,
        'last_fire_time': 0,
        'enemy_cooldown': 0,
                'util_speed_time': 0,
        'util_speed_cd': 0,
        'burn_time': 0,
        'burn_cd': 0,
        'vanish_cd': 0,
        'air_cd': 0,
'char_type': selected_char[BLUE]
    }
]

tank_bullets = []
tank_mines = []
tank_pickups = []
tank_enemies = []
tank_airstrikes = []
tank_last_pickup_time = 0
tank_pickup_interval = random.uniform(6, 12)

tank_arena_bounds = [-600, 600, -400, 400]



# Obstacles (crates / walls) for the arena (axis-aligned in XZ)

tank_obstacles = []

def init_obstacles():
    """Create a symmetric obstacle layout inside the arena."""
    global tank_obstacles
    tank_obstacles = []

    def add_obstacle(min_x, max_x, min_z, max_z, height=60.0, color=(0.55, 0.35, 0.20), outline=True):
        tank_obstacles.append({
            'min_x': float(min_x), 'max_x': float(max_x),
            'min_z': float(min_z), 'max_z': float(max_z),
            'height': float(height),
            'color': color,
            'outline': outline,
        })

    # Central block
    add_obstacle(-90, 90, -70, 70, height=70.0, color=(0.55, 0.30, 0.20))

    # Four symmetric crates
    add_obstacle(-360, -260, -220, -120, height=55.0, color=(0.50, 0.32, 0.22))
    add_obstacle(-360, -260,  120,  220, height=55.0, color=(0.50, 0.32, 0.22))
    add_obstacle( 260,  360, -220, -120, height=55.0, color=(0.50, 0.32, 0.22))
    add_obstacle( 260,  360,  120,  220, height=55.0, color=(0.50, 0.32, 0.22))

    # Two side walls (symmetric)
    add_obstacle(-520, -470, -60, 60, height=80.0, color=(0.45, 0.45, 0.45))
    add_obstacle( 470,  520, -60, 60, height=80.0, color=(0.45, 0.45, 0.45))

def circle_aabb_collision(pos, radius, obs):
    """Circle (pos,radius) vs axis-aligned rectangle obstacle in XZ."""
    cx, cz = pos[0], pos[1]
    closest_x = max(obs['min_x'], min(cx, obs['max_x']))
    closest_z = max(obs['min_z'], min(cz, obs['max_z']))
    dx = cx - closest_x
    dz = cz - closest_z
    return (dx * dx + dz * dz) <= (radius * radius)

def collides_any_obstacle(pos, radius):
    for obs in tank_obstacles:
        if circle_aabb_collision(pos, radius, obs):
            return True
    return False

class Enemy:
    def __init__(self, owner_id):
        self.owner_id = owner_id
        self.pulse_direction = 1
        self.pulse_speed = 0.3
        self.min_size = 20
        self.max_size = 30
        self.respawn()
        
        if owner_id == RED:
            self.color = (1.0, 0.0, 0.0)
            self.target_id = BLUE
        else:
            self.color = (0.0, 0.0, 1.0)
            self.target_id = RED

    def respawn(self):
        edge = random.choice(['top', 'bottom', 'left', 'right'])
        if edge == 'top':
            self.x = random.randint(tank_arena_bounds[0], tank_arena_bounds[1])
            self.z = tank_arena_bounds[2]
        elif edge == 'bottom':
            self.x = random.randint(tank_arena_bounds[0], tank_arena_bounds[1])
            self.z = tank_arena_bounds[3]
        elif edge == 'left':
            self.x = tank_arena_bounds[0]
            self.z = random.randint(tank_arena_bounds[2], tank_arena_bounds[3])
        else:
            self.x = tank_arena_bounds[1]
            self.z = random.randint(tank_arena_bounds[2], tank_arena_bounds[3])
            
        self.size = random.randint(self.min_size, self.max_size)
        self.speed = random.uniform(30, 50)
        self.alive = True

    def move(self, dt):
        if not self.alive:
            return

        target_tank = tank_tanks[self.target_id]
        if not target_tank['alive']:
            return

        # Avoidance state (helps prevent getting stuck on obstacles)
        if not hasattr(self, 'avoid_time'):
            self.avoid_time = 0.0
            self.avoid_dir = (0.0, 0.0)

        dx = target_tank['position'][0] - self.x
        dz = target_tank['position'][1] - self.z
        dist = math.sqrt(dx**2 + dz**2)
        if dist <= 1e-6:
            return

        # Desired direction toward the target
        dir_x = dx / dist
        dir_z = dz / dist

        # If currently avoiding, follow that direction briefly
        if self.avoid_time > 0.0:
            dir_x, dir_z = self.avoid_dir
            self.avoid_time = max(0.0, self.avoid_time - dt)

        step = self.speed * dt
        prev_x, prev_z = self.x, self.z

        def try_move(tx, tz):
            if collides_any_obstacle([tx, tz], self.size):
                return False
            self.x, self.z = tx, tz
            return True

        # Try direct move
        moved = try_move(prev_x + dir_x * step, prev_z + dir_z * step)

        if not moved:
            # Try sliding (axis-separated)
            moved = try_move(prev_x + dir_x * step, prev_z) or try_move(prev_x, prev_z + dir_z * step)

        if not moved:
            # Try perpendicular detour (around the obstacle)
            perp1 = (-dir_z, dir_x)
            perp2 = (dir_z, -dir_x)
            moved = try_move(prev_x + perp1[0] * step, prev_z + perp1[1] * step)
            if not moved:
                moved = try_move(prev_x + perp2[0] * step, prev_z + perp2[1] * step)

            if moved:
                # Keep this detour direction for a short time
                adx, adz = (self.x - prev_x), (self.z - prev_z)
                ad = math.sqrt(adx * adx + adz * adz)
                if ad > 1e-6:
                    self.avoid_dir = (adx / ad, adz / ad)
                else:
                    self.avoid_dir = perp1
                self.avoid_time = 0.6

        if not moved:
            # Last resort: random jitter to escape corners
            ang = random.uniform(0, 2.0 * math.pi)
            jx, jz = math.cos(ang), math.sin(ang)
            if try_move(prev_x + jx * step, prev_z + jz * step):
                self.avoid_dir = (jx, jz)
                self.avoid_time = 0.6
            else:
                self.x, self.z = prev_x, prev_z

        self.size += self.pulse_direction * self.pulse_speed
        if self.size > self.max_size or self.size < self.min_size:
            self.pulse_direction *= -1
            
        if (self.x < tank_arena_bounds[0] or self.x > tank_arena_bounds[1] or
            self.z < tank_arena_bounds[2] or self.z > tank_arena_bounds[3]):
            self.alive = False

    def draw(self):
        if not self.alive:
            return
            
        glPushMatrix()
        glTranslatef(self.x, 15, self.z)
        glColor3f(*self.color)
        draw_manual_sphere(self.size, 20, 20)
        glTranslatef(0, self.size * 1.5, 0)
        glColor3f(0.0, 0.0, 0.0)
        draw_manual_sphere(self.size * 0.5, 20, 20)
        glPopMatrix()

def draw_tank(tank, color):
    if not tank['alive'] or tank['respawn_timer'] > 0:
        return

    
        alpha = 0.65  # visual dimming factor (no blending)
    else:
        alpha = 1.0

    glPushMatrix()

    # World transform
    x, z = tank['position'][0], tank['position'][1]
    glTranslatef(x, tank_height, z)
    glRotatef(tank['body_yaw'], 0, 1, 0)

    # Shield bubble (kept)
    if tank['shield_time'] > 0:
        glColor3f(0.75, 0.80, 1.00)
        draw_manual_sphere(34, 16, 16)

    # Utility speed ring (kept)
    if tank.get('util_speed_time', 0) > 0 and tank.get('char_type', CHAR_TANK) == CHAR_UTILITY:
        glColor3f(*(0.2*min(alpha,0.9), 1.0*min(alpha,0.9), 0.2*min(alpha,0.9)))
        glBegin(GL_LINE_LOOP)
        for a in range(0, 360, 20):
            rad = math.radians(a)
            glVertex3f(math.cos(rad) * 34, -tank_height + 2.0, math.sin(rad) * 34)
        glEnd()

    #  tank model (visual-only)
    body_col = color
    track_col = (0.18, 0.18, 0.18)
    metal_col = (0.28, 0.28, 0.30)

    body_eff = _col_a(body_col, alpha)
    track_eff = _col_a(track_col, alpha)
    metal_eff = _col_a(metal_col, alpha)

    # Tracks (left/right)
    track_w, track_h, track_l = 16.0, 10.0, 74.0
    for side in (-1, 1):
        glPushMatrix()
        glTranslatef(side * 24.0, -5.0, 0.0)
        glColor3f(*track_eff)
        draw_shaded_box(track_w, track_h, track_l, track_eff)
        glPopMatrix()

        # Wheels along each track
        for wz in (-28.0, -14.0, 0.0, 14.0, 28.0):
            glPushMatrix()
            glTranslatef(side * 24.0, -10.0, wz)
            glColor3f(*(0.12*alpha, 0.12*alpha, 0.12*alpha))
            glRotatef(90, 0, 1, 0)  # wheel axis along X
            draw_manual_cylinder(7.0, 5.0, 12)
            glPopMatrix()

    # Lower hull
    hull_w, hull_h, hull_l = 50.0, 14.0, 70.0
    glPushMatrix()
    glTranslatef(0.0, 0.0, 0.0)
    glColor3f(*body_eff)
    draw_shaded_box(hull_w, hull_h, hull_l, body_eff)
    glPopMatrix()

    # Upper hull (slightly smaller)
    upper_w, upper_h, upper_l = 40.0, 10.0, 46.0
    glPushMatrix()
    glTranslatef(0.0, 12.0, -6.0)
    glColor3f(*(min(1.0, body_eff[0]*1.05), min(1.0, body_eff[1]*1.05), min(1.0, body_eff[2]*1.05)))
    draw_shaded_box(upper_w, upper_h, upper_l, body_eff)
    glPopMatrix()

    # Turret base (vertical cylinder)
    turret_y = 18.0
    glPushMatrix()
    glTranslatef(0.0, turret_y, 0.0)
    glColor3f(*metal_eff)
    glRotatef(-90, 1, 0, 0)  # cylinder axis -> Y
    draw_manual_cylinder(14.0, 10.0, 16)
    glPopMatrix()

    # Turret dome
    glPushMatrix()
    glTranslatef(0.0, turret_y + 8.0, 0.0)
    glColor3f(*body_eff)
    draw_manual_sphere(12.0, 16, 16)
    glPopMatrix()

    # Barrel (points forward in local +Z)
    barrel_len = 50.0
    glPushMatrix()
    glTranslatef(0.0, turret_y + 5.0, 14.0 + barrel_len * 0.5)
    glColor3f(*(0.22*alpha, 0.22*alpha, 0.24*alpha))
    draw_manual_cylinder(3.2, barrel_len, 14)
    # Muzzle ring
    glTranslatef(0.0, 0.0, barrel_len * 0.5 + 1.5)
    glColor3f(*(0.35*alpha, 0.35*alpha, 0.38*alpha))
    draw_manual_cylinder(4.2, 3.0, 14)
    glPopMatrix()

    glPopMatrix()

    # Draw burn flame cone (Utility ability) 
    if tank.get('burn_time', 0) > 0 and tank.get('char_type', CHAR_TANK) == CHAR_UTILITY:
        glPushMatrix()
        glTranslatef(tank['position'][0], 8, tank['position'][1])
        glRotatef(tank['body_yaw'], 0, 1, 0)
        glTranslatef(0, 0, tank_radius + 10)
        glColor3f(1.0, 0.5, 0.1)
        glBegin(GL_TRIANGLE_FAN)
        glVertex3f(0, 0, 0)
        for a in range(-35, 36, 10):
            rad = math.radians(a)
            glVertex3f(math.sin(rad) * 55, 0, math.cos(rad) * 120)
        glEnd()
        glPopMatrix()

def draw_bullet(bullet):
    glPushMatrix()
    glTranslatef(bullet['position'][0], 15, bullet['position'][1])
    glColor3f(1, 1, 0)
    draw_manual_sphere(5, 8, 8)
    glPopMatrix()

def draw_mine(mine):
    glPushMatrix()
    glTranslatef(mine['position'][0], 5, mine['position'][1])
    
    if mine['armed']:
        glColor3f(1, 0, 0)
    else:
        glColor3f(1, 0.5, 0)
        
    draw_manual_sphere(8, 10, 10)
        
    glPopMatrix()

def draw_pickup(pickup):
    # Floating effect 
    float_y = 12.0 + 2.0 * math.sin(tank_game_time * 2.0 + pickup.get('phase', 0.0))

    glPushMatrix()
    glTranslatef(pickup['position'][0], float_y, pickup['position'][1])

    ptype = pickup['type']
    label = POWERUP_CODES.get(ptype, "??")

    # Color + shape per powerup
    if ptype == SHIELD:
        glColor3f(0.2, 0.3, 1.0)
        draw_manual_sphere(10, 10, 10)
    elif ptype == SPEED_BOOST:
        glColor3f(0.2, 1.0, 0.2)
        draw_manual_cone(10, 18, 16)
    elif ptype == RAPID_FIRE:
        glColor3f(1.0, 0.2, 0.2)
        draw_manual_cube(16)
    elif ptype == MINE:
        glColor3f(1.0, 1.0, 0.2)
        draw_manual_cylinder(8, 14, 16)
    elif ptype == ENEMY_SPAWN:
        glColor3f(1.0, 0.2, 1.0)
        draw_manual_pyramid(18, 18)
    else:
        glColor3f(1, 1, 1)
        draw_manual_sphere(10, 10, 10)

    # Label above the powerup
    glColor3f(1, 1, 1)
    draw_text_3d(-4, 16, 0, label)

    glPopMatrix()


def draw_obstacle(obs):
    """Draw a single obstacle block with simple face shading (stronger 3D readability)."""
    min_x, max_x = obs['min_x'], obs['max_x']
    min_z, max_z = obs['min_z'], obs['max_z']
    h = obs.get('height', 60.0)

    cx = (min_x + max_x) * 0.5
    cz = (min_z + max_z) * 0.5
    w = (max_x - min_x)
    d = (max_z - min_z)

    col = obs.get('color', (0.55, 0.35, 0.20))

    glPushMatrix()
    glTranslatef(cx, h * 0.5, cz)
    draw_shaded_box(w, h, d, col)
    glPopMatrix()


def draw_tank_hud():
    glMatrixMode(GL_PROJECTION)
    glPushMatrix()
    glLoadIdentity()
    gluOrtho2D(0, WIN_W, 0, WIN_H)
    glMatrixMode(GL_MODELVIEW)
    glPushMatrix()
    glLoadIdentity()

    # Layout constants (keeps HUD from overlapping powerup slots)
    y1 = WIN_H - 28
    y2 = WIN_H - 52
    y3 = WIN_H - 76
    y4 = WIN_H - 100
    y5 = WIN_H - 124
    inv_bottom = WIN_H - 152
    inv_top = WIN_H - 132

    #Red HUD (left)
    rx = 30
    draw_text(rx, y1, "RED PLAYER")
    draw_text(rx, y2, f"Char: {CHAR_NAMES.get(tank_tanks[RED].get('char_type', CHAR_TANK), 'TANK')} | Lives: {tank_tanks[RED]['lives']} | HP: {max(0, tank_tanks[RED]['hp']):.0f}/{MAX_HP}")
    draw_text(rx, y3, f"SH:{max(0, tank_tanks[RED]['shield_time']):.1f}s  SP:{max(0, tank_tanks[RED]['speed_time']):.1f}s  RF:{max(0, tank_tanks[RED]['rapid_time']):.1f}s")

    if tank_tanks[RED].get('char_type', CHAR_TANK) == CHAR_UTILITY:
        draw_text(rx, y4, f"UspdCD:{max(0,tank_tanks[RED]['util_speed_cd']):.1f}s  BurnCD:{max(0,tank_tanks[RED]['burn_cd']):.1f}s  VanCD:{max(0,tank_tanks[RED]['vanish_cd']):.1f}s  AirCD:{max(0,tank_tanks[RED].get('air_cd',0)):.1f}s (T)")
    else:
        draw_text(rx, y4, f"Air Strike (T) CD:{max(0, tank_tanks[RED].get('air_cd',0)):.1f}s")

    draw_text_small(rx, y5, "Powerups (select 1-4):")
    for i, item in enumerate(tank_tanks[RED]['inventory']):
        x = rx + i * 34

        if item == SHIELD: color = (0.2, 0.3, 1.0)
        elif item == SPEED_BOOST: color = (0.2, 1.0, 0.2)
        elif item == RAPID_FIRE: color = (1.0, 0.2, 0.2)
        elif item == MINE: color = (1.0, 1.0, 0.2)
        elif item == ENEMY_SPAWN: color = (1.0, 0.2, 1.0)
        else: color = (1, 1, 1)

        glColor3f(*color)
        glBegin(GL_QUADS)
        glVertex3f(x, inv_bottom, 0.0)
        glVertex3f(x + 24, inv_bottom, 0.0)
        glVertex3f(x + 24, inv_top, 0.0)
        glVertex3f(x, inv_top, 0.0)
        glEnd()

        draw_text_small(x + 4, inv_bottom + 6, POWERUP_CODES.get(item, "??"))

        if i == tank_tanks[RED]['selected_powerup']:
            glColor3f(1, 1, 1)
            glBegin(GL_LINE_LOOP)
            glVertex3f(x - 2, inv_bottom - 2, 0.0)
            glVertex3f(x + 26, inv_bottom - 2, 0.0)
            glVertex3f(x + 26, inv_top + 2, 0.0)
            glVertex3f(x - 2, inv_top + 2, 0.0)
            glEnd()

    # Blue HUD (right)
    bx = WIN_W - 470
    inv_bx = WIN_W - 240
    draw_text(bx, y1, "BLUE PLAYER")
    draw_text(bx, y2, f"Char: {CHAR_NAMES.get(tank_tanks[BLUE].get('char_type', CHAR_TANK), 'TANK')} | Lives: {tank_tanks[BLUE]['lives']} | HP: {max(0, tank_tanks[BLUE]['hp']):.0f}/{MAX_HP}")
    draw_text(bx, y3, f"SH:{max(0, tank_tanks[BLUE]['shield_time']):.1f}s  SP:{max(0, tank_tanks[BLUE]['speed_time']):.1f}s  RF:{max(0, tank_tanks[BLUE]['rapid_time']):.1f}s")

    if tank_tanks[BLUE].get('char_type', CHAR_TANK) == CHAR_UTILITY:
        draw_text(bx, y4, f"UspdCD:{max(0,tank_tanks[BLUE]['util_speed_cd']):.1f}s  BurnCD:{max(0,tank_tanks[BLUE]['burn_cd']):.1f}s  VanCD:{max(0,tank_tanks[BLUE]['vanish_cd']):.1f}s  AirCD:{max(0,tank_tanks[BLUE].get('air_cd',0)):.1f}s (L)")
    else:
        draw_text(bx, y4, f"Air Strike (L) CD:{max(0, tank_tanks[BLUE].get('air_cd',0)):.1f}s")

    draw_text_small(inv_bx, y5, "Powerups (select 7-0):")
    for i, item in enumerate(tank_tanks[BLUE]['inventory']):
        x = inv_bx + i * 34

        if item == SHIELD: color = (0.2, 0.3, 1.0)
        elif item == SPEED_BOOST: color = (0.2, 1.0, 0.2)
        elif item == RAPID_FIRE: color = (1.0, 0.2, 0.2)
        elif item == MINE: color = (1.0, 1.0, 0.2)
        elif item == ENEMY_SPAWN: color = (1.0, 0.2, 1.0)
        else: color = (1, 1, 1)

        glColor3f(*color)
        glBegin(GL_QUADS)
        glVertex3f(x, inv_bottom, 0.0)
        glVertex3f(x + 24, inv_bottom, 0.0)
        glVertex3f(x + 24, inv_top, 0.0)
        glVertex3f(x, inv_top, 0.0)
        glEnd()

        draw_text_small(x + 4, inv_bottom + 6, POWERUP_CODES.get(item, "??"))

        if i == tank_tanks[BLUE]['selected_powerup']:
            glColor3f(1, 1, 1)
            glBegin(GL_LINE_LOOP)
            glVertex3f(x - 2, inv_bottom - 2, 0.0)
            glVertex3f(x + 26, inv_bottom - 2, 0.0)
            glVertex3f(x + 26, inv_top + 2, 0.0)
            glVertex3f(x - 2, inv_top + 2, 0.0)
            glEnd()

    # Winner / restart info
    if tank_game_state == GAME_OVER:
        if tank_winner == RED:
            draw_text(WIN_W // 2 - 80, WIN_H // 2, "RED PLAYER WINS!")
        else:
            draw_text(WIN_W // 2 - 80, WIN_H // 2, "BLUE PLAYER WINS!")
        draw_text(WIN_W // 2 - 100, WIN_H // 2 - 30, "Press R to restart")

    # Short messages (pickup / activation feedback)
    if hud_message_timer > 0 and hud_message:
        draw_text(WIN_W // 2 - 120, 70, hud_message)

    # Controls (kept concise on-screen)
    red_extra = ""
    blue_extra = ""
    if tank_tanks[RED].get('char_type', CHAR_TANK) == CHAR_UTILITY:
        red_extra = " | E speed | C burn | V vanish"
    if tank_tanks[BLUE].get('char_type', CHAR_TANK) == CHAR_UTILITY:
        blue_extra = " | I speed | K burn | O vanish"

    draw_text_small(20, 62, "CAMERA: 5/6 orbit | Z/X tilt | PgUp/PgDn zoom")
    draw_text_small(20, 46, "RED: WASD move | SPACE fire | F use powerup | 1-4 slots | T airstrike" + red_extra)
    draw_text_small(20, 30, "BLUE: Arrows move | RMB fire | LMB use powerup | 7-0 slots | L airstrike" + blue_extra)
    draw_text_small(20, 14, "Obstacles block movement/bullets | R restart | ESC menu")

    glPopMatrix()
    glMatrixMode(GL_PROJECTION)
    glPopMatrix()
    glMatrixMode(GL_MODELVIEW)

def check_collision(point1, point2, radius1, radius2):
    dx = point1[0] - point2[0]
    dz = point1[1] - point2[1]
    distance = (dx*dx + dz*dz) ** 0.5
    return distance < (radius1 + radius2)

def damage_tank(tank_id, damage):
    """Apply damage to a tank and handle death"""
    global tank_game_state, tank_winner
    
    tank = tank_tanks[tank_id]
    
    # Ignore damage if invulnerable or shielded
    if tank['invulnerable_timer'] > 0 or tank['shield_time'] > 0:
        return False
    
    tank['hp'] -= damage
    
    if tank['hp'] <= 0:
        tank['hp'] = 0
        tank['lives'] -= 1
        tank['alive'] = False
        tank['respawn_timer'] = 2.0
        
        if tank['lives'] <= 0:
            tank_game_state = GAME_OVER
            tank_winner = 1 - tank_id
            return True
            
        # Find safe respawn position
        other_tank = tank_tanks[1 - tank_id]
        attempts = 0
        while attempts < 20:
            x = random.randint(tank_arena_bounds[0] + 100, tank_arena_bounds[1] - 100)
            z = random.randint(tank_arena_bounds[2] + 100, tank_arena_bounds[3] - 100)
            
            dx = x - other_tank['position'][0]
            dz = z - other_tank['position'][1]
            dist = math.sqrt(dx*dx + dz*dz)
            
            if dist >= SAFE_RESPAWN_DISTANCE and (not collides_any_obstacle([x, z], tank_radius)):
                tank['position'] = [x, z]
                break
            attempts += 1
        
        # Reset tank state
        tank['hp'] = MAX_HP
        tank['shield_time'] = 0
        tank['speed_time'] = 0
        tank['rapid_time'] = 0
        tank['inventory'] = []
        tank['invulnerable_timer'] = 3.0  # 3 seconds invulnerability
        
        return True
    
    return False

def update_tank(tank, controls, dt, player_id):
    if not tank['alive']:
        if tank['respawn_timer'] > 0:
            tank['respawn_timer'] -= dt
            if tank['respawn_timer'] <= 0:
                tank['alive'] = True
        return
    # Update invulnerability timer
    if tank.get('invulnerable_timer', 0) > 0:
        tank['invulnerable_timer'] = max(0.0, tank['invulnerable_timer'] - dt)
    effective_speed = tank_speed
    if tank['speed_time'] > 0:
        effective_speed *= 1.5
    if tank.get('util_speed_time', 0) > 0:
        effective_speed *= UTIL_SPEED_MULT
        
    fire_cooldown = 0.5
    if tank['rapid_time'] > 0:
        fire_cooldown /= 3
        
    if tank['shield_time'] > 0:
        tank['shield_time'] -= dt
    if tank['speed_time'] > 0:
        tank['speed_time'] -= dt
    if tank['rapid_time'] > 0:
        tank['rapid_time'] -= dt

    if tank.get('util_speed_time', 0) > 0:
        tank['util_speed_time'] -= dt
    if tank.get('util_speed_cd', 0) > 0:
        tank['util_speed_cd'] -= dt

    if tank.get('burn_time', 0) > 0:
        tank['burn_time'] -= dt
    if tank.get('burn_cd', 0) > 0:
        tank['burn_cd'] -= dt

    if tank.get('vanish_cd', 0) > 0:
        tank['vanish_cd'] -= dt

    if tank.get('air_cd', 0) > 0:
        tank['air_cd'] -= dt

    # Clamp timers/cooldowns
    for _k in ('shield_time','speed_time','rapid_time','enemy_cooldown','util_speed_time','util_speed_cd','burn_time','burn_cd','vanish_cd','air_cd'):
        if _k in tank:
            tank[_k] = max(0.0, tank[_k])
        
    if tank['enemy_cooldown'] > 0:
        tank['enemy_cooldown'] -= dt
        
    if controls['left']:
        tank['body_yaw'] += tank_rotation_speed * dt * float(controls['left'])
    if controls['right']:
        tank['body_yaw'] -= tank_rotation_speed * dt * float(controls['right'])
        
    if controls['forward']:
        angle_rad = math.radians(tank['body_yaw'])
        tank['position'][0] += math.sin(angle_rad) * effective_speed * dt * float(controls['forward'])
        tank['position'][1] += math.cos(angle_rad) * effective_speed * dt * float(controls['forward'])
    if controls['backward']:
        angle_rad = math.radians(tank['body_yaw'])
        tank['position'][0] -= math.sin(angle_rad) * effective_speed * dt * float(controls['backward'])
        tank['position'][1] -= math.cos(angle_rad) * effective_speed * dt * float(controls['backward'])
        
    if controls['fire'] and time.time() - tank['last_fire_time'] > fire_cooldown:
        angle_rad = math.radians(tank['body_yaw'])
        bullet_x = tank['position'][0] + math.sin(angle_rad) * (tank_radius + barrel_length)
        bullet_z = tank['position'][1] + math.cos(angle_rad) * (tank_radius + barrel_length)
        
        bullet_vx = math.sin(angle_rad) * bullet_speed
        bullet_vz = math.cos(angle_rad) * bullet_speed
        
        tank_bullets.append({
            'position': [bullet_x, bullet_z],
            'velocity': [bullet_vx, bullet_vz],
            'owner': player_id
        })
        
        tank['last_fire_time'] = time.time()
        
    tank['position'][0] = max(tank_arena_bounds[0] + tank_radius, min(tank_arena_bounds[1] - tank_radius, tank['position'][0]))
    tank['position'][1] = max(tank_arena_bounds[2] + tank_radius, min(tank_arena_bounds[3] - tank_radius, tank['position'][1]))

def update_bullets(dt):
    i = 0
    while i < len(tank_bullets):
        tank_bullets[i]['position'][0] += tank_bullets[i]['velocity'][0] * dt
        tank_bullets[i]['position'][1] += tank_bullets[i]['velocity'][1] * dt
        
        if (tank_bullets[i]['position'][0] < tank_arena_bounds[0] or tank_bullets[i]['position'][0] > tank_arena_bounds[1] or
            tank_bullets[i]['position'][1] < tank_arena_bounds[2] or tank_bullets[i]['position'][1] > tank_arena_bounds[3]):
            tank_bullets.pop(i)
            continue

        # Bullet vs Obstacles
        if collides_any_obstacle(tank_bullets[i]['position'], bullet_radius * 0.6):
            tank_bullets.pop(i)
            continue
            
        collision_occurred = False
        for j, tank in enumerate(tank_tanks):
            if tank['alive'] and check_collision(tank_bullets[i]['position'], tank['position'], bullet_radius, tank_radius):
                if tank_bullets[i]['owner'] != j:
                    damage_tank(j, BULLET_DAMAGE)
                    tank_bullets.pop(i)
                    collision_occurred = True
                    break
                    
        if collision_occurred:
            continue
            
        collision_occurred = False
        j = 0
        while j < len(tank_enemies):
            enemy = tank_enemies[j]
            if enemy.alive and check_collision(tank_bullets[i]['position'], [enemy.x, enemy.z], bullet_radius, enemy.size):
                if tank_bullets[i]['owner'] != enemy.owner_id:
                    enemy.alive = False
                    tank_bullets.pop(i)
                    collision_occurred = True
                    break
            j += 1
            
        if collision_occurred:
            continue
            
        i += 1

def update_mines(dt):
    i = 0
    while i < len(tank_mines):
        tank_mines[i]['time_to_expire'] -= dt
        
        if not tank_mines[i]['armed'] and tank_mines[i]['time_to_expire'] < 3.25:
            tank_mines[i]['armed'] = True
            
        if tank_mines[i]['time_to_expire'] <= 0:
            for j, tank in enumerate(tank_tanks):
                if tank['alive'] and check_collision(tank_mines[i]['position'], tank['position'], mine_radius, tank_radius):
                    damage_tank(j, MINE_DAMAGE)
            tank_mines.pop(i)
            continue
            
        i += 1

def update_enemies(dt):
    i = 0
    while i < len(tank_enemies):
        enemy = tank_enemies[i]
        enemy.move(dt)
        
        if not enemy.alive:
            tank_enemies.pop(i)
            continue
            
        target_tank = tank_tanks[enemy.target_id]
        if target_tank['alive'] and check_collision([enemy.x, enemy.z], target_tank['position'], enemy.size, tank_radius):
            # Apply continuous damage instead of instant death
            damage_tank(enemy.target_id, MINION_DAMAGE_PER_SEC * dt)
            
        i += 1

def update_pickups(dt):
    global tank_last_pickup_time, tank_pickup_interval, hud_message, hud_message_timer

    tank_last_pickup_time += dt
    if tank_last_pickup_time >= tank_pickup_interval:
        valid_position = False
        x = 0.0
        z = 0.0
        for _attempt in range(60):
            x = random.uniform(tank_arena_bounds[0] + 20, tank_arena_bounds[1] - 20)
            z = random.uniform(tank_arena_bounds[2] + 20, tank_arena_bounds[3] - 20)

            valid_position = True

            # Not too close to tanks
            for tank in tank_tanks:
                if tank['alive'] and check_collision([x, z], tank['position'], 20, tank_radius * 2):
                    valid_position = False
                    break

            # Avoid obstacles
            if valid_position and collides_any_obstacle([x, z], 28):
                valid_position = False

            # Avoid stacking on other pickups
            if valid_position:
                for pickup in tank_pickups:
                    if check_collision([x, z], pickup['position'], 20, 20):
                        valid_position = False
                        break

            if valid_position:
                break

        if valid_position:
            powerup_type = random.randint(0, 4)
            tank_pickups.append({
                'position': [x, z],
                'type': powerup_type,
                'phase': random.uniform(0.0, 2.0 * math.pi)
            })

        tank_last_pickup_time = 0
        tank_pickup_interval = random.uniform(6, 12)

    i = 0
    while i < len(tank_pickups):
        collected = False
        for tank_id, tank in enumerate(tank_tanks):
            if tank['alive'] and len(tank['inventory']) < 4 and check_collision(tank_pickups[i]['position'], tank['position'], 10, tank_radius):
                ptype = tank_pickups[i]['type']
                tank['inventory'].append(ptype)
                who = 'RED' if tank_id == RED else 'BLUE'
                code = POWERUP_CODES.get(ptype, '??')
                hud_message = f"{who} picked up {code} ({POWERUP_NAMES.get(ptype, '?')})"
                hud_message_timer = 2.0
                collected = True
                break

        if collected:
            tank_pickups.pop(i)
        else:
            i += 1



def drop_mine(player_id):
    """Drop a timed mine near the player's tank """
    global tank_mines

    tank = tank_tanks[player_id]
    if not tank['alive']:
        return False

    # Drop slightly behind the tank
    ang = math.radians(tank['body_yaw'])
    back_x = tank['position'][0] - math.sin(ang) * (tank_radius + 18)
    back_z = tank['position'][1] - math.cos(ang) * (tank_radius + 18)

    # Find a nearby free spot if inside obstacle
    candidates = [(back_x, back_z), (tank['position'][0], tank['position'][1])]
    for r in (20, 35, 50):
        for a in range(0, 360, 45):
            ra = math.radians(a)
            candidates.append((back_x + math.cos(ra) * r, back_z + math.sin(ra) * r))

    for x, z in candidates:
        # Keep inside arena bounds
        if x < tank_arena_bounds[0] + 15 or x > tank_arena_bounds[1] - 15:
            continue
        if z < tank_arena_bounds[2] + 15 or z > tank_arena_bounds[3] - 15:
            continue
        if collides_any_obstacle([x, z], 12):
            continue

        tank_mines.append({
            'position': [x, z],
            'time_to_expire': 4.0,  # arms after ~0.75s then explodes at 0 
            'armed': False
        })
        return True

    return False


def use_powerup(tank, player_id):
    global hud_message, hud_message_timer

    if not tank['inventory']:
        hud_message = "No powerup in inventory"
        hud_message_timer = 1.5
        return

    # Clamp selected index
    tank['selected_powerup'] = max(0, min(tank['selected_powerup'], len(tank['inventory']) - 1))
    powerup_type = tank['inventory'][tank['selected_powerup']]
    code = POWERUP_CODES.get(powerup_type, "??")

    activated = True
    if powerup_type == SHIELD:
        tank['shield_time'] = 3.0
    elif powerup_type == SPEED_BOOST:
        tank['speed_time'] = 4.0
    elif powerup_type == RAPID_FIRE:
        tank['rapid_time'] = 5.0
    elif powerup_type == MINE:
        if not drop_mine(player_id):
            activated = False
    elif powerup_type == ENEMY_SPAWN:
        if tank['enemy_cooldown'] > 0:
            activated = False
        else:
            spawn_enemy(player_id)
            tank['enemy_cooldown'] = 10.0
    else:
        activated = False

    who = "RED" if player_id == RED else "BLUE"
    if activated:
        tank['inventory'].pop(tank['selected_powerup'])
        if tank['selected_powerup'] >= len(tank['inventory']):
            tank['selected_powerup'] = max(0, len(tank['inventory']) - 1)
        hud_message = f"{who} activated {code} ({POWERUP_NAMES.get(powerup_type, '?')})"
    else:
        if powerup_type == ENEMY_SPAWN and tank['enemy_cooldown'] > 0:
            hud_message = f"{who} EN cooldown: {tank['enemy_cooldown']:.1f}s"
        else:
            hud_message = f"{who} couldn't activate {code} ({POWERUP_NAMES.get(powerup_type, '?')})"
    hud_message_timer = 2.0


def spawn_enemy(player_id):
    if tank_tanks[player_id]['enemy_cooldown'] <= 0:
        tank_enemies.append(Enemy(player_id))
        tank_tanks[player_id]['enemy_cooldown'] = 10.0



# UTILITY CHARACTER ABILITIES 
def _is_utility(player_id):
    return tank_tanks[player_id].get('char_type', CHAR_TANK) == CHAR_UTILITY

def _set_hud(msg, duration=2.0):
    global hud_message, hud_message_timer
    hud_message = msg
    hud_message_timer = duration

def activate_utility_speed(player_id):
    """Temporary movement boost (separate from Speed Boost powerup)."""
    tank = tank_tanks[player_id]
    if not _is_utility(player_id) or not tank['alive'] or tank['respawn_timer'] > 0:
        return
    if tank.get('util_speed_cd', 0) > 0:
        who = 'RED' if player_id == RED else 'BLUE'
        _set_hud(f"{who} Speed CD: {tank['util_speed_cd']:.1f}s", 1.5)
        return
    tank['util_speed_time'] = UTIL_SPEED_DURATION
    tank['util_speed_cd'] = UTIL_SPEED_COOLDOWN
    who = 'RED' if player_id == RED else 'BLUE'
    _set_hud(f"{who} activated SPEED (Utility)")

def activate_utility_burn(player_id):
    """Burn attack: continuous damage while active and aimed; very strong vs minions."""
    tank = tank_tanks[player_id]
    if not _is_utility(player_id) or not tank['alive'] or tank['respawn_timer'] > 0:
        return
    if tank.get('burn_cd', 0) > 0:
        who = 'RED' if player_id == RED else 'BLUE'
        _set_hud(f"{who} Burn CD: {tank['burn_cd']:.1f}s", 1.5)
        return
    tank['burn_time'] = UTIL_BURN_DURATION
    tank['burn_cd'] = UTIL_BURN_COOLDOWN
    who = 'RED' if player_id == RED else 'BLUE'
    _set_hud(f"{who} activated BURN")

def _try_safe_teleport(pos):
    """Return True if pos is inside arena and not colliding with obstacles."""
    x, z = pos
    if x < tank_arena_bounds[0] + tank_radius or x > tank_arena_bounds[1] - tank_radius:
        return False
    if z < tank_arena_bounds[2] + tank_radius or z > tank_arena_bounds[3] - tank_radius:
        return False
    if collides_any_obstacle([x, z], tank_radius):
        return False
    return True

def activate_utility_vanish(player_id):
    """Teleport behind opponent + deal a burst of damage."""
    tank = tank_tanks[player_id]
    if not _is_utility(player_id) or not tank['alive'] or tank['respawn_timer'] > 0:
        return
    if tank.get('vanish_cd', 0) > 0:
        who = 'RED' if player_id == RED else 'BLUE'
        _set_hud(f"{who} Vanish CD: {tank['vanish_cd']:.1f}s", 1.5)
        return

    enemy_id = BLUE if player_id == RED else RED
    enemy = tank_tanks[enemy_id]
    if not enemy['alive']:
        return

    # Behind opponent based on opponent yaw
    ang = math.radians(enemy['body_yaw'])
    fx, fz = math.sin(ang), math.cos(ang)
    base_x = enemy['position'][0] - fx * UTIL_VANISH_OFFSET
    base_z = enemy['position'][1] - fz * UTIL_VANISH_OFFSET

    # Try a few nearby offsets if blocked
    candidates = [
        (base_x, base_z),
        (base_x + 60, base_z),
        (base_x - 60, base_z),
        (base_x, base_z + 60),
        (base_x, base_z - 60),
        (base_x + 60, base_z + 60),
        (base_x - 60, base_z - 60),
        (base_x + 60, base_z - 60),
        (base_x - 60, base_z + 60),
    ]
    dest = None
    for cx, cz in candidates:
        if _try_safe_teleport((cx, cz)):
            dest = [cx, cz]
            break

    if dest is None:
        who = 'RED' if player_id == RED else 'BLUE'
        _set_hud(f"{who} Vanish blocked", 1.5)
        return

    # Teleport
    tank['position'] = dest
    tank['invulnerable_timer'] = max(tank.get('invulnerable_timer', 0), 0.6)

    # Burst damage to opponent if close enough after teleport
    if check_collision(tank['position'], enemy['position'], tank_radius + 10, tank_radius + 10):
        # If we end up too close, back off slightly to avoid overlap
        tank['position'][0] -= fx * 40
        tank['position'][1] -= fz * 40

    # Vanish  (movement/positioning tool)

    tank['vanish_cd'] = UTIL_VANISH_COOLDOWN
    who = 'RED' if player_id == RED else 'BLUE'
    _set_hud(f"{who} VANISH!")


# AIR STRIKE SYSTEM

def activate_airstrike(player_id):
    """Call an air strike on the opponent's current position (with warning delay)."""
    global tank_airstrikes
    if tank_game_state != PLAYING:
        return
    tank = tank_tanks[player_id]
    if not tank.get('alive', True) or tank.get('respawn_timer', 0) > 0:
        return

    if tank.get('air_cd', 0) > 0:
        who = 'RED' if player_id == RED else 'BLUE'
        _set_hud(f"{who} AirStrike CD: {tank['air_cd']:.1f}s", 1.5)
        return

    enemy_id = BLUE if player_id == RED else RED
    target = tank_tanks[enemy_id]['position'][:]

    tank_airstrikes.append({
        'owner': player_id,
        'target': target,
        'state': 'warning',
        't': AIRSTRIKE_WARNING_TIME,
        'fx_t': 0.0
    })

    tank['air_cd'] = AIRSTRIKE_COOLDOWN
    who = 'RED' if player_id == RED else 'BLUE'
    _set_hud(f"{who} called AIR STRIKE!", 2.0)

def _airstrike_damage(dist):
    if dist >= AIRSTRIKE_RADIUS:
        return 0.0
    # Linear falloff from center to edge
    a = max(0.0, 1.0 - dist / AIRSTRIKE_RADIUS)
    return AIRSTRIKE_DMG_EDGE + (AIRSTRIKE_DMG_CENTER - AIRSTRIKE_DMG_EDGE) * a


def _gen_lightning_bolts(tx, tz, top_y=260.0, segments=8, spread=38.0, count=2):
    """Generate a couple of jagged lightning bolts (list of point lists) from sky to target."""
    bolts = []
    for _ in range(count):
        pts = []
        x, z = tx, tz
        y = top_y
        pts.append((x, y, z))
        for s in range(segments):
            t = (s + 1) / segments
            y = top_y * (1.0 - t)
            # Larger jitter near top, smaller near ground
            jitter = spread * (1.0 - t) + 6.0
            x = tx + random.uniform(-jitter, jitter)
            z = tz + random.uniform(-jitter, jitter)
            pts.append((x, y, z))
        pts.append((tx, 1.0, tz))
        bolts.append(pts)
    return bolts

def update_airstrikes(dt):
    """Update timers; apply damage on impact."""
    global tank_airstrikes
    if not tank_airstrikes or dt <= 0:
        return

    i = 0
    while i < len(tank_airstrikes):
        a = tank_airstrikes[i]
        if a['state'] == 'warning':
            a['t'] -= dt
            if a['t'] <= 0.0:
                # IMPACT!
                tx, tz = a['target']
                # Damage tanks in radius
                for tid in (RED, BLUE):
                    tank = tank_tanks[tid]
                    if not tank.get('alive', True):
                        continue
                    dx = tank['position'][0] - tx
                    dz = tank['position'][1] - tz
                    dist = math.sqrt(dx*dx + dz*dz)
                    dmg = _airstrike_damage(dist)
                    if dmg > 0:
                        damage_tank(tid, dmg)

                # Kill minions in radius
                for enemy in tank_enemies:
                    if not enemy.alive:
                        continue
                    dx = enemy.x - tx
                    dz = enemy.z - tz
                    if math.sqrt(dx*dx + dz*dz) <= AIRSTRIKE_RADIUS:
                        enemy.alive = False

                # Detonate mines in radius 
                for mine in tank_mines:
                    dx = mine['position'][0] - tx
                    dz = mine['position'][1] - tz
                    if math.sqrt(dx*dx + dz*dz) <= AIRSTRIKE_RADIUS:
                        mine['time_to_expire'] = min(mine['time_to_expire'], 0.05)

                a['state'] = 'impact'
                a['fx_t'] = AIRSTRIKE_FX_TIME
                a['bolts'] = _gen_lightning_bolts(tx, tz)
            i += 1
            continue

        if a['state'] == 'impact':
            a['fx_t'] -= dt
            if a['fx_t'] <= 0.0:
                tank_airstrikes.pop(i)
                continue
            i += 1
            continue

        # Unknown state -> remove
        tank_airstrikes.pop(i)

def _draw_circle_world(cx, cy, cz, r, segments=40, filled=False):
    if filled:
        glBegin(GL_TRIANGLE_FAN)
        glVertex3f(cx, cy, cz)
        for k in range(segments + 1):
            ang = 2.0 * math.pi * k / segments
            glVertex3f(cx + math.cos(ang) * r, cy, cz + math.sin(ang) * r)
        glEnd()
    else:
        glBegin(GL_LINE_LOOP)
        for k in range(segments):
            ang = 2.0 * math.pi * k / segments
            glVertex3f(cx + math.cos(ang) * r, cy, cz + math.sin(ang) * r)
        glEnd()

def draw_airstrikes():
    """Render warning marker + impact effect."""
    if not tank_airstrikes:
        return

    for a in tank_airstrikes:
        tx, tz = a['target'][0], a['target'][1]
        y = 1.0

        if a['state'] == 'warning':
            # Pulsing warning ring
            pulse = 0.6 + 0.4 * math.sin(tank_game_time * 6.0)
            glColor3f(1.0, 0.2, 0.2)
            _draw_circle_world(tx, y, tz, AIRSTRIKE_RADIUS * (0.85 + 0.15 * pulse), segments=48, filled=False)
            # Inner ring
            glColor3f(1.0, 0.6, 0.2)
            _draw_circle_world(tx, y, tz, AIRSTRIKE_RADIUS * 0.35, segments=32, filled=False)
            # Crosshair
            glColor3f(0.9, 0.1, 0.1)
            glBegin(GL_LINES)
            glVertex3f(tx - 25, y, tz); glVertex3f(tx + 25, y, tz)
            glVertex3f(tx, y, tz - 25); glVertex3f(tx, y, tz + 25)
            glEnd()

        elif a['state'] == 'impact':
            # Expanding blast ring + vertical beam
            prog = 1.0 - max(0.0, a['fx_t']) / AIRSTRIKE_FX_TIME
            ring_r = AIRSTRIKE_RADIUS * prog
            glColor3f(1.0, 1.0, 0.2)
            _draw_circle_world(tx, y + 0.2, tz, ring_r, segments=48, filled=False)

            # Beam
            glColor3f(1.0, 0.95, 0.4)
            glBegin(GL_LINES)
            for off in (-6, 0, 6):
                glVertex3f(tx + off, y, tz)
                glVertex3f(tx + off, 260, tz)
            glEnd()

            # Thunder / lightning bolts (jagged)
            bolts = a.get('bolts', [])
            glColor3f(0.9, 0.95, 1.0)
            for pts in bolts:
                glBegin(GL_LINE_STRIP)
                for (bx, by, bz) in pts:
                    glVertex3f(bx, by, bz)
                glEnd()

            # Extra ground flash cross
            glColor3f(1.0, 1.0, 1.0)
            glBegin(GL_LINES)
            glVertex3f(tx - 18, y + 0.3, tz); glVertex3f(tx + 18, y + 0.3, tz)
            glVertex3f(tx, y + 0.3, tz - 18); glVertex3f(tx, y + 0.3, tz + 18)
            glEnd()


def apply_burn_effects(dt):
    """Apply burn damage to opponent + remove nearby minions."""
    if dt <= 0:
        return

    cos_thresh = math.cos(math.radians(UTIL_BURN_HALF_ANGLE_DEG))

    # 1) Burn vs opponent (cone in front)
    for attacker_id in (RED, BLUE):
        attacker = tank_tanks[attacker_id]
        if attacker.get('burn_time', 0) <= 0 or not attacker['alive']:
            continue

        enemy_id = BLUE if attacker_id == RED else RED
        enemy = tank_tanks[enemy_id]
        if not enemy['alive']:
            continue

        dx = enemy['position'][0] - attacker['position'][0]
        dz = enemy['position'][1] - attacker['position'][1]
        dist = math.sqrt(dx*dx + dz*dz)
        if dist <= 1e-6 or dist > UTIL_BURN_RANGE:
            continue

        ang = math.radians(attacker['body_yaw'])
        fx, fz = math.sin(ang), math.cos(ang)
        dot = (dx/dist) * fx + (dz/dist) * fz
        if dot >= cos_thresh:
            damage_tank(enemy_id, UTIL_BURN_DPS * dt)

    # 2) Burn vs minions (strong): kill minions close to the burning tank
    for attacker_id in (RED, BLUE):
        attacker = tank_tanks[attacker_id]
        if attacker.get('burn_time', 0) <= 0 or not attacker['alive']:
            continue

        for enemy in tank_enemies:
            ex = enemy.x - attacker['position'][0]
            ez = enemy.z - attacker['position'][1]
            if (ex*ex + ez*ez) ** 0.5 <= UTIL_BURN_MINION_KILL_RANGE:
                enemy.alive = False

#  TANK INPUT HANDLING 

def keyboard_tank(key, x, y):
    global tank_game_state
    
    if isinstance(key, bytes):
        key = key.decode('utf-8').lower()
    
    if key == '\x1b':
        return_to_menu()
        return
    
    if key == 'r' and tank_game_state == GAME_OVER:
        reset_tank_game()
        return
    
    if key == 'w':
        _mark_ascii('w')
    elif key == 's':
        _mark_ascii('s')
    elif key == 'a':
        _mark_ascii('a')
    elif key == 'd':
        _mark_ascii('d')
    elif key == ' ':
        _mark_ascii(' ')
    elif key == 'f':
        use_powerup(tank_tanks[RED], RED)
    elif key == 'e':
        activate_utility_speed(RED)
    elif key == 'c':
        activate_utility_burn(RED)
    elif key == 'v':
        activate_utility_vanish(RED)
    elif key == 't':
        activate_airstrike(RED)
    elif key in ['1', '2', '3', '4']:
        idx = int(key) - 1
        if idx < len(tank_tanks[RED]['inventory']):
            tank_tanks[RED]['selected_powerup'] = idx


    elif key == 'i':
        activate_utility_speed(BLUE)
    elif key == 'k':
        activate_utility_burn(BLUE)
    elif key == 'o':
        activate_utility_vanish(BLUE)
    elif key == 'l':
        activate_airstrike(BLUE)

    elif key in ['7', '8', '9', '0']:
        idx = ['7', '8', '9', '0'].index(key)
        if idx < len(tank_tanks[BLUE]['inventory']):
            tank_tanks[BLUE]['selected_powerup'] = idx
    # --- CAMERA (visual only) ---
    # Orbit / tilt with normal keys 
    if key == '5':
        _mark_ascii('5')
    elif key == '6':
        _mark_ascii('6')
    elif key == 'z':
        _mark_ascii('z')
    elif key == 'x':
        _mark_ascii('x')



def special_tank(key, x, y):
    # Blue movement (arrow keys)
    if key == GLUT_KEY_UP:
        _mark_special(GLUT_KEY_UP)
    elif key == GLUT_KEY_DOWN:
        _mark_special(GLUT_KEY_DOWN)
    elif key == GLUT_KEY_LEFT:
        _mark_special(GLUT_KEY_LEFT)
    elif key == GLUT_KEY_RIGHT:
        _mark_special(GLUT_KEY_RIGHT)

    # Camera zoom (PageUp/PageDown)
    elif key == KEY_PAGE_UP:
        _mark_special(KEY_PAGE_UP)
    elif key == KEY_PAGE_DOWN:
        _mark_special(KEY_PAGE_DOWN)




def mouse_tank(button, state, x, y):
    if button == GLUT_RIGHT_BUTTON and state == GLUT_DOWN:
        tank_blue_controls['fire'] = True
    elif button == GLUT_RIGHT_BUTTON and state == GLUT_UP:
        tank_blue_controls['fire'] = False
    elif button == GLUT_LEFT_BUTTON and state == GLUT_DOWN:
        use_powerup(tank_tanks[BLUE], BLUE)

# TANK LOGIC & DISPLAY

def reset_tank_camera():
    """Reset orbit camera to the default view ."""
    tank_camera["yaw"] = math.pi / 2.0
    tank_camera["pitch"] = 0.82
    tank_camera["dist"] = 1240.0


def update_tank_camera(dt):
    """Update orbit camera based on held camera keys (orbit/tilt/zoom)."""
    yaw_speed = 1.2
    pitch_speed = 0.85
    zoom_speed = 520.0

    if tank_cam_keys["yaw_left"]:
        tank_camera["yaw"] += yaw_speed * dt * float(tank_cam_keys["yaw_left"])
    if tank_cam_keys["yaw_right"]:
        tank_camera["yaw"] -= yaw_speed * dt * float(tank_cam_keys["yaw_right"])
    if tank_cam_keys["pitch_up"]:
        tank_camera["pitch"] += pitch_speed * dt * float(tank_cam_keys["pitch_up"])
    if tank_cam_keys["pitch_down"]:
        tank_camera["pitch"] -= pitch_speed * dt * float(tank_cam_keys["pitch_down"])
    if tank_cam_keys["zoom_in"]:
        tank_camera["dist"] -= zoom_speed * dt * float(tank_cam_keys["zoom_in"])
    if tank_cam_keys["zoom_out"]:
        tank_camera["dist"] += zoom_speed * dt * float(tank_cam_keys["zoom_out"])

    # Clamp pitch & distance to keep a stable view.
    tank_camera["pitch"] = max(0.35, min(1.25, tank_camera["pitch"]))
    tank_camera["dist"] = max(820.0, min(1800.0, tank_camera["dist"]))


def setup_tank_camera():
    """Perspective orbit camera (Task_2-like): rotate around arena and tilt up/down."""
    glMatrixMode(GL_PROJECTION)
    glLoadIdentity()
    aspect = WIN_W / float(WIN_H) if WIN_H else 1.0
    gluPerspective(65.0, aspect, 1.0, 3000.0)

    glMatrixMode(GL_MODELVIEW)
    glLoadIdentity()

    yaw = tank_camera["yaw"]
    pitch = tank_camera["pitch"]
    dist = tank_camera["dist"]

    # Orbit around arena center (0,0,0)
    tx, ty, tz = 0.0, 0.0, 0.0
    cx = tx + math.cos(yaw) * math.cos(pitch) * dist
    cz = tz + math.sin(yaw) * math.cos(pitch) * dist
    cy = ty + math.sin(pitch) * dist

    gluLookAt(cx, cy, cz,   tx, ty, tz,   0.0, 1.0, 0.0)


def reset_tank_game():
    global tank_game_state, tank_tanks, tank_bullets, tank_mines, tank_pickups, tank_enemies, tank_airstrikes, tank_last_pickup_time, tank_winner, tank_game_time
    
    tank_game_state = PLAYING
    tank_winner = None
    tank_game_time = 0.0

    init_obstacles()
    
    tank_tanks[RED] = {
        'position': [-300, 0],
        'body_yaw': 0,
        'alive': True,
        'lives': 5,
        'hp': MAX_HP,
        'respawn_timer': 0,
        'invulnerable_timer': 0,
        'inventory': [],
        'selected_powerup': 0,
        'shield_time': 0,
        'speed_time': 0,
        'rapid_time': 0,
        'fire_cooldown': 0.5,
        'last_fire_time': 0,
        'enemy_cooldown': 0,
        'util_speed_time': 0,
        'util_speed_cd': 0,
        'burn_time': 0,
        'burn_cd': 0,
        'vanish_cd': 0,
        'air_cd': 0,
        'char_type': selected_char[RED]
    }
    
    tank_tanks[BLUE] = {
        'position': [300, 0],
        'body_yaw': 180,
        'alive': True,
        'lives': 5,
        'hp': MAX_HP,
        'respawn_timer': 0,
        'invulnerable_timer': 0,
        'inventory': [],
        'selected_powerup': 0,
        'shield_time': 0,
        'speed_time': 0,
        'rapid_time': 0,
        'fire_cooldown': 0.5,
        'last_fire_time': 0,
        'enemy_cooldown': 0,
        'util_speed_time': 0,
        'util_speed_cd': 0,
        'burn_time': 0,
        'burn_cd': 0,
        'vanish_cd': 0,
        'air_cd': 0,
        'char_type': selected_char[BLUE]
    }
    
    tank_bullets = []
    tank_mines = []
    tank_pickups = []
    tank_enemies = []
    tank_airstrikes = []
    tank_last_pickup_time = 0
    reset_tank_camera()  # reset orbit view

tank_last_time = time.time()

def idle_tank():
    global tank_last_time, tank_game_time, hud_message_timer

    current_time = time.time()
    dt = current_time - tank_last_time
    tank_last_time = current_time

    # compute held controls (no key-up callbacks)
    
    if IS_WINDOWS:
        tank_red_controls['forward']  = _smooth(tank_red_controls['forward'],  1.0 if _vk_down(VK_W) else 0.0, dt)
        tank_red_controls['backward'] = _smooth(tank_red_controls['backward'], 1.0 if _vk_down(VK_S) else 0.0, dt)
        tank_red_controls['left']     = _smooth(tank_red_controls['left'],     1.0 if _vk_down(VK_A) else 0.0, dt)
        tank_red_controls['right']    = _smooth(tank_red_controls['right'],    1.0 if _vk_down(VK_D) else 0.0, dt)
        tank_red_controls['fire']     = _vk_down(VK_SPACE)

        tank_blue_controls['forward']  = _smooth(tank_blue_controls['forward'],  1.0 if _vk_down(VK_UP) else 0.0, dt)
        tank_blue_controls['backward'] = _smooth(tank_blue_controls['backward'], 1.0 if _vk_down(VK_DOWN) else 0.0, dt)
        tank_blue_controls['left']     = _smooth(tank_blue_controls['left'],     1.0 if _vk_down(VK_LEFT) else 0.0, dt)
        tank_blue_controls['right']    = _smooth(tank_blue_controls['right'],    1.0 if _vk_down(VK_RIGHT) else 0.0, dt)
        # Blue fire stays on right mouse button (handled in mouse callback)
        tank_blue_controls['fire']     = tank_blue_controls.get('fire', False)

        # Camera orbit controls (visual only)
        tank_cam_keys["yaw_left"]   = 1.0 if _vk_down(VK_5) else 0.0
        tank_cam_keys["yaw_right"]  = 1.0 if _vk_down(VK_6) else 0.0
        tank_cam_keys["pitch_down"] = 1.0 if _vk_down(VK_Z) else 0.0
        tank_cam_keys["pitch_up"]   = 1.0 if _vk_down(VK_X) else 0.0
        tank_cam_keys["zoom_in"]    = 1.0 if _vk_down(VK_PRIOR) else 0.0
        tank_cam_keys["zoom_out"]   = 1.0 if _vk_down(VK_NEXT) else 0.0
    else:
        # Fallback: Smooth analog-style movement using key-repeat timestamps.
        tank_red_controls['forward']  = _smooth(tank_red_controls['forward'],  _held_ascii('w', current_time), dt)
        tank_red_controls['backward'] = _smooth(tank_red_controls['backward'], _held_ascii('s', current_time), dt)
        tank_red_controls['left']     = _smooth(tank_red_controls['left'],     _held_ascii('a', current_time), dt)
        tank_red_controls['right']    = _smooth(tank_red_controls['right'],    _held_ascii('d', current_time), dt)
        tank_red_controls['fire']     = (_held_ascii(' ', current_time) > 0.5)

        tank_blue_controls['forward']  = _smooth(tank_blue_controls['forward'],  _held_special(GLUT_KEY_UP, current_time), dt)
        tank_blue_controls['backward'] = _smooth(tank_blue_controls['backward'], _held_special(GLUT_KEY_DOWN, current_time), dt)
        tank_blue_controls['left']     = _smooth(tank_blue_controls['left'],     _held_special(GLUT_KEY_LEFT, current_time), dt)
        tank_blue_controls['right']    = _smooth(tank_blue_controls['right'],    _held_special(GLUT_KEY_RIGHT, current_time), dt)
        tank_blue_controls['fire']     = tank_blue_controls.get('fire', False)

        # Camera orbit controls (visual only)
        tank_cam_keys["yaw_left"]   = _held_ascii('5', current_time)
        tank_cam_keys["yaw_right"]  = _held_ascii('6', current_time)
        tank_cam_keys["pitch_down"] = _held_ascii('z', current_time)
        tank_cam_keys["pitch_up"]   = _held_ascii('x', current_time)
        tank_cam_keys["zoom_in"]    = _held_special(KEY_PAGE_UP, current_time)
        tank_cam_keys["zoom_out"]   = _held_special(KEY_PAGE_DOWN, current_time)

# Camera orbit controls (visual only)
    update_tank_camera(dt)

    if hud_message_timer > 0:
        hud_message_timer = max(0.0, hud_message_timer - dt)

    if tank_game_state == PLAYING:
        tank_game_time += dt

        prev_red = tank_tanks[RED]['position'][:]
        prev_blue = tank_tanks[BLUE]['position'][:]

        update_tank(tank_tanks[RED], tank_red_controls, dt, RED)
        update_tank(tank_tanks[BLUE], tank_blue_controls, dt, BLUE)

        # Tank vs Obstacles: stop dead (revert movement)
        if tank_tanks[RED]['alive'] and collides_any_obstacle(tank_tanks[RED]['position'], tank_radius):
            tank_tanks[RED]['position'] = prev_red
        if tank_tanks[BLUE]['alive'] and collides_any_obstacle(tank_tanks[BLUE]['position'], tank_radius):
            tank_tanks[BLUE]['position'] = prev_blue

        # Tank vs Tank collision: stop dead (revert movement)
        if tank_tanks[RED]['alive'] and tank_tanks[BLUE]['alive']:
            if check_collision(tank_tanks[RED]['position'], tank_tanks[BLUE]['position'], tank_radius, tank_radius):
                moved_red = (prev_red != tank_tanks[RED]['position'])
                moved_blue = (prev_blue != tank_tanks[BLUE]['position'])

                if moved_red:
                    tank_tanks[RED]['position'] = prev_red
                if moved_blue:
                    tank_tanks[BLUE]['position'] = prev_blue

        apply_burn_effects(dt)

        update_bullets(dt)
        update_mines(dt)
        update_enemies(dt)
        update_pickups(dt)
        update_airstrikes(dt)

    glutPostRedisplay()


def display_tank():
    glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
    glLoadIdentity()
    glViewport(0, 0, WIN_W, WIN_H)

    setup_tank_camera()

    # Draw Floor (simple checkerboard)
    tile = 80
    x0, x1 = int(tank_arena_bounds[0]), int(tank_arena_bounds[1])
    z0, z1 = int(tank_arena_bounds[2]), int(tank_arena_bounds[3])

    for x in range(x0, x1, tile):
        for z in range(z0, z1, tile):
            if ((x // tile) + (z // tile)) % 2 == 0:
                glColor3f(0.45, 0.45, 0.48)
            else:
                glColor3f(0.52, 0.52, 0.55)
            glBegin(GL_QUADS)
            glVertex3f(x, 0, z)
            glVertex3f(min(x + tile, x1), 0, z)
            glVertex3f(min(x + tile, x1), 0, min(z + tile, z1))
            glVertex3f(x, 0, min(z + tile, z1))
            glEnd()

    # Arena border lines
    glColor3f(0.2, 0.2, 0.2)
    glBegin(GL_LINE_LOOP)
    glVertex3f(tank_arena_bounds[0], 0.2, tank_arena_bounds[2])
    glVertex3f(tank_arena_bounds[1], 0.2, tank_arena_bounds[2])
    glVertex3f(tank_arena_bounds[1], 0.2, tank_arena_bounds[3])
    glVertex3f(tank_arena_bounds[0], 0.2, tank_arena_bounds[3])
    glEnd()

    # Draw Grid Lines (lighter)
    glColor3f(0.7, 0.7, 0.7)
    glBegin(GL_LINES)
    for i in range(int(tank_arena_bounds[0]), int(tank_arena_bounds[1]) + 1, 100):
        glVertex3f(i, 0.1, tank_arena_bounds[2])
        glVertex3f(i, 0.1, tank_arena_bounds[3])
    for i in range(int(tank_arena_bounds[2]), int(tank_arena_bounds[3]) + 1, 100):
        glVertex3f(tank_arena_bounds[0], 0.1, i)
        glVertex3f(tank_arena_bounds[1], 0.1, i)
    glEnd()

    # Obstacles
    for obs in tank_obstacles:
        draw_obstacle(obs)

    # Air strike markers/effects
    draw_airstrikes()

    draw_tank(tank_tanks[RED], (1, 0, 0))
    draw_tank(tank_tanks[BLUE], (0, 0, 1))
    
    for bullet in tank_bullets:
        draw_bullet(bullet)
        
    for mine in tank_mines:
        draw_mine(mine)
        
    for pickup in tank_pickups:
        draw_pickup(pickup)
        
    for enemy in tank_enemies:
        enemy.draw()
    
    draw_tank_hud()

    glutSwapBuffers()

def setup_one_vs_one():
    reset_tank_game()
    glutDisplayFunc(display_tank)
    glutKeyboardFunc(keyboard_tank)
    glutSpecialFunc(special_tank)
    glutMouseFunc(mouse_tank)
    glutIdleFunc(idle_tank)

def return_to_menu():
    global current_mode
    current_mode = MODE_MENU
    glutDisplayFunc(display_menu)
    glutKeyboardFunc(keyboard_menu)
    glutIdleFunc(lambda: glutPostRedisplay())

def reshape(width, height):
    global WIN_W, WIN_H
    WIN_W = max(1, width)
    WIN_H = max(1, height)
    glViewport(0, 0, WIN_W, WIN_H)

def main():
    glutInit()
    glutInitDisplayMode(GLUT_DOUBLE | GLUT_RGB | GLUT_DEPTH)
    glutInitWindowSize(WIN_W, WIN_H)
    # Center the window on the screen 
    sw, sh = _screen_size()
    glutInitWindowPosition(max(0, (sw - WIN_W)//2), max(0, (sh - WIN_H)//2))
    glutCreateWindow(b"1 vs 1 Tank Battle")
    
    GL_Depth()
    glutDisplayFunc(display_menu)
    glutKeyboardFunc(keyboard_menu)
    glutIdleFunc(lambda: glutPostRedisplay())
    
    glutMainLoop()

if __name__ == "__main__":
    main()