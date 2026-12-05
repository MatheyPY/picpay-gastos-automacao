# 💸 Automação de Gastos PicPay → Planilha

Automação que conversa com o **assistente de IA do PicPay no WhatsApp**, pega meus gastos e organiza tudo numa **planilha**, sem precisar copiar nada na mão.

Feito com **n8n** + **Evolution API**, tudo rodando em **Docker** na minha máquina.

## 🎯 O problema

O PicPay tem um assistente no WhatsApp que responde sobre os gastos, mas não tem um jeito simples de exportar essas informações pra uma planilha e acompanhar mês a mês. Eu acabava anotando na mão ou simplesmente não acompanhava.

## 💡 A solução

![Workflow no n8n](docs/workflow-n8n.png)

O workflow tem duas partes:

**1. Pedir os dados (todo dia às 18h)**
1. Manda uma mensagem pro assistente do PicPay pedindo as transações
2. Espera 1 minuto
3. Pede o saldo dos cofrinhos

**2. Receber e organizar**
1. A Evolution API manda as mensagens recebidas pro n8n via webhook
2. Um filtro deixa passar só as mensagens do PicPay
3. Os gastos são formatados em tabela e o saldo dos cofrinhos é extraído
4. Tudo é gravado no Google Sheets (sem duplicar linhas)

```mermaid
flowchart LR
    subgraph Envio
        A[⏰ Todo dia 18h] --> B[Pede transações]
        B --> C[Espera 1 min]
        C --> D[Pede saldo dos cofrinhos]
    end
    D -.-> P[📱 Assistente PicPay<br/>no WhatsApp]
    B -.-> P
    subgraph Recebimento
        P -->|webhook Evolution API| E[Filtra mensagens do PicPay]
        E --> F[Formata transações]
        E --> G[Extrai saldo dos cofrinhos]
        F --> H[📊 Aba de transações]
        G --> I[📊 Aba de cofrinhos]
    end
```

## 🛠️ Tecnologias

| Ferramenta | Pra quê |
|---|---|
| [n8n](https://n8n.io) | Orquestra o fluxo |
| [Evolution API](https://github.com/EvolutionAPI/evolution-api) | Conecta o WhatsApp (open source, auto-hospedada) |
| Google Sheets | Guarda as transações e o saldo dos cofrinhos |
| Docker Compose | Sobe tudo com um comando |
| PostgreSQL + Redis | Banco e cache da Evolution API |

> Escolhi a Evolution API em vez de serviços pagos de WhatsApp porque é open source e roda local, sem custo mensal.

## 🚀 Como rodar

**Pré-requisitos:** Docker e Docker Compose.

```bash
git clone https://github.com/MatheyPY/picpay-gastos-automacao.git
cd picpay-gastos-automacao

cp .env.example .env
# edite o .env com suas chaves

docker compose up -d
```

Depois:

1. **Evolution API** (`http://localhost:8080`): crie uma instância e leia o QR Code com o WhatsApp
2. Configure o **webhook** da instância apontando pro n8n (`http://n8n:5678/webhook/...`)
3. **n8n** (`http://localhost:5678`): importe o workflow de `workflows/gastos-picpay.json`
4. No workflow, troque os placeholders:
   - `SUA_INSTANCIA` e `SUA_CHAVE_AQUI` nos nós **Pedir transações** e **Pedir saldo dos cofrinhos**
   - `55XXXXXXXXXXX` pelo número do assistente PicPay (nos dois nós HTTP e no filtro)
   - `ID_DA_SUA_PLANILHA` nos dois nós do Google Sheets
5. Crie uma planilha com as abas `Transacoes` e `Cofrinho`, conecte sua conta Google no n8n e ative o workflow

## 📁 Estrutura

```
.
├── docker-compose.yml      # n8n + Evolution API + Postgres + Redis
├── .env.example            # modelo das variáveis (sem segredos)
├── workflows/              # workflow do n8n (já limpo)
├── exemplos/
│   └── gastos-exemplo.csv  # planilha de exemplo com dados fictícios
└── docs/                   # prints e imagens
```

## 💬 Conversa com o assistente

O n8n pede os dados num formato fixo (`DATA|DESCRICAO|CATEGORIA|TIPO|VALOR`), o que deixa a resposta fácil de processar.

<img src="docs/whatsapp-picpay.png" width="320" alt="Conversa com o PicPay AI no WhatsApp">

## 📊 A planilha

Os dados caem no Google Sheets, onde fórmulas montam um painel completo (valores borrados):

| Painel | Gráficos |
|---|---|
| ![Painel](docs/planilha-painel.png) | ![Gráficos](docs/planilha-graficos.png) |

Abas principais:
- **Painel** — gastos, entradas e saldo do mês, gastos por categoria, maiores gastos e onde mais compro
- **Gráficos** — entradas x gastos por mês, gasto acumulado, gastos por dia da semana, evolução dos cofrinhos
- **Rendimento** — quanto cada cofrinho rendeu no mês e desde o início
- **Resumo mensal** e **Orçamento** — histórico por mês e alerta quando uma categoria passa do limite
- **Apoio** — regras pra reclassificar transações pela descrição
- **Transações** e **Cofrinho** — dados brutos gravados pelo n8n

## 📄 Exemplo dos dados brutos

Dados fictícios — veja [`exemplos/gastos-exemplo.csv`](exemplos/gastos-exemplo.csv).

| data | descricao | categoria | valor |
|---|---|---|---|
| 2026-11-02 | Mercado Bom Preço | Mercado | 187,45 |
| 2026-11-03 | Posto Central | Transporte | 120,00 |
| 2026-11-07 | Conta de luz | Contas | 143,62 |

## 🔒 Segurança

- Nenhuma chave, telefone ou gasto real vai pro repositório (`.env` e dados ficam no `.gitignore`)

## ⚠️ Limitações

- **Depende de uma IA respondendo no formato certo.** Até agora o assistente do PicPay sempre respondeu no padrão pedido, mas como é uma IA, isso pode mudar. Por garantia, o código valida cada linha (data, tipo, valor) e descarta o que não bate, inclusive as linhas de exemplo do próprio pedido.
- **Janela de 3 dias = tolerância a falhas.** Cada transação é pedida em 3 dias seguidos. Se um dia falhar (resposta fora do padrão, PC desligado, WhatsApp fora do ar), os dados entram normalmente no dia seguinte — só se perde algo com 3 falhas seguidas. Como a mesma transação chega mais de uma vez, o Google Sheets usa `appendOrUpdate` com um `id` montado a partir dos dados dela, e aí ela não se repete.
- **Usa uma API não oficial do WhatsApp.** A Evolution API não é a API oficial da Meta, então existe risco de bloqueio do número. Uso num número pessoal e com poucas mensagens por dia.
- **Precisa da máquina ligada.** n8n e Evolution rodam localmente: se o PC estiver desligado às 18h, o disparo daquele dia não acontece (as transações são recuperadas no dia seguinte, pela janela de 3 dias; o saldo dos cofrinhos daquele dia não).
- **Nomes dos cofrinhos fixos no código.** Pra usar com outros cofrinhos, é preciso ajustar a lista no nó *Extrair saldo dos cofrinhos*.

## 🗺️ Próximos passos

- [ ] Gráficos por categoria
- [ ] Resumo mensal automático enviado no WhatsApp
- [ ] Rodar 24/7 num servidor caseiro

## 📝 Licença

[MIT](LICENSE)

## 👤 Autor

**Matheus** — Itapoá, SC
[LinkedIn](https://www.linkedin.com/in/matheus-marques-610046198/) · [GitHub](https://github.com/MatheyPY)
