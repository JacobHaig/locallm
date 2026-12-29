from ursina import *
import random

GRID = 20
CELL = 1.0
BOARD_SIZE = GRID * CELL

# Colors
SNAKE_COLOR = color.rgb(0.2, 0.9, 0.3)
HEAD_COLOR = color.rgb(0.1, 0.7, 0.2)
FOOD_COLOR = color.rgb(0.95, 0.25, 0.25)
WALL_COLOR = color.rgb(0.15, 0.15, 0.2)
FLOOR_COLOR = color.rgb(0.12, 0.12, 0.14)
TEXT_COLOR = color.rgb(1, 1, 1)

class SnakeSegment(Entity):
    def __init__(self, position, is_head=False):
        super().__init__()
        self.position = position
        self.scale = (CELL * 0.9, CELL * 0.9, CELL * 0.9)
        self.model = 'cube'
        self.color = HEAD_COLOR if is_head else SNAKE_COLOR
        self.rotation = (0, 0, 0)

class Food(Entity):
    def __init__(self, position):
        super().__init__()
        self.position = position
        self.scale = (CELL * 0.7, CELL * 0.7, CELL * 0.7)
        self.model = 'cube'
        self.color = FOOD_COLOR
        self.rotation = (0, 0, 0)

class Game:
    def __init__(self):
        self.reset()

    def reset(self):
        # Clear old entities
        for e in list(scene.children):
            if isinstance(e, (SnakeSegment, Food)):
                destroy(e)
        # Also clear wall/floor if needed? Keep them persistent, recreate if needed
        self.snake = []
        self.direction = Vec2(1, 0)
        self.next_direction = Vec2(1, 0)
        self.score = 0
        self.speed = 0.35  # seconds per step
        self.game_over = False
        self.move_timer = 0.0
        self.food = None

        # Start in middle, length 3
        start_x = GRID // 2
        start_y = GRID // 2
        for i in range(3):
            pos = self.grid_to_world(start_x - i, start_y)
            seg = SnakeSegment(pos, is_head=(i == 0))
            self.snake.append(seg)

        self.spawn_food()
        self.update_score_text()

    def grid_to_world(self, gx, gy):
        # gx, gy in 0..GRID-1, origin at center
        x = (gx - GRID / 2 + 0.5) * CELL
        z = (gy - GRID / 2 + 0.5) * CELL
        return Vec3(x, 0.5, z)

    def world_to_grid(self, pos):
        gx = int(pos.x / CELL + GRID / 2)
        gz = int(pos.z / CELL + GRID / 2)
        return (gx, gz)

    def spawn_food(self):
        occupied = set()
        for seg in self.snake:
            occupied.add(self.world_to_grid(seg.position))
        free = [(x, y) for x in range(GRID) for y in range(GRID) if (x, y) not in occupied]
        if not free:
            self.game_over = True
            return
        gx, gy = random.choice(free)
        if self.food:
            destroy(self.food)
        self.food = Food(self.grid_to_world(gx, gy))

    def update_score_text(self):
        if hasattr(self, 'score_text'):
            self.score_text.text = f"Score: {self.score}"
        if hasattr(self, 'status_text'):
            if self.game_over:
                self.status_text.text = "GAME OVER - Press R to restart"
            else:
                self.status_text.text = ""

    def step(self):
        if self.game_over:
            return
        self.direction = self.next_direction

        head_seg = self.snake[0]
        hx, hz = self.world_to_grid(head_seg.position)
        nx = hx + int(self.direction.x)
        nz = hz + int(self.direction.y)

        # Wall collision
        if nx < 0 or nx >= GRID or nz < 0 or nz >= GRID:
            self.game_over = True
            self.update_score_text()
            return

        # Self collision
        for seg in self.snake:
            if self.world_to_grid(seg.position) == (nx, nz):
                self.game_over = True
                self.update_score_text()
                return

        # Move: shift all segments forward
        # New head position
        new_pos = self.grid_to_world(nx, nz)
        # Shift bodies: each segment takes position of previous
        for i in range(len(self.snake) - 1, 0, -1):
            self.snake[i].position = self.snake[i - 1].position
        self.snake[0].position = new_pos

        # Check food
        if self.food and self.world_to_grid(self.food.position) == (nx, nz):
            self.score += 1
            # Grow: add segment at tail's old position (duplicate last)
            tail_pos = self.snake[-1].position
            new_seg = SnakeSegment(tail_pos, is_head=False)
            self.snake.append(new_seg)
            # Increase speed gradually
            self.speed = max(0.12, self.speed * 0.97)
            self.spawn_food()
            self.update_score_text()

    def update(self, dt):
        if self.game_over:
            return
        self.move_timer += dt
        if self.move_timer >= self.speed:
            self.move_timer = 0.0
            self.step()

    def input(self, key):
        if key == 'r':
            self.reset()
            return
        if self.game_over:
            return
        # Prevent reversing into itself
        if self.direction.x == 0 and self.direction.y == 0:
            return
        # Up / W
        if key in ('up', 'w'):
            if self.direction.y != -1:
                self.next_direction = Vec2(0, -1)
        # Down / S
        elif key in ('down', 's'):
            if self.direction.y != 1:
                self.next_direction = Vec2(0, 1)
        # Left / A
        elif key in ('left', 'a'):
            if self.direction.x != 1:
                self.next_direction = Vec2(-1, 0)
        # Right / D
        elif key in ('right', 'd'):
            if self.direction.x != -1:
                self.next_direction = Vec2(1, 0)

# Setup Ursina
app = Ursina(title="3D Snake")

# Camera looking down at an angle
camera.position = Vec3(0, 18, 14)
camera.look_at(Vec3(0, 0, 0))
camera.rotation = Vec3(45, 0, 0)

# Floor
floor = Entity()
floor.position = Vec3(0, -0.5, 0)
floor.scale = (BOARD_SIZE + 2, 1, BOARD_SIZE + 2)
floor.model = 'cube'
floor.color = FLOOR_COLOR

# Walls (border)
wall_thickness = 1.0
wall_height = 1.0
half = BOARD_SIZE / 2 + wall_thickness / 2

def make_wall(pos, scale):
    w = Entity()
    w.position = pos
    w.scale = scale
    w.model = 'cube'
    w.color = WALL_COLOR
    return w

make_wall(Vec3(0, wall_height / 2, -half), Vec3(BOARD_SIZE + 2 * wall_thickness, wall_height, wall_thickness))
make_wall(Vec3(0, wall_height / 2, half), Vec3(BOARD_SIZE + 2 * wall_thickness, wall_height, wall_thickness))
make_wall(Vec3(-half, wall_height / 2, 0), Vec3(wall_thickness, wall_height, BOARD_SIZE + 2 * wall_thickness))
make_wall(Vec3(half, wall_height / 2, 0), Vec3(wall_thickness, wall_height, BOARD_SIZE + 2 * wall_thickness))

# UI
score_text = Text("Score: 0", position=(0.5, 0.95), scale=1.2, origin=(0.5, 0.5), color=TEXT_COLOR)
status_text = Text("", position=(0.5, 0.85), scale=1.0, origin=(0.5, 0.5), color=TEXT_COLOR)
help_text = Text("Arrow Keys / WASD to move  |  R to restart", position=(0.5, 0.05), scale=0.8, origin=(0.5, 0.5), color=TEXT_COLOR)

game = Game()
game.score_text = score_text
game.status_text = status_text
game.update_score_text()

def update():
    game.update(time.dt)

def input(key):
    game.input(key)

# Initial UI refresh
game.update_score_text()

app.run()
