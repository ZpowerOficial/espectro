# EP7c3b — Socialismo Guildista: fontes adicionais e identificabilidade da medição

Data: 28 de novembro de 2026. Complemento individual ao dossiê EP7c3a, sem mudar outras correntes.

## 1. Conferência adicional de fontes

### G. D. H. Cole, *Guild Socialism Re-Stated*

Fac-símile: [edição digitalizada](https://commons.wikimedia.org/wiki/File%3AGuild_socialism_re-stated_%28IA_guildsocialismre00coleiala%29.pdf).
A folha de rosto e o verso confirmam Leonard Parsons, Londres, primeira publicação em outubro de 1920 e reimpressão em novembro de 1921. Foram examinadas visualmente a folha de rosto, o verso, o prefácio (página digital 9) e a p. 125 (página digital 129). No prefácio, Cole delimita o livro como expressão principalmente pessoal; na p. 125, admite representação funcional de organizações diversas e proporções variáveis. Isso impede tomar sua proposta de comuna como resposta coletiva a questões modernas de sufrágio ou federalismo territorial. Os demais localizadores de Cole do EP7c3a continuam fundamentados nas passagens transcritas, sem alegar nova verificação fac-similar de todas elas.

### S. G. Hobson, *National Guilds and the State* (1919)

[Fac-símile da Cornell University Library](https://upload.wikimedia.org/wikipedia/commons/8/8a/National_guilds_and_the_state_%28IA_cu31924013954171%29.pdf), Nova York: Macmillan; Londres: G. Bell and Sons. Registro da edição: [Wikimedia Commons](https://commons.wikimedia.org/wiki/File%3ANational_guilds_and_the_state_%28IA_cu31924013954171%29.pdf).

| Página impressa | Página digital (1-indexada) | O que foi conferido |
|---|---:|---|
| v | 9 | Hobson identifica explicitamente a controvérsia com Cole e o caráter unilateral de sua exposição. |
| 23 | 47 | Divergência sobre representação dos consumidores e competências econômicas das guildas. |
| 118–119 | 142–143 | Intercâmbio internacional, cooperação, auxílio a elementos democráticos e hipótese de defesa armada. |
| 138–139 | 162–163 | Soberania cidadã expressa pelo Estado e concentração da função econômica nas guildas; relação com representação parlamentar. |

Esses trechos não substituem a leitura de *National Guilds* (1914), cujo acesso integral não foi confirmado. Não se confundem críticas de Hobson em 1919 à formulação anterior de Cole com a obra de Cole publicada em 1920. As divergências foram registradas na ficha ativa e em nove fundamentações dimensionais. A referência de 1914 e os registros acadêmicos anteriores mantêm seus níveis de acesso originais.

## 2. O que significa medir uma corrente com o instrumento atual

O motor de pontuação pessoal (`lib/domain/engine/scoring_engine.dart`) calcula cobertura ponderada como o peso dos itens respondidos dividido pelo peso dos itens apresentados. Esse comportamento é correto para o desenho de um questionário apresentado ao usuário. Não é, sozinho, uma medida de representatividade documental de uma amostra de perguntas escolhida pelo curador.

O reconstrutor legado (`tool/score_editorial_reconstructions.dart`) entrega ao motor apenas os itens escolhidos para a reconstrução. Assim, quando todos eles são respondidos, o denominador interno de cobertura é apenas o subconjunto escolhido. O resultado numérico não certifica que esse subconjunto represente o instrumento completo. O integrador legado também atribui sigma e relevância fixos a certas reconstruções de correntes (`tool/integrate_editorial_reconstructions.py`). Esses parâmetros não foram calibrados para o Socialismo Guildista.

Para o diagnóstico conservador desta ficha, foi usada a soma de pesos do **banco completo** em cada dimensão. Nos eixos utiliza-se `weight`; nas tríades, `0.75 + 0.25 * strength`, como em `UnifiedQuestion.weight`. O manifesto usa unidades de um quarto de peso para comparação exata. A razão confrontado/banco é somente um teto hipotético de cobertura: se todos os itens confrontados pudessem ser respondidos. Não mede apoio ideológico, qualidade bibliográfica, confiança estatística nem o limite superior de uma possível futura revisão. A cobertura de respostas codificadas é zero.

| Dimensão | Itens confrontados / banco | Teto de cobertura ponderada | Respostas codificadas |
|---|---:|---:|---:|
| `axis:estrutura` | 2/50 | 4.29% | 0 |
| `axis:representacao` | 2/50 | 3.81% | 0 |
| `axis:poder` | 3/50 | 5.71% | 0 |
| `axis:imigracao` | 2/50 | 3.77% | 0 |
| `axis:diplomacia` | 2/50 | 3.77% | 0 |
| `axis:intervencao` | 3/50 | 5.66% | 0 |
| `axis:economia` | 3/50 | 5.61% | 0 |
| `axis:controle` | 3/50 | 5.61% | 0 |
| `axis:comercio` | 3/50 | 5.61% | 0 |
| `axis:religiao` | 3/50 | 5.66% | 0 |
| `axis:moral` | 3/50 | 5.66% | 0 |
| `axis:tecnologia` | 3/50 | 5.66% | 0 |
| `triad:0` | 5/84 | 6.39% | 0 |
| `triad:1` | 4/84 | 5.51% | 0 |
| `triad:2` | 4/84 | 4.80% | 0 |
| `triad:3` | 4/84 | 5.51% | 0 |
| `triad:4` | 5/84 | 5.02% | 0 |
| `triad:5` | 4/84 | 3.51% | 0 |

- 1.104 itens inventariados: 600 bipolares e 504 de tríades.
- 58 enunciados confrontados individualmente com justificativa para não imputar uma resposta; 1.046 não examinados semanticamente um a um.
- Nenhuma resposta neutra ou intensidade atribuída. Nenhuma dimensão alcançaria o limiar de 50% do banco no cenário hipotético de responder todos os 58 itens confrontados.

O limiar de 50% decorre da regra de indeterminação do motor para itens apresentados. Usá-lo aqui com o banco completo é uma escolha diagnóstica explícita, **não** uma exigência universal de que correntes históricas devam responder metade de todas as perguntas modernas. Um instrumento documental específico poderia usar amostragem pré-definida por construto, tratamento de itens anacrônicos, codificação independente e revisão de desacordos, com uma escala diferente validada. Isso não foi implementado nem validado nesta etapa.

## 3. Decisão por item e proteção contra regressão

`tool/curation/ep7c3b_guild_measurement.json` registra hash do banco, 18 denominadores, 58 decisões individuais e ausência de respostas. Os estados indicam analogia insuficiente, não estabelecimento no corpus, desajuste de contexto, divergência interna ou doutrina sem intensidade mensurada. Eles não são respostas ao questionário. O auditor verifica mudanças inclusive nos itens não confrontados, denominadores adulterados e qualquer tentativa de codificar `0` como ausência de evidência.

`tool/integrate_primary_readings.py` e `tool/review_primary_profiles.py` são bloqueados antes de escrever enquanto o manifesto EP7 estiver presente, porque reescrevem a base legada. O motor de pontuação pessoal, o scorer histórico para regressão, o questionário, os valores arquivados e as outras 288 fichas permanecem intactos. Não se regenera EPACK nesta fase.

## 4. Aceite e limitações

A revisão qualitativa por dimensão foi complementada por uma segunda fonte primária e pela inspeção visual das páginas listadas. Ela não é revisão bibliográfica exaustiva: faltam a leitura integral dos textos principais, os documentos originais completos da National Guilds League e os artigos acadêmicos completos. O material examinado sustenta distinções doutrinárias, mas não uma coordenada numérica única, nem sua dispersão/relevância. O vetor continua suspenso e a publicação numérica permanece bloqueada. Não contabilizar a corrente como integralmente validada.

Testes: auditor Python, testes unitários de integridade e validador estrutural. Testes Flutter não executados neste ambiente; não há alterações Dart. Nenhuma outra corrente é revisada neste lote.
