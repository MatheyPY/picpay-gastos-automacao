# Workflows

Coloque aqui só workflows **já limpos**.

1. No n8n: abra o workflow → menu `...` → **Download**
2. Salve em `workflows/raw/` (essa pasta é ignorada pelo git)
3. Rode:
   ```bash
   python scripts/limpar_workflow.py workflows/raw/SEU_ARQUIVO.json workflows/gastos-picpay.json
   ```
4. Abra o `gastos-picpay.json` e confira na mão antes de commitar
