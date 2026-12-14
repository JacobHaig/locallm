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
camera.fov = 60

DirectionalLight(y=30, shadows=True, rotation=(50, -30, 0))
AmbientLight(color=color.gray(0.4), intensity=0.5)

grid_lines = Entity()
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE // 2) * CELL_SIZE
    Line(parent=grid_lines, points=[(pos, 0.01, -GRID_SIZE // 2 * CELL_SIZE), (pos, 0.01, GRID_SIZE // 2 * CELL_SIZE)], color=color.color(0, 0, 0.7), thickness=1)
    Line(parent=grid_lines, points=[(-GRID_SIZE // 2 * CELL_SIZE, 0.01, pos), (GRID_SIZE // 2 * CELL_SIZE, 0.01, pos)], color=color.color(0, 0, 0.7), thickness=1)

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.05, 0),
    color=color.color(0.3, 0.5, 0.3),
    shader=lit_with_shadows_shader,
    receive_cull=True
)

wall_thickness = 0.3
wall_height = 0.8
half = GRID_SIZE // 2 * CELL_SIZE

walls = [
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness), position=(0, wall_height / 2, -half - wall_thickness / 2), color=color.color(0, 0, 0.4), shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness), position=(0, wall_height / 2, half + wall_thickness / 2), color=color.color(0, 0, 0.4), shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE), position=(-half - wall_thickness / 2, wall_height / 2, 0), color=color.color(0, 0, 0.4), shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE), position=(half + wall_thickness / 2, wall_height / 2, 0), color=color.color(0, 0, 0.4), shader=lit_with_shadows_shader),
]

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white, origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0), scale=3, color=color.red, origin=(0.5, 0.5), enabled=False)
restart_text = Text(text='Press R to restart', position=(0, -0.1), scale=2, color=color.yellow, origin=(0.5, 0.5), enabled=False)


def grid_to_world(gx, gz):
    x = (gx - GRID_SIZE // 2 + 0.5) * CELL_SIZE
    z = (gz - GRID_SIZE // 2 + 0.5) * CELL_SIZE
    return (x, 0.5, z)


class SnakeGame:
    def __init__(self):
        self.reset()

    def reset(self):
        self.snake_entities = []
        self.snake = []
        start_x = GRID_SIZE // 2
        start_z = GRID_SIZE // 2
        for i in range(3):
            seg = (start_x - i, start_z)
            self.snake.append(seg)
            e = Entity(
                model='cube',
                scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                position=grid_to_world(*seg),
                color=color.green if i == 0 else color.color(0.4, 0.7, 0.3),
                shader=lit_with_shadows_shader
            )
            self.snake_entities.append(e)

        self.direction = (1, 0)
        self.next_direction = (1, 0)
        self.score = 0
        self.speed = INITIAL_SPEED
        self.game_over = False
        self.move_timer = 0.0

        self.food = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
            color=color.red,
            shader=lit_with_shadows_shader
        )
        self.spawn_food()

        score_text.text = 'Score: 0'
        game_over_text.enabled = False
        restart_text.enabled = False

    def spawn_food(self):
        occupied = set(self.snake)
        free = []
        for x in range(GRID_SIZE):
            for z in range(GRID_SIZE):
                if (x, z) not in occupied:
                    free.append((x, z))
        if free:
            pos = random.choice(free)
            self.food.position = grid_to_world(*pos)
            self.food_pos = pos
        else:
            self.food.position = (0, -100, 0)
            self.food_pos = None

    def change_direction(self, new_dir):
        opposite = (-self.direction[0], -self.direction[1])
        if new_dir != opposite:
            self.next_direction = new_dir

    def update(self, dt):
        if self.game_over:
            return

        self.move_timer += dt
        interval = 1.0 / self.speed

        if self.move_timer >= interval:
            self.move_timer -= interval
            self.direction = self.next_direction
            self.move()

        # Animate food
        if self.food and self.food.y > -50:
            self.food.rotation_y += 90 * dt
            self.food.y = 0.5 + 0.15 * sin(time.real_time * 3)

    def move(self):
        head = self.snake[0]
        new_head = (head[0] + self.direction[0], head[1] + self.direction[1])

        # Wall collision
        if new_head[0] < 0 or new_head[0] >= GRID_SIZE or new_head[1] < 0 or new_head[1] >= GRID_SIZE:
            self.end_game()
            return

        # Self collision
        if new_head in self.snake:
            self.end_game()
            return

        # Move snake
        self.snake.insert(0, new_head)
        self.snake_entities[0].position = grid_to_world(*new_head)

        # Check food
        if new_head == self.food_pos:
            self.score += 1
            self.speed = min(self.speed + SPEED_INCREMENT, MAX_SPEED)
            score_text.text = f'Score: {self.score}'
            # Add new segment
            tail = self.snake[-1]
            new_seg = Entity(
                model='cube',
                scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                position=grid_to_world(*tail),
                color=color.color(0.4, 0.7, 0.3),
                shader=lit_with_shadows_shader
            )
            self.snake_entities.append(new_seg)
            self.spawn_food()
        else:
            # Remove tail
            old_tail = self.snake.pop()
            if self.snake_entities:
                destroy(self.snake_entities[-1])
                self.snake_entities.pop()
            # Move entities
            for i, seg in enumerate(self.snake):
                self.snake_entities[i].position = grid_to_world(*seg)

    def end_game(self):
        self.game_over = True
        game_over_text.text = 'GAME OVER'
        game_over_text.enabled = True
        restart_text.enabled = True
        # Flash head red
        if self.snake_entities:
            self.snake_entities[0].color = color.red


game = SnakeGame()


def input(key):
    if game.game_over:
        if key == 'r':
            # Clean up old entities
            for e in game.snake_entities:
                if e:
                    destroy(e)
            if game.food:
                destroy(game.food)
            game.reset()
        return

    if key in ('up arrow', 'w'):
        game.change_direction((0, 1))
    elif key in ('down arrow', 's'):
        game.change_direction((0, -1))
    elif key in ('left arrow', 'a'):
        game.change_direction((-1, 0))
    elif key in ('right arrow', 'd'):
        game.change_direction((1, 0))


def update(dt):
    game.update(dt)


app.run()
