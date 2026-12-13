# NexStage 0.9.2-beta.2 (pré-lançamento)

Novo em relação à 0.9.1:
- **Atalhos configuráveis:** Configurações → "Atalhos do teclado". `F5` abre e fecha o telão; dá para trocar a tecla de cada ação, limpar e restaurar o padrão.
- **Encerrar NexStage:** botão nas configurações que fecha o programa por completo (servidor, projeção e painel).
- **Linux:** atalho "Encerrar NexStage" no menu de aplicativos (instalador novo).
- Atalho de tela preta/limpar/projetar agora exige a tecla exata (Shift + B não faz mais nada).

# NexStage 0.9.1

Esta versão reúne tudo o que foi testado nas betas 0.9.1-beta.1 e 0.9.2-beta.1.

## Janelas do NexStage
- O controlador abre como **aplicativo** (sem barra de endereço nem abas), usando o Chrome ou Edge já instalado. Se não achar, abre no navegador padrão como antes. Dá para desligar em Ajustes.
- **Abrir telão** abre a projeção em tela cheia no monitor escolhido em Ajustes; com a projeção aberta o botão fica **vermelho** e vira **Fechar telão**.
- Em Ajustes → "Janelas do NexStage": escolha do monitor, **Modo leve** (sem animações, sombras e desfoque) e **Um único navegador** (experimental, economiza memória).

## Layout do controlador
- A **prévia pequena** agora mostra só o que está no telão (no ar, fora do ar ou preto). A chave "Saída / Preparado" foi removida.
- A **prévia grande** mostra tudo o que está sendo preparado: letra, versículo, relógio ou cronômetro, e ocupa mais espaço.

## Menos memória
- Fundos: imagens grandes aparecem como miniatura leve (480 px).
- Prévias de relógio e cronômetro pausam com a janela escondida.
- O navegador do NexStage abre sem extensões, sincronização e rede em segundo plano.

## Automações (parte 1)
- Nova aba **Automações** (QUANDO → SE → ENTÃO) com horários, condições simples, ações de fundo, logo, relógio, mensagem, cronômetro, tela preta, limpar tela e esperar. Também há as ações **Abrir/Fechar janela de projeção**.
- Correção: as automações agora rodam também no programa instalado (antes só rodavam ao executar `server.py`).
- O controlador acompanha mudanças feitas pelo servidor, para nada ser desfeito por engano.

## Atualização
- Versões beta (ex.: 0.9.1-beta.1) valem menos que a estável de mesmo número.
