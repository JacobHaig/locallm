from ursina import *
import random

GRID_SIZE = 20
CELL = 1.0

KEY_TO_DIR = {
    'up arrow':   (0, 1),  'w': (0, 1),
    'down arrow': (0, -1), 's': (0, -1),
    'left arrow': (-1, 0), 'a': (-1, 0),
    'right arrow': (1, 0), 'd': (1, 0),
}


def world_pos(cell):
    return Vec3((cell[0] - GRID_SIZE / 2 + 0.5) * CELL, 0.5,
                (cell[1] - GRID_SIZE / 2 + 0.5) * CELL)


class SnakeGame(App):
    def __init__(self):
        super().__init__()
        window.title = '3D Snake'
        window.exit_button.visible = False
        window.fps_counter.enabled = False

        # camera looking down at an angle at the board
        camera.position = (0, 22, -14)
        camera.rotation = (52, 0, 0)

        self.build_board()

        self.score_text = Text(text='Score: 0', position=(-0.85, 0.45),
                               scale=1.6, color=color.white)
        Text(text='Arrows / WASD to steer   |   R to restart',
             position=(-0.85, 0.39), scale=1.0, color=color.gray)

        self.snake_entities = []
        self.food_entity = None
        self.food_cell = None
        self.game_over_text = None
        self.pending = None
        self.alive = True
        self.direction = (0, 1)
        self.score = 0

        self.reset()

    def build_board(self):
        Entity(model='plane', scale=(GRID_SIZE, 1, GRID_SIZE),
               texture='white_cube', texture_scale=(GRID_SIZE, GRID_SIZE),
               color=color.dark_gray, position=(0, 0, 0))
        w = GRID_SIZE
        Entity(model='cube', scale=(w + 0.8, 1, 0.4), color=color.gray,
               position=(0, 0.5, -w / 2 - 0.2))
        Entity(model='cube', scale=(w + 0.8, 1, 0.4), color=color.gray,
               position=(0, 0.5, w / 2 + 0.2))
        Entity(model='cube', scale=(0.4, 1, w + 0.8), color=color.gray,
               position=(-w / 2 - 0.2, 0.5, 0))
        Entity(model='cube', scale=(0.4, 1, w + 0.8), color=color.gray,
               position=(w / 2 + 0.2, 0.5, 0))

    # ---------- game state ----------

    def reset(self):
        if self.game_over_text:
            destroy(self.game_over_text)
            self.game_over_text = None
        if self.food_entity:
            destroy(self.food_entity)
            self.food_entity = None
        for ent in self.snake_entities:
            destroy(ent)
        self.snake_entities.clear()

        self.alive = True
        self.score = 0
        self.score_text.text = 'Score: 0'
        self.direction = (0, 1)
        self.pending = None

        cx = GRID_SIZE // 2
        self.snake = [(cx, 8), (cx, 7), (cx, 6)]  # head first, moving +y

        self.spawn_food()
        self.sync_segments()
        invoke(self.step, self.interval())

    def interval(self):
        # speed gradually increases with score
        return max(0.065, 0.20 - self.score * 0.006)

    def spawn_food(self):
        occupied = set(self.snake)
        free = [(x, y) for x in range(GRID_SIZE) for y in range(GRID_SIZE)
                if (x, y) not in occupied]
        if not free:
            self.game_over('YOU WIN!\nPress R to restart')
            return
        self.food_cell = random.choice(free)
        if self.food_entity:
            destroy(self.food_entity)
        self.food_entity = Entity(model='cube', scale=0.8, color=color.red,
                                  position=world_pos(self.food_cell))

    # ---------- game loop ----------

    def step(self):
        if not self.alive:
            return

        # apply queued turn (never allow reversing into itself)
        if self.pending:
            last = self.pending
            if (self.direction[0] + last[0], self.direction[1] + last[1]) != (0, 0):
                self.direction = last
            self.pending = None

        hx, hy = self.snake[0]
        head = (hx + self.direction[0], hy + self.direction[1])

        # wall collision
        if not (0 <= head[0] < GRID_SIZE and 0 <= head[1] < GRID_SIZE):
            self.game_over('GAME OVER\nPress R to restart')
            return

        eating = (head == self.food_cell)
        # the tail cell frees up this step unless we grow
        body = self.snake if eating else self.snake[:-1]
        if head in body:
            self.game_over('GAME OVER\nPress R to restart')
            return

        self.snake.insert(0, head)
        if eating:
            self.score += 1
            self.score_text.text = f'Score: {self.score}'
            self.spawn_food()
        else:
            self.snake.pop()

        self.sync_segments()
        invoke(self.step, self.interval())

    def sync_segments(self):
        while len(self.snake_entities) < len(self.snake):
            self.snake_entities.append(Entity(model='cube', scale=0.9))
        while len(self.snake_entities) > len(self.snake):
            destroy(self.snake_entities.pop())
        for i, (ent, cell) in enumerate(zip(self.snake_entities, self.snake)):
            ent.position = world_pos(cell)
            ent.color = color.lime if i == 0 else color.green

    def game_over(self, message):
        self.alive = False
        for ent in self.snake_entities:
            ent.color = color.red
        self.game_over_text = Text(text=message, origin=(0, 0), position=(0, 0),
                                   scale=2.2, color=color.red)

    # ---------- input ----------

    def on_key_press(self, key, modifiers):
        if key == 'r' and not self.alive:
            self.reset()
            return
        if self.alive and key in KEY_TO_DIR:
            d = KEY_TO_DIR[key]
            last = self.pending or self.direction
            if (d[0] + last[0], d[1] + last[1]) != (0, 0):
                self.pending = d

    def update(self):
        time.dt = time.dt
        if self.food_entity:
            self.food_entity.rotation_y += 90 * time.dt
            self.food_entity.position.y = 0.5 + abs(sin(time.time() * 4)) * 0.25


if __name__ == '__main__':
    app = SnakeGame()
    app.run()
