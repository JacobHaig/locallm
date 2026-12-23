from ursina import *
import random

GRID = 20
CENTER = (GRID - 1) / 2.0

DIRS = {
    'up arrow':    (0, 1),
    'w':           (0, 1),
    'down arrow':  (0, -1),
    's':           (0, -1),
    'left arrow':  (-1, 0),
    'a':           (-1, 0),
    'right arrow': (1, 0),
    'd':           (1, 0),
}


def cell_to_world(gx, gz):
    return Vec3(gx - CENTER, 0.5, gz - CENTER)


class SnakeGame:
    def __init__(self):
        self.build_board()
        self.score_text = Text(text='Score: 0', parent=camera,
                               position=(-0.85, 0.45), scale=1.6, color=color.white)
        self.game_over_text = Text(text='', parent=camera, origin=(0, 0),
                                   position=(0, 0.05), scale=3, color=color.red)
        self.reset()

    def build_board(self):
        Entity(model='cube', scale=(GRID + 4, 0.2, GRID + 4),
               position=(0, -0.15, 0), color=color.gray)
        Entity(model='cube', scale=(GRID, 0.02, GRID),
               position=(0, 0.0, 0), color=color.dark_gray)
        for i in range(1, GRID):
            p = i - CENTER - 0.5
            Entity(model='cube', scale=(0.04, 0.03, GRID),
                   position=(p, 0.02, 0), color=color.gray)
            Entity(model='cube', scale=(GRID, 0.03, 0.04),
                   position=(0, 0.02, p), color=color.gray)

    def reset(self):
        for e in self.snake_entities:
            destroy(e)
        if self.food is not None:
            destroy(self.food)
        self.snake_entities = []
        self.food = None

        self.score = 0
        self.score_text.text = 'Score: 0'
        self.game_over_text.text = ''
        self.alive = True
        self.direction = (0, 1)
        self.next_direction = (0, 1)
        self.timer = 0

        start = GRID // 2
        self.snake = [(start, start + 1), (start, start), (start, start - 1)]
        for i, (gx, gz) in enumerate(self.snake):
            e = Entity(model='cube', scale=0.9,
                       color=color.lime if i == 0 else color.green)
            e.position = cell_to_world(gx, gz)
            self.snake_entities.append(e)

        self.spawn_food()

    def spawn_food(self):
        free = [(x, z) for x in range(GRID) for z in range(GRID)
                if (x, z) not in self.snake]
        if not free:
            self.game_over_text.text = 'You Win!\nPress R to restart'
            self.alive = False
            return
        gx, gz = random.choice(free)
        self.food_pos = (gx, gz)
        self.food = Entity(model='cube', scale=0.8, color=color.red)
        self.food.position = cell_to_world(gx, gz)

    def interval(self):
        return max(0.08, 0.25 - self.score * 0.006)

    def game_over(self):
        self.alive = False
        self.game_over_text.text = 'Game Over!\nPress R to restart'

    def update(self):
        if self.food is not None:
            self.food.rotation_y += time.dt * 90

        if not self.alive:
            if 'r' in held_keys:
                self.reset()
            return

        for key, d in DIRS.items():
            if key in held_keys:
                if (d[0], d[1]) != (-self.direction[0], -self.direction[1]):
                    self.next_direction = d
                    break

        self.timer += time.dt
        if self.timer >= self.interval():
            self.timer = 0
            self.step()

    def step(self):
        self.direction = self.next_direction
        hx, hz = self.snake[0]
        nx, nz = hx + self.direction[0], hz + self.direction[1]

        if not (0 <= nx < GRID and 0 <= nz < GRID):
            self.game_over()
            return

        ate = (nx, nz) == self.food_pos
        body = self.snake if ate else self.snake[:-1]
        if (nx, nz) in body:
            self.game_over()
            return

        self.snake.insert(0, (nx, nz))
        if ate:
            self.score += 1
            self.score_text.text = f'Score: {self.score}'
            e = Entity(model='cube', scale=0.9, color=color.green)
            e.position = cell_to_world(*self.snake[-1])
            self.snake_entities.append(e)
            self.spawn_food()
        else:
            self.snake.pop()

        for i, (gx, gz) in enumerate(self.snake):
            self.snake_entities[i].position = cell_to_world(gx, gz)


def main():
    window.title = '3D Snake'
    window.exit_button.visible = False
    window.fps_counter.enabled = False

    camera.position = (0, 20, -16)
    camera.rotation = (51, 0, 0)

    SnakeGame()
    app.run()


if __name__ == '__main__':
    main()
