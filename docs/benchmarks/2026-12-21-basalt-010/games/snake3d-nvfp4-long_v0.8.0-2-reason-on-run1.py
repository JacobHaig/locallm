from ursina import *
import random

GRID = 20


def wpos(cell):
    """Convert grid cell (x, z) to world position."""
    return Vec3(cell[0] - GRID / 2 + 0.5, 0.5, cell[1] - GRID / 2 + 0.5)


class SnakeGame(Entity):
    def __init__(self):
        super().__init__()

        # Board floor
        Entity(model='plane', scale=(GRID, 1, GRID), y=0,
               texture='white_cube', texture_scale=(GRID, GRID),
               color=color.rgb(70, 150, 70), double_sided=True)

        # Walls around the board
        wall_color = color.rgb(100, 70, 45)
        walls = [
            ((0, 0.5, -GRID / 2 - 0.5), (GRID + 2, 1, 1)),
            ((0, 0.5,  GRID / 2 + 0.5), (GRID + 2, 1, 1)),
            ((-GRID / 2 - 0.5, 0.5, 0), (1, 1, GRID)),
            (( GRID / 2 + 0.5, 0.5, 0), (1, 1, GRID)),
        ]
        for pos, scale in walls:
            Entity(model='cube', position=pos, scale=scale, color=wall_color)

        # UI
        self.score_text = Text(text='', position=(0, 0.45, 0), origin=(0, 0),
                               scale=1.5, camera_ui=True, color=color.white)
        self.over_text = Text(text='', position=(0, 0.5, 0), origin=(0, 0),
                              scale=2.2, camera_ui=True, color=color.red)

        # Food
        self.food = Entity(model='cube', scale=0.8, color=color.red)

        self.reset()

    def reset(self):
        # Clear old snake segments
        for e in getattr(self, 'snake_entities', []):
            if e is not None:
                destroy(e)

        self.game_over = False
        self.over_text.text = ''

        mid = GRID // 2
        self.cells = [(mid - 1, mid), (mid - 2, mid), (mid - 3, mid)]
        self.direction = Vec3(1, 0, 0)
        self.pending = self.direction
        self.score = 0
        self.move_timer = 0.0
        self.interval = 0.22
        self.snake_entities = []

        for c in self.cells:
            e = Entity(model='cube', scale=0.9, position=wpos(c), color=color.lime)
            self.snake_entities.append(e)

        self.spawn_food()
        self.update_score()

    def spawn_food(self):
        free = [(x, z) for x in range(GRID) for z in range(GRID)
                if (x, z) not in self.cells]
        if not free:
            self.end_game()
            return
        self.food_cell = random.choice(free)
        self.food.position = wpos(self.food_cell)

    def update_score(self):
        self.score_text.text = f'Score: {self.score}'

    def end_game(self):
        self.game_over = True
        self.over_text.text = 'GAME OVER\nPress R to restart'

    def input(self, key):
        if key == 'r':
            self.reset()

    def get_input_direction(self):
        if held_keys['right arrow'] or held_keys['d']:
            return Vec3(1, 0, 0)
        if held_keys['left arrow'] or held_keys['a']:
            return Vec3(-1, 0, 0)
        if held_keys['up arrow'] or held_keys['w']:
            return Vec3(0, 0, 1)
        if held_keys['down arrow'] or held_keys['s']:
            return Vec3(0, 0, -1)
        return self.direction

    def step(self):
        head = self.cells[0]
        nh = (head[0] + int(self.direction.x), head[1] + int(self.direction.z))

        # Wall collision
        if not (0 <= nh[0] < GRID and 0 <= nh[1] < GRID):
            self.end_game()
            return

        grew = (nh == self.food_cell)

        # Self collision (tail frees up if not growing)
        body = self.cells if grew else self.cells[:-1]
        if nh in body:
            self.end_game()
            return

        # Add new head
        self.cells.insert(0, nh)
        e = Entity(model='cube', scale=0.9, position=wpos(nh), color=color.lime)
        self.snake_entities.insert(0, e)

        if grew:
            self.score += 1
            self.interval = max(0.07, 0.22 - self.score * 0.007)
            self.spawn_food()
            self.update_score()
        else:
            old_cell = self.cells.pop()
            destroy(self.snake_entities.pop())

    def update(self):
        self.food.rotation_y += time.dt * 90

        if self.game_over:
            return

        new_dir = self.get_input_direction()
        # Prevent reversing directly into yourself
        if new_dir.x != -self.direction.x or new_dir.z != -self.direction.z:
            self.pending = new_dir
        self.direction = self.pending

        self.move_timer += time.dt
        if self.move_timer >= self.interval:
            self.move_timer = 0.0
            self.step()


app = Ursina()
window.title = '3D Snake'
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (0, 17, -15)
camera.rotation_x = 52

SnakeGame()

app.run()
