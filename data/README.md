# Base de connaissances DWH (format LLM_SDK)

Base de données JSON dérivée du projet dbt [RRHodge/flow_dbt_sql](https://github.com/RRHodge/flow_dbt_sql),
au même format que `LLM_SDK/data/input/` — directement chargeable par
`src/loaders.py` (`load_function_definitions` / `load_test_prompts`).

## Fichiers

| Fichier | Contenu |
|---|---|
| `input/functions_definition.json` | 88 outils : 65 modèles dbt (paramètres = colonnes de sortie, `returns: array`) + 23 macros `run_*` (paramètres = arguments de `dbt run-operation`, `returns: string`) |
| `input/function_calling_tests.json` | 176 prompts de test en langage naturel (2 par outil) |

Chaque définition suit le schéma `FunctionSchema` de LLM_SDK :
`{name, description, parameters: {param: {type, description?}}, returns: {type}}`.

La description des modèles porte leur contexte dbt : `[categorie|materialisation|schema]` +
description documentée dans les fichiers `.yml` du projet.

## Régénérer après une évolution du projet dbt

```bash
# 1. parser le projet dbt (aucune connexion requise)
cd flow_dbt_sql
DWH_HOST_PREPROD=127.0.0.1 DWH_PORT_PREPROD=3307 DWH_USER_PREPROD=root \
DWH_PASSWORD_PREPROD='' DWH_DB_PREPROD=DAILY_ANALYSIS \
    dbt parse --profiles-dir .

# 2. convertir le manifest vers le format LLM_SDK
python3 data/generate_from_dbt.py \
    --manifest flow_dbt_sql/target/manifest.json \
    --output-dir data/input
```

Le générateur filtre : modèles dbt (tous) + macros `run_*` du projet uniquement
(les macros internes dbt/adapter sont exclues via `package_name`).
