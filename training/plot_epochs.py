"""Build the epoch comparison chart from recorded full validation results."""
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt
from matplotlib.ticker import MaxNLocator

OUT = Path(__file__).resolve().parent / 'evaluation/epochs'


def plot():
    data = json.loads((OUT / 'results.json').read_text())
    ink = '#142b41'
    fig, ax = plt.subplots(figsize=(10, 5.5))
    fig.subplots_adjust(left=.24, right=.90, top=.69, bottom=.20)
    fig.text(.07, .90, 'PRODUCTMIND AI     /     TRAINING EXPERIMENT', color='#087567',
             fontsize=10, weight='bold')
    fig.text(.07, .80, 'Does a second training pass help?', color=ink, fontsize=22, weight='bold')
    fig.text(.07, .735, 'Validation loss on 190 assistant targets per checkpoint. Lower is better.',
             color='#4a6177', fontsize=12)
    largest = max(row['loss'] for name in ('qwen', 'smol') for row in data[name])
    for j, (name, label) in enumerate([('qwen', 'Qwen2.5  ·  1.5B'), ('smol', 'SmolLM2  ·  1.7B')]):
        first, second = data[name]
        assert [r['updates'] for r in (first, second)] == [1526, 3052]
        assert all(r['replies'] == 190 for r in (first, second))
        for i, row in enumerate((first, second)):
            y = 1-j + .16 - i*.32
            ax.barh(y, row['loss'], height=.245, color=['#345cb6', '#087567'][i],
                    label=['One epoch', 'Two epochs'][i] if not j else None)
            ax.text(row['loss'] + largest*.018, y, f"{row['loss']:.5f}",
                    color=ink, weight='bold', va='center')
        ax.text(-.04*largest, 1-j, label, ha='right', va='center', weight='bold', color=ink)
    ax.set(xlim=(0, largest*1.23), ylim=(-.47, 1.47), yticks=[])
    ax.xaxis.set_major_locator(MaxNLocator(6))
    ax.tick_params(axis='x', colors='#4a6177', length=0)
    ax.spines[:].set_visible(False)
    ax.grid(axis='x', color='#dce5ee')
    ax.set_axisbelow(True)
    ax.legend(frameon=False, loc='upper right', ncol=2, bbox_to_anchor=(1, -.13))
    fig.text(.07, .078, '1,526 updates per epoch   /   Seed 42', color='#4a6177')
    fig.savefig(OUT / 'validation.png', dpi=160)
    plt.close(fig)


if __name__ == '__main__':
    plot()
