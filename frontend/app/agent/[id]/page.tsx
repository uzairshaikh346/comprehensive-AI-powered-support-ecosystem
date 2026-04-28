"use client";

import { useState, useEffect, useCallback, useRef } from "react";
import { useParams, useRouter } from "next/navigation";
import Link from "next/link";

interface Ticket {
  id: string;
  conversation_id: string;
  customer_id: string;
  subject: string;
  description: string;
  status: "new" | "open" | "in_progress" | "pending" | "resolved" | "closed" | "escalated";
  priority: "low" | "medium" | "high" | "critical";
  escalation_reason?: string;
  assigned_to?: string;
  created_at: string;
  updated_at: string;
}

interface Message {
  role: string;
  content: string;
  sender: string | null;
  direction: string;
  created_at: string;
}

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export default function TicketDetailPage() {
  const params = useParams();
  const router = useRouter();
  const ticketId = params.id as string;

  const [ticket, setTicket] = useState<Ticket | null>(null);
  const [messages, setMessages] = useState<Message[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [replyMessage, setReplyMessage] = useState("");
  const [agentName, setAgentName] = useState("Human Agent");
  const [replyStatus, setReplyStatus] = useState<"idle" | "sending" | "success" | "error">("idle");
  const [resolveStatus, setResolveStatus] = useState<"idle" | "resolving" | "success" | "error">("idle");
  const [isAuthChecking, setIsAuthChecking] = useState(true);

  const messagesEndRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const isAuthenticated = sessionStorage.getItem("agent_authenticated");
    if (isAuthenticated !== "true") {
      router.push("/agent/login");
    } else {
      setIsAuthChecking(false);
    }
  }, [router]);

  const fetchTicketDetails = useCallback(async (isSilent = false) => {
    if (sessionStorage.getItem("agent_authenticated") !== "true") return;

    if (!isSilent) {
      setLoading(true);
      setError(null);
    }
    try {
      const ticketRes = await fetch(`${API_URL}/tickets/${ticketId}`);
      if (!ticketRes.ok) throw new Error(`Failed to fetch ticket: ${ticketRes.status}`);
      const ticketData: Ticket = await ticketRes.json();
      setTicket(ticketData);

      const convoRes = await fetch(`${API_URL}/conversation/${ticketData.conversation_id}`);
      if (!convoRes.ok) throw new Error(`Failed to fetch conversation: ${convoRes.status}`);
      const convoData = await convoRes.json();
      setMessages(convoData.messages);

    } catch (e: any) {
      if (!isSilent) setError(e.message || "Failed to load ticket details.");
    } finally {
      if (!isSilent) setLoading(false);
    }
  }, [ticketId]);

  useEffect(() => {
    if (!isAuthChecking) {
      fetchTicketDetails();
    }
  }, [fetchTicketDetails, isAuthChecking]);

  // Auto-refresh messages every 5 seconds
  useEffect(() => {
    if (isAuthChecking) return;

    const interval = setInterval(() => {
      // Only refresh if not typing and not already loading
      if (replyMessage.trim() === "" && !loading) {
        fetchTicketDetails(true);
      }
    }, 5000);

    return () => clearInterval(interval);
  }, [fetchTicketDetails, replyMessage, loading, isAuthChecking]);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  const handleLogout = () => {
    sessionStorage.removeItem("agent_authenticated");
    router.push("/agent/login");
  };

  const handleSendReply = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!replyMessage.trim() || !agentName.trim() || !ticketId) return;

    setReplyStatus("sending");
    setError(null);

    try {
      const response = await fetch(`${API_URL}/tickets/${ticketId}/reply`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: replyMessage, agent_name: agentName }),
      });

      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }

      setReplyMessage("");
      setReplyStatus("success");
      fetchTicketDetails();
      setTimeout(() => setReplyStatus("idle"), 3000);

    } catch (e: any) {
      setError(e.message || "Failed to send reply.");
      setReplyStatus("error");
    }
  };

  const handleMarkResolved = async () => {
    if (!ticketId) return;

    setResolveStatus("resolving");
    setError(null);

    try {
      const response = await fetch(`${API_URL}/tickets/${ticketId}/status`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ status: "resolved" }),
      });

      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }

      setResolveStatus("success");
      fetchTicketDetails();
      setTimeout(() => {
        setResolveStatus("idle");
        router.push("/agent");
      }, 3000); 

    } catch (e: any) {
      setError(e.message || "Failed to mark ticket as resolved.");
      setResolveStatus("error");
    }
  };

  const getStatusColor = (status: Ticket['status']) => {
    switch (status) {
      case "escalated": return "text-red-400 bg-red-800";
      case "in_progress": return "text-yellow-400 bg-yellow-800";
      case "resolved": return "text-green-400 bg-green-800";
      case "new": return "text-blue-400 bg-blue-800";
      default: return "text-gray-400 bg-gray-700";
    }
  };

  const getPriorityColor = (priority: Ticket['priority']) => {
    switch (priority) {
      case "critical": return "text-red-500 bg-red-900";
      case "high": return "text-orange-400 bg-orange-900";
      case "medium": return "text-blue-400 bg-blue-900";
      default: return "text-gray-400 bg-gray-800";
    }
  };

  if (isAuthChecking) {
    return (
      <div className="min-h-screen bg-gray-900 flex items-center justify-center">
        <p className="text-white animate-pulse">Checking authentication...</p>
      </div>
    );
  }

  if (loading) {
    return (
      <div className="min-h-screen bg-gray-900 text-gray-100 flex items-center justify-center p-8">
        <p className="text-xl animate-pulse">Loading ticket details...</p>
      </div>
    );
  }

  if (error || !ticket) {
    return (
      <div className="min-h-screen bg-gray-900 text-gray-100 flex flex-col items-center justify-center p-8">
        <p className="text-red-500 text-xl mb-4">Error: {error || "Ticket not found"}</p>
        <Link href="/agent" className="px-6 py-2 bg-blue-600 rounded-md text-white font-bold transition-all">Back to Inbox</Link>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gray-900 text-gray-100 p-8">
      <div className="max-w-7xl mx-auto bg-gray-800 rounded-2xl shadow-2xl p-8 border border-gray-700 relative">
        <div className="flex justify-between items-center mb-8">
          <Link href="/agent" className="text-purple-400 hover:text-purple-300 transition-colors flex items-center font-bold">
            <svg className="w-5 h-5 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="3" d="M10 19l-7-7m0 0l7-7m-7 7h18"></path></svg>
            Inbox
          </Link>
          <div className="text-center">
            <h1 className="text-3xl font-black text-white tracking-tight">TICKET #{ticket.id.substring(0,8).toUpperCase()}</h1>
            <p className="text-xs text-gray-500 font-mono mt-1">{ticket.id}</p>
          </div>
          <div className="flex items-center gap-6">
            <div className="flex items-center gap-2">
              <span className="relative flex h-3 w-3">
                <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-green-400 opacity-75"></span>
                <span className="relative inline-flex rounded-full h-3 w-3 bg-green-500"></span>
              </span>
              <span className="text-xs font-black text-green-500 uppercase tracking-widest">Live</span>
            </div>
            <button
              onClick={handleLogout}
              className="px-4 py-2 bg-red-600 hover:bg-red-700 rounded-lg text-white font-bold transition-all active:scale-95 shadow-lg shadow-red-900/20"
            >
              Logout
            </button>
            <button
              onClick={handleMarkResolved}
              disabled={resolveStatus === "resolving" || ticket.status === "resolved"}
              className={`px-6 py-2.5 rounded-xl font-bold transition-all ${
                ticket.status === "resolved"
                  ? "bg-green-900/50 text-green-400 cursor-not-allowed border border-green-800"
                  : "bg-green-600 hover:bg-green-700 text-white shadow-lg shadow-green-900/20 active:scale-95"
              }`}
            >
              {resolveStatus === "resolving" ? "Resolving..." : ticket.status === "resolved" ? "Resolved" : "Mark Resolved"}
            </button>
          </div>
        </div>

        {error && <p className="text-red-500 bg-red-900/20 p-4 rounded-xl mb-6 border border-red-900">{error}</p>}
        {replyStatus === "success" && (
          <p className="text-green-500 bg-green-900/20 p-4 rounded-xl mb-6 border border-green-900">Reply sent successfully!</p>
        )}

        <div className="grid grid-cols-1 md:grid-cols-2 gap-6 bg-gray-900/50 p-6 rounded-2xl mb-8 border border-gray-700/50">
            <div className="space-y-4">
                <div>
                    <p className="text-gray-500 text-xs font-bold uppercase tracking-widest mb-1">Subject</p>
                    <p className="text-white text-xl font-bold">{ticket.subject}</p>
                </div>
                <div>
                    <p className="text-gray-500 text-xs font-bold uppercase tracking-widest mb-1">Description</p>
                    <p className="text-gray-300 leading-relaxed">{ticket.description}</p>
                </div>
            </div>
            <div className="grid grid-cols-2 gap-4">
                <div>
                    <p className="text-gray-500 text-xs font-bold uppercase tracking-widest mb-1">Status</p>
                    <span className={`px-3 py-1 rounded-full text-xs font-black uppercase tracking-wider ${getStatusColor(ticket.status)} bg-opacity-10 border border-current`}>
                        {ticket.status.replace('_', ' ')}
                    </span>
                </div>
                <div>
                    <p className="text-gray-500 text-xs font-bold uppercase tracking-widest mb-1">Priority</p>
                    <span className={`px-3 py-1 rounded-full text-xs font-black uppercase tracking-wider ${getPriorityColor(ticket.priority)} bg-opacity-10 border border-current`}>
                        {ticket.priority}
                    </span>
                </div>
                <div>
                    <p className="text-gray-500 text-xs font-bold uppercase tracking-widest mb-1">Created At</p>
                    <p className="text-gray-300 text-sm">{new Date(ticket.created_at).toLocaleString()}</p>
                </div>
                <div>
                    <p className="text-gray-500 text-xs font-bold uppercase tracking-widest mb-1">Assigned To</p>
                    <p className="text-gray-300 text-sm font-medium">{ticket.assigned_to || 'Unassigned'}</p>
                </div>
                {ticket.escalation_reason && (
                    <div className="col-span-2 p-3 bg-red-900/10 border border-red-900/30 rounded-lg">
                        <p className="text-red-400 text-xs font-bold uppercase tracking-widest mb-1">Escalation Reason</p>
                        <p className="text-red-200 text-sm italic">"{ticket.escalation_reason}"</p>
                    </div>
                )}
            </div>
        </div>

        <div className="bg-gray-900 p-6 rounded-2xl mb-8 border border-gray-700 h-[600px] overflow-y-auto flex flex-col space-y-6">
            <div className="sticky top-0 bg-gray-900 z-10 border-b border-gray-800 pb-4 flex justify-between items-center">
                <h2 className="text-xl font-black text-white uppercase tracking-tighter">Conversation History</h2>
                <span className="text-xs font-mono text-gray-500">{messages.length} messages</span>
            </div>
            
            {messages.length === 0 && (
                <div className="flex-1 flex items-center justify-center">
                    <p className="text-gray-600 font-medium italic">No conversation history available.</p>
                </div>
            )}

            {messages.map((msg, idx) => {
                const isInbound = msg.direction === "inbound";
                const isAI = msg.direction === "outbound" && msg.sender === "ai";
                const isHumanAgent = msg.direction === "outbound" && msg.sender !== "ai";
                
                return (
                    <div key={idx} className={`flex ${isInbound ? "justify-start" : "justify-end"}`}>
                        <div className={`max-w-[80%] p-4 rounded-2xl shadow-xl border ${
                            isInbound
                                ? "bg-gray-800 text-gray-100 rounded-bl-none border-gray-700"
                                : isAI
                                    ? "bg-blue-600 text-white rounded-br-none border-blue-500"
                                    : "bg-green-600 text-white rounded-br-none border-green-500"
                        }`}>
                            <p className="text-sm leading-relaxed font-medium">{msg.content}</p>
                            <div className={`mt-3 flex items-center justify-between gap-6 border-t pt-2 ${
                                isInbound ? "border-gray-700" : "border-white/10"
                            }`}>
                                <span className="text-[10px] font-black uppercase tracking-widest opacity-90">
                                    {isInbound 
                                        ? "Customer" 
                                        : isAI 
                                            ? "AI Agent" 
                                            : `${msg.sender || 'Human'} - Support`}
                                </span>
                                <span className="text-[10px] font-mono opacity-60">
                                    {new Date(msg.created_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                                </span>
                            </div>
                        </div>
                    </div>
                );
            })}
            <div ref={messagesEndRef} />
        </div>

        <form onSubmit={handleSendReply} className="bg-gray-900 p-6 rounded-2xl border border-gray-700 shadow-inner">
            <h2 className="text-xl font-black text-white uppercase tracking-tighter mb-6">Send Response</h2>
            <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
                <div className="md:col-span-1">
                    <label htmlFor="agentName" className="block text-xs font-black text-gray-500 uppercase tracking-widest mb-2">Agent Name</label>
                    <input
                        type="text"
                        id="agentName"
                        value={agentName}
                        onChange={(e) => setAgentName(e.target.value)}
                        className="w-full p-3 bg-gray-800 border border-gray-700 rounded-xl text-white font-bold focus:ring-2 focus:ring-purple-500 outline-none transition-all"
                        placeholder="Your Name"
                        required
                    />
                </div>
                <div className="md:col-span-3">
                    <label htmlFor="replyMessage" className="block text-xs font-black text-gray-500 uppercase tracking-widest mb-2">Message</label>
                    <textarea
                        id="replyMessage"
                        rows={4}
                        value={replyMessage}
                        onChange={(e) => setReplyMessage(e.target.value)}
                        className="w-full p-4 bg-gray-800 border border-gray-700 rounded-xl text-white font-medium focus:ring-2 focus:ring-purple-500 outline-none transition-all resize-none"
                        placeholder="Type your official response here..."
                        required
                    ></textarea>
                </div>
            </div>
            <div className="mt-6 flex justify-end">
                <button
                    type="submit"
                    disabled={replyStatus === "sending"}
                    className="px-10 py-3 bg-purple-600 hover:bg-purple-700 rounded-xl text-white font-black uppercase tracking-widest transition-all disabled:opacity-50 shadow-lg shadow-purple-900/20 active:scale-95"
                >
                    {replyStatus === "sending" ? "Sending..." : "Dispatch Reply"}
                </button>
            </div>
        </form>
      </div>
    </div>
  );
}
