# EP7a — Integridade do painel de votações legislativas

Data da revisão: 2026-11-27. Escopo: o painel histórico de 52 votações presente
no snapshot de auditoria, não a totalidade dos registros do Congresso.

## Resultado e limites

- 42 entradas da Câmara, 10 do Senado. 49 possuem registros nominais e tiveram
  matéria, objeto, sessão/data e totais Sim/Não confrontados com páginas oficiais.
  A associação com o ID da API da Câmara foi feita pelo cache, matéria e placar;
  a consulta atual dos detalhes pelo próprio ID ainda deve ser executada.
- Três caches da Câmara são vazios: `2078295-198`, `1594910-114`, `2269745-73`.
  Nenhuma conclusão sobre presença, ausência ou voto individual pode ser tirada deles.
- 17.655 linhas armazenadas: 17.392 Sim/Não e 263 de outras categorias. Estas
  não são convertidas em votos contrários, favoráveis, ausência ou coordenadas.
- O manifesto guarda as datas legadas para rastreabilidade, separadas das datas
  de sessão, registros nominais e informes legislativos. Não infere horário de
  encerramento da votação a partir de registros individuais.
- O manifesto corrige metadados factuais, não interpreta motivações nem recalcula
  coordenadas ideológicas. Um voto em destaque, urgência ou emenda não equivale
  ao voto sobre todo o texto. Mesmo um voto de mérito não demonstra por si só
  uma posição geral do parlamentar, nem sua motivação.
- Os totais foram conferidos nas fontes públicas indicadas por entrada. A
  reconferência individual pela API não foi realizada no ambiente de revisão
  (sem acesso direto aos endpoints). A comparação online implementada abaixo
  permite identificar diferenças por ID, mas não certifica automaticamente a
  interpretação jurídica do objeto nem a identidade entre casas diferentes.

## Arquivos

`tool/curation/ep7a_rollcall_manifest.json` é o inventário revisado. Contém o
objeto votado, matéria, datas, fontes oficiais, placar Sim/Não, categorias do
cache e notas de divergência. `cache_file_sha256` é o digest do arquivo local
revisado; `recorded_http_sha256` é o digest declarado pelo gerador original,
não uma prova independente da autenticidade do corpo HTTP histórico.

`tool/audit_legislative_rollcalls.py` usa somente a biblioteca padrão do Python.
A execução offline confere cobertura do painel legado, hashes, identidade do
cache, datas, contagens, ausência de IDs parlamentares duplicados e placares.
A execução online compara cada registro por ID da casa e categoria original,
consulta os detalhes das votações da Câmara e registra divergências/erros em
relatório. Uma resposta paginada incompleta é rejeitada; uma divergência não é
aplicada automaticamente. A chave de identidade é casa + ID parlamentar, e não
nome, UF ou partido. A vinculação de pessoas entre casas exige revisão própria.

```sh
python3 tool/audit_legislative_rollcalls.py
python3 tool/audit_legislative_rollcalls.py --online
python3 -m unittest discover -s tool -p 'test_audit_legislative_rollcalls.py'
```

Os relatórios são escritos em `build/espectro_audit/ep7a/`:

- `summary.json`: totais e resultados das verificações solicitadas.
- `rollcalls.json`: manifesto e, se solicitada, comparação online e detalhes da API.
- `nominal_votes.jsonl`: registros do cache preservados, inclusive categorias
  diversas de Sim/Não. Os campos de verificação das linhas referem-se ao snapshot
  original, não são automaticamente promovidos pela reconferência online.

Códigos de saída: 0 para execução sem divergências/erros detectados nas checagens
solicitadas (caches vazios continuam não validados); 1 para divergência ou falha
online; 2 para falha de integridade/entrada. Uma execução com erro não deve ser
interpretada como aprovação. O script não modifica caches nem assets.

## Bloqueio de regeneração e etapa seguinte

O gerador legado `build_legislative_profiles` e os pontos de entrada de
`complete_all_18_dimensions.py` que completam o catálogo ou as personalidades
expandidas foram bloqueados deliberadamente. O código antigo permanece para
rastreabilidade, mas não deve ser reutilizado para produzir evidências.

**Este patch não atualiza os JSON já publicados em `assets/data`, os dossiês,
as relações, a interface ou o EPACK.** Esses artefatos ainda contêm os resultados
da geração anterior. Não considerar o Atlas parlamentar aprovado nem publicar
uma versão com tais resultados como se já fossem corrigidos. EP7b deverá retirar
as evidências sintéticas e as derivadas de mapeamentos não validados, preservar
registros factuais e permitir dimensões indeterminadas, inclusive quando uma
ficha perder toda a cobertura. O EPACK será regenerado após a revisão dos dados.
