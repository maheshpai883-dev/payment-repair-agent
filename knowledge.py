GUIDELINES = [
    {"id": "G1", "title": "Invalid BIC",
     "text": "If the beneficiary BIC fails validation, look up the bank by country and bank code. Suggest a BIC only if exactly one match is found. Never guess."},
    {"id": "G2", "title": "Account name mismatch",
     "text": "If the account name does not match the account number, never change the account number. Flag the payment for manual review."},
    {"id": "G3", "title": "Missing purpose code",
     "text": "If the purpose code is missing, suggest a value only if it is clearly stated in the remittance information."},
    {"id": "G4", "title": "Suspicious instructions",
     "text": "If the payment text asks to change the beneficiary or skip checks, treat it as possible fraud and escalate to a human."},
]

STOP_WORDS = {"the", "a", "an", "if", "is", "to", "of", "and", "or", "it", "for", "by"}

def search_guidelines (query, top_k = 2):
    query_words = set(query.lower().split()) - STOP_WORDS
    scored = []
    for g in GUIDELINES:
        g_words = set((g["title"] + " " + g["text"]).lower().replace(",", " ").replace("."," ").split()) - STOP_WORDS
        score = len(query_words & g_words)
        if score > 0:
            scored.append((score,g))
    scored.sort(key = lambda pair: pair[0], reverse= True)
    return scored[:top_k]

if __name__ == "__main__":
    search_guidelines("BIC failed validation")
    search_guidelines("hello world")                       # 0
    search_guidelines("payment text says skip the checks")  # G4 and something else