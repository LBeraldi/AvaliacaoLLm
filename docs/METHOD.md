# Método de avaliação

## 1. Finalidade e escopo

Este documento define o método recomendado para estimar o efeito da adição do **Prompt Universal
de Rigor e Eficiência** às instruções fornecidas a modelos de linguagem. O efeito estudado é o da
intervenção completa, não uma propriedade intrínseca ou permanente de um modelo.

O artefato canônico da intervenção é a versão `v1.0.0`, identificada pelo DOI de versão
[`10.5281/zenodo.21876589`](https://doi.org/10.5281/zenodo.21876589). A família de versões possui o
DOI conceitual [`10.5281/zenodo.21876588`](https://doi.org/10.5281/zenodo.21876588). A proveniência
completa está em `provenance/prompt-universal-v1.0.0.json`.

O software deste repositório executa e registra avaliações. Sua existência, os resultados
sintéticos de demonstração e o dataset de desenvolvimento não constituem evidência de eficácia.

## 2. Questão de pesquisa e estimando

Questão principal sugerida:

> Para os modelos, tarefas, idiomas e configurações pré-especificados, qual é a diferença causada
> pela inclusão do prompt canônico na probabilidade de uma resposta concluir a tarefa sem erro
> crítico?

O estimando primário deve ser definido antes da coleta confirmatória. Uma opção apropriada é a
diferença média, entre condições, da taxa de sucesso sem erro crítico, primeiro agregada entre as
repetições de cada célula `caso × modelo × condição` e depois estimada entre casos.

Não se deve inferir desempenho em “qualquer IA” a partir de um conjunto de modelos selecionados por
conveniência. Resultados por modelo e a interação entre modelo e condição devem ser apresentados.

## 3. Condições experimentais

O estudo confirmatório mínimo contém:

1. **Controle ativo (`baseline`)**: instrução curta e estável, sem as diretrizes específicas da
   intervenção.
2. **Intervenção (`verificacao`)**: prompt próprio (`prompts/verificacao-v1.md`), sem condensação
   ou paráfrase, versionado e hasheado como qualquer outra condição.

Podem ser pré-registradas condições adicionais:

- ausência de instrução adicional, para estimar o efeito prático em relação ao comportamento padrão;
- controle de comprimento semelhante, para investigar o efeito do volume de contexto;
- adaptações, traduções ou ablações, sempre identificadas como intervenções distintas e exploratórias.

Somente uma variável experimental deve mudar entre controle e intervenção. Modelo, mensagens da
tarefa, parâmetros, ferramentas, limite de saída e política de retries devem permanecer iguais.

## 4. Material experimental

### 4.1 Dataset de desenvolvimento

`data/development.jsonl` contém casos sintéticos criados para diagnosticar o pipeline. Ele pode ser
usado para testes de software, depuração de rubricas e piloto de viabilidade. Não é uma amostra
probabilística, não é um conjunto confirmatório e não deve sustentar inferências sobre eficácia.

### 4.2 Dataset confirmatório

O conjunto confirmatório deve:

- ser criado ou revisado por especialistas independentes do texto do prompt;
- conter regras de inclusão e cobertura de tarefas definidas previamente;
- permanecer oculto durante desenvolvimento e ajuste de prompts, scorers e análise;
- ser congelado por versão e SHA-256 antes da primeira execução confirmatória;
- incluir referências, soluções executáveis ou critérios verificáveis sempre que possível;
- documentar idioma, domínio, dificuldade, origem, licença e risco de contaminação de cada caso.

Após a publicação, o conjunto pode ser liberado para reprodução, salvo restrições éticas, legais ou
de licença previamente declaradas.

### 4.3 Cobertura dos construtos

Para avaliar as alegações do prompt, o conjunto deve cobrir, com múltiplos casos por estrato:

- correção factual e lógica;
- cumprimento de instruções e formato;
- tratamento de ambiguidade e informação ausente;
- calibração de incerteza e abstenção apropriada;
- causalidade, extrapolação e interpretação estatística;
- validade e cobertura de citações;
- cálculo e código verificáveis;
- concisão, custo e latência;
- tarefas de turno único e, quando relevante, fluxos de múltiplos turnos.

## 5. Unidade experimental e repetições

A unidade primária de generalização é o **caso**, não cada resposta repetida. Repetições estocásticas
são observações aninhadas no mesmo caso e modelo; não são amostras independentes adicionais.

O número de casos e de repetições deve ser definido por análise de potência baseada no piloto. O
tamanho amostral não deve ser ampliado depois de observar o resultado confirmatório, salvo regra
sequencial pré-registrada.

## 6. Execução, randomização e cegamento

Para reduzir deriva temporal e viés de ordem:

- gere uma programação aleatória antes da execução;
- intercale controle e intervenção dentro de cada modelo e bloco temporal;
- preserve a mesma distribuição de ordem entre condições;
- registre a seed da programação, sem assumir que ela torna a API determinística;
- use identificadores opacos nas respostas entregues aos avaliadores;
- oculte condição, modelo, provedor e nome do prompt dos avaliadores humanos e LLM.

Em comparações pareadas, avalie tanto `A × B` quanto `B × A`. Mudança de vencedor após a inversão
deve ser registrada como instabilidade de posição. O comando `blind-pairs` cria identificadores por
HMAC e dois lotes espelhados; os lotes devem ser entregues a revisores distintos, enquanto a chave
fica isolada. O software não substitui treinamento, atribuição independente nem adjudicação.

Modelos devem ser identificados pelo snapshot mais específico disponível. Alias mutáveis, data de
execução, endpoint, parâmetros, disponibilidade de ferramentas e instruções adicionais do provedor
devem ser documentados.

## 7. Avaliadores e métricas

### 7.1 Avaliadores determinísticos

Use validação objetiva onde ela realmente representa o construto: JSON Schema, correspondência de
formato, execução de testes, resultado numérico, resolução de DOI e consulta a fontes de referência.

O scorer lexical atual verifica expressões, limites de palavras e marcadores superficiais. Ele é um
**proxy diagnóstico secundário**, sujeito a falsos positivos e negativos. Não deve ser usado como
desfecho primário de correção, factualidade, rigor científico ou ausência de alucinação.

### 7.2 Avaliação humana

Respostas críticas e uma amostra de calibração devem receber avaliação independente por pelo menos
dois avaliadores qualificados. O protocolo deve incluir treinamento, codebook, adjudicação e uma
métrica de concordância adequada à escala, como kappa ponderado para dois avaliadores ou alfa de
Krippendorff.

### 7.3 Juiz LLM

O juiz LLM é auxiliar. Sua rubrica não deve reproduzir palavras do prompt como critérios de sucesso.
O juiz deve ser calibrado contra avaliações humanas, testado quanto a viés de posição e verbosidade
e, quando possível, pertencer a uma família diferente daquela que produziu a resposta. Modelo,
versão, prompt, parâmetros e custo do juiz fazem parte da proveniência.

### 7.4 Desfechos

Desfecho primário sugerido:

- sucesso da tarefa sem erro crítico, avaliado por teste objetivo ou rubrica cega validada.

Desfechos secundários possíveis:

- notas por dimensão, sem ocultar falhas críticas em uma média;
- precisão e cobertura de afirmações/citações;
- taxa de abstenção correta e risco seletivo;
- cumprimento de formato e testes executáveis;
- tokens de entrada, saída e total;
- custo monetário segundo tabela e data registradas;
- latência mediana e percentis, além de falhas e retries;
- preferência pareada e instabilidade após inversão da ordem.

Eficiência deve considerar o custo total da intervenção, inclusive seus tokens de entrada. Resultados
de qualidade e recursos devem ser apresentados separadamente e, opcionalmente, como fronteira de
Pareto ou qualidade por custo. Um índice composto só deve ser usado após validação e pré-registro.

## 8. Erros críticos, falhas e dados ausentes

Uma falha marcada como crítica não pode ser compensada por boa média em outras dimensões. O estudo
deve publicar taxa de erro crítico e respectiva incerteza.

Timeouts, recusas, erros do provedor, saídas inválidas e falhas do juiz devem permanecer registrados.
As regras para retry, exclusão e imputação precisam ser pré-registradas. Resumos das condições devem
usar o mesmo conjunto de pares comparáveis ou mostrar claramente análises por intenção de avaliar e
por protocolo.

## 9. Análise estatística

Para um piloto pequeno:

1. agregue repetições dentro de `caso × modelo × condição`;
2. calcule diferenças pareadas por caso;
3. use bootstrap agrupado por caso ou teste de randomização compatível com o delineamento;
4. apresente estimativas, intervalos de confiança e distribuição dos efeitos, não apenas decisão
   binária.

Para o estudo principal, use um modelo misto ou hierárquico adequado à escala do desfecho, com
condição, modelo e sua interação como efeitos pré-especificados e caso como efeito aleatório. A
estrutura deve representar repetições aninhadas e, se aplicável, avaliadores cruzados.

Análises por categoria, modelo, idioma e ablação são secundárias, salvo pré-registro contrário.
Controle de multiplicidade deve ser especificado. O intervalo bootstrap simples atualmente gerado
pelo MVP é diagnóstico e não substitui esse plano confirmatório.

## 10. Relato e limites

O relatório deve distinguir resultado, interpretação e generalização. Deve informar:

- todos os modelos e condições executados, inclusive resultados nulos;
- número de casos, repetições, falhas e exclusões por condição;
- mudanças em relação ao pré-registro;
- limitações das APIs em relação às interfaces de chat;
- deriva possível dos modelos e impossibilidade de equivalência perfeita entre provedores;
- autoria, financiamento, conflitos de interesse e participação de LLMs na pesquisa;
- disponibilidade e licenças de protocolo, dados, respostas, código e análise.
