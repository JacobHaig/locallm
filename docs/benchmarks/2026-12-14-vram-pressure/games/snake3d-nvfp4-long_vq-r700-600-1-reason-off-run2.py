from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

Entity.default_shader = lit_with_shadows_shader

GRID_SIZE = 20
CELL_SIZE = 1.0
SPEED_START = 0.25
SPEED_MIN = 0.08
SPEED_INCREMENT = 0.003

window.title = '3D Snake'
window.borderless = False
window.fullscreen = False
window.exit_button.visible = False
window.fps_counter.enabled = False

board_center = (GRID_SIZE * CELL_SIZE) / 2 - CELL_SIZE / 2

def grid_pos(x, y):
    return Vec3(x * CELL_SIZE, CELL_SIZE * 0.5, y * CELL_SIZE)

def create_checkerboard():
    for x in range(GRID_SIZE):
        for y in range(GRID_SIZE):
            color = color.rgb(60, 140, 60) if (x + y) % 2 == 0 else color.rgb(50, 120, 50)
            Entity(
                model='cube',
                scale=(CELL_SIZE, 0.1, CELL_SIZE),
                position=grid_pos(x, y) - Vec3(0, CELL_SIZE * 0.4, 0),
                color=color,
                receive_cullback=True
            )

def create_walls():
    wall_color = color.rgb(80, 80, 80)
    wall_h = CELL_SIZE * 1.2
    for i in range(GRID_SIZE + 1):
        Entity(
            model='cube', scale=(CELL_SIZE, wall_h, 0.3),
            position=(i * CELL_SIZE - CELL_SIZE / 2, wall_h / 2 - 0.1, -CELL_SIZE / 2),
            color=wall_color
        )
        Entity(
            model='cube', scale=(CELL_SIZE, wall_h, 0.3),
            position=(i * CELL_SIZE - CELL_SIZE / 2, wall_h / 2 - 0.1, GRID_SIZE * CELL_SIZE - CELL_SIZE / 2),
            color=wall_color
        )
        Entity(
            model='cube', scale=(0.3, wall_h, CELL_SIZE),
            position=(-CELL_SIZE / 2, wall_h / 2 - 0.1, i * CELL_SIZE - CELL_SIZE / 2),
            color=wall_color
        )
        Entity(
            model='cube', scale=(0.3, wall_h, CELL_SIZE),
            position=(GRID_SIZE * CELL_SIZE - CELL_SIZE / 2, wall_h / 2 - 0.1, i * CELL_SIZE - CELL_SIZE / 2),
            color=wall_color
        )

class Food(Entity):
    def __init__(self, position):
        super().__init__(
            model='cube',
            scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
            position=position + Vec3(0, CELL_SIZE * 0.15, 0),
            color=color.red,
            collider='box'
        )
        self.base_y = position.y + CELL_SIZE * 0.15
        self.time_elapsed = 0.0

    def update(self):
        self.time_elapsed += time.dt
        self.y = self.base_y + sin(self.time_elapsed * 4) * 0.15
        self.rotation_y += time.dt * 90

class SnakeSegment(Entity):
    def __init__(self, position, is_head=False):
        c = color.rgb(0, 180, 0) if is_head else color.rgb(30, 150, 30)
        s = CELL_SIZE * 0.85 if is_head else CELL_SIZE * 0.8
        super().__init__(
            model='cube',
            scale=(s, s, s),
            position=position,
            color=c
        )
        self.is_head = is_head

class Snake:
    def __init__(self):
        self.segments = []
        self.entities = []
        self.direction = Vec3(1, 0, 0)
        self.next_direction = Vec3(1, 0, 0)
        self.grow_pending = 0
        self.start()

    def start(self):
        start_x = GRID_SIZE // 2
        start_y = GRID_SIZE // 2
        for i in range(3):
            pos = grid_pos(start_x - i, start_y)
            self.segments.append((start_x - i, start_y))
            seg = SnakeSegment(pos, is_head=(i == 0))
            self.entities.append(seg)

    def set_direction(self, d):
        opposite = self.direction * -1
        if d != opposite:
            self.next_direction = d

    def get_head_pos(self):
        return self.segments[0]

    def move(self):
        self.direction = self.next_direction
        hx, hy = self.segments[0]
        new_x = hx + int(self.direction.x)
        new_y = hy + int(self.direction.z)

        if new_x < 0 or new_x >= GRID_SIZE or new_y < 0 or new_y >= GRID_SIZE:
            return False, (new_x, new_y)

        new_head = (new_x, new_y)
        if new_head in self.segments:
            return False, (new_x, new_y)

        for i, ent in enumerate(self.entities):
            if i == 0:
                ent.color = color.rgb(0, 180, 0)
            else:
                ent.color = color.rgb(30, 150, 30)

        self.segments.insert(0, new_head)

        if self.grow_pending > 0:
            self.grow_pending -= 1
            pos = grid_pos(new_x, new_y)
            seg = SnakeSegment(pos, is_head=False)
            self.entities.append(seg)
        else:
            self.segments.pop()

        for i, (sx, sy) in enumerate(self.segments):
            self.entities[i].position = grid_pos(sx, sy)

        return True, (new_x, new_y)

    def grow(self):
        self.grow_pending += 1

    def clear(self):
        for ent in self.entities:
            destroy(ent)
        self.entities.clear()
        self.segments.clear()

class GameOverUI(Entity):
    def __init__(self):
        super().__init__(
            parent=camera.ui,
            model='cube',
            scale=(0.6, 0.35),
            color=color.rgb(0, 0, 0, 0.85),
            position=(0, 0),
            enabled=False
        )
        self.title_text = Text(
            text='GAME OVER',
            parent=camera.ui,
            position=(0, 0.08),
            origin=(0, 0),
            scale=3,
            color=color.red,
            enabled=False
        )
        self.score_text = Text(
            text='',
            parent=camera.ui,
            position=(0, -0.02),
            origin=(0, 0),
            scale=2,
            color=color.white,
            enabled=False
        )
        self.restart_text = Text(
            text='Press R to restart',
            parent=camera.ui,
            position=(0, -0.12),
            origin=(0, 0),
            scale=1.8,
            color=color.yellow,
            enabled=False
        )

    def show(self, score):
        self.enabled = True
        self.title_text.enabled = True
        self.score_text.text = f'Score: {score}'
        self.score_text.enabled = True
        self.restart_text.enabled = True

    def hide(self):
        self.enabled = False
        self.title_text.enabled = False
        self.score_text.enabled = False
        self.restart_text.enabled = False

class ScoreUI(Entity):
    def __init__(self):
        super().__init__(
            parent=camera.ui,
            model='cube',
            scale=(0.3, 0.06),
            color=color.rgb(0, 0, 0, 0.6),
            position=(-0.65, 0.44),
        )
        self.text = Text(
            text='Score: 0',
            parent=camera.ui,
            position=(-0.65, 0.44),
            origin=(0, 0),
            scale=1.8,
            color=color.white
        )

    def update_score(self, score):
        self.text.text = f'Score: {score}'

class SpeedUI(Entity):
    def __init__(self):
        super().__init__(
            parent=camera.ui,
            model='cube',
            scale=(0.3, 0.06),
            color=color.rgb(0, 0, 0, 0.6),
            position=(0.65, 0.44),
        )
        self.text = Text(
            text='Speed: 1',
            parent=camera.ui,
            position=(0.65, 0.44),
            origin=(0, 0),
            scale=1.8,
            color=color.white
        )

    def update_speed(self, level):
        self.text.text = f'Speed: {level}'

class SnakeGame:
    def __init__(self):
        self.score = 0
        self.speed = SPEED_START
        self.speed_level = 1
        self.game_over = False
        self.move_timer = 0.0
        self.snake = None
        self.food = None
        self.setup_scene()
        self.start_game()

    def setup_scene(self):
        Sky(color=color.rgb(30, 30, 60))

        EditorCamera.sensitivity = Vector3(0, 0, 0)

        cam = Camera(
            position=(board_center, 28, board_center + 18),
            rotation=(55, 0, 0),
            fov=50
        )
        camera = cam.camera

        DirectionalLight(
            position=(board_center, 20, board_center),
            rotation=(50, -30, 0),
            shadows=True
        )
        AmbientLight(color=color.rgb(40, 40, 60), intensity=0.5)

        create_checkerboard()
        create_walls()

        self.score_ui = ScoreUI()
        self.speed_ui = SpeedUI()
        self.game_over_ui = GameOverUI()

    def start_game(self):
        self.score = 0
        self.speed = SPEED_START
        self.speed_level = 1
        self.game_over = False
        self.move_timer = 0.0

        if self.snake:
            self.snake.clear()
        if self.food:
            destroy(self.food)

        self.snake = Snake()
        self.score_ui.update_score(self.score)
        self.speed_ui.update_speed(self.speed_level)
        self.game_over_ui.hide()
        self.spawn_food()

    def spawn_food(self):
        occupied = set(self.snake.segments)
        free_cells = []
        for x in range(GRID_SIZE):
            for y in range(GRID_SIZE):
                if (x, y) not in occupied:
                    free_cells.append((x, y))
        if free_cells:
            fx, fy = random.choice(free_cells)
            self.food = Food(grid_pos(fx, fy))
            self.food.grid_pos = (fx, fy)

    def check_food(self):
        head = self.snake.get_head_pos()
        if self.food and hasattr(self.food, 'grid_pos'):
            if head == self.food.grid_pos:
                self.score += 10
                self.snake.grow()
                self.score_ui.update_score(self.score)

                self.speed = max(SPEED_MIN, self.speed - SPEED_INCREMENT)
                self.speed_level = int((SPEED_START - self.speed) / SPEED_INCREMENT) + 1
                self.speed_ui.update_speed(self.speed_level)

                destroy(self.food)
                self.food = None
                self.spawn_food()

    def end_game(self):
        self.game_over = True
        self.game_over_ui.show(self.score)

    def restart(self):
        self.start_game()

    def update(self):
        if self.game_over:
            return

        self.move_timer += time.dt
        if self.move_timer >= self.speed:
            self.move_timer = 0.0
            alive, _ = self.snake.move()
            if not alive:
                self.end_game()
                return
            self.check_food()

game = SnakeGame()

def input(key):
    if game.game_over:
        if key == 'r':
            game.restart()
        return

    if key in ('up arrow', 'w'):
        game.snake.set_direction(Vec3(0, 0, -1))
    elif key in ('down arrow', 's'):
        game.snake.set_direction(Vec3(0, 0, 1))
    elif key in ('left arrow', 'a'):
        game.snake.set_direction(Vec3(-1, 0, 0))
    elif key in ('right arrow', 'd'):
        game.snake.set_direction(Vec3(1, 0, 0))

app.run()
