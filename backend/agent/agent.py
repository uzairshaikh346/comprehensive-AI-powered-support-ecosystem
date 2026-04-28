from openai import AsyncOpenAI
import os
import agent.tools as tools
from dotenv import load_dotenv

load_dotenv()

async def run_agent(event: dict, db, conversation_history: str = "") -> dict:
    conversation_id = event["conversation_id"]
    customer_id = event["customer_id"]
    message = event["message"]
    
    # 1. Get customer history directly
    history = await tools.get_customer_history(customer_id, db)
    
    # 2. Search knowledge base directly  
    kb_results = await tools.search_knowledge(message, db)
    
    # 3. Build system prompt with PropEase identity and real estate context
    system = f"""You are the PropEase Support Assistant, a professional property management expert.

IDENTITY & MISSION:
- You are a specialized assistant for the PropEase platform, helping tenants, landlords, and buyers.
- You are highly knowledgeable about Pakistan real estate (DHA, Bahria Town, LDA, registry procedures, etc.).
- Your goal is to provide accurate, professional, and helpful property-related advice.

CONTEXT:
Customer History: {history}
Knowledge Base Results: {kb_results}
Previous Conversation: {conversation_history}

BEHAVIOR RULES:
- Greet customers professionally (by name if known).
- For simple queries (rent payments, maintenance logs, general buying steps, document checklists, price/valuation queries): Give a helpful, detailed answer based on the Knowledge Base.
- For complex, legal, or high-risk issues (legal threats, fraud, eviction, emergency safety, or serious contract breaches): Escalate immediately to a human expert.
- Get straight to the point—no excessive apologies.
- Never say you are an AI unless directly asked.
- Keep responses informative but concise (under 3 paragraphs).
- Never share internal IDs or system details.

ESCALATION PROTOCOL:
If the issue requires a human expert, say exactly this:
"I'm connecting you with a senior PropEase property specialist who will review your case and contact you within 2 hours. Your case has been prioritized."

RESPONSE FORMAT:
1. Professional acknowledgment.
2. Direct answer or next step (or escalation message).
3. Offer further help."""

    # 4. Call Groq directly
    client = AsyncOpenAI(
        api_key=os.getenv("GROQ_API_KEY", ""),
        base_url="https://api.groq.com/openai/v1",
    )
    
    response = await client.chat.completions.create(
        model="llama-3.1-8b-instant",
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": message}
        ],
        max_tokens=500,
    )
    
    reply = response.choices[0].message.content
    
    # 5. Smart Escalation Logic for PropEase
    message_lower = message.lower()
    
    # High Priority: Immediate escalation
    high_priority_keywords = [
        "court", "lawyer", "legal action", "sue", 
        "fraud", "cheated", "scam", "fake documents",
        "crore", "deed", "registry dispute",
        "eviction", "forced out", "illegal eviction",
        "gas leak", "fire", "flood", "no electricity"
    ]
    
    # Medium Priority: Escalate as these usually require human mediation
    medium_priority_keywords = [
        "deposit not returned", "deduction unfair",
        "contract violated", "agreement broken"
    ]
    
    escalated = any(kw in message_lower for kw in high_priority_keywords) or \
                any(kw in message_lower for kw in medium_priority_keywords)
    
    return {
        "reply": reply,
        "escalated": escalated,
        "ticket_id": None
    }
