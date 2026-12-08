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

## Fora desta versão
- Controle pelo celular (fica para depois).
