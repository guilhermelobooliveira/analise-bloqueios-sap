#!/usr/bin/env python3
"""Analisa CSV didático de bloqueios fictícios, sem conexão SAP."""
import argparse
import csv
import json
import math
import re
import sys
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

FIELDS = ["id", "bloqueador", "bloqueado", "desde"]
SAFE_TOKEN = re.compile(r"^[A-Za-z0-9_.-]{1,80}$")
class InputError(ValueError):
    pass

def parse_instant(value, label):
    try:
        result = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    except (ValueError, AttributeError) as exc:
        raise InputError(f"{label}: use data/hora ISO 8601 com fuso, por exemplo 2026-01-02T12:00:00+00:00") from exc
    if result.tzinfo is None or result.utcoffset() is None:
        raise InputError(f"{label}: fuso horário explícito obrigatório")
    return result

def analyze(path, as_of_text, warning_hours=1.0, critical_hours=4.0):
    if (not math.isfinite(warning_hours) or not math.isfinite(critical_hours)
            or warning_hours < 0 or critical_hours < 0 or warning_hours > critical_hours):
        raise InputError("limites devem ser finitos, não negativos e aviso <= crítico")
    as_of = parse_instant(as_of_text, "--as-of")
    seen = set(); records = []
    try:
        with Path(path).open("r", encoding="utf-8-sig", newline="") as stream:
            reader = csv.DictReader(stream)
            if reader.fieldnames != FIELDS:
                raise InputError("Cabeçalho esperado exatamente: id,bloqueador,bloqueado,desde")
            for line, row in enumerate(reader, start=2):
                if None in row or any(row.get(field) is None for field in FIELDS):
                    raise InputError(f"Linha {line}: quantidade de colunas inválida")
                vals = {field: row[field].strip() for field in FIELDS}
                for field in FIELDS[:3]:
                    if not SAFE_TOKEN.fullmatch(vals[field]):
                        raise InputError(f"Linha {line}: {field} vazio ou fora do formato permitido")
                if vals["id"] in seen:
                    raise InputError(f"Linha {line}: id duplicado")
                seen.add(vals["id"])
                started = parse_instant(vals["desde"], f"Linha {line}, desde")
                try:
                    age = (as_of - started).total_seconds() / 3600
                except TypeError as exc:
                    raise InputError(f"Linha {line}: timestamps incompatíveis") from exc
                if age < 0:
                    raise InputError(f"Linha {line}: desde está no futuro em relação a --as-of")
                status = "critico" if age >= critical_hours else "aviso" if age >= warning_hours else "normal"
                records.append({"id": vals["id"], "bloqueador": vals["bloqueador"], "bloqueado": vals["bloqueado"], "desde": vals["desde"], "idade_horas": round(age, 2), "sinalizacao": status})
    except OSError as exc:
        raise InputError(f"Não foi possível ler o CSV: {exc}") from exc
    groups = defaultdict(list)
    for item in records: groups[item["bloqueador"]].append(item["idade_horas"])
    aggregate = [{"bloqueador": name, "quantidade": len(ages), "idade_maxima_horas": max(ages)}
                 for name, ages in sorted(groups.items(), key=lambda pair: (-len(pair[1]), pair[0]))]
    tally = Counter(item["sinalizacao"] for item in records)
    return {"referencia": as_of_text, "limites_horas": {"aviso": warning_hours, "critico": critical_hours},
            "total_bloqueios": len(records), "sinalizacoes": {key: tally[key] for key in ("normal", "aviso", "critico")},
            "por_bloqueador": aggregate, "registros": records,
            "regra": "idade = --as-of menos desde; aviso e crítico inclusivos (>=); futuro é rejeitado"}

def main(argv=None):
    parser = argparse.ArgumentParser(description="Analisa registros fictícios de bloqueios em CSV; sem conexão SAP.")
    parser.add_argument("--arquivo", required=True, help="CSV com id,bloqueador,bloqueado,desde")
    parser.add_argument("--as-of", required=True, help="data/hora ISO 8601 com fuso, ex. 2026-01-02T12:00:00+00:00")
    parser.add_argument("--aviso-horas", type=float, default=1.0)
    parser.add_argument("--critico-horas", type=float, default=4.0)
    args = parser.parse_args(argv)
    try:
        print(json.dumps(analyze(args.arquivo, args.as_of, args.aviso_horas, args.critico_horas), ensure_ascii=False, indent=2))
        return 0
    except InputError as exc:
        print(f"Erro: {exc}", file=sys.stderr)
        return 2

if __name__ == "__main__": raise SystemExit(main())
