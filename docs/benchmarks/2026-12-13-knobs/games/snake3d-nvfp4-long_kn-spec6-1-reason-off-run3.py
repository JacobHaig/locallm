from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
SNAKE_COLOR = color.lime
FOOD_COLOR = color.red
WALL_COLOR = color.gray(0.3)
FLOOR_COLOR = color.gray(0.15)
SNAKE_HEAD_COLOR = color.green

camera.position = (0, 22, -18)
camera.rotation = (55, 0, 0)
Direction = Entity(parent=camera, y=1, z=1, scale=0.01, color=color.transparent)

class SnakeGame:
    def __init__(self):
        self.setup()

    def setup(self):
        self.entities = []
        self.score = 0
        self.game_over = False
        self.paused = False
        self.base_speed = 0.18
        self.speed = self.base_speed
        self.direction = (1, 0)
        self.pending_direction = (1, 0)
        self.grow_pending = 0

        self.create_board()
        self.create_snake()
        self.spawn_food()
        self.update_score_display()

    def create_board(self):
        floor = Entity(
            model='cube',
            scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
            y=-0.05,
            color=FLOOR_COLOR,
            shader=lit_with_shadows_shader,
            receive_shadows=True
        )
        self.entities.append(floor)

        grid_line_color = color.gray(0.25)
        half = GRID_SIZE * CELL_SIZE / 2
        for i in range(GRID_SIZE + 1):
            pos = -half + i * CELL_SIZE
            h_line = Entity(
                model='cube',
                scale=(GRID_SIZE * CELL_SIZE, 0.02, 0.03),
                position=(0, 0.01, pos),
                color=grid_line_color
            )
            v_line = Entity(
                model='cube',
                scale=(0.03, 0.02, GRID_SIZE * CELL_SIZE),
                position=(pos, 0.01, 0),
                color=grid_line_color
            )
            self.entities.append(h_line)
            self.entities.append(v_line)

        wall_height = 0.6
        wall_thickness = 0.3
        wall_offset = half + wall_thickness / 2

        walls = [
            ((0, wall_height / 2, -wall_offset), (GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness)),
            ((0, wall_height / 2, wall_offset), (GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness)),
            ((-wall_offset, wall_height / 2, 0), (wall_thickness, wall_height, GRID_SIZE * CELL_SIZE + wall_thickness * 2)),
            ((wall_offset, wall_height / 2, 0), (wall_thickness, wall_height, GRID_SIZE * CELL_SIZE + wall_thickness * 2)),
        ]
        for pos, sc in walls:
            w = Entity(
                model='cube',
                position=pos,
                scale=sc,
                color=WALL_COLOR,
                shader=lit_with_shadows_shader,
                collider='box'
            )
            self.entities.append(w)

    def grid_to_world(self, gx, gy):
        half = GRID_SIZE * CELL_SIZE / 2
        wx = -half + gx * CELL_SIZE + CELL_SIZE / 2
        wz = -half + gy * CELL_SIZE + CELL_SIZE / 2
        return (wx, 0.35, wz)

    def create_snake(self):
        start_x = GRID_SIZE // 2
        start_y = GRID_SIZE // 2
        self.snake = [(start_x, start_y), (start_x - 1, start_y), (start_x - 2, start_y)]
        self.snake_entities = []

        for i, (gx, gy) in enumerate(self.snake):
            pos = self.grid_to_world(gx, gy)
            c = SNAKE_HEAD_COLOR if i == 0 else SNAKE_COLOR
            e = Entity(
                model='cube',
                position=pos,
                scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.7, CELL_SIZE * 0.9),
                color=c,
                shader=lit_with_shadows_shader,
                collider='box'
            )
            self.snake_entities.append(e)
            self.entities.append(e)

    def spawn_food(self):
        occupied = set(self.snake)
        free = []
        for x in range(GRID_SIZE):
            for y in range(GRID_SIZE):
                if (x, y) not in occupied:
                    free.append((x, y))
        if not free:
            self.end_game()
            return
        self.food_pos = random.choice(free)
        pos = self.grid_to_world(*self.food_pos)
        self.food_entity = Entity(
            model='cube',
            position=pos,
            scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
            color=FOOD_COLOR,
            shader=lit_with_shadows_shader
        )
        self.entities.append(self.food_entity)

    def update_score_display(self):
        if hasattr(self, 'score_text'):
            destroy(self.score_text)
        self.score_text = Text(
            text=f'Score: {self.score}',
            position=(-0.85, 0.45),
            scale=2,
            color=color.white
        )

    def update_speed_display(self):
        if hasattr(self, 'speed_text'):
            destroy(self.speed_text)
        speed_level = int((self.base_speed - self.speed) / 0.005) + 1
        self.speed_text = Text(
            text=f'Speed: {max(1, speed_level)}',
            position=(-0.85, 0.38),
            scale=1.5,
            color=color.orange
        )

    def end_game(self):
        self.game_over = True
        self.game_over_text = Text(
            text='GAME OVER\nPress R to restart',
            position=(0, 0),
            anchor='center',
            scale=3,
            color=color.red,
            origin=(0, 0)
        )

    def restart(self):
        for e in self.entities:
            if e and e.enabled:
                destroy(e)
        if hasattr(self, 'score_text'):
            destroy(self.score_text)
        if hasattr(self, 'speed_text'):
            destroy(self.speed_text)
        if hasattr(self, 'game_over_text'):
            destroy(self.game_over_text)
        self.entities = []
        self.__init__()

    def step(self):
        if self.game_over:
            return

        self.direction = self.pending_direction
        dx, dy = self.direction
        head_x, head_y = self.snake[0]
        new_x = head_x + dx
        new_y = head_y + dy

        # Wall collision
        if new_x < 0 or new_x >= GRID_SIZE or new_y < 0 or new_y >= GRID_SIZE:
            self.end_game()
            return

        # Self collision (exclude tail if not growing)
        body_to_check = self.snake if self.grow_pending > 0 else self.snake[:-1]
        if (new_x, new_y) in body_to_check:
            self.end_game()
            return

        # Move snake
        self.snake.insert(0, (new_x, new_y))

        # Check food
        ate = False
        if (new_x, new_y) == self.food_pos:
            self.score += 10
            self.grow_pending += 1
            ate = True
            # Increase speed
            self.speed = max(0.06, self.speed - 0.003)
            self.update_score_display()
            self.update_speed_display()

        if self.grow_pending > 0:
            self.grow_pending -= 1
        else:
            self.snake.pop()

        # Update visuals
        while len(self.snake_entities) < len(self.snake):
            gx, gy = self.snake[-1]
            pos = self.grid_to_world(gx, gy)
            e = Entity(
                model='cube',
                position=pos,
                scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.7, CELL_SIZE * 0.9),
                color=SNAKE_COLOR,
                shader=lit_with_shadows_shader,
                collider='box'
            )
            self.snake_entities.append(e)
            self.entities.append(e)

        for i, e in enumerate(self.snake_entities):
            if i < len(self.snake):
                gx, gy = self.snake[i]
                pos = self.grid_to_world(gx, gy)
                e.position = pos
                e.color = SNAKE_HEAD_COLOR if i == 0 else SNAKE_COLOR

        if ate:
            if hasattr(self, 'food_entity') and self.food_entity:
                destroy(self.food_entity)
            self.spawn_food()


game = SnakeGame()
move_timer = 0


def update():
    global move_timer
    if game.game_over:
        return

    move_timer += time.dt
    if move_timer >= game.speed:
        move_timer = 0
        game.step()


def input(key):
    global move_timer

    if key in ('up arrow', 'w'):
        if game.direction != (0, 1):
            game.pending_direction = (0, -1)
    elif key in ('down arrow', 's'):
        if game.direction != (0, -1):
            game.pending_direction = (0, 1)
    elif key in ('left arrow', 'a'):
        if game.direction != (1, 0):
            game.pending_direction = (-1, 0)
    elif key in ('right arrow', 'd'):
        if game.direction != (-1, 0):
            game.pending_direction = (1, 0)
    elif key == 'r':
        game.restart()


app.run()
