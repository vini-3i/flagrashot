<p align="center">
  <img src="flagra/assets/banner.png" alt="FlagraShot. Apertou PrtSc, tá na mão." width="820">
</p>

O FlagraShot é um programa de print para Windows. Você aperta **PrtSc**, escolhe o pedaço da tela
que interessa e decide o que fazer: colar na conversa, salvar numa pasta ou riscar antes de mandar.

## Como instalar

1. Baixe o `FlagraSetup.exe` na [página de versões](https://github.com/vini-3i/flagrashot/releases/latest).
2. Dê dois cliques nele e em **Instalar**.

Não precisa ser administrador nem ter Python. O Windows pode reclamar que não conhece o programa,
porque o instalador não tem assinatura digital paga. Nesse caso, clique em **Mais informações** e
depois em **Executar assim mesmo**.

Versões novas se instalam sozinhas quando o app está parado. Se preferir escolher a hora, desligue
a opção em **Ajustes**: o menu passa a mostrar **Atualizar** e você clica quando quiser.

## O que dá para fazer

- Abrir o **painel**, pelo menu do ícone perto do relógio ou abrindo o programa de novo: capturar, rever os prints
  e mudar os ajustes num lugar só.
- Recortar a tela e copiar ou salvar em PNG ou JPG.
- Desenhar com caneta, linha, seta, marca-texto, texto e números de passo.
- Desenhar formas: retângulo, círculo, triângulo, losango e estrela.
- Mover e apagar um desenho já feito.
- Acertar o recorte no pixel com a lupa.
- Copiar o texto que aparece na imagem, com tabelas prontas para a planilha e o recuo do código, e conferir antes de colar.
- Procurar senhas, chaves, CPF, CNPJ, e-mail, telefone e cartão, revisar e cobrir de uma vez.
- Borrar uma parte da imagem.
- Gravar um GIF de até 30 segundos de uma área da tela, depois de uma contagem de 3 segundos, com opção de pausar. Ctrl+Shift+PrtSc abre direto nesse modo.
- Fixar um print por cima das outras janelas.
- Publicar uma imagem e receber um link, que sai do ar em 30 dias ou quando você apagar.
- Rever, copiar e apagar os últimos prints em **Meus prints**, no painel.
- Cobrir senha, documento ou qualquer dado com a **tarja**.
- Trocar o atalho (qualquer tecla), a pasta e o formato em **Ajustes**, no painel.
- Usar em português ou em inglês. O app segue o idioma do Windows e dá para trocar em **Ajustes**.
- Clicar numa janela para recortá-la, ou repetir a última área.
- Usar régua, holofote, balão de fala, carimbos, conta-gotas e qualquer cor.
- Ler QR Code, colocar moldura e marca d'água, e juntar vários prints numa imagem.
- Montar um passo a passo em imagem ou PDF.
- Cortar o GIF e mostrar cliques e atalhos na gravação.
- Marcar favoritos, arrastar um print para outro programa e limpar os antigos sozinho.
- Descobrir por que o PrtSc parou, em **O PrtSc não funciona?**, no painel

## Atalhos

| Tecla | O que faz |
|---|---|
| `Ctrl+C` ou `Enter` | copia |
| `Ctrl+S` | salva |
| `Ctrl+A` | pega o monitor inteiro |
| setas | movem a seleção (com `Shift`, 10 pixels por vez) |
| rodinha do mouse | muda a espessura do desenho |
| `Shift` ao arrastar | faz linha reta ou forma de lados iguais |
| dois cliques num texto | corrige o que você escreveu |
| `Ctrl+Z` / `Ctrl+Y` | desfaz e refaz |
| `Delete` | apaga o desenho selecionado |
| `Ctrl+T` | copia o texto da imagem |
| `Ctrl+Shift+T` | abre o texto lido para conferir e corrigir antes de colar |
| `Ctrl+L` | publica a imagem e copia o link |
| `Ctrl+P` | fixa na tela |
| `Esc` | sai |

Cada versão tem o que mudou em [CHANGELOG.md](CHANGELOG.md).

## Privacidade

Seus prints ficam no seu computador. O app usa a internet para ver se há versão nova e, só quando você
pede, para publicar um link. Aí a imagem vai para o site do FlagraShot, e quem tiver o link consegue ver, sem
senha. Não há conta, cadastro nem medição de uso, e qualquer pessoa pode conferir isso no código.

## Código aberto

Todo o código do programa está neste repositório. As partes que falam com a internet ou mexem no
Windows ficam em `flagra/services/updater.py`, `flagra/services/share.py` e `flagra/core/windows.py`. O que o app faz para se
proteger, e o que ainda não cobre, está em [docs/SEGURANCA.md](docs/SEGURANCA.md).

Para rodar a partir do código, com Python 3.13 ou mais novo:

```powershell
python -m venv .venv
```

```powershell
.venv\Scripts\python.exe -m pip install -r requirements.txt pyinstaller==6.22.3
```

```powershell
.venv\Scripts\python.exe main.py
```

Para gerar o seu próprio `FlagraSetup.exe` em `dist`:

```powershell
.venv\Scripts\python.exe tools\build.py
```

Achou um problema ou uma
falha de segurança? Abra um aviso em
[issues](https://github.com/vini-3i/flagrashot/issues).

## Licença

O código é distribuído sob a [GNU GPL versão 3](LICENSE): você pode usar, estudar, modificar e
redistribuir. Quem distribuir uma versão modificada precisa abrir o código dela sob a mesma licença.

O nome FlagraShot, o logo e a mascote Flash identificam este projeto e não são cedidos pela licença.
Uma versão modificada precisa usar outro nome e outra arte.

Componentes de terceiros mantêm as próprias licenças: Qt e PySide6 (LGPL v3), Python (PSF), Pillow
(MIT-CMU) e ZXing-C++ (Apache 2.0).

© 2026 FlagraShot
