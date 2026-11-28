# EP7c3d — inferência factual do Socialismo Guildista

## Mudança de método

As fontes históricas não precisam responder literalmente às 1.104 perguntas. A tarefa é inferir a orientação doutrinária a partir de fatos, explicitar a ponte entre o fato e o construto, e reconstruir as respostas pertinentes e calcular as coordenadas pelo instrumento. A hipótese de respostas hipotéticas completas do EP7c3c é preservada como diagnóstico de sensibilidade, não é requisito de aceite.

O dossiê individual `tool/curation/ep7c3d_guild_doctrinal_inference.json` conserva a ficha qualitativa anterior integralmente (hash verificado), 18 decisões, 21 registros de evidência com localizadores, referências ao banco e contrapesos. Os fatos não são os números. O protótipo ordinal deste dossiê não foi aprovado: `grau / 4` discretizava artificialmente as coordenadas. As decisões qualitativas são preservadas, mas os graus antigos não alimentam o cálculo.

**Recorte:** movimento britânico maduro, 1915–1922, distinguindo programa comum, Cole e Hobson. Penty é precursor. A posição de um autor não é automaticamente a de todos.

## Fontes e limites

- [Cole, *Guild Socialism* (1922)](https://www.marxists.org/archive/cole/1922/guild-socialism.htm): verbete integral, relato de participante com objetivos da League, propriedade comunal, democracia funcional, manutenção econômica e dissenso sobre o Estado.
- [Cole, *Guild Socialism Re-Stated* (1920)](https://www.scribd.com/document/1060234038/g-d-h-Cole-guild-Socialism-Re-stated): reconsulta da transcrição OCR das pp. 12–14, 72–73, 128–129, 136–137, 139–143, 146–147, 149–155 e 208–216. O prefácio distingue opinião pessoal de posição oficial. Tentativa de nova captura do fac-símile falhou. Os capítulos descrevem comunas em vários níveis, preços negociados e arbitrados, possibilidade de força defensiva, moderação da coerção privada, e cooperação entre sociedades.
- [Russell, *Proposed Roads to Freedom* (1918), cap. III](https://www.gutenberg.org/files/690/690-h/690-h.htm): trecho indexado da reprodução de passagens de panfleto da League. A abertura direta falhou (503); não atribuir a preferência pessoal de Russell ao movimento.
- [Hobson, *National Guilds and the State* (1919)](https://upload.wikimedia.org/wikipedia/commons/8/8a/National_guilds_and_the_state_%28IA_cu31924013954171%29.pdf): remissão a trechos de EP7c3b/c3c, sem alegar nova leitura; o PDF não reabriu. A soberania cidadã e a defesa condicional são contrapesos ao modelo de Cole.
- [Hodgson (2023)](https://ideas.repec.org/a/oup/cambje/v47y2023i1p21-43..html): resumo, crítica ao potencial de centralização do modelo de Cole. Não é fonte de intenções ou posição da League. Texto integral não abriu.
- [Nuffield College, Oxford](https://www.nuffield.ox.ac.uk/the-college/library/special-collections-and-archives/archive/): 14 caixas da Guild Socialism Collection; inventário localizado, atas não examinadas.

## Reconstrução ponderada (substitui a regra ordinal)

O manifesto `tool/curation/ep7c3d_guild_weighted_reconstruction.json` contém 239 decisões vinculadas aos enunciados exatos, aos fatos e aos localizadores do dossiê. Nesta rodada foram reconsultados o verbete integral de Cole (1922) e trechos da transcrição OCR de Cole (1920), incluindo pp. 101–114 sobre serviços cívicos, pp. 128–129 sobre competências locais e polícia, pp. 139–155 sobre preço, coerção e comunas, e pp. 208–216 sobre cooperação. Não se declara reabertura integral das obras de Hobson ou Penty, nem leitura das atas da League.

- Respostas ±2: adesão/rejeição direta ou constitutiva na leitura documentada; ±1: inferência condicionada. Posição de autor continua identificada como tal. Os enunciados sem evidência suficiente não recebem resposta (nem zero).
- Eixos e vértices: soma de peso × polaridade × resposta/2 dividida pelo peso dos itens respondidos. Pesos e polaridades são os originais. Tríades: apoio = (escore de vértice + 1)/2, normalizado pela soma dos apoios. Não há perturbação ou arredondamento na coordenada gravada.
- Cobertura estrutural: >=4 itens, ambos chaveamentos e >=2 temas em eixos; >=2 itens, ambos chaveamentos e >=2 temas por vértice em tríades. Isso não demonstra representatividade. A fração ponderada do banco inteiro é computada separadamente; os 865 enunciados restantes continuam não codificados. São hipóteses documentais, não um questionário completo.
- Sensibilidade: respostas fortes variam entre magnitudes 1 e 2; respostas condicionadas incluem alternativa neutra e intensidade mais forte. Extremos exatos da média e oito cantos dos apoios produzem envelopes condicionais; não são intervalos de confiança nem capturam viés de seleção. A tolerância operacional é o afastamento máximo desses cenários em relação ao valor nominal, limitada às faixas do esquema (eixos .14–.70, tríades .12–.50). A relevância preserva a classe de adequação documentada (1/.75/.40), convenção ainda não calibrada empiricamente.

### Resultados centrais e sensibilidade condicional

| Eixo | Itens | Cobertura ponderada | Mu | Envelope |
|---|---:|---:|---:|---:|
| Estrutura | 11/50 | 21,90% | −0,391304 | [−0,804348; +0,108696] |
| Representação | 15/50 | 29,05% | −0,663934 | [−1; −0,163934] |
| Poder | 6/50 | 11,90% | +0,580000 | [+0,08; +1] |
| Diplomacia | 11/50 | 21,23% | +0,455556 | [0; +0,866667] |
| Intervenção | 9/50 | 16,98% | −0,500000 | [−1; 0] |
| Economia | 21/50 | 41,59% | −0,696629 | [−0,955056; −0,196629] |
| Controle | 9/50 | 18,22% | −0,551282 | [−1; −0,051282] |

Imigração, Comércio, Religião, Moral e Tecnologia permanecem indeterminados no recorte. Estrutura cruza o centro no envelope de intensidades; Poder tem apenas seis itens e é fortemente condicionado pelo recorte de expressão, relações privadas e conscrição. A pontuação de Economia inclui a ressalva sobre propriedade exclusiva dos trabalhadores versus titularidade comunal. Intervenção é exatamente −0,5 porque resulta da média, não porque foi escolhida numa grade.

| Tríade | Itens | Composição relativa, em ordem do banco | Engajamento editorial |
|---|---:|---|---:|
| Economia | 36/84 | 56,6933 / 28,4023 / 14,9044% | 0,258593 |
| Política Externa | 31/84 | 25,0878 / 25,4560 / 49,4562% | 0,356591 |
| Governo | 50/84 | 55,4873 / 25,0736 / 19,4391% | 0,379414 |
| Igualdade | 40/84 | 18,8795 / 69,2077 / 11,9128% | 0,344030 |

Liberdade Individual e Cultura permanecem sem composição. No triângulo econômico, os três vértices têm escores assinados negativos: maior parcela relativa de Controle não significa apoio absoluto à administração estatal. O vértice Oportunidade reúne meritocracia competitiva e remuneração por produtividade, razão pela qual sua participação é menor que Resultado; isso não implica rejeitar igualdade de acesso. O manifesto contém escores assinados, coberturas por vértice e envelopes.

### Verificação e limites

O gerador Python reproduz a média com pesos em quartos inteiros e registra as respostas e as fontes na ficha. O teste Flutter confronta os mesmos 239 itens e seus oito cenários extremos com o motor real, verifica o denominador selecionado versus o banco apresentado integralmente e compara o catálogo ativo. O auditor restaura a ficha EP7c3b para reexecutar suas verificações históricas. Os valores de grau arquivados no primeiro protótipo não interferem no resultado.

Este conjunto ainda é uma reconstrução editorial provisória. A cobertura numérica de 11/18 não equivale à cobertura de perguntas, não comprova validade histórica nem representatividade e não autoriza publicar a base como validada. Os 865 itens não codificados não foram individualmente justificados nesta nova etapa. Nenhuma outra corrente, banco, fórmula de pontuação pessoal ou EPACK compilado alterado; o EPACK exige regeneração antes de publicar. O PR permanece em rascunho até a avaliação da metodologia.

Reproduzir: `python3 tool/guild_doctrinal_inference.py --apply`, `python3 tool/audit_current_provenance.py`, `flutter test test/domain/guild_weighted_reconstruction_test.dart`.
