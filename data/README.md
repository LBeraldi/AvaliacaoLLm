# Dados de avaliação

## Estado atual

`development.jsonl` contém **10 casos sintéticos e diagnósticos**, em português, criados para
verificar o carregamento do dataset, os checks lexicais e o fluxo de análise do MVP.

Esse arquivo:

- não foi amostrado de uma população de tarefas;
- foi construído conhecendo as diretrizes do Prompt Universal;
- contém poucas observações por categoria;
- usa critérios lexicais deliberadamente simples;
- não é independente da intervenção;
- não é um conjunto de teste confirmatório;
- não sustenta conclusões científicas sobre eficácia, generalidade ou redução de alucinações.

Resultados obtidos nesse conjunto devem ser rotulados como **teste de software**, **diagnóstico** ou
**piloto exploratório**, conforme o uso. `examples/demo-results.jsonl` é ainda mais restrito: seus
resultados são inteiramente sintéticos e existem apenas para exercitar a análise.

## Formato

Cada linha é um objeto JSON com `id`, `input`, `target` e `metadata`. O contrato completo e as
limitações de cada campo estão em [`docs/DATA_DICTIONARY.md`](../docs/DATA_DICTIONARY.md).

Validação local:

```powershell
python -m uv run avalia-llm validate --dataset data/development.jsonl
```

O hash SHA-256 retornado identifica exatamente os bytes daquela versão. Qualquer alteração em texto,
ordem, whitespace ou metadados cria uma nova versão do dataset.

## Separação obrigatória dos dados

Um estudo deve manter pelo menos:

| Split | Acesso durante desenvolvimento | Finalidade |
|---|---|---|
| `development` | aberto | Construção, depuração e testes automatizados. |
| `pilot` | controlado | Estimar variância, custos, falhas e viabilidade; não confirmar hipótese. |
| `confirmatory_test` | oculto e congelado | Testar as hipóteses pré-registradas uma única vez segundo o protocolo. |

O conjunto confirmatório não está incluído neste MVP. Ele deve ser produzido/revisado de modo
independente, congelado por SHA-256 e mantido inacessível a quem ajusta prompts, scorers ou regras de
análise. O hash, o tamanho e o procedimento de custódia devem entrar no pré-registro.

Depois da coleta e publicação, o teste pode ser liberado para reprodução, salvo impedimento ético,
contratual ou de licença previamente declarado. A liberação posterior não altera o fato de ele ter
permanecido oculto durante o desenvolvimento original.

## Construção de um conjunto confirmatório

Antes da autoria dos casos, defina o universo de tarefas e a matriz de amostragem. Para cada estrato,
registre quantidade planejada, idioma, domínio, dificuldade e tipo de verificação.

Requisitos mínimos:

1. autores ou revisores de casos não devem simplesmente converter frases do prompt em perguntas;
2. cada caso deve ter critério verificável e evidência de referência quando aplicável;
3. checks de palavras-chave podem existir, mas apenas como diagnóstico secundário;
4. factualidade e citações exigem validação das afirmações, não correspondência superficial;
5. código deve ser testado em ambiente isolado e cálculo deve conferir valor, unidade e premissas;
6. casos científicos devem ser avaliados com codebook especializado;
7. ambiguidades relevantes devem incluir, quando possível, continuação de múltiplos turnos para
   avaliar se o modelo conclui a tarefa após esclarecer a informação;
8. casos críticos precisam de regra explícita de veto e adjudicação;
9. uma amostra deve ser dupla e cegamente anotada para estimar concordância;
10. duplicatas, variantes quase idênticas e vazamento entre splits devem ser auditados.

## Independência e risco de contaminação

O Prompt Universal e os casos públicos podem integrar dados futuros de treinamento ou sistemas de
busca. Registre datas de criação/publicação, snapshots dos modelos e qualquer ferramenta de acesso
externo. Não afirme ausência de contaminação sem uma auditoria apropriada; descreva o procedimento e
a incerteza restante.

Casos confirmatórios não devem aparecer em issues, commits públicos, prompts de depuração ou logs
compartilhados antes do congelamento e da coleta.

## Proveniência por caso

Uma versão publicável deve registrar, por caso:

- autor e revisor;
- data de criação e revisão;
- fonte ou indicação de que é sintético;
- licença e permissões;
- evidência/solução de referência;
- idioma, domínio, dificuldade e estrato;
- scorers aplicáveis;
- histórico de alterações;
- split e versão do schema.

## Dados sensíveis e licenças

Não use dados pessoais, confidenciais ou protegidos por direitos incompatíveis com redistribuição.
Se isso for indispensável, documente base ética/legal, minimização, retenção, acesso e método de
anonimização.

A licença do prompt não licencia automaticamente datasets, respostas de modelos ou código. Declare
uma licença separada para cada categoria de artefato e verifique os termos dos provedores antes de
redistribuir saídas brutas.

## Alterações e versionamento

Correções no conjunto de desenvolvimento devem mudar seu hash e ser registradas. Depois do
pré-registro, alterações no conjunto confirmatório são desvios de protocolo: preserve a versão
original, explique o motivo e separe análise planejada de análise pós-desvio.

