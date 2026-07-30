"""A small, self-contained Galaga-style arcade shooter built with Pygame."""

from __future__ import annotations

import math
import random
import sys

import pygame


WIDTH, HEIGHT = 800, 720
FPS = 60
PLAYER_SPEED = 430
PLAYER_SHOT_SPEED = 650
ENEMY_SHOT_SPEED = 270

BLACK = (5, 7, 18)
WHITE = (240, 245, 255)
CYAN = (58, 225, 255)
BLUE = (70, 110, 255)
YELLOW = (255, 225, 70)
ORANGE = (255, 145, 50)
RED = (255, 70, 95)
PURPLE = (190, 80, 255)
GREEN = (75, 255, 150)


def clamp(value: float, low: float, high: float) -> float:
    return max(low, min(value, high))


class Star:
    def __init__(self, initial: bool = False) -> None:
        self.x = random.randrange(WIDTH)
        self.y = random.randrange(HEIGHT) if initial else -5
        self.speed = random.uniform(35, 155)
        self.size = 1 if self.speed < 95 else 2
        shade = int(clamp(105 + self.speed, 130, 255))
        self.color = (shade // 2, shade // 2, shade)

    def update(self, dt: float) -> None:
        self.y += self.speed * dt
        if self.y > HEIGHT:
            self.__init__()

    def draw(self, surface: pygame.Surface) -> None:
        pygame.draw.circle(surface, self.color, (int(self.x), int(self.y)), self.size)


class Bullet:
    def __init__(
        self, x: float, y: float, velocity: float, enemy: bool = False
    ) -> None:
        self.x, self.y = x, y
        self.velocity = velocity
        self.enemy = enemy
        self.rect = pygame.Rect(0, 0, 5 if not enemy else 6, 17)

    def update(self, dt: float) -> None:
        self.y += self.velocity * dt
        self.rect.center = (round(self.x), round(self.y))

    def draw(self, surface: pygame.Surface) -> None:
        color = RED if self.enemy else YELLOW
        glow = pygame.Rect(0, 0, self.rect.width + 6, self.rect.height + 7)
        glow.center = self.rect.center
        pygame.draw.rect(surface, (*color, 45), glow, border_radius=4)
        pygame.draw.rect(surface, color, self.rect, border_radius=3)
        if not self.enemy:
            pygame.draw.rect(
                surface, WHITE, (self.rect.x + 1, self.rect.y, 2, 8), border_radius=1
            )

    @property
    def offscreen(self) -> bool:
        return self.y < -30 or self.y > HEIGHT + 30


class Player:
    def __init__(self) -> None:
        self.x = WIDTH / 2
        self.y = HEIGHT - 65
        self.width = 48
        self.height = 38
        self.cooldown = 0.0
        self.invulnerable = 1.7
        self.rect = pygame.Rect(0, 0, self.width, self.height)
        self.rect.center = (self.x, self.y)

    def update(self, dt: float, keys: pygame.key.ScancodeWrapper) -> None:
        direction = (
            int(keys[pygame.K_RIGHT] or keys[pygame.K_d])
            - int(keys[pygame.K_LEFT] or keys[pygame.K_a])
        )
        self.x = clamp(
            self.x + direction * PLAYER_SPEED * dt,
            self.width / 2 + 12,
            WIDTH - self.width / 2 - 12,
        )
        self.cooldown = max(0.0, self.cooldown - dt)
        self.invulnerable = max(0.0, self.invulnerable - dt)
        self.rect.center = (round(self.x), round(self.y))

    def shoot(self) -> Bullet | None:
        if self.cooldown > 0:
            return None
        self.cooldown = 0.22
        return Bullet(self.x, self.y - self.height / 2, -PLAYER_SHOT_SPEED)

    def draw(self, surface: pygame.Surface, time: float) -> None:
        if self.invulnerable > 0 and int(time * 12) % 2:
            return
        x, y = int(self.x), int(self.y)
        # Engine flame.
        flame_length = 13 + int(math.sin(time * 22) * 5)
        pygame.draw.polygon(
            surface,
            ORANGE,
            [(x - 9, y + 15), (x, y + 15 + flame_length), (x + 9, y + 15)],
        )
        pygame.draw.polygon(
            surface,
            YELLOW,
            [(x - 4, y + 15), (x, y + 20 + flame_length // 2), (x + 4, y + 15)],
        )
        # Ship wings and body.
        pygame.draw.polygon(
            surface,
            BLUE,
            [
                (x, y - 22),
                (x + 10, y - 4),
                (x + 24, y + 13),
                (x + 9, y + 10),
                (x + 5, y + 18),
                (x - 5, y + 18),
                (x - 9, y + 10),
                (x - 24, y + 13),
                (x - 10, y - 4),
            ],
        )
        pygame.draw.polygon(
            surface, CYAN, [(x, y - 18), (x + 7, y + 11), (x, y + 6), (x - 7, y + 11)]
        )
        pygame.draw.circle(surface, WHITE, (x, y - 5), 3)


class Alien:
    COLORS = (PURPLE, RED, GREEN, ORANGE)

    def __init__(self, col: int, row: int, wave: int) -> None:
        self.col, self.row = col, row
        self.x = 0.0
        self.y = 0.0
        self.width, self.height = 42, 32
        self.color = self.COLORS[row % len(self.COLORS)]
        self.points = (4 - min(row, 3)) * 50
        self.phase = random.random() * math.tau
        self.rect = pygame.Rect(0, 0, self.width, self.height)
        self.wave = wave

    def position(self, offset: float, bob: float) -> None:
        spacing_x = 68
        start_x = WIDTH / 2 - (9 - 1) * spacing_x / 2
        self.x = start_x + self.col * spacing_x + offset
        self.y = 112 + self.row * 58 + math.sin(bob + self.phase) * 4
        self.rect.center = (round(self.x), round(self.y))

    def draw(self, surface: pygame.Surface, time: float) -> None:
        x, y = int(self.x), int(self.y)
        flap = 4 if int(time * 6 + self.phase) % 2 else 0
        pygame.draw.ellipse(surface, self.color, (x - 16, y - 13, 32, 25))
        pygame.draw.polygon(
            surface,
            self.color,
            [
                (x - 12, y - 4),
                (x - 24, y - 13 + flap),
                (x - 19, y + 11),
                (x - 8, y + 7),
                (x, y + 15),
                (x + 8, y + 7),
                (x + 19, y + 11),
                (x + 24, y - 13 + flap),
                (x + 12, y - 4),
            ],
        )
        pygame.draw.ellipse(surface, (35, 20, 65), (x - 10, y - 6, 20, 13))
        pygame.draw.circle(surface, YELLOW, (x - 5, y - 1), 3)
        pygame.draw.circle(surface, YELLOW, (x + 5, y - 1), 3)


class Game:
    def __init__(self) -> None:
        pygame.init()
        pygame.display.set_caption("Star Vanguard")
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        self.clock = pygame.time.Clock()
        self.font = pygame.font.SysFont("consolas", 25, bold=True)
        self.small_font = pygame.font.SysFont("consolas", 17, bold=True)
        self.large_font = pygame.font.SysFont("consolas", 62, bold=True)
        self.stars = [Star(True) for _ in range(90)]
        self.elapsed = 0.0
        self.high_score = 0
        self.reset()

    def reset(self) -> None:
        self.player = Player()
        self.player_bullets: list[Bullet] = []
        self.enemy_bullets: list[Bullet] = []
        self.score = 0
        self.lives = 3
        self.wave = 1
        self.aliens: list[Alien] = []
        self.formation_offset = 0.0
        self.formation_direction = 1
        self.enemy_shot_timer = 1.2
        self.wave_delay = 0.0
        self.game_over = False
        self.paused = False
        self.spawn_wave()

    def spawn_wave(self) -> None:
        rows = min(3 + (self.wave - 1) // 2, 5)
        self.aliens = [Alien(col, row, self.wave) for row in range(rows) for col in range(9)]
        self.formation_offset = 0.0
        self.formation_direction = 1
        self.wave_delay = 0.0

    def fire_enemy_bullet(self) -> None:
        if not self.aliens:
            return
        bottom_by_col: dict[int, Alien] = {}
        for alien in self.aliens:
            if alien.col not in bottom_by_col or alien.row > bottom_by_col[alien.col].row:
                bottom_by_col[alien.col] = alien
        shooter = random.choice(list(bottom_by_col.values()))
        speed = ENEMY_SHOT_SPEED + self.wave * 14
        self.enemy_bullets.append(Bullet(shooter.x, shooter.y + 18, speed, True))

    def hit_player(self) -> None:
        if self.player.invulnerable > 0:
            return
        self.lives -= 1
        self.enemy_bullets.clear()
        if self.lives <= 0:
            self.game_over = True
            self.high_score = max(self.high_score, self.score)
        else:
            self.player.x = WIDTH / 2
            self.player.invulnerable = 2.0

    def handle_events(self) -> bool:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    return False
                if event.key == pygame.K_p and not self.game_over:
                    self.paused = not self.paused
                if event.key == pygame.K_r and self.game_over:
                    self.reset()
                if event.key == pygame.K_SPACE and not self.paused and not self.game_over:
                    bullet = self.player.shoot()
                    if bullet:
                        self.player_bullets.append(bullet)
        return True

    def update(self, dt: float) -> None:
        self.elapsed += dt
        for star in self.stars:
            star.update(dt)
        if self.paused or self.game_over:
            return

        keys = pygame.key.get_pressed()
        self.player.update(dt, keys)
        if keys[pygame.K_SPACE]:
            bullet = self.player.shoot()
            if bullet:
                self.player_bullets.append(bullet)

        formation_speed = 48 + self.wave * 7
        self.formation_offset += self.formation_direction * formation_speed * dt
        if abs(self.formation_offset) > 62:
            self.formation_offset = clamp(self.formation_offset, -62, 62)
            self.formation_direction *= -1
        for alien in self.aliens:
            alien.position(self.formation_offset, self.elapsed * 2.4)

        for bullet in self.player_bullets + self.enemy_bullets:
            bullet.update(dt)
        self.player_bullets = [b for b in self.player_bullets if not b.offscreen]
        self.enemy_bullets = [b for b in self.enemy_bullets if not b.offscreen]

        self.enemy_shot_timer -= dt
        if self.enemy_shot_timer <= 0 and self.aliens:
            self.fire_enemy_bullet()
            base = max(0.28, 0.92 - self.wave * 0.055)
            self.enemy_shot_timer = random.uniform(base, base + 0.65)

        for bullet in self.player_bullets[:]:
            hit = next((alien for alien in self.aliens if bullet.rect.colliderect(alien.rect)), None)
            if hit:
                self.player_bullets.remove(bullet)
                self.aliens.remove(hit)
                self.score += hit.points

        for bullet in self.enemy_bullets[:]:
            if bullet.rect.colliderect(self.player.rect):
                self.enemy_bullets.remove(bullet)
                self.hit_player()
                break

        if not self.aliens:
            self.wave_delay += dt
            if self.wave_delay >= 1.8:
                self.wave += 1
                self.player.invulnerable = 1.0
                self.spawn_wave()

    def draw_text_center(
        self, text: str, font: pygame.font.Font, color: tuple[int, int, int], y: int
    ) -> None:
        image = font.render(text, True, color)
        self.screen.blit(image, image.get_rect(center=(WIDTH // 2, y)))

    def draw(self) -> None:
        self.screen.fill(BLACK)
        glow = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        pygame.draw.circle(glow, (30, 25, 110, 55), (WIDTH // 2, HEIGHT // 2), 360)
        self.screen.blit(glow, (0, 0))
        for star in self.stars:
            star.draw(self.screen)

        for alien in self.aliens:
            alien.draw(self.screen, self.elapsed)
        for bullet in self.player_bullets + self.enemy_bullets:
            bullet.draw(self.screen)
        if not self.game_over:
            self.player.draw(self.screen, self.elapsed)

        pygame.draw.line(self.screen, (40, 65, 105), (18, 52), (WIDTH - 18, 52), 2)
        score = self.font.render(f"SCORE  {self.score:06}", True, WHITE)
        wave = self.font.render(f"WAVE  {self.wave}", True, CYAN)
        lives = self.font.render(f"LIVES  {self.lives}", True, GREEN if self.lives > 1 else RED)
        self.screen.blit(score, (22, 16))
        self.screen.blit(wave, wave.get_rect(midtop=(WIDTH // 2, 16)))
        self.screen.blit(lives, lives.get_rect(topright=(WIDTH - 22, 16)))

        if not self.aliens and not self.game_over:
            self.draw_text_center(f"WAVE {self.wave} CLEARED!", self.font, YELLOW, 340)
        if self.paused:
            overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 155))
            self.screen.blit(overlay, (0, 0))
            self.draw_text_center("PAUSED", self.large_font, CYAN, 330)
            self.draw_text_center("Press P to continue", self.small_font, WHITE, 390)
        if self.game_over:
            overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 185))
            self.screen.blit(overlay, (0, 0))
            self.draw_text_center("GAME OVER", self.large_font, RED, 285)
            self.draw_text_center(f"FINAL SCORE  {self.score}", self.font, WHITE, 360)
            self.draw_text_center(f"HIGH SCORE  {self.high_score}", self.small_font, YELLOW, 400)
            self.draw_text_center("Press R to play again", self.small_font, CYAN, 450)

        controls = self.small_font.render(
            "MOVE: \u2190 \u2192 / A D     FIRE: SPACE     PAUSE: P     QUIT: ESC",
            True,
            (135, 150, 185),
        )
        self.screen.blit(controls, controls.get_rect(midbottom=(WIDTH // 2, HEIGHT - 10)))
        pygame.display.flip()

    def run(self) -> None:
        running = True
        while running:
            dt = min(self.clock.tick(FPS) / 1000.0, 0.05)
            running = self.handle_events()
            self.update(dt)
            self.draw()
        pygame.quit()


if __name__ == "__main__":
    try:
        Game().run()
    except KeyboardInterrupt:
        pygame.quit()
        sys.exit(0)
