# EP7c3e — Economia e Controle

## Escopo e fontes

Reexame individual de todos os 100 enunciados destes eixos, com texto exato,
resposta anterior, direção histórica quando disponível, decisão, intensidade
candidata, tema, escopo, referências e justificativa no manifesto
`tool/curation/ep7c3e_guild_economic_review.json`. Recorte britânico
maduro, 1915–1922. Sem alteração do catálogo ativo ou do motor.

Fontes primárias reconsultadas nesta etapa:

- Cole, [Guild Socialism (1922)](https://www.marxists.org/archive/cole/1922/guild-socialism.htm):
  objetivos da National Guilds League, propriedade comunal, distinção entre
  nacionalização e administração estatal, controle gradual pelos sindicatos,
  contrato coletivo, experiência das Building Guilds e manutenção do trabalho.
  O verbete relata divergências sobre o Estado e a estratégia de transição.
- Cole, [Guild Socialism Re-Stated (1920, reimpressão 1921)](https://upload.wikimedia.org/wikipedia/commons/5/57/Guild_socialism_re-stated_%28IA_guildsocialismre00coleiala%29.pdf):
  cap. IV, pp. 72–76 (renda, doença, aposentadoria, acesso às guildas);
  cap. VI, pp. 106–110 e 113–114 (serviços cívicos e autonomia profissional);
  cap. VIII, pp. 141–148 (formação de preços, investimento, crédito e tributo);
  cap. IX, pp. 163–166 (agricultura em diferentes escalas). Texto extraído
  da edição digitalizada reaberto; tentativas de captura das páginas
  econômicas relevantes falharam. Não se declara conferência visual delas.
  O prefácio distingue a proposta pessoal do programa da League; a seção
  agrícola também se declara pessoal e provisória.
- Hobson, [National Guilds and the State (1919)](https://upload.wikimedia.org/wikipedia/commons/8/8a/National_guilds_and_the_state_%28IA_cu31924013954171%29.pdf):
  prefácio, pp. xiv–xv (preços sociais); cap. II, pp. 23–25 e 30–32,
  cap. IV, pp. 59–62 (produtor, consumidor e política pública);
  pp. 237–238, 246–251, 279–280 (crédito produtivo);
  pp. 285–287 (expropriação e tributação). Texto extraído reaberto;
  tentativa de captura de página falhou. Não se declara leitura integral.

## Distinções decisivas

1. Titularidade comunal não significa que cada empresa seja propriedade
   exclusiva de seus empregados, nem que o ministério administre sua operação.
   A gestão pertence aos trabalhadores, em articulação com outras entidades.
2. Cole propõe preços negociados entre guildas e representantes dos
   consumidores, com arbitragem comunal, ajustes sociais e coordenação
   de recursos em vários níveis. Hobson rejeita preço puramente mercantil,
   mas reserva maior autonomia econômica às organizações de produtores
   e prefere intervenção estatal em último recurso.
3. Cole atribui à comuna a emissão de crédito e controle da moeda. Hobson
   enfatiza crédito apoiado na capacidade produtiva e organizado pelo
   trabalho; nacionalizar bancos sem alterar o princípio do crédito é
   insuficiente. Nenhum desses modelos resolve automaticamente independência
   do Banco Central, política cambial ou metas de juros contemporâneas.
4. Igualdade econômica não implica automaticamente cada imposto progressivo.
   Cole prevê contribuições diretamente das guildas e admite diferenças
   transitórias de renda. Hobson critica especificamente o mecanismo
   fabiano de indenização recuperada por imposto progressivo; isso não
   equivale a adesão a imposto único ou baixa tributação em qualquer regime.
5. A manutenção econômica inclui doença, falta de trabalho e, em Cole,
   aposentadoria. A analogia com renda básica e previdência solidária
   permanece condicional; não se fixa um benefício contemporâneo específico.

## Economia

| Painel | Itens | Cobertura do peso | Média |
|---|---:|---:|---:|
| Anterior | 21 | 41,59% | -0,6966292135 |
| Candidato | 19 | 37,85% | -0,6296296296 |
| Sem posições autorais específicas | 15 | 30,37% | -0,6615384615 |
| Núcleo programático | 13 | 26,17% | -0,6875 |

17 respostas retidas ou qualificadas, 2 novas candidatas (economia_01
e _31), 4 retiradas recomendadas (_05, _06, _13, _45) e 27 sem código
anterior e sem novo candidato. Mantêm-se as quatro direções históricas
economia_09, _16, _24 e _34. A retirada de economia_05 é particularmente
importante: discordar da propriedade exclusiva dos empregados não
significa apoiar proprietários capitalistas. A formulação não distingue
titularidade e gestão. Não se atribui automaticamente reforma agrária,
imposto sobre dividendos ou fortunas, gratuidades e demais instrumentos
específicos a partir do princípio geral de socialização.

O painel programático usa proximidade ao relato do movimento, não
confirmação independente por atas; algumas proposições são analogias
condicionadas e não textos programáticos literais.

## Controle

| Painel | Itens | Cobertura do peso | Média |
|---|---:|---:|---:|
| Anterior | 9 | 18,22% | -0,5512820513 |
| Candidato | 5 | 9,81% | -0,5 |
| Sem posições autorais específicas | 1 | 1,87% | -0,5 |
| Núcleo programático | 0 | 0% | indefinida |

Três candidatas anteriores, duas novas (_18, _34), seis retiradas
(_04, _22, _26, _36, _41, _44) e 39 enunciados sem código anterior nem
novo candidato. A questão controle_13 oferece uma oposição binária
entre planejamento estatal e mercado livre que não representa o modelo
funcional guildista. Não foi codificada. As cinco candidatas passam o
mínimo estrutural, mas quatro são dependentes de formulações específicas
de Cole. A única restante após a exclusão não satisfaz o mínimo estrutural.
Recomenda-se cautela especial e não promoção automática da coordenada.

O valor exato -0,5 decorre das cinco contribuições brutas assinadas -1,
não de discretização da coordenada. O painel de Economia também usa
a média com pesos e polaridades originais.

## Reprodução e continuidade

`python3 tool/guild_economic_review.py`

`python3 -m unittest discover -s tool -p 'test_audit_guild_economic_review.py' -v`

Seis novos testes verificam os cálculos, o inventário, as quatro direções
anteriores, a dependência autoral, a distinção entre propriedade e
administração estatal, a ausência de imputação fiscal e os guardas de
escopo e intensidade. São verificações estruturais e matemáticas, não
certificação de interpretação histórica.

Com Poder, Diplomacia, Intervenção, Estrutura, Representação, Economia
e Controle, são 350 de 1.104 itens reexaminados nesta etapa: 82 previamente
codificados e 268 originalmente sem código. Restam 597 dos 865 originalmente
sem código ainda não reexaminados nesta etapa. São 7/18 dimensões.
A revisão integrada deve decidir quais candidatos são defensáveis e
executá-los no motor Dart. O catálogo ativo continua intacto; os fac-símiles
relevantes e a documentação arquivística ainda apresentam lacunas.
