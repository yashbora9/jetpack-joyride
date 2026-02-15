import pygame
import random
import sys

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
WIDTH, HEIGHT = 800, 400
FPS = 60
GROUND_HEIGHT = 40

GRAVITY = 0.5
THRUST = -0.8
MAX_FALL_SPEED = 8
MAX_RISE_SPEED = -7

PLAYER_WIDTH, PLAYER_HEIGHT = 30, 40
PLAYER_X = 80

INITIAL_SCROLL_SPEED = 4
MAX_SCROLL_SPEED = 10
SPEED_INCREMENT = 0.001

OBSTACLE_MIN_GAP = 60
OBSTACLE_THICKNESS = 16

COIN_SIZE = 14

# Colors
BLACK = (10, 10, 20)
WHITE = (255, 255, 255)
GRAY = (60, 60, 70)
DARK_GRAY = (35, 35, 45)
PLAYER_COLOR = (70, 180, 255)
JETPACK_COLOR = (255, 140, 40)
FLAME_COLOR = (255, 80, 30)
FLAME_INNER = (255, 220, 80)
ZAPPER_COLOR = (255, 50, 50)
ZAPPER_GLOW = (255, 100, 100)
ZAPPER_NODE = (200, 200, 50)
COIN_COLOR = (255, 215, 0)
COIN_OUTLINE = (200, 160, 0)
GROUND_COLOR = (45, 45, 55)
GROUND_LINE = (65, 65, 75)
HUD_COLOR = (220, 220, 220)
GAMEOVER_BG = (0, 0, 0, 160)


# ---------------------------------------------------------------------------
# Player
# ---------------------------------------------------------------------------
class Player:
    def __init__(self):
        self.x = PLAYER_X
        self.y = HEIGHT - GROUND_HEIGHT - PLAYER_HEIGHT - 10
        self.vel = 0
        self.thrusting = False
        self.flame_timer = 0

    def update(self, thrusting: bool):
        self.thrusting = thrusting
        if thrusting:
            self.vel += THRUST
            self.flame_timer += 1
        else:
            self.vel += GRAVITY
            self.flame_timer = 0

        self.vel = max(MAX_RISE_SPEED, min(self.vel, MAX_FALL_SPEED))
        self.y += self.vel

        floor = HEIGHT - GROUND_HEIGHT - PLAYER_HEIGHT
        if self.y > floor:
            self.y = floor
            self.vel = 0
        if self.y < 0:
            self.y = 0
            self.vel = 0

    @property
    def rect(self):
        return pygame.Rect(self.x, self.y, PLAYER_WIDTH, PLAYER_HEIGHT)

    def draw(self, surface: pygame.Surface):
        # Jetpack (behind player)
        jp_rect = pygame.Rect(self.x - 6, self.y + 8, 8, PLAYER_HEIGHT - 16)
        pygame.draw.rect(surface, JETPACK_COLOR, jp_rect, border_radius=2)

        # Flame when thrusting
        if self.thrusting:
            flame_len = random.randint(10, 20)
            flame_w = random.randint(4, 8)
            fx = self.x - 6 + 4
            fy = self.y + PLAYER_HEIGHT - 8
            pygame.draw.polygon(surface, FLAME_COLOR, [
                (fx - flame_w // 2, fy),
                (fx + flame_w // 2, fy),
                (fx + random.randint(-2, 2), fy + flame_len),
            ])
            inner_len = flame_len // 2
            pygame.draw.polygon(surface, FLAME_INNER, [
                (fx - 2, fy),
                (fx + 2, fy),
                (fx + random.randint(-1, 1), fy + inner_len),
            ])

        # Body
        pygame.draw.rect(surface, PLAYER_COLOR, self.rect, border_radius=4)

        # Visor
        visor = pygame.Rect(self.x + PLAYER_WIDTH - 12, self.y + 6, 10, 8)
        pygame.draw.rect(surface, WHITE, visor, border_radius=2)
        pygame.draw.rect(surface, (150, 210, 255), visor.inflate(-2, -2), border_radius=1)


# ---------------------------------------------------------------------------
# Obstacle (Zapper)
# ---------------------------------------------------------------------------
class Obstacle:
    def __init__(self, scroll_speed: float):
        self.vertical = random.random() < 0.5
        playable_h = HEIGHT - GROUND_HEIGHT

        if self.vertical:
            self.w = OBSTACLE_THICKNESS
            self.h = random.randint(80, playable_h - OBSTACLE_MIN_GAP)
            self.x = WIDTH + 10
            top_attach = random.random() < 0.5
            self.y = 0 if top_attach else playable_h - self.h
        else:
            self.w = random.randint(80, 160)
            self.h = OBSTACLE_THICKNESS
            self.x = WIDTH + 10
            self.y = random.randint(20, playable_h - 40)

        self.speed = scroll_speed

    @property
    def rect(self):
        return pygame.Rect(self.x, self.y, self.w, self.h)

    def update(self):
        self.x -= self.speed

    def off_screen(self):
        return self.x + self.w < -10

    def draw(self, surface: pygame.Surface):
        r = self.rect
        # Glow
        glow = r.inflate(4, 4)
        pygame.draw.rect(surface, ZAPPER_GLOW, glow, border_radius=3)
        # Beam
        pygame.draw.rect(surface, ZAPPER_COLOR, r, border_radius=2)
        # End nodes
        node_size = OBSTACLE_THICKNESS + 4
        if self.vertical:
            if self.y == 0:
                pygame.draw.circle(surface, ZAPPER_NODE, (r.centerx, r.bottom), node_size // 2)
            else:
                pygame.draw.circle(surface, ZAPPER_NODE, (r.centerx, r.top), node_size // 2)
        else:
            pygame.draw.circle(surface, ZAPPER_NODE, (r.left, r.centery), node_size // 2)
            pygame.draw.circle(surface, ZAPPER_NODE, (r.right, r.centery), node_size // 2)


# ---------------------------------------------------------------------------
# Coin
# ---------------------------------------------------------------------------
class Coin:
    def __init__(self, scroll_speed: float):
        playable_h = HEIGHT - GROUND_HEIGHT
        self.x = WIDTH + random.randint(0, 100)
        self.y = random.randint(20, playable_h - 30)
        self.speed = scroll_speed
        self.collected = False

    @property
    def rect(self):
        return pygame.Rect(self.x - COIN_SIZE // 2, self.y - COIN_SIZE // 2,
                           COIN_SIZE, COIN_SIZE)

    def update(self):
        self.x -= self.speed

    def off_screen(self):
        return self.x < -20

    def draw(self, surface: pygame.Surface):
        if self.collected:
            return
        pygame.draw.circle(surface, COIN_OUTLINE, (int(self.x), int(self.y)), COIN_SIZE // 2 + 1)
        pygame.draw.circle(surface, COIN_COLOR, (int(self.x), int(self.y)), COIN_SIZE // 2)


# ---------------------------------------------------------------------------
# Game
# ---------------------------------------------------------------------------
class Game:
    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption("Jetpack Joyride")
        self.clock = pygame.time.Clock()
        self.font = pygame.font.SysFont("arial", 20, bold=True)
        self.big_font = pygame.font.SysFont("arial", 40, bold=True)
        self.reset()

    def reset(self):
        self.player = Player()
        self.obstacles: list[Obstacle] = []
        self.coins: list[Coin] = []
        self.scroll_speed = INITIAL_SCROLL_SPEED
        self.distance = 0
        self.coin_score = 0
        self.obstacle_timer = 0
        self.coin_timer = 0
        self.game_over = False
        self.ground_offset = 0

    # ----- spawning -----
    def maybe_spawn_obstacle(self):
        self.obstacle_timer += 1
        interval = max(40, int(90 - self.scroll_speed * 4))
        if self.obstacle_timer >= interval:
            self.obstacle_timer = 0
            self.obstacles.append(Obstacle(self.scroll_speed))

    def maybe_spawn_coins(self):
        self.coin_timer += 1
        if self.coin_timer >= random.randint(30, 70):
            self.coin_timer = 0
            count = random.randint(1, 4)
            base_x = WIDTH + 10
            base_y = random.randint(40, HEIGHT - GROUND_HEIGHT - 40)
            for i in range(count):
                c = Coin(self.scroll_speed)
                c.x = base_x + i * 22
                c.y = base_y
                self.coins.append(c)

    # ----- drawing helpers -----
    def draw_background(self):
        self.screen.fill(BLACK)

        # Scrolling ground
        self.ground_offset = (self.ground_offset + self.scroll_speed) % 40
        ground_rect = pygame.Rect(0, HEIGHT - GROUND_HEIGHT, WIDTH, GROUND_HEIGHT)
        pygame.draw.rect(self.screen, GROUND_COLOR, ground_rect)
        for x_pos in range(-40, WIDTH + 40, 40):
            lx = x_pos - self.ground_offset
            pygame.draw.line(self.screen, GROUND_LINE,
                             (lx, HEIGHT - GROUND_HEIGHT),
                             (lx + 20, HEIGHT), 1)

        # Ceiling line
        pygame.draw.line(self.screen, GRAY, (0, 0), (WIDTH, 0), 2)

    def draw_hud(self):
        dist_text = self.font.render(f"{int(self.distance)}m", True, HUD_COLOR)
        coin_text = self.font.render(f"Coins: {self.coin_score}", True, COIN_COLOR)
        self.screen.blit(dist_text, (WIDTH - dist_text.get_width() - 15, 10))
        self.screen.blit(coin_text, (WIDTH - coin_text.get_width() - 15, 35))

    def draw_game_over(self):
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill(GAMEOVER_BG)
        self.screen.blit(overlay, (0, 0))

        title = self.big_font.render("GAME OVER", True, ZAPPER_COLOR)
        score = self.font.render(
            f"Distance: {int(self.distance)}m   Coins: {self.coin_score}", True, HUD_COLOR)
        restart = self.font.render("Press SPACE to restart", True, GRAY)

        self.screen.blit(title, (WIDTH // 2 - title.get_width() // 2, HEIGHT // 2 - 60))
        self.screen.blit(score, (WIDTH // 2 - score.get_width() // 2, HEIGHT // 2))
        self.screen.blit(restart, (WIDTH // 2 - restart.get_width() // 2, HEIGHT // 2 + 40))

    # ----- main loop -----
    def run(self):
        running = True
        while running:
            dt = self.clock.tick(FPS)

            # --- events ---
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        running = False
                    if self.game_over and event.key == pygame.K_SPACE:
                        self.reset()

            if not self.game_over:
                # --- input ---
                keys = pygame.key.get_pressed()
                mouse = pygame.mouse.get_pressed()
                thrusting = keys[pygame.K_SPACE] or mouse[0]

                # --- update ---
                self.player.update(thrusting)
                self.scroll_speed = min(MAX_SCROLL_SPEED,
                                        self.scroll_speed + SPEED_INCREMENT)
                self.distance += self.scroll_speed / 10

                self.maybe_spawn_obstacle()
                self.maybe_spawn_coins()

                for obs in self.obstacles:
                    obs.speed = self.scroll_speed
                    obs.update()
                for coin in self.coins:
                    coin.speed = self.scroll_speed
                    coin.update()

                self.obstacles = [o for o in self.obstacles if not o.off_screen()]
                self.coins = [c for c in self.coins
                              if not c.off_screen() and not c.collected]

                # --- collisions ---
                prect = self.player.rect
                for obs in self.obstacles:
                    if prect.colliderect(obs.rect):
                        self.game_over = True
                for coin in self.coins:
                    if not coin.collected and prect.colliderect(coin.rect):
                        coin.collected = True
                        self.coin_score += 1

            # --- draw ---
            self.draw_background()
            for obs in self.obstacles:
                obs.draw(self.screen)
            for coin in self.coins:
                coin.draw(self.screen)
            self.player.draw(self.screen)
            self.draw_hud()

            if self.game_over:
                self.draw_game_over()

            pygame.display.flip()

        pygame.quit()
        sys.exit()


if __name__ == "__main__":
    Game().run()
