# Classificador Documental e Temporalidade

Skill para apoiar a escolha de codigo de classificacao documental, temporalidade e destinacao final a partir de modelos/documentos administrativos.

Ela foi criada para o Doc Flow, mas tambem pode ser usada em outros assistentes de IA ou diretamente via terminal. O objetivo e reduzir classificacoes improvisadas: primeiro procura um codigo existente no catalogo extraido do modelo tecnico; se nao houver enquadramento seguro, gera uma proposta de novo codigo com justificativa, alternativas e pendencias de validacao.

## O Que Ela Faz

- Analisa nome, especie, finalidade, origem, fluxo e texto/campos de um modelo documental.
- Busca codigos existentes em `references/classificacao_documental_importacao.csv`.
- Recomenda o melhor codigo existente quando houver aderencia.
- Propõe novo codigo somente como minuta tecnica, dentro da familia arquivistica mais proxima.
- Retorna evidencias, riscos e perguntas de validacao.
- Ajuda a manter os modelos do sistema com codificacao consistente.

## Instalacao No Codex

Copie a pasta inteira para o diretorio de skills do Codex:

```bash
cp -R "classificador-documental-temporalidade" "$HOME/.codex/skills/classificador-documental-temporalidade"
```

Depois reinicie a sessao do Codex ou abra uma nova conversa. A skill ficara disponivel pelo nome:

```text
classificador-documental-temporalidade
```

## Uso Com Outros Modelos De IA

Esta skill e portavel:

1. Envie o conteudo de `SKILL.md` como instrucao do agente.
2. Disponibilize `references/classificacao_documental_importacao.csv` como arquivo de consulta.
3. Quando possivel, use `scripts/classificar_documento.py` para gerar uma primeira triagem objetiva.
4. Peça ao modelo para revisar a recomendacao, citando evidencias do catalogo.

## Uso Pelo Terminal

Exemplo simples:

```bash
python scripts/classificar_documento.py \
  --title "Portaria de diaria" \
  --species "Portaria" \
  --origin "Interno produzido" \
  --summary "Designa servidor para viagem oficial, pagamento de diaria e posterior prestacao de contas"
```

Exemplo com JSON:

```bash
python scripts/classificar_documento.py --input examples/modelo-entrada.json --format markdown
```

Saida em JSON:

```bash
python scripts/classificar_documento.py --input examples/modelo-entrada.json --format json
```

## Quando Confiar Na Recomendacao

Use diretamente um codigo existente quando:

- o nome/tipo documental coincide com o catalogo;
- a finalidade administrativa e a mesma;
- a funcao e atividade batem com o fluxo real;
- a temporalidade possui gatilho coerente.

Peça revisao arquivistica quando:

- o modelo mistura duas funcoes administrativas;
- o documento e externo e a classificacao do processo nao esta clara;
- a classificacao sugerida depende de norma local;
- o script retornar confianca baixa ou proposta de novo codigo.

## Estrutura

- `SKILL.md`: instrucao principal para agentes.
- `scripts/classificar_documento.py`: classificador auxiliar, sem dependencias externas.
- `references/classificacao_documental_importacao.csv`: catalogo-base extraido do PDF local.
- `references/guia-tecnico.md`: criterios tecnicos e metodologia.
- `references/fontes.md`: fontes analisadas.
- `examples/modelo-entrada.json`: exemplo de entrada estruturada.

## Aviso Importante

A skill apoia o estudo tecnico, mas nao substitui a aprovacao arquivistica competente. Propostas de novos codigos devem ser revisadas pelo responsavel documental do orgao antes de serem usadas em producao.
