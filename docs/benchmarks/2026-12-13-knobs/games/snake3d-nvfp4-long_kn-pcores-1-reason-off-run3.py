from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
INITIAL_SPEED = 5.0
SPEED_INCREMENT = 0.15
MAX_SPEED = 15.0

Direction = {
    'up': Vec3(0, 0, 1),
    'down': Vec3(0, 0, -1),
    'left': Vec3(-1, 0, 0),
    'right': Vec3(1, 0, 0)
}

OPPOSITE = {
    'up': 'down',
    'down': 'up',
    'left': 'right',
    'right': 'left'
}

KEY_MAP = {
    'w': 'up', 'up arrow': 'up',
    's': 'down', 'down arrow': 'down',
    'a': 'left', 'left arrow': 'left',
    'd': 'right', 'right arrow': 'right'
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

        self.direction = 'right'
        self.next_direction = 'right'
        self.score = 0
        self.speed = INITIAL_SPEED
        self.game_over = False
        self.move_timer = 0.0
        self.grow_pending = 0

        self.spawn_food()

    def grid_to_world(self, gx, gz):
        wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        wz = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        return Vec3(wx, 0.5, wz)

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

    def set_direction(self, dir_name):
        if dir_name != OPPOSITE[self.direction]:
            self.next_direction = dir_name

    def update(self, dt):
        if self.game_over:
            return

        self.move_timer += dt
        interval = 1.0 / self.speed

        if self.move_timer >= interval:
            self.move_timer -= interval
            self.step()

    def step(self):
        self.direction = self.next_direction
        head = self.snake[0]
        d = Direction[self.direction]
        new_head = (int(head[0] + d.x), int(head[2] + d.z))

        # Wall collision
        if new_head[0] < 0 or new_head[0] >= GRID_SIZE or \
           new_head[1] < 0 or new_head[1] >= GRID_SIZE:
            self.game_over = True
            return

        # Self collision (exclude tail if not growing)
        body_to_check = self.snake if self.grow_pending > 0 else self.snake[:-1]
        if new_head in body_to_check:
            self.game_over = True
            return

        self.snake.insert(0, new_head)

        if new_head == self.food:
            self.score += 1
            self.grow_pending += 1
            self.speed = min(self.speed + SPEED_INCREMENT, MAX_SPEED)
            self.spawn_food()

        if self.grow_pending > 0:
            self.grow_pending -= 1
        else:
            self.snake.pop()


class SnakeVisual(Entity):
    def __init__(self, position, color, scale=0.9):
        super().__init__(
            model='cube',
            position=position,
            scale=(scale, scale, scale),
            color=color,
            shader=lit_with_shadows_shader,
            cast_shadows=True
        )


class FoodVisual(Entity):
    def __init__(self, position):
        super().__init__(
            model='cube',
            position=position,
            scale=(0.8, 0.8, 0.8),
            color=color.red,
            shader=lit_with_shadows_shader,
            cast_shadows=True
        )
        self.base_y = position.y
        self.time = 0.0

    def update(self, dt):
        self.time += dt
        self.y = self.base_y + 0.15 * abs(sin(self.time * 3))
        self.rotation_y += dt * 90


def build_board():
    # Floor
    floor = Entity(
        model='cube',
        position=(0, -0.05, 0),
        scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
        color=color.rgb(34, 85, 34),
        shader=lit_with_shadows_shader,
        receive_shadows=True
    )

    # Grid lines
    for i in range(GRID_SIZE + 1):
        pos = (i - GRID_SIZE / 2) * CELL_SIZE
        Entity(
            model='cube',
            position=(pos, 0.01, 0),
            scale=(0.02, 0.02, GRID_SIZE * CELL_SIZE),
            color=color.rgb(50, 120, 50)
        )
        Entity(
            model='cube',
            position=(0, 0.01, pos),
            scale=(GRID_SIZE * CELL_SIZE, 0.02, 0.02),
            color=color.rgb(50, 120, 50)
        )

    # Walls
    wall_color = color.rgb(80, 80, 80)
    wall_h = 0.6
    half = GRID_SIZE * CELL_SIZE / 2

    Entity(model='cube', position=(0, wall_h / 2, half), scale=(GRID_SIZE * CELL_SIZE + 0.2, wall_h, 0.2), color=wall_color, shader=lit_with_shadows_shader)
    Entity(model='cube', position=(0, wall_h / 2, -half), scale=(GRID_SIZE * CELL_SIZE + 0.2, wall_h, 0.2), color=wall_color, shader=lit_with_shadows_shader)
    Entity(model='cube', position=(half, wall_h / 2, 0), scale=(0.2, wall_h, GRID_SIZE * CELL_SIZE + 0.2), color=wall_color, shader=lit_with_shadows_shader)
    Entity(model='cube', position=(-half, wall_h / 2, 0), scale=(0.2, wall_h, GRID_SIZE * CELL_SIZE + 0.2), color=wall_color, shader=lit_with_shadows_shader)


def setup_scene():
    Window.borderless = False
    Window.title = '3D Snake'
    Window.exit = True

    scene.background = color.rgb(20, 20, 40)

    camera.position = (0, 22, -18)
    camera.rotation = (50, 0, 0)


def create_game():
    setup_scene()
    build_board()

    # Lighting
    sun = DirectionalLight()
    sun.look_at(Vec3(1, -2, 1))
    sun.shadow = True

    amb = Entity()
    AmbientLight(color=color.rgb(60, 60, 80))

    game = SnakeGame()

    # UI
    score_text = Text(
        text='Score: 0',
        position=(-0.85, 0.45),
        scale=2,
        color=color.white
    )

    speed_text = Text(
        text='Speed: 1.0x',
        position=(-0.85, 0.38),
        scale=1.5,
        color=color.rgb(200, 200, 255)
    )

    game_over_text = Text(
        text='',
        position=(0, 0.05),
        scale=3,
        color=color.red,
        anchor='center',
        visible=False
    )

    restart_text = Text(
        text='Press R to restart',
        position=(0, -0.05),
        scale=2,
        color=color.yellow,
        anchor='center',
        visible=False
    )

    # Snake visuals
    snake_entities = []
    food_entity = None

    def create_snake_visuals():
        nonlocal snake_entities
        for e in snake_entities:
            destroy(e)
        snake_entities = []
        for i, (gx, gz) in enumerate(game.snake):
            pos = game.grid_to_world(gx, gz)
            if i == 0:
                e = SnakeVisual(pos, color.rgb(0, 200, 0), scale=0.95)
            else:
                shade = max(0.3, 1.0 - i * 0.03)
                e = SnakeVisual(pos, color.rgb(int(0 * shade), int(180 * shade), int(0 * shade)), scale=0.85)
            snake_entities.append(e)

    def create_food_visual():
        nonlocal food_entity
        if food_entity:
            destroy(food_entity)
        if game.food:
            pos = game.grid_to_world(game.food[0], game.food[1])
            food_entity = FoodVisual(pos)

    def update_visuals():
        # Update snake positions
        for i, (gx, gz) in enumerate(game.snake):
            if i < len(snake_entities):
                pos = game.grid_to_world(gx, gz)
                snake_entities[i].position = pos

        # Add new segments if snake grew
        while len(snake_entities) < len(game.snake):
            idx = len(snake_entities)
            gx, gz = game.snake[idx]
            pos = game.grid_to_world(gx, gz)
            shade = max(0.3, 1.0 - idx * 0.03)
            e = SnakeVisual(pos, color.rgb(int(0 * shade), int(180 * shade), int(0 * shade)), scale=0.85)
            snake_entities.append(e)

        # Remove extra segments if any
        while len(snake_entities) > len(game.snake):
            e = snake_entities.pop()
            destroy(e)

        # Food
        if game.food:
            if food_entity is None:
                create_food_visual()
            else:
                pos = game.grid_to_world(game.food[0], game.food[1])
                food_entity.position = pos
                food_entity.base_y = pos.y
        else:
            if food_entity:
                destroy(food_entity)
                food_entity = None

    def update_ui():
        score_text.text = f'Score: {game.score}'
        speed_text.text = f'Speed: {game.speed / INITIAL_SPEED:.1f}x'

        if game.game_over:
            game_over_text.text = 'GAME OVER'
            game_over_text.visible = True
            restart_text.visible = True
        else:
            game_over_text.visible = False
            restart_text.visible = False

    def restart():
        nonlocal food_entity
        game.reset()
        if food_entity:
            destroy(food_entity)
            food_entity = None
        create_snake_visuals()
        create_food_visual()
        update_ui()

    def input(key):
        if key in KEY_MAP:
            game.set_direction(KEY_MAP[key])
        if key == 'r':
            restart()

    def update():
        game.update(time.dt)
        update_visuals()
        update_ui()

    # Initial setup
    create_snake_visuals()
    create_food_visual()

    app.input_handler = input
    app.update_handler = update

    app.run()


if __name__ == '__main__':
    create_game()
