#!/usr/bin/env python3
"""Classificador auxiliar para classificacao documental e temporalidade.

O script usa somente a biblioteca padrao do Python para ser portavel entre
Codex, outros agentes de IA, CI e terminal local.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import re
import sys
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CATALOG = ROOT / "references" / "classificacao_documental_importacao.csv"

STOPWORDS = {
    "a",
    "ao",
    "aos",
    "as",
    "ate",
    "com",
    "como",
    "da",
    "das",
    "de",
    "do",
    "dos",
    "e",
    "em",
    "na",
    "nas",
    "no",
    "nos",
    "o",
    "os",
    "ou",
    "para",
    "por",
    "que",
    "se",
    "sem",
    "sua",
    "seu",
    "um",
    "uma",
    "documento",
    "documentos",
    "modelo",
    "processo",
}

IMPORTANT_TERMS = {
    "diaria",
    "diarias",
    "prestacao",
    "contas",
    "pagamento",
    "portaria",
    "despacho",
    "memorando",
    "nota",
    "fiscal",
    "contrato",
    "licitacao",
    "patrimonio",
    "material",
    "publicacao",
    "portal",
    "transparencia",
    "auditoria",
    "controle",
    "interno",
    "servidor",
    "vereador",
    "presidente",
    "tesouraria",
    "contabilidade",
    "financeira",
    "orcamentaria",
}


def normalize(text: Any) -> str:
    raw = "" if text is None else str(text)
    raw = unicodedata.normalize("NFKD", raw)
    raw = "".join(ch for ch in raw if not unicodedata.combining(ch))
    raw = raw.lower()
    raw = re.sub(r"[^a-z0-9]+", " ", raw)
    return re.sub(r"\s+", " ", raw).strip()


def token_variants(tok: str) -> list[str]:
    variants = [tok]
    if tok.endswith("oes") and len(tok) > 5:
        variants.append(tok[:-3] + "ao")
    if tok.endswith("ais") and len(tok) > 5:
        variants.append(tok[:-3] + "al")
    if tok.endswith("s") and len(tok) > 4:
        variants.append(tok[:-1])
    return variants


def tokens(text: str) -> list[str]:
    result: list[str] = []
    for tok in normalize(text).split():
        if len(tok) <= 2 or tok in STOPWORDS:
            continue
        result.extend(token_variants(tok))
    return result


def bigrams(items: list[str]) -> list[str]:
    return [f"{a}_{b}" for a, b in zip(items, items[1:])]


def weighted_text(row: dict[str, str]) -> str:
    parts: list[str] = []
    weights = {
        "tipo_documental": 5,
        "descricao": 4,
        "nome_atividade": 4,
        "nome_subfuncao": 3,
        "nome_funcao": 2,
        "area": 1,
        "observacoes": 1,
        "nota_temporalidade": 1,
        "legislacao_norma": 1,
    }
    for key, weight in weights.items():
        value = row.get(key, "")
        if value:
            parts.extend([value] * weight)
    return " ".join(parts)


def load_catalog(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle, delimiter=";")
        rows = [dict(row) for row in reader]
    if not rows:
        raise SystemExit(f"Catalogo vazio: {path}")
    required = {"codificacao", "descricao", "nome_funcao", "nome_atividade", "tipo_documental"}
    missing = required - set(rows[0].keys())
    if missing:
        raise SystemExit(f"Catalogo sem colunas obrigatorias: {', '.join(sorted(missing))}")
    return rows


def build_query(data: dict[str, Any]) -> str:
    fields = [
        data.get("title"),
        data.get("species"),
        data.get("origin"),
        data.get("summary"),
        data.get("process_type"),
        data.get("producer"),
        data.get("recipient"),
    ]
    if isinstance(data.get("fields"), list):
        fields.extend(data["fields"])
    if isinstance(data.get("body"), dict):
        fields.extend(str(value) for value in data["body"].values())
    elif data.get("body"):
        fields.append(data.get("body"))
    return " ".join(str(item) for item in fields if item)


def row_features(row: dict[str, str]) -> list[str]:
    toks = tokens(weighted_text(row))
    return toks + bigrams(toks)


def query_features(text: str) -> list[str]:
    toks = tokens(text)
    return toks + bigrams(toks)


def unweighted_terms(row: dict[str, str]) -> set[str]:
    text = " ".join(
        row.get(key, "")
        for key in [
            "codificacao",
            "descricao",
            "nome_funcao",
            "nome_subfuncao",
            "nome_atividade",
            "tipo_documental",
            "observacoes",
        ]
    )
    return set(tokens(text))


def score_row(
    query: str,
    q_features: list[str],
    q_counter: Counter[str],
    row: dict[str, str],
    df: Counter[str],
    total_rows: int,
) -> tuple[float, dict[str, Any]]:
    r_features = row_features(row)
    r_counter = Counter(r_features)
    shared = q_counter & r_counter
    shared_count = sum(shared.values())
    denominator = math.sqrt(sum(v * v for v in q_counter.values())) * math.sqrt(sum(v * v for v in r_counter.values()))
    cosine = shared_count / denominator if denominator else 0.0

    q_norm = normalize(query)
    desc_norm = normalize(row.get("descricao", ""))
    type_norm = normalize(row.get("tipo_documental", ""))
    activity_norm = normalize(row.get("nome_atividade", ""))

    phrase_bonus = 0.0
    context_terms = {term for term in q_features if term in IMPORTANT_TERMS}
    row_context_terms = {term for term in r_features if term in IMPORTANT_TERMS}
    unmatched_context = context_terms - row_context_terms

    if desc_norm and desc_norm in q_norm:
        phrase_bonus += 0.12 if len(desc_norm.split()) <= 1 and unmatched_context else 0.28
    if type_norm and type_norm in q_norm:
        phrase_bonus += 0.10 if unmatched_context else 0.22
    if activity_norm and any(part in q_norm for part in activity_norm.split() if len(part) > 5):
        phrase_bonus += 0.08

    important_hits = sorted(set(shared) & IMPORTANT_TERMS)
    important_bonus = min(0.16, len(important_hits) * 0.035)
    context_overlap = context_terms & row_context_terms
    context_coverage = len(context_overlap) / len(context_terms) if context_terms else 0.0
    context_bonus = min(0.34, context_coverage * 0.34)
    rare_limit = max(12, int(total_rows * 0.025))
    rare_hits = sorted(term for term in context_overlap if 0 < df.get(term, 0) <= rare_limit)
    rare_bonus = min(0.28, len(rare_hits) * 0.14)

    code_specificity = row.get("codificacao", "").count(".")
    specificity_bonus = min(0.06, code_specificity * 0.012)

    generic_penalty = 0.0
    if unmatched_context and len(desc_norm.split()) <= 1 and desc_norm == type_norm:
        generic_penalty = min(0.18, len(unmatched_context) * 0.035)

    score = min(
        1.0,
        max(
            0.0,
            cosine * 1.55
            + phrase_bonus
            + important_bonus
            + context_bonus
            + rare_bonus
            + specificity_bonus
            - generic_penalty,
        ),
    )
    evidence = {
        "termos_coincidentes": sorted(shared.keys(), key=lambda item: (-shared[item], item))[:18],
        "termos_relevantes": important_hits,
        "termos_raros": rare_hits,
        "bonus_frase": round(phrase_bonus, 3),
        "cobertura_contexto": round(context_coverage, 3),
        "similaridade": round(cosine, 3),
    }
    return score, evidence


def rank_rows(query: str, rows: list[dict[str, str]], limit: int) -> list[dict[str, Any]]:
    q_features = query_features(query)
    q_counter = Counter(q_features)
    df: Counter[str] = Counter()
    for row in rows:
        df.update(unweighted_terms(row))
    ranked = []
    for row in rows:
        score, evidence = score_row(query, q_features, q_counter, row, df, len(rows))
        ranked.append({"score": score, "row": row, "evidence": evidence})
    ranked.sort(key=lambda item: item["score"], reverse=True)
    return ranked[:limit]


def confidence_label(score: float) -> str:
    if score >= 0.72:
        return "alta"
    if score >= 0.50:
        return "media"
    return "baixa"


def recommendation_kind(score: float, top: dict[str, Any], second: dict[str, Any] | None) -> str:
    if score >= 0.72:
        return "usar_codigo_existente"
    if score >= 0.50:
        if second and score - second["score"] < 0.08:
            return "revisao_manual"
        return "usar_codigo_existente"
    if score >= 0.32:
        if second and score - second["score"] < 0.08:
            return "revisao_manual"
        return "propor_novo_codigo"
    return "revisao_manual"


def next_code_for_activity(rows: list[dict[str, str]], activity_code: str) -> str | None:
    if not activity_code:
        return None
    pattern = re.compile(rf"^{re.escape(activity_code)}\.(\d+)$")
    numbers = []
    for row in rows:
        match = pattern.match(row.get("codificacao", ""))
        if match:
            numbers.append(int(match.group(1)))
    if not numbers:
        return f"{activity_code}.01"
    return f"{activity_code}.{max(numbers) + 1:02d}"


def compact_row(row: dict[str, str]) -> dict[str, str]:
    keys = [
        "codificacao",
        "descricao",
        "area",
        "funcao",
        "nome_funcao",
        "subfuncao",
        "nome_subfuncao",
        "atividade",
        "nome_atividade",
        "tipo_documental",
        "gatilho",
        "arq_corrente",
        "arq_intermediario_central",
        "dest_final",
        "observacoes",
        "pagina_pdf_ttd",
    ]
    return {key: row.get(key, "") for key in keys}


def proposed_csv_row(data: dict[str, Any], top_row: dict[str, str], new_code: str | None) -> dict[str, str]:
    description = data.get("title") or data.get("species") or "Novo tipo documental"
    return {
        "codificacao": new_code or "",
        "descricao": str(description).strip(),
        "numero_via": "",
        "funcao": top_row.get("funcao", ""),
        "nome_funcao": top_row.get("nome_funcao", ""),
        "subfuncao": top_row.get("subfuncao", ""),
        "nome_subfuncao": top_row.get("nome_subfuncao", ""),
        "atividade": top_row.get("atividade", ""),
        "nome_atividade": top_row.get("nome_atividade", ""),
        "tipo_documental": data.get("species", "") or top_row.get("tipo_documental", ""),
        "fonte": "Minuta tecnica gerada por classificador documental; requer validacao arquivistica",
        "nota_temporalidade": "Revisar antes de oficializar",
        "destino": "",
        "gatilho": top_row.get("gatilho", ""),
        "arq_corrente": top_row.get("arq_corrente", ""),
        "arq_intermediario_central": top_row.get("arq_intermediario_central", ""),
        "dest_final": top_row.get("dest_final", ""),
        "area": top_row.get("area", ""),
        "prazo_guarda_corrente_pdf": top_row.get("prazo_guarda_corrente_pdf", ""),
        "prazo_guarda_central_pdf": top_row.get("prazo_guarda_central_pdf", ""),
        "destinacao_final_pdf": top_row.get("destinacao_final_pdf", ""),
        "observacoes": "Proposta por analogia com codigos vizinhos; validar duplicidade, norma local e temporalidade.",
        "legislacao_norma": "",
        "pagina_impressa_ttd": "",
        "pagina_pdf_ttd": "",
        "ordem_pdf": "",
    }


def build_result(data: dict[str, Any], rows: list[dict[str, str]], ranked: list[dict[str, Any]]) -> dict[str, Any]:
    top = ranked[0]
    second = ranked[1] if len(ranked) > 1 else None
    score = top["score"]
    kind = recommendation_kind(score, top, second)
    top_row = top["row"]
    new_code = None
    csv_proposal = None

    if kind == "propor_novo_codigo":
        new_code = next_code_for_activity(rows, top_row.get("atividade", ""))
        csv_proposal = proposed_csv_row(data, top_row, new_code)

    result: dict[str, Any] = {
        "recomendacao": kind,
        "confianca": confidence_label(score),
        "pontuacao": round(score * 100, 1),
        "consulta": {
            "title": data.get("title", ""),
            "species": data.get("species", ""),
            "origin": data.get("origin", ""),
            "summary": data.get("summary", ""),
            "process_type": data.get("process_type", ""),
        },
        "melhor_candidato": compact_row(top_row),
        "evidencias": top["evidence"],
        "alternativas": [
            {
                "pontuacao": round(item["score"] * 100, 1),
                "codigo": item["row"].get("codificacao", ""),
                "descricao": item["row"].get("descricao", ""),
                "atividade": item["row"].get("nome_atividade", ""),
                "dest_final": item["row"].get("dest_final", ""),
            }
            for item in ranked[1:6]
        ],
        "pendencias_validacao": validation_notes(kind, score, top_row),
    }
    if new_code:
        result["codigo_proposto"] = new_code
        result["linha_csv_sugerida"] = csv_proposal
    return result


def validation_notes(kind: str, score: float, row: dict[str, str]) -> list[str]:
    notes = []
    if kind != "usar_codigo_existente":
        notes.append("Validar proposta com responsavel pela gestao documental antes de cadastrar no sistema.")
    if score < 0.72:
        notes.append("Confirmar se a funcao e a atividade administrativa representam a finalidade real do documento.")
    if row.get("dest_final", "").lower().startswith("preservar"):
        notes.append("Como a destinacao final indica preservacao, revisar com cuidado antes de criar codigo derivado.")
    if not row.get("gatilho"):
        notes.append("Gatilho de temporalidade ausente ou pouco claro; registrar regra local antes de automatizar prazos.")
    notes.append("Verificar se o documento e peca de processo ou modelo autonomo, pois isso pode alterar a classificacao operacional.")
    return notes


def to_markdown(result: dict[str, Any]) -> str:
    top = result["melhor_candidato"]
    lines = [
        f"# Resultado: {result['recomendacao']}",
        "",
        f"- Confianca: {result['confianca']} ({result['pontuacao']}%)",
        f"- Codigo: {result.get('codigo_proposto') or top.get('codificacao')}",
        f"- Descricao: {top.get('descricao')}",
        f"- Area: {top.get('area')}",
        f"- Funcao: {top.get('funcao')} - {top.get('nome_funcao')}",
        f"- Subfuncao: {top.get('subfuncao')} - {top.get('nome_subfuncao')}",
        f"- Atividade: {top.get('atividade')} - {top.get('nome_atividade')}",
        f"- Tipo documental: {top.get('tipo_documental')}",
        f"- Temporalidade: corrente={top.get('arq_corrente') or 'n/i'}, intermediario={top.get('arq_intermediario_central') or 'n/i'}, destino={top.get('dest_final') or 'n/i'}",
        "",
        "## Evidencias",
        "",
        "- Termos coincidentes: " + (", ".join(result["evidencias"].get("termos_coincidentes", [])) or "nenhum termo forte"),
        "- Termos relevantes: " + (", ".join(result["evidencias"].get("termos_relevantes", [])) or "nenhum termo critico"),
        "- Termos raros no catalogo: " + (", ".join(result["evidencias"].get("termos_raros", [])) or "nenhum termo raro"),
        "",
        "## Alternativas Consideradas",
        "",
    ]
    for alt in result["alternativas"]:
        lines.append(f"- {alt['codigo']} ({alt['pontuacao']}%): {alt['descricao']} [{alt['atividade']}]")
    lines.extend(["", "## Pendencias De Validacao", ""])
    for note in result["pendencias_validacao"]:
        lines.append(f"- {note}")
    if result.get("linha_csv_sugerida"):
        lines.extend(["", "## Linha CSV Sugerida", "", "```json", json.dumps(result["linha_csv_sugerida"], ensure_ascii=False, indent=2), "```"])
    return "\n".join(lines)


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Recomenda classificacao documental e temporalidade.")
    parser.add_argument("--catalog", type=Path, default=DEFAULT_CATALOG, help="CSV de classificacao documental.")
    parser.add_argument("--input", type=Path, help="Arquivo JSON com dados do modelo/documento.")
    parser.add_argument("--title", help="Nome do modelo/documento.")
    parser.add_argument("--species", help="Especie documental.")
    parser.add_argument("--origin", help="Origem documental.")
    parser.add_argument("--summary", help="Finalidade, texto ou resumo do modelo.")
    parser.add_argument("--process-type", help="Tipo de processo relacionado.")
    parser.add_argument("--producer", help="Quem produz o documento.")
    parser.add_argument("--recipient", help="Quem recebe/usa o documento.")
    parser.add_argument("--format", choices=["json", "markdown"], default="json", help="Formato da saida.")
    parser.add_argument("--limit", type=int, default=12, help="Quantidade de candidatos analisados.")
    return parser.parse_args(argv)


def load_input(args: argparse.Namespace) -> dict[str, Any]:
    data: dict[str, Any] = {}
    if args.input:
        with args.input.open("r", encoding="utf-8") as handle:
            data.update(json.load(handle))
    for key in ["title", "species", "origin", "summary", "producer", "recipient"]:
        value = getattr(args, key)
        if value:
            data[key] = value
    if args.process_type:
        data["process_type"] = args.process_type
    if not build_query(data).strip():
        raise SystemExit("Informe --input ou campos como --title, --species e --summary.")
    return data


def main(argv: list[str]) -> int:
    args = parse_args(argv)
    rows = load_catalog(args.catalog)
    data = load_input(args)
    query = build_query(data)
    ranked = rank_rows(query, rows, max(6, args.limit))
    result = build_result(data, rows, ranked)
    if args.format == "markdown":
        print(to_markdown(result))
    else:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
