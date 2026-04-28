"""Conversation router for retrieving conversation details."""

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import asc, select
from sqlalchemy.ext.asyncio import AsyncSession

from db.connection import get_db
from db.models import Conversation, Message

router = APIRouter()


class MessageResponse(BaseModel):
    role: str
    content: str | None
    direction: str
    sender: str | None
    created_at: str


class ConversationResponse(BaseModel):
    conversation_id: str
    status: str
    messages: list[MessageResponse]


@router.get("/{conversation_id}", response_model=ConversationResponse)
async def get_conversation(
    conversation_id: str,
    db: AsyncSession = Depends(get_db),
):
    """Retrieve conversation details with all messages."""
    # 1. Get conversation
    conv_stmt = select(Conversation).where(Conversation.id == conversation_id)
    conv_result = await db.execute(conv_stmt)
    conversation = conv_result.scalar_one_or_none()

    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")

    # 2. Get messages ordered by created_at ASC
    msg_stmt = (
        select(Message)
        .where(Message.conversation_id == conversation_id)
        .order_by(asc(Message.created_at))
    )
    msg_result = await db.execute(msg_stmt)
    messages = msg_result.scalars().all()

    return ConversationResponse(
        conversation_id=str(conversation.id),
        status=conversation.status,
        messages=[
            MessageResponse(
                role="customer" if m.direction == "inbound" else "agent",
                content=m.content,
                direction=m.direction,
                sender=m.sender,
                created_at=str(m.created_at),
            )
            for m in messages
        ],
    )
