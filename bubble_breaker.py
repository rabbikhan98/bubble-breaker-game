"""
Bubble Breaker Game
A classic match-3 style puzzle game where you pop connected bubbles of the same color.
"""

import pygame
import random
import sys
import math
from typing import List, Tuple, Optional

# Initialize Pygame
pygame.init()

# Game Constants
SCREEN_WIDTH = 600
SCREEN_HEIGHT = 700
BOARD_WIDTH = 10
BOARD_HEIGHT = 12
BUBBLE_SIZE = 45
BUBBLE_RADIUS = BUBBLE_SIZE // 2

# Colors (RGB)
COLORS = {
    'RED': (255, 80, 80),
    'ORANGE': (255, 165, 80),
    'YELLOW': (255, 240, 80),
    'GREEN': (80, 220, 100),
    'BLUE': (80, 150, 255),
    'PURPLE': (180, 80, 255),
    'PINK': (255, 105, 180),
    'CYAN': (80, 220, 220)
}

COLOR_LIST = list(COLORS.values())
COLOR_NAMES = list(COLORS.keys())

# Game Settings
FPS = 60
ANIMATION_SPEED = 5

class Bubble:
    """Individual bubble in the game grid"""
    def __init__(self, color_index: int, row: int, col: int):
        self.color_index = color_index
        self.color = COLOR_LIST[color_index]
        self.row = row
        self.col = col
        self.x = col * BUBBLE_SIZE + BUBBLE_RADIUS
        self.y = row * BUBBLE_SIZE + BUBBLE_RADIUS
        self.target_y = self.y
        self.falling = False
    
    def draw(self, screen: pygame.Surface):
        """Draw the bubble with gradient effect"""
        # Create gradient effect
        center_x = self.x
        center_y = self.y
        
        # Draw main circle
        pygame.draw.circle(screen, self.color, (center_x, center_y), BUBBLE_RADIUS - 2)
        
        # Draw highlight
        highlight_color = tuple(min(255, c + 40) for c in self.color)
        pygame.draw.circle(screen, highlight_color, (center_x - 5, center_y - 5), BUBBLE_RADIUS // 3)
        
        # Draw outline
        pygame.draw.circle(screen, (255, 255, 255), (center_x, center_y), BUBBLE_RADIUS - 2, 2)
    
    def update(self):
        """Update bubble position during animations"""
        if self.falling and self.y < self.target_y:
            self.y += ANIMATION_SPEED
            if self.y >= self.target_y:
                self.y = self.target_y
                self.falling = False

class BubbleBreaker:
    """Main game class"""
    def __init__(self):
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("Bubble Breaker")
        self.clock = pygame.time.Clock()
        self.font = pygame.font.Font(None, 36)
        self.big_font = pygame.font.Font(None, 72)
        
        # Game state
        self.grid: List[List[Optional[Bubble]]] = []
        self.score = 0
        self.selected_group = []
        self.game_over = False
        self.message = ""
        self.message_timer = 0
        
        self.init_game()
    
    def init_game(self):
        """Initialize or reset the game"""
        self.grid = [[None for _ in range(BOARD_WIDTH)] for _ in range(BOARD_HEIGHT)]
        self.score = 0
        self.game_over = False
        
        # Fill grid with random bubbles
        for row in range(BOARD_HEIGHT):
            for col in range(BOARD_WIDTH):
                color_index = random.randint(0, len(COLOR_LIST) - 1)
                self.grid[row][col] = Bubble(color_index, row, col)
        
        # Ensure no initial game over
        if not self.has_valid_moves():
            self.shuffle_board()
    
    def get_connected_bubbles(self, row: int, col: int, visited: set = None) -> List[Tuple[int, int]]:
        """Get all connected bubbles of the same color using BFS"""
        if visited is None:
            visited = set()
        
        if row < 0 or row >= BOARD_HEIGHT or col < 0 or col >= BOARD_WIDTH:
            return []
        
        bubble = self.grid[row][col]
        if bubble is None or (row, col) in visited:
            return []
        
        visited.add((row, col))
        result = [(row, col)]
        color_index = bubble.color_index
        
        # Check all 4 directions
        directions = [(-1, 0), (1, 0), (0, -1), (0, 1)]
        for dr, dc in directions:
            new_row, new_col = row + dr, col + dc
            if (0 <= new_row < BOARD_HEIGHT and 0 <= new_col < BOARD_WIDTH and
                self.grid[new_row][new_col] is not None and
                self.grid[new_row][new_col].color_index == color_index and
                (new_row, new_col) not in visited):
                result.extend(self.get_connected_bubbles(new_row, new_col, visited))
        
        return result
    
    def calculate_score(self, bubble_count: int) -> int:
        """Calculate score based on number of bubbles popped"""
        # Classic scoring: (count-1)^2
        return (bubble_count - 1) ** 2
    
    def remove_bubbles(self, positions: List[Tuple[int, int]]):
        """Remove bubbles and update score"""
        if len(positions) < 2:
            self.show_message("Need at least 2 connected bubbles!", (255, 100, 100))
            return False
        
        # Calculate and add score
        points = self.calculate_score(len(positions))
        self.score += points
        self.show_message(f"+{points} points!", (100, 255, 100))
        
        # Remove bubbles
        for row, col in positions:
            self.grid[row][col] = None
        
        # Apply gravity and column shifting
        self.apply_gravity()
        self.shift_columns()
        
        # Check for game over
        if not self.has_valid_moves():
            self.game_over = True
            self.show_message("GAME OVER!", (255, 200, 100))
        
        return True
    
    def apply_gravity(self):
        """Make bubbles fall down to fill empty spaces"""
        for col in range(BOARD_WIDTH):
            # Collect all bubbles in this column from bottom to top
            column_bubbles = []
            for row in range(BOARD_HEIGHT - 1, -1, -1):
                if self.grid[row][col] is not None:
                    column_bubbles.append(self.grid[row][col])
            
            # Fill from bottom
            for row in range(BOARD_HEIGHT - 1, -1, -1):
                if column_bubbles:
                    bubble = column_bubbles.pop(0)
                    bubble.row = row
                    bubble.target_y = row * BUBBLE_SIZE + BUBBLE_RADIUS
                    bubble.falling = True
                    self.grid[row][col] = bubble
                else:
                    self.grid[row][col] = None
    
    def shift_columns(self):
        """Shift empty columns to the left"""
        non_empty_columns = []
        
        for col in range(BOARD_WIDTH):
            # Check if column has any bubbles
            has_bubbles = any(self.grid[row][col] is not None for row in range(BOARD_HEIGHT))
            if has_bubbles:
                non_empty_columns.append(col)
        
        # Create new grid
        new_grid = [[None for _ in range(BOARD_WIDTH)] for _ in range(BOARD_HEIGHT)]
        
        for new_col, old_col in enumerate(non_empty_columns):
            for row in range(BOARD_HEIGHT):
                if self.grid[row][old_col] is not None:
                    bubble = self.grid[row][old_col]
                    bubble.col = new_col
                    bubble.x = new_col * BUBBLE_SIZE + BUBBLE_RADIUS
                    new_grid[row][new_col] = bubble
        
        self.grid = new_grid
    
    def shuffle_board(self):
        """Shuffle remaining bubbles"""
        # Collect all existing bubbles
        all_bubbles = []
        for row in range(BOARD_HEIGHT):
            for col in range(BOARD_WIDTH):
                if self.grid[row][col] is not None:
                    all_bubbles.append(self.grid[row][col].color_index)
        
        # If board is empty, restart
        if not all_bubbles:
            self.init_game()
            return
        
        # Randomly redistribute
        random.shuffle(all_bubbles)
        index = 0
        for row in range(BOARD_HEIGHT):
            for col in range(BOARD_WIDTH):
                if index < len(all_bubbles):
                    self.grid[row][col] = Bubble(all_bubbles[index], row, col)
                    index += 1
                else:
                    self.grid[row][col] = None
        
        self.show_message("Board Shuffled!", (255, 200, 100))
    
    def has_valid_moves(self) -> bool:
        """Check if there are any valid moves left"""
        visited = set()
        for row in range(BOARD_HEIGHT):
            for col in range(BOARD_WIDTH):
                if self.grid[row][col] is not None and (row, col) not in visited:
                    group = self.get_connected_bubbles(row, col)
                    if len(group) >= 2:
                        return True
                    for r, c in group:
                        visited.add((r, c))
        return False
    
    def show_message(self, text: str, color: Tuple[int, int, int]):
        """Show a temporary message on screen"""
        self.message = text
        self.message_color = color
        self.message_timer = 60  # Display for 1 second at 60 FPS
    
    def draw_grid(self):
        """Draw the game grid"""
        for row in range(BOARD_HEIGHT):
            for col in range(BOARD_WIDTH):
                rect = pygame.Rect(col * BUBBLE_SIZE, row * BUBBLE_SIZE, 
                                  BUBBLE_SIZE, BUBBLE_SIZE)
                pygame.draw.rect(self.screen, (40, 40, 50), rect, 1)
    
    def draw(self):
        """Draw everything on screen"""
        self.screen.fill((20, 20, 30))
        
        # Draw grid lines
        self.draw_grid()
        
        # Draw bubbles
        for row in range(BOARD_HEIGHT):
            for col in range(BOARD_WIDTH):
                bubble = self.grid[row][col]
                if bubble is not None:
                    bubble.update()
                    bubble.draw(self.screen)
        
        # Draw score
        score_text = self.font.render(f"Score: {self.score}", True, (255, 255, 255))
        self.screen.blit(score_text, (10, SCREEN_HEIGHT - 50))
        
        # Draw message if active
        if self.message_timer > 0:
            msg_surface = self.big_font.render(self.message, True, self.message_color)
            msg_rect = msg_surface.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 3))
            self.screen.blit(msg_surface, msg_rect)
            self.message_timer -= 1
        
        # Draw game over message
        if self.game_over:
            overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
            overlay.set_alpha(180)
            overlay.fill((0, 0, 0))
            self.screen.blit(overlay, (0, 0))
            
            game_over_text = self.big_font.render("GAME OVER!", True, (255, 200, 100))
            text_rect = game_over_text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 - 50))
            self.screen.blit(game_over_text, text_rect)
            
            final_score = self.font.render(f"Final Score: {self.score}", True, (255, 255, 255))
            score_rect = final_score.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 20))
            self.screen.blit(final_score, score_rect)
            
            restart_text = self.font.render("Press SPACE to play again", True, (200, 200, 200))
            restart_rect = restart_text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 80))
            self.screen.blit(restart_text, restart_rect)
        
        pygame.display.flip()
    
    def handle_click(self, pos: Tuple[int, int]):
        """Handle mouse click on bubbles"""
        if self.game_over:
            return
        
        x, y = pos
        col = x // BUBBLE_SIZE
        row = y // BUBBLE_SIZE
        
        if 0 <= row < BOARD_HEIGHT and 0 <= col < BOARD_WIDTH:
            bubble = self.grid[row][col]
            if bubble is not None:
                group = self.get_connected_bubbles(row, col)
                if len(group) >= 2:
                    self.remove_bubbles(group)
                else:
                    self.show_message("Need at least 2 bubbles!", (255, 100, 100))
    
    def run(self):
        """Main game loop"""
        running = True
        
        while running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.MOUSEBUTTONDOWN:
                    if event.button == 1:  # Left click
                        self.handle_click(event.pos)
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_SPACE:
                        if self.game_over:
                            self.init_game()
                        else:
                            self.shuffle_board()
                    elif event.key == pygame.K_r:
                        self.init_game()
                    elif event.key == pygame.K_ESCAPE:
                        running = False
            
            self.draw()
            self.clock.tick(FPS)
        
        pygame.quit()
        sys.exit()

def main():
    """Entry point of the game"""
    game = BubbleBreaker()
    game.run()

if __name__ == "__main__":
    main()