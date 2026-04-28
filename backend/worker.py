"""Background worker for processing support messages."""

import asyncio
import json
import os
import time
import uuid
from datetime import datetime
from dotenv import load_dotenv

from sqlalchemy import select, update

from db.connection import get_db_context
from db.models import Conversation, Message, Ticket
from agent.agent import run_agent as run_support_agent
import agent.tools as tools
from kafka_client import get_queued_messages, KAFKA_BROKER

load_dotenv()

USE_KAFKA = os.getenv("USE_KAFKA", "false").lower() == "true"


async def check_sla_breaches() -> None:
    """Check for tickets that have breached their SLA deadline."""
    async with get_db_context() as db:
        now = datetime.utcnow()
        stmt = (
            select(Ticket)
            .where(
                Ticket.status.notin_(["resolved", "closed"]),
                Ticket.sla_deadline.isnot(None),
                Ticket.sla_deadline < now,
                Ticket.escalation_level < 2
            )
        )
        result = await db.execute(stmt)
        overdue_tickets = result.scalars().all()
        
        for ticket in overdue_tickets:
            ticket.status = "escalated"
            ticket.escalation_level += 1
            ticket.escalation_reason = "SLA breach - auto escalated"
            
            if ticket.conversation_id:
                # conversation_id is a UUID, tools.escalate_to_human expects a string
                await tools.escalate_to_human(str(ticket.conversation_id), ticket.escalation_reason, db)
        
        print(f"SLA CHECK: {len(overdue_tickets)} tickets breached")


async def process_event(event: dict) -> None:
    """Process a single support event through the AI agent."""
    conversation_id = event["conversation_id"]
    customer_id = event["customer_id"]
    channel = event["channel"]
    message = event["message"]

    print(f"Processing message for conversation {conversation_id}")

    async with get_db_context() as db:
        # 1. Fetch conversation from DB
        conv_stmt = select(Conversation).where(Conversation.id == uuid.UUID(conversation_id))
        conv_result = await db.execute(conv_stmt)
        conversation = conv_result.scalar_one_or_none()

        if not conversation:
            print(f"Conversation {conversation_id} not found, skipping")
            return

        # 2. Check conversation status - skip AI if human is handling
        # If status is "escalated" or "in_progress", a human agent is managing the ticket.
        if conversation.status in ("escalated", "in_progress"):
            print("Conversation is human-handled, skipping AI")
            return

        # Fetch last 10 messages for context
        stmt = (
            select(Message)
            .where(Message.conversation_id == uuid.UUID(conversation_id))
            .order_by(Message.created_at.desc())
            .limit(10)
        )
        msg_results = await db.execute(stmt)
        past_messages = msg_results.scalars().all()
        # Reverse to get chronological order
        past_messages.reverse()

        history_lines = []
        for msg in past_messages:
            role = "customer" if msg.direction == "inbound" else "agent"
            history_lines.append(f"{role}: {msg.content}")
        
        conversation_history = "\n".join(history_lines)

        try:
            # First attempt to get AI response
            result = await run_support_agent(event, db, conversation_history=conversation_history)
        except Exception as e:
            err_msg = str(e)
            if "429" in err_msg or "RESOURCE_EXHAUSTED" in err_msg:
                print("Rate limit hit, waiting 35 seconds before retry...")
                await asyncio.sleep(35)
                try:
                    # Retry once more after delay
                    result = await run_support_agent(event, db, conversation_history=conversation_history)
                except Exception as retry_e:
                    print(f"Retry failed: {retry_e}")
                    result = {
                        "reply": "Thank you for contacting us. We're currently experiencing high demand. A support agent will review your case shortly.",
                        "status": "open"
                    }
            else:
                print(f"Exception during processing: {e}")
                result = {
                    "reply": "Thank you for contacting us. We're currently experiencing high demand. A support agent will review your case shortly.",
                    "status": "open"
                }

        reply = result.get("reply", "I'm sorry, I couldn't process your request at this time.")
        escalated = result.get("escalated", False)
        ticket_id = result.get("ticket_id")

        if escalated:
            print(f"ESCALATION TRIGGERED for conversation {conversation_id}")
            # 1. Call tools.create_ticket()
            ticket_subject = (message[:77] + "...") if len(message) > 80 else message
            created_ticket_data = await tools.create_ticket(
                conversation_id=conversation_id,
                customer_id=customer_id,
                subject=f"Escalated: {ticket_subject}",
                description=message,
                priority="high",
                category="escalation",
                db=db
            )
            ticket_id = created_ticket_data["ticket_id"] # Update ticket_id with the newly created one

            # 2. Call tools.escalate_to_human()
            escalation_reason = result.get("escalation_reason", "AI escalation triggered")
            await tools.escalate_to_human(conversation_id, escalation_reason, db)

        # Save agent reply to messages table
        reply_message = Message(
            conversation_id=conversation_id,
            direction="outbound",
            channel=channel,
            sender="ai",
            content=reply,
            payload={"ticket_id": ticket_id} if ticket_id else {},
        )
        db.add(reply_message)

        # Update conversation status
        if result.get("status") == "open":
            new_status = "open"
        else:
            new_status = "escalated" if escalated else "closed"

        stmt = (
            update(Conversation)
            .where(Conversation.id == uuid.UUID(conversation_id))
            .values(status=new_status)
        )
        await db.execute(stmt)

    print(f"Done processing {conversation_id}")


async def dev_worker_loop() -> None:
    """Development mode worker loop using file-based queue."""
    print("[DEV MODE] Starting worker loop...")
    last_sla_check = 0
    while True:
        try:
            # Check for SLA breaches every 60 seconds
            current_time = time.time()
            if current_time - last_sla_check >= 60:
                await check_sla_breaches()
                last_sla_check = current_time

            messages = get_queued_messages()
            if messages:
                print(f"[DEV MODE] Found {len(messages)} message(s) to process")
            for msg in messages:
                await process_event(msg["data"])
            await asyncio.sleep(2)
        except Exception as e:
            print(f"[DEV MODE] Error in worker loop: {e}")
            await asyncio.sleep(2)


async def kafka_worker_loop() -> None:
    """Production mode worker loop using Kafka consumer."""
    from aiokafka import AIOKafkaConsumer

    consumer = AIOKafkaConsumer(
        "support.incoming",
        bootstrap_servers=KAFKA_BROKER,
        group_id="support-workers",
    )
    await consumer.start()
    print("[KAFKA] Starting Kafka worker loop...")

    try:
        async for msg in consumer:
            try:
                event = json.loads(msg.value.decode("utf-8"))
                await process_event(event)
            except Exception as e:
                print(f"[KAFKA] Error processing message: {e}")
    finally:
        await consumer.stop()


if __name__ == "__main__":
    if USE_KAFKA:
        asyncio.run(kafka_worker_loop())
    else:
        asyncio.run(dev_worker_loop())
