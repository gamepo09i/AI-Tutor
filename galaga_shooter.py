"""A tiny Galaga-inspired arcade shooter.

Controls: Left/Right or A/D to move, Space to fire, R to restart, Esc to quit.
"""
import math
import random
import sys
import pygame

WIDTH, HEIGHT = 900, 700
FPS = 60
BG = (7, 12, 35)
WHITE = (232, 244, 255)
CYAN = (69, 220, 255)
PINK = (255, 88, 168)
YELLOW = (255, 219, 81)
PURPLE = (141, 108, 255)


def draw_text(surface, text, size, color, x, y, center=False):
    font = pygame.font.SysFont("Menlo", size, bold=size >= 18)
    image = font.render(text, True, color)
    rect = image.get_rect()
    rect.center = (x, y) if center else (x + rect.width // 2, y + rect.height // 2)
    if not center:
        rect.topleft = (x, y)
    surface.blit(image, rect)


class Player:
    def __init__(self):
        self.rect = pygame.Rect(WIDTH // 2 - 26, HEIGHT - 74, 52, 34)
        self.speed = 7
        self.cooldown = 0

    def update(self, keys):
        direction = int(keys[pygame.K_RIGHT] or keys[pygame.K_d]) - int(keys[pygame.K_LEFT] or keys[pygame.K_a])
        self.rect.x += direction * self.speed
        self.rect.x = max(18, min(WIDTH - self.rect.width - 18, self.rect.x))
        self.cooldown = max(0, self.cooldown - 1)

    def shoot(self):
        if self.cooldown == 0:
            self.cooldown = 12
            return Bullet(self.rect.centerx, self.rect.top - 8, -11, CYAN, True)
        return None

    def draw(self, surface):
        x, y = self.rect.centerx, self.rect.bottom
        pygame.draw.polygon(surface, CYAN, [(x, y - 35), (x - 27, y), (x - 11, y - 3), (x, y + 8), (x + 11, y - 3), (x + 27, y)])
        pygame.draw.polygon(surface, WHITE, [(x, y - 25), (x - 7, y - 4), (x + 7, y - 4)])
        pygame.draw.line(surface, PURPLE, (x - 21, y - 3), (x + 21, y - 3), 3)


class Bullet:
    def __init__(self, x, y, speed, color, friendly):
        self.rect = pygame.Rect(x - 3, y - 8, 6, 16)
        self.speed, self.color, self.friendly = speed, color, friendly

    def update(self):
        self.rect.y += self.speed

    def draw(self, surface):
        pygame.draw.rect(surface, self.color, self.rect, border_radius=3)
        pygame.draw.circle(surface, WHITE, self.rect.center, 2)


class Alien:
    def __init__(self, x, y, kind):
        self.x, self.y, self.kind = float(x), float(y), kind
        self.rect = pygame.Rect(x - 21, y - 16, 42, 30)
        self.phase = random.random() * 6
        self.points = (30, 20, 10)[kind]

    def update(self, dx, dy):
        self.x += dx
        self.y += dy
        self.rect.center = (round(self.x), round(self.y))

    def draw(self, surface):
        color = (PINK, PURPLE, YELLOW)[self.kind]
        x, y = self.rect.center
        pygame.draw.ellipse(surface, color, (x - 18, y - 12, 36, 23))
        pygame.draw.rect(surface, color, (x - 24, y - 3, 48, 8), border_radius=4)
        pygame.draw.line(surface, color, (x - 17, y + 6), (x - 24, y + 15), 3)
        pygame.draw.line(surface, color, (x + 17, y + 6), (x + 24, y + 15), 3)
        pygame.draw.circle(surface, BG, (x - 8, y - 2), 3)
        pygame.draw.circle(surface, BG, (x + 8, y - 2), 3)


def create_wave(number):
    aliens = []
    rows = min(3 + number // 2, 5)
    cols = 7
    for row in range(rows):
        for col in range(cols):
            aliens.append(Alien(175 + col * 92, 110 + row * 54, min(row, 2)))
    return aliens


def new_game():
    return Player(), create_wave(1), [], [], 0, 1, 3, 0.0, 1


def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("NEON WING — Galaga-style shooter")
    clock = pygame.time.Clock()
    player, aliens, bullets, enemy_bullets, score, wave, lives, enemy_x, direction = new_game()
    stars = [(random.randrange(WIDTH), random.randrange(HEIGHT), random.choice((1, 1, 2))) for _ in range(90)]
    running, game_over = True, False

    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT or (event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE):
                running = False
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_r:
                    player, aliens, bullets, enemy_bullets, score, wave, lives, enemy_x, direction = new_game()
                    game_over = False
                if event.key == pygame.K_SPACE and not game_over:
                    shot = player.shoot()
                    if shot: bullets.append(shot)

        keys = pygame.key.get_pressed()
        if not game_over:
            player.update(keys)
            enemy_x += direction * (0.75 + wave * 0.08)
            if enemy_x > 26 or enemy_x < -26:
                direction *= -1
                for alien in aliens: alien.update(0, 13)
            for alien in aliens:
                alien.update(direction * (0.75 + wave * 0.08), 0)
                alien.phase += 0.05
                if random.random() < 0.0018 + wave * 0.0003:
                    enemy_bullets.append(Bullet(alien.rect.centerx, alien.rect.bottom, 5, PINK, False))
            for bullet in bullets + enemy_bullets: bullet.update()
            bullets = [b for b in bullets if b.rect.bottom > 0]
            enemy_bullets = [b for b in enemy_bullets if b.rect.top < HEIGHT]
            for bullet in bullets[:]:
                for alien in aliens[:]:
                    if bullet.rect.colliderect(alien.rect):
                        bullets.remove(bullet); aliens.remove(alien); score += alien.points; break
            for bullet in enemy_bullets[:]:
                if bullet.rect.colliderect(player.rect):
                    enemy_bullets.remove(bullet); lives -= 1
                    if lives <= 0: game_over = True
            if any(a.rect.bottom >= player.rect.top for a in aliens): game_over = True
            if not aliens:
                wave += 1
                aliens = create_wave(wave)
                enemy_x, direction = 0.0, 1

        screen.fill(BG)
        for sx, sy, size in stars:
            twinkle = 100 + int(65 * math.sin(pygame.time.get_ticks() / 500 + sx))
            pygame.draw.circle(screen, (twinkle, twinkle, 180), (sx, sy), size)
        draw_text(screen, f"SCORE  {score:05d}", 20, WHITE, 24, 20)
        draw_text(screen, f"WAVE  {wave}", 20, CYAN, WIDTH // 2 - 45, 20)
        draw_text(screen, f"LIVES  {'◆' * lives}", 20, PINK, WIDTH - 150, 20)
        for bullet in bullets + enemy_bullets: bullet.draw(screen)
        for alien in aliens: alien.draw(screen)
        player.draw(screen)
        pygame.draw.line(screen, (25, 47, 81), (0, HEIGHT - 28), (WIDTH, HEIGHT - 28), 1)
        draw_text(screen, "A / D or ← / →  MOVE     SPACE  FIRE", 13, (125, 151, 180), WIDTH // 2, HEIGHT - 18, center=True)
        if game_over:
            pygame.draw.rect(screen, (7, 12, 35, 220), (0, 0, WIDTH, HEIGHT))
            draw_text(screen, "GAME OVER", 54, PINK, WIDTH // 2, HEIGHT // 2 - 35, center=True)
            draw_text(screen, f"FINAL SCORE  {score:05d}", 20, WHITE, WIDTH // 2, HEIGHT // 2 + 22, center=True)
            draw_text(screen, "PRESS R TO RESTART  ·  ESC TO QUIT", 15, CYAN, WIDTH // 2, HEIGHT // 2 + 72, center=True)
        pygame.display.flip()
        clock.tick(FPS)
    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()
