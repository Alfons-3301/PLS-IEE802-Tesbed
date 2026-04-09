import argparse
import math
import sys
import threading
from pathlib import Path
from typing import List, Optional, Sequence, Tuple

import numpy as np
import torch
import torch.nn as nn

import matplotlib

matplotlib.use("Qt5Agg")
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg
from matplotlib.figure import Figure
from PyQt5 import QtCore, QtWidgets

LOG2 = math.log(2.0)

class CLUBSampleAdapter(nn.Module):
    def __init__(self,
                 x_dim: int,
                 y_dim: int,
                 hidden_size: int,
                 y2x_layers: int = 3,
                 y2x_hidden: int = 512):
        """
        x_dim        – dimensionality of your x_samples
        y_dim        – dimensionality of your y_samples
        hidden_size  – base hidden size for p_mu/p_logvar
        y2x_layers   – total linear layers in the y→x MLP (N)
        y2x_hidden   – hidden width for y→x MLP (defaults to hidden_size)
        """
        super(CLUBSampleAdapter, self).__init__()
        if y2x_hidden is None:
            y2x_hidden = hidden_size
        
        
        # ----- existing p(y|x) networks -----
        self.p_mu = nn.Sequential(
            nn.Linear(x_dim, hidden_size // 2),
            nn.ReLU(),
            nn.Linear(hidden_size // 2, y_dim)
        )
        self.p_logvar = nn.Sequential(
            nn.Linear(x_dim, hidden_size // 2),
            nn.ReLU(),
            nn.Linear(hidden_size // 2, y_dim),
            nn.Tanh()
        )

        # ----- new y→x embedding network -----
        self.y_to_x = self._build_mlp(
            in_dim=y_dim,
            out_dim=x_dim,
            num_layers=y2x_layers,
            hidden_dim=y2x_hidden
        )

    def _build_mlp(self, in_dim, out_dim, num_layers, hidden_dim):
        layers = []
        if num_layers == 1:
            
            layers.append(nn.Linear(in_dim, out_dim))
        else:
           
            layers.append(nn.Linear(in_dim, hidden_dim))
            layers.append(nn.ReLU(inplace=True))
            
            for _ in range(num_layers - 2):
                layers.append(nn.Linear(hidden_dim, hidden_dim))
                layers.append(nn.ReLU(inplace=True))
            # final projection
            layers.append(nn.Linear(hidden_dim, out_dim))

        return nn.Sequential(*layers)

    def get_mu_logvar(self, x_samples):
        mu     = self.p_mu(x_samples)
        logvar = self.p_logvar(x_samples)
        return mu, logvar

    def loglikeli(self, x_samples, y_samples):
        mu, logvar = self.get_mu_logvar(x_samples)
        
        return (-(mu - y_samples) ** 2 / logvar.exp() - logvar) \
                   .sum(dim=1).mean(dim=0)

    def forward(self, x_samples, y_samples): 
        mu, logvar = self.get_mu_logvar(x_samples)
        
        # log of conditional probability of positive sample pairs
        positive = - (mu - y_samples)**2 /2./logvar.exp()  
        
        prediction_1 = mu.unsqueeze(1)          # shape [nsample,1,dim]
        y_samples_1 = y_samples.unsqueeze(0)    # shape [1,nsample,dim]

        # log of conditional probability of negative sample pairs
        negative = - ((y_samples_1 - prediction_1)**2).mean(dim=1)/2./logvar.exp() 

        return (positive.sum(dim = -1) - negative.sum(dim = -1)).mean()

    def learning_loss(self, x_samples, y_samples):
        return - self.loglikeli(x_samples, y_samples)
    
    def estimate_mi(self,x_samples, y_samples):
        #print(x_samples.shape)
        #print(y_samples.shape)
        return self.forward(x_samples, y_samples)
    
    def loss(self, x_samples, y_samples):
        return - self.loglikeli(x_samples, y_samples)


def _read_bits_from_file(path: Path) -> np.ndarray:
    """Load a binary file and expand each bit into its own byte."""
    if not path.exists():
        raise FileNotFoundError(f"File '{path}' does not exist")

    raw = path.read_bytes()
    if len(raw) == 0:
        raise ValueError(f"File '{path}' is empty")

    byte_values = np.frombuffer(raw, dtype=np.uint8)
    # np.unpackbits already materializes each bit into an individual byte (0 or 1).
    bits = np.unpackbits(byte_values)
    return bits.astype(np.float32)


def _bits_to_samples(bits: np.ndarray, bits_per_sample: int) -> np.ndarray:
    """Group unpacked bits into equally-sized samples, padding sparsely as needed."""
    if bits_per_sample <= 0:
        raise ValueError("bits_per_sample must be positive")

    total_bits = bits.shape[0]
    if total_bits == 0:
        raise ValueError("Unable to build samples – file did not contain any bits")

    remainder = total_bits % bits_per_sample
    if remainder != 0:
        pad = bits_per_sample - remainder
        bits = np.pad(bits, (0, pad), mode='constant', constant_values=0)

    return bits.reshape(-1, bits_per_sample)


def load_sample_tensors(
    file_a: Path,
    file_b: Path,
    bits_per_sample_x: int,
    bits_per_sample_y: int,
    device: torch.device,
) -> Tuple[torch.Tensor, torch.Tensor]:
    """Read both files, convert bits to tensors, and align sample counts."""
    bits_a = _bits_to_samples(_read_bits_from_file(file_a), bits_per_sample_x)
    bits_b = _bits_to_samples(_read_bits_from_file(file_b), bits_per_sample_y)

    sample_count = min(bits_a.shape[0], bits_b.shape[0])
    if sample_count == 0:
        raise ValueError("Not enough overlapping samples between A and B")

    tensor_a = torch.from_numpy(bits_a[:sample_count]).float().to(device)
    tensor_b = torch.from_numpy(bits_b[:sample_count]).float().to(device)
    return tensor_a, tensor_b


def train_club_model(
    x_samples: torch.Tensor,
    y_samples: torch.Tensor,
    hidden_size: int,
    epochs: int,
    batch_size: int,
    eval_samples: int,
    lr: float,
) -> Tuple[List[float], List[List[float]]]:
    """Train CLUB on the loaded samples and return MI statistics per epoch."""
    device = x_samples.device
    x_dim = x_samples.shape[1]
    y_dim = y_samples.shape[1]

    model = CLUBSampleAdapter(x_dim=x_dim, y_dim=y_dim, hidden_size=hidden_size)
    model.to(device)
    optimizer = torch.optim.Adam(model.parameters(), lr=lr)

    sample_count = x_samples.shape[0]
    history: List[float] = []
    distributions: List[List[float]] = []
    norm_dim = max(1, min(x_dim, y_dim))
    scale = 1.0 / (LOG2 * norm_dim)

    for epoch in range(epochs):
        model.train()
        permutation = torch.randperm(sample_count, device=device)
        for start in range(0, sample_count, batch_size):
            idx = permutation[start:start + batch_size]
            optimizer.zero_grad()
            loss = model.loss(x_samples[idx], y_samples[idx])
            loss.backward()
            optimizer.step()

        model.eval()
        epoch_samples: List[float] = []
        with torch.no_grad():
            for _ in range(max(1, eval_samples)):
                eval_idx = torch.randint(0, sample_count, (min(batch_size, sample_count),), device=device)
                mi_value = model.estimate_mi(x_samples[eval_idx], y_samples[eval_idx]).item()
                epoch_samples.append(mi_value * scale)

        mean_mi = float(np.mean(epoch_samples))
        history.append(mean_mi)
        distributions.append(epoch_samples)

    return history, distributions


def _build_bxp_stats(distributions: Sequence[Sequence[float]]) -> List[dict]:
    stats: List[dict] = []
    for idx, values in enumerate(distributions, start=1):
        arr = np.array(values, dtype=np.float32)
        if arr.size == 0:
            arr = np.array([0.0], dtype=np.float32)
        q1 = float(np.percentile(arr, 25)) if arr.size > 1 else float(arr[0])
        median = float(np.percentile(arr, 50)) if arr.size > 1 else float(arr[0])
        q3 = float(np.percentile(arr, 75)) if arr.size > 1 else float(arr[0])
        stats.append({
            "label": str(idx),
            "med": median,
            "q1": q1,
            "q3": q3,
            "whislo": float(arr.min()),
            "whishi": float(arr.max()),
            "fliers": [],
        })
    return stats


class MIVisualizer(QtWidgets.QMainWindow):
    """Qt-based GUI that watches file B and plots MI when it changes."""

    training_finished = QtCore.pyqtSignal(object, object, int, int)
    training_failed = QtCore.pyqtSignal(str)

    def __init__(
        self,
        file_a: Path,
        file_b: Path,
        epochs: int,
        batch_size: int,
        hidden_size: int,
        eval_samples: int,
        lr: float,
        bits_per_sample_x: int,
        bits_per_sample_y: int,
    ) -> None:
        super().__init__()

        self.file_a = file_a
        self.file_b = file_b
        self.epochs = epochs
        self.batch_size = batch_size
        self.hidden_size = hidden_size
        self.eval_samples = eval_samples
        self.lr = lr
        self.bits_per_sample_x = bits_per_sample_x
        self.bits_per_sample_y = bits_per_sample_y

        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self.last_b_mtime: Optional[float] = None
        self.training_thread: Optional[threading.Thread] = None
        self.training_in_progress = False
        self.run_points: List[float] = []
        self.run_distributions: List[List[float]] = []

        self.training_finished.connect(self._handle_training_result)
        self.training_failed.connect(self._handle_error)

        self._build_ui()

    def _build_ui(self) -> None:
        self.setWindowTitle("Mutual Information Monitor")

        central = QtWidgets.QWidget(self)
        self.setCentralWidget(central)
        layout = QtWidgets.QVBoxLayout(central)

        self.status_label = QtWidgets.QLabel("Waiting for changes on file B…")
        layout.addWidget(self.status_label)

        self.dim_label = QtWidgets.QLabel("x_dim: -, y_dim: -")
        layout.addWidget(self.dim_label)

        self.figure = Figure(figsize=(8, 4), dpi=100)
        self.ax = self.figure.add_subplot(111)
        self.ax.set_title("Mutual Information Estimate")
        self.ax.set_xlabel("File change #")
        self.ax.set_ylabel("Normalized MI (bits/dim)")
        self.ax.grid(True, linestyle='--', alpha=0.4)

        self.canvas = FigureCanvasQTAgg(self.figure)
        layout.addWidget(self.canvas, stretch=1)

        self.progress_label = QtWidgets.QLabel("No data available yet")
        layout.addWidget(self.progress_label)

        self.poll_timer = QtCore.QTimer(self)
        self.poll_timer.setInterval(3000)
        self.poll_timer.timeout.connect(self._poll_file_b)
        self.poll_timer.start()

    def _poll_file_b(self) -> None:
        try:
            if self.file_b.exists():
                current_mtime = self.file_b.stat().st_mtime
                if self.last_b_mtime is None:
                    self.last_b_mtime = current_mtime
                elif current_mtime != self.last_b_mtime and not self.training_in_progress:
                    self.last_b_mtime = current_mtime
                    self._start_training()
            else:
                self.status_label.setText(f"Waiting for file B at {self.file_b}")
        except OSError as exc:
            self.status_label.setText(f"Error watching file B: {exc}")

    def _start_training(self) -> None:
        if self.training_in_progress:
            return

        self.training_in_progress = True
        self.status_label.setText("B changed – reloading files and training…")

        def _worker() -> None:
            try:
                x_samples, y_samples = load_sample_tensors(
                    self.file_a,
                    self.file_b,
                    self.bits_per_sample_x,
                    self.bits_per_sample_y,
                    self.device,
                )
            except Exception as exc:  # pylint: disable=broad-except
                self.training_failed.emit(f"Load error: {exc}")
                return

            try:
                history, distributions = train_club_model(
                    x_samples,
                    y_samples,
                    hidden_size=self.hidden_size,
                    epochs=self.epochs,
                    batch_size=self.batch_size,
                    eval_samples=self.eval_samples,
                    lr=self.lr,
                )
            except Exception as exc:  # pylint: disable=broad-except
                self.training_failed.emit(f"Training error: {exc}")
                return

            x_dim = x_samples.shape[1]
            y_dim = y_samples.shape[1]
            self.training_finished.emit(history, distributions, int(x_dim), int(y_dim))

        self.training_thread = threading.Thread(target=_worker, daemon=True)
        self.training_thread.start()

    def _handle_error(self, message: str) -> None:
        self.training_in_progress = False
        self.status_label.setText(message)

    def _handle_training_result(
        self,
        history: Sequence[float],
        distributions: Sequence[Sequence[float]],
        x_dim: int,
        y_dim: int,
    ) -> None:
        self.training_in_progress = False
        self.status_label.setText("Training finished. Awaiting next change on file B.")
        self.dim_label.setText(f"x_dim: {x_dim}, y_dim: {y_dim}")

        final_value = history[-1] if history else 0.0
        per_run_samples: List[float] = [float(v) for epoch_values in distributions for v in epoch_values]
        if not per_run_samples and history:
            per_run_samples = list(map(float, history))
        if not per_run_samples:
            per_run_samples = [final_value]

        self.run_points.append(final_value)
        self.run_distributions.append(per_run_samples)
        self._refresh_plot()

    def _refresh_plot(self) -> None:
        self.ax.clear()
        self.ax.set_title("Mutual Information Estimate")
        self.ax.set_xlabel("File change #")
        self.ax.set_ylabel("Normalized MI (bits/dim)")
        self.ax.grid(True, linestyle='--', alpha=0.4)

        if self.run_points:
            runs = np.arange(1, len(self.run_points) + 1)
            self.ax.plot(runs, self.run_points, marker='o', color='tab:blue', label='Normalized MI')
            stats = _build_bxp_stats(self.run_distributions)
            if stats:
                self.ax.bxp(stats, positions=runs, widths=0.3, showfliers=False)
            self.ax.legend(loc='best')
            self.progress_label.setText(
                f"Last normalized MI: {self.run_points[-1]:.4f} bits/dim (runs: {len(self.run_points)})"
            )
        else:
            self.ax.text(0.5, 0.5, "No MI results", transform=self.ax.transAxes, ha='center', va='center')
            self.progress_label.setText("No MI values recorded")

        self.canvas.draw_idle()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Mutual information GUI using CLUB")
    parser.add_argument("--file-a", type=str, default="/home/darius/Research/physim-demo-gcbooth-priv/examples/tmp/frame.bin", help="Path to file A containing binary values")
    parser.add_argument("--file-b", type=str, default="/home/darius/Research/physim-demo-gcbooth-priv/examples/tmp/test_img.bin", help="Path to file B containing binary values")
    parser.add_argument("--epochs", type=int, default=50, help="Training epochs once file B changes")
    parser.add_argument("--batch-size", type=int, default=256, help="Batch size for CLUB optimizer")
    parser.add_argument("--hidden-size", type=int, default=128, help="Hidden size for CLUB adapter")
    parser.add_argument("--eval-samples", type=int, default=5, help="MI evaluations gathered per epoch for variance")
    parser.add_argument("--lr", type=float, default=1e-3, help="Learning rate for optimizer")
    parser.add_argument("--bits-per-sample-x", type=int, default=32, help="Bits grouped per sample for file A")
    parser.add_argument("--bits-per-sample-y", type=int, default=32, help="Bits grouped per sample for file B")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    file_a = Path(args.file_a).expanduser()
    file_b = Path(args.file_b).expanduser()
    app = QtWidgets.QApplication(sys.argv)

    visualizer = MIVisualizer(
        file_a=file_a,
        file_b=file_b,
        epochs=args.epochs,
        batch_size=args.batch_size,
        hidden_size=args.hidden_size,
        eval_samples=args.eval_samples,
        lr=args.lr,
        bits_per_sample_x=args.bits_per_sample_x,
        bits_per_sample_y=args.bits_per_sample_y,
    )
    visualizer.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
    
