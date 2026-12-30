"""Flow chart: Tabular ResNet + RBF Network (single), ensemble-3 and ensemble-5 pipelines."""
import os
import textwrap

import matplotlib

matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

OUT = os.path.expanduser('~/exp_cwpca/flowchart')
os.makedirs(OUT, exist_ok=True)

GREY, DGREY, BLUE, ORANGE, GREEN = '#E8E8E8', '#CFCFCF', '#D6E6F7', '#FBE3C8', '#D5EDD3'
EDGE = {GREY: '#666666', DGREY: '#555555', BLUE: '#2F6DB5', ORANGE: '#C7741A', GREEN: '#3B8A35'}

fig, ax = plt.subplots(figsize=(14.5, 14.5))
fig.subplots_adjust(0, 0, 1, 1)
ax.set_xlim(0, 100)
ax.set_ylim(0, 100)
ax.axis('off')


def box(cx, cy, w, h, text, color, size=9, wrap=46, bold=False):
    ax.add_patch(FancyBboxPatch((cx - w / 2, cy - h / 2), w, h, boxstyle='round,pad=0.25,rounding_size=0.8',
                                fc=color, ec=EDGE[color], lw=1.6))
    ax.text(cx, cy, textwrap.fill(text, wrap), ha='center', va='center', fontsize=size,
            fontweight='bold')
    return cx, cy, w, h


def arrow(x1, y1, x2, y2, color='#444444'):
    ax.annotate('', xy=(x2, y2), xytext=(x1, y1),
                arrowprops=dict(arrowstyle='-|>', color=color, lw=1.6, shrinkA=0, shrinkB=0))


ax.text(50, 98.8, 'Tabular ResNet + RBF Network: experimental pipelines', ha='center', fontsize=21, fontweight='bold')

# shared data box
box(50, 93.5, 92, 5.5, 'Data: earthquake windows of 3 / 10 / 30 days (7 features, 3 classes), 10 folds per window. '
    'Features standardized with the training-fold statistics.', GREY, size=14, wrap=80)
arrow(50, 90.6, 50, 88.2)

# shared model chain
steps = ['Input\n(7 features)', 'Linear\n(d units)', 'N x Residual\nblock\n(BN-Linear-ReLU-\nDropout-Linear\n+ skip)', 'BatchNorm\n+ ReLU',
         'RBF layer\n(trainable centers\nand widths)', 'Linear\noutput', 'Softmax\n(3 class\nprobabilities)']
w, gap, x0 = 11.6, 2.45, 2.4
ax.text(2.4, 87.4, 'Model (shared by all variants)', ha='left', fontsize=15, fontweight='bold')
for i, s in enumerate(steps):
    cx = x0 + w / 2 + i * (w + gap)
    box(cx, 82, w, 9, s, GREY if i not in (2, 4) else DGREY, size=12, wrap=14)
    if i:
        arrow(cx - w / 2 - gap + 0.15, 82, cx - w / 2 - 0.15, 82)

cols = [17, 50, 83]
cw = 30
heads = [('Tabular ResNet + RBF Network\n(single model)', BLUE),
         ('Tabular ResNet + RBF Network\nEnsemble-3', ORANGE),
         ('Tabular ResNet + RBF Network\nEnsemble-5', GREEN)]
for cx, (t, c) in zip(cols, heads):
    arrow(50, 77.2, cx, 72.9)
    box(cx, 70, cw, 5.5, t, c, size=15, wrap=30, bold=True)

rows = [60.5, 49.5, 38.5, 27.5, 16.5]
bh = 9.2
col_steps = [
    [('Fixed hyper-parameters, no tuning', 'v1'),
     ('Same settings for all windows: d=64, 2 blocks, 64 centers, dropout 0.1, lr 3e-3, 60 epochs, '
      'no class weights', 'v1'),
     ('Centers initialised with k-means on the embeddings; train 1 model (1 seed): AdamW + OneCycle, '
      'cross-entropy', 'v1'),
     ('Prediction on the test fold from this single model', 'v1')],
    [('Random search: 24 configurations on the 3-day window only (inner validation: 15% of train, folds 1-2)', 'v2'),
     ('Best configuration applied to all windows: d=128, 3 blocks, 256 centers, dropout 0, lr 6e-3, 100 epochs, '
      'no class weights', 'v2'),
     ('Train 3 models per fold with different seeds (same configuration)', 'v2'),
     ('Average the class probabilities of the 3 models (Ensemble-3) and predict', 'v2')],
    [('Separate tuning for each window (3, 10, 30 days). Stage 1: 14 configurations on validation fold 1, wider search space', 'v3'),
     ('Stage 2: top-3 + the Ensemble-3 configuration evaluated on validation folds 2-3; best score = 0.5(1-error)+0.5 F1', 'v3'),
     ('Best configuration per window: d=256, 4 blocks, 256-512 centers, lr 6e-3 to 1e-2, light class weights '
      '(bpow 0.2-0.4), 100 epochs', 'v3'),
     ('Train 5 models per fold with different seeds', 'v3'),
     ('Average the class probabilities of the 5 models (Ensemble-5) and predict', 'v3')],
]
colors = [BLUE, ORANGE, GREEN]
ends = []
for cx, steps_c, color in zip(cols, col_steps, colors):
    prev = None
    for y, (t, _) in zip(rows, steps_c):
        box(cx, y, cw, bh, t, color, size=14, wrap=31)
        if prev is not None:
            arrow(cx, prev - bh / 2 - 0.3, cx, y + bh / 2 + 0.3)
        else:
            arrow(cx, 67.2, cx, y + bh / 2 + 0.3)
        prev = y
    ends.append(prev)

box(50, 5.2, 94, 7.5,
    'Evaluation on the 10 test folds (never used for tuning): class error %, precision, recall, F-score (macro, per class), '
    'ROC AUC (one-vs-rest) and ROC curves. Results: mean and standard deviation over folds, for each window.', GREY,
    size=14, wrap=88)
for cx, y in zip(cols, ends):
    arrow(cx, y - bh / 2 - 0.3, cx, 8.9)

fig.savefig(f'{OUT}/flowchart_resnet_rbf.png', dpi=200, bbox_inches='tight')
fig.savefig(f'{OUT}/flowchart_resnet_rbf.svg', bbox_inches='tight')
fig.savefig(f'{OUT}/flowchart_resnet_rbf.pdf', bbox_inches='tight')
