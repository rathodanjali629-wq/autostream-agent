def mock_lead_capture(name: str, email: str, platform: str) -> str:
    print(f'\nLead captured: {name} | {email} | {platform}\n')
    return f'Lead saved for {name}'
