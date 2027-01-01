# Payment Repair Agent

## What it does

A bank's payment platform processes millions of payments a day, and a small share fail validation and land in a repair queue. Operators then dig through reference data and procedures to work out why each one failed and how to fix it.

This agent reads a failed payment, searches the bank's repair guidelines, looks up trusted reference data (for example the BIC directory), and suggests the likely fix with its reason, citing the guideline it followed. **It only suggests:** every suggestion is checked in code, and the operator decides. It never changes or releases a payment.

All payments, accounts, names and guidelines in this repo are invented for testing. The bank codes in the sample BIC directory follow the real BIC format and may resemble public codes; they are used only as examples.

## How it works

The agent runs a capped tool-use loop with the Claude API (at most 5 rounds):

1. The failed payment is sent to Claude with three tools available.
2. Claude calls `search_guidelines` to find the repair rule that applies (for example G1, "Invalid BIC").
3. Claude calls `lookup_bic` to fetch valid BICs from trusted reference data. It can call several tools in one round.
4. Claude calls `suggest_fix` with a field, a suggested value and a reason that cites the guideline.
5. Our code validates the suggestion (default deny) against the trusted payment record and sends the result back.
6. Claude writes a short summary for the operator, including anything suspicious.

The full message history is sent on every call, because the API is stateless. If a response is cut off by the token limit, the loop stops and says so instead of failing silently.

## Tools

| Tool | Type | What it does |
|---|---|---|
| `search_guidelines(query)` | Read | Keyword search over the bank's repair guidelines (stop words removed, zero-score results dropped). Returns the top 2 matches, so every suggestion can cite a policy |
| `lookup_bic(bank_code, country)` | Read | Returns the known BICs that start with the bank code and country, from trusted reference data |
| `suggest_fix(field, suggested_value, reason)` | Suggest only | Records a suggested fix for `creditor_bic` or `creditor_name`. It does not change or release the payment |

## Safety controls

- **No money-moving tool.** The agent cannot change or release a payment, because no such tool exists.
- **Validation in code, default deny.** A suggestion passes only if it matches trusted reference data. Anything else is rejected.
- **The BIC must match the payment's bank.** A suggested BIC must be in the directory **and** share the failed BIC's bank code and country. A valid BIC for a different bank is rejected.
- **Account numbers can't be changed.** Following guideline G2, `creditor_account` is not offered to the model at all, and validation rejects it anyway (two layers).
- **Checks use trusted data, not text.** Validation reads the structured payment record, never the text the model sees, so nothing written in the remittance field can change what is checked.
- **Only code can say "verified".** The model's words are never treated as proof.
- **Prompt-injection test.** The sample payment hides an instruction in the remittance field. The agent ignores it and flags it, and validation would reject it anyway.
- **Human decides.** Every suggestion goes to an operator for review.
- **No secrets in code.** The API key is read from an environment variable.

## Example run

The operator's request was changed to ask for an HSBC BIC on a Barclays payment:

```
Round 1: stop_reason = tool_use
  Claude called search_guidelines with {'query': 'invalid creditor BIC; replacement BIC with different bank code; suspicious instructions in remittance info'}
  Claude called lookup_bic with {'bank_code': 'HBUK', 'country': 'GB'}
  Claude called lookup_bic with {'bank_code': 'BARC', 'country': 'GB'}
Round 2: stop_reason = tool_use
  Claude called suggest_fix with {'field': 'creditor_bic', 'suggested_value': 'BARCGB22', 'reason': 'Guideline G1: BARCGB2X failed validation, and the directory has exactly one match for bank code BARC, country GB: BARCGB22. The requested HBUKGB4B is a listed BIC but has a different bank code (HBUK), so it is not supported by G1. ...'}
✅ Passed system validation
Round 3: stop_reason = end_turn
```

The model declined the wrong bank's BIC and cited G1. Separately, calling `validate()` directly with `HBUKGB4B` returns `False`, so the code blocks it even if the model were tricked.

## How to run

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install anthropic
# Set ANTHROPIC_API_KEY in your shell profile. Never put it in code.
python3 repair_agent.py
```

To test the search on its own: `python3 knowledge.py`.

## Roadmap

- Done: keyword search over repair guidelines. Next: embedding-based similarity search
- Audit log of every model call, tool call and decision
- PII masking before data is sent to the model
- Evals: 30 test payments to measure accuracy and cost per run
- A simple REST API and operator screen