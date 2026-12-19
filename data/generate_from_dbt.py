#!/usr/bin/env python3
"""Genere une base de connaissances JSON au format LLM_SDK a partir d'un projet dbt.

Entre  : target/manifest.json produit par `dbt parse` (cf. README.md).
Sortie : data/input/functions_definition.json   (outils = modeles dbt + macros run-operations)
         data/input/function_calling_tests.json (prompts de test en langage naturel)

Usage :
    python3 generate_from_dbt.py --manifest /chemin/vers/manifest.json \
        --output-dir "$(dirname "$0")/input"
"""

import argparse
import json
import re
from pathlib import Path

NB_PROMPTS_PAR_FONCTION = 2

VALEURS_EXEMPLE = {
    "periode": "2026-11",
    "date_fin": "2026-12-05",
    "date_jour": "2026-12-05",
    "produit": "BC_SUPER_GO",
}


def type_json(type_sql):
    """Convertit un type SQL dbt en type JSON simple (string | number | boolean)."""
    if not type_sql:
        return "string"
    t = type_sql.lower()
    if any(k in t for k in ("int", "decimal", "double", "float", "num", "real")):
        return "number"
    if "bool" in t:
        return "boolean"
    return "string"


def sujet_lisible(nom):
    """'mart_super_go_daily_sub' -> 'super go daily sub'."""
    s = re.sub(r"^(stg|int|mart|fact|dim|seed)_", "", nom)
    return s.replace("_", " ").strip()


def prefixe_modele(nom):
    if nom.startswith("stg_"):
        return "staging"
    if nom.startswith("int_"):
        return "intermediaire"
    if nom.startswith(("mart_", "fact_")):
        return "mart"
    if nom.startswith("dim_"):
        return "dimension"
    if nom.startswith("seed_"):
        return "seed"
    return "modele"


def fonctions_modeles(manifest):
    """Modeles dbt exposes comme fonctions : parametres = colonnes, retour = jeu de lignes."""
    fonctions = []
    for uid, node in sorted(manifest.get("nodes", {}).items()):
        if node.get("resource_type") != "model":
            continue
        nom = node["name"]
        materia = node.get("config", {}).get("materialized", "table")
        colonnes = node.get("columns") or {}
        parametres = {}
        for col in colonnes.values():
            parametres[col["name"].lower()] = {
                "type": type_json(col.get("data_type")),
                **({"description": col["description"]} if col.get("description") else {}),
            }
        if not parametres:
            parametres = {"id_client": {"type": "string"}}
        description = node.get("description") or ""
        if not description:
            description = (
                f"Modele dbt {prefixe_modele(nom)} '{nom}' ({materia}), "
                f"schema {node.get('schema')}. Parametres = colonnes de sortie. "
                "Renvoie les lignes correspondantes du DWH."
            )
        else:
            description = (
                f"[{prefixe_modele(nom)}|{materia}|{node.get('schema')}] {description}"
            )
        fonctions.append({
            "name": nom,
            "description": description,
            "parameters": parametres,
            "returns": {"type": "array"},
        })
    return fonctions


def extraire_arguments_macro(sql_macro):
    """Recupere les arguments de la signature macro foo(a=None, b)."""
    m = re.search(r"macro\s+\w+\s*\(([^)]*)\)", sql_macro or "")
    if not m:
        return []
    args = []
    for brut in m.group(1).split(","):
        arg = brut.strip().split("=")[0].strip()
        if arg:
            args.append(arg)
    return args


def fonctions_macros(manifest):
    """Macros d'orchestration run_* appelables via `dbt run-operation`."""
    fonctions = []
    projet = manifest.get("metadata", {}).get("project_name", "")
    for uid, macro in sorted(manifest.get("macros", {}).items()):
        nom = macro.get("name", "")
        if not nom.startswith("run_"):
            continue
        if macro.get("package_name") != projet:
            continue
        args = extraire_arguments_macro(macro.get("macro_sql", ""))
        parametres = {
            a.lower(): {"type": "string"} for a in args
        }
        sujet = nom[4:].replace("_tables", "").replace("_", " ").strip()
        description = (
            f"Run-operation dbt : lance le traitement dwh '{sujet}' "
            f"via dbt run-operation {nom}."
            + (f" Arguments : {', '.join(args)}." if args else "")
        )
        fonctions.append({
            "name": nom,
            "description": description,
            "parameters": parametres,
            "returns": {"type": "string"},
        })
    return fonctions


def prompts_fonction(f):
    """Genere 1 a 2 prompts en langage naturel pour une fonction donnee."""
    nom, params = f["name"], f["parameters"]
    prompts = []
    if nom.startswith("run_"):
        sujet = nom[4:].replace("_tables", "").replace("_", " ").strip()
        args_utiles = [a for a in params if a in VALEURS_EXEMPLE]
        detail = ", ".join(f"{a}={VALEURS_EXEMPLE[a]}" for a in args_utiles)
        prompts.append(f"Lance {sujet}" + (f" pour {detail}" if detail else ""))
        prompts.append(
            f"Exécute la run-operation {nom}" + (f" avec {detail}" if detail else "")
        )
    else:
        sujet = sujet_lisible(nom)
        cat = prefixe_modele(nom)
        if cat == "staging":
            prompts.append(f"Charge le staging {sujet}")
        elif cat == "intermediaire":
            prompts.append(f"Prépare les données {sujet}")
        elif cat == "dimension":
            prompts.append(f"Quelles sont les données de la dimension {sujet} ?")
        elif cat in ("mart", "fact"):
            prompts.append(f"Donne-moi le rapport {sujet}")
        else:
            prompts.append(f"Interroge {sujet}")
        colonnes = ", ".join(list(params)[:3])
        prompts.append(f"J'ai besoin des lignes de {nom} ({colonnes})")
    return prompts[:NB_PROMPTS_PAR_FONCTION]


def main():
    parseur = argparse.ArgumentParser(description=__doc__)
    parseur.add_argument("--manifest", required=True, help="chemin de target/manifest.json")
    parseur.add_argument("--output-dir", default=str(Path(__file__).parent / "input"))
    options = parseur.parse_args()

    manifest = json.loads(Path(options.manifest).read_text(encoding="utf-8"))

    fonctions = fonctions_modeles(manifest) + fonctions_macros(manifest)
    noms = [f["name"] for f in fonctions]
    doublons = {n for n in noms if noms.count(n) > 1}
    if doublons:
        raise SystemExit(f"Noms de fonctions en doublon : {sorted(doublons)}")

    tests, vus = [], set()
    for f in fonctions:
        for prompt in prompts_fonction(f):
            if prompt not in vus:
                vus.add(prompt)
                tests.append({"prompt": prompt})

    dossier = Path(options.output_dir)
    dossier.mkdir(parents=True, exist_ok=True)
    (dossier / "functions_definition.json").write_text(
        json.dumps(fonctions, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (dossier / "function_calling_tests.json").write_text(
        json.dumps(tests, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(f"{len(fonctions)} fonctions -> {dossier / 'functions_definition.json'}")
    print(f"{len(tests)} prompts   -> {dossier / 'function_calling_tests.json'}")


if __name__ == "__main__":
    main()
