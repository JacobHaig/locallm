from ursina import *
import random

GRID_SIZE = 20
BASE_INTERVAL = 0.25
MIN_INTERVAL = 0.07
SPEEDUP_PER_FOOD = 0.008

BODY_COLOR = color.rgb(60, 200, 60)
HEAD_COLOR = color.rgb(140, 255, 140)


def world(cell):
    return Vec3(cell[0] - (GRID_SIZE - 1) / 2, 0.5, cell[1] - (GRID_SIZE - 1) / 2)


class SnakeGame(Entity):
    def __init__(self):
        super().__init__()
        self.build_board()
        self.score_text = Text(text='Score: 0', position=(-0.85, 0.45),
                               scale=1.5, color=color.white)
        self.game_over_text = None
        self.init_game()

    def build_board(self):
        Entity(model='plane', scale=(GRID_SIZE, 1, GRID_SIZE),
               color=color.rgb(35, 95, 45), double_sided=True)
        line_color = color.rgb(25, 75, 35)
        for i in range(GRID_SIZE + 1):
            off = i - GRID_SIZE / 2
            Entity(model='cube', scale=(GRID_SIZE, 0.01, 0.03),
                   position=(0, 0.011, off), color=line_color)
            Entity(model='cube', scale=(0.03, 0.01, GRID_SIZE),
                   position=(off, 0.011, 0), color=line_color)
        wall_color = color.rgb(110, 80, 55)
        outer = GRID_SIZE / 2 + 0.5
        Entity(model='cube', scale=(GRID_SIZE + 2, 1, 1),
               position=(0, 0.5, -outer), color=wall_color)
        Entity(model='cube', scale=(GRID_SIZE + 2, 1, 1),
               position=(0, 0.5, outer), color=wall_color)
        Entity(model='cube', scale=(1, 1, GRID_SIZE + 2),
               position=(-outer, 0.5, 0), color=wall_color)
        Entity(model='cube', scale=(1, 1, GRID_SIZE + 2),
               position=(outer, 0.5, 0), color=wall_color)

    def init_game(self):
        self.direction = Vec2(1, 0)
        self.pending_direction = None
        self.score = 0
        self.interval = BASE_INTERVAL
        self.timer = self.interval
        self.game_over = False
        self.positions = []
        self.snake_entities = []

        cx, cy = GRID_SIZE // 2, GRID_SIZE // 2
        for i in range(3):
            cell = (cx - i, cy)
            self.positions.append(cell)
            self.snake_entities.append(Entity(
                model='cube', scale=0.95, position=world(cell),
                color=HEAD_COLOR if i == 0 else BODY_COLOR))

        self.food = Entity(model='cube', scale=0.8,
                           position=world((0, 0)), color=color.red)
        self.food_cell = None
        self.spawn_food()
        self.score_text.text = 'Score: 0'

    def spawn_food(self):
        occupied = set(self.positions)
        free = [(x, y) for x in range(GRID_SIZE) for y in range(GRID_SIZE)
                if (x, y) not in occupied]
        if not free:
            self.end_game()
            return
        cell = random.choice(free)
        self.food_cell = cell
        self.food.position = world(cell)

    def step(self):
        if self.pending_direction:
            self.direction = self.pending_direction
            self.pending_direction = None

        hx, hy = self.positions[0]
        new_head = (hx + int(self.direction.x), hy + int(self.direction.y))
        eating = (new_head == self.food_cell)

        occupied = set(self.positions) if eating else set(self.positions[:-1])
        if (new_head[0] < 0 or new_head[0] >= GRID_SIZE or
                new_head[1] < 0 or new_head[1] >= GRID_SIZE or
                new_head in occupied):
            self.end_game()
            return

        old_head = self.snake_entities[0]
        old_tail = self.snake_entities[-1]
        old_head.color = BODY_COLOR
        old_tail.position = world(new_head)
        old_tail.color = HEAD_COLOR
        self.snake_entities.pop()
        self.snake_entities.insert(0, old_tail)
        self.positions.insert(0, new_head)

        if eating:
            self.score += 1
            self.score_text.text = f'Score: {self.score}'
            self.interval = max(MIN_INTERVAL,
                                BASE_INTERVAL - self.score * SPEEDUP_PER_FOOD)
            grow = Entity(model='cube', scale=0.95, position=world((hx, hy)),
                          color=BODY_COLOR)
            self.snake_entities.append(grow)
            self.positions.append((hx, hy))
            self.spawn_food()

    def end_game(self):
        self.game_over = True
        self.game_over_text = Text(
            text=f'GAME OVER\nScore: {self.score}\n\nPress R to restart',
            origin=(0, 0), scale=2, color=color.yellow)

    def restart(self):
        destroy(self.snake_entities)
        destroy(self.food)
        if self.game_over_text:
            destroy(self.game_over_text)
            self.game_over_text = None
        self.init_game()

    def update(self):
        if self.food:
            self.food.rotation_y += time.dt * 120
            self.food.y = 0.5 + sin(time.time() * 4) * 0.15
        if self.game_over:
            return
        self.timer -= time.dt
        if self.timer <= 0:
            self.timer += self.interval
            self.step()


DIR_KEYS = {
    'w': Vec2(0, 1), 'up': Vec2(0, 1), 'up arrow': Vec2(0, 1),
    's': Vec2(0, -1), 'down': Vec2(0, -1), 'down arrow': Vec2(0, -1),
    'a': Vec2(-1, 0), 'left': Vec2(-1, 0), 'left arrow': Vec2(-1, 0),
    'd': Vec2(1, 0), 'right': Vec2(1, 0), 'right arrow': Vec2(1, 0),
}


def key_down(key):
    if game.game_over:
        if key == 'r':
            game.restart()
        return
    new_dir = DIR_KEYS.get(key)
    if new_dir and new_dir != -game.direction:
        game.pending_direction = new_dir


def main():
    global app, game
    app = Ursina()
    window.title = '3D Snake'
    window.exit_button.visible = False
    scene.background_color = color.rgb(20, 20, 45)
    camera.position = (0, 22, -18)
    camera.look_at(Vec3(0, 0, 0))
    DirectionalLight(y=-1, z=-1, shadows=True)
    game = SnakeGame()
    app.run()


if __name__ == '__main__':
    main()
