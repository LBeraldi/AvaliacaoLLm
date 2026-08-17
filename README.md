# AvaliacaoLLM

*[Read in English](README_EN.md)*

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.21980030.svg)](https://doi.org/10.5281/zenodo.21980030)

MVP funcional para medir, comparar e melhorar respostas de LLMs com um protocolo reproduzível,
multiprovedor e aproveitável em pesquisa acadêmica.

O projeto executa a mesma bateria sob condições diferentes — por padrão, uma instrução mínima e o
**Prompt Universal de Rigor e Eficiência v1.0.0** — e preserva respostas, falhas, uso, hashes, logs e
ambiente em um pacote de execução auditável.

> O software mede o que o protocolo define; ele não prova por si só que um prompt melhora “qualquer
> IA”. O dataset incluído é sintético e o scorer lexical é apenas uma proxy diagnóstica.

## O que já funciona

- Matriz `condições × modelos` em um comando, via Inspect AI.
- OpenAI, Anthropic, Google e qualquer adapter compatível com o Inspect.
- Dry-run com validação, hashes, chaves necessárias e estimativa de chamadas.
- Limites explícitos de tokens, tempo, concorrência, retries e custo.
- Manifesto com configuração, Git, Python, pacotes, `uv.lock`, modelos e artefatos.
- Respostas e erros normalizados em JSONL; logs brutos permanecem em `.eval`.
- Tentativas agregadas dentro de `caso × modelo × condição` e bootstrap por caso.
- Resultados por modelo, uso, latência, custo e veto para regressões críticas.
- A/B cego com atribuição HMAC e dois lotes espelhados para revisores distintos.
- Juiz LLM opcional, rubrica versionada e trava de calibração.
- Prompt do Zenodo preservado byte a byte, com licença e proveniência verificáveis.

## Stack

- Python 3.11+
- [Inspect AI](https://inspect.aisi.org.uk/) para execução, provedores e logs
- Pydantic para schemas e validação
- YAML para configurações versionáveis
- `uv` para ambiente e lockfile
- Pytest, Ruff e Pyright para qualidade

Essa camada evita acoplar o estudo diretamente ao SDK de um único provedor. Os identificadores e
recursos disponíveis ainda dependem da conta e do adapter utilizado.

## Início rápido — sem API e sem custo

No PowerShell, a partir da raiz do projeto:

```powershell
python -m pip install --user uv
python -m uv sync --frozen --all-extras

python -m uv run avalia-llm doctor
python -m uv run avalia-llm run --config experiments/demo.yaml --dry-run
python -m uv run avalia-llm run --config experiments/demo.yaml
```

O demo usa `mockllm/model`. Ele valida o pipeline completo, mas não produz evidência empírica.

Cada execução cria:

```text
runs/<run_id>/
├── manifest.json
├── logs/*.eval
├── results.jsonl
├── summary.json
└── summary.md
```

`runs/` está no `.gitignore`, pois respostas e logs podem conter dados sensíveis.

## Executar um piloto real

1. Copie a configuração e substitua os placeholders pelos modelos disponíveis na sua conta:

```powershell
Copy-Item experiments/pilot.example.yaml experiments/pilot.yaml
```

2. Copie `.env.example` para `.env` e preencha somente os provedores usados:

```dotenv
OPENAI_API_KEY=
ANTHROPIC_API_KEY=
GOOGLE_API_KEY=
# ou GEMINI_API_KEY=
```

3. Faça o dry-run antes de qualquer chamada paga:

```powershell
python -m uv run avalia-llm run --config experiments/pilot.yaml --dry-run
```

4. Confira modelos, número de chamadas, hashes, `cost_limit_usd` e demais limites; então execute:

```powershell
python -m uv run avalia-llm run --config experiments/pilot.yaml
```

Prefixos usuais do Inspect:

```text
openai/<snapshot-ou-modelo>
anthropic/<snapshot-ou-modelo>
google/<snapshot-ou-modelo>
```

Prefira snapshots imutáveis. Uma seed não garante determinismo de API e pode não ser aceita por
todos os provedores; mantenha `runtime.seed: null` quando comparar adapters heterogêneos.

## Configuração do experimento

Os arquivos em `experiments/` definem:

- dataset e condições;
- modelos e rótulos;
- número de tentativas e parâmetros de geração;
- limites operacionais;
- scorer, bootstrap e seed analítica;
- fase do estudo e pré-registro;
- diretório dos artefatos.

Caminhos relativos são resolvidos contra o próprio arquivo YAML, não contra o diretório de onde o
comando foi chamado. O schema rejeita campos desconhecidos e matrizes inconsistentes.

## Scorers

### Proxy estrutural

`rigor_rules` procura expressões, pergunta, marcadores de incerteza e limites de palavras definidos
nos casos. Isso ajuda a testar o software e a diagnosticar formato, mas pode gerar falsos positivos
e negativos. O pipeline marca automaticamente:

```json
{"scorer_kind":"structural_proxy","valid_for_primary_outcome":false}
```

Portanto, um intervalo positivo desse scorer não pode virar conclusão de “mais rigor”, “menos
alucinação” ou “melhor qualidade”.

### Juiz LLM opcional

Exemplo de configuração:

```yaml
grader:
  enabled: true
  model: google/<modelo-julgador>
  rubric: ../prompts/grader-rubric.md
  temperature: 0.0
  calibration_reference: docs/calibration-v1.md

analysis:
  scorer: model_graded_qa
```

A rubrica exige `GRADE: C`, `GRADE: P` ou `GRADE: I`. Para desfecho primário, calibre o juiz contra
avaliações humanas independentes e registre a referência; idealmente, use uma família diferente da
que gerou a resposta. A marca de calibração no YAML é proveniência, não evidência automática de
validade.

## Avaliação A/B cega

Depois de gerar resultados reais, crie dois lotes espelhados e uma chave privada:

```powershell
python -m uv run avalia-llm blind-pairs `
  --results runs/<run_id>/results.jsonl `
  --output runs/<run_id>/review/batch-a.jsonl `
  --mirror-output runs/<run_id>/review/batch-b.jsonl `
  --key-output runs/<run_id>/private/blinding-key.jsonl
```

- Entregue cada lote a revisores diferentes.
- Não compartilhe a chave antes do congelamento das anotações.
- Preencha `reviewer`, `winner` (`A`, `B` ou `tie`) e `rationale`.
- A pergunta e o critério acompanham as respostas; condição, provedor e modelo permanecem ocultos.

O espelhamento permite medir instabilidade de posição. Ele não substitui treinamento de avaliadores,
dupla anotação, concordância e adjudicação.

## Análise de resultados normalizados

Para recalcular o relatório sem repetir chamadas:

```powershell
python -m uv run avalia-llm analyze `
  --results runs/<run_id>/results.jsonl `
  --baseline baseline `
  --candidate universal_v1 `
  --json-output runs/<run_id>/summary-reproduced.json `
  --markdown-output runs/<run_id>/summary-reproduced.md
```

O comparador:

1. agrega tentativas dentro de cada `caso × modelo × condição`;
2. calcula a diferença em cada célula pareada;
3. agrega modelos dentro do caso;
4. faz bootstrap usando `case_id` como cluster;
5. recusa proveniência incompatível;
6. aplica veto se qualquer célula crítica regredir;
7. impede decisão confirmatória com dados sintéticos, pares ausentes, desbalanceamento, proveniência
   incompleta ou scorer inválido para o desfecho primário.

Análises por categoria são rotuladas como exploratórias. Para artigo confirmatório, siga o método
pré-registrado; um modelo misto/hierárquico pode ser mais adequado que o resumo do MVP.

## Fluxo acadêmico recomendado

1. Use `data/development.jsonl` somente para depuração e piloto.
2. Crie casos confirmatórios sem derivá-los das palavras do prompt.
3. Faça revisão especializada, datasheet e análise de potência.
4. Preencha e registre `docs/PREREGISTRATION_TEMPLATE.md`.
5. Congele dataset, rubrica, config, código e lockfile por hash.
6. Execute snapshots pré-especificados, preservando erros e timeouts.
7. Faça avaliação cega, dupla e calibrada.
8. Relate qualidade e eficiência separadamente, inclusive custo dos tokens extras do prompt.
9. Publique desvios, resultados nulos, limitações e conflitos de interesse.
10. Gere um DOI próprio para o estudo/software; o DOI do prompt identifica somente a intervenção.

Documentos principais:

- [Método](docs/METHOD.md)
- [Modelo de pré-registro](docs/PREREGISTRATION_TEMPLATE.md)
- [Dicionário de dados](docs/DATA_DICTIONARY.md)
- [Reprodutibilidade](docs/REPRODUCIBILITY.md)
- [Datasheet do dataset de desenvolvimento](data/README.md)
- [Proveniência do prompt](provenance/prompt-universal-v1.0.0.json)

## Prompt canônico e DOI

`prompts/universal-v1.0.0.md` é uma cópia byte a byte de `PROMPT.md` da versão publicada:

```text
DOI da versão: 10.5281/zenodo.21876589
DOI conceitual: 10.5281/zenodo.21876588
SHA-256: 9378b68ba2cf4b83cc4e92c41dffe7d3795171bc35c77a1b6b0f39cf008e97a8
```

Verificação no PowerShell:

```powershell
(Get-FileHash prompts/universal-v1.0.0.md -Algorithm SHA256).Hash.ToLowerInvariant()
```

Citação:

> Lustosa Sobrinho, R. (2026). *Universal Prompt for Rigor and Efficiency (Prompt Universal de
> Rigor e Eficiência)* (Version v1.0.0) [Computer software]. Zenodo.
> <https://doi.org/10.5281/zenodo.21876589>

O prompt permanece sob CC BY 4.0; o código do AvaliacaoLLM está sob MIT. Veja `NOTICE.md`,
`LICENSES/` e `CITATION.cff`.

### Como citar o AvaliacaoLLM

```text
DOI desta versão (v0.1.1): 10.5281/zenodo.21980031
DOI conceitual (sempre a versão mais recente): 10.5281/zenodo.21980030
```

> Lustosa Sobrinho, R. (2026). *AvaliacaoLLM: avaliação mensurável e reproduzível de respostas de
> LLMs* (Version v0.1.1) [Computer software]. Zenodo. <https://doi.org/10.5281/zenodo.21980031>

Cite o software e o Prompt Universal separadamente — são artefatos com DOIs distintos, e o DOI do
prompt identifica apenas a intervenção, não o instrumento de medição.

## Verificação do código

```powershell
python -m uv run pytest
python -m uv run ruff check .
python -m uv run ruff format --check .
python -m uv run pyright
```

## Limitações

- Resultados via API não representam automaticamente ChatGPT, Claude.ai ou Gemini, que podem usar
  instruções, memória, ferramentas e políticas adicionais.
- Parâmetros homônimos não são necessariamente equivalentes entre provedores.
- Aliases e modelos externos podem mudar; preserve data, snapshot resolvido e logs.
- Juízes LLM podem favorecer posição, comprimento, estilo ou a própria família.
- Respostas e termos de uso dos provedores precisam ser revisados antes de um depósito público.
- O executor embaralha tarefas, mas não implementa sozinho todo delineamento temporal possível.
