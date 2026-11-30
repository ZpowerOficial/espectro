# EP7c3e — Estrutura e Representação

## Escopo

Reexame individual dos 100 enunciados dos dois eixos, sem alteração do
catálogo, motor ou EPACK. A base permanece a reconstrução EP7c3d. O manifesto
`tool/curation/ep7c3e_guild_institutional_review.json` contém o texto exato,
resposta anterior, eventual direção do EP7c3c, candidato, escopo da evidência,
tema, referências e justificativa para cada item.

## Fontes e distinções institucionais

- Cole, [Guild Socialism (1922)](https://www.marxists.org/archive/cole/1922/guild-socialism.htm):
  verbete reconsultado, definição da National Guilds League e discussão da
  democracia funcional. Autogoverno no trabalho e distribuição ampla do
  poder são constitutivos. Isso não implica votação geral indiscriminada
  para todas as tarefas nem consenso sobre instituições políticas específicas.
- Cole, [Guild Socialism Re-Stated (1920)](https://www.scribd.com/document/1060234038/g-d-h-Cole-guild-Socialism-Re-stated),
  cap. III, pp. 52–54; cap. VI, pp. 102–106; cap. VII, pp. 126–137; cap. VIII,
  pp. 139–142 e 149–153. Transcrição OCR reconsultada, não fac-símile:
  lideranças escolhidas pelos representados, qualificação técnica admitida,
  educação descentralizada, competências locais reais, instâncias regionais
  e coordenação nacional com poderes próprios. Recall é exercido pelo corpo
  que elege cada representante, inclusive em graus indiretos. O judiciário
  é uno e a comuna nacional pode fixar interpretação constitucional vinculante.
  O prefácio ressalva que a obra exprime em grande parte opiniões pessoais.
  A [edição de 1920 indexada no Google Books](https://books.google.com.br/books?id=P3BMAAAAIAAJ)
  oferece confirmação adicional do localizador da eleição de dirigentes, p. 52.
- Hobson, [National Guilds and the State (1919)](https://upload.wikimedia.org/wikipedia/commons/8/8a/National_guilds_and_the_state_%28IA_cu31924013954171%29.pdf),
  prefácio; cap. VII, pp. 104–106, 122–124 e 139–141. Texto extraído
  reconsultado; tentativa de recuperar imagem da página falhou. O Estado
  representa a soberania dos cidadãos, inclusive em níveis locais, enquanto
  a administração funcional é autônoma dentro de atribuições definidas.
  Sugere aplicação do federalismo na Grã-Bretanha. Preserva o Parlamento,
  critica obstáculos à vontade eleitoral, admite participação das guildas
  nas decisões orçamentárias e defende liberdade de expressão de convicções.
  Diverge da teoria de equilíbrio entre Estado e Congresso das Guildas
  formulada por Cole em trabalhos anteriores; não se deve identificar
  automaticamente essa teoria anterior com todo o sistema comunal de 1920.

A convergência é sobre participação e autonomia real, não sobre uma
constituição federal brasileira, separação liberal de poderes, sufrágio
moderno ou configuração partidária específica. As referências vinculadas a
cada candidato tornam a inferência auditável, mas não a validam
automaticamente. A classificação `movement_core` indica proximidade do
relato programático de Cole, não corroboração arquivística independente.

## Estrutura — resultado

| Painel | Itens | Cobertura ponderada | Média |
|---|---:|---:|---:|
| Anterior | 11 | 21,90% | -0,3913043478 |
| Candidatos | 8 | 15,71% | -0,5 |
| Excluindo posições de um autor | 6 | 11,90% | -0,5 |
| Somente núcleo programático direto | 0 | 0% | indefinida |

Sete candidatos retidos, quatro retiradas recomendadas, um novo candidato
(estrutura_15, autonomia política ampla em analogia ao federalismo de Hobson
e ao regionalismo de Cole) e 38 itens sem código. Quatro retiradas são
estrutura_13, _21, _33, _39: a autonomia local não resolve conflito de leis,
códigos penais próprios, foro final de toda lei estadual ou ausência de tutela
nacional sobre consórcios. A oposição à polícia nacional exclusiva passa a
condicional (-1), assim como a rejeição da submissão administrativa ao centro.
O sistema jurídico uno continua como contrapeso qualitativo.

A média exata -0,5 resulta da contribuição assinada -1 de cada resposta
bruta candidata, dividida pela escala 2. Nenhuma perturbação foi aplicada.
Embora o mínimo estrutural seja satisfeito, as oito respostas abrangem
apenas quatro temas e não identificam a posição no banco completo.

## Representação — resultado

| Painel | Itens | Cobertura ponderada | Média |
|---|---:|---:|---:|
| Anterior | 15 | 29,05% | -0,6639344262 |
| Candidatos | 19 | 37,14% | -0,6025641026 |
| Excluindo posições de um autor | 16 | 31,43% | -0,6212121212 |
| Somente núcleo programático direto | 6 | 11,43% | -0,8333333333 |

Onze candidatos retidos, quatro retiradas recomendadas, oito novos candidatos
e 27 itens sem código. As retiradas são representacao_21, _22, _32, _43:
não há base para orçamento participativo obrigatório, pacote de decisões
monetárias e técnicas blindadas, escolha entre prefeito e gestor profissional,
ou audiência deliberativa obrigatória para toda grande obra.

Os oito novos candidatos são _01, _08, _11, _24, _28, _36, _46, _50.
O recall tem base explícita em Cole e permanece autoral e condicionado.
A oposição a uma cúpula governando sem representação deriva da legitimidade
democrática; não autoriza deduzir todos os mecanismos constitucionais
contemporâneos. O resultado permanece negativo após excluir candidatos
autorais, e preserva as direções de representacao_04 e _15 do EP7c3c.

A representação funcional é mais central à doutrina do que o formato
parlamentar. Deve-se preservar essa diferença ao interpretar a média. O
painel de núcleo programático não é uma medida representativa do banco:
seis itens próximos ao próprio objetivo democrático tendem a enfatizar
o componente constitutivo.

## Testes e andamento

`python3 tool/guild_institutional_review.py`

`python3 -m unittest discover -s tool -p 'test_audit_guild_institutional_review.py' -v`

Cinco testes verificam cálculo racional, cobertura, preservação de direções,
inventário, ausência de imputação e restrições de escopo/intensidade. O
cálculo diagnóstico usa os pesos e as polaridades do instrumento já
confrontados com o motor no EP7c3d. Os candidatos ainda não foram executados
no motor Dart nem promovidos ao catálogo.

Poder, Diplomacia, Intervenção, Estrutura e Representação somam 250 itens
reexaminados nesta etapa. Destes, 52 já estavam codificados e 198 não estavam.
Dos 865 originalmente sem código, 667 ainda não receberam o novo reexame.
Restam 13 dimensões. Não se declara validação histórica, representatividade
ou leitura integral da bibliografia; fontes arquivísticas e fac-símiles ainda
faltam. O próximo bloco deve confrontar Economia e Controle, com especial
cuidado para distinguir propriedade comunal, gestão dos produtores e
coordenação econômica.
