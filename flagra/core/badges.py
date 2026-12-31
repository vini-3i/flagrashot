import json
from datetime import date

NEW, UPDATED, BETA = "NOVO", "ATUALIZADO", "BETA"
DAYS = 14

MEANING = {
    NEW: "Chegou há pouco. O selo sai depois de duas semanas.",
    UPDATED: "Mudou há pouco. O selo sai depois de duas semanas.",
    BETA: "Já funciona, mas ainda estamos ajustando. Pode errar.",
}

FEATURES = {
    "conta_gotas": (NEW, "0.1.12", "Conta-gotas", "Copia o código da cor de qualquer ponto da tela"),
    "janela": (NEW, "0.1.12", "Pegar a janela", "Um clique numa janela já recorta"),
    "editar": (NEW, "0.1.12", "Editar print salvo", "Em Meus prints, abra o menu e risque ou cubra"),
    "juntar": (NEW, "0.1.12", "Juntar prints", "Várias imagens numa só, em coluna ou lado a lado"),
    "qr": (NEW, "0.1.12", "Ler QR Code", "Copia o link ou texto de um código na tela"),
    "regua": (NEW, "0.1.12", "Régua", "Mede distâncias em pixels"),
    "holofote": (NEW, "0.1.12", "Holofote", "Escurece tudo menos o ponto importante"),
    "cores": (UPDATED, "0.1.12", "Cores e espessura", "Qualquer cor, e o app lembra a última"),
    "moldura": (NEW, "0.1.12", "Moldura para postar", "Margem lisa em volta da imagem"),
    "sons": (UPDATED, "0.1.12", "Notificações", "Escolha o som ou desligue em Ajustes"),
    "arrastar": (NEW, "0.1.12", "Arrastar para fora", "Puxe o print de Meus prints para outro programa"),
    "limpeza": (NEW, "0.1.12", "Limpeza automática", "Prints antigos vão sozinhos para a Lixeira"),
    "balao": (NEW, "0.1.12", "Balão de fala", "Um comentário apontando para o ponto"),
    "carimbo": (NEW, "0.1.12", "Carimbos", "Certo, errado, atenção e outros num clique"),
    "marca": (NEW, "0.1.12", "Marca d'água", "Seu nome ou logo no canto do print"),
    "ponteiro": (NEW, "0.1.12", "Ponteiro no print", "Ligue em Ajustes"),
    "passos": (NEW, "0.1.12", "Passo a passo", "Vários prints viram um tutorial em imagem ou PDF"),
    "favoritos": (NEW, "0.1.12", "Favoritos", "A estrela guarda o print e a limpeza não apaga"),
    "cortar": (NEW, "0.1.12", "Cortar o GIF", "Pare e corte o começo e o fim"),
    "cliques": (NEW, "0.1.12", "Cliques no GIF", "Mostre cliques e atalhos na gravação"),
    "ultima_area": (NEW, "0.1.12", "Repetir a última área", "Fotografa de novo o mesmo pedaço da tela"),
    "copiar_salvar": (NEW, "0.1.12", "Copiar ao salvar", "Ligue em Ajustes"),
    "backup": (NEW, "0.1.12", "Cópia dos ajustes", "Leve seus ajustes para outro computador"),
    "menu_ajustes": (UPDATED, "0.1.12", "Ajustes", "Menu lateral com uma área para cada assunto"),
    "link": (NEW, "0.1.16", "Publicar link", "Gera um link da imagem para mandar a quem quiser"),
    "texto": (NEW, "0.1.16", "Conferir o texto", "Corrija o texto lido da imagem antes de colar"),
    "retocar": (NEW, "0.1.16", "Mudar o que já desenhou", "Escolha o desenho e troque a cor, a espessura ou o texto"),
    "galeria_gif": (UPDATED, "0.1.16", "GIFs em Meus prints", "As gravações aparecem junto dos prints"),
    "atalho_livre": (NEW, "0.1.14", "Atalho do seu jeito", "Escolha qualquer tecla em Ajustes"),
    "dados": (BETA, "0.1.12", "Procurar dados", "Acha senhas e dados pessoais para você cobrir"),
    "gif": (BETA, "0.1.12", "Gravar GIF", "Grava uma área da tela por até 30 segundos"),
}


def _seen(config):
    try:
        seen = json.loads(config.get("selos") or "{}")
    except ValueError:
        return {}
    return seen if isinstance(seen, dict) else {}


def badge(config, feature, today=None):
    if feature not in FEATURES:
        return None
    kind, version = FEATURES[feature][:2]
    if kind == BETA:
        return kind
    today = today or date.today()
    key = f"{feature}@{version}"
    seen = _seen(config)
    try:
        first = date.fromisoformat(seen[key])
    except (KeyError, TypeError, ValueError):
        seen[key] = today.isoformat()
        config.set("selos", json.dumps(seen))
        return kind
    return kind if (today - first).days < DAYS else None


def current(config, today=None):
    found = ((feature, badge(config, feature, today)) for feature in FEATURES)
    return [(feature, kind) for feature, kind in found if kind]
