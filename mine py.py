"""
Boss Fight - نموذج أولي بأسلوب Cuphead باستخدام pygame فقط.
كل الرسومات أشكال مرسومة بالكود (بدون صور أو أصوات).

البوس الأول: Grumpy Gloop
البوس التاني: The Devil (بعد ما تغلب الأول)

التحكم:
    حركة ........ A/D أو الأسهم يمين/شمال
    قفز ......... Z أو SPACE   (اضغط تاني في الهوا على حاجة وردي = PARRY)
    إطلاق نار ... X أو J (اضغط مطوّلاً)
    تصويب ....... اتجاه + فوق/تحت (8 اتجاهات)
    قفل مكان .... C (يثبّتك وانت بتصوّب)
    Dash ........ Shift
    EX ........... V أو K (محتاج كارت كامل)
    تبديل السلاح . ALT أو TAB  (سلاح عادي <-> سلاح قريب المدى)
    إيقاف ....... P أو ESC
"""

import math
import random
import sys

import pygame

pygame.init()

# ======================================================================
# الإعدادات
# ======================================================================
WIDTH, HEIGHT = 960, 540
FPS = 60
GROUND_Y = 460

# اللاعب
GRAVITY = 2300.0
MOVE_SPEED = 290.0
JUMP_SPEED = 820.0
DASH_SPEED = 760.0
DASH_TIME = 0.18
DASH_COOLDOWN = 0.45
FIRE_RATE = 0.11
BULLET_SPEED = 900.0
PLAYER_MAX_HP = 3
PLAYER_INVULN = 1.6
COYOTE = 0.08
PARRY_WINDOW = 0.22
PARRY_COOLDOWN = 0.4
PARRY_BOUNCE = 560.0

# السلاح التاني (قريب المدى)
SHOTGUN_PELLETS = 20
SHOTGUN_COOLDOWN = 0.7
SHOTGUN_SPREAD = 0.38        # بالراديان (نص زاوية الانتشار)
SHOTGUN_LIFE = 0.22          # بيحدد المدى (ثواني × سرعة)

# الكروت (Super Meter)
EX_COST = 100.0
METER_MAX = 500.0
METER_PER_HIT = 3.0
METER_PER_PARRY = 30.0
EX_DAMAGE = 20

# Grumpy Gloop
BOSS_MAX_HP = 250
HOVER_Y = 280.0
SHOCK_SPEED = 360.0

# The Devil
DEVIL_HP_PHASE1 = 200
DEVIL_HP_HELL = 320
DEVIL_HOVER_Y = 235.0
HOLE_X = 440.0
HOLE_W = 150.0
GHOST_HP = 10
GHOST_ARROW_SPEED = 400.0

# الألوان
OUTLINE = (40, 22, 10)
CREAM = (250, 240, 215)
PINK = (255, 130, 200)
GOLD = (245, 200, 60)
BOSS_COLORS = [(120, 195, 125), (225, 115, 105)]

# منصات كل مرحلة: (x, y, العرض)
STAGE1_PLATFORMS = [(110, 372, 160), (330, 302, 160), (540, 372, 150)]
HELL_PLATFORMS = [(50, 385, 140), (225, 315, 140), (400, 385, 140),
                  (575, 315, 140), (750, 385, 140)]

THEMES = {
    "desert": dict(top=(246, 226, 170), bottom=(222, 184, 120), sun=(255, 242, 205),
                   sun_edge=(250, 215, 150), hill=(206, 166, 106), ground=(150, 105, 60),
                   ground_edge=(112, 76, 40), stripe=(130, 90, 50)),
    "dusk": dict(top=(70, 18, 45), bottom=(205, 85, 60), sun=(240, 215, 190),
                 sun_edge=(200, 120, 100), hill=(110, 38, 55), ground=(95, 48, 48),
                 ground_edge=(60, 25, 28), stripe=(78, 36, 38)),
    "hell": dict(top=(15, 0, 0), bottom=(165, 30, 5), sun=(120, 10, 10),
                 sun_edge=(200, 40, 10), hill=(65, 8, 8), ground=(55, 22, 22),
                 ground_edge=(30, 8, 8), stripe=(45, 16, 16)),
}
CLOUD_COLORS = {"desert": (255, 248, 225), "dusk": (150, 70, 85)}


# ======================================================================
# أدوات مساعدة
# ======================================================================
def clamp(v, lo, hi):
    return max(lo, min(hi, v))


def lighter(col, amt=40):
    return tuple(min(255, c + amt) for c in col)


def outlined(text, font, color, outline=OUTLINE, ow=3):
    base = font.render(text, True, color)
    out = font.render(text, True, outline)
    w, h = base.get_size()
    surf = pygame.Surface((w + 2 * ow, h + 2 * ow), pygame.SRCALPHA)
    for dx in (-ow, 0, ow):
        for dy in (-ow, 0, ow):
            if dx or dy:
                surf.blit(out, (ow + dx, ow + dy))
    surf.blit(base, (ow, ow))
    return surf


def draw_text(surf, text, font, color, center, scale=1.0, topleft=False, alpha=255):
    img = outlined(text, font, color)
    if scale != 1.0:
        img = pygame.transform.rotozoom(img, 0, scale)
    if alpha < 255:
        img.set_alpha(max(0, alpha))
    rect = img.get_rect()
    if topleft:
        rect.topleft = center
    else:
        rect.center = center
    surf.blit(img, rect)


def load_best_time():
    try:
        with open("bossfight_best.txt") as f:
            return float(f.read())
    except (FileNotFoundError, ValueError):
        return 0.0


def save_best_time(value):
    with open("bossfight_best.txt", "w") as f:
        f.write(f"{value:.2f}")


def make_background(theme="desert"):
    th = THEMES[theme]
    surf = pygame.Surface((WIDTH, HEIGHT))
    top, bottom = th["top"], th["bottom"]
    for y in range(HEIGHT):
        t = y / HEIGHT
        col = tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3))
        pygame.draw.line(surf, col, (0, y), (WIDTH, y))
    # شمس / قمر
    pygame.draw.circle(surf, th["sun"], (170, 120), 78)
    pygame.draw.circle(surf, th["sun_edge"], (170, 120), 78, 5)
    # تلال بعيدة
    rng = random.Random(7)
    for i in range(7):
        w = rng.randint(260, 420)
        x = rng.randint(-80, WIDTH - 100)
        h = rng.randint(90, 170)
        pygame.draw.ellipse(surf, th["hill"], (x, GROUND_Y - h // 2, w, h))
    # الأرض
    pygame.draw.rect(surf, th["ground"], (0, GROUND_Y, WIDTH, HEIGHT - GROUND_Y))
    pygame.draw.rect(surf, th["ground_edge"], (0, GROUND_Y, WIDTH, 7))
    for x in range(0, WIDTH, 48):
        pygame.draw.line(surf, th["stripe"], (x, GROUND_Y + 12), (x + 24, HEIGHT), 3)
    return surf


def make_grain():
    surf = pygame.Surface((WIDTH + 40, HEIGHT + 40), pygame.SRCALPHA)
    rng = random.Random(3)
    for _ in range(5000):
        x = rng.randrange(WIDTH + 40)
        y = rng.randrange(HEIGHT + 40)
        v = rng.choice((0, 255))
        surf.set_at((x, y), (v, v, v, rng.randrange(14, 40)))
    return surf


def make_vignette():
    surf = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    steps = 55
    for i in range(steps):
        a = int(120 * ((1 - i / steps) ** 2))
        pygame.draw.rect(surf, (40, 20, 5, a), (i, i, WIDTH - 2 * i, HEIGHT - 2 * i), 1)
    return surf


# ======================================================================
# الجسيمات
# ======================================================================
class Particle:
    def __init__(self, x, y, vx, vy, life, color, radius, gravity=0.0):
        self.x, self.y = x, y
        self.vx, self.vy = vx, vy
        self.life = life
        self.max_life = life
        self.color = color
        self.radius = radius
        self.gravity = gravity

    def update(self, dt):
        self.life -= dt
        self.vy += self.gravity * dt
        self.x += self.vx * dt
        self.y += self.vy * dt

    def draw(self, surf):
        if self.life <= 0:
            return
        r = max(1, int(self.radius * self.life / self.max_life))
        pygame.draw.circle(surf, self.color, (int(self.x), int(self.y)), r)


# ======================================================================
# المنصات (ممكن تهتز وتقع)
# ======================================================================
class Platform:
    def __init__(self, x, y, w, h=14):
        self.rect = pygame.Rect(x, y, w, h)
        self.home_y = float(y)
        self.y = float(y)
        self.state = "solid"      # solid shake fall gone
        self.t = 0.0
        self.vy = 0.0

    @property
    def solid(self):
        return self.state in ("solid", "shake")

    def shake(self):
        if self.state == "solid":
            self.state = "shake"
            self.t = 0.9

    def update(self, dt):
        if self.state == "shake":
            self.t -= dt
            if self.t <= 0:
                self.state = "fall"
                self.vy = 0.0
        elif self.state == "fall":
            self.vy += 1800.0 * dt
            self.y += self.vy * dt
            self.rect.y = int(self.y)
            if self.y > HEIGHT + 40:
                self.state = "gone"
                self.t = 5.0
        elif self.state == "gone":
            self.t -= dt
            if self.t <= 0:
                self.state = "solid"
                self.y = self.home_y
                self.rect.y = int(self.y)

    def draw(self, surf, theme):
        if self.state == "gone":
            return
        r = self.rect.copy()
        if self.state == "shake":
            r.x += random.randint(-3, 3)
            r.y += random.randint(-2, 2)
        if theme == "hell":
            base, top = (110, 60, 70), (165, 95, 95)
        else:
            base, top = (170, 115, 65), (205, 150, 90)
        pygame.draw.rect(surf, base, r, border_radius=5)
        pygame.draw.rect(surf, top, (r.left, r.top, r.width, 5), border_radius=3)
        pygame.draw.rect(surf, OUTLINE, r, 3, border_radius=5)


def make_platforms(defs):
    return [Platform(*d) for d in defs]


# ======================================================================
# الرصاص
# ======================================================================
class PlayerBullet:
    def __init__(self, x, y, vx, vy, dmg=1, ex=False, life=None, color=None, r=None,
                 meter_gain=METER_PER_HIT):
        self.x, self.y = x, y
        self.vx, self.vy = vx, vy
        self.dmg = dmg
        self.ex = ex
        self.r = r if r is not None else (18 if ex else 6)
        self.life = life
        self.color = color
        self.meter_gain = 0.0 if ex else meter_gain
        self.alive = True

    @property
    def rect(self):
        r = self.r
        return pygame.Rect(int(self.x - r), int(self.y - r), r * 2, r * 2)

    def update(self, dt):
        self.x += self.vx * dt
        self.y += self.vy * dt
        if self.life is not None:
            self.life -= dt
            if self.life <= 0:
                self.alive = False
        if self.x < -40 or self.x > WIDTH + 40 or self.y < -40 or self.y > HEIGHT + 40:
            self.alive = False

    def draw(self, surf):
        p = (int(self.x), int(self.y))
        if self.ex:
            pygame.draw.circle(surf, GOLD, p, self.r)
            pygame.draw.circle(surf, (255, 250, 200), p, self.r - 7)
            pygame.draw.circle(surf, OUTLINE, p, self.r, 4)
        else:
            pygame.draw.circle(surf, self.color or (255, 235, 130), p, self.r)
            pygame.draw.circle(surf, OUTLINE, p, self.r, 2 if self.r >= 5 else 1)


class EnemyBullet:
    def __init__(self, x, y, vx, vy, pink=False, kind="normal", amp=0.0,
                 freq=0.0, phase_off=0.0, hp=0, speed=0.0, radius=14):
        self.x, self.y = x, y
        self.vx, self.vy = vx, vy
        self.base_y = y
        self.pink = pink
        self.kind = kind          # normal wave homing arrow tear
        self.amp = amp
        self.freq = freq
        self.phase_off = phase_off
        self.hp = hp
        self.speed = speed
        self.r = radius
        self.t = 0.0
        self.life = 6.0
        self.angle = math.atan2(vy, vx) if (vx or vy) else math.pi
        self.alive = True

    @property
    def shootable(self):
        return self.kind == "homing"

    @property
    def rect(self):
        r = int(self.r * 0.85)
        return pygame.Rect(int(self.x - r), int(self.y - r), r * 2, r * 2)

    def update(self, dt, target):
        self.t += dt
        if self.kind == "wave":
            self.x += self.vx * dt
            self.y = self.base_y + math.sin(self.t * self.freq + self.phase_off) * self.amp
        elif self.kind == "homing":
            desired = math.atan2(target[1] - self.y, target[0] - self.x)
            diff = (desired - self.angle + math.pi) % (2 * math.pi) - math.pi
            max_turn = 1.7 * dt
            self.angle += clamp(diff, -max_turn, max_turn)
            self.x += math.cos(self.angle) * self.speed * dt
            self.y += math.sin(self.angle) * self.speed * dt
            self.life -= dt
            if self.life <= 0:
                self.alive = False
        elif self.kind == "tear":
            self.vy += 650.0 * dt
            self.x += self.vx * dt
            self.y += self.vy * dt
            if self.y + self.r >= GROUND_Y:
                self.alive = False
        else:
            self.x += self.vx * dt
            self.y += self.vy * dt
        if self.x < -70 or self.x > WIDTH + 70 or self.y < -90 or self.y > HEIGHT + 70:
            self.alive = False

    def draw(self, surf):
        p = (int(self.x), int(self.y))
        if self.kind == "homing":
            pygame.draw.circle(surf, (150, 85, 205), p, self.r)
            pygame.draw.circle(surf, (200, 150, 240), p, self.r - 6)
            pygame.draw.circle(surf, OUTLINE, p, self.r, 3)
            ex = int(math.cos(self.angle) * 5)
            ey = int(math.sin(self.angle) * 5)
            pygame.draw.circle(surf, OUTLINE, (p[0] + ex, p[1] + ey), 4)
        elif self.kind == "tear":
            # ظل على الأرض
            dist = GROUND_Y - self.y
            k = clamp(1.0 - dist / 520.0, 0.25, 1.0)
            sh = pygame.Rect(0, 0, int(64 * k), int(12 * k))
            sh.center = (p[0], GROUND_Y + 3)
            pygame.draw.ellipse(surf, (60, 30, 30), sh)
            col = PINK if self.pink else (110, 180, 245)
            inner = (255, 205, 230) if self.pink else (200, 230, 255)
            r = self.r
            tip = [(p[0], p[1] - int(r * 2.1)), (p[0] - int(r * 0.92), p[1] - int(r * 0.3)),
                   (p[0] + int(r * 0.92), p[1] - int(r * 0.3))]
            pygame.draw.polygon(surf, col, tip)
            pygame.draw.polygon(surf, OUTLINE, tip, 3)
            pygame.draw.circle(surf, col, p, r)
            pygame.draw.circle(surf, inner, (p[0] - 5, p[1] - 3), r - 10)
            pygame.draw.circle(surf, OUTLINE, p, r, 3)
        elif self.kind == "arrow":
            c, s = math.cos(self.angle), math.sin(self.angle)
            col = PINK if self.pink else (225, 232, 245)
            tail = (p[0] - c * 30, p[1] - s * 30)
            tip = (p[0] + c * 10, p[1] + s * 10)
            pygame.draw.line(surf, OUTLINE, tail, tip, 7)
            pygame.draw.line(surf, col, tail, tip, 3)
            head = [(p[0] + c * 22, p[1] + s * 22), (p[0] - s * 9, p[1] + c * 9),
                    (p[0] + s * 9, p[1] - c * 9)]
            pygame.draw.polygon(surf, col, head)
            pygame.draw.polygon(surf, OUTLINE, head, 3)
        elif self.pink:
            pygame.draw.circle(surf, PINK, p, self.r)
            pygame.draw.circle(surf, (255, 205, 230), p, self.r - 6)
            pygame.draw.circle(surf, OUTLINE, p, self.r, 3)
        else:
            pygame.draw.circle(surf, (210, 70, 60), p, self.r)
            pygame.draw.circle(surf, (245, 130, 100), p, self.r - 6)
            pygame.draw.circle(surf, OUTLINE, p, self.r, 3)


class Shockwave:
    W = 46
    H = 46

    def __init__(self, x, direction):
        self.x = x
        self.dir = direction
        self.alive = True

    @property
    def rect(self):
        return pygame.Rect(int(self.x - self.W / 2 + 6), GROUND_Y - self.H, self.W - 12, self.H)

    def update(self, dt):
        self.x += self.dir * SHOCK_SPEED * dt
        if self.x < -70 or self.x > WIDTH + 70:
            self.alive = False

    def draw(self, surf):
        x = int(self.x)
        top = GROUND_Y - self.H
        pts = [(x - self.W // 2, GROUND_Y), (x + self.W // 2, GROUND_Y), (x + self.dir * 10, top)]
        pygame.draw.polygon(surf, (235, 95, 50), pts)
        inner = [(x - 12, GROUND_Y), (x + 12, GROUND_Y), (x + self.dir * 6, top + 16)]
        pygame.draw.polygon(surf, (255, 190, 90), inner)
        pygame.draw.polygon(surf, OUTLINE, pts, 3)


# ======================================================================
# التوأم (بيجري على الأرض) والأشباح (رماة)
# ======================================================================
class Twin:
    W = 28
    H = 54

    def __init__(self, x, y, speed):
        self.x, self.y = x, y
        self.vx, self.vy = -320.0, -520.0
        self.speed = speed
        self.on_ground = False
        self.alive = True
        self.t = random.uniform(0, 5)

    @property
    def rect(self):
        return pygame.Rect(int(self.x - self.W / 2), int(self.y - self.H), self.W, self.H)

    def update(self, dt):
        self.t += dt
        if not self.on_ground:
            self.vy += 1900.0 * dt
            self.x += self.vx * dt
            self.y += self.vy * dt
            if self.y >= GROUND_Y and self.vy >= 0:
                self.y = float(GROUND_Y)
                self.on_ground = True
                self.vx = -self.speed
        else:
            self.x += self.vx * dt
        if self.x < -60:
            self.alive = False

    def draw(self, surf):
        x, y = int(self.x), int(self.y)
        d = -1 if self.vx < 0 else 1
        col = (205, 45, 45)
        swing = int(math.sin(self.t * 22) * 8) if self.on_ground else 4
        # أرجل
        pygame.draw.line(surf, OUTLINE, (x - 6, y - 14), (x - 6 + swing, y), 6)
        pygame.draw.line(surf, OUTLINE, (x + 6, y - 14), (x + 6 - swing, y), 6)
        # جسم
        body = pygame.Rect(x - 14, y - 38, 28, 26)
        pygame.draw.rect(surf, col, body, border_radius=8)
        pygame.draw.rect(surf, OUTLINE, body, 3, border_radius=8)
        # رأس
        head = (x, y - 46)
        for s in (-1, 1):
            horn = [(x + s * 4, y - 54), (x + s * 12, y - 68), (x + s * 13, y - 52)]
            pygame.draw.polygon(surf, (95, 18, 22), horn)
            pygame.draw.polygon(surf, OUTLINE, horn, 2)
        pygame.draw.circle(surf, lighter(col, 25), head, 13)
        pygame.draw.circle(surf, OUTLINE, head, 13, 3)
        pygame.draw.circle(surf, (255, 230, 80), (x + d * 4, y - 48), 4)
        pygame.draw.circle(surf, OUTLINE, (x + d * 5, y - 48), 2)


class Ghost:
    W = 48
    H = 64

    def __init__(self, x, y):
        self.bx, self.by = float(x), float(y)
        self.x, self.y = float(x), float(y)
        self.hp = GHOST_HP
        self.t = random.uniform(0, 6)
        self.spawn_t = 0.8
        self.fire_cd = random.uniform(1.6, 2.4)
        self.flash = 0.0
        self.alive = True

    @property
    def rect(self):
        return pygame.Rect(int(self.x - self.W / 2), int(self.y - self.H / 2), self.W, self.H)

    def hit(self, game, dmg):
        self.hp -= dmg
        self.flash = 0.06
        if self.hp <= 0 and self.alive:
            self.alive = False
            game.burst(self.x, self.y, (210, 230, 255), 16, 300, 0.6, 6, 100)
            game.burst(self.x, self.y, (255, 255, 255), 8, 200, 0.5, 4, 0)

    def update(self, game, dt):
        self.t += dt
        self.flash = max(0.0, self.flash - dt)
        self.x = self.bx + math.cos(self.t * 1.1) * 26
        self.y = self.by + math.sin(self.t * 2.0) * 14
        if self.spawn_t > 0:
            self.spawn_t -= dt
            return
        self.fire_cd -= dt
        if self.fire_cd <= 0:
            px, py = game.player.center
            ang = math.atan2(py - self.y, px - self.x)
            c, s = math.cos(ang), math.sin(ang)
            game.spawn_enemy_bullet(self.x + c * 34, self.y + s * 34,
                                    c * GHOST_ARROW_SPEED, s * GHOST_ARROW_SPEED,
                                    pink=(random.random() < 0.75), kind="arrow", radius=11)
            self.fire_cd = random.uniform(1.9, 2.7)

    def draw(self, surf, game):
        x, y = int(self.x), int(self.y)
        if self.spawn_t > 0:
            r = max(3, int(30 * (1 - self.spawn_t / 0.8)))
            pygame.draw.circle(surf, (200, 225, 255), (x, y), r, 3)
            return
        col = (255, 255, 255) if self.flash > 0 else (205, 225, 250)

        def shape(c, g):
            pygame.draw.circle(surf, c, (x, y - 12), 24 + g)
            pygame.draw.rect(surf, c, (x - 24 - g, y - 12, 48 + 2 * g, 34 + g))
            for i in range(4):
                pygame.draw.circle(surf, c, (x - 18 + i * 12, y + 22), 6 + g)

        shape(OUTLINE, 3)
        shape(col, 0)

        px, py = game.player.center
        ang = math.atan2(py - self.y, px - self.x)
        c, s = math.cos(ang), math.sin(ang)
        # عيون
        for ex in (-9, 9):
            pygame.draw.circle(surf, OUTLINE, (int(x + ex + c * 3), int(y - 14 + s * 3)), 5)
        # قوس
        charging = self.fire_cd < 0.5
        center = (x + c * 10, y - 6 + s * 10)
        pts = []
        for i in range(9):
            a = ang - 1.0 + i * 0.25
            pts.append((center[0] + math.cos(a) * 26, center[1] + math.sin(a) * 26))
        pygame.draw.lines(surf, (120, 75, 40), False, pts, 5)
        pull = 14 if charging else 0
        mid = (center[0] + c * 26 - c * pull, center[1] + s * 26 - s * pull)
        pygame.draw.line(surf, (255, 255, 255), pts[0], mid, 2)
        pygame.draw.line(surf, (255, 255, 255), pts[-1], mid, 2)
        if charging:
            pygame.draw.line(surf, PINK, mid, (mid[0] + c * 32, mid[1] + s * 32), 3)
        # شريط صحة
        bw = 40
        pygame.draw.rect(surf, OUTLINE, (x - bw // 2 - 2, y - 50, bw + 4, 9))
        pygame.draw.rect(surf, (120, 60, 50), (x - bw // 2, y - 48, bw, 5))
        pygame.draw.rect(surf, (200, 230, 255),
                         (x - bw // 2, y - 48, int(bw * clamp(self.hp / GHOST_HP, 0, 1)), 5))


# ======================================================================
# اللاعب
# ======================================================================
class Player:
    W = 36
    H = 62
    CROUCH_H = 38

    def __init__(self):
        self.weapon = 0   # 0 = عادي ، 1 = شوتجن قريب المدى
        self.reset()

    def reset(self):
        self.x = 180.0
        self.y = float(GROUND_Y)
        self.vx = 0.0
        self.vy = 0.0
        self.on_ground = True
        self.facing = 1
        self.hp = PLAYER_MAX_HP
        self.alive = True
        self.inv = 0.0
        self.dash_t = 0.0
        self.dash_cd = 0.0
        self.dash_dir = 1
        self.air_dash_used = False
        self.shoot_cd = 0.0
        self.coyote = 0.0
        self.parry_t = 0.0
        self.parry_cd = 0.0
        self.drop_t = 0.0
        self.meter = 0.0
        self.crouching = False
        self.shooting = False
        self.aim = (1.0, 0.0)
        self.run_phase = 0.0

    # ---------- خصائص ----------
    @property
    def h(self):
        return self.CROUCH_H if self.crouching else self.H

    @property
    def rect(self):
        h = self.h
        return pygame.Rect(int(self.x - self.W / 2), int(self.y - h), self.W, h)

    @property
    def hurtbox(self):
        return self.rect.inflate(-10, -8)

    @property
    def center(self):
        return (self.x, self.y - self.h / 2)

    # ---------- مدخلات ----------
    @staticmethod
    def _dirs(keys):
        left = bool(keys[pygame.K_LEFT] or keys[pygame.K_a])
        right = bool(keys[pygame.K_RIGHT] or keys[pygame.K_d])
        up = bool(keys[pygame.K_UP] or keys[pygame.K_w])
        down = bool(keys[pygame.K_DOWN] or keys[pygame.K_s])
        return left, right, up, down

    def aim_vector(self, keys):
        left, right, up, down = self._dirs(keys)
        ax = int(right) - int(left)
        ay = (-1 if up else 0) + (1 if (down and not self.on_ground) else 0)
        if ax == 0 and ay == 0:
            ax = self.facing
        n = math.hypot(ax, ay)
        return ax / n, ay / n

    def press_jump(self, game, keys):
        _, _, _, down = self._dirs(keys)
        if self.on_ground or self.coyote > 0:
            if down and self.on_ground and self.y < GROUND_Y - 1:
                # انزل من المنصة
                self.drop_t = 0.25
                self.on_ground = False
                self.y += 3
                self.vy = 120.0
            else:
                self.vy = -JUMP_SPEED
                self.on_ground = False
                self.coyote = 0.0
                game.burst(self.x, self.y, (230, 200, 150), 6, 140, 0.35, 4, 300)
        else:
            if self.parry_cd <= 0 and self.dash_t <= 0:
                self.parry_t = PARRY_WINDOW
                self.parry_cd = PARRY_COOLDOWN

    def press_dash(self, game, keys):
        if self.dash_cd > 0 or self.dash_t > 0:
            return
        if not self.on_ground and self.air_dash_used:
            return
        left, right, _, _ = self._dirs(keys)
        hx = int(right) - int(left)
        self.dash_dir = hx if hx != 0 else self.facing
        self.facing = self.dash_dir
        self.dash_t = DASH_TIME
        self.dash_cd = DASH_COOLDOWN
        if not self.on_ground:
            self.air_dash_used = True
        game.burst(self.x, self.y - 20, (255, 250, 230), 8, 200, 0.3, 5, 0)

    def press_ex(self, game, keys):
        if self.meter < EX_COST or self.dash_t > 0:
            return
        ax, ay = self.aim_vector(keys)
        cx, cy = self.center
        self.meter -= EX_COST
        game.player_bullets.append(
            PlayerBullet(cx + ax * 34, cy + ay * 34, ax * 700, ay * 700, dmg=EX_DAMAGE, ex=True))
        game.shake = max(game.shake, 7)
        game.burst(cx + ax * 30, cy + ay * 30, GOLD, 12, 280, 0.4, 6, 0)

    def switch_weapon(self):
        self.weapon = 1 - self.weapon
        self.shoot_cd = max(self.shoot_cd, 0.15)

    def take_hit(self, game):
        if self.inv > 0 or self.dash_t > 0 or not self.alive:
            return False
        self.hp -= 1
        self.inv = PLAYER_INVULN
        game.hits_taken += 1
        game.shake = 12
        game.hitstop = 0.1
        cx, cy = self.center
        game.burst(cx, cy, (255, 255, 255), 10, 280, 0.45, 5, 400)
        if self.hp <= 0:
            self.alive = False
            game.player_died()
        return True

    # ---------- تحديث ----------
    def fire_normal(self, game):
        ax, ay = self.aim
        ang = math.atan2(ay, ax) + random.uniform(-0.04, 0.04)
        dx, dy = math.cos(ang), math.sin(ang)
        cx, cy = self.center
        game.player_bullets.append(
            PlayerBullet(cx + dx * 30, cy + dy * 30 - 4, dx * BULLET_SPEED, dy * BULLET_SPEED))
        self.shoot_cd = FIRE_RATE

    def fire_shotgun(self, game):
        ax, ay = self.aim
        base = math.atan2(ay, ax)
        cx, cy = self.center
        for _ in range(SHOTGUN_PELLETS):
            ang = base + random.uniform(-SHOTGUN_SPREAD, SHOTGUN_SPREAD)
            spd = random.uniform(700.0, 950.0)
            dx, dy = math.cos(ang), math.sin(ang)
            game.player_bullets.append(
                PlayerBullet(cx + ax * 26, cy + ay * 26 - 4, dx * spd, dy * spd, dmg=1,
                             life=SHOTGUN_LIFE * random.uniform(0.85, 1.1), color=(255, 165, 60),
                             r=4, meter_gain=0.4))
        self.shoot_cd = SHOTGUN_COOLDOWN
        game.shake = max(game.shake, 4)
        game.burst(cx + ax * 36, cy + ay * 36, (255, 210, 100), 7, 240, 0.25, 5, 0)

    def update(self, game, dt, keys):
        left, right, up, down = self._dirs(keys)
        shoot = bool(keys[pygame.K_x] or keys[pygame.K_j])
        lock = bool(keys[pygame.K_c])
        jump_held = bool(keys[pygame.K_z] or keys[pygame.K_SPACE])
        hx = int(right) - int(left)

        self.inv = max(0.0, self.inv - dt)
        self.dash_cd = max(0.0, self.dash_cd - dt)
        self.parry_t = max(0.0, self.parry_t - dt)
        self.parry_cd = max(0.0, self.parry_cd - dt)
        self.drop_t = max(0.0, self.drop_t - dt)
        self.shoot_cd = max(0.0, self.shoot_cd - dt)

        if hx != 0:
            self.facing = hx

        was_ground = self.on_ground
        prev_y = self.y

        if self.dash_t > 0:
            self.dash_t -= dt
            self.vx = self.dash_dir * DASH_SPEED
            self.vy = 0.0
            if dt > 0 and random.random() < 0.8:
                game.particles.append(Particle(
                    self.x - self.dash_dir * 18, self.y - self.h / 2 + random.uniform(-14, 14),
                    0, 0, 0.25, (255, 250, 235), 7))
        else:
            move = 0 if (lock and self.on_ground) else hx
            self.vx = move * MOVE_SPEED
            self.vy += GRAVITY * dt
            if self.vy < 0 and not jump_held:
                self.vy += GRAVITY * dt * 1.2  # قفزة أقصر لو سيبت الزر

        self.crouching = self.on_ground and bool(down) and hx == 0 and self.dash_t <= 0

        fall_speed = self.vy
        self.x = clamp(self.x + self.vx * dt, self.W / 2 + 8, WIDTH - self.W / 2 - 8)
        self.y += self.vy * dt

        holes = game.boss.holes()
        over_hole = any(l < self.x < r for l, r in holes)

        self.on_ground = False
        if self.y >= GROUND_Y and not over_hole:
            self.y = float(GROUND_Y)
            self.vy = 0.0
            self.on_ground = True
        elif self.vy >= 0 and self.drop_t <= 0:
            for pl in game.platforms:
                if not pl.solid:
                    continue
                p = pl.rect
                if prev_y <= p.top + 2 and self.y >= p.top and p.left - 14 < self.x < p.right + 14:
                    self.y = float(p.top)
                    self.vy = 0.0
                    self.on_ground = True
                    break

        if over_hole and self.y > GROUND_Y + 80:
            game.pending_descend = True

        if self.on_ground:
            self.coyote = COYOTE
            self.air_dash_used = False
            if not was_ground and fall_speed > 250:
                game.burst(self.x, self.y, (230, 200, 150), 7, 160, 0.35, 4, 300)
        else:
            self.coyote = max(0.0, self.coyote - dt)

        self.run_phase += dt * (16 if (self.on_ground and self.vx != 0) else 0)

        # إطلاق النار
        self.aim = self.aim_vector(keys)
        self.shooting = shoot and self.dash_t <= 0
        if self.shooting and self.shoot_cd <= 0 and dt > 0:
            if self.weapon == 0:
                self.fire_normal(game)
            else:
                self.fire_shotgun(game)

    # ---------- رسم ----------
    def draw(self, surf):
        if not self.alive:
            return
        if self.inv > 0 and int(self.inv * 18) % 2 == 0:
            return
        r = self.rect
        bob = int(math.sin(self.run_phase) * 2)
        cx, cy = self.center

        if self.dash_t > 0:
            body = pygame.Rect(0, 0, 76, 30)
            body.center = (int(self.x), int(self.y - 28))
            pygame.draw.ellipse(surf, (95, 125, 235), body)
            pygame.draw.ellipse(surf, OUTLINE, body, 3)
            return

        body = pygame.Rect(r.left, r.top + 26 + bob, r.width, max(8, r.height - 26 - bob))
        pygame.draw.rect(surf, (70, 100, 215), body, border_radius=10)
        pygame.draw.rect(surf, OUTLINE, body, 3, border_radius=10)
        # وشاح
        pygame.draw.rect(surf, (220, 70, 60), (r.left, r.top + 26 + bob, r.width, 7))
        # رأس
        head = (r.centerx, r.top + 16 + bob)
        pygame.draw.circle(surf, CREAM, head, 17)
        pygame.draw.circle(surf, OUTLINE, head, 17, 3)
        pygame.draw.circle(surf, OUTLINE, (head[0] + self.facing * 6, head[1] - 2), 3)
        pygame.draw.circle(surf, (240, 150, 140), (head[0] + self.facing * 10, head[1] + 5), 3)

        if self.shooting:
            ax, ay = self.aim
            start = (int(cx), int(cy))
            if self.weapon == 0:
                end = (int(cx + ax * 28), int(cy + ay * 28))
                pygame.draw.line(surf, OUTLINE, start, end, 12)
                pygame.draw.line(surf, GOLD, start, end, 7)
            else:
                end = (int(cx + ax * 34), int(cy + ay * 34))
                pygame.draw.line(surf, OUTLINE, start, end, 18)
                pygame.draw.line(surf, (255, 140, 40), start, end, 11)

        if self.parry_t > 0:
            pygame.draw.circle(surf, PINK, (int(cx), int(cy)), 44, 4)


# ======================================================================
# البوس الأول: Grumpy Gloop
# ======================================================================
class Boss:
    name = "GRUMPY GLOOP"
    markers = (0.5,)

    def __init__(self):
        self.reset()

    def reset(self):
        self.max_hp = float(BOSS_MAX_HP)
        self.hp = self.max_hp
        self.hw = 120
        self.hh = 140
        self.base_x = 790.0
        self.cx = self.base_x
        self.cy = HOVER_Y
        self.target_cx = self.base_x
        self.t = 0.0
        self.phase = 1
        self.state = "intro"  # intro idle attack transition dying dead
        self.state_t = 0.0
        self.attack = None
        self.last_attack = None
        self.atk_t = 0.0
        self.fire_t = 0.0
        self.volley = 0
        self.flash = 0.0
        self.mouth = 0.0
        self.hover_enabled = True
        self.diving = False
        self.slam_stage = 0
        self.slam_t = 0.0
        self.slam_windup = 0.9
        self.slam_total = 3
        self.slam_done = 0
        self.slam_hit = False
        self.second_wave_pending = False
        self.boom_t = 0.0
        self.hole_open = 0.0

    # ---------- واجهة مشتركة مع الـ Game ----------
    def holes(self):
        return []

    def hazard_ranges(self):
        return []

    def draw_ground_fx(self, surf, game):
        pass

    # ---------- خصائص ----------
    @property
    def hitbox(self):
        return pygame.Rect(int(self.cx - self.hw * 0.8), int(self.cy - self.hh * 0.8),
                           int(self.hw * 1.6), int(self.hh * 1.6))

    @property
    def winding(self):
        return self.state == "attack" and self.attack != "slam" and self.atk_t < 0.5

    def can_be_hit(self):
        return self.state in ("idle", "attack")

    # ---------- ضرر ----------
    def take_damage(self, game, dmg):
        if not self.can_be_hit():
            return False
        self.hp -= dmg
        self.flash = 0.07
        if self.hp <= 0:
            self.hp = 0
            self.state = "dying"
            self.state_t = 0.0
            self.boom_t = 0.0
            self.diving = False
            self.attack = None
            game.clear_hazards()
            game.shake = 14
        elif self.phase == 1 and self.hp <= self.max_hp * 0.5:
            self.state = "transition"
            self.state_t = 0.0
            self.diving = False
            self.attack = None
            self.target_cx = self.base_x
            game.clear_hazards()
            game.shake = 16
        return True

    # ---------- تحديث ----------
    def hover(self, dt):
        target = HOVER_Y + math.sin(self.t * 1.4) * 30
        if self.hover_enabled:
            self.cy = target
        else:
            step = 520.0 * dt
            d = target - self.cy
            if abs(d) <= step:
                self.cy = target
                self.hover_enabled = True
            else:
                self.cy += math.copysign(step, d)

    def update(self, game, dt):
        self.t += dt
        self.flash = max(0.0, self.flash - dt)
        self.mouth = max(0.0, self.mouth - dt)

        dx = self.target_cx - self.cx
        step = 420.0 * dt
        self.cx += clamp(dx, -step, step)

        if self.state == "intro":
            self.hover(dt)
        elif self.state == "idle":
            self.hover(dt)
            self.state_t += dt
            delay = 1.0 if self.phase == 1 else 0.65
            if self.state_t >= delay:
                self.start_attack(game)
        elif self.state == "attack":
            self.atk_t += dt
            if self.attack != "slam":
                self.hover(dt)
            if self.run_attack(game, dt):
                self.state = "idle"
                self.state_t = 0.0
                self.attack = None
                self.diving = False
                self.target_cx = self.base_x
        elif self.state == "transition":
            self.hover(dt)
            self.state_t += dt
            if self.state_t >= 1.6:
                self.phase = 2
                self.state = "idle"
                self.state_t = 0.0
        elif self.state == "dying":
            self.hover(dt)
            self.state_t += dt
            self.boom_t -= dt
            game.shake = max(game.shake, 5)
            if self.boom_t <= 0:
                self.boom_t = 0.06
                hb = self.hitbox
                bx = random.uniform(hb.left, hb.right)
                by = random.uniform(hb.top, hb.bottom)
                game.burst(bx, by, random.choice(((255, 220, 90), (255, 150, 60), (255, 255, 255))),
                           8, 300, 0.6, 7, 200)
            if self.state_t >= 2.2:
                self.state = "dead"
                hb = self.hitbox
                game.burst(hb.centerx, hb.centery, (255, 240, 180), 50, 520, 1.2, 10, 300)
                game.shake = 20

    # ---------- اختيار الهجمات ----------
    def start_attack(self, game):
        choices = ["spread", "wave", "homing", "slam"]
        if self.phase == 2:
            choices.append("rain")
        pool = [a for a in choices if a != self.last_attack]
        self.attack = random.choice(pool)
        self.last_attack = self.attack
        self.state = "attack"
        self.atk_t = 0.0
        self.fire_t = 0.0
        self.volley = 0
        if self.attack == "slam":
            # 3 نطات في الفيز الأول و 5 في التاني
            self.slam_total = 3 if self.phase == 1 else 5
            self.slam_done = 0
            self.slam_hit = False
            self.slam_aim(game, first=True)

    def slam_aim(self, game, first):
        px = game.player.x
        if first:
            self.target_cx = clamp(px + random.choice((-240, 240)), 280, 800)
        else:
            self.target_cx = clamp(px + random.uniform(-80, 80), 140, 820)
        dist = abs(self.target_cx - self.cx)
        self.slam_windup = max(0.9 if first else 0.75, dist / 480.0 + 0.3)
        self.slam_stage = 0
        self.slam_t = 0.0
        self.hover_enabled = False
        self.second_wave_pending = False

    def run_attack(self, game, dt):
        a = self.attack
        if a == "spread":
            return self.do_spread(game, dt)
        if a == "wave":
            return self.do_wave(game, dt)
        if a == "homing":
            return self.do_homing(game, dt)
        if a == "rain":
            return self.do_rain(game, dt)
        return self.do_slam(game, dt)

    def mouth_pos(self):
        return self.cx - self.hw * 0.6, self.cy + 20

    def do_spread(self, game, dt):
        if self.atk_t < 0.5:
            return False
        volleys = 3 if self.phase == 1 else 4
        self.fire_t -= dt
        if self.volley < volleys and self.fire_t <= 0:
            self.fire_t = 0.55 if self.phase == 1 else 0.45
            self.volley += 1
            count = 3 if self.phase == 1 else 5
            mx, my = self.mouth_pos()
            px, py = game.player.center
            base = math.atan2(py - my, px - mx)
            spread = math.radians(16)
            pink_idx = random.randrange(count) if random.random() < 0.5 else -1
            for i in range(count):
                ang = base + (i - (count - 1) / 2) * spread
                game.spawn_enemy_bullet(mx, my, math.cos(ang) * 340, math.sin(ang) * 340,
                                        pink=(i == pink_idx))
            self.mouth = 0.25
        return self.volley >= volleys and self.fire_t <= -0.3

    def do_wave(self, game, dt):
        if self.atk_t < 0.5:
            return False
        total = 8 if self.phase == 1 else 12
        self.fire_t -= dt
        if self.volley < total and self.fire_t <= 0:
            self.fire_t = 0.22
            self.volley += 1
            mx, my = self.mouth_pos()
            pink = (self.volley % 5 == 0)
            game.spawn_enemy_bullet(mx, 360, -300, 0, pink=pink, kind="wave", amp=70, freq=5.0)
            if self.phase == 2:
                game.spawn_enemy_bullet(mx, 360, -300, 0, kind="wave", amp=70, freq=5.0,
                                        phase_off=math.pi)
            self.mouth = 0.2
        return self.volley >= total and self.fire_t <= -0.6

    def do_homing(self, game, dt):
        if self.atk_t < 0.6:
            return False
        if self.volley == 0:
            self.volley = 1
            n = 1 if self.phase == 1 else 2
            mx, my = self.mouth_pos()
            for i in range(n):
                off = (i - (n - 1) / 2) * 120
                game.spawn_enemy_bullet(mx, my + off, -210, 0, kind="homing", hp=3,
                                        speed=210.0, radius=20)
            self.mouth = 0.3
        return self.atk_t >= 1.8

    def do_rain(self, game, dt):
        if self.atk_t < 0.6:
            return False
        self.fire_t -= dt
        if self.atk_t < 3.8 and self.fire_t <= 0:
            self.fire_t = 0.2
            self.volley += 1
            game.spawn_enemy_bullet(random.uniform(50, WIDTH - 50), -20, 0, 420,
                                    pink=(self.volley % 6 == 0))
            self.mouth = 0.15
        return self.atk_t >= 4.3

    def spawn_orbs(self, game):
        """كرات بطيئة بتطلع عند كل نزلة - بعضها وردي (يتعمله باري)."""
        n = 5 if self.phase == 1 else 7
        for i in range(n):
            ang = math.radians(-170 + i * 160.0 / (n - 1))
            game.spawn_enemy_bullet(self.cx, GROUND_Y - 30,
                                    math.cos(ang) * 150, math.sin(ang) * 150,
                                    pink=(random.random() < 0.45), radius=13)

    def do_slam(self, game, dt):
        if self.slam_stage == 0:
            # طلوع + تحذير
            self.slam_t += dt
            self.cy += clamp(190 - self.cy, -300 * dt, 300 * dt)
            if self.slam_t >= self.slam_windup:
                self.slam_stage = 1
                self.diving = True
        elif self.slam_stage == 1:
            # نزلة
            self.cy += 1500.0 * dt
            bottom = self.cy + self.hh * 0.8
            if bottom >= GROUND_Y:
                self.cy = GROUND_Y - self.hh * 0.8
                self.diving = False
                self.slam_stage = 2
                self.slam_t = 0.0
                self.slam_done += 1
                game.shockwaves.append(Shockwave(self.cx - self.hw * 0.8, -1))
                game.shockwaves.append(Shockwave(self.cx + self.hw * 0.8, 1))
                game.shake = 16
                game.burst(self.cx, GROUND_Y, (230, 200, 150), 24, 380, 0.6, 6, 500)
                self.spawn_orbs(game)
                self.second_wave_pending = (self.phase == 2)
        elif self.slam_stage == 2:
            self.slam_t += dt
            if self.second_wave_pending and self.slam_t >= 0.8:
                self.second_wave_pending = False
                game.shockwaves.append(Shockwave(self.cx - self.hw * 0.8, -1))
                game.shockwaves.append(Shockwave(self.cx + self.hw * 0.8, 1))
                game.shake = 10
            wait = 0.45 if self.slam_hit else 1.0
            if self.slam_t >= wait:
                if self.slam_hit or self.slam_done >= self.slam_total:
                    # ضربك -> يطير يرجع مكانه / أو خلص نطاته
                    self.slam_stage = 3
                    self.target_cx = self.base_x
                else:
                    self.slam_aim(game, first=False)   # نطة تانية
        else:
            target = HOVER_Y + math.sin(self.t * 1.4) * 30
            self.cy -= 520.0 * dt
            if self.cy <= target:
                self.cy = target
                self.hover_enabled = True
                return True
        return False

    # ---------- رسم ----------
    def draw_slam_warning(self, surf):
        if self.state == "attack" and self.attack == "slam" and self.slam_stage in (0, 1):
            if int(self.t * 10) % 2 == 0:
                w = int(self.hw * 1.8)
                rect = pygame.Rect(0, 0, w, 24)
                rect.center = (int(self.target_cx), GROUND_Y + 4)
                pygame.draw.ellipse(surf, (225, 60, 40), rect)
                pygame.draw.ellipse(surf, OUTLINE, rect, 3)

    def draw(self, surf, game):
        if self.state == "dead":
            return
        jx = jy = 0
        if self.state in ("transition", "dying"):
            jx, jy = random.randint(-5, 5), random.randint(-5, 5)
        cx, cy = self.cx + jx, self.cy + jy
        hw, hh = self.hw, self.hh

        col = BOSS_COLORS[self.phase - 1]
        if self.flash > 0:
            col = (255, 255, 255)
        elif self.state == "transition" and int(self.state_t * 12) % 2 == 0:
            col = (255, 240, 160)
        edge = (230, 40, 30) if self.winding else OUTLINE

        # ظل على الأرض
        height = GROUND_Y - (cy + hh)
        sw = hw * 1.5 * clamp(1.0 - height / 700.0, 0.5, 1.0)
        pygame.draw.ellipse(surf, (120, 85, 50), (int(cx - sw), GROUND_Y - 6, int(sw * 2), 16))

        # قرون
        spikes = 3 if self.phase == 1 else 5
        for i in range(spikes):
            sx = cx - hw * 0.6 + i * (hw * 1.2 / max(1, spikes - 1))
            pts = [(sx - 16, cy - hh + 22), (sx, cy - hh - 26 - (8 if self.phase == 2 else 0)),
                   (sx + 16, cy - hh + 22)]
            pygame.draw.polygon(surf, col, pts)
            pygame.draw.polygon(surf, edge, pts, 4)

        # الجسم
        body = pygame.Rect(int(cx - hw), int(cy - hh), hw * 2, hh * 2)
        pygame.draw.ellipse(surf, col, body)
        belly = pygame.Rect(int(cx - hw * 0.6), int(cy - hh * 0.05), int(hw * 1.2), int(hh * 0.95))
        pygame.draw.ellipse(surf, lighter(col), belly)
        pygame.draw.ellipse(surf, edge, body, 7)

        # العيون
        px, py = game.player.center
        eyes = [(cx - 72, cy - 52), (cx - 8, cy - 62)]
        for ex, ey in eyes:
            pygame.draw.circle(surf, (255, 255, 255), (int(ex), int(ey)), 25)
            dx, dy = px - ex, py - ey
            n = math.hypot(dx, dy) or 1.0
            pygame.draw.circle(surf, OUTLINE, (int(ex + dx / n * 9), int(ey + dy / n * 9)), 10)
            pygame.draw.circle(surf, OUTLINE, (int(ex), int(ey)), 25, 4)
        # حواجب غاضبة
        thick = 7 if self.phase == 2 else 5
        brow_col = (150, 30, 30) if self.phase == 2 else OUTLINE
        pygame.draw.line(surf, brow_col, (cx - 100, cy - 92), (cx - 46, cy - 76), thick)
        pygame.draw.line(surf, brow_col, (cx + 20, cy - 92), (cx - 30, cy - 80), thick)

        # الفم
        if self.winding:
            openness = 40
        else:
            openness = 12 + 34 * clamp(self.mouth / 0.25, 0.0, 1.0)
        mouth = pygame.Rect(0, 0, 84, int(openness))
        mouth.center = (int(cx - 62), int(cy + 28))
        pygame.draw.ellipse(surf, (70, 20, 25), mouth)
        if openness > 24:
            tongue = pygame.Rect(0, 0, 40, int(openness * 0.45))
            tongue.midbottom = (mouth.centerx, mouth.bottom - 3)
            pygame.draw.ellipse(surf, (230, 95, 105), tongue)
        pygame.draw.ellipse(surf, edge, mouth, 4)


# ======================================================================
# البوس التاني: The Devil
# ======================================================================
class Devil:
    name = "THE DEVIL"

    def __init__(self):
        self.reset()

    def reset(self):
        self.max_hp = float(DEVIL_HP_PHASE1)
        self.hp = self.max_hp
        self.hw = 70
        self.hh = 95
        self.base_x = 790.0
        self.cx = self.base_x
        self.cy = DEVIL_HOVER_Y
        self.target_cx = self.base_x
        self.t = 0.0
        self.phase = 1                 # 1 = الأرض ، 2 = الجحيم
        self.state = "intro"           # intro idle attack burn hell_intro dying dead
        self.state_t = 0.0
        self.attack = None
        self.last_attack = None
        self.atk_t = 0.0
        self.fire_t = 0.0
        self.volley = 0
        self.flash = 0.0
        self.mouth = 0.0
        self.diving = False
        self.slam_hit = False
        self.boom_t = 0.0
        # الحرق والحفرة
        self.fire_prog = 0.0
        self.hole_open = 0.0
        # الجحيم
        self.lava = False
        self.tear = None
        self.tear_wait = 0.0
        self.ghost_t = 0.0

    # ---------- واجهة مشتركة ----------
    @property
    def markers(self):
        return (0.75, 0.5) if self.phase == 2 else ()

    @property
    def hitbox(self):
        return pygame.Rect(int(self.cx - self.hw * 0.85), int(self.cy - self.hh * 0.85),
                           int(self.hw * 1.7), int(self.hh * 1.7))

    @property
    def winding(self):
        return self.state == "attack" and self.atk_t < 0.5

    def can_be_hit(self):
        return self.state in ("idle", "attack")

    def holes(self):
        if self.state == "burn" and self.hole_open > 0:
            half = HOLE_W / 2 * self.hole_open
            return [(HOLE_X - half, HOLE_X + half)]
        return []

    def hazard_ranges(self):
        if self.state in ("idle", "attack") and self.lava:
            return [(0, WIDTH)]
        if self.state == "burn" and self.fire_prog > 0:
            fl = WIDTH * (1 - self.fire_prog)
            rngs = [(fl, WIDTH)]
            for hl, hr in self.holes():
                new = []
                for a, b in rngs:
                    if hr <= a or hl >= b:
                        new.append((a, b))
                        continue
                    if a < hl:
                        new.append((a, hl))
                    if hr < b:
                        new.append((hr, b))
                rngs = new
            return rngs
        return []

    # ---------- ضرر ----------
    def take_damage(self, game, dmg):
        if not self.can_be_hit():
            return False
        self.hp -= dmg
        self.flash = 0.07
        if self.hp <= 0:
            self.hp = 0
            self.attack = None
            self.tear = None
            self.lava = False
            game.clear_hazards()
            if self.phase == 1:
                self.state = "burn"
                self.state_t = 0.0
                self.target_cx = self.base_x
                game.shake = 16
            else:
                self.state = "dying"
                self.state_t = 0.0
                self.boom_t = 0.0
                game.shake = 14
        return True

    def enter_hell(self):
        self.phase = 2
        self.max_hp = float(DEVIL_HP_HELL)
        self.hp = self.max_hp
        self.state = "hell_intro"
        self.state_t = 0.0
        self.attack = None
        self.last_attack = None
        self.lava = False
        self.tear = None
        self.tear_wait = 0.0
        self.ghost_t = 0.0
        self.fire_prog = 0.0
        self.hole_open = 0.0
        self.cx = self.base_x
        self.target_cx = self.base_x

    # ---------- تحديث ----------
    def update(self, game, dt):
        self.t += dt
        self.flash = max(0.0, self.flash - dt)
        self.mouth = max(0.0, self.mouth - dt)
        step = 420.0 * dt
        self.cx += clamp(self.target_cx - self.cx, -step, step)
        self.cy = DEVIL_HOVER_Y + math.sin(self.t * 1.5) * 28

        st = self.state
        if st == "idle":
            self.state_t += dt
            if self.phase == 1:
                delay = 1.1
            else:
                delay = 1.5 if self.lava else 1.0
            if self.state_t >= delay:
                self.start_attack(game)
            if self.phase == 2:
                self.hell_extras(game, dt)
        elif st == "attack":
            self.atk_t += dt
            if self.run_attack(game, dt):
                self.state = "idle"
                self.state_t = 0.0
                self.attack = None
            if self.phase == 2:
                self.hell_extras(game, dt)
        elif st == "burn":
            self.state_t += dt
            bt = self.state_t
            game.shake = max(game.shake, 3)
            self.fire_prog = clamp((bt - 0.9) / 2.4, 0.0, 1.0)
            self.hole_open = clamp((bt - 3.4) / 0.7, 0.0, 1.0)
            if bt >= 11.0:
                game.pending_descend = True
        elif st == "hell_intro":
            self.state_t += dt
            if self.state_t >= 2.2:
                self.state = "idle"
                self.state_t = 0.0
        elif st == "dying":
            self.state_t += dt
            self.boom_t -= dt
            game.shake = max(game.shake, 5)
            if self.boom_t <= 0:
                self.boom_t = 0.06
                hb = self.hitbox
                bx = random.uniform(hb.left, hb.right)
                by = random.uniform(hb.top, hb.bottom)
                game.burst(bx, by, random.choice(((255, 220, 90), (255, 90, 40), (255, 255, 255))),
                           8, 300, 0.6, 7, 200)
            if self.state_t >= 2.4:
                self.state = "dead"
                hb = self.hitbox
                game.burst(hb.centerx, hb.centery, (255, 200, 120), 50, 520, 1.2, 10, 300)
                game.shake = 20

    # ---------- مميزات الجحيم (أشباح + دموع) ----------
    def hell_extras(self, game, dt):
        frac = self.hp / self.max_hp
        # أشباح بعد ما يتشال ربع الدم
        if frac <= 0.75:
            self.ghost_t -= dt
            limit = 3 if self.lava else 2
            if self.ghost_t <= 0 and len(game.ghosts) < limit:
                self.ghost_t = 6.0
                game.spawn_ghost()
        # دموع بعد النص
        if frac <= 0.5:
            if not self.lava:
                self.lava = True
                self.tear_wait = 1.5
                game.shake = max(game.shake, 14)
            if self.tear is None:
                self.tear_wait -= dt
                if self.tear_wait <= 0:
                    px = game.player.x
                    x = clamp(px + random.uniform(-50, 50), 40, WIDTH - 40)
                    tear = EnemyBullet(x, -40, 0, 300, pink=(random.random() < 0.65),
                                       kind="tear", radius=22)
                    game.enemy_bullets.append(tear)
                    self.tear = tear
            else:
                tr = self.tear
                if (not tr.alive) or (tr not in game.enemy_bullets):
                    game.burst(tr.x, GROUND_Y - 10, (150, 200, 255), 10, 260, 0.4, 5, 500)
                    game.shake_random_platform()
                    self.tear = None
                    self.tear_wait = 0.9

    # ---------- الهجمات ----------
    def start_attack(self, game):
        choices = ["balls", "twins"]
        if self.lava:
            choices = ["balls"]   # الأرض لافا - مفيش توأم
        pool = [a for a in choices if a != self.last_attack] or choices
        self.attack = random.choice(pool)
        self.last_attack = self.attack
        self.state = "attack"
        self.atk_t = 0.0
        self.fire_t = 0.0
        self.volley = 0

    def run_attack(self, game, dt):
        if self.attack == "balls":
            return self.do_balls(game, dt)
        return self.do_twins(game, dt)

    def mouth_pos(self):
        return self.cx - self.hw * 0.55, self.cy + 30

    def do_balls(self, game, dt):
        """10 كرات: دفعة كل مرة كرتين × 5 دفعات - معظمها وردي (باري)."""
        if self.atk_t < 0.6:
            return False
        volleys = 5
        self.fire_t -= dt
        if self.volley < volleys and self.fire_t <= 0:
            self.fire_t = 0.75 if self.phase == 1 else 0.6
            self.volley += 1
            mx, my = self.mouth_pos()
            px, py = game.player.center
            base = math.atan2(py - my, px - mx)
            spd = 310.0 if self.phase == 1 else 350.0
            for off in (-0.14, 0.14):
                ang = base + off
                game.spawn_enemy_bullet(mx, my, math.cos(ang) * spd, math.sin(ang) * spd,
                                        pink=(random.random() < 0.75), radius=15)
            self.mouth = 0.25
        return self.volley >= volleys and self.fire_t <= -0.4

    def do_twins(self, game, dt):
        if self.atk_t < 0.6:
            return False
        total = 4 if self.phase == 1 else 6
        self.fire_t -= dt
        if self.volley < total and self.fire_t <= 0:
            self.fire_t = 1.25 if self.phase == 1 else 0.95
            self.volley += 1
            mx, my = self.mouth_pos()
            game.twins.append(Twin(mx, my, 330.0 if self.phase == 1 else 410.0))
            self.mouth = 0.3
        return self.volley >= total and self.fire_t <= -1.2

    # ---------- رسم ----------
    def draw_slam_warning(self, surf):
        pass

    def draw_ground_fx(self, surf, game):
        t = self.t
        # لافا
        if self.lava and self.state in ("idle", "attack"):
            pygame.draw.rect(surf, (150, 30, 8), (0, GROUND_Y, WIDTH, HEIGHT - GROUND_Y))
            pts = [(0, HEIGHT)]
            for x in range(0, WIDTH + 20, 20):
                pts.append((x, GROUND_Y + math.sin(t * 3 + x * 0.05) * 5))
            pts.append((WIDTH, HEIGHT))
            pygame.draw.polygon(surf, (255, 110, 25), pts)
            for x in range(-90, WIDTH, 90):
                bx = x + int((t * 40) % 90)
                pygame.draw.ellipse(surf, (255, 205, 90), (bx, GROUND_Y + 22, 54, 7))
                pygame.draw.ellipse(surf, (255, 170, 60), (bx + 30, GROUND_Y + 48, 40, 6))
            return
        # نار
        if self.state == "burn" and self.fire_prog > 0:
            fl = int(WIDTH * (1 - self.fire_prog))
            holes = self.holes()
            start = max(0, fl - fl % 28)
            for x in range(start, WIDTH + 14, 28):
                if any(hl - 10 < x < hr + 10 for hl, hr in holes):
                    continue
                h = 38 + 22 * math.sin(t * 9 + x * 0.21)
                sway = math.sin(t * 7 + x) * 4
                pts = [(x - 14, GROUND_Y + 4), (x + 14, GROUND_Y + 4), (x + sway, GROUND_Y - h)]
                pygame.draw.polygon(surf, (235, 95, 30), pts)
                inner = [(x - 7, GROUND_Y + 4), (x + 7, GROUND_Y + 4), (x + sway, GROUND_Y - h * 0.55)]
                pygame.draw.polygon(surf, (255, 205, 80), inner)
        # حفرة
        for hl, hr in self.holes():
            rect = pygame.Rect(int(hl), GROUND_Y, int(hr - hl), HEIGHT - GROUND_Y)
            pygame.draw.rect(surf, (12, 0, 4), rect)
            w = rect.width
            for i in range(4):
                k = 1 - i * 0.22
                er = pygame.Rect(0, 0, int((w - 16) * k), int(46 * k))
                er.center = (rect.centerx, GROUND_Y + 40 + i * 30)
                pygame.draw.ellipse(surf, (110 + i * 25, 15, 10), er)
            pygame.draw.rect(surf, OUTLINE, rect, 4)
            if self.hole_open > 0.4:
                mid = rect.centerx
                bob = int(math.sin(t * 6) * 6)
                arrow = [(mid - 16, GROUND_Y - 78 + bob), (mid + 16, GROUND_Y - 78 + bob),
                         (mid, GROUND_Y - 50 + bob)]
                pygame.draw.polygon(surf, GOLD, arrow)
                pygame.draw.polygon(surf, OUTLINE, arrow, 3)

    def draw(self, surf, game):
        if self.state == "dead":
            return
        jx = jy = 0
        if self.state in ("burn", "dying", "hell_intro"):
            jx, jy = random.randint(-4, 4), random.randint(-4, 4)
        cx, cy = self.cx + jx, self.cy + jy
        hw, hh = self.hw, self.hh
        hell = self.phase == 2
        t = self.t

        col = (205, 45, 45) if not hell else (150, 25, 70)
        if self.flash > 0:
            col = (255, 255, 255)
        horn = (95, 18, 22)
        edge = (255, 235, 60) if self.winding else OUTLINE

        # ظل
        height = GROUND_Y - (cy + hh)
        sw = hw * 1.3 * clamp(1.0 - height / 700.0, 0.5, 1.0)
        if not self.lava:
            pygame.draw.ellipse(surf, (70, 30, 30), (int(cx - sw), GROUND_Y - 6, int(sw * 2), 14))

        # ذيل
        tail = [(cx + hw * 0.8, cy + hh * 0.4),
                (cx + hw * 1.25, cy + hh * 0.55 + math.sin(t * 4) * 10),
                (cx + hw * 1.5, cy + hh * 0.2 + math.sin(t * 4 + 1) * 12)]
        pygame.draw.lines(surf, edge, False, tail, 10)
        pygame.draw.lines(surf, col, False, tail, 5)
        tx, ty = tail[-1]
        tip = [(tx - 10, ty + 6), (tx + 16, ty - 14), (tx + 14, ty + 10)]
        pygame.draw.polygon(surf, col, tip)
        pygame.draw.polygon(surf, edge, tip, 3)

        # قرون
        for s in (-1, 1):
            pts = [(cx + s * hw * 0.25, cy - hh * 0.85), (cx + s * hw * 0.95, cy - hh * 0.55),
                   (cx + s * hw * 0.85, cy - hh - 46)]
            pygame.draw.polygon(surf, horn, pts)
            pygame.draw.polygon(surf, edge, pts, 4)

        # لهب على الراس في الجحيم
        if hell:
            for i in range(5):
                fx = cx - 40 + i * 20
                fh = 30 + 14 * math.sin(t * 10 + i * 1.7)
                pts = [(fx - 9, cy - hh + 8), (fx, cy - hh - fh), (fx + 9, cy - hh + 8)]
                pygame.draw.polygon(surf, (255, 120, 30), pts)
                pts2 = [(fx - 4, cy - hh + 8), (fx, cy - hh - fh * 0.55), (fx + 4, cy - hh + 8)]
                pygame.draw.polygon(surf, (255, 225, 110), pts2)

        # الجسم
        body = pygame.Rect(int(cx - hw), int(cy - hh), hw * 2, hh * 2)
        pygame.draw.ellipse(surf, col, body)
        belly = pygame.Rect(int(cx - hw * 0.55), int(cy + hh * 0.05), int(hw * 1.1), int(hh * 0.85))
        pygame.draw.ellipse(surf, lighter(col, 35), belly)
        pygame.draw.ellipse(surf, edge, body, 6)

        # العيون
        px, py = game.player.center
        for ex, ey in ((cx - 38, cy - 30), (cx + 8, cy - 34)):
            pygame.draw.circle(surf, (255, 230, 80), (int(ex), int(ey)), 17)
            dx, dy = px - ex, py - ey
            n = math.hypot(dx, dy) or 1.0
            pygame.draw.circle(surf, OUTLINE, (int(ex + dx / n * 6), int(ey + dy / n * 6)), 7)
            pygame.draw.circle(surf, OUTLINE, (int(ex), int(ey)), 17, 3)
        pygame.draw.line(surf, OUTLINE, (cx - 62, cy - 62), (cx - 22, cy - 48), 6)
        pygame.draw.line(surf, OUTLINE, (cx + 28, cy - 64), (cx - 8, cy - 50), 6)

        # الفم + الأسنان
        openness = 36 if self.winding else 14 + 30 * clamp(self.mouth / 0.25, 0.0, 1.0)
        mouth = pygame.Rect(0, 0, 90, int(openness))
        mouth.center = (int(cx - 22), int(cy + 34))
        pygame.draw.ellipse(surf, (60, 10, 15), mouth)
        for i in range(5):
            tx = mouth.left + 12 + i * 16
            teeth = [(tx, mouth.top + 3), (tx + 13, mouth.top + 3), (tx + 6, mouth.top + 14)]
            pygame.draw.polygon(surf, (255, 255, 255), teeth)
        pygame.draw.ellipse(surf, edge, mouth, 4)


# ======================================================================
# اللعبة
# ======================================================================
class Game:
    def __init__(self):
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption("Boss Fight - Grumpy Gloop & The Devil")
        self.canvas = pygame.Surface((WIDTH, HEIGHT))
        self.clock = pygame.time.Clock()
        self.font_big = pygame.font.SysFont(None, 110)
        self.font_mid = pygame.font.SysFont(None, 56)
        self.font_story = pygame.font.SysFont(None, 40)
        self.font_small = pygame.font.SysFont(None, 30)
        self.font_tiny = pygame.font.SysFont(None, 24)

        self.bgs = {name: make_background(name) for name in THEMES}
        self.grain = make_grain()
        self.vignette = make_vignette()
        self.cloud_x = 0.0

        self.best_time = load_best_time()
        self.snap = (0.0, 0, 0)
        self.state = "menu"
        self.paused_from = "playing"
        self.reset_fight(1)

    # ---------- إعداد ----------
    def reset_fight(self, stage=1):
        self.stage = stage
        self.player = Player()
        self.boss = Boss() if stage == 1 else Devil()
        self.theme = "desert" if stage == 1 else "dusk"
        self.platforms = make_platforms(STAGE1_PLATFORMS)
        self.player_bullets = []
        self.enemy_bullets = []
        self.shockwaves = []
        self.twins = []
        self.ghosts = []
        self.particles = []
        self.time = 0.0
        self.parries = 0
        self.hits_taken = 0
        self.intro_t = 0.0
        self.shake = 0.0
        self.hitstop = 0.0
        self.title_t = 0.0
        self.pending_descend = False
        self.grade = "-"
        self.new_record = False

    def start_fight(self):
        self.reset_fight(1)
        self.snap = (0.0, 0, 0)
        self.state = "intro"

    def start_stage2(self):
        weapon = self.player.weapon
        self.reset_fight(2)
        self.player.weapon = weapon
        self.time, self.parries, self.hits_taken = self.snap
        self.state = "intro"

    def retry(self):
        if self.stage == 2:
            self.start_stage2()
        else:
            self.start_fight()

    def quit(self):
        pygame.quit()
        sys.exit()

    # ---------- مساعدات ----------
    def spawn_enemy_bullet(self, x, y, vx, vy, **kw):
        self.enemy_bullets.append(EnemyBullet(x, y, vx, vy, **kw))

    def spawn_ghost(self):
        spots = [(150, 190), (310, 140), (470, 200), (630, 150), (240, 280)]
        free = [s for s in spots
                if all(abs(g.bx - s[0]) + abs(g.by - s[1]) > 120 for g in self.ghosts)]
        if not free:
            return
        x, y = random.choice(free)
        self.ghosts.append(Ghost(x, y))
        self.burst(x, y, (210, 230, 255), 12, 240, 0.5, 5, 0)

    def shake_random_platform(self):
        solid = [p for p in self.platforms if p.state == "solid"]
        if solid:
            random.choice(solid).shake()

    def clear_hazards(self):
        self.enemy_bullets.clear()
        self.shockwaves.clear()
        self.twins.clear()
        for g in self.ghosts:
            self.burst(g.x, g.y, (210, 230, 255), 10, 260, 0.5, 5, 0)
        self.ghosts.clear()

    def burst(self, x, y, color, n=10, speed=240, life=0.5, size=5, gravity=600):
        if len(self.particles) > 450:
            return
        for _ in range(n):
            a = random.uniform(0, math.tau)
            s = random.uniform(0.3, 1.0) * speed
            self.particles.append(Particle(
                x, y, math.cos(a) * s, math.sin(a) * s,
                random.uniform(0.6, 1.0) * life, color, size * random.uniform(0.6, 1.2), gravity))

    def player_died(self):
        self.state = "lose"
        px, py = self.player.center
        self.burst(px, py, (250, 240, 225), 30, 380, 0.9, 7, 500)
        self.burst(px, py, (220, 60, 50), 20, 300, 0.8, 6, 500)
        self.shake = 18

    def do_parry(self, eb):
        eb.alive = False
        p = self.player
        p.parry_t = 0.0
        p.parry_cd = 0.0
        p.vy = -PARRY_BOUNCE
        p.on_ground = False
        p.air_dash_used = False
        p.meter = min(METER_MAX, p.meter + METER_PER_PARRY)
        self.parries += 1
        self.hitstop = 0.12
        self.burst(eb.x, eb.y, PINK, 14, 320, 0.5, 6, 0)
        self.burst(eb.x, eb.y, (255, 230, 120), 8, 260, 0.5, 5, 0)

    def descend_to_hell(self):
        """اللاعب وقع في الحفرة -> الجحيم."""
        self.theme = "hell"
        self.platforms = make_platforms(HELL_PLATFORMS)
        self.clear_hazards()
        p = self.player
        p.x, p.y = 480.0, float(GROUND_Y)
        p.vx = p.vy = 0.0
        p.on_ground = True
        p.inv = 2.5
        p.dash_t = 0.0
        p.parry_t = 0.0
        p.drop_t = 0.0
        p.air_dash_used = False
        self.player_bullets.clear()
        self.boss.enter_hell()
        self.title_t = 3.0
        self.shake = 20
        self.burst(480, GROUND_Y, (255, 120, 40), 30, 420, 0.9, 7, 200)

    def on_boss_dead(self):
        if self.stage == 1:
            self.snap = (self.time, self.parries, self.hits_taken)
            self.state = "story"
        else:
            self.state = "ending"

    def finish_win(self):
        self.state = "win"
        t = self.time
        if self.best_time <= 0 or t < self.best_time:
            self.best_time = t
            self.new_record = True
            save_best_time(t)
        points = 100 - self.hits_taken * 12 + self.parries * 3 - max(0.0, t - 150.0) * 0.4
        if points >= 95:
            self.grade = "S"
        elif points >= 80:
            self.grade = "A"
        elif points >= 60:
            self.grade = "B"
        elif points >= 40:
            self.grade = "C"
        else:
            self.grade = "D"

    # ---------- أحداث ----------
    def handle_event(self, e):
        if e.type == pygame.QUIT:
            self.quit()
        if e.type != pygame.KEYDOWN:
            return
        k = e.key
        keys = pygame.key.get_pressed()
        if self.state == "menu":
            if k in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_z):
                self.start_fight()
            elif k == pygame.K_ESCAPE:
                self.quit()
        elif self.state in ("intro", "playing"):
            if k in (pygame.K_p, pygame.K_ESCAPE):
                self.paused_from = self.state
                self.state = "paused"
            elif k in (pygame.K_z, pygame.K_SPACE):
                self.player.press_jump(self, keys)
            elif k in (pygame.K_LSHIFT, pygame.K_RSHIFT):
                self.player.press_dash(self, keys)
            elif k in (pygame.K_v, pygame.K_k):
                self.player.press_ex(self, keys)
            elif k in (pygame.K_LALT, pygame.K_RALT, pygame.K_TAB):
                self.player.switch_weapon()
        elif self.state == "paused":
            if k in (pygame.K_p, pygame.K_ESCAPE):
                self.state = self.paused_from
            elif k == pygame.K_q:
                self.state = "menu"
        elif self.state == "story":
            if k in (pygame.K_RETURN, pygame.K_KP_ENTER):
                self.start_stage2()
        elif self.state == "ending":
            if k in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                self.finish_win()
        elif self.state == "lose":
            if k in (pygame.K_r, pygame.K_RETURN, pygame.K_SPACE):
                self.retry()
            elif k == pygame.K_ESCAPE:
                self.state = "menu"
        elif self.state == "win":
            if k in (pygame.K_r, pygame.K_RETURN, pygame.K_SPACE):
                self.start_fight()
            elif k == pygame.K_ESCAPE:
                self.state = "menu"

    # ---------- تحديث ----------
    def update_particles(self, dt):
        for p in self.particles:
            p.update(dt)
        self.particles = [p for p in self.particles if p.life > 0]

    def update(self, real_dt):
        keys = pygame.key.get_pressed()
        self.shake = max(0.0, self.shake - 45.0 * real_dt)
        self.cloud_x = (self.cloud_x + 14.0 * real_dt) % (WIDTH + 400)

        if self.state in ("menu", "paused", "story", "ending"):
            return

        if self.hitstop > 0:
            self.hitstop -= real_dt
            dt = 0.0
        else:
            dt = real_dt

        self.title_t = max(0.0, self.title_t - real_dt)
        self.update_particles(dt)
        if self.state in ("win", "lose"):
            return

        if self.state == "intro":
            self.intro_t += dt
            if self.intro_t >= 1.7:
                self.state = "playing"
                self.boss.state = "idle"
                self.boss.state_t = 0.0
        else:
            self.time += dt

        # جمر في الجحيم
        if self.theme == "hell" and dt > 0 and random.random() < 0.35:
            self.particles.append(Particle(random.uniform(0, WIDTH), HEIGHT,
                                           random.uniform(-20, 20), -random.uniform(60, 140),
                                           3.0, (255, 140, 40), 3))

        for pl in self.platforms:
            pl.update(dt)

        self.player.update(self, dt, keys)
        self.boss.update(self, dt)

        if self.pending_descend:
            self.pending_descend = False
            if self.boss.state == "burn":
                self.descend_to_hell()

        self.update_bullets(dt)
        self.check_collisions()

        if self.state in ("intro", "playing") and self.boss.state == "dead":
            self.on_boss_dead()

    def update_bullets(self, dt):
        for b in self.player_bullets:
            b.update(dt)
        self.player_bullets = [b for b in self.player_bullets if b.alive]
        target = self.player.center
        for eb in self.enemy_bullets:
            eb.update(dt, target)
        self.enemy_bullets = [eb for eb in self.enemy_bullets if eb.alive]
        for s in self.shockwaves:
            s.update(dt)
        self.shockwaves = [s for s in self.shockwaves if s.alive]
        for tw in self.twins:
            tw.update(dt)
        self.twins = [tw for tw in self.twins if tw.alive]
        for g in self.ghosts:
            g.update(self, dt)
        self.ghosts = [g for g in self.ghosts if g.alive]

    def check_collisions(self):
        boss = self.boss
        p = self.player

        # رصاص اللاعب
        for b in self.player_bullets:
            if not b.alive:
                continue
            for eb in self.enemy_bullets:
                if not (eb.shootable and eb.alive):
                    continue
                if not b.rect.colliderect(eb.rect):
                    continue
                eb.hp -= b.dmg
                self.burst(eb.x, eb.y, (200, 150, 240), 5, 200, 0.3, 4, 0)
                if eb.hp <= 0:
                    eb.alive = False
                    self.burst(eb.x, eb.y, (170, 100, 220), 14, 300, 0.5, 6, 200)
                if not b.ex:
                    b.alive = False
                    break
            if not b.alive:
                continue
            for g in self.ghosts:
                if g.alive and g.spawn_t <= 0 and b.rect.colliderect(g.rect):
                    g.hit(self, b.dmg)
                    p.meter = min(METER_MAX, p.meter + b.meter_gain * 0.5)
                    self.burst(b.x, b.y, (210, 230, 255), 3, 200, 0.25, 4, 0)
                    if not b.ex:
                        b.alive = False
                        break
            if not b.alive:
                continue
            if boss.can_be_hit() and b.rect.colliderect(boss.hitbox):
                if boss.take_damage(self, b.dmg):
                    p.meter = min(METER_MAX, p.meter + b.meter_gain)
                    self.burst(b.x, b.y, (255, 240, 160), 14 if b.ex else 4, 240, 0.3, 5, 300)
                b.alive = False

        if self.state not in ("intro", "playing") or boss.state in ("dying", "dead"):
            return

        # Parry
        if p.parry_t > 0:
            zone = p.rect.inflate(36, 36)
            for eb in self.enemy_bullets:
                if eb.alive and eb.pink and eb.rect.colliderect(zone):
                    self.do_parry(eb)
                    break

        # ضرر اللاعب
        hurt = p.hurtbox
        for eb in self.enemy_bullets:
            if eb.alive and eb.rect.colliderect(hurt):
                if p.take_hit(self):
                    eb.alive = False
        for s in self.shockwaves:
            if s.rect.colliderect(hurt):
                p.take_hit(self)
        for tw in self.twins:
            if tw.alive and tw.rect.colliderect(hurt):
                p.take_hit(self)
        if boss.diving and boss.hitbox.colliderect(hurt):
            if p.take_hit(self):
                # النطة جت فيك: بتتطير والبوس يرجع مكانه
                boss.slam_hit = True
                p.vy = -650.0
                p.on_ground = False
        # أرض نار / لافا
        ranges = boss.hazard_ranges()
        if ranges and p.alive and p.on_ground and p.y >= GROUND_Y - 1:
            if any(l <= p.x <= r for l, r in ranges):
                if p.take_hit(self):
                    p.vy = -760.0
                    p.on_ground = False

    # ---------- رسم ----------
    def draw_clouds(self, surf):
        col = CLOUD_COLORS.get(self.theme)
        if col is None:
            return
        for i, (bx, by, s) in enumerate(((100, 70, 1.0), (520, 120, 0.8), (820, 60, 1.2))):
            x = (bx + self.cloud_x) % (WIDTH + 400) - 200
            for dx, dy, w, h in ((0, 0, 110, 40), (35, -18, 80, 44), (-30, 8, 70, 30)):
                pygame.draw.ellipse(surf, col, (int(x + dx * s), int(by + dy * s), int(w * s), int(h * s)))

    def draw_platforms(self, surf):
        for p in self.platforms:
            p.draw(surf, self.theme)

    def draw_hud(self, surf):
        # HP
        card = pygame.Rect(20, HEIGHT - 58, 96, 40)
        low = self.player.hp <= 1
        col = (235, 90, 80) if (low and int(pygame.time.get_ticks() / 200) % 2 == 0) else CREAM
        pygame.draw.rect(surf, col, card, border_radius=8)
        pygame.draw.rect(surf, OUTLINE, card, 3, border_radius=8)
        draw_text(surf, f"HP {max(0, self.player.hp)}", self.font_small, OUTLINE, card.center)
        # كروت الـ Super
        for i in range(5):
            r = pygame.Rect(132 + i * 28, HEIGHT - 58, 24, 40)
            pygame.draw.rect(surf, CREAM, r, border_radius=4)
            fill = clamp(self.player.meter - i * EX_COST, 0, EX_COST) / EX_COST
            if fill > 0:
                fh = int(40 * fill)
                fr = pygame.Rect(r.left, r.bottom - fh, r.width, fh)
                pygame.draw.rect(surf, GOLD if fill >= 1 else (120, 180, 255), fr, border_radius=4)
            pygame.draw.rect(surf, OUTLINE, r, 3, border_radius=4)
        # السلاح الحالي
        wname = "SHOTGUN" if self.player.weapon == 1 else "PEASHOOTER"
        draw_text(surf, f"[ALT] {wname}", self.font_small,
                  (255, 170, 70) if self.player.weapon == 1 else CREAM,
                  (WIDTH - 20, HEIGHT - 36), topleft=False)
        # شريط الـ Boss
        boss = self.boss
        x, y, w, h = 230, 20, 500, 18
        pygame.draw.rect(surf, OUTLINE, (x - 4, y - 4, w + 8, h + 8), border_radius=8)
        pygame.draw.rect(surf, (120, 60, 50), (x, y, w, h), border_radius=6)
        frac = clamp(boss.hp / boss.max_hp, 0.0, 1.0)
        if frac > 0:
            pygame.draw.rect(surf, GOLD, (x, y, max(6, int(w * frac)), h), border_radius=6)
        for m in boss.markers:
            mx = x + int(w * m)
            pygame.draw.line(surf, OUTLINE, (mx, y), (mx, y + h), 3)
        draw_text(surf, boss.name, self.font_tiny, CREAM, (WIDTH // 2, y + h + 20))
        # الوقت
        t = self.time
        draw_text(surf, f"{int(t // 60)}:{t % 60:04.1f}", self.font_small, CREAM, (20, 18), topleft=True)

    def draw_world(self, surf):
        surf.blit(self.bgs[self.theme], (0, 0))
        self.draw_clouds(surf)
        self.boss.draw_ground_fx(surf, self)
        self.draw_platforms(surf)
        self.boss.draw_slam_warning(surf)
        self.boss.draw(surf, self)
        for s in self.shockwaves:
            s.draw(surf)
        for tw in self.twins:
            tw.draw(surf)
        for g in self.ghosts:
            g.draw(surf, self)
        for eb in self.enemy_bullets:
            eb.draw(surf)
        for b in self.player_bullets:
            b.draw(surf)
        self.player.draw(surf)
        for p in self.particles:
            p.draw(surf)

    def draw_menu(self, surf):
        surf.blit(self.bgs["desert"], (0, 0))
        self.draw_clouds(surf)
        draw_text(surf, "GRUMPY GLOOP", self.font_big, GOLD, (WIDTH // 2, 110))
        draw_text(surf, "...and the Devil is waiting", self.font_small, CREAM, (WIDTH // 2, 175))
        lines = [
            "Move: A/D or Left/Right      Jump: Z or SPACE",
            "Shoot: hold X or J      Aim: direction + Up/Down",
            "Lock position: hold C      Dash: SHIFT",
            "Super (EX): V or K  (needs a full card)",
            "Switch weapon: ALT or TAB  (shotgun = very close range)",
            "PARRY: press jump again in the air on a PINK bullet!",
            "Pause: P or ESC",
        ]
        for i, line in enumerate(lines):
            draw_text(surf, line, self.font_small, CREAM, (WIDTH // 2, 232 + i * 30))
        if int(pygame.time.get_ticks() / 450) % 2 == 0:
            draw_text(surf, "Press ENTER to start", self.font_mid, (255, 255, 255), (WIDTH // 2, 485))
        if self.best_time > 0:
            draw_text(surf, f"Best time: {self.best_time:.1f}s", self.font_tiny, CREAM, (WIDTH // 2, 525))

    def draw_story(self, surf):
        t = pygame.time.get_ticks() / 1000.0
        surf.fill((22, 4, 6))
        # لهب تحت
        for x in range(0, WIDTH + 40, 40):
            h = 60 + 35 * math.sin(t * 3 + x * 0.3) + 20 * math.sin(t * 5 + x * 0.1)
            pts = [(x - 24, HEIGHT), (x + 24, HEIGHT), (x + math.sin(t * 4 + x) * 8, HEIGHT - h)]
            pygame.draw.polygon(surf, (170, 40, 15), pts)
            pts2 = [(x - 12, HEIGHT), (x + 12, HEIGHT), (x, HEIGHT - h * 0.55)]
            pygame.draw.polygon(surf, (240, 120, 30), pts2)
        # عيون الشيطان
        for ex in (WIDTH // 2 - 70, WIDTH // 2 + 70):
            eye = pygame.Rect(0, 0, 74, 40)
            eye.center = (ex, 85)
            pygame.draw.ellipse(surf, (255, 225, 70), eye)
            pygame.draw.ellipse(surf, OUTLINE, eye, 4)
            pygame.draw.ellipse(surf, OUTLINE, pygame.Rect(ex - 5, 68, 10, 34))
        draw_text(surf, "THE DEVIL", self.font_big, (215, 45, 40), (WIDTH // 2, 190))
        lines = [
            "You made a deal with the Devil...",
            "and now he has come to collect your soul.",
            "",
            "Defeat him, or your soul is his forever.",
        ]
        for i, line in enumerate(lines):
            if line:
                draw_text(surf, line, self.font_story, CREAM, (WIDTH // 2, 275 + i * 42))
        if int(pygame.time.get_ticks() / 450) % 2 == 0:
            draw_text(surf, "Press ENTER", self.font_mid, (255, 255, 255), (WIDTH // 2, 465))

    def draw_ending(self, surf):
        surf.fill((8, 0, 2))
        draw_text(surf, "DON'T MAKE A DEAL", self.font_big, (215, 45, 40), (WIDTH // 2, 190))
        draw_text(surf, "WITH THE DEVIL", self.font_big, (215, 45, 40), (WIDTH // 2, 300))
        if int(pygame.time.get_ticks() / 450) % 2 == 0:
            draw_text(surf, "Press ENTER", self.font_mid, (255, 255, 255), (WIDTH // 2, 440))

    def draw_overlay_banner(self, surf):
        boss = self.boss
        if self.state == "intro":
            t = self.intro_t
            if t < 0.85:
                local, text = t, "READY?"
            else:
                local, text = t - 0.85, "WALLOP!"
            scale = 1.0 + max(0.0, 0.3 - local) * 2.2
            draw_text(surf, text, self.font_big, (255, 255, 255), (WIDTH // 2, HEIGHT // 2 - 30), scale)
        elif boss.state == "transition":
            draw_text(surf, "GLOOP IS ANGRY!", self.font_mid, (255, 120, 100), (WIDTH // 2, 100))
        elif boss.state == "burn":
            msg = "FALL INTO THE HOLE!" if boss.hole_open > 0.3 else "THE GROUND IS BURNING!"
            draw_text(surf, msg, self.font_mid, (255, 150, 60), (WIDTH // 2, 100))
        if self.title_t > 0:
            a = 255 if self.title_t > 0.6 else int(255 * self.title_t / 0.6)
            draw_text(surf, "THE HELL", self.font_big, (235, 60, 40), (WIDTH // 2, HEIGHT // 2 - 40),
                      alpha=a)

    def dim(self, surf, alpha=140):
        shade = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        shade.fill((20, 10, 5, alpha))
        surf.blit(shade, (0, 0))

    def draw(self):
        surf = self.canvas
        if self.state == "menu":
            self.draw_menu(surf)
        elif self.state == "story":
            self.draw_story(surf)
        elif self.state == "ending":
            self.draw_ending(surf)
        else:
            self.draw_world(surf)
            self.draw_hud(surf)
            self.draw_overlay_banner(surf)
            if self.state == "paused":
                self.dim(surf)
                draw_text(surf, "PAUSED", self.font_big, (255, 255, 255), (WIDTH // 2, HEIGHT // 2 - 30))
                draw_text(surf, "P / ESC: resume      Q: menu", self.font_small, CREAM,
                          (WIDTH // 2, HEIGHT // 2 + 40))
            elif self.state == "lose":
                self.dim(surf)
                draw_text(surf, "YOU DIED", self.font_big, (235, 90, 80), (WIDTH // 2, HEIGHT // 2 - 60))
                left = int(self.boss.hp / self.boss.max_hp * 100)
                draw_text(surf, f"Boss HP left: {left}%", self.font_mid, CREAM, (WIDTH // 2, HEIGHT // 2 + 10))
                draw_text(surf, "R / ENTER: retry      ESC: menu", self.font_small, CREAM,
                          (WIDTH // 2, HEIGHT // 2 + 60))
            elif self.state == "win":
                self.dim(surf, 110)
                draw_text(surf, "KNOCKOUT!", self.font_big, GOLD, (WIDTH // 2, 130))
                draw_text(surf, f"Time: {self.time:.1f}s", self.font_mid, CREAM, (WIDTH // 2, 215))
                draw_text(surf, f"Parries: {self.parries}    Hits taken: {self.hits_taken}", self.font_small,
                          CREAM, (WIDTH // 2, 262))
                draw_text(surf, f"Grade: {self.grade}", self.font_big, (255, 255, 255), (WIDTH // 2, 340))
                if self.new_record:
                    draw_text(surf, "NEW BEST TIME!", self.font_small, PINK, (WIDTH // 2, 410))
                draw_text(surf, "R / ENTER: fight again      ESC: menu", self.font_small, CREAM,
                          (WIDTH // 2, 470))

        # قوام الفيلم القديم
        surf.blit(self.grain, (-random.randrange(0, 40), -random.randrange(0, 40)))
        surf.blit(self.vignette, (0, 0))

        self.screen.fill((0, 0, 0))
        ox = oy = 0
        if self.shake > 0:
            m = int(self.shake)
            ox = random.randint(-m, m)
            oy = random.randint(-m, m)
        self.screen.blit(surf, (ox, oy))

    # ---------- الحلقة الرئيسية ----------
    def run(self):
        while True:
            real_dt = min(self.clock.tick(FPS) / 1000.0, 1 / 30)
            for e in pygame.event.get():
                self.handle_event(e)
            self.update(real_dt)
            self.draw()
            pygame.display.flip()


if __name__ == "__main__":
    Game().run()