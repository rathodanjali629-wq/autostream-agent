import os
from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langgraph.graph import StateGraph, END
from typing import TypedDict, Optional
from rag import search_knowledge_base
from tools import mock_lead_capture

load_dotenv()

class AgentState(TypedDict):
    messages: list
    intent: str
    name: Optional[str]
    email: Optional[str]
    platform: Optional[str]
    lead_captured: bool
    waiting_for: Optional[str]

llm = ChatGroq(
    model='llama-3.3-70b-versatile',
    groq_api_key=os.getenv('GROQ_API_KEY')
)

def classify_intent(user_message: str) -> str:
    prompt = f'''Classify this user message into exactly ONE of these intents:
- greeting: just saying hi or hello
- inquiry: asking about pricing, features, plans, or policies
- high_intent: wants to sign up, try the product, or buy a plan

User message: "{user_message}"

Reply with ONLY one word: greeting, inquiry, or high_intent'''
    response = llm.invoke(prompt)
    result = response.content.strip().lower()
    if result not in ['greeting', 'inquiry', 'high_intent']:
        return 'inquiry'
    return result

def classify_node(state: AgentState) -> AgentState:
    last_message = state['messages'][-1]['content']
    state['intent'] = classify_intent(last_message)
    return state

def greeting_node(state: AgentState) -> AgentState:
    reply = 'Hey! Welcome to AutoStream! We help content creators automate video editing. Ask me about our plans, pricing, or features!'
    state['messages'].append({'role': 'assistant', 'content': reply})
    print(f'\nAgent: {reply}\n')
    return state

def inquiry_node(state: AgentState) -> AgentState:
    user_message = state['messages'][-1]['content']
    kb_data = search_knowledge_base(user_message)
    prompt = f'''You are AutoStream sales assistant.
Answer using ONLY this info. Be concise.

KNOWLEDGE BASE:
{kb_data}

User question: "{user_message}"'''
    response = llm.invoke(prompt)
    reply = response.content.strip()
    state['messages'].append({'role': 'assistant', 'content': reply})
    print(f'\nAgent: {reply}\n')
    return state

def lead_node(state: AgentState) -> AgentState:
    user_message = state['messages'][-1]['content']
    waiting = state.get('waiting_for')
    if waiting == 'name':
        state['name'] = user_message
        state['waiting_for'] = 'email'
        reply = f'Nice to meet you, {user_message}! What is your email address?'
    elif waiting == 'email':
        state['email'] = user_message
        state['waiting_for'] = 'platform'
        reply = 'Got it! Which platform do you create content on? (YouTube, Instagram, TikTok, etc.)'
    elif waiting == 'platform':
        state['platform'] = user_message
        state['waiting_for'] = None
        mock_lead_capture(state['name'], state['email'], state['platform'])
        state['lead_captured'] = True
        reply = f'You are all set, {state["name"]}! We will reach out at {state["email"]}. Welcome to AutoStream Pro!'
    else:
        state['waiting_for'] = 'name'
        reply = 'That is great! Let me get you started. What is your full name?'
    state['messages'].append({'role': 'assistant', 'content': reply})
    print(f'\nAgent: {reply}\n')
    return state

def router(state: AgentState) -> str:
    if state.get('lead_captured'):
        return END
    if state.get('waiting_for'):
        return 'lead'
    intent = state.get('intent', 'greeting')
    if intent == 'high_intent':
        return 'lead'
    elif intent == 'inquiry':
        return 'inquiry'
    else:
        return 'greeting'

def build_graph():
    graph = StateGraph(AgentState)
    graph.add_node('classify', classify_node)
    graph.add_node('greeting', greeting_node)
    graph.add_node('inquiry', inquiry_node)
    graph.add_node('lead', lead_node)
    graph.set_entry_point('classify')
    graph.add_conditional_edges('classify', router)
    graph.add_edge('greeting', END)
    graph.add_edge('inquiry', END)
    graph.add_edge('lead', END)
    return graph.compile()

def main():
    app = build_graph()
    print('=' * 50)
    print('AutoStream Agent - Type quit to exit')
    print('=' * 50)
    state: AgentState = {
        'messages': [],
        'intent': '',
        'name': None,
        'email': None,
        'platform': None,
        'lead_captured': False,
        'waiting_for': None
    }
    while True:
        user_input = input('You: ').strip()
        if not user_input:
            continue
        if user_input.lower() == 'quit':
            print('Goodbye!')
            break
        state['messages'].append({'role': 'user', 'content': user_input})
        state = app.invoke(state)

if __name__ == '__main__':
    main()
