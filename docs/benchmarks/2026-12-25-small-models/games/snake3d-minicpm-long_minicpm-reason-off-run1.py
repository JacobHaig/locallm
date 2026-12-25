import random
import sys
from ursina import *
from ursina.prefabs.first_person_controller import FirstPersonController

app = Ursina()

# ---------- Board setup ----------
GRID_SIZE = 20
CELL_SIZE = 1.0
BOARD_WIDTH = GRID_SIZE
BOARD_HEIGHT = GRID_SIZE

class SnakeGame:
    def __init__(self):
        self.reset()

    def reset(self):
        self.snake = [(10, 10)]  # list of (x, z)
        self.direction = (1, 0)  # start moving right
        self.pending_direction = None
        self.score = 0
        self.speed = 6.0
        self.game_over = False
        self.won = False
        self.spawn_food()
        self.build_board()
        self.build_snake()
        self.build_ui()

    def build_board(self):
        # Remove old board if exists
        for child in list(scene.children):
            if hasattr(child, 'parent') and child.parent == scene:
                # only remove our own board children (tracked via _board_tag)
                pass
        # Simpler: track our own entities
        if hasattr(self, '_board_entities'):
            for e in self._board_entities:
                e.disable()
                e.enabled = False
        # Actually just create new ones and disable old
        if hasattr(self, '_board_entities') and self._board_entities:
            for e in self._board_entities:
                e.enabled = False
        self._board_entities = []
        for x in range(BOARD_WIDTH):
            for z in range(BOARD_HEIGHT):
                c = Entity(
                    model='cube',
                    position=(x - BOARD_WIDTH/2 + 0.5, 0, z - BOARD_HEIGHT/2 + 0.5),
                    color=color.rgb(40, 40, 50),
                    scale=(CELL_SIZE, CELL_SIZE, 0.15),
                    enabled=False,
                )
                self._board_entities.append(c)

    def build_snake(self):
        if hasattr(self, '_snake_entities'):
            for e in self._snake_entities:
                e.disable()
        self._snake_entities = []
        for i, (x, z) in enumerate(self.snake):
            c = Entity(
                model='cube',
                position=(x - BOARD_WIDTH/2 + 0.5, 0.5, z - BOARD_HEIGHT/2 + 0.5),
                color=color.lime,
                scale=(CELL_SIZE, CELL_SIZE, CELL_SIZE),
                enabled=False,
            )
            self._snake_entities.append(c)
        self._update_snake_visuals()

    def build_ui(self):
        if hasattr(self, '_score_text'):
            self._score_text.text = '0'
        else:
            self._score_text = Text(text='0', position=(-0.7, 0.4), scale=2, origin=(0,0), color=color.white)
        if hasattr(self, '_over_text'):
            self._over_text.enabled = False
        else:
            self._over_text = Text(text='GAME OVER\nPress R to restart', position=(0, 0), scale=2, origin=(0,0), color=color.white, enabled=False)
        if hasattr(self, '_win_text'):
            self._win_text.enabled = False
        else:
            self._win_text = Text(text='YOU WIN!\nPress R to restart', position=(0, 0), scale=2, origin=(0,0), color=color.white, enabled=False)

    def spawn_food(self):
        free = [(x, z) for x in range(BOARD_WIDTH) for z in range(BOARD_HEIGHT)
                if (x, z) not in self.snake]
        if not free:
            self.food_pos = None
            self.won = True
            return
        self.food_pos = random.choice(free)
        self._food_entity = Entity(
            model='cube',
            position=(self.food_pos[0] - BOARD_WIDTH/2 + 0.5, -0.2,
                      self.food_pos[1] - BOARD_HEIGHT/2 + 0.5),
            color=color.red,
            scale=(CELL_SIZE, CELL_SIZE, CELL_SIZE),
            enabled=False,
        )

    def _update_snake_visuals(self):
        for e in self._snake_entities:
            e.enabled = False
        for i, (x, z) in enumerate(self.snake):
            e = self._snake_entities[i]
            e.position = (x - BOARD_WIDTH/2 + 0.5, 0.5, z - BOARD_HEIGHT/2 + 0.5)
            e.enabled = True
            if i == 0:
                e.color = color.yellow
            else:
                e.color = color.lime

    def _update_board_visuals(self):
        for e in self._board_entities:
            x = int(e.position.x + BOARD_WIDTH/2 - 0.5)
            z = int(e.position.z + BOARD_HEIGHT/2 - 0.5)
            e.enabled = (x, z) not in self.snake
            if (x, z) == self.food_pos:
                e.color = color.rgb(200, 200, 200)
            else:
                e.color = color.rgb(40, 40, 50)

    def step(self):
        if self.game_over or self.won:
            return
        d = self.pending_direction or self.direction
        # prevent 180 turn
        nx, nz = self.snake[0][0] + d[0], self.snake[0][1] + d[1]
        # clamp to board
        if not (0 <= nx < BOARD_WIDTH and 0 <= nz < BOARD_HEIGHT):
            self.game_over = True
            self._show_game_over()
            return
        if (nx, nz) in self.snake:
            self.game_over = True
            self._show_game_over()
            return
        self.snake.insert(0, (nx, nz))
        if (nx, nz) == self.food_pos:
            self.score += 1
            self.speed = min(20.0, 6.0 + self.score * 0.15)
            self.spawn_food()
        else:
            self.snake.pop()
        self._update_snake_visuals()
        self._update_board_visuals()
        if self.won:
            self._show_win()

    def _show_game_over(self):
        self.game_over = True
        self._over_text.enabled = True
        self._win_text.enabled = False
        self._score_text.text = str(self.score)

    def _show_win(self):
        self.won = True
        self._over_text.enabled = False
        self._win_text.enabled = True
        self._score_text.text = str(self.score)

    def handle_input(self):
        if self.game_over or self.won:
            if held_keys.get('r') or held_keys.get('space'):
                self.reset()
            return
        d = None
        if 'w' in held_keys or 'up' in held_keys:
            d = (0, 1)
        elif 's' in held_keys or 'down' in held_keys:
            d = (0, -1)
        elif 'a' in held_keys or 'left' in held_keys:
            d = (-1, 0)
        elif 'd' in held_keys or 'right' in held_keys:
            d = (1, 0)
        if d:
            dx, dz = d
            cx, cz = self.snake[0]
            # prevent reverse
            if (dx, dz) != (-self.direction[0], -self.direction[1]):
                self.pending_direction = d
        # update direction immediately if no pending
        if not self.pending_direction:
            self.direction = d if d else self.direction

game = SnakeGame()

def update():
    if held_keys.get('r') or held_keys.get('space'):
        # only restart if game over/won; otherwise ignore
        if game.game_over or game.won:
            game.reset()
    if not game.game_over and not game.won:
        game.step()
        game._update_board_visuals()
    # update snake visuals each frame for responsiveness
    if not game.game_over and not game.won:
        game._update_snake_visuals()

# Camera: top-down angled view
camera.position = (0, 4, 0)
camera.look_at((0, 0, 0))
camera.fov = 60

# Input handlers (arrow keys / WASD)
def update():
    if held_keys.get('r') or held_keys.get('space'):
        if game.game_over or game.won:
            game.reset()
    if game.game_over or game.won:
        return
    d = None
    if 'w' in held_keys or 'up' in held_keys:
        d = (0, 1)
    elif 's' in held_keys or 'down' in held_keys:
        d = (0, -1)
    elif 'a' in held_keys or 'left' in held_keys:
        d = (-1, 0)
    elif 'd' in held_keys or 'right' in held_keys:
        d = (1, 0)
    if d:
        dx, dz = d
        cx, cz = game.snake[0]
        if (dx, dz) != (-game.direction[0], -game.direction[1]):
            game.pending_direction = d
    if not game.pending_direction:
        game.direction = d if d else game.direction
    game.step()
    game._update_board_visuals()
    game._update_snake_visuals()

# Fix: define update once
def _update():
    if held_keys.get('r') or held_keys.get('space'):
        if game.game_over or game.won:
            game.reset()
    if game.game_over or game.won:
        return
    d = None
    if 'w' in held_keys or 'up' in held_keys:
        d = (0, 1)
    elif 's' in held_keys or 'down' in held_keys:
        d = (0, -1)
    elif 'a' in held_keys or 'left' in held_keys:
        d = (-1, 0)
    elif 'd' in held_keys or 'right' in held_keys:
        d = (1, 0)
    if d:
        dx, dz = d
        cx, cz = game.snake[0]
        if (dx, dz) != (-game.direction[0], -game.direction[1]):
            game.pending_direction = d
    if not game.pending_direction:
        game.direction = d if d else game.direction
    game.step()
    game._update_board_visuals()
    game._update_snake_visuals()

app = Ursina()
# Reassign update
import ursina
ursina.update = _update

# Override Ursina's default update to ours
Ursina.update = _update

# Set up a simple background sky
Sky()

# Initial build
game.build_board()
game.build_snake()
game.build_ui()
game._update_board_visuals()
game._update_snake_visuals()

app.run()
