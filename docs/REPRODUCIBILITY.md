# Guia de reprodutibilidade

## 1. Níveis de reprodução

Este projeto distingue três níveis:

1. **Demonstração**: valida software com `examples/demo-results.jsonl`, que é sintético.
2. **Piloto**: executa casos de desenvolvimento para estimar viabilidade, falhas e variância.
3. **Confirmação**: usa protocolo pré-registrado, conjunto oculto congelado, intervenção canônica,
   randomização, cegamento e análise apropriada à estrutura dos dados.

Reproduzir a demonstração não reproduz evidência de eficácia. Uma conclusão científica exige os
artefatos e controles do terceiro nível.

## 2. Ambiente computacional

Registre Python, sistema operacional, arquitetura e versões das ferramentas. Instale exatamente as
dependências congeladas:

```powershell
python -m pip install --user uv
python -m uv sync --frozen --all-extras
```

Para a liberação arquivística, registre também:

```powershell
python --version
python -m uv --version
git rev-parse HEAD
(Get-FileHash -Algorithm SHA256 uv.lock).Hash.ToLowerInvariant()
```

O `uv.lock` é necessário, mas não substitui a identificação de sistema operacional, modelo externo,
endpoint e data de execução.

## 3. Verificação da intervenção

O estudo confirmatório da versão publicada só pode usar os bytes canônicos de `PROMPT.md`:

- DOI de versão: `10.5281/zenodo.21876589`
- DOI conceitual: `10.5281/zenodo.21876588`
- tag Git: `v1.0.0`
- commit: `364b4b40693195eeb102c26ce8ffc9c22542d710`
- SHA-256 de `PROMPT.md`: `9378b68ba2cf4b83cc4e92c41dffe7d3795171bc35c77a1b6b0f39cf008e97a8`
- MD5 do arquivo ZIP no Zenodo: `451b67248ecbf6412de551ffa47623e8`

Verifique o arquivo que será enviado ao modelo:

```powershell
$hash = (Get-FileHash -Algorithm SHA256 prompts/universal-v1.0.0.md).Hash.ToLowerInvariant()
if ($hash -ne '9378b68ba2cf4b83cc4e92c41dffe7d3795171bc35c77a1b6b0f39cf008e97a8') {
    throw 'O prompt local não é byte a byte o artefato canônico v1.0.0.'
}
```

Se o hash for diferente, o arquivo é uma adaptação. Ele pode ser estudado, mas deve receber nome,
versão, hash e condição próprios; o resultado não pode ser atribuído diretamente ao DOI canônico.

## 4. Verificação local do MVP

Sem usar APIs externas:

```powershell
python -m uv run avalia-llm doctor

python -m uv run avalia-llm run --config experiments/demo.yaml --dry-run
python -m uv run avalia-llm run --config experiments/demo.yaml
```

Esses comandos testam ambiente, validação e análise. Os resultados da demonstração foram fabricados
para exercitar o pipeline e não devem aparecer como observações empíricas em artigo, resumo ou
material promocional.

## 5. Congelamento de um estudo

Antes de qualquer chamada confirmatória:

1. preencha e registre `docs/PREREGISTRATION_TEMPLATE.md`;
2. congele o dataset oculto, a rubrica e a configuração por SHA-256;
3. verifique o hash canônico do prompt;
4. faça commit de todo o código e registre o SHA completo;
5. registre o hash do `uv.lock`;
6. fixe modelos/snapshots, parâmetros, ferramentas, retries e orçamento;
7. gere a programação randomizada e intercalada das chamadas;
8. defina IDs opacos para avaliação cega;
9. impeça que resultados confirmatórios sejam usados para ajustar o sistema.

O executor cria toda a matriz em uma chamada do Inspect, embaralha a ordem global das tarefas e
registra a ordem e a seed estatística. Isso não equivale a uma intercalação estrita por caso e bloco
temporal; quando essa propriedade fizer parte do pré-registro, gere e audite uma programação
específica. O comando `blind-pairs` implementa lotes espelhados `A×B/B×A` para revisores separados.

## 6. Execução externa

Chaves devem permanecer apenas em variáveis de ambiente ou armazenamento seguro. Nunca as grave em
configurações, logs, datasets ou commits.

Crie uma configuração a partir do exemplo e valide antes de gastar:

```powershell
Copy-Item experiments/pilot.example.yaml experiments/pilot.yaml
# Edite snapshots, orçamento e dataset.
python -m uv run avalia-llm run --config experiments/pilot.yaml --dry-run
python -m uv run avalia-llm run --config experiments/pilot.yaml
```

O runner congela hashes antes das chamadas, limita retries, tempo, concorrência, tokens e custo,
preserva falhas e grava um manifesto. Para confirmação, substitua o dataset, use o desfecho
pré-registrado e confira os limites específicos de cada provedor.

## 7. Logs, exportação e análise

Mantenha logs brutos imutáveis. Para cada arquivo, gere SHA-256 e associe-o a um manifesto contendo
os campos de `docs/DATA_DICTIONARY.md`.

O scorer lexical `rigor_rules` é uma verificação diagnóstica secundária. Exportá-lo e obter um
intervalo positivo não demonstra factualidade ou melhoria geral. Análises confirmatórias devem usar
o desfecho pré-registrado e respeitar o agrupamento por caso.

Requisitos mínimos da análise reproduzível:

- uma entrada bruta nunca é editada manualmente;
- todo dado derivado pode ser apagado e reconstruído;
- filtros e exclusões ficam registrados;
- repetições são agregadas/modeladas dentro do caso;
- versões e seeds estatísticas são explícitas;
- tabelas e figuras são produzidas por script, não copiadas manualmente;
- os resultados por modelo acompanham qualquer estimativa agregada.

## 8. Auditoria de equivalência

Antes de parear duas respostas, verifique igualdade de:

- caso e versão do dataset;
- modelo/snapshot e endpoint;
- parâmetros de geração;
- ferramentas disponíveis;
- limite de saída;
- bloco temporal previsto;
- versão do software e política de retries.

A única diferença planejada deve ser a condição. Pares incompatíveis não devem ser combinados; a
quantidade e o motivo da exclusão devem ser reportados.

## 9. Arquivamento

Uma release associada a artigo deve conter ou referenciar de modo persistente:

- pré-registro original e registro de desvios;
- código e lockfile;
- prompts, configurações, rubricas e manifests;
- dados de casos liberáveis e datasheet;
- logs brutos sanitizados, respostas e dados normalizados;
- scripts, tabelas e figuras;
- dicionário de dados;
- licenças, atribuições, citação e declaração de disponibilidade.

Crie uma release versionada e um DOI próprio para o projeto de avaliação. O DOI do Prompt Universal
identifica a intervenção e não substitui o DOI do experimento, dataset ou software avaliador.

## 10. Limitações inevitáveis

APIs e aliases de modelos podem mudar mesmo quando o código local permanece idêntico. Uma reprodução
posterior deve distinguir:

- **reprodução computacional**: mesmos dados brutos geram as mesmas análises;
- **replicação experimental**: novas chamadas sob protocolo equivalente produzem efeito compatível.

Datas, snapshots, respostas brutas e proveniência são essenciais para interpretar divergências.
