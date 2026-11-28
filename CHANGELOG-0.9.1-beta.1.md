# NexStage 0.9.1-beta.1 (pré-lançamento)

> Versão de teste. Quem usa a versão estável não recebe este aviso de atualização.

## Janelas próprias, sem abrir o navegador
- O controlador agora abre como **aplicativo**: janela sem barra de endereço nem abas, usando o Chrome ou Edge já instalado (perfil separado só do NexStage).
- Nova seção em **Ajustes → Janelas do NexStage**: escolher o monitor e abrir a **projeção em tela cheia** direto pelo NexStage, ou fechar.
- Se o Chrome/Edge não for encontrado, tudo continua como antes (aba do navegador padrão). Dá para desligar a opção em Ajustes.
- Novas ações nas **Automações**: "Abrir janela de projeção" (com escolha de monitor) e "Fechar janela de projeção".
- Correção: as automações agora também rodam no programa instalado (antes só rodavam ao executar `server.py`).
- Observação: por usar um perfil novo, o controlador pode pedir de novo algumas permissões do navegador.

## Para testar
- Em PC com mais de um monitor e escala diferente (125%/150%), confira se a projeção cai no monitor escolhido.
- Se algo falhar, desligue "Abrir o controlador como aplicativo" em Ajustes e avise.
