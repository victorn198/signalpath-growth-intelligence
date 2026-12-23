# Guia de métricas do SignalPath

Exceto quando marcadas como arquivadas, as métricas usam a janela inclusiva, canal, dispositivo, país e detalhamento atuais. Janelas de 7 e 30 dias terminam na última data global de sessões, mesmo em segmentos vazios. A comparação usa a janela completa imediatamente anterior; o histórico não tem comparação.

Salvo indicação de histórico completo, os exemplos usam 02/01/2021 a 31/01/2021 sem filtros. Fontes: amostra de e-commerce ofuscada do Google GA4, publicada em dois Parquets agregados; os IDs de eventos e os registros identificáveis de transações não estão disponíveis aqui.

## Usuários observados

- **O que conta:** Um ID de usuário observado nos registros de sessão do recorte.
- **Cálculo e unidade:** Contagem distinta de user_id; IDs, não sessões.
- **Limites e exceções:** Exclui IDs nulos. Não é a métrica de usuários ativos/engajados do GA4 nem identifica a pessoa entre dispositivos.
- **Exemplo de referência:** 92.825 IDs observados em 30 dias.
- **Conferir a fonte:** [mart_growth_sessions.parquet](../public/data/mart_growth_sessions.parquet), [martQueries.ts](../src/martQueries.ts)

## Sessões distintas

- **O que conta:** Um par usuário–sessão na janela, mesmo quando aparece em vários dias.
- **Cálculo e unidade:** Contagem distinta de (user_id, session_id). Unidade: sessões.
- **Limites e exceções:** Exclui pares com qualquer chave nula; as linhas armazenadas não são visitas.
- **Exemplo de referência:** 116.075 sessões em 116.307 linhas do mart de sessões.
- **Conferir a fonte:** [mart_growth_sessions.parquet](../public/data/mart_growth_sessions.parquet), [martQueries.ts](../src/martQueries.ts)

## Compradores

- **O que conta:** Usuários distintos com ao menos um registro purchased=true.
- **Cálculo e unidade:** Conta user_id distinto com marcação; unidade: IDs de comprador.
- **Limites e exceções:** Exclui IDs nulos; várias compras de um usuário contam uma vez. Não usa o contador legado.
- **Exemplo de referência:** 1.057 compradores em 30 dias.
- **Conferir a fonte:** [mart_growth_sessions.parquet](../public/data/mart_growth_sessions.parquet), [martQueries.ts](../src/martQueries.ts)

## Sessões com compra

- **O que conta:** Um par usuário–sessão distinto com compra na janela.
- **Cálculo e unidade:** Conta (user_id, session_id) distinto onde purchased=true.
- **Limites e exceções:** Exclui chaves nulas. Não representa transações: os marts publicados não têm IDs de pedido utilizáveis.
- **Exemplo de referência:** 1.103 sessões com compra em 30 dias; 4.848 nos 92 dias completos.
- **Conferir a fonte:** [mart_growth_sessions.parquet](../public/data/mart_growth_sessions.parquet), [martQueries.ts](../src/martQueries.ts)

## Conversão de usuários

- **O que conta:** As duas populações são usuários distintos da mesma janela e segmento.
- **Cálculo e unidade:** 100 × compradores / usuários observados (%).
- **Limites e exceções:** Sem denominador: indefinida (—). Sem compradores, mas com usuários: 0%. Não mede sessões nem conclusão de checkout.
- **Exemplo de referência:** 1.057 / 92.825 = 1,14%.
- **Conferir a fonte:** [mart_growth_sessions.parquet](../public/data/mart_growth_sessions.parquet), [martQueries.ts](../src/martQueries.ts)

## Receita de itens

- **O que conta:** Todos os registros do mart de produtos nas mesmas datas e segmento.
- **Cálculo e unidade:** Soma de revenue do mart de produtos, em USD; não é por pedido nem lucro.
- **Limites e exceções:** Sem linhas ou valores não nulos: 0. A receita legada de sessões nunca é somada à dos itens.
- **Exemplo de referência:** USD 56.324 em 30 dias; Apparel representa 29.458 / 56.324 = 52,30%.
- **Conferir a fonte:** [mart_growth_products.parquet](../public/data/mart_growth_products.parquet), [martQueries.ts](../src/martQueries.ts)

## Unidades e ocorrências produto-pedido

- **O que conta:** Produto, categoria, data e dimensões de aquisição; tabela ordena até 20 produtos por receita.
- **Cálculo e unidade:** Soma units; separadamente, soma orders por produto/categoria. Uma cesta pode aparecer em vários produtos.
- **Limites e exceções:** Sem linhas: 0 unidades. Não infira pedidos únicos, tamanho de cesta nem totais do mart pelo top 20.
- **Exemplo de referência:** Mart completo dos 30 dias: 3.368 unidades e 2.663 ocorrências produto-pedido.
- **Conferir a fonte:** [mart_growth_products.parquet](../public/data/mart_growth_products.parquet), [martQueries.ts](../src/martQueries.ts)

## Eventos de origem

- **O que conta:** Eventos representados nas linhas sessão-dia; não são clientes, sessões nem linhas armazenadas.
- **Cálculo e unidade:** Soma events no mart de sessões; unidade: eventos de origem.
- **Limites e exceções:** Sem linhas: 0. Quantidade representa a fonte arquivada, não certificação independente dos eventos brutos.
- **Exemplo de referência:** 1.188.051 eventos em 116.307 linhas; histórico: 4.295.584 eventos em 360.974 linhas.
- **Conferir a fonte:** [mart_growth_sessions.parquet](../public/data/mart_growth_sessions.parquet), [martQueries.ts](../src/martQueries.ts)

## Dias cobertos

- **O que conta:** Datas com ao menos uma linha no mart de sessões do recorte.
- **Cálculo e unidade:** Conta event_date distinto (dias presentes), não o tamanho da janela.
- **Limites e exceções:** Segmento vazio tem zero dias cobertos, mesmo com janela fixa.
- **Exemplo de referência:** 30 datas na janela padrão; 92 no histórico.
- **Conferir a fonte:** [mart_growth_sessions.parquet](../public/data/mart_growth_sessions.parquet), [martQueries.ts](../src/martQueries.ts)

## Usuários em vários dias e retornos diários

- **O que conta:** Um usuário distinto ativo em duas ou mais datas do recorte; o detalhe exige ambas no segmento.
- **Cálculo e unidade:** Conta usuários com mais de uma event_date distinta. Série diária: IDs distintos depois da primeira data no recorte.
- **Limites e exceções:** Exclui IDs nulos e visitas anteriores à janela. A série começa em zero; a soma mede usuários-dia recorrentes, não pessoas.
- **Exemplo de referência:** 8.046 usuários recorrentes; primeiro dia da janela = 0 usuários-dia recorrentes.
- **Conferir a fonte:** [mart_growth_sessions.parquet](../public/data/mart_growth_sessions.parquet), [martQueries.ts](../src/martQueries.ts)

## Taxa de recorrência e diferença de retorno

- **O que conta:** Todos os usuários observados nas mesmas datas e segmento.
- **Cálculo e unidade:** 100 × recorrentes / observados. Dia único = usuários − recorrentes; diferença = 100% − taxa. Alcance por recorrente = usuários / recorrentes.
- **Limites e exceções:** Razão indefinida (—) com denominador zero. Atividade na janela, não recompra, churn ou retenção de coorte.
- **Exemplo de referência:** 8.046 / 92.825 = 8,67%; 84.779 usuários apareceram em apenas um dia.
- **Conferir a fonte:** [mart_growth_sessions.parquet](../public/data/mart_growth_sessions.parquet), [martQueries.ts](../src/martQueries.ts), [innovation.tsx](../src/innovation.tsx)

## Alcance arquivado da jornada e diferenças

- **O que conta:** Audiência independente de cada evento na fonte completa (01/11/2020 a 31/01/2021), NÃO a população filtrada.
- **Cálculo e unidade:** Usuários e reach_pct vêm do arquivo original. Diferença adjacente = diferença absoluta das contagens; relativa = 100 × diferença / contagem anterior.
- **Limites e exceções:** O denominador exato do percentual original não foi arquivado. Não substitua por usuários filtrados nem infira abandono sequencial. Base anterior zero: diferença relativa indefinida.
- **Exemplo de referência:** Início 267.116 vs visualização 61.252: diferença de 205.864 (77,07%). Alcance arquivado: 99,1% vs 22,7%.
- **Conferir a fonte:** [reference-export.json](../pipeline/reference-export.json), [innovation.tsx](../src/innovation.tsx)

## Eficiência da jornada

- **O que conta:** Mesmas datas e dimensões nos dois marts. Razões descritivas.
- **Cálculo e unidade:** Sessões / usuários; sessões com compra / compradores; receita de itens / sessões com compra (USD por sessão).
- **Limites e exceções:** Denominador zero não fornece média (—); não é ticket por pedido nem atribuição causal.
- **Exemplo de referência:** 116.075 / 92.825 = 1,25 sessões/usuário; 1.103 / 1.057 = 1,04 sessões/comprador; USD 56.324 / 1.103 = 51,06.
- **Conferir a fonte:** [mart_growth_sessions.parquet](../public/data/mart_growth_sessions.parquet), [mart_growth_products.parquet](../public/data/mart_growth_products.parquet), [innovation.tsx](../src/innovation.tsx)

## Confiança e reconciliação

- **O que conta:** Diagnósticos nas mesmas datas: linhas sessão-dia e registros de produto.
- **Cálculo e unidade:** Divergência = soma(receita de sessões) − soma(receita de itens), USD. Contador sem marca = soma(purchases) onde purchased=false. Prontidão: eventos e dias > 0.
- **Limites e exceções:** Receita legada pode repetir entre datas; contador inconsistente não é pedidos. Janela populada permite descrição, não certificação da fonte bruta.
- **Exemplo de referência:** USD 56.375 − USD 56.324 = USD 51. Contador sem marca: 49.402.
- **Conferir a fonte:** [mart_growth_sessions.parquet](../public/data/mart_growth_sessions.parquet), [mart_growth_products.parquet](../public/data/mart_growth_products.parquet), [martQueries.ts](../src/martQueries.ts)

## Variação temporal, índices e dispersão

- **O que conta:** Cards comparam períodos adjacentes completos e iguais; os gráficos incluem todas as datas, com zero quando não há registro.
- **Cálculo e unidade:** Variação relativa = 100 × (atual − anterior) / abs(anterior). Índice = 100 × dia / dia inicial. Variação diária usa o dia anterior. Média = soma / dias no calendário; CV = desvio padrão populacional / média.
- **Limites e exceções:** Sem comparação no histórico ou com base zero; estabilidade é descritiva, não detecção de anomalias. Primeiro ao último requer dois pontos e início não zero.
- **Exemplo de referência:** Usuários em 30 dias: (92.825 − 99.543) / 99.543 = −6,75%.
- **Conferir a fonte:** [mart_growth_sessions.parquet](../public/data/mart_growth_sessions.parquet), [components.tsx](../src/components.tsx), [innovation.tsx](../src/innovation.tsx)

## Ranking de segmentos e concentração

- **O que conta:** Agrupa por canal/dispositivo/país exibido ou categoria de produto. Um usuário pode estar em vários grupos.
- **Cálculo e unidade:** Participação = grupo / soma de todos; top 3 = soma dos três maiores / total; variação em pontos percentuais. Ranking de conversão/retorno por taxa decrescente; 4 maiores variações absolutas atual − anterior.
- **Limites e exceções:** Barras mostram até 8, mas o denominador usa todos. Ranking da taxa exige ≥100 usuários e ≥5 compradores para conversão; sem amostra elegível não há ranking. Não representa atribuição exclusiva.
- **Exemplo de referência:** Apparel: USD 29.458 / total USD 56.324 = 52,30%. Com 100 usuários e 4 compradores a taxa existe, mas fica fora do ranking de conversão.
- **Conferir a fonte:** [mart_growth_products.parquet](../public/data/mart_growth_products.parquet), [martQueries.ts](../src/martQueries.ts), [innovation.tsx](../src/innovation.tsx), [components.tsx](../src/components.tsx)

## Simulações

- **O que conta:** Aumento de 1–30% sobre a base selecionada; não cria observações.
- **Cálculo e unidade:** Conversão/retorno: simulado = mín(usuários, base × (1+aumento)); incremento = simulado − base. Receita e sessões da jornada acompanham a variação de compradores. Aquisição escala compradores/receita linearmente; produtos somam receita do líder × aumento ao total.
- **Limites e exceções:** Mantém mix e receita por comprador constantes. Não prova causalidade nem prevê resultados ou retenção futura.
- **Exemplo de referência:** Apparel +10%: USD 29.458 × 0,10 = USD 2.945,80 adicionais; total simulado USD 59.269,80.
- **Conferir a fonte:** [mart_growth_products.parquet](../public/data/mart_growth_products.parquet), [innovation.tsx](../src/innovation.tsx)
