import random
from ursina import *

GRID = 20
app = Ursina()
window.title = '3D Snake'
window.borderless = False
window.fps_counter.enabled = False
window.exit_button.visible = False

editor_camera = False
camera.position = (0, 24, -18)
camera.rotation = (48, 0, 0)

# Board floor
floor = Entity(model='plane', scale=(GRID, 1, GRID), color=color.rgb(30, 90, 40),
               texture='white_cube', texture_scale=(GRID, GRID))

# Border walls
wall_color = color.rgb(120, 120, 120)
Entity(model='cube', scale=(GRID + 1, 1, 0.5), origin_y=0, y=0, z=GRID / 2 + 0.25, color=wall_color)
Entity(model='cube', scale=(GRID + 1, 1, 0.5), origin_y=0, y=0, z=-GRID / 2 - 0.25, color=wall_color)
Entity(model='cube', scale=(0.5, 1, GRID + 1), origin_y=0, x=GRID / 2 + 0.25, z=0, color=wall_color)
Entity(model='cube', scale=(0.5, 1, GRID + 1), origin_y=0, x=-GRID / 2 - 0.25, z=0, color=wall_color)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white)
game_over_text = Text(text='GAME OVER - press R to restart', origin=(0, 0), position=(0, 0),
                      scale=2.5, color=color.red, enabled=False)

HEAD_COLOR = color.lime
BODY_COLOR = color.green


def cell_to_world(x, z):
    return Vec3(x - (GRID - 1) / 2, 0.5, z - (GRID - 1) / 2)


class Game:
    def __init__(self):
        self.snake_cells = []
        self.snake_entities = []
        self.direction = Vec2(1, 0)
        self.food = None
        self.score = 0
        self.move_interval = 0.25
        self.last_move = 0.0
        self.game_over = False
        self.reset()

    def reset(self):
        for e in self.snake_entities:
            destroy(e)
        self.snake_cells = []
        self.snake_entities = []
        if self.food:
            destroy(self.food)
            self.food = None
        self.direction = Vec2(1, 0)
        self.score = 0
        self.move_interval = 0.25
        self.last_move = time.accumulated_time
        self.game_over = False
        score_text.text = 'Score: 0'
        game_over_text.enabled = False

        cx, cz = GRID // 2, GRID // 2
        start = [(cx, cz), (cx - 1, cz), (cx - 2, cz)]
        for (x, z) in start:
            self.add_segment(x, z)
        self.spawn_food()

    def add_segment(self, x, z, head=False):
        e = Entity(model='cube', scale=0.9, position=cell_to_world(x, z),
                   color=HEAD_COLOR if head else BODY_COLOR)
        self.snake_entities.append(e)
        self.snake_cells.append((x, z))

    def spawn_food(self):
        free = [(x, z) for x in range(GRID) for z in range(GRID)
                if (x, z) not in self.snake_cells]
        if not free:
            self.win()
            return
        self.food = random.choice(free)
        if not hasattr(self, 'food_entity'):
            self.food_entity = Entity(model='cube', scale=0.8, color=color.orange)
        self.food_entity.position = cell_to_world(*self.food)

    def win(self):
        self.game_over = True
        game_over_text.text = 'YOU WIN!'
        game_over_text.enabled = True

    def set_direction(self, d):
        if self.direction.x == -d.x and self.direction.y == -d.y:
            return
        self.direction = d

    def step(self):
        hx, hz = self.snake_cells[0]
        nx = hx + int(self.direction.x)
        nz = hz + int(self.direction.y)

        # wall collision
        if nx < 0 or nx >= GRID or nz < 0 or nz >= GRID:
            self.die()
            return

        eating = (nx, nz) == self.food
        body = self.snake_cells if eating else self.snake_cells[:-1]
        if (nx, nz) in body:
            self.die()
            return

        if eating:
            self.add_segment(nx, nz, head=True)
            self.score += 1
            score_text.text = f'Score: {self.score}'
            self.move_interval = max(0.08, self.move_interval - 0.008)
            self.spawn_food()
        else:
            self.add_segment(nx, nz, head=True)
            old_tail = self.snake_entities.pop()
            old_tail_cell = self.snake_cells.pop()
            destroy(old_tail)
            # recolor
            if self.snake_entities[-1].color != BODY_COLOR:
                self.snake_entities[-1].color = BODY_COLOR

        # move food bob
        if self.food_entity:
            self.food_entity.y = 0.5 + abs(sin(time.real_time * 4)) * 0.2
            self.food_entity.rotation_y += time.dt * 90

    def die(self):
        self.game_over = True
        game_over_text.text = f'GAME OVER - Score: {self.score} - press R to restart'
        game_over_text.enabled = True
        if self.food_entity:
            self.food_entity.enabled = False


game = Game()


def update():
    if game.game_over:
        if held_keys['r']:
            game.food_entity.enabled = True
            game.reset()
        return

    keys = held_keys
    if 'w' in keys or 'up arrow' in keys:
        game.set_direction(Vec2(0, 1))
    elif 's' in keys or 'down arrow' in keys:
        game.set_direction(Vec2(0, -1))
    elif 'a' in keys or 'left arrow' in keys:
        game.set_direction(Vec2(-1, 0))
    elif 'd' in keys or 'right arrow' in keys:
        game.set_direction(Vec2(1, 0))

    if time.accumulated_time - game.last_move >= game.move_interval:
        game.last_move = time.accumulated_time
        game.step()


app.run()
