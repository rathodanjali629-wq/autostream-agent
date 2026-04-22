import json

def load_knowledge_base(path='knowledge_base.json'):
    with open(path, 'r') as f:
        return json.load(f)

def search_knowledge_base(query: str) -> str:
    kb = load_knowledge_base()
    query = query.lower()
    results = []
    if any(word in query for word in ['price', 'plan', 'cost', 'basic', 'pro', 'how much']):
        for plan_name, details in kb['plans'].items():
            results.append(f'{plan_name.upper()} Plan: {details}')
    if 'refund' in query:
        results.append(f'Refund Policy: {kb["policies"]["refund"]}')
    if 'support' in query:
        results.append(f'Support Policy: {kb["policies"]["support"]}')
    if not results:
        for plan_name, details in kb['plans'].items():
            results.append(f'{plan_name.upper()} Plan: {details}')
        results.append(f'Refund Policy: {kb["policies"]["refund"]}')
        results.append(f'Support Policy: {kb["policies"]["support"]}')
    return '\n'.join(str(r) for r in results)
