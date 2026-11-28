# EP7c3c — Socialismo Guildista: identificação parcial de direções

Data: 28/11/2026. Uma corrente; nenhum vetor ativado. Complementa EP7c3a e EP7c3b.

## 1. Recorte e fontes

A fase britânica madura de 1915–1922 é o recorte central. O artigo integral de G. D. H. Cole, [Guild Socialism (Encyclopædia Britannica, 12ª ed., 1922)](https://www.marxists.org/archive/cole/1922/guild-socialism.htm), foi relido em HTML. Cole reproduz os objetivos da National Guilds League e descreve os princípios compartilhados e dissensões sobre o Estado. É testemunho retrospectivo de participante, não atas independentes nem consenso de todos os autores.

Também foram consultados [Cole, 1920](https://www.scribd.com/document/1060234038/g-d-h-Cole-guild-Socialism-Re-stated), prefácio e trechos dos caps. IV, VI, VII e XII; [Hobson, 1919](https://upload.wikimedia.org/wikipedia/commons/8/8a/National_guilds_and_the_state_%28IA_cu31924013954171%29.pdf), prefácio p. xvii e pp. 118–125; [Penty, 1906](https://cadenhaustein.com/books/restoration-guild/read/), prefácio e capítulo inicial, com [registro bibliográfico](https://openlibrary.org/books/OL7178764M/The_restoration_of_the_gild_system). Cole 1920 foi consultado por transcrição OCR; Hobson por texto extraído (nova captura visual falhou; pp. 118–119 conferidas visualmente no EP7c3b). Não se declara leitura integral dessas três obras. O manifesto registra localizadores e níveis de acesso.

- A propriedade comunal, a administração pelos trabalhadores e a voz dos consumidores são distintas. Rejeitar o capitalismo não equivale a defender administração industrial centralizada pelo Estado.
- Hobson, pp. 122–125, admite princípio federal territorial e representação parlamentar cidadã; não atribuir essa solução a toda a corrente. No prefácio p. xvii, defende a liberdade de expressão diante de censura sindical.
- Cole, cap. XII, pp. 209–210 e 216, e Hobson, pp. 118–121, apresentam cooperação e trocas internacionais. Isso não fixa tarifas nem pacifismo absoluto. Hobson admite defesa armada e utiliza categorias coloniais hierarquizadas, embora critique exploração econômica colonial. Não se deduz anticolonialismo integral.
- Penty, cap. I, distingue competição de qualidade e comercialismo, favorece mercados locais e critica mecanização subordinada ao lucro. Sua posição precursora não equivale ao consenso da League madura, que incorpora a indústria moderna.

## 2. Triagem do banco

Foram lidos os 600 enunciados bipolares e os 504 enunciados de tríades. Triagem textual não é exame documental individual. O manifesto enumera cada UID uma única vez, preserva o hash do banco e registra as razões temáticas para não restringir os itens apenas triados.

- 29 itens com direção editorial no painel núcleo, sustentada pela descrição de princípios compartilhados de Cole 1922.
- 7 adicionais exclusivamente no painel de sensibilidade, por convergência interpretativa entre Cole 1920 e Hobson 1919, não resoluções da League.
- 34 com decisão individual de não atribuir direção, incluindo confusões entre propriedade/administração, federalismo funcional/territorial, liberdades, tecnologia e política externa.
- 1.034 apenas triados, sem nova conclusão documental individual. Todos permanecem sem restrição. No painel ampliado há 1.068 itens sem direção.

As 70 decisões individuais não se somam automaticamente aos 58 confrontos de EP7c3b: há sobreposição. Ausência de restrição não equivale a neutralidade, rejeição ou inaplicabilidade comprovada.

## 3. Método e resultados

A direção é inferência editorial, não resposta dada por pessoa. Direções positivas admitem Likert [1,2], negativas [-2,-1]; os demais itens admitem [-2,2]. São hipóteses de sensibilidade de respostas hipotéticas completas, não observações históricas. O banco inteiro é denominador fixo. A intensidade não é escolhida.

A contribuição é w*p*r/2, com peso w, chaveamento p e resposta hipotética r. Somar extremos individuais e dividir pelo peso total dá os extremos de cada média ponderada. Usamos quartos de peso inteiros, como o motor. Nas tríades, transformamos o intervalo de cada vértice v em suporte u=(v+1)/2 e avaliamos os oito cantos da caixa de suportes, com fallback uniforme se todos forem zero. Composições e engagement também são limitados, sem publicar coordenadas.

Resultados selecionados do painel núcleo, escala [-1,+1]:

| Grupo | Itens direcionados | Intervalo condicional aos direcionados | Intervalo banco completo |
|---|---:|---:|---:|
| Representação | 2 | [-1,-0,5] | [-1,+0,942857] |
| Economia bipolar | 4 | [-1,-0,5] | [-1,+0,880841] |
| Economia: Controle | 5 | [-0,34,+0,16] | [-0,89,+0,86] |
| Economia: Regulação | 3 | [-1,-0,5] | [-1,+0,832237] |
| Economia: Mercados | 4 | [-1,-0,5] | [-1,+0,792763] |
| Governo: Democracia | 1 | [+0,5,+1] | [-0,961039,+1] |
| Governo: Autoridade | 3 | [-1,-0,5] | [-1,+0,8125] |
| Governo: Anarquismo | 2 | [-0,4,+0,1] | [-0,960526,+0,940789] |

No painel ampliado, Isolacionismo possui quatro itens direcionados e intervalo completo [-1,+0,763158]; Globalismo, três e [-0,87,+1]. Todos os resultados são reprodutíveis no manifesto.

Intervalos condicionais têm viés de seleção e não substituem os do banco completo. A aparente rejeição do vértice Controle em certos itens advém da oposição à administração estatal direta, não de aceitação da propriedade privada capitalista. O vértice Anarquismo contém itens minarquistas e de Estado reduzido. Não ajustar números para corrigir rótulos: a adequação do construto é que precisa de revisão.

Em nenhum painel o sinal de qualquer dos 12 eixos ou 18 escores de vértice é identificado no banco completo. Não há evidência de posição central: os intervalos permanecem largos. Não são erros-padrão, distribuições, sigma ou relevância. O ranking permanece suspenso.

## 4. Reprodução e aceite

- `python3 tool/audit_current_provenance.py` verifica a integridade e os limites.
- `python3 -m unittest discover -s tool -p 'test_audit_*.py' -v` cobre o caso real e contraexemplos.
- `flutter test test/domain/guild_documentary_bounds_test.dart` confronta as 16 completudes hipotéticas extremas diretamente com o motor Dart, incluindo eixos, vértices, composição e engagement. O CI executa estes testes.

Nenhum catálogo, questionário, engine de produção, classificação, comparador ou EPACK modificado. Não há revisão independente, leitura integral de Cole 1920/Hobson 1919/Penty 1906 nem documentos originais completos da League. 1.034 itens não receberam nova justificação individual. Nenhum ponto, sigma ou relevância está fundamentado. Não declarar a primeira corrente integralmente concluída. O procedimento fornece resultados matemáticos verificáveis e explicita por que um vetor único não está identificado. Para uso no Atlas é necessário definir instrumento documental adequado a correntes históricas, distinguindo propriedade/gestão, autoridade/autogoverno e aplicabilidade histórica, e validar sua relação com o questionário pessoal.
