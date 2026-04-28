# 🏢 PropEase - AI Property Management Support Platform

**Hackathon:** Hackathon 5  
**Tagline:** Bridging the gap between tenants, landlords, and property managers with 24/7 AI-driven support.

---

## 🌟 Project Overview

**PropEase** is a comprehensive AI-powered support ecosystem designed for the modern real estate and property management industry. Managing properties involves complex, high-stakes communication between tenants, landlords, and buyers. PropEase streamlines this by providing an intelligent, multi-channel support layer that handles routine inquiries while ensuring critical issues are escalated to human experts instantly.

### Who it helps:
- **🏠 Tenants:** Get instant answers about maintenance, lease terms, or payment issues at any hour.
- **💼 Landlords:** Automate routine interactions and receive structured, prioritized escalations.
- **🤝 Buyers/Applicants:** Receive immediate guidance on property availability and application processes.

### Why we built it:
Property management is often bogged down by slow response times and manual tracking. We built PropEase to ensure no inquiry goes unanswered, and no critical maintenance request (SLA breach) is ever ignored.

---

## 🚀 Key Features

- **🤖 24/7 AI Support Agent:** Powered by Llama 3.1 (via Groq) for lightning-fast, context-aware responses.
- **🙋 Human-in-the-Loop:** Seamless hand-off from AI to human agents when complex issues arise.
- **📊 Real-time Agent Dashboard:** A centralized portal for personnel to manage active conversations and tickets.
- **📱 Multi-channel Ready:** Unified backend support for Web, Gmail, and WhatsApp Business API.
- **⏰ Auto-SLA Escalation:** Background workers monitor response deadlines and auto-escalate breached tickets.
- **🔄 Returning User Experience:** Remembers previous interactions to provide a personalized, continuous experience.
- **🔒 Secure Agent Portal:** Protected personnel access for sensitive management tasks.

---

## 🛠️ Tech Stack

- **Frontend:** [Next.js](https://nextjs.org/) (App Router, TypeScript) + [Tailwind CSS](https://tailwindcss.com/)
- **Backend:** [FastAPI](https://fastapi.tiangolo.com/) (Python 3.12)
- **AI Engine:** [Groq API](https://groq.com/) (Llama 3.1 8B) — *Chosen for its unmatched inference speed and generous free tier.*
- **Database:** [PostgreSQL](https://www.postgresql.org/) with [pgvector](https://github.com/pgvector/pgvector) for semantic search capabilities.
- **Message Queue:** [Apache Kafka](https://kafka.apache.org/) (with a simplified "Dev Mode" using local JSONL for lightweight development).
- **Infrastructure:** Containerized with [Docker](https://www.docker.com/) and [Kubernetes](https://kubernetes.io/) (K8s) manifests ready for deployment.

---

## 🏗️ System Architecture

```text
  ┌──────────┐      ┌──────────┐      ┌──────────────┐
  │ Customer │─────▶│ Web Form │─────▶│ FastAPI (API)│
  └──────────┘      └──────────┘      └──────┬───────┘
                                             │
                                     ┌───────▼───────┐
                                     │ Kafka / Queue │
                                     └───────┬───────┘
                                             │
  ┌──────────┐      ┌──────────┐      ┌──────▼───────┐
  │  Reply   │◀─────│ AI Agent │◀─────│ Worker Logic │
  └──────────┘      └────┬─────┘      └──────┬───────┘
                         │                   │
                  ┌──────▼──────┐     ┌──────▼──────┐
                  │ PostgreSQL  │◀────┤ SLA Monitor │
                  └─────────────┘     └─────────────┘
```

---

## 🚦 Getting Started

### Prerequisites
- Docker & Docker Compose
- Python 3.12+
- Node.js 18+
- Groq API Key (Free)

### Environment Variables
Create a `.env` file in the `backend/` directory and a `.env.local` in `frontend/`.

**Backend (`backend/.env`):**
```env
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/ai_support
GROQ_API_KEY=your_groq_key_here
KAFKA_BROKER=localhost:9092
USE_KAFKA=false # Set to true if running Kafka
```

**Frontend (`frontend/.env.local`):**
```env
NEXT_PUBLIC_API_URL=http://localhost:8000
NEXT_PUBLIC_AGENT_USERNAME=admin
NEXT_PUBLIC_AGENT_PASSWORD=propease_secure_2024
```

### Running with Docker
```bash
docker-compose up --build
```

### Manual Setup
1. **Backend:**
   ```bash
   cd backend
   python -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   python main.py
   ```
2. **Worker:**
   ```bash
   cd backend
   python worker.py
   ```
3. **Frontend:**
   ```bash
   cd frontend
   npm install
   npm run dev
   ```

---

## 🔄 How It Works

1.  **Normal Flow:** Customer sends a message → Worker picks it up → AI Agent analyzes context and history → AI replies via the same channel.
2.  **Escalation Flow:** If the AI detects a complex request (e.g., "I want to talk to a human") or a specific tool is triggered, the ticket status changes to `escalated`. The AI stops replying, and the ticket appears on the Agent Dashboard.
3.  **SLA Breach Flow:** A background process checks tickets every 60 seconds. If a ticket has no response within the predefined SLA (e.g., 2 hours), it is automatically escalated to "High Priority" for human intervention.

---

## 👩‍💻 Agent Dashboard

Personnel can access the secure portal at `/agent`.

- **URL:** `http://localhost:3000/agent`
- **Login:** Use credentials defined in your `.env.local`.
- **Features:**
  - Real-time conversation view.
  - One-click ticket resolution.
  - Manual escalation override.
  - Performance metrics and SLA tracking.

---

## ⚡ Why Groq instead of OpenAI?

During this hackathon, we prioritized **speed** and **accessibility**:
- **Inference Speed:** Groq's LPU architecture provides near-instantaneous responses, crucial for real-time chat.
- **Cost-Efficiency:** The Groq free tier allowed us to develop and test extensively without token-cost anxiety.
- **Open Weights:** Llama 3.1 8B is a state-of-the-art model that performs exceptionally well for structured task execution.

---

## 🔮 Future Improvements

- [ ] **WhatsApp Business API:** Fully integrated mobile experience for tenants on the go.
- [ ] **Semantic Property Search:** Using `pgvector` to allow users to describe their dream home in natural language.
- [ ] **Real-time WebSockets:** Replace polling with WebSockets for instantaneous dashboard updates.
- [ ] **Mobile App:** A dedicated Flutter or React Native app for property managers.

---

## 👥 Team

- **[Your Name]** - Lead Developer & Architect

---
*Built with ❤️ for Hackathon 5*
