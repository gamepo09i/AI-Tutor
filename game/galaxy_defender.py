"""Galaxy Defender - a small Galaga-inspired arcade shooter."""

import math
import random
from array import array

import pygame


WIDTH, HEIGHT = 800, 900
FPS = 60
BG = (5, 7, 24)
CYAN = (65, 235, 255)
WHITE = (240, 245, 255)


def tone(frequency, duration=0.08, volume=0.2, sweep=0):
    """Build a tiny sound effect in memory; return None if audio is unavailable."""
    if not pygame.mixer.get_init():
        return None
    rate = 22050
    count = int(rate * duration)
    samples = array("h")
    for i in range(count):
        t = i / rate
        freq = frequency + sweep * t / duration
        envelope = max(0, 1 - i / count)
        samples.append(int(32767 * volume * envelope * math.sin(2 * math.pi * freq * t)))
    return pygame.mixer.Sound(buffer=samples)


class Starfield:
    def __init__(self):
        self.stars = [[random.randrange(WIDTH), random.randrange(HEIGHT), random.choice((1, 1, 2, 3))]
                      for _ in range(120)]

    def update(self, speed=1):
        for star in self.stars:
            star[1] += star[2] * speed
            if star[1] >= HEIGHT:
                star[0], star[1] = random.randrange(WIDTH), 0

    def draw(self, screen):
        for x, y, size in self.stars:
            shade = 100 + size * 45
            pygame.draw.circle(screen, (shade, shade, min(255, shade + 35)), (x, y), size // 2 + 1)


class Bullet:
    def __init__(self, x, y, dy, friendly=True):
        self.x, self.y, self.dy, self.friendly = x, y, dy, friendly
        self.rect = pygame.Rect(x - 3, y - 10, 6, 20)

    def update(self):
        self.y += self.dy
        self.rect.center = (round(self.x), round(self.y))

    def draw(self, screen):
        color = CYAN if self.friendly else (255, 90, 115)
        pygame.draw.rect(screen, color, self.rect, border_radius=3)
        pygame.draw.rect(screen, WHITE, self.rect.inflate(-3, -5), border_radius=2)


class Particle:
    def __init__(self, x, y, color):
        angle = random.random() * math.tau
        speed = random.uniform(1.5, 6)
        self.x, self.y = x, y
        self.vx, self.vy = math.cos(angle) * speed, math.sin(angle) * speed
        self.life, self.color = random.randint(18, 42), color

    def update(self):
        self.x += self.vx
        self.y += self.vy
        self.vx *= .97
        self.vy *= .97
        self.life -= 1

    def draw(self, screen):
        radius = max(1, self.life // 10)
        pygame.draw.circle(screen, self.color, (round(self.x), round(self.y)), radius)


class Player:
    def __init__(self):
        self.x, self.y = WIDTH / 2, HEIGHT - 80
        self.rect = pygame.Rect(0, 0, 44, 44)
        self.cooldown = 0
        self.invulnerable = 90

    def update(self, keys):
        direction = keys[pygame.K_RIGHT] - keys[pygame.K_LEFT]
        direction += keys[pygame.K_d] - keys[pygame.K_a]
        self.x = max(30, min(WIDTH - 30, self.x + direction * 7))
        self.rect.center = (self.x, self.y)
        self.cooldown = max(0, self.cooldown - 1)
        self.invulnerable = max(0, self.invulnerable - 1)

    def draw(self, screen):
        if self.invulnerable and (self.invulnerable // 5) % 2:
            return
        x, y = int(self.x), int(self.y)
        pygame.draw.polygon(screen, CYAN, [(x, y - 25), (x - 22, y + 20), (x, y + 11), (x + 22, y + 20)])
        pygame.draw.polygon(screen, WHITE, [(x, y - 15), (x - 7, y + 14), (x + 7, y + 14)])
        pygame.draw.polygon(screen, (255, 145, 45), [(x - 9, y + 17), (x, y + 30), (x + 9, y + 17)])


class Alien:
    COLORS = [(255, 80, 150), (255, 185, 55), (90, 230, 150)]

    def __init__(self, row, col, wave):
        self.row, self.col = row, col
        self.base_x = 145 + col * 73
        self.base_y = 155 + row * 58
        self.x, self.y = self.base_x, -100 - row * 60 - col * 8
        self.phase = random.random() * math.tau
        self.state, self.t = "entering", 0
        self.rect = pygame.Rect(0, 0, 38, 30)
        self.color = self.COLORS[min(row // 2, 2)]
        self.points = (3 - min(row // 2, 2)) * 50
        self.wave = wave

    def update(self, frame, formation_offset, player_x):
        self.t += 1
        if self.state == "entering":
            self.x += (self.base_x - self.x) * .045
            self.y += (self.base_y - self.y) * .045
            if abs(self.y - self.base_y) < 2:
                self.state = "formation"
        elif self.state == "formation":
            self.x = self.base_x + formation_offset
            self.y = self.base_y + math.sin(frame * .045 + self.phase) * 7
        else:
            speed = 2.8 + self.wave * .13
            self.y += speed
            self.x += math.sin(self.t * .055) * 3.2 + (player_x - self.x) * .003
            if self.y > HEIGHT + 40:
                self.state, self.t = "entering", 0
                self.x, self.y = self.base_x, -50
        self.rect.center = (round(self.x), round(self.y))

    def draw(self, screen, frame):
        x, y = round(self.x), round(self.y)
        flap = 5 if (frame // 15) % 2 else 0
        pygame.draw.polygon(screen, self.color,
            [(x, y - 15), (x - 18, y - 3), (x - 14 - flap, y + 13), (x, y + 7),
             (x + 14 + flap, y + 13), (x + 18, y - 3)])
        pygame.draw.circle(screen, WHITE, (x - 7, y - 3), 3)
        pygame.draw.circle(screen, WHITE, (x + 7, y - 3), 3)


class Game:
    def __init__(self):
        pygame.mixer.pre_init(22050, -16, 1, 256)
        pygame.init()
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption("Galaxy Defender")
        self.clock = pygame.time.Clock()
        self.font = pygame.font.Font(None, 38)
        self.big_font = pygame.font.Font(None, 82)
        self.stars = Starfield()
        self.sounds = {
            "shoot": tone(760, .07, .13, -220), "boom": tone(150, .18, .24, -80),
            "hit": tone(280, .22, .25, -180), "wave": tone(440, .35, .16, 500)
        }
        self.high_score = 0
        self.reset()

    def reset(self):
        self.player = Player()
        self.bullets, self.particles = [], []
        self.score, self.lives, self.wave, self.frame = 0, 3, 0, 0
        self.game_over, self.paused = False, False
        self.new_wave()

    def new_wave(self):
        self.wave += 1
        rows = min(5, 3 + self.wave // 2)
        self.aliens = [Alien(row, col, self.wave) for row in range(rows) for col in range(8)]
        self.wave_delay = 100
        if self.wave > 1:
            self.play("wave")

    def play(self, name):
        if self.sounds[name]:
            self.sounds[name].play()

    def explode(self, x, y, color, count=18):
        self.particles.extend(Particle(x, y, color) for _ in range(count))

    def shoot(self):
        if self.player.cooldown == 0 and not self.game_over:
            self.bullets.append(Bullet(self.player.x, self.player.y - 28, -11))
            self.player.cooldown = 12
            self.play("shoot")

    def lose_life(self):
        if self.player.invulnerable:
            return
        self.explode(self.player.x, self.player.y, CYAN, 35)
        self.play("hit")
        self.lives -= 1
        if self.lives <= 0:
            self.game_over = True
            self.high_score = max(self.high_score, self.score)
        else:
            self.player.x = WIDTH / 2
            self.player.invulnerable = 120
            self.bullets = [b for b in self.bullets if b.friendly]

    def handle_collisions(self):
        for bullet in self.bullets[:]:
            if bullet.friendly:
                target = next((a for a in self.aliens if bullet.rect.colliderect(a.rect)), None)
                if target:
                    self.bullets.remove(bullet)
                    self.aliens.remove(target)
                    self.score += target.points * (2 if target.state == "diving" else 1)
                    self.explode(target.x, target.y, target.color)
                    self.play("boom")
            elif bullet.rect.colliderect(self.player.rect):
                self.bullets.remove(bullet)
                self.lose_life()
        if not self.player.invulnerable and any(a.rect.colliderect(self.player.rect) for a in self.aliens):
            self.lose_life()

    def update(self):
        self.frame += 1
        self.stars.update(2 if self.game_over else 1)
        self.player.update(pygame.key.get_pressed())
        if pygame.key.get_pressed()[pygame.K_SPACE]:
            self.shoot()
        offset = math.sin(self.frame * .018) * 52
        for alien in self.aliens:
            alien.update(self.frame, offset, self.player.x)
        formation = [a for a in self.aliens if a.state == "formation"]
        if formation and self.wave_delay <= 0 and random.random() < .004 + self.wave * .0004:
            diver = random.choice(formation)
            diver.state, diver.t = "diving", 0
        if formation and random.random() < .004 + self.wave * .00035:
            shooter = random.choice(formation)
            self.bullets.append(Bullet(shooter.x, shooter.y + 15, 5 + self.wave * .2, False))
        self.wave_delay -= 1
        for bullet in self.bullets:
            bullet.update()
        self.bullets = [b for b in self.bullets if -30 < b.y < HEIGHT + 30]
        for particle in self.particles:
            particle.update()
        self.particles = [p for p in self.particles if p.life > 0]
        self.handle_collisions()
        if not self.aliens:
            self.new_wave()

    def centered(self, text, font, y, color=WHITE):
        image = font.render(text, True, color)
        self.screen.blit(image, image.get_rect(center=(WIDTH // 2, y)))

    def draw(self):
        self.screen.fill(BG)
        self.stars.draw(self.screen)
        for alien in self.aliens:
            alien.draw(self.screen, self.frame)
        for bullet in self.bullets:
            bullet.draw(self.screen)
        for particle in self.particles:
            particle.draw(self.screen)
        if not self.game_over:
            self.player.draw(self.screen)
        pygame.draw.line(self.screen, (25, 65, 105), (24, 60), (WIDTH - 24, 60), 2)
        self.screen.blit(self.font.render(f"SCORE  {self.score:06}", True, WHITE), (25, 20))
        wave_text = self.font.render(f"WAVE  {self.wave}", True, CYAN)
        self.screen.blit(wave_text, wave_text.get_rect(midtop=(WIDTH // 2, 20)))
        lives_text = self.font.render(f"LIVES  {'◆' * self.lives}", True, (255, 110, 140))
        self.screen.blit(lives_text, lives_text.get_rect(topright=(WIDTH - 25, 20)))
        if self.paused:
            self.centered("PAUSED", self.big_font, HEIGHT // 2, CYAN)
            self.centered("Press P to continue", self.font, HEIGHT // 2 + 65)
        if self.game_over:
            shade = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            shade.fill((0, 0, 12, 185))
            self.screen.blit(shade, (0, 0))
            self.centered("GAME OVER", self.big_font, HEIGHT // 2 - 75, (255, 85, 130))
            self.centered(f"Score  {self.score:,}    Best  {self.high_score:,}", self.font, HEIGHT // 2 + 5)
            self.centered("Press ENTER to play again", self.font, HEIGHT // 2 + 60, CYAN)
        pygame.display.flip()

    def run(self):
        running = True
        while running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        running = False
                    elif event.key == pygame.K_p and not self.game_over:
                        self.paused = not self.paused
                    elif event.key == pygame.K_RETURN and self.game_over:
                        self.reset()
            if not self.paused and not self.game_over:
                self.update()
            else:
                self.stars.update()
            self.draw()
            self.clock.tick(FPS)
        pygame.quit()


if __name__ == "__main__":
    Game().run()
