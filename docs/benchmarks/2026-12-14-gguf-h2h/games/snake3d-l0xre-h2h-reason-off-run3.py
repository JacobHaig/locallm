from ursina import *
from ursina.prefabs.first_person_controller import FirstPersonController
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BOARD_COLOR = color.rgb(34, 85, 34)
SNAKE_COLOR = color.rgb(0, 200, 50)
SNAKE_HEAD_COLOR = color.rgb(50, 255, 80)
FOOD_COLOR = color.rgb(255, 50, 50)
WALL_COLOR = color.rgb(100, 100, 100)

BASE_SPEED = 0.25
MIN_SPEED = 0.08
SPEED_INCREMENT = 0.005

class SnakeGame:
    def __init__(self):
        self.setup_scene()
        self.reset()

    def setup_scene(self):
        Camera.position = (0, 22, 18)
        Camera.rotation = (50, 0, 0)
        self.sky.color = color.rgb(20, 20, 40)

        Entity(
            model='cube',
            scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
            position=(0, -0.05, 0),
            color=BOARD_COLOR,
            texture='white_cube',
            texture_scale=(GRID_SIZE, GRID_SIZE)
        )

        for i in range(GRID_SIZE + 1):
            pos = -GRID_SIZE * CELL_SIZE / 2 + i * CELL_SIZE
            Entity(model='cube', scale=(0.05, 0.02, GRID_SIZE * CELL_SIZE),
                   position=(pos, 0.01, 0), color=color.rgb(50, 100, 50))
            Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.02, 0.05),
                   position=(0, 0.01, pos), color=color.rgb(50, 100, 50))

        wall_height = 0.5
        half = GRID_SIZE * CELL_SIZE / 2
        Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.2),
               position=(0, wall_height / 2, -half - 0.1), color=WALL_COLOR)
        Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.2),
               position=(0, wall_height / 2, half + 0.1), color=WALL_COLOR)
        Entity(model='cube', scale=(0.2, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
               position=(-half - 0.1, wall_height / 2, 0), color=WALL_COLOR)
        Entity(model='cube', scale=(0.2, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
               position=(half + 0.1, wall_height / 2, 0), color=WALL_COLOR)

        self.score_text = Text(text='Score: 0', position=(-0.85, 0.45),
                               scale=1.5, color=color.white, origin=(-0.5, 0.5))
        self.speed_text = Text(text='', position=(-0.85, 0.38),
                               scale=1.0, color=color.gray, origin=(-0.5, 0.5))
        self.game_over_text = Text(text='', position=(0, 0),
                                   scale=2.5, color=color.red, origin='center', visible=False)
        self.restart_text = Text(text='Press R to restart', position=(0, -0.1),
                                 scale=1.5, color=color.white, origin='center', visible=False)

    def grid_to_world(self, gx, gz):
        x = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        z = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        return (x, 0.5, z)

    def reset(self):
        if hasattr(self, 'snake_entities'):
            for e in self.snake_entities:
                destroy(e)
        if hasattr(self, 'food_entity'):
            destroy(self.food_entity)

        self.snake = [(GRID_SIZE // 2, GRID_SIZE // 2)]
        self.direction = (1, 0)
        self.next_direction = (1, 0)
        self.score = 0
        self.game_over = False
        self.move_timer = 0
        self.move_interval = BASE_SPEED
        self.snake_entities = []
        self.game_over_text.visible = False
        self.restart_text.visible = False

        self.score_text.text = 'Score: 0'
        self.speed_text.text = ''

        self.create_snake_visuals()
        self.spawn_food()

    def create_snake_visuals(self):
        for gx, gz in self.snake:
            pos = self.grid_to_world(gx, gz)
            e = Entity(model='cube', scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                       position=pos, color=SNAKE_COLOR)
            self.snake_entities.append(e)
        if self.snake_entities:
            self.snake_entities[0].color = SNAKE_HEAD_COLOR

    def spawn_food(self):
        occupied = set(self.snake)
        free_cells = [(x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE)
                      if (x, z) not in occupied]
        if not free_cells:
            self.end_game()
            return
        self.food_pos = random.choice(free_cells)
        pos = self.grid_to_world(*self.food_pos)
        self.food_entity = Entity(model='cube', scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
                                  position=pos, color=FOOD_COLOR)
        self.food_entity.rotation_y = 45

    def end_game(self):
        self.game_over = True
        self.game_over_text.text = 'GAME OVER'
        self.game_over_text.visible = True
        self.restart_text.visible = True

    def update(self):
        if self.game_over:
            if held_keys['r']:
                self.reset()
            return

        if held_keys['up'] or held_keys['w']:
            if self.direction != (0, 1):
                self.next_direction = (0, -1)
        elif held_keys['down'] or held_keys['s']:
            if self.direction != (0, -1):
                self.next_direction = (0, 1)
        elif held_keys['left'] or held_keys['a']:
            if self.direction != (1, 0):
                self.next_direction = (-1, 0)
        elif held_keys['right'] or held_keys['d']:
            if self.direction != (-1, 0):
                self.next_direction = (1, 0)

        self.move_timer += time.dt
        if self.move_timer >= self.move_interval:
            self.move_timer = 0
            self.move()

        if self.food_entity and not self.game_over:
            self.food_entity.rotation_y += 90 * time.dt
            self.food_entity.y = 0.5 + 0.1 * sin(time.time() * 3)

    def move(self):
        self.direction = self.next_direction
        head_x, head_z = self.snake[0]
        new_x = head_x + self.direction[0]
        new_z = head_z + self.direction[1]

        if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
            self.end_game()
            return

        new_head = (new_x, new_z)
        if new_head in self.snake[1:]:
            self.end_game()
            return

        self.snake.insert(0, new_head)

        ate = (new_head == self.food_pos)
        if ate:
            self.score += 10
            self.score_text.text = f'Score: {self.score}'
            self.move_interval = max(MIN_SPEED, BASE_SPEED - self.score * SPEED_INCREMENT)
            self.speed_text.text = f'Speed: {self.move_interval:.3f}s'
            destroy(self.food_entity)
            self.spawn_food()
        else:
            removed = self.snake.pop()
            if self.snake_entities:
                destroy(self.snake_entities[-1])
                self.snake_entities.pop()

        self.update_snake_visuals()

    def update_snake_visuals(self):
        for i, (gx, gz) in enumerate(self.snake):
            pos = self.grid_to_world(gx, gz)
            if i < len(self.snake_entities):
                self.snake_entities[i].position = pos
            else:
                e = Entity(model='cube', scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                           position=pos, color=SNAKE_COLOR)
                self.snake_entities.append(e)

        for i, e in enumerate(self.snake_entities):
            if i == 0:
                e.color = SNAKE_HEAD_COLOR
            else:
                t = i / max(len(self.snake_entities), 1)
                r = int(0 + t * 0)
                g = int(200 - t * 80)
                b = int(50 - t * 30)
                e.color = color.rgb(r, g, b)


game = SnakeGame()


def update():
    game.update()


app.run()
