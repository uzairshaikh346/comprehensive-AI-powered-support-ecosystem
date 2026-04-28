"""Gmail channel webhook router."""

import base64
import json

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from db.connection import get_db
from db.models import Customer, CustomerIdentifier, Conversation, Message
from kafka_client import publish_message

router = APIRouter()


class PubSubMessage(BaseModel):
    message: dict


class GmailMessageResponse(BaseModel):
    status: str
    conversation_id: str | None = None


async def _get_or_create_customer(email: str, name: str | None, db: AsyncSession):
    """Get or create customer using customer_identifiers table."""
    stmt = select(CustomerIdentifier).where(
        CustomerIdentifier.channel == "gmail",
        CustomerIdentifier.identifier == email,
    )
    result = await db.execute(stmt)
    existing = result.scalar_one_or_none()

    if existing:
        customer = await db.get(Customer, existing.customer_id)
        return customer

    new_customer = Customer(name=name, email=email)
    db.add(new_customer)
    await db.flush()

    new_identifier = CustomerIdentifier(
        customer_id=new_customer.id,
        channel="gmail",
        identifier=email,
        verified=False,
    )
    db.add(new_identifier)
    await db.flush()

    return new_customer


@router.post("/webhook", response_model=GmailMessageResponse)
async def receive_gmail_message(request: Request, db: AsyncSession = Depends(get_db)):
    """Receive Gmail Pub/Sub webhook."""
    body = await request.json()

    try:
        message_data = body.get("message", {})
        encoded_data = message_data.get("data", "")
        decoded_bytes = base64.urlsafe_b64decode(encoded_data)
        email_data = json.loads(decoded_bytes)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Invalid Pub/Sub message: {e}")

    sender_email = email_data.get("from")
    subject = email_data.get("subject", "")
    email_body = email_data.get("body", "")
    sender_name = email_data.get("sender_name")

    if not sender_email:
        raise HTTPException(status_code=400, detail="Missing 'from' field in email data")

    if not email_body:
        raise HTTPException(status_code=400, detail="Email body is empty")

    # Get or create customer
    customer = await _get_or_create_customer(sender_email, sender_name, db)

    # Get or create conversation (Continuity Fix)
    stmt = (
        select(Conversation)
        .where(
            Conversation.customer_id == customer.id,
            Conversation.channel == "gmail",
            Conversation.status.in_(["open", "active", "escalated", "in_progress"]),
        )
        .order_by(Conversation.created_at.desc())
        .limit(1)
    )
    result = await db.execute(stmt)
    conversation = result.scalar_one_or_none()

    if not conversation:
        conversation = Conversation(
            customer_id=customer.id,
            channel="gmail",
            status="open",
            context={"subject": subject},
        )
        db.add(conversation)
        await db.flush()
        print(f"Created new gmail conversation for {sender_email}")
    else:
        print(f"Reusing existing open gmail conversation {conversation.id} for {sender_email}")

    # Save message
    new_message = Message(
        conversation_id=conversation.id,
        direction="inbound",
        channel="gmail",
        sender=sender_email,
        content=email_body,
        payload={"subject": subject},
    )
    db.add(new_message)
    await db.flush()

    # Publish to Kafka queue
    await publish_message(
        topic="support.incoming",
        data={
            "conversation_id": str(conversation.id),
            "customer_id": str(customer.id),
            "channel": "gmail",
            "message": email_body,
        },
    )

    print(f"New gmail message from {sender_email}")

    return GmailMessageResponse(
        status="queued",
        conversation_id=str(conversation.id),
    )
