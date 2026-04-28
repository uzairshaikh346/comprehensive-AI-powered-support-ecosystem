"""Metrics and logging router."""

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from db.connection import get_db
from db.models import AgentMetric, Conversation, Message, Ticket

router = APIRouter()


@router.get("/metrics/summary")
async def get_metrics_summary(db: AsyncSession = Depends(get_db)):
    """Return overall system stats."""
    total_conv = await db.execute(select(func.count(Conversation.id)))
    open_conv = await db.execute(
        select(func.count(Conversation.id)).where(Conversation.status == "open")
    )
    escalated_conv = await db.execute(
        select(func.count(Conversation.id)).where(Conversation.status == "escalated")
    )
    closed_conv = await db.execute(
        select(func.count(Conversation.id)).where(Conversation.status == "closed")
    )

    total_tickets = await db.execute(select(func.count(Ticket.id)))
    resolved_tickets = await db.execute(
        select(func.count(Ticket.id)).where(Ticket.status == "resolved")
    )

    total_messages = await db.execute(select(func.count(Message.id)))
    ai_messages = await db.execute(
        select(func.count(Message.id)).where(Message.sender == "ai")
    )

    return {
        "total_conversations": total_conv.scalar(),
        "open_conversations": open_conv.scalar(),
        "escalated_conversations": escalated_conv.scalar(),
        "closed_conversations": closed_conv.scalar(),
        "total_tickets": total_tickets.scalar(),
        "resolved_tickets": resolved_tickets.scalar(),
        "total_messages": total_messages.scalar(),
        "ai_messages": ai_messages.scalar(),
    }


@router.get("/metrics/agent")
async def get_agent_metrics(db: AsyncSession = Depends(get_db)):
    """Return agent performance stats."""
    total_interactions = await db.execute(select(func.count(AgentMetric.id)))
    total_escalations = await db.execute(
        select(func.count(AgentMetric.id)).where(AgentMetric.escalation_triggered == True)
    )
    avg_response = await db.execute(select(func.avg(AgentMetric.response_time_seconds)))
    avg_confidence = await db.execute(select(func.avg(AgentMetric.ai_confidence_score)))
    total_tokens = await db.execute(select(func.sum(AgentMetric.tokens_used)))

    return {
        "total_interactions": total_interactions.scalar(),
        "total_escalations": total_escalations.scalar(),
        "avg_response_time": round(avg_response.scalar() or 0, 2),
        "avg_confidence": round(avg_confidence.scalar() or 0, 2),
        "total_tokens_used": total_tokens.scalar() or 0,
    }


@router.get("/metrics/channels")
async def get_channel_metrics(db: AsyncSession = Depends(get_db)):
    """Return message count grouped by channel."""
    from sqlalchemy import text

    channel_result = await db.execute(
        text("SELECT channel, COUNT(*) as count FROM messages GROUP BY channel")
    )
    rows = channel_result.fetchall()

    return {row[0]: row[1] for row in rows}
