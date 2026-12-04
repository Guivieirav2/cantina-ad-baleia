# Guia rápido – Cantina (para imprimir e deixar no balcão)

Feito depois da apresentação de 04/12/2026: as voluntárias gostaram do sistema,
mas pediram prática antes de usar no culto. Este guia e o modo de treino servem para isso.

## CAIXA (quem recebe o pagamento)
1. Toque no lanche ou bebida. Cada toque soma **+1**.
2. Errou? Toque em **–** ao lado do item.
3. Escolha como a pessoa pagou: **Dinheiro**, **Pix** ou **Cartão**.
4. Toque em **Confirmar pedido**.
5. Fale a **SENHA** grande que aparece na tela e anote no papel do cliente.

## COZINHA (quem prepara)
1. O pedido novo aparece sozinho, com um **apito**.
2. O mais antigo fica **no topo**. Faça nessa ordem.
3. Pedido com a etiqueta **ATRASADO** passou de 10 minutos: priorize.
4. Ficou pronto? Toque em **PRONTO** e chame a senha em voz alta.

## Se algo der errado
- A tela travou: feche e abra o endereço de novo. Nenhum pedido se perde.
- Sem internet ou o computador desligou: volte para a **ficha de papel** e avise a responsável.

## Treino antes do culto
Quem cuida do sistema roda, em um banco de treino (separado do real):

    CANTINA_DB=treino.db python scripts/cardapio_inicial.py
    CANTINA_DB=treino.db python scripts/dados_demonstracao.py
    CANTINA_DB=treino.db uvicorn app.main:app --host 0.0.0.0

Isso cria o cardápio e 3 pedidos de exemplo. Pratiquem montar pedidos no caixa e marcar como pronto
na cozinha quantas vezes quiserem. Depois, é só apagar o arquivo `treino.db`.
