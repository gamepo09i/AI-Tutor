"""Starwing Assault: a self-contained Galaga-style Pygame shooter."""

from __future__ import annotations

import math
import random
from dataclasses import dataclass

import pygame


WIDTH, HEIGHT = 720, 820
FPS = 60
NAVY = (5, 8, 25)
WHITE = (235, 244, 255)
CYAN = (55, 225, 255)
YELLOW = (255, 220, 75)
RED = (255, 75, 100)
PURPLE = (185, 90, 255)
GREEN = (80, 255, 160)


def clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


@dataclass
class Bullet:
    x: float
    y: float
    vy: float
    friendly: bool

    @property
    def rect(self) -> pygame.Rect:
        return pygame.Rect(int(self.x - 3), int(self.y - 9), 6, 18)


@dataclass
class Particle:
    x: float
    y: float
    vx: float
    vy: float
    life: float
    color: tuple[int, int, int]


class Alien:
    def __init__(self, row: int, col: int, wave: int) -> None:
        self.row, self.col = row, col
        self.home_x = WIDTH / 2 + (col - 4.5) * 58
        self.home_y = 145 + row * 58
        self.x, self.y = self.home_x, -80 - row * 45 - col * 9
        self.hp = 2 if row == 0 and wave > 1 else 1
        self.points = 300 if row == 0 else 150 if row < 3 else 100
        self.diving = False
        self.dive_t = 0.0
        self.dive_origin = (self.x, self.y)
        self.phase = random.random() * math.tau
        self.shot_timer = random.uniform(1.5, 4.5)

    @property
    def rect(self) -> pygame.Rect:
        return pygame.Rect(int(self.x - 19), int(self.y - 15), 38, 30)

    def update(self, dt: float, formation_dx: float, elapsed: float, speed: float) -> None:
        if self.diving:
            self.dive_t += dt * speed
            t = self.dive_t
            self.x = self.dive_origin[0] + math.sin(t * 2.3 + self.phase) * (110 + 22 * t)
            self.y = self.dive_origin[1] + 74 * t + 19 * t * t
            if self.y > HEIGHT + 35:
                self.diving = False
                self.dive_t = 0
                self.y = -35
        else:
            target_x = self.home_x + formation_dx
            target_y = self.home_y + math.sin(elapsed * 2 + self.col * .45) * 4
            self.x += (target_x - self.x) * min(1, dt * 4.2)
            self.y += (target_y - self.y) * min(1, dt * 3.0)

    def draw(self, surface: pygame.Surface) -> None:
        x, y = int(self.x), int(self.y)
        color = RED if self.row == 0 else PURPLE if self.row < 3 else CYAN
        pygame.draw.polygon(surface, color, [(x, y-15), (x+18, y-5), (x+13, y+13), (x+5, y+5), (x, y+14), (x-5, y+5), (x-13, y+13), (x-18, y-5)])
        pygame.draw.polygon(surface, WHITE, [(x, y-9), (x+7, y-2), (x, y+3), (x-7, y-2)])
        pygame.draw.circle(surface, NAVY, (x-7, y), 2)
        pygame.draw.circle(surface, NAVY, (x+7, y), 2)


class Game:
    def __init__(self) -> None:
        pygame.init()
        pygame.display.set_caption("Starwing Assault")
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        self.clock = pygame.time.Clock()
        self.font = pygame.font.SysFont("arial", 24, bold=True)
        self.big_font = pygame.font.SysFont("arial", 56, bold=True)
        self.small_font = pygame.font.SysFont("arial", 18)
        self.stars = [[random.randrange(WIDTH), random.randrange(HEIGHT), random.uniform(30, 150), random.choice([1, 1, 1, 2])] for _ in range(100)]
        self.high_score = 0
        self.state = "title"
        self.reset()

    def reset(self) -> None:
        self.player_x, self.player_y = WIDTH / 2, HEIGHT - 70
        self.score, self.lives, self.wave = 0, 3, 1
        self.bullets: list[Bullet] = []
        self.particles: list[Particle] = []
        self.aliens: list[Alien] = []
        self.fire_cooldown = self.invulnerable = self.elapsed = self.wave_banner = 0.0
        self.spawn_wave()

    def spawn_wave(self) -> None:
        self.aliens = [Alien(r, c, self.wave) for r in range(5) for c in range(10)]
        self.bullets.clear()
        self.wave_banner = 2.2

    @property
    def player_rect(self) -> pygame.Rect:
        return pygame.Rect(int(self.player_x - 20), int(self.player_y - 17), 40, 34)

    def burst(self, x: float, y: float, color: tuple[int, int, int], count: int = 14) -> None:
        for _ in range(count):
            angle, speed = random.random() * math.tau, random.uniform(45, 210)
            self.particles.append(Particle(x, y, math.cos(angle)*speed, math.sin(angle)*speed, random.uniform(.25, .7), color))

    def lose_life(self) -> None:
        if self.invulnerable > 0:
            return
        self.burst(self.player_x, self.player_y, CYAN, 28)
        self.lives -= 1
        self.invulnerable = 2.5
        self.player_x = WIDTH / 2
        if self.lives <= 0:
            self.high_score = max(self.high_score, self.score)
            self.state = "gameover"

    def update(self, dt: float) -> None:
        self.elapsed += dt
        self.fire_cooldown -= dt
        self.invulnerable -= dt
        self.wave_banner -= dt
        keys = pygame.key.get_pressed()
        direction = (keys[pygame.K_RIGHT] or keys[pygame.K_d]) - (keys[pygame.K_LEFT] or keys[pygame.K_a])
        self.player_x = clamp(self.player_x + direction * 370 * dt, 28, WIDTH - 28)
        if keys[pygame.K_SPACE] and self.fire_cooldown <= 0:
            self.bullets.append(Bullet(self.player_x, self.player_y - 23, -650, True))
            self.fire_cooldown = .19

        formation_dx = math.sin(self.elapsed * (0.75 + self.wave*.04)) * 46
        dive_chance = dt * (.14 + self.wave * .035)
        candidates = [a for a in self.aliens if not a.diving and abs(a.y-a.home_y) < 15]
        if candidates and random.random() < dive_chance and sum(a.diving for a in self.aliens) < min(2 + self.wave//2, 6):
            alien = random.choice(candidates)
            alien.diving, alien.dive_origin = True, (alien.x, alien.y)

        for alien in self.aliens:
            alien.update(dt, formation_dx, self.elapsed, 1 + self.wave*.06)
            alien.shot_timer -= dt
            if alien.shot_timer <= 0 and alien.y > 80 and random.random() < .22:
                self.bullets.append(Bullet(alien.x, alien.y + 20, 250 + self.wave*18, False))
                alien.shot_timer = random.uniform(2.0, 5.0)
            if alien.rect.colliderect(self.player_rect):
                self.lose_life()
                alien.y = HEIGHT + 100

        for bullet in self.bullets:
            bullet.y += bullet.vy * dt
        for bullet in self.bullets[:]:
            if bullet.y < -30 or bullet.y > HEIGHT + 30:
                self.bullets.remove(bullet)
                continue
            if bullet.friendly:
                hit = next((a for a in self.aliens if bullet.rect.colliderect(a.rect)), None)
                if hit:
                    if bullet in self.bullets: self.bullets.remove(bullet)
                    hit.hp -= 1
                    self.burst(hit.x, hit.y, YELLOW, 7)
                    if hit.hp <= 0:
                        self.score += hit.points * (2 if hit.diving else 1)
                        self.burst(hit.x, hit.y, RED if hit.row == 0 else PURPLE, 18)
                        self.aliens.remove(hit)
            elif bullet.rect.colliderect(self.player_rect):
                self.bullets.remove(bullet)
                self.lose_life()

        for p in self.particles[:]:
            p.x += p.vx*dt; p.y += p.vy*dt; p.vx *= .98; p.vy *= .98; p.life -= dt
            if p.life <= 0: self.particles.remove(p)
        if not self.aliens:
            self.score += 1000 * self.wave
            self.wave += 1
            self.spawn_wave()

    def draw_ship(self, x: float, y: float, scale: float = 1) -> None:
        x, y = int(x), int(y)
        points = [(x, y-int(22*scale)), (x+int(10*scale), y+int(4*scale)), (x+int(22*scale), y+int(14*scale)), (x+int(7*scale), y+int(12*scale)), (x, y+int(18*scale)), (x-int(7*scale), y+int(12*scale)), (x-int(22*scale), y+int(14*scale)), (x-int(10*scale), y+int(4*scale))]
        pygame.draw.polygon(self.screen, CYAN, points)
        pygame.draw.polygon(self.screen, WHITE, [(x, y-int(16*scale)), (x+int(5*scale), y+int(5*scale)), (x-int(5*scale), y+int(5*scale))])
        pygame.draw.polygon(self.screen, YELLOW, [(x-int(5*scale), y+int(15*scale)), (x, y+int((24+random.randrange(7))*scale)), (x+int(5*scale), y+int(15*scale))])

    def centered(self, text: str, font: pygame.font.Font, y: int, color=WHITE) -> None:
        img = font.render(text, True, color)
        self.screen.blit(img, (WIDTH//2-img.get_width()//2, y))

    def draw(self) -> None:
        self.screen.fill(NAVY)
        for star in self.stars:
            star[1] = (star[1] + star[2]/FPS) % HEIGHT
            shade = int(125 + star[2]*.7)
            pygame.draw.circle(self.screen, (shade, shade, min(255, shade+25)), (int(star[0]), int(star[1])), star[3])

        if self.state == "title":
            self.centered("STARWING", self.big_font, 205, CYAN)
            self.centered("ASSAULT", self.big_font, 265, PURPLE)
            self.draw_ship(WIDTH/2, 430, 1.8)
            self.centered("PRESS ENTER TO LAUNCH", self.font, 555, YELLOW)
            self.centered("MOVE  ← →  or  A D     FIRE  SPACE", self.small_font, 610)
            self.centered("P  pause     ESC  quit", self.small_font, 642, (150, 165, 195))
        else:
            for alien in self.aliens: alien.draw(self.screen)
            for bullet in self.bullets:
                color = YELLOW if bullet.friendly else RED
                pygame.draw.rect(self.screen, color, bullet.rect, border_radius=3)
                pygame.draw.line(self.screen, WHITE, (int(bullet.x), int(bullet.y)), (int(bullet.x), int(bullet.y-6 if bullet.friendly else bullet.y+6)), 2)
            for p in self.particles:
                pygame.draw.circle(self.screen, p.color, (int(p.x), int(p.y)), max(1, int(p.life*6)))
            if self.invulnerable <= 0 or int(self.invulnerable*10) % 2 == 0:
                self.draw_ship(self.player_x, self.player_y)
            self.screen.blit(self.font.render(f"SCORE  {self.score:07d}", True, WHITE), (22, 18))
            wave_img = self.font.render(f"WAVE  {self.wave}", True, CYAN)
            self.screen.blit(wave_img, (WIDTH//2-wave_img.get_width()//2, 18))
            for i in range(self.lives): self.draw_ship(WIDTH-30-i*34, 31, .55)
            if self.wave_banner > 0 and self.state == "playing": self.centered(f"WAVE {self.wave}", self.big_font, 370, YELLOW)
            if self.state == "paused":
                self.centered("PAUSED", self.big_font, 350, CYAN)
                self.centered("Press P to continue", self.small_font, 420)
            elif self.state == "gameover":
                veil = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA); veil.fill((0, 0, 10, 180)); self.screen.blit(veil, (0, 0))
                self.centered("GAME OVER", self.big_font, 300, RED)
                self.centered(f"SCORE  {self.score:07d}", self.font, 385)
                self.centered(f"HIGH SCORE  {self.high_score:07d}", self.small_font, 425, YELLOW)
                self.centered("Press ENTER to fly again", self.small_font, 490)
        pygame.display.flip()

    def run(self) -> None:
        running = True
        while running:
            dt = min(self.clock.tick(FPS) / 1000, .04)
            for event in pygame.event.get():
                if event.type == pygame.QUIT: running = False
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE: running = False
                    elif event.key == pygame.K_RETURN and self.state in ("title", "gameover"):
                        self.reset(); self.state = "playing"
                    elif event.key == pygame.K_p and self.state in ("playing", "paused"):
                        self.state = "paused" if self.state == "playing" else "playing"
            if self.state == "playing": self.update(dt)
            self.draw()
        pygame.quit()


if __name__ == "__main__":
    Game().run()
