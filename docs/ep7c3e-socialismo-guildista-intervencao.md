# EP7c3e — reexame de Intervenção

## Questão doutrinária

O Socialismo Guildista britânico maduro (1915–1922) não pode ser reduzido a
isolacionismo ou não intervenção absoluta. O exame distingue autonomia dos
povos, solidariedade internacional, difusão de ideias, interesses econômicos
setoriais e uso coercitivo de poder. Reexaminados individualmente os 50 itens
do eixo; o manifesto preserva enunciado, resposta anterior, decisão, referências
e justificativa. Nenhuma coordenada ativa é alterada.

## Evidências e contrapesos

- G. D. H. Cole, [Guild Socialism Re-Stated (1920)](https://www.scribd.com/document/1060234038/g-d-h-Cole-guild-Socialism-Re-stated),
  cap. XII, pp. 209–213 e 216: autonomia nacional na construção de instituições,
  crítica às ações militares aliadas na Rússia, solidariedade entre movimentos
  e federação de comunidades livres. Cooperação cordial exige alguma afinidade
  de princípios, mas intercâmbio com sociedades capitalistas é possível.
  Transcrição OCR reconsultada; não conferida com fac-símile.
- S. G. Hobson, [National Guilds and the State (1919)](https://upload.wikimedia.org/wikipedia/commons/8/8a/National_guilds_and_the_state_%28IA_cu31924013954171%29.pdf),
  cap. VII, seção V, pp. 115–121: prioridade não egoísta dos deveres domésticos,
  entendimento diplomático, força como recurso extremo, ajuda concreta a
  elementos democráticos estrangeiros e difusão internacional de ideias.
  Separa representação de cidadania e função comercial das guildas; rejeita a
  subordinação da política pública aos interesses econômicos setoriais. Rejeita
  exploração colonial, mas mantém tutela paternalista sobre povos colonizados:
  isso impede atribuir-lhe autodeterminação colonial incondicional. Texto
  extraído reconsultado; tentativa de captura de página do PDF falhou.
- Cole, [Guild Socialism (1922)](https://www.marxists.org/archive/cole/1922/guild-socialism.htm):
  verbete integral reconsultado. Registra solidariedade da League com a
  república soviética sem adesão organizacional ao comunismo ou aos métodos
  bolcheviques na Grã-Bretanha, e divergências entre membros sobre estratégia.
- [Tese de Norris-Broughton (2023)](https://refubium.fu-berlin.de/bitstream/handle/fub188/39425/PhD_thesis_Norris-Broughton_Final_Version.pdf?isAllowed=y&sequence=4),
  cap. IV, pp. 194–196, notas 707–718: documentação secundária de divergências
  entre Bechhofer e autores como Mellor e Postgate sobre a Revolução Russa.
  As fontes arquivísticas citadas não foram reabertas; a captura do PDF falhou.
  Não constitui nova evidência primária de posições específicas.

## Candidatos editoriais

| Item previamente codificado | Anterior | Candidato | Motivo |
|---|---:|---:|---|
| intervencao_01 | +1 | — | Não se estabelece proibição de qualquer tentativa de mudança de governo, inclusive por persuasão. |
| intervencao_04 | -1 | -1 | Solidariedade e prosperidade comum contrariam hegemonia como objetivo prioritário. |
| intervencao_13 | +1 | — | Autonomia não equivale a ausência de toda ajuda ou influência externa. |
| intervencao_14 | -1 | — | A formulação não distingue interesse defensivo de expansionismo. |
| intervencao_16 | -1 | — | Não há hierarquia jurídica universal entre tratados e interesse nacional. |
| intervencao_24 | -1 | -1 | Ajuda externa não depende exclusivamente do ganho próprio. |
| intervencao_30 | -1 | -1 | Política pública não subordinada a privilégio empresarial; base principalmente autoral. |
| intervencao_43 | +1 | — | Ajuda externa não é necessariamente imposição coercitiva de regime. |
| intervencao_46 | -1 | -1 | Cooperação não reduzida a liderança e expansão comercial próprias. |
| intervencao_49 | ausente | -1 | Hobson atribui à diplomacia a difusão de ideias; oposição condicionada à proibição geral. Posição autoral. |

O novo candidato intervencao_49 produz contribuição **positiva** ao eixo
(chaveamento LEFT, peso 1,25). Ele foi proposto porque existe evidência
documental contrária à proibição ampla de comunicação exterior, não para
forçar equilíbrio de polaridades. Seu alcance não equivale a defesa de
manipulação informacional. Os demais 40 itens continuam sem código,
com justificativas individuais. Cinco respostas anteriores têm retirada
recomendada, quatro permanecem candidatas e uma nova candidata é proposta.

## Recalculo diagnóstico

| Painel | Itens | Peso do banco | Média | Critério estrutural EP7c3d |
|---|---:|---:|---:|---|
| Anterior | 9 | 16,98% | -0,5 | passa |
| Candidatos | 5 | 9,91% | -0,2619047619 | passa |
| Sem o novo candidato autoral | 4 | 7,55% | -0,5 | falha |
| Sem os dois candidatos marcados como autorais | 3 | 5,66% | -0,5 | falha |

O numerador assinado na escala bruta é -2,75 e o peso selecionado é 5,25,
logo a média normalizada é -2,75/(2*5,25) = -11/42. A oposição à hegemonia
permanece, mas a dimensão não tem robustez suficiente para ser promovida
como nova coordenada. O chaveamento LEFT depende de uma posição específica
de Hobson, e não há consenso independente comprovado.

## Reprodução e andamento

`python3 tool/guild_intervention_review.py`

`python3 -m unittest discover -s tool -p 'test_audit_guild_intervention_review.py' -v`

Quatro novos testes conferem o cálculo, a contribuição de sinal contrário,
o inventário e a rejeição de alterações de âncora ou imputação indevida.
Não testam a verdade das interpretações documentais.

Poder, Diplomacia e Intervenção somam 150 itens reexaminados (26 previamente
codificados e 124 não codificados). Dos 865 originalmente sem código,
741 ainda não passaram por esse novo exame. Restam 15 dimensões para
reexame e integração. A bibliografia e as limitações documentais continuam
abertas; nenhuma alteração de catálogo ou declaração de validação integral.
