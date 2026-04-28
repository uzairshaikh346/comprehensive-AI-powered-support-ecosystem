"""Web support form channel router."""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, EmailStr
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from db.connection import get_db
from db.models import Customer, CustomerIdentifier, Conversation, Message
from kafka_client import publish_message

router = APIRouter()


class WebMessageRequest(BaseModel):
    name: str
    email: EmailStr
    message: str
    subject: Optional[str] = None
    conversation_id: Optional[str] = None


class WebMessageResponse(BaseModel):
    conversation_id: str
    status: str = "received"


async def _get_or_create_customer(email: str, db: AsyncSession):
    """Get or create customer using customer_identifiers table."""
    # Check if identifier exists
    stmt = select(CustomerIdentifier).where(
        CustomerIdentifier.channel == "web",
        CustomerIdentifier.identifier == email,
    )
    result = await db.execute(stmt)
    existing = result.scalar_one_or_none()

    if existing:
        customer = await db.get(Customer, existing.customer_id)
        return customer

    # Create new customer
    new_customer = Customer(
        email=email,
    )
    db.add(new_customer)
    await db.flush()

    # Create identifier
    new_identifier = CustomerIdentifier(
        customer_id=new_customer.id,
        channel="web",
        identifier=email,
        verified=False,
    )
    db.add(new_identifier)
    await db.flush()

    return new_customer


@router.post("/message", response_model=WebMessageResponse)
async def receive_web_message(
    payload: WebMessageRequest,
    db: AsyncSession = Depends(get_db),
):
    """Receive message from web support form."""
    conversation = None
    customer = None

    # 1. Handle existing conversation if provided
    if payload.conversation_id:
        stmt = select(Conversation).where(Conversation.id == payload.conversation_id)
        result = await db.execute(stmt)
        conversation = result.scalar_one_or_none()
        
        if not conversation:
            raise HTTPException(status_code=404, detail="Conversation not found")
        
        # Reopen if closed. 
        # If escalated or in_progress, leave it as is so worker skips AI and human handles it.
        if conversation.status == "closed":
            conversation.status = "open"
            await db.flush()
            print(f"Reopened closed conversation {conversation.id}")
        elif conversation.status in ("escalated", "in_progress"):
            print(f"Conversation {conversation.id} is already being handled by human ({conversation.status})")
        
        # Skip customer lookup by email, use conversation's customer
        customer = await db.get(Customer, conversation.customer_id)
        print(f"Continuing existing conversation {conversation.id}")

    # 2. Only create new conversation if conversation_id was NOT provided
    else:
        # Get or create customer by email
        customer = await _get_or_create_customer(payload.email, db)

        # Check for any existing open conversation for this customer (Continuity)
        stmt = (
            select(Conversation)
            .where(
                Conversation.customer_id == customer.id,
                Conversation.channel == "web",
                Conversation.status.in_(["open", "active"]),
            )
            .order_by(Conversation.created_at.desc())
            .limit(1)
        )
        result = await db.execute(stmt)
        conversation = result.scalar_one_or_none()

        if not conversation:
            conversation = Conversation(
                customer_id=customer.id,
                channel="web",
                status="open",
            )
            db.add(conversation)
            await db.flush()
            print(f"Created new conversation for {payload.email}")
        else:
            print(f"Reusing existing open conversation {conversation.id} for {payload.email}")

    # 3. Save message
    new_message = Message(
        conversation_id=conversation.id,
        direction="inbound",
        channel="web",
        sender=payload.email,
        content=payload.message,
        payload={"subject": payload.subject} if payload.subject else {},
    )
    db.add(new_message)
    await db.flush()

    # Publish to Kafka
    await publish_message(
        topic="support.incoming",
        data={
            "conversation_id": str(conversation.id),
            "customer_id": str(customer.id),
            "channel": "web",
            "message": payload.message,
        },
    )

    return WebMessageResponse(
        conversation_id=str(conversation.id),
        status="received",
    )
