from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
HALF = GRID_SIZE // 2

camera.position = (0, 28, -18)
camera.rotation = (55, 0, 0)
DirectionalLight(y=20, shadows=True, rotation=(50, -30, 0))

floor = Entity(
    model='cube', scale=(GRID_SIZE, 0.1, GRID_SIZE),
    y=-0.05, color=color.from_hex('#2d5a27'),
    shader=lit_with_shadows_shader
)

for i in range(GRID_SIZE + 1):
    pos = -HALF + i
    Entity(model='cube', scale=(0.04, 0.12, GRID_SIZE), position=(pos, 0.01, 0), color=color.from_hex('#3a7a32'))
    Entity(model='cube', scale=(GRID_SIZE, 0.12, 0.04), position=(0, 0.01, pos), color=color.from_hex('#3a7a32'))

wall_color = color.from_hex('#8B4513')
wall_h = 0.6
wall_t = 0.3
Entity(model='cube', scale=(GRID_SIZE + wall_t * 2, wall_h, wall_t), y=wall_h / 2, z=HALF + wall_t / 2, color=wall_color, shader=lit_with_shadows_shader)
Entity(model='cube', scale=(GRID_SIZE + wall_t * 2, wall_h, wall_t), y=wall_h / 2, z=-HALF - wall_t / 2, color=wall_color, shader=lit_with_shadows_shader)
Entity(model='cube', scale=(wall_t, wall_h, GRID_SIZE), x=HALF + wall_t / 2, y=wall_h / 2, color=wall_color, shader=lit_with_shadows_shader)
Entity(model='cube', scale=(wall_t, wall_h, GRID_SIZE), x=-HALF - wall_t / 2, y=wall_h / 2, color=wall_color, shader=lit_with_shadows_shader)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white, origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0.05), scale=3, color=color.red, origin='center', visible=False)
restart_text = Text(text='Press R to restart', position=(0, -0.1), scale=2, color=color.orange, origin='center', visible=False)

class SnakeGame:
    def __init__(self):
        self.snake_entities = []
        self.food_entity = None
        self.reset()

    def reset(self):
        for e in self.snake_entities:
            destroy(e)
        self.snake_entities.clear()
        if self.food_entity:
            destroy(self.food_entity)
            self.food_entity = None

        self.snake = [(0, 0), (-1, 0), (-2, 0)]
        self.direction = (1, 0)
        self.next_direction = (1, 0)
        self.score = 0
        self.game_over = False
        self.base_speed = 0.22
        self.move_timer = 0.0
        self.speed = self.base_speed

        game_over_text.visible = False
        restart_text.visible = False
        score_text.text = 'Score: 0'

        self.create_snake_visuals()
        self.spawn_food()

    def create_snake_visuals(self):
        for i, (x, z) in enumerate(self.snake):
            if i == 0:
                col = color.from_hex('#00cc44')
                sc = 0.9
            else:
                col = color.from_hex('#009933')
                sc = 0.85
            e = Entity(
                model='cube', scale=(sc, sc, sc),
                position=(x * CELL_SIZE, sc / 2, z * CELL_SIZE),
                color=col, shader=lit_with_shadows_shader
            )
            self.snake_entities.append(e)

    def spawn_food(self):
        occupied = set(self.snake)
        free = []
        for x in range(-HALF, HALF):
            for z in range(-HALF, HALF):
                if (x, z) not in occupied:
                    free.append((x, z))
        if not free:
            self.end_game()
            return
        pos = random.choice(free)
        self.food_entity = Entity(
            model='cube', scale=(0.7, 0.7, 0.7),
            position=(pos[0] * CELL_SIZE, 0.5, pos[1] * CELL_SIZE),
            color=color.red, shader=lit_with_shadows_shader
        )
        self.food_pos = pos
        self.food_anim_timer = 0.0

    def end_game(self):
        self.game_over = True
        game_over_text.text = 'GAME OVER'
        game_over_text.visible = True
        restart_text.visible = True

    def update(self, dt):
        if self.game_over:
            return

        if self.food_entity:
            self.food_anim_timer += dt
            self.food_entity.y = 0.5 + 0.15 * abs(sin(self.food_anim_timer * 3))
            self.food_entity.rotation_y += 90 * dt

        self.move_timer += dt
        if self.move_timer >= self.speed:
            self.move_timer = 0.0
            self.step()

    def step(self):
        self.direction = self.next_direction
        dx, dz = self.direction
        head_x, head_z = self.snake[0]
        new_x = head_x + dx
        new_z = head_z + dz

        if new_x < -HALF or new_x >= HALF or new_z < -HALF or new_z >= HALF:
            self.end_game()
            return

        new_head = (new_x, new_z)
        if new_head in self.snake:
            self.end_game()
            return

        self.snake.insert(0, new_head)

        if new_head == self.food_pos:
            self.score += 1
            score_text.text = f'Score: {self.score}'
            self.speed = max(0.06, self.base_speed - self.score * 0.008)
            destroy(self.food_entity)
            self.food_entity = None
            self.spawn_food()
        else:
            self.snake.pop()

        self.update_visuals()

    def update_visuals(self):
        while len(self.snake_entities) < len(self.snake):
            e = Entity(
                model='cube', scale=(0.85, 0.85, 0.85),
                color=color.from_hex('#009933'), shader=lit_with_shadows_shader
            )
            self.snake_entities.append(e)

        for i, (x, z) in enumerate(self.snake):
            e = self.snake_entities[i]
            e.position = (x * CELL_SIZE, 0.45, z * CELL_SIZE)
            if i == 0:
                e.color = color.from_hex('#00cc44')
                e.scale = (0.9, 0.9, 0.9)
            else:
                e.color = color.from_hex('#009933')
                e.scale = (0.85, 0.85, 0.85)

    def set_direction(self, new_dir):
        dx, dz = new_dir
        cx, cz = self.direction
        if dx == -cx and dz == -cz:
            return
        self.next_direction = new_dir


game = SnakeGame()


def input(key):
    if game.game_over:
        if key == 'r':
            game.reset()
        return

    if key in ('up arrow', 'w'):
        game.set_direction((0, 1))
    elif key in ('down arrow', 's'):
        game.set_direction((0, -1))
    elif key in ('left arrow', 'a'):
        game.set_direction((-1, 0))
    elif key in ('right arrow', 'd'):
        game.set_direction((1, 0))


def update(dt):
    game.update(dt)


app.run()
