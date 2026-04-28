"""AI Agent tools for customer support automation."""

import os
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from db.models import Conversation, Customer, KnowledgeBase, Message, Ticket


async def get_customer_history(customer_id: str, db: AsyncSession) -> dict:
    """Retrieve recent conversation history for a customer."""
    stmt = (
        select(Conversation)
        .where(Conversation.customer_id == customer_id)
        .order_by(desc(Conversation.created_at))
        .limit(5)
    )
    result = await db.execute(stmt)
    conversations = result.scalars().all()

    recent_channels = list(set(c.channel for c in conversations))

    return {
        "total": len(conversations),
        "recent_channels": recent_channels,
        "has_open_issues": any(c.status in ("open", "active") for c in conversations),
    }


async def search_knowledge(query: str, db: AsyncSession) -> dict:
    """Search knowledge base with multi-word keyword matching across title, content, and category."""
    stop_words = {
        "the", "is", "a", "an", "i", "my", "me", "we", "you", "it", "to", "do", 
        "for", "on", "in", "at", "be", "are", "was", "has", "have", "can", "will"
    }
    
    # Split query into words and filter out stop words and punctuation
    words = [
        w.strip("?!.,").lower() 
        for w in query.split() 
        if w.strip("?!.,").lower() not in stop_words
    ]
    
    # Fallback to original query if no meaningful words remain
    if not words:
        words = [query.lower()]

    from sqlalchemy import or_
    
    # Build dynamic conditions: any word matching title, content, or category
    word_conditions = []
    for word in words:
        pattern = f"%{word}%"
        word_conditions.append(
            or_(
                KnowledgeBase.title.ilike(pattern),
                KnowledgeBase.content.ilike(pattern),
                KnowledgeBase.category.ilike(pattern)
            )
        )
    
    stmt = (
        select(KnowledgeBase)
        .where(
            KnowledgeBase.is_active == True,
            or_(*word_conditions)
        )
        .limit(3)
    )
    result = await db.execute(stmt)
    articles = result.scalars().all()

    return {
        "found": len(articles) > 0,
        "articles": [
            {"title": a.title, "content": a.content[:500]}
            for a in articles
        ],
    }


async def create_ticket(
    conversation_id: str,
    customer_id: str,
    subject: str,
    description: str,
    priority: str = "medium",
    category: str | None = None,
    db: AsyncSession | None = None,
) -> dict:
    """Create a new support ticket."""
    ticket = Ticket(
        conversation_id=conversation_id,
        customer_id=customer_id,
        subject=subject,
        description=description,
        priority=priority,
        category=category,
        assigned_to="ai",
        status="new",
    )
    db.add(ticket)
    await db.flush()

    return {
        "ticket_id": str(ticket.id),
        "status": "created",
    }


async def escalate_to_human(
    conversation_id: str,
    reason: str,
    db: AsyncSession,
) -> dict:
    """Escalate conversation to human agent and send email notification."""
    stmt = (
        select(Conversation)
        .where(Conversation.id == conversation_id)
    )
    result = await db.execute(stmt)
    conversation = result.scalar_one()

    conversation.status = "escalated"
    customer_id = str(conversation.customer_id)

    # Email notification logic
    smtp_host = os.getenv("SMTP_HOST", "smtp.gmail.com")
    smtp_port = int(os.getenv("SMTP_PORT", "587"))
    smtp_user = os.getenv("SMTP_USER")
    smtp_pass = os.getenv("SMTP_PASSWORD")
    target_email = os.getenv("ESCALATION_EMAIL")

    if all([smtp_user, smtp_pass, target_email]):
        try:
            msg = MIMEMultipart()
            msg["Subject"] = "[ESCALATION] New case requires human attention"
            msg["From"] = smtp_user
            msg["To"] = target_email

            body = (
                f"A conversation has been escalated to human support.\n\n"
                f"Conversation ID: {conversation_id}\n"
                f"Customer ID: {customer_id}\n"
                f"Reason: {reason}\n"
            )
            msg.attach(MIMEText(body, "plain"))

            with smtplib.SMTP(smtp_host, smtp_port) as server:
                server.starttls()
                server.login(smtp_user, smtp_pass)
                server.send_message(msg)
            
            print(f"Escalation email sent to {target_email}")
        except Exception as e:
            print(f"Warning: Failed to send escalation email: {e}")
    else:
        print("Warning: SMTP credentials or target email not configured. Skipping email notification.")

    return {
        "escalated": True,
        "reason": reason,
    }


async def send_response(message: str) -> dict:
    """Send response back to customer (placeholder)."""
    return {
        "sent": True,
        "message": message,
    }
