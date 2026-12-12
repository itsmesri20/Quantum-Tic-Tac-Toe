# Quantum Tic-Tac-Toe   (install once: pip install qiskit networkx matplotlib numpy)
import numpy as np, networkx as nx, matplotlib.pyplot as plt
from IPython.display import display
from qiskit import QuantumCircuit, QuantumRegister, ClassicalRegister
from qiskit.primitives import StatevectorSampler

WINS = [(0,1,2),(3,4,5),(6,7,8),(0,3,6),(1,4,7),(2,5,8),(0,4,8),(2,4,6)]
board = [" "] * 9                  # classical board
pending = {}                       # move number -> (player, cell_a, cell_b)
G = nx.Graph()                     # nodes = cells, edges = quantum moves

def init_game_circuit(max_moves=9):
    return QuantumCircuit(QuantumRegister(9, "q"), QuantumRegister(max_moves, "m"),
                          ClassicalRegister(9, "cell"), ClassicalRegister(max_moves, "anc"))

def apply_quantum_move(qc, move_index, cell_a, cell_b):
    m = 9 + move_index             # ancilla (move) qubit
    qc.h(m)                        # superposition
    qc.cx(m, cell_a)               # m = 1  ->  mark cell_a
    qc.x(m); qc.cx(m, cell_b)      # m = 0  ->  mark cell_b
    qc.x(m)

def show_board():
    cells = list(board)
    for p, a, b in pending.values():
        for c in (a, b): cells[c] = (cells[c].strip() + f" {p}q").strip()
    grid = np.array([c if c != " " else str(i) for i, c in enumerate(cells)]).reshape(3, 3)
    print("\n".join(" | ".join(f"{v:^7}" for v in row) for row in grid))
    fig, ax = plt.subplots(figsize=(3, 3)); ax.axis("off")
    ax.table(cellText=grid.tolist(), cellLoc="center", bbox=[0, 0, 1, 1])
    display(fig); plt.close(fig)

def resolve_collapse(qc, entangled_cells):
    group = [k for k, (p, a, b) in pending.items() if a in entangled_cells]
    test = qc.copy()
    for c in entangled_cells: test.measure(c, c)          # cell qubits
    for k in group: test.measure(9 + k, 9 + k)            # move qubits
    data = StatevectorSampler().run([test], shots=4096).result()[0].data
    # keep the first valid shot: every cell of the loop holds exactly one mark
    for cell_bits, anc_bits in zip(data.cell.get_bitstrings(), data.anc.get_bitstrings()):
        if all(cell_bits[::-1][c] == "1" for c in entangled_cells):
            break
    else:
        raise RuntimeError("No valid collapse found, run again")
    for k in group:
        p, a, b = pending.pop(k)
        board[a if anc_bits[::-1][k] == "1" else b] = p
        if G.has_edge(a, b): G.remove_edge(a, b)
    print("Cycle detected! Collapsed cells:", sorted(entangled_cells))

def play(qc, k, player, a, b):
    G.add_nodes_from([a, b])
    cycle = nx.has_path(G, a, b)   # a path already exists, so this move closes a loop
    G.add_edge(a, b)
    apply_quantum_move(qc, k, a, b)
    pending[k] = (player, a, b)
    print(f"\n{player} places a quantum mark on cells {a} and {b}")
    if cycle: resolve_collapse(qc, nx.node_connected_component(G, a))
    show_board()

def check_winners():
    return [p for p in "XO" if any(all(board[i] == p for i in w) for w in WINS)]

def game_loop():
    qc, k = init_game_circuit(), 0
    show_board()
    while not check_winners() and board.count(" ") >= 2:
        player = "XO"[k % 2]
        try:
            a, b = map(int, input(f"{player}, enter two free cells (e.g. 0 1): ").split())
            assert a != b and all(0 <= c <= 8 and board[c] == " " for c in (a, b))
        except (ValueError, AssertionError):
            print("Invalid move, try again"); continue
        play(qc, k, player, a, b)
        k += 1
    print("Result:", " and ".join(check_winners()) or "Draw")

game_loop()
