"""WhatsApp channel webhook router."""

import os

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from db.connection import get_db
from db.models import Customer, CustomerIdentifier, Conversation, Message
from kafka_client import publish_message

router = APIRouter()


WHATSAPP_VERIFY_TOKEN = os.getenv("WHATSAPP_VERIFY_TOKEN", "my_verify_token")


async def _get_or_create_customer(wa_id: str, name: str | None, db: AsyncSession):
    """Get or create customer using customer_identifiers table for WhatsApp."""
    stmt = select(CustomerIdentifier).where(
        CustomerIdentifier.channel == "whatsapp",
        CustomerIdentifier.identifier == wa_id,
    )
    result = await db.execute(stmt)
    existing = result.scalar_one_or_none()

    if existing:
        customer = await db.get(Customer, existing.customer_id)
        return customer

    new_customer = Customer(name=name, phone=wa_id)
    db.add(new_customer)
    await db.flush()

    new_identifier = CustomerIdentifier(
        customer_id=new_customer.id,
        channel="whatsapp",
        identifier=wa_id,
        verified=False,
    )
    db.add(new_identifier)
    await db.flush()

    return new_customer


@router.get("/webhook")
async def verify_whatsapp_webhook(
    hub_mode: str = Query(alias="hub.mode"),
    hub_challenge: str = Query(alias="hub.challenge"),
    hub_verify_token: str = Query(alias="hub.verify_token"),
):
    """Verify WhatsApp webhook subscription."""
    if hub_mode == "subscribe" and hub_verify_token == WHATSAPP_VERIFY_TOKEN:
        return int(hub_challenge)
    raise HTTPException(status_code=403, detail="Verification token mismatch")


@router.post("/webhook")
async def receive_whatsapp_message(request: Request, db: AsyncSession = Depends(get_db)):
    """Receive incoming WhatsApp message from Meta webhook."""
    payload = await request.json()

    try:
        entry = payload.get("entry", [])
        if not entry:
            return {"status": "ignored"}

        changes = entry[0].get("changes", [])
        if not changes:
            return {"status": "ignored"}

        value = changes[0].get("value", {})
        messages = value.get("messages", [])
        contacts = value.get("contacts", [])

        if not messages:
            return {"status": "ignored"}

        message = messages[0]
        wa_id = message.get("from")
        message_text = message.get("text", {}).get("body", "")

        sender_name = None
        if contacts:
            sender_name = contacts[0].get("profile", {}).get("name")
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Invalid WhatsApp payload: {e}")

    if not wa_id or not message_text:
        return {"status": "ignored"}

    # Get or create customer
    customer = await _get_or_create_customer(wa_id, sender_name, db)

    # Get or create conversation (Continuity Fix)
    stmt = (
        select(Conversation)
        .where(
            Conversation.customer_id == customer.id,
            Conversation.channel == "whatsapp",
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
            channel="whatsapp",
            status="open",
        )
        db.add(conversation)
        await db.flush()
        print(f"Created new whatsapp conversation for {wa_id}")
    else:
        print(f"Reusing existing open whatsapp conversation {conversation.id} for {wa_id}")

    # Save message
    new_message = Message(
        conversation_id=conversation.id,
        direction="inbound",
        channel="whatsapp",
        sender=wa_id,
        content=message_text,
        payload={"sender_name": sender_name},
    )
    db.add(new_message)
    await db.flush()

    # Publish to Kafka queue
    await publish_message(
        topic="support.incoming",
        data={
            "conversation_id": str(conversation.id),
            "customer_id": str(customer.id),
            "channel": "whatsapp",
            "message": message_text,
        },
    )

    print(f"New whatsapp message from {wa_id}")

    return {"status": "queued", "conversation_id": str(conversation.id)}
