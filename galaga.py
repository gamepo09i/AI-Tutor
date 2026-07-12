"""Neon Formation - a small Galaga-style arcade shooter.

Controls
--------
Arrow keys / WASD : move
Space             : fire (also starts/restarts the game)
P                 : pause
Escape            : quit
"""

from __future__ import annotations

import math
import random
import sys
from dataclasses import dataclass

import pygame


WIDTH, HEIGHT = 960, 720
FPS = 60

BLACK = (7, 10, 28)
NAVY = (11, 20, 50)
WHITE = (242, 247, 255)
CYAN = (69, 230, 255)
BLUE = (75, 130, 255)
PINK = (255, 75, 185)
PURPLE = (159, 87, 255)
YELLOW = (255, 218, 88)
ORANGE = (255, 130, 55)
RED = (255, 67, 92)
GREEN = (91, 255, 171)


def clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def draw_text(
    surface: pygame.Surface,
    font: pygame.font.Font,
    text: str,
    position: tuple[int, int],
    color: tuple[int, int, int] = WHITE,
    center: bool = False,
) -> None:
    image = font.render(text, True, color)
    rect = image.get_rect()
    if center:
        rect.center = position
    else:
        rect.topleft = position
    surface.blit(image, rect)


def glow_circle(
    surface: pygame.Surface,
    position: tuple[int, int],
    color: tuple[int, int, int],
    radius: int,
    layers: int = 4,
) -> None:
    """Draw a cheap, attractive glow without requiring image assets."""
    glow = pygame.Surface((radius * 2 + layers * 12, radius * 2 + layers * 12), pygame.SRCALPHA)
    center = glow.get_rect().center
    for index in range(layers, 0, -1):
        expanded = radius + index * 7
        alpha = max(10, 42 - index * 7)
        pygame.draw.circle(glow, (*color, alpha), center, expanded)
    pygame.draw.circle(glow, (*color, 255), center, radius)
    surface.blit(glow, (position[0] - center[0], position[1] - center[1]))


@dataclass
class Star:
    x: float
    y: float
    speed: float
    size: int
    color: tuple[int, int, int]

    def update(self, dt: float) -> None:
        self.y += self.speed * dt
        if self.y > HEIGHT + 4:
            self.y = -4
            self.x = random.randrange(WIDTH)

    def draw(self, surface: pygame.Surface) -> None:
        pygame.draw.circle(surface, self.color, (int(self.x), int(self.y)), self.size)


class Particle:
    def __init__(self, x: float, y: float, color: tuple[int, int, int], count: int = 12) -> None:
        self.x = x
        self.y = y
        self.color = color
        self.life = random.uniform(0.25, 0.65)
        self.max_life = self.life
        angle = random.uniform(0, math.tau)
        speed = random.uniform(45, 190)
        self.vx = math.cos(angle) * speed
        self.vy = math.sin(angle) * speed
        self.radius = random.uniform(1.5, 4.5)

    def update(self, dt: float) -> None:
        self.life -= dt
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.vx *= 0.98
        self.vy *= 0.98

    def draw(self, surface: pygame.Surface) -> None:
        if self.life <= 0:
            return
        alpha = int(255 * self.life / self.max_life)
        radius = max(1, int(self.radius * self.life / self.max_life))
        image = pygame.Surface((radius * 2 + 4, radius * 2 + 4), pygame.SRCALPHA)
        pygame.draw.circle(image, (*self.color, alpha), image.get_rect().center, radius)
        surface.blit(image, (int(self.x - image.get_width() / 2), int(self.y - image.get_height() / 2)))


class Bullet:
    def __init__(self, x: float, y: float, enemy: bool = False) -> None:
        self.x = x
        self.y = y
        self.enemy = enemy
        self.speed = 350 if enemy else 720
        self.rect = pygame.Rect(0, 0, 5, 18 if not enemy else 14)
        self.rect.center = (int(x), int(y))

    def update(self, dt: float) -> bool:
        self.y += self.speed * dt * (1 if self.enemy else -1)
        self.rect.center = (int(self.x), int(self.y))
        return -30 < self.y < HEIGHT + 30

    def draw(self, surface: pygame.Surface) -> None:
        color = ORANGE if self.enemy else CYAN
        glow_circle(surface, (int(self.x), int(self.y)), color, 3, layers=2)
        pygame.draw.rect(surface, color, self.rect, border_radius=2)


class Player:
    def __init__(self) -> None:
        self.width = 44
        self.height = 34
        self.x = WIDTH / 2
        self.y = HEIGHT - 78
        self.speed = 470
        self.cooldown = 0.0
        self.lives = 3
        self.invulnerable = 0.0

    @property
    def rect(self) -> pygame.Rect:
        return pygame.Rect(int(self.x - self.width / 2), int(self.y - self.height / 2), self.width, self.height)

    def reset_position(self) -> None:
        self.x = WIDTH / 2
        self.y = HEIGHT - 78

    def update(self, dt: float, keys: pygame.key.ScancodeWrapper) -> None:
        direction = 0
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            direction -= 1
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            direction += 1
        self.x += direction * self.speed * dt
        self.x = clamp(self.x, 36, WIDTH - 36)
        self.cooldown = max(0, self.cooldown - dt)
        self.invulnerable = max(0, self.invulnerable - dt)

    def fire(self) -> Bullet | None:
        if self.cooldown > 0:
            return None
        self.cooldown = 0.17
        return Bullet(self.x, self.y - 22)

    def hit(self) -> bool:
        if self.invulnerable > 0:
            return False
        self.lives -= 1
        self.invulnerable = 2.0
        self.reset_position()
        return True

    def draw(self, surface: pygame.Surface) -> None:
        if self.invulnerable > 0 and int(self.invulnerable * 12) % 2 == 0:
            return
        x, y = int(self.x), int(self.y)
        glow_circle(surface, (x, y + 8), CYAN, 10, layers=3)
        ship = [(x, y - 22), (x - 23, y + 17), (x - 9, y + 12), (x, y + 22), (x + 9, y + 12), (x + 23, y + 17)]
        pygame.draw.polygon(surface, (26, 107, 190), ship)
        pygame.draw.lines(surface, CYAN, True, ship, 2)
        pygame.draw.polygon(surface, WHITE, [(x, y - 14), (x - 7, y + 8), (x + 7, y + 8)])
        pygame.draw.line(surface, YELLOW, (x - 13, y + 17), (x - 18, y + 26), 3)
        pygame.draw.line(surface, YELLOW, (x + 13, y + 17), (x + 18, y + 26), 3)


class Alien:
    def __init__(self, row: int, column: int, wave: int) -> None:
        self.row = row
        self.column = column
        self.wave = wave
        self.base_x = 152 + column * 73
        self.base_y = 108 + row * 54
        self.x = self.base_x
        self.y = self.base_y
        self.width = 42
        self.height = 30
        self.diving = False
        self.dive_time = 0.0
        self.dive_start_x = 0.0
        self.dive_start_y = 0.0
        self.alive = True
        palette = [PINK, PURPLE, BLUE, GREEN, YELLOW]
        self.color = palette[row % len(palette)]
        self.value = (5 - row) * 10 + wave * 2

    @property
    def rect(self) -> pygame.Rect:
        return pygame.Rect(int(self.x - self.width / 2), int(self.y - self.height / 2), self.width, self.height)

    def start_dive(self, formation_x: float, formation_y: float) -> None:
        if self.diving or not self.alive:
            return
        self.diving = True
        self.dive_time = 0
        self.dive_start_x = self.base_x + formation_x
        self.dive_start_y = self.base_y + formation_y

    def update(self, dt: float, formation_x: float, formation_y: float) -> None:
        if not self.diving:
            self.x = self.base_x + formation_x
            self.y = self.base_y + formation_y + math.sin(pygame.time.get_ticks() * 0.002 + self.column) * 2
            return
        self.dive_time += dt
        self.x = self.dive_start_x + math.sin(self.dive_time * 4.2 + self.column) * 155
        self.y = self.dive_start_y + self.dive_time * (185 + self.wave * 8)
        if self.y > HEIGHT + 50:
            self.diving = False
            self.x = self.base_x + formation_x
            self.y = self.base_y + formation_y

    def draw(self, surface: pygame.Surface) -> None:
        x, y = int(self.x), int(self.y)
        glow_circle(surface, (x, y), self.color, 7, layers=2)
        if self.row % 2 == 0:
            body = [(x - 21, y - 7), (x - 13, y - 16), (x - 4, y - 10), (x + 4, y - 10), (x + 13, y - 16), (x + 21, y - 7), (x + 15, y + 13), (x + 7, y + 7), (x, y + 15), (x - 7, y + 7), (x - 15, y + 13)]
            pygame.draw.polygon(surface, self.color, body)
            pygame.draw.lines(surface, WHITE, True, body, 1)
            pygame.draw.circle(surface, NAVY, (x - 8, y - 2), 3)
            pygame.draw.circle(surface, NAVY, (x + 8, y - 2), 3)
        else:
            body = [(x, y - 17), (x + 20, y - 4), (x + 16, y + 13), (x + 6, y + 8), (x, y + 17), (x - 6, y + 8), (x - 16, y + 13), (x - 20, y - 4)]
            pygame.draw.polygon(surface, self.color, body)
            pygame.draw.lines(surface, WHITE, True, body, 1)
            pygame.draw.circle(surface, NAVY, (x - 7, y - 2), 3)
            pygame.draw.circle(surface, NAVY, (x + 7, y - 2), 3)


def make_wave(number: int) -> list[Alien]:
    rows = min(5, 3 + (number - 1) // 2)
    columns = 9 if number < 3 else 10
    return [Alien(row, column, number) for row in range(rows) for column in range(columns)]


class Game:
    def __init__(self) -> None:
        pygame.init()
        pygame.display.set_caption("NEON FORMATION // GALAGA-STYLE SHOOTER")
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        self.clock = pygame.time.Clock()
        self.title_font = pygame.font.Font(None, 76)
        self.large_font = pygame.font.Font(None, 48)
        self.ui_font = pygame.font.Font(None, 28)
        self.small_font = pygame.font.Font(None, 22)
        self.stars = [
            Star(random.randrange(WIDTH), random.randrange(HEIGHT), random.uniform(24, 100), random.choice([1, 1, 1, 2]), random.choice([(85, 105, 165), (104, 74, 166), (64, 157, 184)]))
            for _ in range(100)
        ]
        self.player = Player()
        self.bullets: list[Bullet] = []
        self.aliens: list[Alien] = []
        self.particles: list[Particle] = []
        self.score = 0
        self.wave = 1
        self.high_score = 0
        self.state = "title"
        self.paused = False
        self.formation_x = 0.0
        self.formation_direction = 1
        self.formation_speed = 72.0
        self.enemy_fire_timer = 1.0
        self.dive_timer = 2.5
        self.banner_timer = 0.0
        self.banner = ""

    def reset(self) -> None:
        self.player = Player()
        self.bullets.clear()
        self.particles.clear()
        self.score = 0
        self.wave = 1
        self.formation_x = 0
        self.formation_direction = 1
        self.formation_speed = 72
        self.enemy_fire_timer = 1.0
        self.dive_timer = 2.5
        self.banner_timer = 0
        self.aliens = make_wave(self.wave)
        self.state = "playing"
        self.paused = False

    def add_explosion(self, x: float, y: float, color: tuple[int, int, int], count: int = 14) -> None:
        self.particles.extend(Particle(x, y, color, count) for _ in range(count))

    def next_wave(self) -> None:
        self.wave += 1
        self.aliens = make_wave(self.wave)
        self.formation_x = 0
        self.formation_direction = 1
        self.formation_speed = min(142, 72 + self.wave * 9)
        self.enemy_fire_timer = max(0.5, 1.1 - self.wave * 0.035)
        self.dive_timer = max(0.9, 2.7 - self.wave * 0.1)
        self.banner = f"WAVE {self.wave}"
        self.banner_timer = 1.2

    def handle_event(self, event: pygame.event.Event) -> bool:
        if event.type == pygame.QUIT:
            return False
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                return False
            if event.key == pygame.K_p and self.state == "playing":
                self.paused = not self.paused
            if event.key == pygame.K_SPACE:
                if self.state in ("title", "game_over"):
                    self.reset()
                elif self.state == "playing" and not self.paused:
                    bullet = self.player.fire()
                    if bullet:
                        self.bullets.append(bullet)
        return True

    def update(self, dt: float) -> None:
        for star in self.stars:
            star.update(dt)
        for particle in self.particles:
            particle.update(dt)
        self.particles = [particle for particle in self.particles if particle.life > 0]
        if self.state != "playing" or self.paused:
            return

        keys = pygame.key.get_pressed()
        self.player.update(dt, keys)
        if keys[pygame.K_SPACE]:
            bullet = self.player.fire()
            if bullet:
                self.bullets.append(bullet)

        edge = 305
        self.formation_x += self.formation_direction * self.formation_speed * dt
        if self.formation_x > edge or self.formation_x < -edge:
            self.formation_x = clamp(self.formation_x, -edge, edge)
            self.formation_direction *= -1
            for alien in self.aliens:
                if alien.alive and not alien.diving:
                    alien.base_y += 11

        self.dive_timer -= dt
        if self.dive_timer <= 0:
            candidates = [alien for alien in self.aliens if alien.alive and not alien.diving]
            if candidates:
                random.choice(candidates).start_dive(self.formation_x, 0)
            self.dive_timer = max(0.85, random.uniform(1.5, 3.3) - self.wave * 0.05)

        for alien in self.aliens:
            if alien.alive:
                alien.update(dt, self.formation_x, 0)

        self.enemy_fire_timer -= dt
        if self.enemy_fire_timer <= 0:
            shooters = [alien for alien in self.aliens if alien.alive]
            if shooters:
                shooter = random.choice(shooters)
                self.bullets.append(Bullet(shooter.x, shooter.y + 20, enemy=True))
            self.enemy_fire_timer = max(0.38, random.uniform(0.65, 1.25) - self.wave * 0.025)

        self.bullets = [bullet for bullet in self.bullets if bullet.update(dt)]
        self.check_collisions()
        if all(not alien.alive for alien in self.aliens):
            self.next_wave()
        self.banner_timer = max(0, self.banner_timer - dt)

    def check_collisions(self) -> None:
        player_rect = self.player.rect
        for bullet in self.bullets:
            if bullet.enemy:
                if bullet.rect.colliderect(player_rect):
                    bullet.y = HEIGHT + 100
                    bullet.rect.y = int(bullet.y)
                    if self.player.hit():
                        self.add_explosion(self.player.x, self.player.y, ORANGE, 16)
                        if self.player.lives <= 0:
                            self.state = "game_over"
                            self.high_score = max(self.high_score, self.score)
                    continue
            else:
                for alien in self.aliens:
                    if alien.alive and bullet.rect.colliderect(alien.rect):
                        alien.alive = False
                        bullet.y = -100
                        bullet.rect.y = int(bullet.y)
                        self.score += alien.value
                        self.high_score = max(self.high_score, self.score)
                        self.add_explosion(alien.x, alien.y, alien.color, 11)
                        break

        for alien in self.aliens:
            if alien.alive and (alien.rect.colliderect(player_rect) or alien.y > HEIGHT - 42):
                alien.alive = False
                self.add_explosion(alien.x, alien.y, alien.color, 14)
                if self.player.hit():
                    self.add_explosion(self.player.x, self.player.y, ORANGE, 16)
                    if self.player.lives <= 0:
                        self.state = "game_over"
                        self.high_score = max(self.high_score, self.score)

    def draw_background(self) -> None:
        self.screen.fill(BLACK)
        pygame.draw.rect(self.screen, (9, 15, 39), (0, 0, WIDTH, HEIGHT // 2))
        for star in self.stars:
            star.draw(self.screen)
        pygame.draw.line(self.screen, (28, 56, 105), (0, HEIGHT - 44), (WIDTH, HEIGHT - 44), 1)

    def draw_hud(self) -> None:
        draw_text(self.screen, self.ui_font, f"SCORE  {self.score:06d}", (24, 18), CYAN)
        draw_text(self.screen, self.ui_font, f"WAVE  {self.wave:02d}", (WIDTH // 2 - 55, 18), YELLOW)
        draw_text(self.screen, self.ui_font, "LIVES", (WIDTH - 125, 18), WHITE)
        for index in range(self.player.lives):
            x = WIDTH - 47 - index * 24
            pygame.draw.polygon(self.screen, CYAN, [(x, 29), (x - 8, 43), (x + 8, 43)])

    def draw_overlay(self) -> None:
        shade = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        shade.fill((4, 7, 22, 170))
        self.screen.blit(shade, (0, 0))
        if self.state == "title":
            draw_text(self.screen, self.title_font, "NEON FORMATION", (WIDTH // 2, 194), CYAN, center=True)
            draw_text(self.screen, self.large_font, "A GALAGA-STYLE SHOOTER", (WIDTH // 2, 260), PINK, center=True)
            draw_text(self.screen, self.ui_font, "PILOT  //  DODGE  //  DOMINATE", (WIDTH // 2, 311), WHITE, center=True)
            pygame.draw.rect(self.screen, (21, 39, 80), (WIDTH // 2 - 174, 375, 348, 70), border_radius=8)
            pygame.draw.rect(self.screen, CYAN, (WIDTH // 2 - 174, 375, 348, 70), 2, border_radius=8)
            draw_text(self.screen, self.large_font, "PRESS SPACE", (WIDTH // 2, 410), YELLOW, center=True)
            draw_text(self.screen, self.small_font, "Move: ARROWS / WASD     Fire: SPACE     Pause: P", (WIDTH // 2, 505), WHITE, center=True)
        elif self.state == "game_over":
            draw_text(self.screen, self.title_font, "SIGNAL LOST", (WIDTH // 2, 230), RED, center=True)
            draw_text(self.screen, self.large_font, f"FINAL SCORE  {self.score:06d}", (WIDTH // 2, 315), WHITE, center=True)
            draw_text(self.screen, self.ui_font, "PRESS SPACE TO FLY AGAIN", (WIDTH // 2, 405), YELLOW, center=True)
        elif self.paused:
            draw_text(self.screen, self.title_font, "PAUSED", (WIDTH // 2, 300), WHITE, center=True)
            draw_text(self.screen, self.ui_font, "Press P to resume", (WIDTH // 2, 360), CYAN, center=True)

    def draw(self) -> None:
        self.draw_background()
        for alien in self.aliens:
            if alien.alive:
                alien.draw(self.screen)
        for bullet in self.bullets:
            bullet.draw(self.screen)
        for particle in self.particles:
            particle.draw(self.screen)
        if self.state == "playing":
            self.player.draw(self.screen)
            self.draw_hud()
            if self.banner_timer > 0:
                draw_text(self.screen, self.large_font, self.banner, (WIDTH // 2, HEIGHT // 2 - 45), YELLOW, center=True)
        if self.state != "playing" or self.paused:
            self.draw_overlay()
        pygame.display.flip()

    def run(self) -> None:
        running = True
        while running:
            dt = min(self.clock.tick(FPS) / 1000.0, 0.05)
            for event in pygame.event.get():
                running = self.handle_event(event)
            self.update(dt)
            self.draw()
        pygame.quit()
        sys.exit()


if __name__ == "__main__":
    Game().run()
