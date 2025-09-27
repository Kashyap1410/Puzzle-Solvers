"""
Sokoban Solver using SAT (Boilerplate)
--------------------------------------
Instructions:
- Implement encoding of Sokoban into CNF.
- Use PySAT to solve the CNF and extract moves.
- Ensure constraints for player movement, box pushes, and goal conditions.

Grid Encoding:
- 'P' = Player
- 'B' = Box
- 'G' = Goal
- '#' = Wall
- '.' = Empty space
"""

from pysat.formula import CNF
from pysat.solvers import Solver

# Directions for movement
DIRS = {'U': (-1, 0), 'D': (1, 0), 'L': (0, -1), 'R': (0, 1)}


class SokobanEncoder:
    def __init__(self, grid, T):
        """
        Initialize encoder with grid and time limit.

        Args:
            grid (list[list[str]]): Sokoban grid.
            T (int): Max number of steps allowed.
        """
        self.grid = grid
        self.T = T
        self.N = len(grid)
        self.M = len(grid[0])

        self.goals = []
        self.boxes = []
        self.player_start = None

        self.next_increment = 1
        self.mapping = {}
        # self.rev_map = {}

        # TODO: Parse grid to fill self.goals, self.boxes, self.player_start
        self._parse_grid()

        self.num_boxes = len(self.boxes)
        self.cnf = CNF()

    def _parse_grid(self):
        """Parse grid to find player, boxes, and goals."""
        # TODO: Implement parsing logic
        # Storing initial positions
        for row in range(self.N):
            for column in range(self.M):
                if self.grid[row][column] == 'P':
                    self.player_start = (row,column)
                elif self.grid[row][column] == 'B':
                    self.boxes.append((row, column))
                elif self.grid[row][column] == 'G':
                    self.goals.append((row, column))
        pass

    # ---------------- Variable Encoding ----------------
    def var_player(self, x, y, t):
        """
        Variable ID for player at (x, y) at time t.
        """
        # TODO: Implement encoding scheme
        return (x)*(10000) + (y)*(100) + (t+1)

    def var_box(self, b, x, y, t):
        """
        Variable ID for box b at (x, y) at time t.
        """
        # TODO: Implement encoding scheme
        
        # The following ensures no clashes between encoded numbers
        if (b, x, y, t) not in self.mapping.keys():
            self.mapping[(b, x, y, t)] = self.next_increment
            self.next_increment += 1
        return 555555 + self.mapping[(b, x, y, t)]

    # ---------------- Encoding Logic ----------------
    def encode(self):
        """
        Build CNF constraints for Sokoban:
        - Initial state
        - Valid moves (player + box pushes)
        - Non-overlapping boxes
        - Goal condition at final timestep
        """
        # TODO: Add constraints for:
        # 1. Initial conditions
        # 2. Player movement
        # 3. Box movement (push rules)
        # 4. Non-overlap constraints
        # 5. Goal conditions
        # 6. Other conditions

        # initial conditions given to cnf
        self.cnf.append([self.var_player(*self.player_start, 0)])
        for i in range(self.num_boxes):
            self.cnf.append([self.var_box(i, *self.boxes[i], 0)])

        # Finding walls
        self.walls = []

        for row in range(self.N):
            for column in range(self.M):
                if self.grid[row][column] == '#':
                    self.walls.append((row,column))

        #Loop over all timesteps
        for time_step in range(self.T+1):

            # For all timesteps no box or player should be placed at the wall cells
            for wall_coords in self.walls:
                self.cnf.extend([[-self.var_box(i, *wall_coords, time_step)] for i in range(self.num_boxes)])
                self.cnf.append([-self.var_player(*wall_coords, time_step)])

            # For all timesteps over all cells
            for i in range(self.N):
                for j in range(self.M):
                    # Player and Box should not overlap
                    self.cnf.extend([[-self.var_player(i, j, time_step), -self.var_box(k, i, j, time_step)] for k in range(self.num_boxes)]) 
                    # No Two Boxes should overlap
                    for box1 in range(self.num_boxes):
                        for box2 in range(box1):
                            self.cnf.append([-self.var_box(box1, i, j, time_step), -self.var_box(box2, i, j, time_step)])
            
            # At every timestep a box is placed at exactly one cell.
            for box in range(self.num_boxes):
                clause=list()
                for i in range(self.N):
                    for j in range(self.M):
                        clause.append(self.var_box(box, i, j, time_step))
                        for k in range(self.N):
                            for l in range(self.M):
                                if k!=i or l!=j:
                                    self.cnf.append([-self.var_box(box,i,j, time_step), -self.var_box(box, k, l, time_step)])
                self.cnf.append(clause)

            # At every timestep the player is placed at exactly one cell
            clause=list()
            for i in range(self.N):
                for j in range(self.M):
                    clause.append(self.var_player(i, j, time_step))
                    for k in range(self.N):
                        for l in range(self.M):
                            if k!=i or l!=j:
                                self.cnf.append([-self.var_player(i,j, time_step), -self.var_player( k, l, time_step)])                 
            self.cnf.append(clause)

            # At the final timestep each box must pe placed at some goal and movements are not checked from T to T+1 as we don't even want to initialise those propositional variables
            if time_step == self.T:
                for box in range(self.num_boxes):
                    self.cnf.append([self.var_box(box, *goal_coord, time_step) for goal_coord in self.goals])
                continue
            
            # At every timestep but the last, look at what are the possible next_pos for a each i,j
            for i in range(self.N):
                for j in range(self.M):
                    possible_next_pos = [(i+dx,j+dy) for (dx, dy) in DIRS.values() if (i+dx >=0 and i+dx<self.N) and (j+dy >=0 and j+dy<self.M)]
                    # If a player is at (i,j) at t, it can either stay there or move to some of the possible next positions
                    self.cnf.append([-self.var_player(i, j, time_step)] + [self.var_player(new_i, new_j, time_step+1) for (new_i, new_j) in possible_next_pos] + [self.var_player(i, j, time_step+1)])
                    # Same logic for each box, but we take into account the pushing mechanics as well now.
                    for box in range(self.num_boxes):
                        self.cnf.append([-self.var_box(box, i, j, time_step), self.var_box(box, i, j, time_step+1)] + [self.var_box(box, new_i, new_j, time_step+1) for (new_i, new_j) in possible_next_pos])
                        for new_pos in possible_next_pos:
                            # If the box moved to some other possible position at t+1, calculate where the player must have been at t.
                            change = tuple(a - b for a, b in zip(new_pos, (i,j)))
                            prev_player_pos = tuple(a - b for a, b in zip((i,j), change))
                            # Player must have occupied the old postion of box at t+1
                            self.cnf.append([-self.var_box(box, *new_pos, time_step+1), -self.var_box(box ,i, j, time_step), self.var_player(i, j, time_step+1)])
                            # If the required position of player at t for the push is within bounds, then it needs to be there at timestep t, given the move was done
                            if prev_player_pos[0] < self.N and prev_player_pos[0] >=0 and prev_player_pos[1] < self.M and prev_player_pos[1] >=0:
                                self.cnf.append([-self.var_box(box, *new_pos, time_step+1), -self.var_box(box ,i, j, time_step), self.var_player(*prev_player_pos, time_step)])
                            else:
                                # If the required position of player at t for the push is out of bounds, then the move isn't possible
                                self.cnf.append([-self.var_box(box, *new_pos, time_step+1), -self.var_box(box ,i, j, time_step)])
        return self.cnf


def decode(model, encoder):
    """
    Decode SAT model into list of moves ('U', 'D', 'L', 'R').

    Args:
        model (list[int]): Satisfying assignment from SAT solver.
        encoder (SokobanEncoder): Encoder object with grid info.

    Returns:
        list[str]: Sequence of moves.
    """
    N, M, T = encoder.N, encoder.M, encoder.T

    # TODO: Map player positions at each timestep to movement directions
    moves = ['N' for i in range(T)]
    correct_var = [var for var in model if var>0 and var<111111]
    player_pos = [(0,0) for i in range(T+1)]
    reverse_DIRS = {change:dir for dir, change in DIRS.items()}
    for var in correct_var:
        time_stamp = var%100 - 1
        y = int(var/100)%100
        x = int(var/10000)
        player_pos[time_stamp] = (x, y)
    moves = [reverse_DIRS[tuple(a - b for a, b in zip(player_pos[i+1], player_pos[i]))] for i in range(T) if player_pos[i+1] != player_pos[i]]
    
    return moves


def solve_sokoban(grid, T):
    """
    DO NOT MODIFY THIS FUNCTION.

    Solve Sokoban using SAT encoding.

    Args:
        grid (list[list[str]]): Sokoban grid.
        T (int): Max number of steps allowed.

    Returns:
        list[str] or "unsat": Move sequence or unsatisfiable.
    """
    encoder = SokobanEncoder(grid, T)
    cnf = encoder.encode()

    with Solver(name='g3') as solver:
        solver.append_formula(cnf)
        if not solver.solve():
            return -1

        model = solver.get_model()
        if not model:
            return -1
        return decode(model, encoder)


