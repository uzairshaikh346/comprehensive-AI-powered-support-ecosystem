"""Ticket management router."""

from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from db.connection import get_db
from db.models import Conversation, Message, Ticket

router = APIRouter()


class UpdateTicketStatus(BaseModel):
    status: str


VALID_STATUSES = {"new", "open", "in_progress", "pending", "resolved", "closed"}


@router.get("/{ticket_id}")
async def get_ticket(ticket_id: str, db: AsyncSession = Depends(get_db)):
    """Get a single ticket by ID."""
    stmt = select(Ticket).where(Ticket.id == ticket_id)
    result = await db.execute(stmt)
    ticket = result.scalar_one_or_none()

    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")

    return _ticket_to_dict(ticket)


@router.get("/conversation/{conversation_id}")
async def get_conversation_tickets(
    conversation_id: str, db: AsyncSession = Depends(get_db)
):
    """Get all tickets for a conversation."""
    stmt = (
        select(Ticket)
        .where(Ticket.conversation_id == conversation_id)
        .order_by(desc(Ticket.created_at))
    )
    result = await db.execute(stmt)
    tickets = result.scalars().all()

    return [_ticket_to_dict(t) for t in tickets]


@router.patch("/{ticket_id}/status")
async def update_ticket_status(
    ticket_id: str,
    payload: UpdateTicketStatus,
    db: AsyncSession = Depends(get_db),
):
    """Update ticket status."""
    if payload.status not in VALID_STATUSES:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid status. Must be one of: {', '.join(VALID_STATUSES)}",
        )

    stmt = select(Ticket).where(Ticket.id == ticket_id)
    result = await db.execute(stmt)
    ticket = result.scalar_one_or_none()

    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")

    ticket.status = payload.status
    if payload.status == "resolved":
        ticket.resolved_at = datetime.now(timezone.utc)

    return _ticket_to_dict(ticket)


@router.get("/")
async def list_tickets(
    status: Optional[str] = Query(None),
    priority: Optional[str] = Query(None),
    db: AsyncSession = Depends(get_db),
):
    """List all tickets with optional filters."""
    stmt = select(Ticket)

    if status:
        stmt = stmt.where(Ticket.status == status)
    if priority:
        stmt = stmt.where(Ticket.priority == priority)

    stmt = stmt.order_by(desc(Ticket.created_at)).limit(50)

    result = await db.execute(stmt)
    tickets = result.scalars().all()

    return [_ticket_to_dict(t) for t in tickets]


def _ticket_to_dict(ticket: Ticket) -> dict:
    return {
        "id": str(ticket.id),
        "conversation_id": str(ticket.conversation_id) if ticket.conversation_id else None,
        "customer_id": str(ticket.customer_id),
        "subject": ticket.subject,
        "description": ticket.description,
        "status": ticket.status,
        "priority": ticket.priority,
        "category": ticket.category,
        "assigned_to": ticket.assigned_to,
        "escalation_level": ticket.escalation_level,
        "escalation_reason": ticket.escalation_reason,
        "sla_deadline": str(ticket.sla_deadline) if ticket.sla_deadline else None,
        "resolved_at": str(ticket.resolved_at) if ticket.resolved_at else None,
        "metadata": ticket.metadata_,
        "created_at": str(ticket.created_at),
        "updated_at": str(ticket.updated_at),
    }

class HumanAgentReply(BaseModel):
    message: str
    agent_name: str

@router.post("/{ticket_id}/reply")
async def reply_to_ticket(
    ticket_id: str,
    payload: HumanAgentReply,
    db: AsyncSession = Depends(get_db)
):
    """Allow a human agent to reply to a ticket."""
    # 1. Fetch the ticket from database
    stmt = select(Ticket).where(Ticket.id == ticket_id)
    result = await db.execute(stmt)
    ticket = result.scalar_one_or_none()

    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")

    # 2. Get the conversation_id and channel from that ticket
    conversation_id = ticket.conversation_id
    if not conversation_id:
        raise HTTPException(status_code=400, detail="Ticket is not linked to a conversation.")

    stmt = select(Conversation).where(Conversation.id == conversation_id)
    result = await db.execute(stmt)
    conversation = result.scalar_one_or_none()
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found for ticket.")
    
    conversation_channel = conversation.channel

    # 3. Save the reply as a new Message
    new_message = Message(
        conversation_id=conversation_id,
        direction="outbound",
        channel=conversation_channel,
        sender=payload.agent_name,
        content=payload.message,
    )
    db.add(new_message)
    await db.flush() # Flush to get the message.id

    # 4. Update ticket status if applicable
    if ticket.status in ["new", "escalated"]:
        ticket.status = "in_progress"
        # The ticket's updated_at will be set by the ORM on commit

    await db.commit()

    return {
        "success": True,
        "ticket_id": str(ticket.id),
        "message_id": str(new_message.id)
    }

