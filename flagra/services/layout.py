import cmath
import math
import re
from statistics import median, median_low

TABLE_WORDS, TABLE_FULL = 4, 0.7
CENTS = re.compile(r"\bRS (?=\d{1,3}(?:\.\d{3})*,\d{2}\b)")


class Line:
    def __init__(self, words):
        self.words = words
        self.left = min(box.left() for _, box in words)
        self.right = max(box.right() for _, box in words)
        self.top = min(box.top() for _, box in words)
        self.bottom = max(box.bottom() for _, box in words)
        self.height = self.bottom - self.top

    def text(self):
        return " ".join(word for word, _ in self.words)

    def same_row(self, other):
        shared = min(self.bottom, other.bottom) - max(self.top, other.top)
        return shared > 0.5 * min(self.height, other.height)


def _split(words):
    """Corta a linha onde o vão é grande demais para ser um espaço."""
    size = sum(box.width() for _, box in words) / sum(len(word) for word, _ in words)
    parts = [[words[0]]]
    for before, word in zip(words, words[1:]):
        if word[1].left() - before[1].right() > size * 3.5:
            parts.append([])
        parts[-1].append(word)
    return [Line(part) for part in parts]


def _advance(words):
    """Largura de cada letra quando a fonte é de largura fixa, senão None."""
    long = [(word, box) for word, box in words if len(word) >= 3]
    if len(words) < 6 or len(long) < 4:
        return None
    size = median(box.width() / len(word) for word, box in long)
    best = (0.0, None)
    for step in range(41):
        advance = size * (0.95 + step * 0.005)
        fits = sum(abs(box.width() / advance - len(word)) < 0.5 for word, box in long)
        if fits < 0.9 * len(long):
            continue
        focus = abs(sum(cmath.exp(2j * math.pi * box.left() / advance) for _, box in words)) / len(words)
        best = max(best, (focus, advance))
    return best[1] if best[0] > 0.8 else None


def _code(lines, advance):
    start = min(line.left for line in lines)
    normal = median_low([after.top - before.top for before, after in zip(lines, lines[1:])] or [1])
    rows = []
    for before, line in zip([lines[0], *lines], lines):
        if line.top - before.top > normal * 1.6:
            rows.append("")
        text = ""
        for word, box in line.words:
            column = round((box.left() - start) / advance)
            if text and column <= len(text) and text[-1].isalnum() and word[0].isalnum():
                return None  # grudaria duas palavras: a fonte não é de largura fixa
            text += " " * (column - len(text)) + word
        rows.append(text)
    return rows


def _columns(rows):
    spans = []
    for line in sorted((line for row in rows for line in row), key=lambda line: line.left):
        if spans and line.left < spans[-1][1]:
            spans[-1][1] = max(spans[-1][1], line.right)
        else:
            spans.append([line.left, line.right])
    return spans


def _table(rows):
    """Linhas da tabela separadas por tabulação, ou None se for texto em colunas."""
    if len(rows) < 2:
        return None
    spans = _columns(rows)
    cells = [[[line for line in row if left <= line.left < right] for left, right in spans] for row in rows]
    sizes = [median(sum(len(line.words) for line in row[index]) for row in cells if row[index])
             for index in range(len(spans))]
    if len(spans) < 2 or max(sizes) > TABLE_WORDS or (len(spans) == 2 and min(sizes) > 2):
        return None
    if sum(bool(cell) for row in cells for cell in row) < TABLE_FULL * len(spans) * len(cells):
        return None
    return ["\t".join(" ".join(line.text() for line in cell) for cell in row) for row in cells]


def _rows(lines):
    rows = []
    for line in sorted(lines, key=lambda line: line.top + line.bottom):
        if rows and rows[-1][-1].same_row(line):
            rows[-1].append(line)
        else:
            rows.append([line])
    return [sorted(row, key=lambda line: line.left) for row in rows]


def _tables(lines):
    rows, run, found = _rows(lines), [], []
    for index, row in enumerate(rows):
        gap = run and index + 1 < len(rows) and len(rows[index + 1]) > 1  # célula vazia no meio
        if len(row) > 1 or gap:
            run.append(row)
            continue
        found.append(run)
        run = []
    for run in (*found, run):
        text = _table(run)
        if text:
            yield [line for row in run for line in row], text


def _paragraphs(lines):
    """Junta as linhas, com uma vazia onde o espaço entre elas é bem maior que o normal."""
    steps = [after.top - before.top if after.left < before.right and before.left < after.right else 0
             for before, after in zip(lines, lines[1:])]
    known = [step for step in steps if step > 0]
    # com poucas linhas não há espaço normal para comparar: vale a altura da letra
    limit = median_low(known) * 1.6 if len(known) > 2 else median(line.height for line in lines) * 2.4
    text = []
    for line, step in zip(lines, [0, *steps]):
        if step > limit:
            text.append("")
        text.append(line.text())
    return text


def to_text(lines):
    """Texto na ordem de leitura, com tabelas, recuo de código e parágrafos."""
    lines = [words for words in lines if words]
    if not lines:
        return ""
    advance = _advance([word for words in lines for word in words])
    if advance:
        rows = _rows([Line(words) for words in lines])
        code = _code([Line([word for line in row for word in line.words]) for row in rows], advance)
        if code:
            return "\n".join(code)
    parts = [part for words in lines for part in _split(words)]
    tables = {id(cells[0]): (cells, text) for cells, text in _tables(parts)}
    used = {id(line) for cells, _ in tables.values() for line in cells}
    blocks, plain = [], []
    for line in parts:
        if id(line) in tables:
            blocks += [_paragraphs(plain)] if plain else []
            blocks.append(tables[id(line)][1])
            plain = []
        elif id(line) not in used:
            plain.append(line)
    blocks += [_paragraphs(plain)] if plain else []
    return CENTS.sub("R$ ", "\n".join(line for block in blocks for line in block))


def is_code(text):
    return "\n " in text


def unwrap(text):
    """Desfaz as quebras no meio da frase. Parágrafos, tabelas e código ficam como estão."""
    if "\t" in text or is_code(text):
        return text
    text = re.sub(r"(?<=[^\W\d_])-\n(?=[a-zà-ÿ])", "", text)
    return re.sub(r"(?<!\n)\n(?!\n)", " ", text)
