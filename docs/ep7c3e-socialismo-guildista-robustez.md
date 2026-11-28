# EP7c3e — robustez documental do Socialismo Guildista

## Escopo e decisão

Continuação do EP7c3d, não uma nova corrente. O PR #4 foi integrado após paridade Python/Dart (run 46190567539; merge 0a290677). A base ativa permanece provisória. Este diagnóstico não muda respostas, coordenadas, ranking, motor, banco ou EPACK.

A distinção central é entre a média editorial dos itens selecionados, a sensibilidade às intensidades nesses itens e a sensibilidade à seleção do instrumento. Nenhuma delas é validade empírica.

## Sensibilidade à seleção — banco de 1.104 itens

`python3 tool/guild_robustness_review.py` calcula os 12 eixos e os 18 vértices, preservando os pesos e polaridades originais. Para cada grupo, sejam W o peso do banco, A o peso selecionado, S a soma ponderada das respostas assinadas na escala [-1,1]. Mantendo as respostas selecionadas fixas, a média hipotética completa pertence a [(S-(W-A))/W, (S+(W-A))/W]. O segundo painel também varia as intensidades selecionadas pelas alternativas já registradas no EP7c3d. As tríades são derivadas dos oito cantos dos intervalos dos apoios, com o fallback do motor quando todos os apoios são zero.

Os extremos dos itens não codificados são hipóteses matemáticas, nunca respostas atribuídas à corrente. Não são intervalos de confiança, probabilidades, nem exigência de que textos históricos respondam a todas as perguntas modernas.

| Eixo | Média parcial | Banco completo, fixos | Banco completo, intensidades variáveis |
|---|---:|---|---|
| Estrutura | -0,391304 | [-0,866667; +0,695238] | [-0,957143; +0,804762] |
| Representação | -0,663934 | [-0,902381; +0,516667] | [-1; +0,661905] |
| Poder | +0,580000 | [-0,811905; +0,950000] | [-0,871429; +1] |
| Diplomacia | +0,455556 | [-0,691038; +0,884434] | [-0,787736; +0,971698] |
| Intervenção | -0,500000 | [-0,915094; +0,745283] | [-1; +0,830189] |
| Economia | -0,696629 | [-0,873832; +0,294393] | [-0,981308; +0,502336] |
| Controle | -0,551282 | [-0,918224; +0,717290] | [-1; +0,808411] |

Os cinco eixos sem respostas têm intervalo [-1,+1]. Com respostas selecionadas fixas, só o vértice 1 da tríade 4 tem sinal identificado entre 30 grupos. Quando também variamos as intensidades, nenhum tem sinal obrigatório. Isso não refuta a doutrina: demonstra que os dados disponíveis não identificam o resultado hipotético do banco inteiro. Não se recomenda converter os intervalos máximos em sigma, que tem outra função operacional.

O relatório contém também cobertura e escores após remoção de cada fonte ou tema dos 30 grupos. Remover uma fonte elimina todo item que a cita, inclusive itens com referências adicionais. Não é uma avaliação causal do conteúdo da fonte. O painel marcado como ligado ao relato do movimento não demonstra consenso independente. Nenhuma das 36 direções anteriormente documentadas como core/convergence foi omitida ou invertida na reconstrução de 239 itens; isso é consistência, não nova confirmação histórica.

## Reexame individual dos 50 itens do eixo Poder

O manifesto `tool/curation/ep7c3e_guild_power_review.json` registra o enunciado exato, a resposta anterior (quando existente), uma decisão de revisão, justificativa individual e referência. Foram examinados todos os 50 enunciados contra as evidências acessíveis. 44 continuam sem resposta; 2 têm apoio autoral indireto e permanecem candidatos condicionais; 4 recomenda-se retirar da reconstrução. Nenhuma resposta nova é atribuída.

Fontes revisitadas:
- G. D. H. Cole, *Guild Socialism Re-Stated*, 1920, cap. VIII, pp. 149–156: [transcrição OCR](https://www.scribd.com/document/1060234038/g-d-h-Cole-guild-Socialism-Re-stated). Cole aceita coerção de último recurso, prefere um exército cidadão voluntário e propõe minimizar a regulação das relações privadas, não extingui-la. Não foi realizada conferência nova do fac-símile.
- S. G. Hobson, *National Guilds and the State*, 1919, cap. VI, pp. 93–95, especialmente p. 94: [PDF](https://upload.wikimedia.org/wikipedia/commons/8/8a/National_guilds_and_the_state_%28IA_cu31924013954171%29.pdf). O texto extraído foi reaberto: Hobson discute a objeção de consciência, admite compulsão na atribuição econômica de funções em interesse público e alerta para o perigo de tirania. As tentativas de recuperar imagens das páginas falharam. O registro do prefácio sobre liberdade de dissenso é herdado, não revalidado nesta etapa.
- Cole, *Guild Socialism*, 1922, [verbete integral](https://www.marxists.org/archive/cole/1922/guild-socialism.htm): definição da National Guilds League, democracia funcional e divergências sobre o Estado. Não fornece um código penal.

| Item previamente codificado | Decisão recomendada | Razão |
|---|---|---|
| poder_04 | Candidato condicional | O dissenso protegido não prova proteção irrestrita de ofensas. |
| poder_16 | Candidato condicional | A mínima regulação privada de Cole sustenta inclinação, não regra absoluta. |
| poder_32 | Retirar | Conscrição e demais encargos compulsórios são proposição conjunta; Hobson admite compulsão econômica, o que impede inferência geral a partir da preferência militar de Cole. |
| poder_42 | Retirar | Não há base para concluir que apenas ameaças e agressões físicas possam ser punidas. |
| poder_44 | Retirar | A regra exclusiva de dano a terceiros não foi estabelecida. |
| poder_47 | Retirar | Preferência por exército voluntário não decide convocação em brigadas civis de emergência. |

O eixo tinha seis itens, 11,90% do peso do banco, sem nenhum item marcado como ligado ao relato do movimento de Cole (1922). Todos os seis citam Cole (1920); eliminá-los deixa escore indefinido, não zero. Remover o tema conscrição deixa média parcial +0,5. Os dois candidatos remanescentes são do mesmo chaveamento RIGHT e não atendem o critério estrutural já adotado pelo EP7c3d. Portanto recomenda-se suspender a coordenada Poder, e não substituí-la por +0,5 ou 0. A mudança do catálogo fica para a revisão integrada dos 18 construtos.

## Reprodução e próximos critérios

`python3 tool/guild_robustness_review.py`
`python3 -m unittest discover -s tool -p 'test_audit_guild_robustness_review.py' -v`

O workflow EP7 já descobre os testes novos por padrão. O diagnóstico registra 30 grupos, verifica os 36 itens direcionais anteriores, exige o inventário completo de Poder e rejeita novas respostas improvisadas. O teste não confere verdade das fontes automaticamente. Dos 865 enunciados sem código, 44 foram reexaminados nesta nova etapa; 821 ainda não passaram por esse novo reexame individual. Os outros seis reexaminados já tinham código. A revisão de todos os 50 itens de Poder é limitada às fontes acessíveis; não declara exaustão bibliográfica. As outras 17 dimensões ainda exigem exame individual aprofundado e integração das correções; não se declara a corrente validada.
