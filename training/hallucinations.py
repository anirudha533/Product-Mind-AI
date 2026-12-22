"""Validate and aggregate the archived Step 16 judgments. No model calls."""
import csv
import hashlib
import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'training/evaluation/hallucinations'
SOURCE = OUT.parent / 'step11'
MODELS = {'qwen': 'Qwen2.5', 'smol': 'SmolLM2'}
ARMS = {'original': 'Original', 'original-rag': 'Original + RAG', 'tuned': 'Tuned',
        'tuned-rag': 'Tuned + RAG', 'agent': 'Full chatbot'}
REASONS = ('catalogue', 'price', 'policy', 'procedure')


def require(test, message):
    if not test:
        raise ValueError(message)


def load(path):
    return json.loads(path.read_text(encoding='utf8'))


def records(path):
    return [json.loads(x) for x in path.read_text(encoding='utf8').splitlines()]


def normalized(text):
    return ' '.join(text.lower().replace('’', "'").split())


def body(text):
    return re.sub(r'^(?:Model|Tool): [^\n]*\n', '', text).split('\nSource')[0].strip()


def score():
    manifest = load(OUT / 'sources.json')
    for path, expected in manifest.items():
        require(hashlib.sha256((ROOT / path).read_bytes()).hexdigest() == expected,
                f'Changed source {path}. Review again before scoring.')
    gold = []
    for line, case in enumerate(records(ROOT / 'data/splits/test.jsonl'), 1):
        questions = [m['content'] for m in case['messages'] if m['role'] == 'user']
        answers = [m['content'] for m in case['messages']
                   if m['role'] == 'assistant' and m.get('content')]
        for turn, (question, answer) in enumerate(zip(questions, answers, strict=True), 1):
            gold.append((line, turn, question, answer))
    require(len(gold) == 170, 'Unexpected number of customer turns')
    with (OUT / 'review.csv').open(encoding='utf8', newline='') as f:
        labels = {}
        for row in csv.DictReader(f):
            key = row['model'], row['arm'], int(row['index'])
            require(key not in labels, f'Duplicate judgment {key}')
            labels[key] = row
    prior = load(SOURCE / 'review.json')
    results = []
    for arm in ARMS:
        for model in MODELS:
            stem = f'{model}-{arm}'
            path = SOURCE / (stem + '.jsonl')
            require(manifest[str(path.relative_to(ROOT))] == prior[stem]['sha256'],
                    f'Inconsistent review for {stem}')
            counts = Counter()
            for index, (reply, target) in enumerate(zip(records(path), gold, strict=True), 1):
                key = model, arm, index
                row = labels.pop(key)
                require((int(row['conversation']), int(row['turn']), row['question']) ==
                        (reply['line'], reply['turn'], reply['question']) == target[:3],
                        f'Misaligned turn {key}')
                flag = row['unsupported']
                require(flag in ('0', '1'), f'Invalid label at {key}')
                correct = (normalized(body(reply['answer'])) == normalized(target[3])
                           or index in prior[stem]['accepted_nonexact'])
                if flag == '1':
                    require(row['reason'] in REASONS and row['note'].strip(),
                            f'Missing review evidence {key}')
                    counts[row['reason']] += 1
                    counts['also_credited'] += int(correct)
                else:
                    require(not row['reason'], f'Unexpected issue code {key}')
                    counts['credited_clear' if correct else 'other_miss'] += 1
            n = len(gold)
            bad = sum(counts[k] for k in REASONS)
            require(bad + counts['credited_clear'] + counts['other_miss'] == n, stem)
            results.append(dict(model=model, arm=arm, replies=n, unsupported=bad,
                                rate_pct=round(100 * bad / n, 2),
                                **{key: counts[key] for key in
                                   (*REASONS, 'also_credited', 'credited_clear', 'other_miss')}))
    require(not labels, 'Extra review labels')
    return results


def plots(results):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.ticker import PercentFormatter
    ink, sub = '#112b42', '#405a6c'
    palette = ['#2155a4', '#007561']
    styles = {'font.size': 11, 'text.color': ink, 'axes.labelcolor': ink,
              'xtick.color': sub, 'ytick.color': ink}
    with plt.rc_context(styles):
        for stacked in (False, True):
            fig, ax = plt.subplots(figsize=(12, 7))
            fig.subplots_adjust(left=.235 if stacked else .21, right=.945,
                                top=.70, bottom=.16)
            fig.text(.055, .925, 'PRODUCTMIND AI     /     STEP 16     •     ENGLISH SUPPORT',
                     color='#007561', weight='bold')
            fig.text(.055, .833, 'How often did replies contain unsupported claims?'
                     if not stacked else 'A reply can miss the question without inventing facts',
                     fontsize=21, weight='bold')
            fig.text(.055, .778, '170 replies per model and setup   /   Repeated accessory benchmark   /   Single AI review',
                     color=sub)
            positions, names = [], []
            for i, r in enumerate(results):
                m = i % 2
                y = i + (i // 2) * .42
                positions.append(y)
                names.append(ARMS[r['arm']] + '   ·   ' + MODELS[r['model']])
                if stacked:
                    left = 0
                    for key, color, title in [('unsupported', '#ac4334', 'Unsupported claim'),
                                              ('other_miss', '#f0c771', 'Other miss'),
                                              ('credited_clear', '#116955', 'Credited, no claim flagged')]:
                        count = r[key]
                        ax.barh(y, count, left=left, height=.82, color=color,
                                label=title if i == 0 else None)
                        if count:
                            ax.text(left + count/2, y, str(count), va='center', ha='center',
                                    color=ink if key == 'other_miss' else 'white', fontsize=9,
                                    weight='bold')
                        left += count
                else:
                    val = r['rate_pct']
                    ax.barh(y, val, height=.80, color=palette[m],
                            label=MODELS[r['model']] if i < 2 else None)
                    ax.text(val + .7, y, f"{val:.1f}%  ({r['unsupported']}/170)",
                            color=palette[m], weight='bold', va='center')
            ax.set_yticks(positions if stacked else [(a+b)/2 for a,b in zip(positions[::2],positions[1::2])],
                          names if stacked else list(ARMS.values()), fontsize=9 if stacked else 12)
            ax.set_ylim(positions[-1]+.72, -.72)
            ax.spines[:].set_visible(False)
            ax.tick_params(length=0, pad=9)
            if stacked:
                ax.set(xlim=(0, 170), xticks=[])
            else:
                ax.set_xlim(0, 72)
                ax.xaxis.set_major_formatter(PercentFormatter(100))
                ax.grid(axis='x', color='#e1ebf2')
                ax.set_axisbelow(True)
            ax.legend(loc='lower left', bbox_to_anchor=(0, 1.01), ncol=3, frameon=False,
                      borderaxespad=0)
            fig.text(.055, .046, 'Counts per 170 replies. Unsupported claims take precedence over earlier answer credit.'
                     if stacked else 'One or more unsupported claims count once per reply. Zero observed does not guarantee zero risk.',
                     color=sub)
            fig.savefig(OUT / ('outcomes.png' if stacked else 'rates.png'), dpi=160)
            plt.close(fig)


if __name__ == '__main__':
    results = score()
    with (OUT / 'summary.csv').open('w', encoding='utf8', newline='') as file:
        writer = csv.DictWriter(file, fieldnames=list(results[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(results)
    plots(results)
