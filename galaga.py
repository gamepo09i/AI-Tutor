"""A compact, asset-free Galaga-style arcade shooter built with Pygame."""

from __future__ import annotations

import math
import random
import sys

import pygame


WIDTH, HEIGHT = 900, 700
FPS = 60
NAVY = (4, 7, 24)
WHITE = (235, 244, 255)
CYAN = (55, 225, 255)
YELLOW = (255, 224, 76)
RED = (255, 75, 105)
PURPLE = (169, 100, 255)


def clamp(value: float, low: float, high: float) -> float:
    return max(low, min(value, high))


class Bullet:
    def __init__(self, x: float, y: float, speed: float, enemy: bool = False):
        self.x, self.y = x, y
        self.speed = speed
        self.enemy = enemy
        self.rect = pygame.Rect(0, 0, 7 if not enemy else 8, 18 if not enemy else 14)
        self.rect.center = (round(x), round(y))

    def update(self, dt: float) -> None:
        self.y += self.speed * dt
        self.rect.center = (round(self.x), round(self.y))

    def draw(self, screen: pygame.Surface) -> None:
        color = RED if self.enemy else YELLOW
        pygame.draw.rect(screen, color, self.rect, border_radius=4)
        glow = self.rect.inflate(8, 8)
        pygame.draw.rect(screen, (*color, 45), glow, width=2, border_radius=7)


class Player:
    def __init__(self) -> None:
        self.x, self.y = WIDTH / 2, HEIGHT - 65
        self.rect = pygame.Rect(0, 0, 48, 42)
        self.rect.center = (round(self.x), round(self.y))
        self.cooldown = 0.0
        self.invulnerable = 1.5

    def update(self, dt: float, keys: pygame.key.ScancodeWrapper) -> None:
        direction = keys[pygame.K_RIGHT] + keys[pygame.K_d] - keys[pygame.K_LEFT] - keys[pygame.K_a]
        self.x = clamp(self.x + direction * 390 * dt, 30, WIDTH - 30)
        self.rect.center = (round(self.x), round(self.y))
        self.cooldown = max(0.0, self.cooldown - dt)
        self.invulnerable = max(0.0, self.invulnerable - dt)

    def shoot(self) -> Bullet | None:
        if self.cooldown:
            return None
        self.cooldown = 0.23
        return Bullet(self.x, self.y - 30, -610)

    def draw(self, screen: pygame.Surface, now: int) -> None:
        if self.invulnerable and (now // 90) % 2:
            return
        x, y = round(self.x), round(self.y)
        pygame.draw.polygon(screen, CYAN, [(x, y - 25), (x - 23, y + 19), (x, y + 10), (x + 23, y + 19)])
        pygame.draw.polygon(screen, WHITE, [(x, y - 17), (x - 7, y + 9), (x + 7, y + 9)])
        pygame.draw.polygon(screen, PURPLE, [(x - 12, y + 14), (x - 5, y + 29), (x, y + 15)])
        pygame.draw.polygon(screen, PURPLE, [(x + 12, y + 14), (x + 5, y + 29), (x, y + 15)])


class Alien:
    COLORS = [(255, 92, 137), (172, 106, 255), (52, 224, 215), (255, 184, 71)]

    def __init__(self, home_x: float, home_y: float, row: int, phase: float):
        self.home_x, self.home_y = home_x, home_y
        self.x, self.y = home_x, home_y
        self.row, self.phase = row, phase
        self.rect = pygame.Rect(0, 0, 42, 34)

    @property
    def points(self) -> int:
        return (4 - self.row) * 25

    def update(self, elapsed: float, wave: int) -> None:
        sway = math.sin(elapsed * (1.15 + wave * 0.035) + self.phase)
        self.x = self.home_x + sway * (38 + min(wave, 8) * 3)
        self.y = self.home_y + math.sin(elapsed * 2 + self.phase) * 7
        self.rect.center = (round(self.x), round(self.y))

    def draw(self, screen: pygame.Surface) -> None:
        color = self.COLORS[self.row % len(self.COLORS)]
        x, y = round(self.x), round(self.y)
        pygame.draw.ellipse(screen, color, (x - 20, y - 13, 40, 25))
        pygame.draw.polygon(screen, color, [(x - 19, y), (x - 28, y + 15), (x - 8, y + 8)])
        pygame.draw.polygon(screen, color, [(x + 19, y), (x + 28, y + 15), (x + 8, y + 8)])
        pygame.draw.ellipse(screen, NAVY, (x - 10, y - 5, 7, 8))
        pygame.draw.ellipse(screen, NAVY, (x + 3, y - 5, 7, 8))
        pygame.draw.line(screen, WHITE, (x - 14, y - 13), (x - 20, y - 22), 2)
        pygame.draw.line(screen, WHITE, (x + 14, y - 13), (x + 20, y - 22), 2)


class Game:
    def __init__(self) -> None:
        pygame.init()
        pygame.display.set_caption("Star Squadron")
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        self.clock = pygame.time.Clock()
        self.font = pygame.font.SysFont("arial", 25, bold=True)
        self.big_font = pygame.font.SysFont("arial", 62, bold=True)
        self.small_font = pygame.font.SysFont("arial", 19)
        random.seed()
        self.stars = [[random.randrange(WIDTH), random.randrange(HEIGHT), random.choice((35, 60, 95))] for _ in range(100)]
        self.reset()

    def reset(self) -> None:
        self.player = Player()
        self.bullets: list[Bullet] = []
        self.enemy_bullets: list[Bullet] = []
        self.score, self.lives, self.wave = 0, 3, 0
        self.game_over = self.paused = False
        self.elapsed = self.enemy_timer = 0.0
        self.new_wave()

    def new_wave(self) -> None:
        self.wave += 1
        self.aliens: list[Alien] = []
        columns = min(8 + self.wave // 3, 10)
        rows = min(3 + self.wave // 2, 5)
        spacing_x = 72
        start_x = WIDTH / 2 - (columns - 1) * spacing_x / 2
        for row in range(rows):
            for col in range(columns):
                self.aliens.append(Alien(start_x + col * spacing_x, 100 + row * 58, row, col * 0.6 + row))
        self.enemy_timer = 1.2

    def fire_enemy(self) -> None:
        if not self.aliens:
            return
        bottom_by_column: dict[int, Alien] = {}
        for alien in self.aliens:
            column = round(alien.home_x)
            if column not in bottom_by_column or alien.y > bottom_by_column[column].y:
                bottom_by_column[column] = alien
        shooter = random.choice(list(bottom_by_column.values()))
        self.enemy_bullets.append(Bullet(shooter.x, shooter.y + 20, 235 + self.wave * 14, True))

    def update(self, dt: float) -> None:
        keys = pygame.key.get_pressed()
        self.elapsed += dt
        self.player.update(dt, keys)
        if keys[pygame.K_SPACE]:
            bullet = self.player.shoot()
            if bullet:
                self.bullets.append(bullet)
        for star in self.stars:
            star[1] = (star[1] + star[2] * dt) % HEIGHT
        for alien in self.aliens:
            alien.update(self.elapsed, self.wave)
        for bullet in self.bullets + self.enemy_bullets:
            bullet.update(dt)
        self.bullets = [b for b in self.bullets if b.y > -30]
        self.enemy_bullets = [b for b in self.enemy_bullets if b.y < HEIGHT + 30]

        self.enemy_timer -= dt
        if self.enemy_timer <= 0:
            self.fire_enemy()
            self.enemy_timer = max(0.28, 1.05 - self.wave * 0.055) * random.uniform(0.65, 1.25)

        for bullet in self.bullets[:]:
            hit = next((alien for alien in self.aliens if bullet.rect.colliderect(alien.rect)), None)
            if hit:
                self.score += hit.points
                self.aliens.remove(hit)
                self.bullets.remove(bullet)
        if self.player.invulnerable <= 0:
            hit = next((b for b in self.enemy_bullets if b.rect.colliderect(self.player.rect)), None)
            if hit:
                self.enemy_bullets.remove(hit)
                self.lives -= 1
                self.player.invulnerable = 2.0
                if self.lives <= 0:
                    self.game_over = True
        if not self.aliens:
            self.score += self.wave * 150
            self.new_wave()

    def draw(self) -> None:
        self.screen.fill(NAVY)
        for x, y, speed in self.stars:
            shade = 120 + speed
            pygame.draw.circle(self.screen, (shade, shade, min(255, shade + 35)), (round(x), round(y)), 1 if speed < 90 else 2)
        for alien in self.aliens:
            alien.draw(self.screen)
        for bullet in self.bullets + self.enemy_bullets:
            bullet.draw(self.screen)
        self.player.draw(self.screen, pygame.time.get_ticks())
        self.screen.blit(self.font.render(f"SCORE  {self.score:06d}", True, WHITE), (24, 20))
        wave_text = self.font.render(f"WAVE  {self.wave}", True, CYAN)
        self.screen.blit(wave_text, (WIDTH // 2 - wave_text.get_width() // 2, 20))
        lives_text = self.font.render("SHIPS  " + "◆ " * self.lives, True, YELLOW)
        self.screen.blit(lives_text, (WIDTH - lives_text.get_width() - 24, 20))
        self.screen.blit(self.small_font.render("Move: A/D or ←/→    Fire: SPACE    Pause: P    Quit: ESC", True, (145, 160, 195)), (20, HEIGHT - 26))
        if self.paused:
            self.overlay("PAUSED", "Press P to continue")
        elif self.game_over:
            self.overlay("GAME OVER", f"Score: {self.score}   •   Press R to play again")
        pygame.display.flip()

    def overlay(self, title: str, subtitle: str) -> None:
        veil = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        veil.fill((0, 0, 16, 185))
        self.screen.blit(veil, (0, 0))
        heading = self.big_font.render(title, True, RED if self.game_over else CYAN)
        detail = self.font.render(subtitle, True, WHITE)
        self.screen.blit(heading, heading.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 35)))
        self.screen.blit(detail, detail.get_rect(center=(WIDTH // 2, HEIGHT // 2 + 35)))

    def run(self) -> None:
        while True:
            dt = min(self.clock.tick(FPS) / 1000, 0.04)
            for event in pygame.event.get():
                if event.type == pygame.QUIT or event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                    pygame.quit()
                    return
                if event.type == pygame.KEYDOWN and event.key == pygame.K_p and not self.game_over:
                    self.paused = not self.paused
                if event.type == pygame.KEYDOWN and event.key == pygame.K_r and self.game_over:
                    self.reset()
            if not self.paused and not self.game_over:
                self.update(dt)
            self.draw()


if __name__ == "__main__":
    try:
        Game().run()
    except KeyboardInterrupt:
        pygame.quit()
        sys.exit(0)
