# WP1b — Proveniência e diagnóstico do desempenho Web

## Baseline e segunda observação (Lighthouse 13.6.0, mobile)
| Captura BRT | Score | FCP | LCP | TBT | SI | CLS | Main thread | JS | Payload |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2026-11-29 21:41 | 64 | 0,8 s | 0,8 s | 1720 ms | 11,3 s | 0 | 4,2 s | 3,1 s | 5096 KiB |
| 2026-11-29 21:51 | 60 | 0,8 s | 0,8 s | 3820 ms | 14,0 s | 0 | 7,6 s | 5,7 s | 5124 KiB |

PR #6 merge: 2026-11-29 21:51:06 BRT, commit 4131fb181ab7f569c645214226e0eac9af2d4354.
A revisão efetivamente servida nas duas capturas não está comprovada. Não atribuir regressão
ao WP1 apenas por estes resultados. Green funcional não prova ganho de desempenho.

## Reproduzir
- Build de referência pré-WP1: e7295ecc4256bc33230a47aa7fbb2a6d12856a81.
- Build WP1: 4131fb181ab7f569c645214226e0eac9af2d4354.
- A partir deste PR, usar `bash tool/build_portable.sh web` para gerar
  `build/web/release.json` e meta espectro-build. A compilação direta com Flutter
  não gera a proveniência. O manifesto identifica o commit e os hashes dos
  artefatos finais, e sinaliza modificações rastreadas; não certifica arquivos
  não rastreados ou a identidade do deployment.
- Confirmar /release.json na origem publicada por uma requisição sem Service Worker.
- Testar em perfis novos, em mobile e com mesma versão/configuração do Lighthouse,
  em cinco execuções alternadas de cada build. Preservar anúncios, consentimento,
  armazenamento e a mesma jornada. Registrar cache frio e quente separadamente.
- Capturar o trace do Chrome DevTools Performance, desde navegação até
  a primeira interação funcional. Exportar LHR JSON e trace.
- No console do Chrome, executar:
  `performance.getEntriesByType('mark').filter(e => e.name.startsWith('espectro:')).map(e => ({phase:e.name,ms:Math.round(e.startTime)}))`.
  As marcas são locais; não há envio de telemetria pessoal.

## Fases instrumentadas
bootstrap-request → dart-main → data-start → asset-read-start/end →
parse-questions-start/end → parse-catalog-start/end → parse-media-start/end →
data-end → storage-start/end → run-app → flutter-first-frame.
Também há offline-register. O custo entre run-app e primeiro frame inclui
a construção e pintura inicial da UI, não apenas o motor.
Marcas ausentes indicam fase não alcançada ou ambiente incompatível;
não substituir por zero.

## Gates
- `python3 -m unittest discover -s tool/web -p 'test_*.py'`.
- Flutter analyze/test e build Web release.
- Confirmar /release.json e hashes após deploy.
- Quiz, atlas, deep links, persistência, anúncios e offline após instalação completa.
- Nenhuma mudança de comportamento/algoritmo de cálculo neste PR.
- Não promover uma otimização por nota isolada; avaliar mediana TBT, SI,
  primeiro frame e interação, além da integridade funcional.
