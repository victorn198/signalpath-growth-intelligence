# SignalPath Growth Intelligence

[Veja o cálculo, o recorte, os limites e um exemplo de cada métrica](docs/METRIC_RULES.pt-BR.md).

[Quais números têm confirmação independente na fonte](docs/SOURCE_PROOF.md).


[Demo pública](https://signalpath-growth-intelligence.pages.dev/) · [English](README.md) · [Leitura dos resultados](docs/ANALYSIS_READOUT.pt-BR.md)

Qual categoria merece uma investigação comercial? Nos últimos 30 dias da amostra pública da Google Merchandise Store, vestuário gerou **US$ 29.458 de US$ 56.324 em receita de itens (52,3%)**. Em Desempenho de Produtos, compare esse mix por canal ou dispositivo. O estudo usa dados históricos; não mede o impacto de uma campanha real.

![Visão executiva em português](docs/images/pt/overview.png)

## O que os números significam

A amostra do Google Analytics 4 cobre **1º de novembro de 2020 a 31 de janeiro de 2021**. A tabela de sessões resume 4.295.584 eventos em 360.974 linhas. No histórico completo, há 270.154 usuários observados, 360.129 pares distintos de usuário e sessão, 4.848 sessões com indicação de compra e US$ 362.110 em receita de itens.

- **Sessão com compra não é pedido.** O contador legado soma 168.235, dos quais 158.941 estão em linhas sem indicação de compra. O painel conta pares distintos de usuário e sessão com essa indicação. A base publicada não contém os identificadores de transação necessários para apurar pedidos únicos.
- **A receita vem dos itens comprados.** No histórico completo, a soma por sessão é US$ 55 maior. Ela serve para diagnosticar a diferença, não para somar mais vendas.
- **Alcance por evento não comprova abandono.** As etapas de jornada vêm de públicos independentes no período completo. Não mostram onde uma pessoa saiu do checkout. Um usuário pode aparecer em vários canais.
- **O retorno é observado dentro do recorte.** O usuário precisa aparecer em dias distintos no período e nos filtros selecionados. Isso não constitui uma coorte de aquisição nem mede retenção fora da amostra.

As regras estão no [catálogo de métricas](docs/METRIC_CATALOG.md), na [auditoria](docs/DATA_AUDIT.md) e nas [consultas com resultados](docs/audit-evidence.json).

## Rodar com os dados do repositório

Não é preciso ter uma conta do Google, baixar dados privados ou publicar o aplicativo.

```sh
npm ci
npm run dev
```

Escolha 7 ou 30 dias para comparar com a janela anterior de mesma duração. No histórico completo, o painel não inventa um período de comparação. As seis áreas cobrem visão executiva, jornada, aquisição, produtos, retorno e confiança nos dados. O idioma pode ser trocado no cabeçalho.

## Como funciona

React e ECharts exibem o painel. O DuckDB-WASM consulta dois arquivos Parquet no navegador. A tabela por sessão e dia responde sobre públicos; a tabela por produto e dia responde sobre receita. O [modelo diário em dbt](models/mart_growth_daily.sql) é uma referência separada, não um serviço necessário para rodar a demo.

O [contrato dos dados](docs/agent-context/marts/CONTEXT.md) explica a validação e a reconstrução com fontes explícitas. Para rodar o aplicativo e os testes, bastam os arquivos publicados. O [contrato da interface](docs/agent-context/experience/CONTEXT.md) cobre a verificação no navegador. Para mudanças nas duas partes, comece pelo [mapa do projeto](CONTEXT.md).

[Guia do painel](docs/DASHBOARD_GUIDE.pt-BR.md) · [Reconciliação dos dados](docs/POST_EXPORT_RECONCILIATION.md) · [Roteiro da demo](docs/DEMO_GUIDE.md) · [Contato do Victor](mailto:victorn198@outlook.com)
