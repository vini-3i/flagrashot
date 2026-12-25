import re

# repetições com limite, senão um texto estranho trava a busca
PATTERNS = tuple(re.compile(pattern) for pattern in (
    r"[\w.+-]{1,64} ?@ ?[\w-]{1,63}(?: ?\. ?[\w-]{1,63}){1,8}",
    r"(?<!\d)\d{3} ?[.,]? ?\d{3} ?[.,]? ?\d{3} ?[-–]? ?\d{2}(?!\d)",
    r"(?<!\d)\d{2} ?\.? ?\d{3} ?\.? ?\d{3} ?/ ?\d{4} ?[-–]? ?\d{2}(?!\d)",
    r"\b[0-9A-Z]{2}\.[0-9A-Z]{3}\.[0-9A-Z]{3}/[0-9A-Z]{4}-\d{2}\b",
    r"(?<!\d)(?:\d{4}[ -]?){3}\d{4}(?!\d)",
    r"(?<!\d)(?:\+?55 ?)?\(?\d{2}\)? ?(?:9 ?)?\d{4}[- ]?\d{4}(?!\d)",
    r"(?i)\b[0-9a-f]{8} ?- ?[0-9a-f]{4} ?- ?[0-9a-f]{4} ?- ?[0-9a-f]{4} ?- ?[0-9a-f]{12}\b",
    r"000201\S{0,200}?(?i:br\.gov\.bcb\.pix).*",
    r"(?<![\w-])(?:sk-[\w-]{16,200}|gh[pousr]_\w{20,255}|github_pat_\w{20,255}|AKIA[0-9A-Z]{16}"
    r"|eyJ[\w-]{8,200}\.[\w-]{8,2000}\.[\w-]{1,700})",
    r"(?i)\b(?:senha|password|passwd|pwd|token|secret|api[ _-]?key|chave(?: pix)?)"
    r" ?[:=] ?(?P<valor>\S.*)",
))
LABEL = re.compile(r"(?i)^\W*(?:senha|password|token|api[ _-]?key|chave pix)\W*$")


def is_label(words):
    return bool(LABEL.match(" ".join(words)))


def find(words):
    line = " ".join(words)
    spans, start = [], 0
    for word in words:
        spans.append((start, start + len(word)))
        start += len(word) + 1
    hits = set()
    for pattern in PATTERNS:
        for match in pattern.finditer(line):
            first, last = match.span("valor") if "valor" in pattern.groupindex else match.span()
            hits.update(i for i, (a, b) in enumerate(spans) if a < last and b > first)
    return sorted(hits)
