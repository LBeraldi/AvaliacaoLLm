# Changelog

## 0.1.2 — 2026-08-17

- Corrige a atribuição de autoria do software (pyproject.toml, CITATION.cff, .zenodo.json,
  LICENSE, README): o autor é Lucas Beraldi, não o autor do Prompt Universal, que continua
  citado separadamente onde a licença CC BY 4.0 dele exige.

## 0.1.1 — 2026-08-17

- Sem mudanças de código; nova release para acionar o arquivamento automático no Zenodo
  (o toggle de integração GitHub–Zenodo foi ativado após a release 0.1.0).

## 0.1.0 — 2026-08-13

- MVP com matriz multiprovedor via Inspect AI.
- Execução configurável em um comando, dry-run e limites de custo/tempo.
- Manifesto com hashes, ambiente, logs e modelo resolvido.
- Análise pareada com tentativas agregadas e bootstrap por caso.
- Veto de regressão em casos críticos e bloqueio de inferência em dados sintéticos.
- Geração A/B cega com apresentações espelhadas em lotes separados.
- Prompt canônico v1.0.0 preservado byte a byte e atribuído ao DOI do Zenodo.
