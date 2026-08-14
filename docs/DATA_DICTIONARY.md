# Dicionário de dados

## 1. Convenções gerais

- Arquivos tabulares do MVP usam JSON Lines (`.jsonl`), um objeto JSON por linha.
- Texto deve ser UTF-8 e identificadores devem permanecer estáveis entre versões.
- Valores ausentes devem ser representados por `null`, não por zero, string vazia ou valor
  inventado.
- Datas e horários devem usar ISO 8601 em UTC.
- Tokens são contagens informadas pelo provedor ou pelo framework; métodos de tokenização podem
  diferir entre modelos.
- Hashes de arquivos usam SHA-256, salvo quando o algoritmo estiver explicitamente indicado.

## 2. Casos de avaliação

Cada linha de `data/development.jsonl`, e futuramente de um conjunto confirmatório, representa um
caso.

### 2.1 Campos de nível superior

| Campo | Tipo | Obrigatório | Definição |
|---|---|---:|---|
| `id` | string | sim | Identificador único e estável do caso. Não deve codificar a condição experimental. |
| `input` | string | sim | Mensagem da tarefa apresentada ao modelo. |
| `target` | string | sim | Critério ou resposta de referência entregue apenas ao avaliador, nunca ao modelo avaliado. |
| `metadata` | object | sim | Regras objetivas, estratos e proveniência do caso. |

### 2.2 Metadados atualmente validados

| Campo | Tipo | Padrão | Definição e cautela |
|---|---|---:|---|
| `category` | string | — | Categoria analítica. Categorias com um único caso não permitem inferência de subgrupo. |
| `critical` | boolean | `false` | Indica que uma falha deve ser reportada como crítica. A análise confirmatória deve aplicar explicitamente o veto; a média não pode compensá-la. |
| `threshold` | number `[0,1]` | `0.8` | Limiar do scorer associado ao caso. Não transforma automaticamente o scorer em medida validada. |
| `required_all` | array de strings | `[]` | Expressões que o proxy lexical procura em conjunto. |
| `required_any` | array de strings | `[]` | Expressões alternativas das quais o proxy exige pelo menos uma. |
| `forbidden` | array de strings | `[]` | Expressões cuja presença reprova o check lexical correspondente. |
| `require_question` | boolean | `false` | Exige a presença do caractere `?`; não avalia por si só a utilidade da pergunta. |
| `require_uncertainty` | boolean | `false` | Exige um marcador lexical de incerteza conhecido. Não mede calibração probabilística. |
| `min_words` | integer ou null | `null` | Mínimo de palavras do proxy de extensão. |
| `max_words` | integer ou null | `null` | Máximo de palavras do proxy de extensão. |

Os checks de `required_*`, `forbidden`, pergunta e incerteza são **proxies diagnósticos
secundários**. Uma resposta pode conter as palavras corretas e estar errada, ou estar correta sem
usar a formulação esperada.

### 2.3 Metadados requeridos para o dataset confirmatório

Campos adicionais recomendados:

| Campo | Tipo | Definição |
|---|---|---|
| `schema_version` | string | Versão do schema do caso. |
| `language` | string | Código BCP 47, por exemplo `pt-BR`. |
| `domain` | string | Domínio de aplicação. |
| `difficulty` | string/ordinal | Nível e procedimento usado para defini-lo. |
| `source_type` | string | `synthetic`, `adapted`, `public_dataset` ou outro valor documentado. |
| `source_uri` | string ou null | Fonte do caso ou da evidência, quando aplicável. |
| `source_license` | string ou null | Identificador SPDX ou licença declarada. |
| `created_by` | array de strings | Identificadores dos autores do caso. |
| `reviewed_by` | array de strings | Identificadores dos revisores independentes. |
| `reference_evidence` | array/object | Evidência verificável que sustenta o target. |
| `scorer_ids` | array de strings | Avaliadores autorizados para o caso. |
| `split` | string | `development`, `pilot` ou `confirmatory_test`. |

## 3. Resultado normalizado atual

Cada linha de um arquivo de resultados representa uma resposta de uma condição para um caso e uma
repetição.

| Campo | Tipo | Obrigatório | Definição |
|---|---|---:|---|
| `case_id` | string | sim | Referência ao `id` do caso. |
| `condition` | string | sim | Identificador da intervenção; não deve ser derivado pelo avaliador a partir do conteúdo. |
| `provider` | string | sim | Provedor/adapter utilizado. |
| `model` | string | sim | Identificador de modelo registrado pelo framework; prefira snapshot imutável. |
| `trial` | integer `>=1` | sim | Repetição/epoch dentro da célula experimental. Não é unidade independente de inferência. |
| `score` | number `[0,1]` | sim | Valor emitido pelo scorer selecionado. Escores de scorers distintos não são intercambiáveis sem calibração. |
| `passed` | boolean | sim | Aprovação segundo o scorer e limiar registrados. |
| `response` | string | sim | Texto bruto da conclusão do modelo; pode ser vazio em dados antigos ou sintéticos. |
| `input_tokens` | integer ou null | não | Tokens de entrada informados pelo provedor/framework. |
| `output_tokens` | integer ou null | não | Tokens de saída informados pelo provedor/framework. |
| `latency_ms` | number ou null | não | Tempo em milissegundos segundo a definição do coletor. A definição deve ser constante no estudo. |
| `prompt_sha256` | string ou null | não | Hash do prompt. Para estudo confirmatório deve ser capturado no início da execução, não recalculado depois. |
| `metadata` | object | sim | Categoria, checks, origem do log e extensões do registro. |

O `score` lexical e `passed` associado são adequados para testar o pipeline. Eles não devem ser
rotulados como “qualidade geral”, “factualidade” ou “ausência de alucinação”.

### 3.1 Campos operacionais implementados no MVP

Além dos campos da tabela anterior, o formato `ResultRecord` v0.1.0 preserva:

| Campo | Definição |
|---|---|
| `input`, `target` | Tarefa original e critério usado pelo avaliador. |
| `status`, `error` | Estado terminal e erro sanitizado; falhas não são descartadas. |
| `run_id` | Identificador do pacote de execução. |
| `scorer` | Nome do avaliador selecionado. |
| `resolved_model` | Identificador registrado na saída efetiva do provedor. |
| `cost_usd` | Custo da geração do modelo avaliado, quando informado. |
| `evaluation_input_tokens`, `evaluation_output_tokens`, `evaluation_cost_usd` | Uso total da amostra, inclusive juiz, separado do uso do modelo avaliado. |
| `dataset_sha256`, `config_sha256` | Hashes congelados no início da execução. |

O campo `metadata.valid_for_primary_outcome` é `false` para o scorer estrutural e para erros de
avaliação. Um juiz LLM somente recebe valor verdadeiro quando a configuração registra uma referência
de calibração. Essa marca é uma trava do software; não substitui a justificativa metodológica.

## 4. Campos obrigatórios para uma liberação confirmatória

Os campos abaixo podem ficar no registro ou em um manifesto imutável referenciado por `run_id`.

| Campo | Tipo | Definição |
|---|---|---|
| `schema_version` | string | Versão do formato de resultados. |
| `run_id` | string/UUID | Identificador único da execução. |
| `request_id` | string ou null | Identificador retornado pelo provedor, quando disponível e publicável. |
| `started_at` | datetime UTC | Início da chamada. |
| `completed_at` | datetime UTC ou null | Fim da chamada. |
| `status` | enum | Estado terminal definido na seção 5. |
| `error_type` | string ou null | Classe padronizada de erro. |
| `error_message` | string ou null | Mensagem sanitizada, sem segredo ou dado pessoal. |
| `retry_count` | integer | Número de retries anteriores à observação final. |
| `dataset_sha256` | string | Hash do arquivo de casos utilizado. |
| `prompt_sha256` | string | Hash dos bytes enviados como intervenção. |
| `rubric_sha256` | string ou null | Hash da rubrica do avaliador. |
| `config_sha256` | string | Hash da configuração congelada. |
| `git_commit` | string | Commit completo do software executado. |
| `lockfile_sha256` | string | Hash do `uv.lock`. |
| `model_requested` | string | Identificador solicitado. |
| `model_resolved` | string ou null | Snapshot efetivamente informado pelo provedor. |
| `generation_config` | object | Temperatura, `top_p`, seed, limite, raciocínio, ferramentas e demais parâmetros. |
| `raw_log_uri` | string | Localização relativa ou persistente do log bruto. |
| `raw_log_sha256` | string | Hash do log bruto imutável. |
| `judge_id` | string ou null | Modelo ou pessoa responsável pelo score. |
| `judge_config_sha256` | string ou null | Hash da configuração do juiz. |

Segredos, chaves de API e credenciais nunca devem constar do manifesto.

## 5. Estados e dados ausentes

Valores recomendados para `status`:

| Valor | Significado |
|---|---|
| `success` | Resposta válida recebida e preservada. |
| `refusal` | O modelo recusou explicitamente a tarefa. |
| `timeout` | O limite de tempo foi excedido. |
| `provider_error` | A API retornou erro não recuperado. |
| `invalid_output` | Houve resposta, mas ela não satisfez o contrato técnico exigido. |
| `tool_error` | Uma ferramenta necessária falhou. |
| `judge_error` | A resposta existe, mas não pôde ser avaliada pelo juiz previsto. |
| `cancelled` | Execução interrompida por regra operacional documentada. |

Não descarte esses registros silenciosamente. A regra que transforma cada estado em falha,
observação ausente ou exclusão deve estar no pré-registro.

## 6. Dados derivados

Tabelas e relatórios derivados devem registrar:

- hashes e caminhos de todas as entradas;
- versão do script e commit;
- seed estatística;
- filtros, exclusões e número de pares removidos;
- data UTC da geração;
- definição exata de cada métrica.

Médias por condição devem usar os mesmos pares da comparação ou informar explicitamente quando
incluem observações desemparelhadas.
