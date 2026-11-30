# EP7c3e — reexame de Diplomacia

## Recorte e acesso

A segunda dimensão reexaminada integralmente nesta etapa é Diplomacia (50 itens).
Não se assume que internacionalismo signifique pacifismo absoluto, nem que a
preferência por instituições democráticas determine todas as políticas de defesa
contemporâneas. O objetivo continua sendo inferência doutrinária factual, não
resposta literal a perguntas anacrônicas nem produção de decimais desejados.

O manifesto `tool/curation/ep7c3e_guild_diplomacy_review.json` fixa os enunciados,
referências, justificativas e decisões, separando resposta anterior e candidata.
Nenhuma coordenada ativa foi alterada.

### Evidência reconsultada

- G. D. H. Cole, [Guild Socialism Re-Stated (1920)](https://www.scribd.com/document/1060234038/g-d-h-Cole-guild-Socialism-Re-stated),
  cap. VIII, pp. 151–153: decisão comunal sobre guerra e paz e forças armadas
  enquanto forem necessárias; preferência esperançosa por exército voluntário e
  parcial. Cap. XII, pp. 209–211, 216: cooperação entre sociedades livres,
  diversidade de formas nacionais e oposição à pressão militar aliada na Rússia.
  O intercâmbio entre sociedades com sistemas distintos é possível. Reconsulta
  da transcrição OCR, sem conferência do fac-símile.
- S. G. Hobson, [National Guilds and the State (1919)](https://upload.wikimedia.org/wikipedia/commons/8/8a/National_guilds_and_the_state_%28IA_cu31924013954171%29.pdf),
  cap. VII, seção V, pp. 115–121: entendimento diplomático, inclusive com
  autocracias; força como último recurso; possibilidade de defesa armada;
  apoio a elementos democráticos em outros países. Prioridade da política
  doméstica e concepção paternalista das relações coloniais são contrapesos a
  uma generalização de internacionalismo irrestrito. Cap. VI, pp. 93–95:
  objeção de consciência discutida em contexto de compulsão econômica, não
  reconhecimento de serviço civil substitutivo. Texto extraído reconsultado;
  tentativa de captura das páginas do PDF falhou.
- Cole, [Guild Socialism (1922)](https://www.marxists.org/archive/cole/1922/guild-socialism.htm):
  verbete integral reconsultado, inclusive programa comum da League. Não se
  atribui ao movimento consenso sobre questões militares ausentes desse programa.

A busca localizou *Guild Principles in War and Peace* (Hobson, 1918), ainda não
examinado, e o [Maurice Reckitt Archive](https://www.sussex.ac.uk/library/speccoll/collection_catalogues/reckitt.html),
University of Sussex, incluindo panfletos da National Guilds League (16/8), carta
a Robert Cecil (16/9) e materiais de guerra, pacifismo e conscrição (16/13).
O inventário não substitui a leitura desses documentos.

## Resultado das decisões

| Item anteriormente codificado | Anterior | Candidato | Motivo |
|---|---:|---:|---|
| diplomacia_01 | -1 | — | Capacidade defensiva e prestígio não são a mesma coisa. |
| diplomacia_02 | +1 | +1 | Convergência na precedência do entendimento. |
| diplomacia_04 | +2 | +1 | Paz preferida à vantagem; não excluir exceções. |
| diplomacia_05 | -1 | — | Não há regra de prioridade orçamentária. |
| diplomacia_09 | -2 | -1 | Preferência voluntarista de Cole, não proibição universal. |
| diplomacia_12 | +1 | — | A formulação absoluta exclui causas excepcionais admitidas. |
| diplomacia_16 | +1 | +1 | Entendimento inclusive com regimes hostis. |
| diplomacia_18 | -2 | -1 | Defesa admitida condicionalmente; não permanência necessária. |
| diplomacia_30 | +1 | — | Serviço civil alternativo não foi estabelecido. |
| diplomacia_46 | +1 | — | Currículo de diplomatas e segurança não foi estabelecido. |
| diplomacia_50 | +1 | +1 | Preferência condicionada à solução pacífica e ao custo humano. |

Os outros 39 itens recebem justificativa individual para permanecer sem código.
São 6 candidatos condicionais, 5 recomendações de retirada e 39 sem código,
nenhuma resposta nova. Os enunciados contemporâneos não são descartados
simplesmente por serem contemporâneos: a direção só é proposta quando a
analogia não introduz premissas substantivas que a fonte não estabelece.

## Cálculo independente do catálogo

`python3 tool/guild_diplomacy_review.py`

| Painel | Itens | Peso do banco | Média | Critério estrutural EP7c3d |
|---|---:|---:|---:|---|
| Reconstrução anterior | 11 | 21,23% | +0,4555556 | passa |
| Candidatos condicionais | 6 | 11,79% | +0,34 | passa |
| Sem o único item de conscrição apoiado especificamente em Cole | 5 | 9,91% | +0,3095238 | falha |

Na última linha, todos os itens restantes têm chaveamento RIGHT. Os seis
candidatos incluem três temas e ambos os chaveamentos, mas dependem de um
único item LEFT. A média não é representativa de todo o banco, mesmo quando
passa o mínimo estrutural. A hipótese mais estreita de inclinação diplomática
é coerente com as fontes revisitadas, mas recomenda-se não promover a nova
coordenada até exame da bibliografia adicional e revisão integrada. Não se
alterou a coordenada +0,4555556 já registrada.

## Regressão e cobertura

`python3 -m unittest discover -s tool -p 'test_audit_guild_diplomacy_review.py' -v`

Quatro testes verificam média racional, denominador, dependência autoral,
inventário, âncoras textuais e rejeição de respostas fabricadas. O diagnóstico
não constitui uma verificação automatizada da interpretação histórica.

Poder e Diplomacia somam 100 itens reexaminados na etapa EP7c3e. Destes,
17 estavam previamente codificados e 83 não. Dos 865 itens originalmente
não codificados, 782 ainda não receberam este novo exame individual. Restam
16 dimensões para o reexame integrado, além da ampliação bibliográfica das
duas já estudadas. Não se declara o Socialismo Guildista validado.
