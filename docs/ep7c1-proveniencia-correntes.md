# EP7c1 — Proveniência e congelamento do catálogo ideológico

## Alcance

Esta etapa é uma auditoria interna de proveniência, não uma revisão bibliográfica individual das 289 correntes e não uma validação psicométrica. Conserva integralmente os valores, dispersões, relevâncias e notas de eixos e tríades legados, para regressão. A base não contém um snapshot completo anterior a todas as calibrações. Não se tenta desfazer matematicamente ajustes sem histórico, nem inventar posições substitutas. O uso dos valores na comparação de desenvolvimento permanece; a base não está pronta para publicação como resultado validado.

## Registros afetados

Dos 5.202 registros dimensionais, 1.035 `primary_supported` usam o localizador genérico `Seções sobre ...`, e 3.998 `editorial_synthesis` usam `leitura temática ...`. Os dois padrões estão nos geradores legados; não demonstram consulta a um trecho que sustente a afirmação. O patch converte os 5.033 registros para `unreviewed` e retira as URLs do registro dimensional ativo, conservando a bibliografia da ficha. Os 131 registros primários mais específicos e as 38 reconstruções editoriais são preservados sem nova certificação. As evidências anteriores podem ser recuperadas no snapshot Git pré-EP7c1; o manifesto registra seus hashes, os hashes da evidência ativa e a classificação da origem.

Cada uma das 289 fichas declara `coordinateReviewPending: true`. A tela de resultados e a cópia de seu resumo exibem aviso de estimativa provisória, assim como a aba de dimensões da ficha. Outros fluxos de exibição e exportação, inclusive PDF e compartilhamento, ainda devem passar por auditoria própria. Não lançar esta base como validada.

## Regras de curadoria

- Desativados seis geradores legados de preenchimento, calibração e promoção documental. Não executar outros scripts históricos de mutação do catálogo durante a revisão; o gerador amplo `complete_all_18_dimensions.py` já foi bloqueado no EP7a.
- O validador de correntes continua verificando IDs, esquema, intervalos e composições, mas não exige distâncias mínimas, vencedor exclusivo ou distribuição artificial de resultados. Relevância zero é uma lacuna legítima.
- Igualdade de coordenadas entre tradições não é evidência de erro; tampouco diferenças numéricas são prova de diferença doutrinária.
- Evidência qualitativa precisa delimitar documento, autor/instituição, edição, data, trecho, escopo, interpretações concorrentes e limitações. Uma fonte autêntica não prova intensidade numérica. Uma dimensão não abordada deve continuar desconhecida, não neutra.
- O catálogo mantém os registros de reconstruções editoriais anteriores como tais, não como respostas reais de autores nem como medições.

## Validação

```sh
python3 tool/audit_current_provenance.py
python3 tool/test_audit_current_provenance.py
python3 tool/validate_atlas.py currents assets/data/ideological_currents.json 289
```

O controle de publicação `python3 tool/audit_current_provenance.py --require-reviewed` deve retornar código 2 nesta fase. É um controle manual, não uma integração CI automática. O manifesto verifica a integridade exata do baseline EP7c1; não se deve atualizá-lo apenas para fazer o teste passar após editar uma coordenada. A próxima fase deve introduzir registros de revisão individualizados e um validador de transição.

## Pendências

1. Revisar os 131 registros específicos e as 38 reconstruções, confrontando os documentos reais e o escopo das respectivas correntes.
2. Reconstruir as evidências temáticas por dimensão, com prioridade às definições e conceitos centrais. Não inventar parâmetros ou proporções para completar as 18 dimensões.
3. Revisar as regras de semântica dos eixos e tríades; não confundir intervenção militar e intervenção econômica, nem religiosidade individual e laicidade institucional.
4. Substituir o catálogo numérico legado somente com proveniência verificável e tratar lacunas e incerteza na comparação. Revisar os resultados, interface, relatórios exportados e EPACK antes de aprovar a publicação.
