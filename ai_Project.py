import tkinter as tk
import sys
import math
import random
import copy

# ====================================================================
# A. CORE GAME LOGIC (Board Manipulation)
# (Copied directly from your Pygame code)
# ====================================================================

# --- Game Constants (Board Logic) ---
ROWS = 6
COLS = 7
EMPTY = 0
PLAYER = 1  # Human Player (Yellow)
AI = 2      # AI Player (Red)
AI_SEARCH_DEPTH = 5 # AI difficulty.

def create_board():
    """Initializes the 6x7 board with 0s (EMPTY)."""
    return [[0] * COLS for _ in range(ROWS)]

def drop_piece(board, row, col, piece):
    """Drops a piece into the specified cell on a new board copy."""
    new_board = copy.deepcopy(board)
    new_board[row][col] = piece
    return new_board

def is_valid_location(board, col):
    """Checks if the top row of a column is empty."""
    return board[0][col] == EMPTY

def get_next_open_row(board, col):
    """Returns the lowest available row index in a given column."""
    for r in range(ROWS - 1, -1, -1):
        if board[r][col] == EMPTY:
            return r

def get_valid_locations(board):
    """Returns a list of column indices where a piece can be dropped."""
    return [c for c in range(COLS) if is_valid_location(board, c)]

def check_winning_move(board, piece):
    """Checks if the given piece has 4-in-a-row (Horizontal, Vertical, Diagonal)."""
    
    # Check horizontal
    for r in range(ROWS):
        for c in range(COLS - 3):
            if all(board[r][c+i] == piece for i in range(4)): return True

    # Check vertical
    for c in range(COLS):
        for r in range(ROWS - 3):
            if all(board[r+i][c] == piece for i in range(4)): return True

    # Check positive diagonal (bottom-left to top-right)
    for r in range(3, ROWS):
        for c in range(COLS - 3):
            if all(board[r-i][c+i] == piece for i in range(4)): return True

    # Check negative diagonal (top-left to bottom-right)
    for r in range(ROWS - 3):
        for c in range(COLS - 3):
            if all(board[r+i][c+i] == piece for i in range(4)): return True

    return False

def is_terminal_node(board):
    """Checks if the game is over (win or draw)."""
    return check_winning_move(board, PLAYER) or \
           check_winning_move(board, AI) or \
           len(get_valid_locations(board)) == 0

# ====================================================================
# B. AI HEURISTIC & MINIMAX (The Brain)
# (Copied directly from your Pygame code)
# ====================================================================

def evaluate_window(window, piece):
    """Scores a 4-cell window based on potential threats and wins."""
    score = 0
    opp_piece = PLAYER if piece == AI else AI
    
    count_piece = window.count(piece)
    count_empty = window.count(EMPTY)
    count_opp = window.count(opp_piece)

    if count_piece == 4:
        score += 100000000  # Guaranteed Win
    elif count_piece == 3 and count_empty == 1:
        score += 5000       # Three in a row with one open spot
    elif count_piece == 2 and count_empty == 2:
        score += 50         # Two in a row with two open spots
    
    # Opponent threat detection (blocks)
    if count_opp == 3 and count_empty == 1:
        score -= 40000      # Block immediate opponent threat
        
    return score

def score_position(board, piece):
    """Calculates the overall score of the board state."""
    score = 0

    # 1. Score center column (Center control is valuable)
    center_array = [board[r][COLS // 2] for r in range(ROWS)]
    center_count = center_array.count(piece)
    score += center_count * 50

    # 2. Score Horizontal, Vertical, and Diagonal windows
    
    # Horizontal
    for r in range(ROWS):
        row_array = board[r]
        for c in range(COLS - 3):
            window = row_array[c:c+4]
            score += evaluate_window(window, piece)

    # Vertical
    for c in range(COLS):
        col_array = [board[r][c] for r in range(ROWS)]
        for r in range(ROWS - 3):
            window = col_array[r:r+4]
            score += evaluate_window(window, piece)

    # Positive diagonal
    for r in range(3, ROWS):
        for c in range(COLS - 3):
            window = [board[r-i][c+i] for i in range(4)]
            score += evaluate_window(window, piece)

    # Negative diagonal
    for r in range(ROWS - 3):
        for c in range(COLS - 3):
            window = [board[r+i][c+i] for i in range(4)]
            score += evaluate_window(window, piece)
            
    return score

def minimax(board, depth, alpha, beta, is_maximizing_player):
    """Finds the best move using the minimax algorithm with alpha-beta pruning."""
    valid_locations = get_valid_locations(board)
    is_terminal = is_terminal_node(board)

    if depth == 0 or is_terminal:
        if is_terminal:
            if check_winning_move(board, AI):
                return (100000000000000 + depth, None) # AI Win
            elif check_winning_move(board, PLAYER):
                return (-100000000000000 - depth, None) # Player Win
            else: # Game is over (Draw)
                return (0, None)
        else: # Depth is zero
            return (score_position(board, AI), None)

    if is_maximizing_player:
        value = -math.inf
        column = random.choice(valid_locations) if valid_locations else None
        
        for col in valid_locations:
            row = get_next_open_row(board, col)
            new_board = drop_piece(board, row, col, AI)
            
            new_score, _ = minimax(new_board, depth - 1, alpha, beta, False)
            
            if new_score > value:
                value = new_score
                column = col
            
            alpha = max(alpha, value)
            if alpha >= beta:
                break
        return value, column

    else: # Minimizing player (Player)
        value = math.inf
        column = random.choice(valid_locations) if valid_locations else None
        
        for col in valid_locations:
            row = get_next_open_row(board, col)
            new_board = drop_piece(board, row, col, PLAYER)
            
            new_score, _ = minimax(new_board, depth - 1, alpha, beta, True)
            
            if new_score < value:
                value = new_score
            
            beta = min(beta, value)
            if alpha >= beta:
                break
        return value, column

# ====================================================================
# C. TKINTER GUI CLASS
# (Replaces Pygame Visuals and Main Loop)
# ====================================================================

class ConnectFourGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Connect Four AI (Tkinter)")
        
        # --- Visual Constants ---
        self.SQUARESIZE = 70 # Was 100
        self.RADIUS = int(self.SQUARESIZE / 2 - 5)
        self.WIDTH = COLS * self.SQUARESIZE
        self.HEIGHT = (ROWS + 1) * self.SQUARESIZE
        
        self.COLORS = {
            EMPTY: "white",
            PLAYER: "yellow",
            AI: "red",
            "BOARD": "blue"
        }

        # --- Status Label ---
        self.status_font = ("monospace", 28) # Was 40
        self.status_text = tk.StringVar()
        self.status_label = tk.Label(
            root, 
            textvariable=self.status_text, 
            font=self.status_font, 
            bg="black", 
            fg="white", 
            pady=10
        )
        self.status_label.pack(side="top", fill="x")

        # --- Canvas for Board ---
        self.canvas = tk.Canvas(root, width=self.WIDTH, height=self.HEIGHT, bg="black")
        self.canvas.pack()

        # --- Event Bindings ---
        self.canvas.bind("<Motion>", self.handle_mouse_motion)
        self.canvas.bind("<Button-1>", self.handle_mouse_click)

        # --- Game State ---
        self.board = create_board()
        self.game_over = False
        self.turn = random.randint(PLAYER, AI)
        
        # Store canvas oval IDs
        self.board_ovals = [[None] * COLS for _ in range(ROWS)]
        self.draw_board()
        
        # Start the game
        self.start_game()

    def draw_board(self):
        """Draws the initial game board on the canvas."""
        self.canvas.delete("all")
        
        # Draw the blue board rectangle
        self.canvas.create_rectangle(
            0, self.SQUARESIZE, self.WIDTH, self.HEIGHT, 
            fill=self.COLORS["BOARD"], 
            outline=self.COLORS["BOARD"]
        )

        # Draw the empty (white) slots
        for r in range(ROWS):
            for c in range(COLS):
                x1 = c * self.SQUARESIZE + self.SQUARESIZE // 2 - self.RADIUS
                y1 = (r + 1) * self.SQUARESIZE + self.SQUARESIZE // 2 - self.RADIUS
                x2 = x1 + 2 * self.RADIUS
                y2 = y1 + 2 * self.RADIUS
                
                self.board_ovals[r][c] = self.canvas.create_oval(
                    x1, y1, x2, y2, 
                    fill=self.COLORS[EMPTY], 
                    outline="black",
                    width=2
                )
        
        # Draw the initial hover piece (hidden)
        self.hover_piece = self.canvas.create_oval(
            0, 0, 0, 0, 
            fill=self.COLORS[PLAYER], 
            outline="white",
            width=2
        )
        self.canvas.itemconfig(self.hover_piece, state='hidden')

    def start_game(self):
        """Initializes or resets the game."""
        self.board = create_board()
        self.game_over = False
        self.turn = random.randint(PLAYER, AI)
        
        # Reset all ovals to empty color
        for r in range(ROWS):
            for c in range(COLS):
                self.canvas.itemconfig(self.board_ovals[r][c], fill=self.COLORS[EMPTY])
        
        if self.turn == PLAYER:
            self.update_status("Your Turn (Yellow)", self.COLORS[PLAYER])
            self.canvas.itemconfig(self.hover_piece, state='normal')
        else:
            self.update_status("AI is thinking...", self.COLORS[AI])
            self.canvas.itemconfig(self.hover_piece, state='hidden')
            # Schedule the AI move
            self.root.after(100, self.ai_move)

    def update_status(self, message, color):
        """Updates the top status label."""
        self.status_text.set(message)
        self.status_label.config(fg=color)

    def handle_mouse_motion(self, event):
        """Updates the position of the floating piece in the top row."""
        if self.game_over or self.turn != PLAYER:
            return
            
        posx = event.x
        
        # Keep the piece within canvas bounds
        posx = max(self.RADIUS, min(posx, self.WIDTH - self.RADIUS))
        
        # Update hover piece coordinates
        x1 = posx - self.RADIUS
        y1 = self.SQUARESIZE // 2 - self.RADIUS
        x2 = posx + self.RADIUS
        y2 = self.SQUARESIZE // 2 + self.RADIUS
        
        self.canvas.coords(self.hover_piece, x1, y1, x2, y2)
        self.canvas.itemconfig(self.hover_piece, state='normal')

    def handle_mouse_click(self, event):
        """Handles the player's move or game restart."""
        if self.game_over:
            self.start_game()
            return
            
        if self.turn != PLAYER:
            return
            
        posx = event.x
        col = int(math.floor(posx / self.SQUARESIZE))
        
        if is_valid_location(self.board, col):
            row = get_next_open_row(self.board, col)
            self.board = drop_piece(self.board, row, col, PLAYER)
            self.update_canvas_piece(row, col, PLAYER)
            
            if check_winning_move(self.board, PLAYER):
                self.update_status("YOU WIN! Click to play.", self.COLORS[PLAYER])
                self.game_over = True
                self.canvas.itemconfig(self.hover_piece, state='hidden')
                return
                
            if len(get_valid_locations(self.board)) == 0:
                self.update_status("IT'S A DRAW! Click to play.", "orange")
                self.game_over = True
                self.canvas.itemconfig(self.hover_piece, state='hidden')
                return
                
            # Switch to AI turn
            self.turn = AI
            self.update_status("AI is thinking...", self.COLORS[AI])
            self.canvas.itemconfig(self.hover_piece, state='hidden')
            
            # Schedule the AI's move to avoid freezing the GUI
            self.root.after(100, self.ai_move)

    def ai_move(self):
        """Calculates and performs the AI's move."""
        if self.game_over:
            return
            
        # This call will block the GUI, but only for the calculation
        # The `root.after` calls ensure the GUI updates *before* this.
        score, col = minimax(self.board, AI_SEARCH_DEPTH, -math.inf, math.inf, True)

        if col is not None and is_valid_location(self.board, col):
            row = get_next_open_row(self.board, col)
            self.board = drop_piece(self.board, row, col, AI)
            self.update_canvas_piece(row, col, AI)
            
            if check_winning_move(self.board, AI):
                self.update_status("AI WINS! Click to play.", self.COLORS[AI])
                self.game_over = True
                return
                
            if len(get_valid_locations(self.board)) == 0:
                self.update_status("IT'S A DRAW! Click to play.", "orange")
                self.game_over = True
                return
                
            # Switch back to Player turn
            self.turn = PLAYER
            self.update_status("Your Turn (Yellow)", self.COLORS[PLAYER])
            self.canvas.itemconfig(self.hover_piece, state='normal')
        
        elif len(get_valid_locations(self.board)) == 0:
            # This handles the case where AI has no move (draw)
            self.update_status("IT'S A DRAW! Click to play.", "orange")
            self.game_over = True

    def update_canvas_piece(self, row, col, piece):
        """Updates the color of a specific oval on the canvas."""
        oval_id = self.board_ovals[row][col]
        color = self.COLORS[piece]
        self.canvas.itemconfig(oval_id, fill=color)

# ====================================================================
# D. MAIN EXECUTION
# ====================================================================

if __name__ == "__main__":
    root = tk.Tk()
    app = ConnectFourGUI(root)
    root.mainloop()
