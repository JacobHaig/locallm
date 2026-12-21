from ursina import *
import random

GRID = 20          # 20x20 board
CELL = 1           # world size of one cell

app = Ursina()
window.title = '3D Snake'
window.color = color.rgb(20, 20, 30)

camera.position = (0, 22, -20)
camera.rotation = (50, 0, 0)
DirectionalLight()
AmbientLight(intensity=0.4)


def grid_to_world(gx, gy):
    return Vec3(gx - GRID / 2 + 0.5, 0.5, gy - GRID / 2 + 0.5)


# ---------- board ----------
floor = Entity(
    model='plane',
    scale=(GRID, 1, GRID),
    texture='white_cube',
    texture_scale=(GRID, GRID),
    color=color.rgb(35, 70, 35),
    collider='box'
)

wall_mat = color.rgb(90, 90, 110)
wall_h = 0.8
walls = [
    Entity(model='cube', scale=(GRID + 1, wall_h, 0.5), origin_y=-0.5,
           position=(0, 0, GRID / 2 + 0.25), color=wall_mat),
    Entity(model='cube', scale=(GRID + 1, wall_h, 0.5), origin_y=-0.5,
           position=(0, 0, -GRID / 2 - 0.25), color=wall_mat),
    Entity(model='cube', scale=(0.5, wall_h, GRID + 1), origin_y=-0.5,
           position=(GRID / 2 + 0.25, 0, 0), color=wall_mat),
    Entity(model='cube', scale=(0.5, wall_h, GRID + 1), origin_y=-0.5,
           position=(-GRID / 2 - 0.25, 0, 0), color=wall_mat),
]

# grid lines for readability
for i in range(GRID + 1):
    p = i - GRID / 2
    Entity(model='cube', scale=(0.03, 0.01, GRID),
           position=(p, 0.01, 0), color=color.rgb(50, 90, 50))
    Entity(model='cube', scale=(GRID, 0.01, 0.03),
           position=(0, 0.01, p), color=color.rgb(50, 90, 50))

# ---------- UI ----------
score_text = Text(text='Score: 0', position=(-0.85, 0.45), origin=(-0.5, 0.5),
                  scale=1.6, color=color.gold)
speed_text = Text(text='', position=(0.85, 0.45), origin=(0.5, 0.5),
                  scale=1.2, color=color.white)
gameover_text = Text(text='GAME OVER — press R to restart',
                     position=(0, 0), scale=2.5, color=color.red, enabled=False)

# ---------- game state ----------
class Game:
    def __init__(self):
        self.reset()

    def reset(self):
        for e in self.segment_entities:
            destroy(e)
        self.segment_entities = []
        if self.food is not None:
            destroy(self.food)

        mid = GRID // 2
        self.snake = [(mid, mid - i) for i in range(3)]  # head first
        self.direction = (0, 1)
        self.next_direction = (0, 1)
        self.score = 0
        self.game_over = False
        self.step_interval = 0.25
        self.timer = 0.0

        self.head_entity = Entity(
            model='cube', scale=CELL * 0.9, color=color.rgb(60, 220, 60),
            position=grid_to_world(*self.snake[0]))
        for pos in self.snake[1:]:
            self.segment_entities.append(
                Entity(model='cube', scale=CELL * 0.85,
                       color=color.rgb(40, 170, 40),
                       position=grid_to_world(*pos)))

        score_text.text = 'Score: 0'
        gameover_text.enabled = False
        self.spawn_food()

    def occupied(self, pos):
        return pos in self.snake

    def spawn_food(self):
        free = [(x, y) for x in range(GRID) for y in range(GRID)
                if (x, y) not in self.snake]
        if not free:
            self.end_game()
            return
        self.food_pos = random.choice(free)
        self.food = Entity(
            model='cube', scale=CELL * 0.8, color=color.rgb(230, 60, 60),
            position=grid_to_world(*self.food_pos))
        self.food.rotation_y = 45

    def end_game(self):
        self.game_over = True
        gameover_text.enabled = True

    def step(self):
        # apply queued direction (no instant reversal)
        d = self.next_direction
        if (d[0] != -self.direction[0] or d[1] != -self.direction[1]):
            self.direction = d

        hx, hy = self.snake[0]
        nx, ny = hx + self.direction[0], hy + self.direction[1]

        # wall collision
        if not (0 <= nx < GRID and 0 <= ny < GRID):
            self.end_game()
            return

        # self collision (tail cell will be vacated unless we grow)
        growing = (nx, ny) == self.food_pos
        body_to_check = self.snake if growing else self.snake[:-1]
        if (nx, ny) in body_to_check:
            self.end_game()
            return

        # move
        old_tail = self.snake[-1]
        self.snake.insert(0, (nx, ny))
        self.head_entity.position = grid_to_world(nx, ny)

        if growing:
            self.score += 1
            score_text.text = f'Score: {self.score}'
            self.step_interval = max(0.07, 0.25 - self.score * 0.006)
            speed_text.text = f'Speed: {self.step_interval:.2f}s'
            destroy(self.food)
            self.food = None
            self.segment_entities.append(
                Entity(model='cube', scale=CELL * 0.85,
                       color=color.rgb(40, 170, 40),
                       position=grid_to_world(*old_tail)))
            self.spawn_food()
        else:
            self.segment_entities[-1].position = grid_to_world(old_tail)
            self.snake.pop()


game = Game()


def input(key):
    if game.game_over:
        if key == 'r':
            game.reset()
        return
    if key in ('up arrow', 'w'):
        game.next_direction = (0, 1)
    elif key in ('down arrow', 's'):
        game.next_direction = (0, -1)
    elif key in ('left arrow', 'a'):
        game.next_direction = (-1, 0)
    elif key in ('right arrow', 'd'):
        game.next_direction = (1, 0)


def update():
    if game.game_over:
        return
    game.timer += time.dt
    if game.timer >= game.step_interval:
        game.timer -= game.step_interval
        game.step()
    # gentle food spin
    if game.food is not None:
        game.food.rotation_y += 90 * time.dt


app.run()
