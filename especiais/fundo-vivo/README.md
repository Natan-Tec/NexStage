# Fundo Vivo

Programa à parte (mas dentro do repositório do NexStage) que toca **vídeos de fundo em tela cheia no projetor**,
para ficar **por trás do Louvor JA** (que tem fundo transparente e a opção de ficar sempre na frente).
Só Python (biblioteca padrão) + HTML/CSS/JS, reaproveitando o `appwindow.py` do NexStage.

## Como usar
1. Rode `iniciar.bat` (Windows) ou `./iniciar.sh` (Linux/Mac). Abre o painel como janela própria (Chrome/Edge).
2. Coloque os vídeos na pasta mostrada no topo do painel (`~/FundoVivo/videos`) ou use **Adicionar vídeos**.
3. Escolha o monitor do projetor e clique em **Abrir projeção**. O botão fica vermelho; clique de novo para fechar.
4. Clique numa miniatura para trocar o fundo (a troca é suave). **Preto** apaga o fundo sem fechar a janela.
5. No Louvor JA, deixe o fundo transparente e marque "sempre na frente".

## Dicas
- Vídeos em H.264 (`.mp4`), 1080p e curtos, em loop, pesam bem pouco.
- O vídeo toca sem som: o áudio das músicas vem do Louvor JA.
- O último fundo escolhido é lembrado ao reabrir.
- Outra pasta: defina a variável `FUNDO_VIVO_HOME` (os vídeos ficam em `<pasta>/videos`).

## Controle pelo celular
1. No painel, clique em **Celular** e em **Ligar**. Aparece um QR code, o endereço e um PIN de 4 dígitos.
2. No celular (mesmo Wi-Fi), leia o QR code, digite o PIN e toque num vídeo para trocar o fundo. Também tem o botão **Preto**.
3. O celular troca o fundo, põe preto e tem o botão **Apresentar** (abre a projeção no projetor) e **Fechar**. Não envia nem exclui vídeos.
4. Depois de 5 PINs errados seguidos, o celular espera 1 minuto. **Gerar outro PIN** derruba os celulares já conectados.
5. Fica desligado até você ligar. Na primeira vez o Windows pode pedir permissão de rede: aceite em "Redes privadas".

## Programa (.exe)
Em Releases, procure a versão **Fundo Vivo** (pré-lançamento, separada do NexStage). O botão **Sair** do painel fecha tudo.
