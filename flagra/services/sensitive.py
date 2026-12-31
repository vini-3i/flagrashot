import re

# repetições com limite, senão um texto estranho trava a busca
PATTERNS = tuple(re.compile(pattern) for pattern in (
    r"[\w.+-]{1,64} ?@ ?[\w-]{1,63}(?: ?\. ?[\w-]{1,63}){1,8}",
    r"(?<!\d)\d{3} ?[.,]? ?\d{3} ?[.,]? ?\d{3} ?[-–]? ?\d{2}(?!\d)",
    r"(?<!\d)\d{2} ?\.? ?\d{3} ?\.? ?\d{3} ?/ ?\d{4} ?[-–]? ?\d{2}(?!\d)",
    r"\b[0-9A-Z]{2}\.[0-9A-Z]{3}\.[0-9A-Z]{3}/[0-9A-Z]{4}-\d{2}\b",
    # quatro anos seguidos não são um cartão
    r"(?<!\d)(?!(?:(?:19|20)\d\d[ -]?){4}(?!\d))(?:\d{4}[ -]?){3}\d{4}(?!\d)",
    r"(?<!\d)\d{1,2} ?\. ?\d{3} ?\. ?\d{3} ?[-–] ?[\dXx](?![\w])",
    r"(?<!\d)\d{5} ?[-–] ?\d{3}(?!\d)",
    r"(?<![\d.])(?:(?:25[0-5]|2[0-4]\d|1?\d?\d)\.){3}(?:25[0-5]|2[0-4]\d|1?\d?\d)(?![\d.])",
    r"(?i)\b(?:rg|cep|ag[eê]ncia|ag|conta(?: corrente| poupan[cç]a)?|c/c) ?[.:]? ?(?P<valor>\d[\d.-]{2,14}(?: ?[-–] ?[\dXx])?)(?!\w)",
    # o Windows costuma ler CVV como CW
    r"(?i)\b(?:cvv2?|cvc2?|cw) ?[.:]? ?(?P<valor>\d{3,4})(?!\d)",
    r"(?i)\b(?:nascimento|nasc|nascid[oa] em|birth ?date|date of birth) ?[.:]? ?(?P<valor>\d{1,2} ?[/.-] ?\d{1,2} ?[/.-] ?\d{2,4})",
    r"(?i)\b(?:rua|avenida|av\.?|travessa|alameda|rodovia|estrada) [^\d,]{3,60},? ?(?:n[ºo°.]{0,2} ?)?\d{1,5}\b.{0,60}",
    r"(?<!\d)(?:\+?55 ?)?\(?\d{2}\)? ?(?:9 ?)?\d{4}[- ]?\d{4}(?!\d)",
    r"(?i)\b[0-9a-f]{8} ?- ?[0-9a-f]{4} ?- ?[0-9a-f]{4} ?- ?[0-9a-f]{4} ?- ?[0-9a-f]{12}\b",
    # placa: a nova é inconfundível; a antiga só com o traço, senão "RTX 4090" viraria placa
    r"\b[A-Z]{3} ?\d[A-J]\d{2}\b",
    r"\b(?!ISO|NBR|USB|COD)[A-Z]{3}[-–]\d{4}\b",
    r"(?i)\bplaca ?[.:]? ?(?P<valor>(?=[a-z -]*\d)(?:[a-z\d]{3} ?[-–]? ?[a-z\d]{4}|[a-z\d]{4} [a-z\d]{3}))\b",
    r"000201\S{0,200}?(?i:br\.gov\.bcb\.pix).*",
    r"(?<![A-Za-z0-9])(?:sk-(?:ant|proj)-[\w-]{2,200} [\w-]{8,200}|sk-[\w-]{16,200}|gh[pousr]_\w{20,255}|github_pat_\w{20,255}|AKIA[0-9A-Z]{16}"
    r"|eyJ[\w-]{8,200}\.[\w-]{8,2000}\.[\w-]{1,700})",
    r"(?i)\b(?:senha|password|passwd|pwd|token|secret|api[ _-]?key|chave(?: pix)?)"
    r" ?[:=] ?(?P<valor>\S.*)",
))
LABEL = re.compile(r"(?i)^\W*(?:senha|password|token|api[ _-]?key|chave pix|cvv|cvc|data de nascimento)\W*$")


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
