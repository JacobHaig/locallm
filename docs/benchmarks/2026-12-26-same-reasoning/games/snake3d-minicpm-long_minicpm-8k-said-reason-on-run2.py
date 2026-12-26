from ursina import *
from collections import deque
import random
import time

SIZE = 20
CELL_SIZE = 1
START = Vec2(0, 0)
INITIAL_SNAKE = [Vec2(0, 0), Vec2(1, 0), Vec2(2, 0)]  # head first
DIRS = {
    'up': Vec2(0, 1),
    'down': Vec2(0, -1),
    'left': Vec2(-1, 0),
    'right': Vec2(1, 0)
}

class SnakeGame:
    def __init__(self):
        self.reset()
        self.build_board()
        self.build_ui()
        self.build_snake()

    def reset(self):
        self.score = 0
        self.direction = Vec2(1, 0)
        self.game_over = False
        self.snake = deque(INITIAL_SNAKE)
        self.food_pos = None
        self.spawn_food()
        self.move_interval = 0.1
        self.last_move = time.time()
        self.snake_entities = []

    def build_board(self):
        if hasattr(self, 'board'):
            self.board.destroy()
        self.board = Grid(width=SIZE, height=SIZE, cell_size=CELL_SIZE,
                          color=color.light_gray, texture=None, texture_scale=(SIZE, SIZE))
        self.board.position = (0, 0, 0)

    def build_ui(self):
        self.score_text = Text(text='Score: 0', position=(-0.7, 0.5), scale=2,
                              color=color.white, origin=('left', 'center'))
        self.game_over_text = Text(text='GAME OVER', position=(0, 0), scale=3,
                                   color=color.red, origin=('center', 'center'))
        self.game_over_text.enabled = False
        self.hint_text = Text(text='Arrow keys/WASD to move, R to restart',
                              position=(0, -0.7), scale=1, color=color.gray,
                              origin=('center', 'bottom'))

    def spawn_food(self):
        free_cells = []
        for x in range(-SIZE // 2, SIZE // 2):
            for z in range(-SIZE // 2, SIZE // 2):
                pos = Vec2(x, z)
                if pos not in self.snake:
                    free_cells.append(pos)
        if not free_cells:
            self.game_over = True
            self.game_over_text.enabled = True
            return
        self.food_pos = random.choice(free_cells)
        if self.food_entity:
            self.food_entity.destroy()
        self.food_entity = Entity(model='cube', scale=0.9, color=color.red,
                                  emission=0.5, position=self.food_pos, collider='box')

    def build_snake(self):
        if hasattr(self, 'snake_entities'):
            for e in self.snake_entities:
                e.destroy()
        self.snake_entities = []
        for pos in self.snake:
            e = Entity(model='cube', scale=0.9, color=color.lime, position=pos, collider='box')
            self.snake_entities.append(e)

    def update(self):
        if self.game_over:
            return
        now = time.time()
        if now - self.last_move < self.move_interval:
            return
        self.last_move = now
        self.move_snake()

    def move_snake(self):
        head = self.snake[0]
        new_head = head + self.direction
        # Wall collision
        if abs(new_head.x) > SIZE / 2 - 0.5 or abs(new_head.z) > SIZE / 2 - 0.5:
            self.game_over = True
            self.game_over_text.enabled = True
            return
        # Food
        grow = False
        if self.food_pos and new_head == self.food_pos:
            grow = True
        # Self collision
        if grow:
            if new_head in self.snake:
                self.game_over = True
                self.game_over_text.enabled = True
                return
        else:
            if new_head in self.snake[:-1]:
                self.game_over = True
                self.game_over_text.enabled = True
                return
        # Insert new head
        self.snake.appendleft(new_head)
        # Remove tail if not growing
        if not grow:
            self.snake.pop()
            if self.snake_entities:
                tail_entity = self.snake_entities.pop()
                tail_entity.destroy()
        # Add new head entity
        new_entity = Entity(model='cube', scale=0.9, color=color.lime,
                            position=new_head, collider='box')
        self.snake_entities.insert(0, new_entity)
        # Update score and food
        if grow:
            self.score += 1
            self.score_text.text = f'Score: {self.score}'
            self.spawn_food()
            # Slightly decrease move interval as score increases
            self.move_interval = max(0.03, 0.12 - min(self.score, 40) * 0.00175)

def input(key):
    game = input.game
    if key == 'r' or key == 'R':
        game.reset()
        game.build_board()
        game.build_snake()
        return
    if game.game_over:
        return
    new_dir = None
    if key in ('left', 'a'):
        new_dir = Vec2(-1, 0)
    elif key in ('right', 'd'):
        new_dir = Vec2(1, 0)
    elif key in ('up', 'w'):
        new_dir = Vec2(0, 1)
    elif key in ('down', 's'):
        new_dir = Vec2(0, -1)
    if new_dir and new_dir != -game.direction:
        game.direction = new_dir

if __name__ == '__main__':
    input.game = SnakeGame()
    app = Ursina()
    # Camera angle
    camera.look_at((0, 0, 0), offset=(18, 18, 18))
    # Background color
    window.color = color.rgb(40, 50, 60)
    # Run
    app.run()
