from ursina import *
import random

GRID = 20

def world_pos(cell):
    return Vec3(cell[0] - (GRID - 1) / 2, 0.5, cell[1] - (GRID - 1) / 2)


app = Ursina()
window.title = '3D Snake'
window.exit_button.visible = False

camera.position = (0, 26, -22)
camera.rotation_x = 50
scene.disable_physics()

# Board
board = Entity(model='cube', scale=(GRID, 0.2, GRID), y=-0.1,
               color=color.from_hex('#2f6b2f'), collider=None)

# Walls
wall_color = color.from_hex('#7a5c3e')
walls = [
    Entity(model='cube', scale=(GRID + 1, 0.8, 0.5), y=0.3, z=GRID / 2 + 0.25, color=wall_color, collider=None),
    Entity(model='cube', scale=(GRID + 1, 0.8, 0.5), y=0.3, z=-GRID / 2 - 0.25, color=wall_color, collider=None),
    Entity(model='cube', scale=(0.5, 0.8, GRID + 1), y=0.3, x=GRID / 2 + 0.25, color=wall_color, collider=None),
    Entity(model='cube', scale=(0.5, 0.8, GRID + 1), y=0.3, x=-GRID / 2 - 0.25, color=wall_color, collider=None),
]


class SnakeGame:
    def __init__(self):
        self.segment_entities = []
        self.food_entity = None
        self.food_pos = None
        self.score_text = Text(text='', position=(-0.47, 0.45), scale=2,
                               color=color.white, parent=camera.ui)
        self.game_over_text = Text(text='', position=(0, 0.05), scale=3,
                                   color=color.orange, origin=(0, 0), parent=camera.ui)
        self.reset()

    def reset(self):
        invoke.cancel('snake_step')
        for e in self.segment_entities:
            destroy(e)
        self.segment_entities = []
        if self.food_entity:
            destroy(self.food_entity)
            self.food_entity = None

        self.snake = [(10, 10), (9, 10), (8, 10)]
        self.direction = (1, 0)
        self.pending_dir = (1, 0)
        self.score = 0
        self.speed = 0.22
        self.game_over = False
        self.game_over_text.text = ''

        for i in range(len(self.snake)):
            ent = Entity(model='cube', scale=0.9,
                         color=color.lime if i == 0 else color.green,
                         collider=None)
            self.segment_entities.append(ent)

        self.spawn_food()
        self.update_visuals()
        self.schedule_step()

    def spawn_food(self):
        free = [(x, z) for x in range(GRID) for z in range(GRID)
                if (x, z) not in self.snake]
        if not free:
            self.game_over = True
            self.game_over_text.text = 'YOU WIN!\nPress R to restart'
            return
        self.food_pos = random.choice(free)
        if self.food_entity is None:
            self.food_entity = Entity(model='cube', scale=0.9,
                                      color=color.red, collider=None)
        self.food_entity.position = world_pos(self.food_pos)

    def update_visuals(self):
        for i, ent in enumerate(self.segment_entities):
            ent.position = world_pos(self.snake[i])
            ent.color = color.lime if i == 0 else color.green

    def schedule_step(self):
        invoke(id='snake_step', delay=self.speed, fn=self.tick)

    def tick(self):
        if self.game_over:
            return

        self.direction = self.pending_dir
        head = self.snake[0]
        new_head = (head[0] + self.direction[0], head[1] + self.direction[1])

        # Wall collision
        if new_head[0] < 0 or new_head[0] >= GRID or new_head[1] < 0 or new_head[1] >= GRID:
            self.end_game('You hit a wall!\nPress R to restart')
            return

        # Self collision
        if new_head in self.snake:
            self.end_game('You hit yourself!\nPress R to restart')
            return

        self.snake.insert(0, new_head)

        if new_head == self.food_pos:
            self.score += 1
            self.score_text.text = 'Score: {}'.format(self.score)
            self.speed = max(0.08, self.speed * 0.95)
            self.segment_entities.append(
                Entity(model='cube', scale=0.9, color=color.green, collider=None))
            self.spawn_food()
        else:
            self.snake.pop()

        self.update_visuals()
        self.schedule_step()

    def end_game(self, message):
        self.game_over = True
        invoke.cancel('snake_step')
        self.game_over_text.text = message


DIRECTIONS = {
    'w': (0, 1), 'up': (0, 1),
    's': (0, -1), 'down': (0, -1),
    'a': (-1, 0), 'left': (-1, 0),
    'd': (1, 0), 'right': (1, 0),
}


def input(key):
    if game.game_over:
        if key == 'r':
            game.reset()
        return
    d = DIRECTIONS.get(key)
    if d is not None:
        # Prevent reversing into yourself
        if d != (-game.direction[0], -game.direction[1]):
            game.pending_dir = d


game = SnakeGame()

app.run()
