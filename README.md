# Sistema de Pedidos da Cantina AD Catedral Baleia

MVP desenvolvido na disciplina **Projeto de Software** (Análise e Desenvolvimento de Sistemas – UDF) para a cantina da Igreja Assembleia de Deus Catedral Baleia (SGAS 910, Asa Sul, Brasília-DF).

## Problema

Hoje os pedidos são controlados em fichas de papel. O cliente paga no caixa e depois enfrenta uma segunda fila para avisar a cozinha, que só começa o preparo quando ele chega até ela. As fichas se perdem e nenhuma venda fica registrada, o que impede o balanço e o planejamento da compra de insumos.

## O que o sistema faz

| Requisito | Descrição |
|---|---|
| RF01 | O caixa registra o pedido tocando nos produtos e escolhe a forma de pagamento; o total é calculado no servidor. |
| RF02 | Cada pedido recebe uma senha sequencial, que recomeça em 1 todo dia. |
| RF03 | A tela da cozinha recebe o pedido **em tempo real** (WebSocket), com aviso sonoro e visual. |
| RF04 | A cozinha marca o pedido como pronto; a senha vai para a lista de chamadas. |
| RF05 | Relatório do dia: pedidos, vendas por produto, total por forma de pagamento e tempo médio até o pedido ficar pronto. |

Fora do escopo do MVP: integração com pagamento, controle de estoque, tela de gestão de cardápio e pedidos feitos pelo próprio cliente.

## Arquitetura

Monólito em três camadas:

```
Navegador (celular)          Servidor (Python + FastAPI)            Dados
┌────────────────────┐  HTTP  ┌──────────────────────────┐        ┌──────────┐
│ caixa / cozinha /  │ ─────► │ app/main.py   (rotas)    │        │          │
│ relatório (HTML,   │        │ app/services.py (regras) │ ─────► │ SQLite   │
│ CSS, JS)           │ ◄───── │ app/repository.py (SQL)  │        │ cantina.db│
└────────────────────┘  WS    └──────────────────────────┘        └──────────┘
```

- `app/services.py`: regras de negócio (total, senha do dia, status, relatório). Não conhece HTTP nem SQL.
- `app/repository.py`: única parte que executa SQL, sempre com parâmetros.
- `app/security.py`: hash do PIN (PBKDF2-HMAC-SHA256, 600 mil iterações, sal aleatório), sessões e bloqueio após 5 tentativas.

## Como rodar

Requer Python 3.12 ou superior.

```bash
pip install -r requirements.txt
python scripts/gerar_hash_pin.py        # digite o PIN da equipe e copie o resultado
export CANTINA_PIN_HASH='resultado-do-comando-acima'
python scripts/cardapio_inicial.py      # cadastra o cardápio de exemplo
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Os celulares da equipe acessam `http://IP-DO-NOTEBOOK:8000` pela rede Wi-Fi da cantina. Em produção, defina também `CANTINA_ENV=producao` (desliga a documentação automática da API e marca o cookie como seguro para uso com HTTPS).

Variáveis de ambiente (veja `variaveis-ambiente.exemplo`):

| Variável | Uso |
|---|---|
| `CANTINA_PIN_HASH` | hash do PIN da equipe (nunca o PIN em si) |
| `CANTINA_DB` | caminho do arquivo do banco (padrão `cantina.db`) |
| `CANTINA_ENV` | `producao` para o ambiente real |

**Backup:** copie o arquivo `cantina.db` ao fim de cada dia de funcionamento.

## Testes

```bash
pip install -r requirements-dev.txt
python -m pytest -v
```

Os testes também rodam no GitHub Actions a cada push e pull request.

## Segurança

- PIN guardado só como hash PBKDF2 com sal (nunca em texto, MD5 ou SHA-1); comparação em tempo constante.
- Sessão em cookie `HttpOnly` e `SameSite=Strict`, expira em 12 h; o botão Sair invalida o token.
- Bloqueio de 5 minutos após 5 PINs errados.
- Validação de todas as entradas no servidor (Pydantic) e SQL parametrizado.
- Textos exibidos com `textContent` e cabeçalho `Content-Security-Policy` que bloqueia scripts embutidos.
- Nenhum dado pessoal de clientes é coletado.
