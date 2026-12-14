from ursina import *
import random

GRID_SIZE = 20
START_INTERVAL = 0.25
MIN_INTERVAL = 0.07


def world_pos(cell):
    gx, gy = cell
    return Vec3(gx - (GRID_SIZE - 1) / 2, 0.5, gy - (GRID_SIZE - 1) / 2)


class SnakeGame(App):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        window.title = '3D Snake'
        window.color = color.rgb(20, 20, 30)
        camera.position = (0, 24, 20)
        camera.rotation = (50, 0, 0)
        DirectionalLight(y=50, shadows=True)
        AmbientLight(color=color.rgb(80, 80, 100))
        self.build_board()
        self.score_text = Text(text='Score: 0', position=(0, 0.92, 0),
                               origin=(0, 0), scale=1.4, color=color.white)
        self.game_over_text = Text(text='', position=(0, 0, 0),
                                   origin=(0, 0), scale=2, color=color.red)
        self.food = Entity(model='cube', scale=0.8, color=color.red)
        self.snake_entities = []
        self.reset_game()

    def build_board(self):
        half = GRID_SIZE / 2
        Entity(model='cube', scale=(GRID_SIZE + 2, 1, GRID_SIZE + 2),
               y=-0.5, color=color.rgb(35, 95, 45))
        wall_color = color.rgb(90, 90, 110)
        walls = [
            ((0, 0.5, -half - 0.5), (GRID_SIZE + 2, 1, 1)),
            ((0, 0.5, half + 0.5), (GRID_SIZE + 2, 1, 1)),
            ((-half - 0.5, 0.5, 0), (1, 1, GRID_SIZE + 2)),
            ((half + 0.5, 0.5, 0), (1, 1, GRID_SIZE + 2)),
        ]
        for pos, scale in walls:
            Entity(model='cube', position=pos, scale=scale, color=wall_color)

    def reset_game(self):
        for e in self.snake_entities:
            destroy(e)
        self.snake_entities = []
        mid = GRID_SIZE // 2
        self.snake = [(mid, mid), (mid - 1, mid), (mid - 2, mid)]
        self.direction = (1, 0)
        self.next_direction = (1, 0)
        self.score = 0
        self.score_text.text = 'Score: 0'
        self.game_over = False
        self.game_over_text.text = ''
        self.move_timer = 0.0
        for i, cell in enumerate(self.snake):
            e = Entity(model='cube', scale=0.9,
                       color=color.lime if i == 0 else color.green,
                       position=world_pos(cell))
            self.snake_entities.append(e)
        self.spawn_food()

    def spawn_food(self):
        occupied = set(self.snake)
        free = [(x, y) for x in range(GRID_SIZE) for y in range(GRID_SIZE)
                if (x, y) not in occupied]
        if not free:
            self.end_game('YOU WIN!')
            return
        cell = random.choice(free)
        self.food_cell = cell
        self.food.position = world_pos(cell)

    def end_game(self, message):
        self.game_over = True
        self.game_over_text.text = message + '\nPress R to restart'
        self.game_over_text.color = color.red

    def on_key_press(self, key, modifiers):
        if key in ('r', 'R') and self.game_over:
            self.reset_game()
            return
        if self.game_over:
            return
        candidates = {
            'w': (0, -1), 'up arrow': (0, -1),
            's': (0, 1), 'down arrow': (0, 1),
            'a': (-1, 0), 'left arrow': (-1, 0),
            'd': (1, 0), 'right arrow': (1, 0),
        }
        if key in candidates:
            new_dir = candidates[key]
            if (new_dir[0] != -self.direction[0] or
                    new_dir[1] != -self.direction[1]):
                self.next_direction = new_dir

    def current_interval(self):
        return max(MIN_INTERVAL, START_INTERVAL - self.score * 0.005)

    def update(self):
        if self.game_over:
            return
        self.move_timer += time.dt
        if self.move_timer >= self.current_interval():
            self.move_timer = 0.0
            self.step()

    def step(self):
        self.direction = self.next_direction
        dx, dy = self.direction
        hx, hy = self.snake[0]
        new_head = (hx + dx, hy + dy)

        nx, ny = new_head
        hit_wall = not (0 <= nx < GRID_SIZE and 0 <= ny < GRID_SIZE)
        hit_self = new_head in self.snake[:-1]  # tail cell will move away
        if hit_wall or hit_self:
            self.end_game('GAME OVER')
            return

        self.snake.insert(0, new_head)
        if new_head == self.food_cell:
            self.score += 1
            self.score_text.text = 'Score: %d' % self.score
            self.spawn_food()
            new_e = Entity(model='cube', scale=0.9, color=color.green,
                           position=world_pos(self.snake[-1]))
            self.snake_entities.append(new_e)
        else:
            self.snake.pop()

        for e, cell in zip(self.snake_entities, self.snake):
            e.world_position = world_pos(cell)


def main():
    app = Ursina()
    SnakeGame()
    app.run()


if __name__ == '__main__':
    main()
