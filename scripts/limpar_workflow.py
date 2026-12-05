#!/usr/bin/env python3
"""
Limpa um workflow exportado do n8n antes de subir pro GitHub.

Uso:
    python scripts/limpar_workflow.py workflows/raw/meu-workflow.json workflows/gastos-picpay.json

O que faz:
- remove pinData (dados de execução fixados, que podem ter gastos reais)
- remove meta.instanceId e IDs de credenciais (mantém só o nome)
- troca valores de campos sensíveis (apikey, token, senha...) por placeholders
- mascara números de telefone e e-mails em qualquer texto
No fim, mostra um aviso pra você revisar o arquivo na mão mesmo assim.
"""
import json
import re
import sys

CHAVES_SENSIVEIS = re.compile(
    r"(api[_-]?key|apikey|token|secret|password|senha|authorization|bearer|instance[_-]?id)",
    re.IGNORECASE,
)
TELEFONE = re.compile(r"(?<![\w-])55\d{10,11}(?![\w-])|\(\d{2}\)\s?9?\d{4}-\d{4}")
EMAIL = re.compile(r"[\w.+-]+@(?!s\.whatsapp\.net)[\w-]+\.[\w.]+")


def limpar_texto(texto: str) -> str:
    # deixa expressões do n8n ({{ $env.X }}) intactas
    if "$env." in texto:
        return texto
    texto = TELEFONE.sub("55XXXXXXXXXXX", texto)
    texto = EMAIL.sub("email@exemplo.com", texto)
    return texto


def limpar(obj, chave_pai=""):
    if isinstance(obj, dict):
        novo = {}
        for k, v in obj.items():
            if k == "pinData":
                continue
            if k == "credentials" and isinstance(v, dict):
                novo[k] = {
                    tipo: {"name": c.get("name", tipo)} if isinstance(c, dict) else c
                    for tipo, c in v.items()
                }
                continue
            # parâmetros de header no formato {"name": "apikey", "value": "..."}
            if k == "value" and isinstance(v, str) and CHAVES_SENSIVEIS.search(obj.get("name", "")):
                novo[k] = v if v.startswith("=") and "$env" in v else "SUA_CHAVE_AQUI"
                continue
            if CHAVES_SENSIVEIS.search(k) and isinstance(v, str) and v:
                novo[k] = "SUA_CHAVE_AQUI"
                continue
            novo[k] = limpar(v, k)
        return novo
    if isinstance(obj, list):
        return [limpar(i, chave_pai) for i in obj]
    if isinstance(obj, str):
        if chave_pai in ("id", "webhookId"):
            return obj
        return limpar_texto(obj)
    return obj


def main():
    if len(sys.argv) != 3:
        print(__doc__)
        sys.exit(1)
    entrada, saida = sys.argv[1], sys.argv[2]
    with open(entrada, encoding="utf-8") as f:
        wf = json.load(f)

    wf = limpar(wf)
    if isinstance(wf.get("meta"), dict):
        wf["meta"].pop("instanceId", None)

    with open(saida, "w", encoding="utf-8") as f:
        json.dump(wf, f, ensure_ascii=False, indent=2)

    print(f"Workflow limpo salvo em {saida}")
    print("Revise o arquivo antes do commit: procure nomes, valores e números que o script não pegou.")


if __name__ == "__main__":
    main()
