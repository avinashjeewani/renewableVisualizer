"""Render the hybrid model's quantum circuit: AngleEmbedding (rotation='Y')
feeding StronglyEntanglingLayers, matching build_hybrid_model() in
gpu_predictions2-rerun.py exactly (same gates, same qubit/layer counts).

Two renders are produced:
  - circuit_full.png:    every gate expanded (RY embedding, then per layer
                          RZ-RY-RZ per qubit + ring-CNOT entanglement).
  - circuit_template.png: compact view with AngleEmbedding /
                          StronglyEntanglingLayers collapsed into single boxes.

Edit the constants below and run: python draw_circuit.py
"""
import numpy as np
import pennylane as qml
import matplotlib.pyplot as plt

N_QUBITS = 10
N_LAYERS = 6

SAVE_PATH_FULL = "circuit_full.png"
SAVE_PATH_TEMPLATE = "circuit_template.png"
SAVE_PATH_ONE_LAYER = "circuit_one_layer.png"


def build_expanded_circuit(n_qubits, n_layers):
    """Same math as AngleEmbedding + StronglyEntanglingLayers, gate-by-gate."""
    dev = qml.device("default.qubit", wires=n_qubits)

    @qml.qnode(dev)
    def circuit(angles, theta):
        for q in range(n_qubits):
            qml.RY(angles[q], wires=q)

        for l in range(n_layers):
            for q in range(n_qubits):
                qml.RZ(theta[l, q, 0], wires=q)
                qml.RY(theta[l, q, 1], wires=q)
                qml.RZ(theta[l, q, 2], wires=q)
            r = (l % (n_qubits - 1)) + 1 if n_qubits > 1 else 1
            for q in range(n_qubits):
                qml.CNOT(wires=[q, (q + r) % n_qubits])

        H = qml.Hamiltonian(
            [1.0 / n_qubits] * n_qubits,
            [qml.PauliZ(i) for i in range(n_qubits)],
        )
        return qml.expval(H)

    return circuit


def build_one_layer_circuit(n_qubits):
    """Embedding + a single expanded entangling layer, for a '(repeated Lx)' figure."""
    dev = qml.device("default.qubit", wires=n_qubits)

    @qml.qnode(dev)
    def circuit(angles, theta):
        for q in range(n_qubits):
            qml.RY(angles[q], wires=q)

        for q in range(n_qubits):
            qml.RZ(theta[q, 0], wires=q)
            qml.RY(theta[q, 1], wires=q)
            qml.RZ(theta[q, 2], wires=q)
        r = 1
        for q in range(n_qubits):
            qml.CNOT(wires=[q, (q + r) % n_qubits])

        H = qml.Hamiltonian(
            [1.0 / n_qubits] * n_qubits,
            [qml.PauliZ(i) for i in range(n_qubits)],
        )
        return qml.expval(H)

    return circuit


def build_template_circuit(n_qubits):
    dev = qml.device("default.qubit", wires=n_qubits)

    @qml.qnode(dev)
    def circuit(angles, theta):
        qml.AngleEmbedding(angles, wires=range(n_qubits), rotation="Y")
        qml.templates.StronglyEntanglingLayers(weights=theta, wires=range(n_qubits))
        H = qml.Hamiltonian(
            [1.0 / n_qubits] * n_qubits,
            [qml.PauliZ(i) for i in range(n_qubits)],
        )
        return qml.expval(H)

    return circuit


def render(circuit, angles, theta, title, save_path):
    fig, ax = qml.draw_mpl(circuit, show_all_wires=True, style="pennylane", fontsize=9)(angles, theta)
    fig.suptitle(title, fontsize=12)
    if save_path:
        fig.savefig(save_path, dpi=250, bbox_inches="tight")
        print(f"Saved to {save_path}")
    else:
        plt.show()


def main():
    angles = np.full(N_QUBITS, 0.1)
    theta = np.full((N_LAYERS, N_QUBITS, 3), 0.1)
    theta_one_layer = np.full((N_QUBITS, 3), 0.1)

    render(
        build_expanded_circuit(N_QUBITS, N_LAYERS),
        angles,
        theta,
        f"Hybrid Quantum Circuit (fully expanded)  |  {N_QUBITS} qubits  |  {N_LAYERS} entangling layers",
        SAVE_PATH_FULL,
    )
    render(
        build_template_circuit(N_QUBITS),
        angles,
        theta,
        f"Hybrid Quantum Circuit (template view)  |  {N_QUBITS} qubits  |  "
        f"AngleEmbedding + {N_LAYERS}x StronglyEntanglingLayers",
        SAVE_PATH_TEMPLATE,
    )
    render(
        build_one_layer_circuit(N_QUBITS),
        angles,
        theta_one_layer,
        f"Hybrid Quantum Circuit (one entangling layer, repeated {N_LAYERS}x)  |  {N_QUBITS} qubits",
        SAVE_PATH_ONE_LAYER,
    )


if __name__ == "__main__":
    main()
