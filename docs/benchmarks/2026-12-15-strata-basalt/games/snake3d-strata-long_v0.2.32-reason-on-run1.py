from ursina import *
import random

GRID = 20

app = Ursina()
window.title = '3D Snake'
window.fps_counter.enabled = False
window.exit_button.visible = False

scene.background.color = color.rgb(25, 25, 40)

# Camera looking down at the board from an angle
camera.position = (9.5, 28, 36)
camera.look_at(Vec3(9.5, 0, 9.5))

# Board (checkerboard floor)
Entity(model='plane', scale=(GRID, 1, GRID), position=(9.5, 0, 9.5),
       texture='checkerboard', texture_scale=(GRID, GRID), color=color.dark_gray)

# Walls
wall_color = color.rgb(90, 60, 60)
Entity(model='cube', position=(9.5, 0.5, -1), scale=(GRID + 2, 1, 1), color=wall_color)
Entity(model='cube', position=(9.5, 0.5, GRID), scale=(GRID + 2, 1, 1), color=wall_color)
Entity(model='cube', position=(-1, 0.5, 9.5), scale=(1, 1, GRID + 2), color=wall_color)
Entity(model='cube', position=(GRID, 0.5, 9.5), scale=(1, 1, GRID + 2), color=wall_color)

# UI
score_text = Text(text='Score: 0', position=(-0.85, 0.45), origin=(0, 0), scale=1.5, color=color.white)
controls_text = Text(text='WASD / Arrow keys to steer  |  R to restart',
                     position=(-0.85, -0.45), origin=(0, 0), scale=0.9, color=color.light_gray)
game_over_text = Text(text='GAME OVER\nPress R to restart', position=(0, 0), origin=(0, 0),
                      scale=2.5, color=color.red)
game_over_text.enabled = False


def cell_to_pos(gx, gz):
    return Vec3(gx, 0.5, gz)


class Game(Entity):
    def __init__(self):
        super().__init__()
        self.snake = []
        self.food = Entity(model='cube', scale=0.8, color=color.red)
        self.food_pos = (0, 0)
        self.move_timer = 0.0
        self.restart_game()

    def restart_game(self):
        for s in self.snake:
            destroy(s)
        self.snake = []
        self.score = 0
        self.interval = 0.25          # seconds per step
        self.move_timer = 0.0
        self.direction = (0, -1)      # (dx, dz), moving away from camera
        self.next_dir = self.direction
        self.game_over = False
        score_text.text = 'Score: 0'
        game_over_text.enabled = False
        for i in range(3):
            self.snake.append(Entity(model='cube', position=cell_to_pos(10, 10 - i), color=color.green))
        self.spawn_food()

    def spawn_food(self):
        occupied = {(int(s.x), int(s.z)) for s in self.snake}
        free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in occupied]
        if not free:
            self.food.position = (0, -100, 0)  # board full, nowhere to spawn
            return
        self.food_pos = random.choice(free)
        self.food.position = cell_to_pos(*self.food_pos)

    def update(self):
        if self.game_over:
            if held_keys['r']:
                self.restart_game()
            return

        # Steering input
        nd = self.direction
        if held_keys['w'] or held_keys['up arrow']:
            nd = (0, -1)
        elif held_keys['s'] or held_keys['down arrow']:
            nd = (0, 1)
        elif held_keys['a'] or held_keys['left arrow']:
            nd = (-1, 0)
        elif held_keys['d'] or held_keys['right arrow']:
            nd = (1, 0)
        # Ignore reversal of current or pending direction
        if nd != (-self.direction[0], -self.direction[1]) and nd != (-self.next_dir[0], -self.next_dir[1]):
            self.next_dir = nd

        # Food animation
        self.food.rotation_y += time.dt * 120
        self.food.y = 0.5 + math.sin(time.time() * 5) * 0.15

        # Step timer (speed increases as interval shrinks)
        self.move_timer += time.dt
        if self.move_timer < self.interval:
            return
        self.move_timer = 0.0
        self.step()

    def step(self):
        self.direction = self.next_dir
        head = self.snake[0]
        gx, gz = int(round(head.x)), int(round(head.z))
        dx, dz = self.direction
        nx, nz = gx + dx, gz + dz

        # Wall collision
        if nx < 0 or nx >= GRID or nz < 0 or nz >= GRID:
            return self.die()

        # Self collision (tail cell frees up unless we grow)
        cells = [(int(round(s.x)), int(round(s.z))) for s in self.snake]
        ate = (nx, nz) == self.food_pos
        if (nx, nz) in (cells if ate else cells[:-1]):
            return self.die()

        new_head = Entity(model='cube', position=cell_to_pos(nx, nz), color=color.green)
        self.snake.insert(0, new_head)
        if len(self.snake) > 1:
            self.snake[1].color = color.lime

        if ate:
            self.score += 1
            score_text.text = f'Score: {self.score}'
            self.interval = max(0.08, self.interval * 0.96)  # gradually faster
            self.spawn_food()
        else:
            destroy(self.snake.pop())

    def die(self):
        self.game_over = True
        game_over_text.enabled = True


Game()
app.run()
