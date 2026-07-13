"""Stellar Strike: a self-contained arcade formation shooter.

Run with: python3 stellar_strike.py
Smoke test: SDL_VIDEODRIVER=dummy python3 stellar_strike.py --smoke-test
"""

from __future__ import annotations

import argparse
import math
import random
from dataclasses import dataclass, field

import pygame


WIDTH, HEIGHT = 1000, 720
FPS = 60
PLAYER_Y = HEIGHT - 88

INK = (10, 17, 31)
NAVY = (16, 29, 52)
GRID = (35, 64, 91)
WHITE = (236, 246, 247)
MINT = (104, 242, 196)
TEAL = (53, 186, 182)
GOLD = (247, 195, 73)
CORAL = (246, 99, 100)
VIOLET = (151, 121, 247)


@dataclass
class InputState:
    left: bool = False
    right: bool = False
    shooting: bool = False


@dataclass
class Star:
    x: float
    y: float
    speed: float
    size: int
    tint: tuple[int, int, int]

    def update(self, dt: float) -> None:
        self.y += self.speed * dt
        if self.y > HEIGHT:
            self.y = 0
            self.x = random.randrange(WIDTH)


@dataclass
class Particle:
    pos: pygame.Vector2
    velocity: pygame.Vector2
    color: tuple[int, int, int]
    life: float
    max_life: float
    radius: float

    def update(self, dt: float) -> bool:
        self.pos += self.velocity * dt
        self.velocity *= 0.97
        self.life -= dt
        return self.life > 0

    def draw(self, screen: pygame.Surface) -> None:
        progress = max(0, self.life / self.max_life)
        radius = max(1, int(self.radius * progress))
        color = tuple(int(channel * progress) for channel in self.color)
        pygame.draw.circle(screen, color, self.pos, radius)


@dataclass
class Bullet:
    pos: pygame.Vector2
    velocity: pygame.Vector2
    owner: str
    damage: int = 1
    radius: int = 4

    def update(self, dt: float) -> bool:
        self.pos += self.velocity * dt
        return -30 < self.pos.y < HEIGHT + 30

    @property
    def rect(self) -> pygame.Rect:
        return pygame.Rect(int(self.pos.x - self.radius), int(self.pos.y - 10), self.radius * 2, 20)

    def draw(self, screen: pygame.Surface) -> None:
        color = MINT if self.owner == "player" else CORAL
        glow = pygame.Surface((30, 42), pygame.SRCALPHA)
        pygame.draw.ellipse(glow, (*color, 40), (1, 1, 28, 40))
        screen.blit(glow, (self.pos.x - 15, self.pos.y - 21))
        pygame.draw.rect(screen, color, (self.pos.x - 2, self.pos.y - 8, 4, 16), border_radius=2)
        pygame.draw.circle(screen, WHITE, (int(self.pos.x), int(self.pos.y - 6)), 2)


@dataclass
class Enemy:
    row: int
    col: int
    value: int
    color: tuple[int, int, int]
    home: pygame.Vector2
    pos: pygame.Vector2
    alive: bool = True
    diving: bool = False
    dive_time: float = 0.0
    dive_start: pygame.Vector2 = field(default_factory=lambda: pygame.Vector2())
    dive_side: int = 1

    @property
    def rect(self) -> pygame.Rect:
        return pygame.Rect(int(self.pos.x - 17), int(self.pos.y - 13), 34, 27)

    def begin_dive(self) -> None:
        self.diving = True
        self.dive_time = 0.0
        self.dive_start = self.pos.copy()
        self.dive_side = random.choice((-1, 1))

    def update_dive(self, dt: float) -> bool:
        self.dive_time += dt
        t = self.dive_time
        sweep = math.sin(t * 2.9) * 170 * self.dive_side
        drift = math.sin(t * 5.8) * 22
        self.pos.x = self.dive_start.x + sweep + drift
        self.pos.y = self.dive_start.y + (t * 220) + (t * t * 75)
        return self.pos.y > HEIGHT + 55 or self.pos.x < -70 or self.pos.x > WIDTH + 70

    def draw(self, screen: pygame.Surface) -> None:
        x, y = int(self.pos.x), int(self.pos.y)
        glow = pygame.Surface((62, 52), pygame.SRCALPHA)
        pygame.draw.ellipse(glow, (*self.color, 34), (4, 6, 54, 38))
        screen.blit(glow, (x - 31, y - 26))

        wing_color = tuple(max(0, channel - 32) for channel in self.color)
        pygame.draw.polygon(screen, wing_color, [(x - 20, y), (x - 9, y - 12), (x - 7, y + 13), (x - 25, y + 10)])
        pygame.draw.polygon(screen, wing_color, [(x + 20, y), (x + 9, y - 12), (x + 7, y + 13), (x + 25, y + 10)])
        pygame.draw.ellipse(screen, self.color, (x - 12, y - 13, 24, 25))
        pygame.draw.rect(screen, WHITE, (x - 6, y - 4, 4, 4), border_radius=1)
        pygame.draw.rect(screen, WHITE, (x + 2, y - 4, 4, 4), border_radius=1)
        pygame.draw.line(screen, WHITE, (x - 5, y + 7), (x + 5, y + 7), 2)


class Game:
    def __init__(self, screen: pygame.Surface) -> None:
        self.screen = screen
        self.clock = pygame.time.Clock()
        self.font_small = pygame.font.SysFont("Menlo", 14, bold=True)
        self.font_medium = pygame.font.SysFont("Menlo", 23, bold=True)
        self.font_large = pygame.font.SysFont("Georgia", 50, bold=True)
        self.stars = self.make_stars()
        self.high_score = 0
        self.reset_run()

    def make_stars(self) -> list[Star]:
        palette = [(99, 151, 179), (111, 216, 205), (250, 228, 166), (255, 255, 255)]
        return [
            Star(
                random.randrange(WIDTH),
                random.randrange(HEIGHT),
                random.uniform(15, 115),
                random.choice((1, 1, 1, 2)),
                random.choice(palette),
            )
            for _ in range(115)
        ]

    def reset_run(self) -> None:
        self.player_x = WIDTH / 2
        self.player_cooldown = 0.0
        self.player_invulnerable = 0.0
        self.lives = 3
        self.score = 0
        self.wave = 1
        self.enemies: list[Enemy] = []
        self.player_bullets: list[Bullet] = []
        self.enemy_bullets: list[Bullet] = []
        self.particles: list[Particle] = []
        self.formation_x = 180.0
        self.formation_y = 120.0
        self.formation_speed = 52.0
        self.formation_direction = 1
        self.dive_timer = 1.8
        self.enemy_shot_timer = 0.9
        self.wave_delay = 0.0
        self.game_over = False
        self.paused = False
        self.flash_timer = 0.0
        self.screen_shake = 0.0
        self.make_wave()

    def make_wave(self) -> None:
        self.enemies.clear()
        rows = min(5, 4 + (self.wave - 1) // 3)
        columns = 8
        spacing_x, spacing_y = 80, 55
        colors = [VIOLET, CORAL, GOLD, TEAL, MINT]
        for row in range(rows):
            for col in range(columns):
                home = pygame.Vector2(self.formation_x + col * spacing_x, self.formation_y + row * spacing_y)
                self.enemies.append(Enemy(row, col, 50 + (rows - row) * 25, colors[row], home, home.copy()))
        self.formation_speed = 52 + self.wave * 8
        self.dive_timer = max(1.05, 2.45 - self.wave * 0.1)
        self.wave_delay = 1.15

    def player_rect(self) -> pygame.Rect:
        return pygame.Rect(int(self.player_x - 21), PLAYER_Y - 18, 42, 39)

    def fire_player_bullet(self) -> None:
        if self.player_cooldown > 0 or self.game_over or self.wave_delay > 0:
            return
        self.player_bullets.append(Bullet(pygame.Vector2(self.player_x, PLAYER_Y - 23), pygame.Vector2(0, -610), "player"))
        self.player_cooldown = 0.19

    def spawn_particles(self, pos: pygame.Vector2, color: tuple[int, int, int], amount: int, speed: float = 150) -> None:
        for _ in range(amount):
            angle = random.random() * math.tau
            velocity = pygame.Vector2(math.cos(angle), math.sin(angle)) * random.uniform(speed * 0.3, speed)
            self.particles.append(Particle(pos.copy(), velocity, color, random.uniform(0.25, 0.7), 0.7, random.uniform(2, 5)))

    def damage_player(self) -> None:
        if self.player_invulnerable > 0:
            return
        self.lives -= 1
        self.player_invulnerable = 1.9
        self.screen_shake = 0.38
        self.flash_timer = 0.12
        self.spawn_particles(pygame.Vector2(self.player_x, PLAYER_Y), CORAL, 28, 255)
        if self.lives <= 0:
            self.game_over = True
            self.high_score = max(self.high_score, self.score)

    def update_formation(self, dt: float) -> None:
        living = [enemy for enemy in self.enemies if enemy.alive and not enemy.diving]
        if not living:
            return
        left_column = min(enemy.col for enemy in living)
        right_column = max(enemy.col for enemy in living)
        left = self.formation_x + left_column * 80
        right = self.formation_x + right_column * 80
        step = self.formation_speed * self.formation_direction * dt
        next_left = left + step
        next_right = right + step

        if next_left <= 44:
            self.formation_x += 44 - left
            self.formation_direction = 1
            self.formation_y += 18
        elif next_right >= WIDTH - 44:
            self.formation_x += WIDTH - 44 - right
            self.formation_direction = -1
            self.formation_y += 18
        else:
            self.formation_x += step
        pulse = math.sin(pygame.time.get_ticks() / 280) * 3
        for enemy in living:
            enemy.home = pygame.Vector2(self.formation_x + enemy.col * 80, self.formation_y + enemy.row * 55)
            enemy.pos = enemy.home + pygame.Vector2(0, pulse if enemy.col % 2 else -pulse)

    def update_enemies(self, dt: float) -> None:
        self.update_formation(dt)
        for enemy in self.enemies:
            if not enemy.alive or not enemy.diving:
                continue
            if enemy.update_dive(dt):
                enemy.diving = False
                enemy.pos = enemy.home.copy()

        living = [enemy for enemy in self.enemies if enemy.alive]
        self.dive_timer -= dt
        if self.dive_timer <= 0 and living:
            candidates = [enemy for enemy in living if not enemy.diving]
            if candidates:
                random.choice(candidates).begin_dive()
            self.dive_timer = max(0.85, 2.1 - self.wave * 0.08) + random.random() * 0.8

        self.enemy_shot_timer -= dt
        if self.enemy_shot_timer <= 0 and living:
            shooter = random.choice(living)
            target = pygame.Vector2(self.player_x, PLAYER_Y)
            direction = (target - shooter.pos).normalize() if target != shooter.pos else pygame.Vector2(0, 1)
            self.enemy_bullets.append(Bullet(shooter.pos + pygame.Vector2(0, 14), direction * (210 + self.wave * 16), "enemy", radius=4))
            self.enemy_shot_timer = max(0.34, 0.98 - self.wave * 0.055) + random.random() * 0.35

    def update_bullets(self, dt: float) -> None:
        self.player_bullets = [bullet for bullet in self.player_bullets if bullet.update(dt)]
        self.enemy_bullets = [bullet for bullet in self.enemy_bullets if bullet.update(dt)]

        remaining_player: list[Bullet] = []
        for bullet in self.player_bullets:
            hit_enemy = next((enemy for enemy in self.enemies if enemy.alive and bullet.rect.colliderect(enemy.rect)), None)
            if not hit_enemy:
                remaining_player.append(bullet)
                continue
            hit_enemy.alive = False
            self.score += hit_enemy.value * (2 if hit_enemy.diving else 1)
            self.high_score = max(self.high_score, self.score)
            self.spawn_particles(hit_enemy.pos, hit_enemy.color, 14, 190)
        self.player_bullets = remaining_player

        player_rect = self.player_rect()
        remaining_enemy: list[Bullet] = []
        for bullet in self.enemy_bullets:
            if bullet.rect.colliderect(player_rect):
                self.damage_player()
            else:
                remaining_enemy.append(bullet)
        self.enemy_bullets = remaining_enemy

        for enemy in self.enemies:
            if enemy.alive and enemy.rect.colliderect(player_rect):
                enemy.alive = False
                self.spawn_particles(enemy.pos, enemy.color, 10, 160)
                self.damage_player()

    def update(self, dt: float, controls: InputState) -> None:
        for star in self.stars:
            star.update(dt)
        self.particles = [particle for particle in self.particles if particle.update(dt)]
        self.flash_timer = max(0.0, self.flash_timer - dt)
        self.screen_shake = max(0.0, self.screen_shake - dt)
        self.player_cooldown = max(0.0, self.player_cooldown - dt)
        self.player_invulnerable = max(0.0, self.player_invulnerable - dt)

        if self.paused or self.game_over:
            return
        if self.wave_delay > 0:
            self.wave_delay -= dt
            return

        movement = float(controls.right) - float(controls.left)
        self.player_x = max(35, min(WIDTH - 35, self.player_x + movement * 430 * dt))
        if controls.shooting:
            self.fire_player_bullet()
        self.update_enemies(dt)
        self.update_bullets(dt)

        if not any(enemy.alive for enemy in self.enemies):
            self.wave += 1
            self.player_bullets.clear()
            self.enemy_bullets.clear()
            self.make_wave()

    def draw_background(self) -> None:
        self.screen.fill(INK)
        for star in self.stars:
            pygame.draw.circle(self.screen, star.tint, (int(star.x), int(star.y)), star.size)
        horizon = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        for y in range(360, HEIGHT, 37):
            pygame.draw.line(horizon, (*GRID, 52), (0, y), (WIDTH, y), 1)
        for x in range(-WIDTH, WIDTH * 2, 90):
            pygame.draw.line(horizon, (*GRID, 35), (WIDTH / 2, 340), (x, HEIGHT), 1)
        self.screen.blit(horizon, (0, 0))
        pygame.draw.line(self.screen, (55, 107, 128), (0, 340), (WIDTH, 340), 1)

    def draw_player(self) -> None:
        if self.player_invulnerable > 0 and int(self.player_invulnerable * 12) % 2 == 0:
            return
        x, y = int(self.player_x), PLAYER_Y
        glow = pygame.Surface((100, 88), pygame.SRCALPHA)
        pygame.draw.ellipse(glow, (*MINT, 22), (4, 10, 92, 66))
        self.screen.blit(glow, (x - 50, y - 44))
        pygame.draw.polygon(self.screen, TEAL, [(x, y - 28), (x - 22, y + 17), (x - 10, y + 12), (x, y + 20), (x + 10, y + 12), (x + 22, y + 17)])
        pygame.draw.polygon(self.screen, MINT, [(x, y - 23), (x - 8, y + 8), (x, y + 15), (x + 8, y + 8)])
        pygame.draw.polygon(self.screen, WHITE, [(x, y - 15), (x - 4, y + 1), (x + 4, y + 1)])
        pygame.draw.rect(self.screen, GOLD, (x - 18, y + 19, 9, 3), border_radius=1)
        pygame.draw.rect(self.screen, GOLD, (x + 9, y + 19, 9, 3), border_radius=1)

    def draw_hud(self) -> None:
        def label(text: str, x: int, y: int, color: tuple[int, int, int] = WHITE, align: str = "left") -> None:
            surface = self.font_small.render(text, True, color)
            rect = surface.get_rect()
            if align == "right":
                rect.topright = (x, y)
            else:
                rect.topleft = (x, y)
            self.screen.blit(surface, rect)

        label("SCORE", 28, 22, (130, 162, 170))
        label(f"{self.score:06d}", 28, 41, WHITE)
        label("HIGH", WIDTH // 2 - 32, 22, (130, 162, 170))
        label(f"{self.high_score:06d}", WIDTH // 2 - 32, 41, GOLD)
        label(f"WAVE {self.wave:02d}", WIDTH - 28, 25, (130, 162, 170), "right")

        lives_x = 29
        for index in range(self.lives):
            x = lives_x + index * 25
            pygame.draw.polygon(self.screen, MINT, [(x, 68), (x - 7, 81), (x, 87), (x + 7, 81)])

    def draw_center_message(self, title: str, subtitle: str, color: tuple[int, int, int]) -> None:
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((3, 8, 16, 178))
        self.screen.blit(overlay, (0, 0))
        title_surface = self.font_large.render(title, True, color)
        subtitle_surface = self.font_medium.render(subtitle, True, WHITE)
        title_rect = title_surface.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 20))
        subtitle_rect = subtitle_surface.get_rect(center=(WIDTH // 2, HEIGHT // 2 + 42))
        self.screen.blit(title_surface, title_rect)
        self.screen.blit(subtitle_surface, subtitle_rect)

    def draw(self) -> None:
        self.draw_background()
        shake_x = random.randint(-4, 4) if self.screen_shake > 0 else 0
        shake_y = random.randint(-3, 3) if self.screen_shake > 0 else 0
        if shake_x or shake_y:
            frame = self.screen.copy()
            self.screen.fill(INK)
            self.screen.blit(frame, (shake_x, shake_y))
        for enemy in self.enemies:
            if enemy.alive:
                enemy.draw(self.screen)
        for bullet in self.player_bullets:
            bullet.draw(self.screen)
        for bullet in self.enemy_bullets:
            bullet.draw(self.screen)
        for particle in self.particles:
            particle.draw(self.screen)
        self.draw_player()
        self.draw_hud()
        if self.wave_delay > 0 and not self.game_over:
            self.draw_center_message(f"WAVE {self.wave:02d}", "FORMATION INCOMING", MINT)
        if self.paused:
            self.draw_center_message("PAUSED", "PRESS P TO CONTINUE", GOLD)
        if self.game_over:
            self.draw_center_message("SYSTEM LOST", "PRESS ENTER TO LAUNCH AGAIN", CORAL)
        if self.flash_timer > 0:
            flash = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            flash.fill((*CORAL, int(255 * self.flash_timer * 4)))
            self.screen.blit(flash, (0, 0))
        pygame.display.flip()

    def run(self) -> None:
        running = True
        while running:
            dt = min(self.clock.tick(FPS) / 1000.0, 0.05)
            controls = InputState()
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_p and not self.game_over:
                        self.paused = not self.paused
                    elif event.key == pygame.K_RETURN and self.game_over:
                        self.reset_run()
                    elif event.key == pygame.K_ESCAPE:
                        running = False
            keys = pygame.key.get_pressed()
            controls.left = bool(keys[pygame.K_LEFT] or keys[pygame.K_a])
            controls.right = bool(keys[pygame.K_RIGHT] or keys[pygame.K_d])
            controls.shooting = bool(keys[pygame.K_SPACE])
            self.update(dt, controls)
            self.draw()
        pygame.quit()


def smoke_test() -> None:
    """Render a short deterministic simulation without requiring a desktop window."""
    random.seed(8)
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    game = Game(screen)
    for frame in range(180):
        controls = InputState(
            left=55 < frame < 90,
            right=frame >= 90,
            shooting=frame > 65,
        )
        game.update(1 / FPS, controls)
        game.draw()
    pygame.quit()
    print(f"Smoke test complete: wave={game.wave} score={game.score} enemies={sum(enemy.alive for enemy in game.enemies)}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Stellar Strike.")
    parser.add_argument("--smoke-test", action="store_true", help="Run a short headless render test.")
    args = parser.parse_args()
    if args.smoke_test:
        smoke_test()
        return
    pygame.init()
    pygame.display.set_caption("Stellar Strike")
    Game(pygame.display.set_mode((WIDTH, HEIGHT))).run()


if __name__ == "__main__":
    main()
