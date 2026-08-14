# Modelo de pré-registro

> Preencha, congele e registre este documento antes de acessar qualquer resultado do conjunto
> confirmatório. Substitua todos os campos entre colchetes. Desvios posteriores devem ser mantidos
> em uma seção própria, sem reescrever retroativamente o plano original.

## 1. Identificação

- Título do estudo: `[título]`
- Versão do protocolo: `[semver]`
- Data e hora UTC do congelamento: `[AAAA-MM-DDThh:mm:ssZ]`
- Repositório e commit: `[URL]`, `[SHA completo]`
- SHA-256 deste protocolo: `[hash]`
- Registro público e timestamp: `[OSF/registro equivalente]`
- Autores e afiliações: `[nomes]`
- Financiamento: `[fonte ou nenhum]`
- Conflitos de interesse: `[inclua se o autor do prompt participa do estudo]`
- Aprovação ética ou justificativa de não aplicabilidade: `[detalhes]`

## 2. Questão e hipóteses

### Questão primária

`[População de tarefas/modelos, intervenção, comparador e desfecho]`

### Hipótese primária

`[direcional ou não direcional, com estimando explicitamente definido]`

### Hipóteses secundárias

1. `[hipótese]`
2. `[hipótese]`

### Alegações fora do escopo

`[por exemplo: interfaces web, outros idiomas, modelos futuros, agentes com ferramentas]`

## 3. Intervenções

Para cada condição, registre o texto completo ou um arquivo imutável:

| Condição | Papel da mensagem | Caminho/URI | Versão | SHA-256 |
|---|---|---|---|---|
| Controle | `[system/user]` | `[caminho]` | `[versão]` | `[hash]` |
| Universal | `[system/user]` | `[caminho]` | `v1.0.0` | `9378b68ba2cf4b83cc4e92c41dffe7d3795171bc35c77a1b6b0f39cf008e97a8` |
| `[opcional]` | `[papel]` | `[caminho]` | `[versão]` | `[hash]` |

Prompt canônico: DOI de versão `10.5281/zenodo.21876589`; DOI conceitual
`10.5281/zenodo.21876588`. Adaptações e traduções devem ser condições distintas e não podem usar o
hash canônico.

## 4. Modelos e configurações

| Provedor | Snapshot exato | Endpoint/API | Data planejada | Papel do prompt |
|---|---|---|---|---|
| `[provedor]` | `[id imutável]` | `[endpoint]` | `[data]` | `[system/user]` |

Para cada modelo, fixe:

- temperatura: `[valor/suporte]`
- `top_p`: `[valor/suporte]`
- seed: `[valor/suporte; não assumir determinismo]`
- limite de saída: `[valor]`
- nível de raciocínio: `[valor/suporte]`
- ferramentas e acesso externo: `[desabilitado ou configuração idêntica]`
- retries e backoff: `[regra]`
- região/conta ou configuração relevante: `[detalhes]`

## 5. Dataset e amostragem

- Universo de tarefas pretendido: `[definição]`
- Critérios de inclusão: `[lista]`
- Critérios de exclusão: `[lista]`
- Estratos e cotas: `[domínio, dificuldade, idioma, modalidade]`
- Processo de autoria/seleção dos casos: `[inclua independência do prompt]`
- Número de casos: `[n]`
- Número de repetições por célula: `[r]`
- Justificativa/potência: `[simulação, efeito mínimo relevante e premissas]`
- Arquivo confirmatório: `[local privado/identificador]`
- SHA-256 do dataset congelado: `[hash]`
- Quem teve acesso antes da coleta: `[nomes/funções]`
- Evidência de que o conjunto permaneceu oculto: `[procedimento]`

`data/development.jsonl` é sintético e diagnóstico. Ele não pode ser renomeado ou tratado como o
conjunto confirmatório deste pré-registro.

## 6. Randomização e cegamento

- Unidade de randomização: `[caso/modelo/bloco]`
- Algoritmo e seed da programação: `[detalhes]`
- Balanceamento/intercalação temporal: `[detalhes]`
- Identificadores opacos das respostas: `[procedimento]`
- Informações ocultadas de humanos e juízes LLM: `[condição/modelo/provedor]`
- Comparação `A×B` e `B×A`: `[procedimento e regra para discordância]`
- Pessoas não cegadas e motivo: `[lista]`

## 7. Desfechos e critérios de sucesso

### Desfecho primário

- Nome: `[nome]`
- Definição operacional: `[regra completa]`
- Escala: `[binária/ordinal/contínua]`
- Avaliador: `[teste/humano/LLM calibrado]`
- Regra de erro crítico: `[veto explícito]`
- Efeito mínimo relevante: `[valor e justificativa]`

### Desfechos secundários

| Métrica | Definição | Unidade | Avaliador | Direção esperada |
|---|---|---|---|---|
| `[métrica]` | `[fórmula]` | `[unidade]` | `[fonte]` | `[maior/menor]` |

O scorer lexical é somente um proxy secundário. Não o registre como medida primária de factualidade,
rigor científico, alucinação ou qualidade geral.

## 8. Avaliação humana e por LLM

- Número e qualificação dos avaliadores humanos: `[detalhes]`
- Treinamento e conjunto de calibração: `[procedimento]`
- Codebook/rubrica e SHA-256: `[caminho/hash]`
- Dupla anotação: `[percentual ou todos os casos]`
- Concordância planejada: `[kappa ponderado/alfa de Krippendorff/etc.]`
- Regra de adjudicação: `[procedimento]`
- Juiz(es) LLM e snapshots: `[ids]`
- Parâmetros e prompt dos juízes: `[arquivos/hashes]`
- Testes de posição, comprimento e família: `[procedimento]`
- Relação do juiz com os modelos avaliados: `[mesma/diferente família]`

## 9. Dados ausentes, erros e exclusões

Defina previamente o tratamento de:

- timeout;
- recusa;
- erro do provedor;
- saída truncada ou inválida;
- falha de ferramenta;
- falha do juiz;
- duplicata;
- par incompleto;
- alteração ou retirada de um modelo durante a coleta.

Regra de retry: `[máximo, atrasos e condições]`.

Análise principal: `[intenção de avaliar/per-protocolo]`. Todas as falhas e exclusões serão
reportadas por condição: `[sim/não; explique]`.

## 10. Plano estatístico

- Unidade primária de análise: `caso`
- Agregação das repetições: `[média/mediana/proporção/modelo hierárquico]`
- Modelo/teste primário: `[especificação completa]`
- Efeitos fixos: `[condição, modelo, interação, estratos]`
- Efeitos aleatórios: `[caso, avaliador etc.]`
- Intervalo e nível de confiança/credibilidade: `[método e nível]`
- Efeito padronizado: `[métrica]`
- Tratamento de escores limitados/ordinais: `[método]`
- Bootstrap: `[unidade de cluster, método, replicações e seed]`
- Multiplicidade: `[hierarquia/Holm/FDR/exploratório]`
- Análises de sensibilidade: `[lista]`
- Software e versões: `[pacotes/lock hash]`

Repetições do mesmo caso não serão tratadas como observações independentes.

## 11. Regra de parada e desvios

- Início e fim planejados da coleta: `[datas/critério]`
- Regra de parada: `[n fixo ou regra sequencial pré-especificada]`
- Monitoramento permitido durante coleta: `[somente falhas operacionais, sem desfechos]`
- Responsável por autorizar correções operacionais: `[função]`
- Como desvios serão registrados: `[arquivo/registro]`

## 12. Compartilhamento e publicação

- Dados brutos a publicar: `[escopo]`
- Respostas potencialmente sensíveis: `[tratamento]`
- Dados derivados e scripts: `[escopo]`
- Licenças por tipo de artefato: `[código/dados/documentação/prompt]`
- Repositório arquivístico e DOI planejado: `[Zenodo/outro]`
- Embargo ou restrição: `[detalhes]`
- Comando de reprodução: `[comando]`

## 13. Registro de desvios pós-coleta

Esta seção deve permanecer vazia no momento do registro inicial.

| Data UTC | Desvio | Motivo | Impacto | Análise afetada |
|---|---|---|---|---|
|  |  |  |  |  |

