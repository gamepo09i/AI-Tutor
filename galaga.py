"""Neon arcade shooter inspired by classic wave-based space games.

Controls: A/D or Left/Right to move, Space to fire, P to pause, R to restart,
and Escape to quit.
"""

import random
import sys
from dataclasses import dataclass

import pygame


WIDTH, HEIGHT = 960, 720
FPS = 60
BG = (5, 8, 25)
CYAN = (71, 230, 255)
PINK = (255, 75, 170)
YELLOW = (255, 224, 92)
WHITE = (235, 245, 255)


@dataclass
class Bullet:
    rect: pygame.Rect
    dy: int
    color: tuple


@dataclass
class Alien:
    rect: pygame.Rect
    row: int
    col: int
    color: tuple
    points: int


class Game:
    def __init__(self):
        pygame.init()
        pygame.display.set_caption("NEON GALAXY // GALAGA-STYLE SHOOTER")
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        self.clock = pygame.time.Clock()
        self.font = pygame.font.Font(None, 28)
        self.big_font = pygame.font.Font(None, 72)
        self.title_font = pygame.font.Font(None, 34)
        self.stars = [(random.randrange(WIDTH), random.randrange(HEIGHT), random.choice((1, 1, 1, 2))) for _ in range(110)]
        self.best_score = 0
        self.reset()

    def reset(self):
        self.player = pygame.Rect(WIDTH // 2 - 24, HEIGHT - 72, 48, 30)
        self.player_speed = 7
        self.bullets = []
        self.enemy_bullets = []
        self.aliens = []
        self.particles = []
        self.score = 0
        self.lives = 3
        self.wave = 1
        self.alien_dx = 2
        self.alien_drop = 0
        self.shot_cooldown = 0
        self.enemy_shot_timer = 80
        self.paused = False
        self.game_over = False
        self.spawn_wave()

    def spawn_wave(self):
        self.aliens.clear()
        colors = [(255, 90, 180), (255, 155, 70), (91, 235, 255), (149, 112, 255)]
        rows, cols = min(4 + self.wave // 2, 6), 10
        gap_x, gap_y = 72, 48
        start_x = (WIDTH - (cols - 1) * gap_x) // 2 - 18
        for row in range(rows):
            for col in range(cols):
                x = start_x + col * gap_x
                y = 90 + row * gap_y
                self.aliens.append(Alien(pygame.Rect(x, y, 36, 27), row, col, colors[row % len(colors)], (rows - row) * 10))
        self.alien_dx = 2 + min(self.wave * 0.25, 3)
        self.enemy_shot_timer = max(35, 100 - self.wave * 5)

    def draw_text(self, text, pos, color=WHITE, font=None, center=False):
        surface = (font or self.font).render(text, True, color)
        rect = surface.get_rect()
        rect.center = pos if center else rect.center
        if not center:
            rect.topleft = pos
        self.screen.blit(surface, rect)

    def draw_background(self):
        self.screen.fill(BG)
        for x, y, size in self.stars:
            pygame.draw.circle(self.screen, (40 + size * 30, 55 + size * 20, 100 + size * 35), (x, y), size)
        pygame.draw.line(self.screen, (25, 36, 76), (24, 55), (WIDTH - 24, 55), 1)
        pygame.draw.line(self.screen, (25, 36, 76), (24, HEIGHT - 105), (WIDTH - 24, HEIGHT - 105), 1)

    def draw_player(self):
        x, y, w, h = self.player
        points = [(x + w // 2, y - 13), (x + w, y + h), (x + w // 2, y + h - 7), (x, y + h)]
        pygame.draw.polygon(self.screen, CYAN, points)
        pygame.draw.polygon(self.screen, (12, 45, 88), [(x + w // 2, y - 6), (x + w - 9, y + h - 3), (x + 9, y + h - 3)])
        pygame.draw.line(self.screen, WHITE, (x + w // 2, y - 8), (x + w // 2, y + 9), 2)
        pygame.draw.circle(self.screen, PINK, (x + w // 2, y + 15), 4)

    def draw_alien(self, alien):
        r = alien.rect
        c = alien.color
        pygame.draw.rect(self.screen, c, (r.x + 7, r.y + 4, r.w - 14, r.h - 8), border_radius=4)
        pygame.draw.polygon(self.screen, c, [(r.x + 7, r.y + 9), (r.x, r.y + 17), (r.x + 7, r.y + 20), (r.x + 14, r.y + 25), (r.x + 14, r.y + 3)])
        pygame.draw.polygon(self.screen, c, [(r.right - 7, r.y + 9), (r.right, r.y + 17), (r.right - 7, r.y + 20), (r.right - 14, r.y + 25), (r.right - 14, r.y + 3)])
        pygame.draw.rect(self.screen, BG, (r.x + 11, r.y + 11, 5, 5))
        pygame.draw.rect(self.screen, BG, (r.right - 16, r.y + 11, 5, 5))

    def explode(self, center, color):
        for _ in range(12):
            self.particles.append([pygame.Vector2(center), pygame.Vector2(random.uniform(-3, 3), random.uniform(-3, 3)), 22, color])

    def update_particles(self):
        for p in self.particles[:]:
            p[0] += p[1]
            p[2] -= 1
            if p[2] <= 0:
                self.particles.remove(p)
            else:
                pygame.draw.circle(self.screen, p[3], (round(p[0].x), round(p[0].y)), max(1, p[2] // 5))

    def update(self):
        if self.paused or self.game_over:
            return
        keys = pygame.key.get_pressed()
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            self.player.x -= self.player_speed
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            self.player.x += self.player_speed
        self.player.clamp_ip(pygame.Rect(24, 0, WIDTH - 48, HEIGHT))
        self.shot_cooldown = max(0, self.shot_cooldown - 1)
        if keys[pygame.K_SPACE] and self.shot_cooldown == 0:
            self.bullets.append(Bullet(pygame.Rect(self.player.centerx - 2, self.player.top - 14, 4, 15), -11, YELLOW))
            self.shot_cooldown = 10
        for bullet in self.bullets[:]:
            bullet.rect.y += bullet.dy
            if bullet.rect.bottom < 55:
                self.bullets.remove(bullet)
        for bullet in self.enemy_bullets[:]:
            bullet.rect.y += bullet.dy
            if bullet.rect.top > HEIGHT:
                self.enemy_bullets.remove(bullet)
            elif bullet.rect.colliderect(self.player):
                self.enemy_bullets.remove(bullet)
                self.lives -= 1
                self.explode(self.player.center, PINK)
                if self.lives <= 0:
                    self.game_over = True
        edge_hit = any(a.rect.left <= 25 or a.rect.right >= WIDTH - 25 for a in self.aliens)
        if edge_hit:
            self.alien_dx *= -1
            self.alien_drop = 16
        for alien in self.aliens:
            alien.rect.x += round(self.alien_dx)
            alien.rect.y += self.alien_drop
            if alien.rect.bottom >= self.player.top or alien.rect.colliderect(self.player):
                self.game_over = True
        self.alien_drop = 0
        self.enemy_shot_timer -= 1
        if self.enemy_shot_timer <= 0 and self.aliens:
            shooter = random.choice(self.aliens)
            self.enemy_bullets.append(Bullet(pygame.Rect(shooter.rect.centerx - 2, shooter.rect.bottom, 4, 13), 5, PINK))
            self.enemy_shot_timer = max(25, 95 - self.wave * 5)
        for bullet in self.bullets[:]:
            for alien in self.aliens[:]:
                if bullet.rect.colliderect(alien.rect):
                    if bullet in self.bullets:
                        self.bullets.remove(bullet)
                    self.aliens.remove(alien)
                    self.score += alien.points
                    self.best_score = max(self.best_score, self.score)
                    self.explode(alien.rect.center, alien.color)
                    break
        if not self.aliens:
            self.wave += 1
            self.spawn_wave()

    def draw(self):
        self.draw_background()
        self.draw_text(f"SCORE  {self.score:05d}", (30, 18), YELLOW)
        self.draw_text(f"WAVE  {self.wave}", (WIDTH // 2 - 50, 18), CYAN)
        self.draw_text(f"LIVES  {'◆ ' * self.lives}", (WIDTH - 170, 18), PINK)
        for alien in self.aliens:
            self.draw_alien(alien)
        for bullet in self.bullets + self.enemy_bullets:
            pygame.draw.rect(self.screen, bullet.color, bullet.rect, border_radius=2)
            pygame.draw.circle(self.screen, bullet.color, bullet.rect.center, 5)
        self.draw_player()
        self.update_particles()
        self.draw_text("A / D or ← / →  MOVE     SPACE  FIRE     P  PAUSE     ESC  QUIT", (WIDTH // 2, HEIGHT - 82), (126, 144, 190), center=True)
        if self.paused:
            self.overlay("PAUSED", "Press P to continue")
        elif self.game_over:
            self.overlay("GAME OVER", f"Score {self.score:05d}   •   Press R to restart")
        pygame.display.flip()

    def overlay(self, title, subtitle):
        shade = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        shade.fill((3, 5, 18, 185))
        self.screen.blit(shade, (0, 0))
        self.draw_text(title, (WIDTH // 2, HEIGHT // 2 - 30), WHITE, self.big_font, True)
        self.draw_text(subtitle, (WIDTH // 2, HEIGHT // 2 + 35), CYAN, self.title_font, True)

    def run(self):
        while True:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    return
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        pygame.quit()
                        return
                    if event.key == pygame.K_p and not self.game_over:
                        self.paused = not self.paused
                    if event.key == pygame.K_r and self.game_over:
                        self.reset()
            self.update()
            self.draw()
            self.clock.tick(FPS)


if __name__ == "__main__":
    try:
        Game().run()
    except KeyboardInterrupt:
        pygame.quit()
        sys.exit(0)
