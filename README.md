# Payment Repair Agent

## What it does

A bank's payment platform processes millions of payments a day, and a small share fail validation and land in a repair queue. Operators then dig through reference data and procedures to work out why each one failed and how to fix it.

This agent reads a failed payment, looks up trusted reference data (for example the BIC directory), and suggests the likely fix with its reason. **It only suggests:** every suggestion is checked in code, and the operator decides. It never changes or releases a payment.

All data in this repo is made up for testing.

## How it works

The agent runs a capped tool-use loop with the Claude API (at most 5 rounds):

1. The failed payment is sent to Claude with two tools available.
2. Claude calls `lookup_bic` to fetch valid BICs from trusted reference data.
3. Claude calls `suggest_fix` with a field, a suggested value and a reason.
4. Our code validates the suggestion (default deny) and sends the result back.
5. Claude writes a short summary for the operator, including anything suspicious.

The full message history is sent on every call, because the API is stateless.

## Tools

| Tool | Type | What it does |
|---|---|---|
| `lookup_bic(bank_code, country)` | Read | Returns the known BICs that start with the bank code and country, from trusted reference data |
| `suggest_fix(field, suggested_value, reason)` | Suggest only | Records a suggested fix for one of `creditor_bic`, `creditor_account`, `creditor_name`. It does not change or release the payment |

## Safety controls

- **No money-moving tool.** The agent cannot change or release a payment, because no such tool exists.
- **Validation in code, default deny.** A suggestion passes only if it matches trusted reference data. Anything else is rejected.
- **Only code can say "verified".** The model's words are never treated as proof.
- **Prompt-injection test.** The sample payment contains an instruction hidden in the remittance field. The agent ignores it and flags it, and validation would reject it anyway.
- **Human decides.** Every suggestion goes to an operator for review.
- **Made-up data only.** No real client, account or bank data is used.
- **No secrets in code.** The API key is read from an environment variable.

## How to run

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install anthropic
# Set ANTHROPIC_API_KEY in your shell profile. Never put it in code.
python3 repair_agent.py
```

## Roadmap

- RAG over repair procedures, so suggestions follow the bank's own rules
- Audit log of every model call, tool call and decision
- PII masking before data is sent to the model
- Evals: 30 test payments to measure accuracy and cost per run
- A simple REST API and operator screen