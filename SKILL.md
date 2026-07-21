---
name: classificador-documental-temporalidade
description: Analisa modelos documentais, documentos e minutas para recomendar codigo de classificacao documental e temporalidade com base em catalogo tecnico, ou propor novo codigo justificado quando nao houver enquadramento seguro.
---

# Classificador Documental e Temporalidade

Use esta skill quando precisar classificar um modelo/documento, revisar se um codigo arquivistico existente e adequado, ou propor uma nova classificacao fundamentada para documentos de camaras municipais e orgaos publicos.

## Entradas minimas

Cole ou informe, sempre que possivel:

- nome do modelo ou documento;
- especie documental;
- finalidade administrativa;
- quem produz, recebe e usa o documento;
- origem: interno produzido, interno capturado, externo capturado ou externo formato livre;
- fluxo/processo relacionado;
- campos do formulario ou texto do modelo;
- prazo legal, gatilho de contagem ou norma relacionada, se houver.

Se as informacoes forem vagas, faca ate 5 perguntas objetivas antes de recomendar um codigo novo.

## Processo Obrigatorio

1. Consulte `references/classificacao_documental_importacao.csv` como catalogo principal.
2. Priorize codigo existente quando houver aderencia por funcao, atividade e tipo documental.
3. Compare o documento contra:
   - funcao e subfuncao;
   - atividade;
   - tipo documental;
   - descricao;
   - origem e especie;
   - gatilho e temporalidade.
4. Se nenhum codigo existente for seguro, proponha uma minuta de novo codigo dentro da familia mais proxima.
5. Nunca declare uma proposta nova como oficial. Use linguagem de minuta tecnica sujeita a validacao arquivistica.
6. Explique a evidência: termos coincidentes, codigos vizinhos, divergencias e motivo da escolha.
7. Aponte risco quando a temporalidade nao puder ser inferida com seguranca.

## Saida Recomendada

Retorne em portugues do Brasil:

- `recomendacao`: `usar_codigo_existente`, `propor_novo_codigo` ou `revisao_manual`;
- `confianca`: alta, media ou baixa;
- `codigo_recomendado` ou `codigo_proposto`;
- titulo/descricao sugerida;
- funcao, subfuncao e atividade;
- especie/origem esperadas;
- temporalidade e destinacao final, quando houver base suficiente;
- justificativa tecnica;
- alternativas consideradas;
- pendencias para validacao;
- linha CSV sugerida quando houver novo codigo.

## Uso Do Script

Para triagem local, use:

```bash
python scripts/classificar_documento.py --title "Portaria de diaria" --species "Portaria" --summary "Designa servidor para viagem oficial, pagamento de diaria e posterior prestacao de contas"
```

Para uma entrada estruturada:

```bash
python scripts/classificar_documento.py --input examples/modelo-entrada.json --format markdown
```

O script usa apenas biblioteca padrao do Python e pode ser chamado por qualquer IA, automacao ou pipeline.

## Referencias

Leia `references/guia-tecnico.md` para criterios de decisao e `references/fontes.md` para as fontes locais e oficiais usadas na construcao da skill.
