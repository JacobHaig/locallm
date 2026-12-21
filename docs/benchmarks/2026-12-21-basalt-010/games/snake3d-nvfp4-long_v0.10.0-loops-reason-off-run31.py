from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 5.0
SPEED_INCREMENT = 0.15
MAX_SPEED = 15.0

Direction = Vec3
UP = Vec3(0, 0, 1)
DOWN = Vec3(0, 0, -1)
LEFT = Vec3(-1, 0, 0)
RIGHT = Vec3(1, 0, 0)

OPPOSITE = {
    UP: DOWN,
    DOWN: UP,
    LEFT: RIGHT,
    RIGHT: LEFT,
}

class SnakeGame:
    def __init__(self):
        self.reset()

    def reset(self):
        self.snake = []
        start_x = GRID_SIZE // 2
        start_z = GRID_SIZE // 2
        self.snake.append((start_x, start_z))
        self.snake.append((start_x - 1, start_z))
        self.snake.append((start_x - 2, start_z))
        self.direction = RIGHT
        self.next_direction = RIGHT
        self.grow_pending = 0
        self.game_over = False
        self.score = 0
        self.speed = BASE_SPEED
        self.move_timer = 0.0
        self.spawn_food()

    def grid_to_world(self, gx, gz):
        wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        wz = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        return wx, wz

    def spawn_food(self):
        occupied = set(self.snake)
        free = []
        for x in range(GRID_SIZE):
            for z in range(GRID_SIZE):
                if (x, z) not in occupied:
                    free.append((x, z))
        if free:
            self.food = random.choice(free)
        else:
            self.food = None
            self.game_over = True

    def set_direction(self, new_dir):
        if new_dir != OPPOSITE.get(self.direction):
            self.next_direction = new_dir

    def update(self, dt):
        if self.game_over:
            return

        self.move_timer += dt
        interval = 1.0 / self.speed
        if self.move_timer < interval:
            return
        self.move_timer -= interval

        self.direction = self.next_direction

        head_x, head_z = self.snake[0]
        dx, dz = int(self.direction.x), int(self.direction.z)
        new_x = head_x + dx
        new_z = head_z + dz

        if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
            self.game_over = True
            return

        new_head = (new_x, new_z)
        if new_head in self.snake:
            self.game_over = True
            return

        self.snake.insert(0, new_head)

        if new_head == self.food:
            self.score += 1
            self.speed = min(MAX_SPEED, BASE_SPEED + self.score * SPEED_INCREMENT)
            self.spawn_food()
        else:
            self.snake.pop()

class SnakeVisual(Entity):
    def __init__(self, position, color=color.lime, scale_val=0.9):
        super().__init__(
            model='cube',
            position=position,
            scale=(scale_val, scale_val * 0.6, scale_val),
            color=color,
            shader=lit_with_shadows_shader,
            cast_shadows=True,
        )

class FoodVisual(Entity):
    def __init__(self, position):
        super().__init__(
            model='cube',
            position=position,
            scale=(0.8, 0.8, 0.8),
            color=color.red,
            shader=lit_with_shadows_shader,
            cast_shadows=True,
        )
        self.bob_time = 0.0

    def update(self, dt):
        self.bob_time += dt
        self.y = 0.5 + 0.15 * (1 + __import__('math').sin(self.bob_time * 3))
        self.rotation_y += 90 * dt

def create_board():
    Entity(
        model='cube',
        position=(0, -0.05, 0),
        scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
        color=color.rgb(34, 85, 34),
        shader=lit_with_shadows_shader,
        receive_shadows=True,
    )
    for i in range(GRID_SIZE + 1):
        pos = (i - GRID_SIZE / 2) * CELL_SIZE
        Entity(
            model='cube',
            position=(pos, 0.01, 0),
            scale=(0.02, 0.02, GRID_SIZE * CELL_SIZE),
            color=color.rgb(50, 120, 50),
        )
        Entity(
            model='cube',
            position=(0, 0.01, pos),
            scale=(GRID_SIZE * CELL_SIZE, 0.02, 0.02),
            color=color.rgb(50, 120, 50),
        )

def create_walls():
    wall_color = color.rgb(80, 80, 80)
    half = GRID_SIZE * CELL_SIZE / 2
    wall_h = 0.5
    wall_t = 0.3
    walls = [
        ((0, wall_h / 2, half + wall_t / 2), (GRID_SIZE * CELL_SIZE + wall_t * 2, wall_h, wall_t)),
        ((0, wall_h / 2, -half - wall_t / 2), (GRID_SIZE * CELL_SIZE + wall_t * 2, wall_h, wall_t)),
        ((half + wall_t / 2, wall_h / 2, 0), (wall_t, wall_h, GRID_SIZE * CELL_SIZE)),
        ((-half - wall_t / 2, wall_h / 2, 0), (wall_t, wall_h, GRID_SIZE * CELL_SIZE)),
    ]
    for pos, sc in walls:
        Entity(
            model='cube',
            position=pos,
            scale=sc,
            color=wall_color,
            shader=lit_with_shadows_shader,
            cast_shadows=True,
        )

def setup_scene():
    Window.title = '3D Snake'
    Window.exit_button.visible = False
    Window.fps_button.visible = False

    scene.background_color = color.rgb(20, 20, 40)

    EditorCamera()
    camera.position = (0, 22, -18)
    camera.rotation = (50, 0, 0)
    camera.fov = 50

    directional_light = DirectionalLight()
    directional_light.look_at(Vec3(1, -2, 1))
    directional_light.shadow_resolution = (2048, 2048)

    ambient = Entity()
    point_light = PointLight(position=(0, 15, 0), color=color.white, intensity=0.5)

    create_board()
    create_walls()

def setup_ui():
    global score_text, game_over_text, restart_text

    score_text = Text(
        text='Score: 0',
        position=(-0.85, 0.45),
        scale=2,
        color=color.white,
        font='Consolas',
    )
    speed_text = Text(
        text='',
        position=(-0.85, 0.38),
        scale=1.5,
        color=color.rgb(200, 200, 200),
        font='Consolas',
    )
    game_over_text = Text(
        text='',
        position=(0, 0.05),
        scale=3,
        color=color.red,
        origin=(0, 0),
        font='Consolas',
    )
    restart_text = Text(
        text='',
        position=(0, -0.08),
        scale=2,
        color=color.yellow,
        origin=(0, 0),
        font='Consolas',
    )
    return speed_text

game = SnakeGame()
setup_scene()
speed_text = setup_ui()

snake_visuals = []
food_visual = None

def clear_visuals():
    global snake_visuals, food_visual
    for v in snake_visuals:
        destroy(v)
    snake_visuals = []
    if food_visual:
        destroy(food_visual)
        food_visual = None

def rebuild_visuals():
    global snake_visuals, food_visual
    clear_visuals()

    for i, (gx, gz) in enumerate(game.snake):
        wx, wz = game.grid_to_world(gx, gz)
        if i == 0:
            c = color.lime
            s = 0.95
        else:
            t = i / max(len(game.snake) - 1, 1)
            r = int(30 + 50 * (1 - t))
            g = int(180 + 75 * (1 - t))
            c = color.rgb(r, g, 30)
            s = 0.85 - 0.15 * t
        v = SnakeVisual((wx, 0.3, wz), color=c, scale_val=s)
        snake_visuals.append(v)

    if game.food:
        wx, wz = game.grid_to_world(*game.food)
        food_visual = FoodVisual((wx, 0.5, wz))

def input(key):
    if game.game_over:
        if key == 'r':
            game.reset()
            rebuild_visuals()
            game_over_text.text = ''
            restart_text.text = ''
        return

    if key in ('up arrow', 'w'):
        game.set_direction(UP)
    elif key in ('down arrow', 's'):
        game.set_direction(DOWN)
    elif key in ('left arrow', 'a'):
        game.set_direction(LEFT)
    elif key in ('right arrow', 'd'):
        game.set_direction(RIGHT)

def update():
    global food_visual

    if game.game_over:
        game_over_text.text = 'GAME OVER'
        restart_text.text = 'Press R to restart'
        return

    game.update(time.dt)

    score_text.text = f'Score: {game.score}'
    speed_text.text = f'Speed: {game.speed:.1f}'

    if len(snake_visuals) != len(game.snake):
        rebuild_visuals()
        return

    for i, (gx, gz) in enumerate(game.snake):
        wx, wz = game.grid_to_world(gx, gz)
        target = Vec3(wx, 0.3, wz)
        snake_visuals[i].x = average(snake_visuals[i].x, target.x, 0.3)
        snake_visuals[i].z = average(snake_visuals[i].z, target.z, 0.3)

    if food_visual and game.food:
        wx, wz = game.grid_to_world(*game.food)
        food_visual.x = wx
        food_visual.z = wz

def average(current, target, speed):
    return move_toward(current, target, speed * time.dt)

rebuild_visuals()
app.run()
