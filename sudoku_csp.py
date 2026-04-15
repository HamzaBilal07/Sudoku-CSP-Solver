import sys
from copy import deepcopy

class SudokuCSP:
    def __init__(self, board):
        self.board = board  # 9x9 list of integers
        self.variables = [(r, c) for r in range(9) for c in range(9)]
        self.neighbors = self.build_neighbors()

        # Statistics required in report
        self.backtrack_calls = 0
        self.backtrack_failures = 0

        # Domains for each variable
        self.domains = self.initialize_domains()

    def build_neighbors(self):
        neighbors = {}

        for r in range(9):
            for c in range(9):
                cell_neighbors = set()

                # Same row
                for j in range(9):
                    if j != c:
                        cell_neighbors.add((r, j))

                # Same column
                for i in range(9):
                    if i != r:
                        cell_neighbors.add((i, c))

                # Same 3x3 box
                box_r = (r // 3) * 3
                box_c = (c // 3) * 3
                for i in range(box_r, box_r + 3):
                    for j in range(box_c, box_c + 3):
                        if (i, j) != (r, c):
                            cell_neighbors.add((i, j))

                neighbors[(r, c)] = cell_neighbors

        return neighbors

    def initialize_domains(self):
     
        domains = {}

        for r in range(9):
            for c in range(9):
                if self.board[r][c] != 0:
                    domains[(r, c)] = {self.board[r][c]}
                else:
                    possible = set(range(1, 10))

                    for nr, nc in self.neighbors[(r, c)]:
                        val = self.board[nr][nc]
                        if val != 0 and val in possible:
                            possible.remove(val)

                    domains[(r, c)] = possible

        return domains

    def is_complete(self, assignment):
        return len(assignment) == 81

    def select_unassigned_variable(self, assignment, domains):
        unassigned = [v for v in self.variables if v not in assignment]
        return min(unassigned, key=lambda var: len(domains[var]))

    def is_consistent(self, var, value, assignment):
        for neighbor in self.neighbors[var]:
            if neighbor in assignment and assignment[neighbor] == value:
                return False
        return True

    def forward_check(self, var, value, domains, assignment):
        new_domains = deepcopy(domains)
        new_domains[var] = {value}

        for neighbor in self.neighbors[var]:
            if neighbor not in assignment:
                if value in new_domains[neighbor]:
                    new_domains[neighbor].remove(value)

                    # Failure: no values left
                    if len(new_domains[neighbor]) == 0:
                        return None

        return new_domains

    def revise(self, domains, xi, xj):
        revised = False
        to_remove = set()

        for x in domains[xi]:
            # x is okay only if there exists some y in domains[xj] with x != y
            found_support = False
            for y in domains[xj]:
                if x != y:
                    found_support = True
                    break

            if not found_support:
                to_remove.add(x)

        if to_remove:
            domains[xi] -= to_remove
            revised = True

        return revised

    def ac3(self, domains):
        queue = []

        for xi in self.variables:
            for xj in self.neighbors[xi]:
                queue.append((xi, xj))

        while queue:
            xi, xj = queue.pop(0)

            if self.revise(domains, xi, xj):
                if len(domains[xi]) == 0:
                    return False

                for xk in self.neighbors[xi]:
                    if xk != xj:
                        queue.append((xk, xi))

        return True

    def backtrack(self, assignment, domains):
        self.backtrack_calls += 1

        if self.is_complete(assignment):
            return assignment

        var = self.select_unassigned_variable(assignment, domains)

        for value in sorted(domains[var]):
            if self.is_consistent(var, value, assignment):
                new_assignment = assignment.copy()
                new_assignment[var] = value

                # Step 1: Forward Checking
                new_domains = self.forward_check(var, value, domains, new_assignment)
                if new_domains is None:
                    continue

                # Step 2: AC-3
                new_domains = deepcopy(new_domains)
                if not self.ac3(new_domains):
                    continue

                result = self.backtrack(new_assignment, new_domains)
                if result is not None:
                    return result

        self.backtrack_failures += 1
        return None

    def solve(self):
        # Initial assignment from filled cells
        assignment = {}
        for r in range(9):
            for c in range(9):
                if self.board[r][c] != 0:
                    assignment[(r, c)] = self.board[r][c]

        # Run AC-3 before backtracking
        start_domains = deepcopy(self.domains)
        if not self.ac3(start_domains):
            return None

        solution = self.backtrack(assignment, start_domains)

        if solution is None:
            return None

        solved_board = [[0 for _ in range(9)] for _ in range(9)]
        for (r, c), value in solution.items():
            solved_board[r][c] = value

        return solved_board

def read_board(filename):
    with open(filename, "r") as f:
        lines = [line.strip() for line in f.readlines() if line.strip()]

    if len(lines) != 9:
        raise ValueError(f"{filename}: File must contain exactly 9 lines.")

    board = []
    for line in lines:
        if len(line) != 9 or not line.isdigit():
            raise ValueError(f"{filename}: Each line must contain exactly 9 digits.")
        board.append([int(ch) for ch in line])

    return board

def print_board(board):
    for r in range(9):
        if r % 3 == 0 and r != 0:
            print("-" * 21)

        for c in range(9):
            if c % 3 == 0 and c != 0:
                print("|", end=" ")

            print(board[r][c], end=" ")
        print()

def save_solution(filename, board, backtrack_calls, backtrack_failures):
    with open(filename, "w") as f:
        f.write("Solved Sudoku Board:\n")
        for row in board:
            f.write(" ".join(map(str, row)) + "\n")

        f.write("\nStatistics:\n")
        f.write(f"BACKTRACK calls: {backtrack_calls}\n")
        f.write(f"BACKTRACK failures: {backtrack_failures}\n")

def solve_file(input_file):
    print("=" * 50)
    print(f"Solving: {input_file}")

    board = read_board(input_file)
    solver = SudokuCSP(board)
    solution = solver.solve()

    if solution is None:
        print("No solution found.")
        return

    print("\nSolved Board:")
    print_board(solution)

    print("\nStatistics:")
    print("BACKTRACK calls   :", solver.backtrack_calls)
    print("BACKTRACK failures:", solver.backtrack_failures)

    output_file = input_file.replace(".txt", "_solution.txt")
    save_solution(output_file, solution, solver.backtrack_calls, solver.backtrack_failures)
    print(f"\nSaved result to: {output_file}")

def main():
    if len(sys.argv) < 2:
        print("Usage: python sudoku_csp.py easy.txt medium.txt hard.txt veryhard.txt")
        return

    for filename in sys.argv[1:]:
        try:
            solve_file(filename)
        except Exception as e:
            print(f"Error in {filename}: {e}")

if __name__ == "__main__":
    main()