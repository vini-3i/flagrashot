# Segurança

## O que o app faz para se proteger

- Instala atualizações sozinho só com o app parado. Dá para desligar em Ajustes.
- O instalador baixado precisa vir do endereço exato deste repositório e bater com o SHA-256 publicado.
- Os programas do Windows são chamados pelo caminho completo.
- Nada roda como administrador, a não ser a correção da tecla no registro, que o Windows confirma antes.
- Sozinho, não envia prints nem dados: a única conexão é a consulta de versão.
- Uma imagem só sai do computador quando você publica um link, e o app pergunta antes da primeira vez.
- A chave que apaga cada link fica só no seu computador e não entra na cópia dos ajustes.
- O site refaz a imagem recebida, sem os dados extras do arquivo, e não aceita outro tipo de arquivo.
- A tarja é um bloco sólido, gravado por cima da imagem.
- Dados achados esperam revisão. Copiar, salvar ou fixar durante a revisão cobre o que está marcado.
- O borrão serve para esconder de vista, mas texto borrado pode ser adivinhado. Para sigilo, use a tarja.
- A gravação em GIF não passa pela procura de dados: confira o que está na área antes de gravar.
  A barra lembra disso durante a contagem, quando ainda dá para cancelar.

## O que ainda não está coberto

- Um link publicado não tem senha. Quem recebeu pode repassar ou guardar uma cópia da imagem.
- O instalador não tem assinatura digital. O SHA-256 protege contra arquivo corrompido ou trocado no
  caminho, mas não contra alguém que invada a conta do GitHub: com a atualização automática, uma
  versão falsa chegaria a todos sem clique. Use senha forte e verificação em duas
  etapas na conta.
- O teste da tecla PrtSc usa um gancho de teclado por até 10 segundos. Ele só olha se a tecla é o
  PrtSc e não guarda o que é digitado.

## Se algo quebrar

Falhas inesperadas ficam em `%LOCALAPPDATA%\Flagra\erros.log`, só no seu computador.
