from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
INITIAL_SPEED = 5.0
SPEED_INCREMENT = 0.15
MAX_SPEED = 15.0

window.title = '3D Snake'
window.borderless = False
window.fullscreen = False
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (0, 22, -18)
camera.rotation = (50, 0, 0)
DirectionalLight(y=20, rotation=(50, -30, 0), shadows=True)

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.05, 0),
    color=color.rgb(34, 85, 34),
    shader=lit_with_shadows_shader,
    receive_cull=True
)

grid_lines = Entity(parent=floor)
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE // 2) * CELL_SIZE
    Entity(
        parent=grid_lines,
        model='cube',
        scale=(0.02, 0.12, GRID_SIZE * CELL_SIZE),
        position=(pos, 0.01, 0),
        color=color.rgb(50, 120, 50)
    )
    Entity(
        parent=grid_lines,
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE, 0.12, 0.02),
        position=(0, 0.01, pos),
        color=color.rgb(50, 120, 50)
    )

wall_color = color.rgb(100, 70, 40)
wall_height = 0.5
half = GRID_SIZE * CELL_SIZE / 2

for wall_data in [
    ((GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.4), (0, wall_height / 2, half + 0.2)),
    ((GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.4), (0, wall_height / 2, -half - 0.2)),
    ((0.4, wall_height, GRID_SIZE * CELL_SIZE + 0.4), (half + 0.2, wall_height / 2, 0)),
    ((0.4, wall_height, GRID_SIZE * CELL_SIZE + 0.4), (-half - 0.2, wall_height / 2, 0)),
]:
    Entity(
        model='cube',
        scale=wall_data[0],
        position=wall_data[1],
        color=wall_color,
        shader=lit_with_shadows_shader
    )

score_text = Text(
    text='Score: 0',
    position=(-0.85, 0.45),
    scale=1.5,
    color=color.white,
    background=True
)

speed_text = Text(
    text='Speed: 1.0x',
    position=(-0.85, 0.38),
    scale=1.2,
    color=color.light_gray,
    background=True
)

game_over_text = Text(
    text='GAME OVER\n\nPress R to restart',
    position=(0, 0),
    anchor='center',
    scale=2.5,
    color=color.red,
    background=True,
    visible=False
)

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

        self.snake = [(GRID_SIZE // 2, GRID_SIZE // 2)]
        self.direction = (1, 0)
        self.next_direction = (1, 0)
        self.score = 0
        self.speed = INITIAL_SPEED
        self.game_over = False
        self.move_timer = 0.0

        game_over_text.visible = False
        score_text.text = 'Score: 0'
        speed_text.text = 'Speed: 1.0x'

        head = self.create_snake_segment(self.snake[0], is_head=True)
        self.snake_entities.append(head)

        self.spawn_food()

    def grid_to_world(self, gx, gy):
        wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        wz = (gy - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        return (wx, 0.4, wz)

    def create_snake_segment(self, grid_pos, is_head=False):
        world_pos = self.grid_to_world(*grid_pos)
        if is_head:
            e = Entity(
                model='cube',
                scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.8, CELL_SIZE * 0.9),
                position=world_pos,
                color=color.rgb(0, 200, 50),
                shader=lit_with_shadows_shader
            )
        else:
            e = Entity(
                model='cube',
                scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.7, CELL_SIZE * 0.85),
                position=world_pos,
                color=color.rgb(0, 160, 50),
                shader=lit_with_shadows_shader
            )
        return e

    def spawn_food(self):
        occupied = set(self.snake)
        free_cells = [
            (x, y) for x in range(GRID_SIZE) for y in range(GRID_SIZE)
            if (x, y) not in occupied
        ]
        if not free_cells:
            self.trigger_game_over()
            return
        pos = random.choice(free_cells)
        world_pos = self.grid_to_world(*pos)
        self.food_entity = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
            position=(world_pos[0], 0.5, world_pos[2]),
            color=color.rgb(220, 30, 30),
            shader=lit_with_shadows_shader
        )
        self.food_pos = pos

    def trigger_game_over(self):
        self.game_over = True
        game_over_text.visible = True

    def update_snake_visuals(self):
        for i, (e, pos) in enumerate(zip(self.snake_entities, self.snake)):
            world_pos = self.grid_to_world(*pos)
            e.position = world_pos
            if i == 0:
                e.color = color.rgb(0, 200, 50)
            else:
                t = i / max(len(self.snake) - 1, 1)
                g = int(160 - 60 * t)
                e.color = color.rgb(0, g, 40)

    def step(self):
        self.direction = self.next_direction
        dx, dy = self.direction
        head_x, head_y = self.snake[0]
        new_x = head_x + dx
        new_y = head_y + dy

        if new_x < 0 or new_x >= GRID_SIZE or new_y < 0 or new_y >= GRID_SIZE:
            self.trigger_game_over()
            return

        if (new_x, new_y) in self.snake:
            self.trigger_game_over()
            return

        self.snake.insert(0, (new_x, new_y))

        if (new_x, new_y) == self.food_pos:
            self.score += 1
            self.speed = min(self.speed + SPEED_INCREMENT, MAX_SPEED)
            score_text.text = f'Score: {self.score}'
            speed_text.text = f'Speed: {self.speed / INITIAL_SPEED:.1f}x'
            new_seg = self.create_snake_segment((new_x, new_y))
            self.snake_entities.append(new_seg)
            self.spawn_food()
        else:
            self.snake.pop()
            if len(self.snake_entities) < len(self.snake):
                new_seg = self.create_snake_segment(self.snake[-1])
                self.snake_entities.append(new_seg)
            elif len(self.snake_entities) > len(self.snake):
                destroy(self.snake_entities.pop())

        self.update_snake_visuals()

    def update(self, dt):
        if self.game_over:
            return

        self.move_timer += dt
        interval = 1.0 / self.speed

        if self.move_timer >= interval:
            self.move_timer -= interval
            self.step()

game = SnakeGame()

def input(key):
    if game.game_over:
        if key == 'r':
            game.reset()
        return

    if key in ('up arrow', 'w'):
        if game.direction != (0, 1):
            game.next_direction = (0, 1)
    elif key in ('down arrow', 's'):
        if game.direction != (0, -1):
            game.next_direction = (0, -1)
    elif key in ('left arrow', 'a'):
        if game.direction != (1, 0):
            game.next_direction = (-1, 0)
    elif key in ('right arrow', 'd'):
        if game.direction != (-1, 0):
            game.next_direction = (1, 0)

def update(dt):
    game.update(dt)

app.run()
