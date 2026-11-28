# EP7c2a — Primeiro lote de revisão doutrinária

## Escopo e resultado

Revisão parcial, centrada em oito fichas cujas referências anteriores não identificavam adequadamente a doutrina apresentada. Foram substituídas nove referências ativas por 16 fontes/descrições documentais pertinentes. O manifesto `tool/curation/ep7c2a_doctrinal_reviews.json` arquiva os textos e a bibliografia anteriores, a motivação da alteração, os novos endereços, o tipo de consulta, o localizador e a limitação de cada ficha. O nome exibido do ordoliberalismo passa a identificar a Escola de Freiburg; o ID não muda.

| Ficha | Problema tratado | Base consultada |
| --- | --- | --- |
| Socialismo guildista | Godwin como referência principal de uma tradição posterior | Cole, texto de 1922; descrição e sumário de Guild Socialism Restated |
| Ecologia profunda | Confusão com ecologia social de Bookchin | Næss, artigo de 1973, seção 2; registro editorial |
| Solidarismo francês | URL apontava para Joseph de Maistre, não Léon Bourgeois | Solidarité, cap. IV; registro UQAM |
| Integralismo lusitano | Manifesto da AIB como documento de referência do movimento português | Resumo de estudo de Cordeiro sobre Nação Portuguesa; descrição arquivística de 1920 |
| Castilhismo | Carta-Testamento de Vargas como referência central | Resumo de estudo constitucional de Madeira Pinto (2019) |
| Teologia da libertação | Acervo de Freire como referência teológica única | Estudo de Jung Mo Sung; resumo de capítulo de Roberto Goizueta |
| Eurocomunismo | Gramsci apresentado como prova de compromissos partidários posteriores | Resumo de Pons, estudo de 2015 e reportagem histórica de 1979 |
| Ordoliberalismo | Identificação ampla com toda a economia social de mercado | Histórico do Walter Eucken Institute; estudo de Schnellenbach |

Não houve leitura integral de obras quando somente a descrição editorial, resumo ou registro arquivístico estava disponível. Fontes secundárias não são promovidas a evidência primária. O manifesto indica expressamente o alcance da leitura. O catálogo mantém as demais 281 fichas sem nova revisão; mesmo as oito deste lote não foram auditadas integralmente. As listas de leituras adicionais em Dart, relações, enunciados e demais telas serão verificadas separadamente.

## Proteção do baseline

Não há alteração dos 5.202 conjuntos de valores, notas dimensionais, relevâncias ou dispersões. Os 144 registros dimensionais das oito fichas permanecem `unreviewed`; não se infere uma coordenada a partir de um resumo. Os 131 registros específicos e 38 reconstruções anteriores não foram certificados por este lote. O auditor do EP7c1 agora permite a transição exclusivamente para os oito IDs registrados, verificando a bibliografia arquivada contra o hash anterior e o conteúdo revisado contra o manifesto. A contagem `bibliography_unchanged` passa a false; `legacy_bibliography_integrity_verified` permanece true. Não alterar o manifesto EP7c1 para esconder divergências.

## Validação

```sh
python3 tool/audit_current_provenance.py
python3 tool/test_audit_current_provenance.py
python3 tool/validate_atlas.py currents assets/data/ideological_currents.json 289
```

Esperado: 8 fichas com revisão textual parcial registrada, 281 ainda sem essa revisão, 289 com revisão numérica pendente e `publication_ready: false`. O auditor é offline e verifica a integridade estrutural, não a veracidade futura ou o acesso atual aos endereços. Não publicar nem regenerar o EPACK como catálogo validado.
