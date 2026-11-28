# EP7b — Registros parlamentares sem coordenadas não auditadas

Escopo: as 1.404 fichas estendidas de nível 2 do snapshot enviado em EP7. O painel EP7a tem 52 votações, 49 com registros nominais e 3 caches vazios em quarentena. A conferência nominal online reportada pelo usuário retornou correspondência dos 49 caches. A ferramenta EP7b não repete a consulta; pode conferir o relatório local EP7a com `--online-report`.

## Saneamento

- Retiradas da base ativa 25.272 coordenadas e as respectivas 25.272 evidências por dimensão. Incluem 9.000 preenchimentos sintéticos e 16.272 coordenadas legadas cuja conversão de voto para posição ainda não foi validada. Mapas vazios significam indeterminação, não posição zero.
- Retiradas 1.404 relações estendidas envolvendo essas fichas. Preservadas as demais 1.073 relações, sem certificá-las como corretas. O gerador legado de relações não deve recriar vínculos parlamentares.
- Preservados os 1.404 identificadores de fichas e os 17.655 registros brutos EP7a. Nenhuma alteração em cache, matéria ou categoria nominal original. O inventário exportado é indexável por casa, ID parlamentar e ID da votação.
- Em 1.333 fichas há um único ID institucional não compartilhado com outra ficha legada; nome e UF aparecem em pelo menos um registro daquele ID. A interface mostra os 15.808 registros correspondentes, com nome, partido/UF do registro, matéria, objeto e data da sessão e, se existente, data/hora do registro nominal. As URLs das APIs permanecem disponíveis. O vínculo não certifica a biografia integral ou o retrato.
- 71 fichas permanecem com identidade em revisão: 52 associavam Câmara e Senado, e 10 IDs da Câmara eram compartilhados por mais de uma ficha (há sobreposição). Não há união automática de registros nessas fichas; as URLs institucionais legadas são mantidas para investigação, não como certificação de identidade. Nenhum dos 1.847 registros não atribuídos às fichas saneadas é descartado; incluem também IDs sem ficha correspondente no conjunto de 1.404.
- A interface não oferece classificação de espectro, gráficos dimensionais ou proximidade para esses registros de cobertura zero. A contagem do Atlas refere-se a fichas, não indivíduos únicos nem cadeiras atuais. Os demais perfis (inclusive os políticos do núcleo de 129 personalidades) não são auditados nesta etapa.

## Verificação local

```sh
python3 tool/audit_parliamentary_quarantine.py --online-report
python3 -m unittest discover -s tool -p 'test_audit_parliamentary_quarantine.py'
flutter test test/domain/parliamentary_profiles_test.dart test/domain/tiered_catalog_expansion_test.dart test/data/app_data_cache_test.dart
```

O auditor verifica a estrutura do manifesto, hashes/contagens dos caches, projeção factual exata das fichas, ausência de coordenadas, evidências dimensionais e relações parlamentares. `--online-report` exige o relatório salvo em `build/espectro_audit/ep7a/rollcalls.json`, correspondente ao manifesto, sem divergências; não constitui assinatura do relatório nem nova verificação na rede. Se o relatório tiver sido sobrescrito por uma execução offline, refaça EP7a online antes de usar esse parâmetro.

Saída: `build/espectro_audit/ep7b/summary.json`, `profile_identity_map.json`, `nominal_votes.jsonl`. O último guarda todos os registros, mesmo os não atribuídos, com fonte oficial, objeto, matéria e hash do cache. O arquivo não contém inferências de motivação. O auditor não modifica os assets.

## Limites e integração

O patch é construído sobre o snapshot EP7 + EP7a e não altera Rust, ABI ou perguntas. Os JSON do núcleo, das correntes e das demais categorias permanecem como antes, sujeitos à auditoria posterior. O JSON estendido aumenta porque a interface passa a carregar todos os registros vinculados com texto e fontes; os dossiês diminuem. A carga inicial e a eventual leitura sob demanda das votações devem ser reavaliadas na integração final, sem sacrificar a verificabilidade do conteúdo. O EPACK antigo não é válido para a base saneada; não utilizar seus resultados em EP7. A regeneração e equivalência ficam para EP7h. Os testes Flutter não foram executados no ambiente de preparação do patch (SDK indisponível).
