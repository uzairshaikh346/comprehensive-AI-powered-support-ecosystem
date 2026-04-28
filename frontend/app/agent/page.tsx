"use client";

import { useState, useEffect, useCallback } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";

interface Ticket {
  id: string;
  subject: string;
  status: "new" | "open" | "in_progress" | "pending" | "resolved" | "closed" | "escalated";
  priority: "low" | "medium" | "high" | "critical";
  created_at: string;
  escalation_reason?: string;
  conversation_id: string;
  customer_id: string;
}

type FilterStatus = "all" | "escalated" | "in_progress" | "resolved";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

// Branding Colors
const COLORS = {
  navy: "#1e3a5f",
  gold: "#c9a84c",
};

const BuildingLogo = () => (
  <svg className="w-8 h-8" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
    <path d="M3 21H21" stroke={COLORS.gold} strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
    <path d="M5 21V7L13 3V21" stroke={COLORS.gold} strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
    <path d="M19 21V11L13 7" stroke={COLORS.gold} strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
    <path d="M9 9v2" stroke={COLORS.gold} strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
    <path d="M9 15v2" stroke={COLORS.gold} strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
  </svg>
);

export default function AgentInboxPage() {
  const [tickets, setTickets] = useState<Ticket[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [filter, setFilter] = useState<FilterStatus>("all");
  const [isAuthChecking, setIsAuthChecking] = useState(true);
  const router = useRouter();

  useEffect(() => {
    const isAuthenticated = sessionStorage.getItem("agent_authenticated");
    if (isAuthenticated !== "true") {
      router.push("/agent/login");
    } else {
      setIsAuthChecking(false);
    }
  }, [router]);

  const fetchTickets = useCallback(async () => {
    if (sessionStorage.getItem("agent_authenticated") !== "true") return;
    
    setLoading(true);
    setError(null);
    try {
      const response = await fetch(`${API_URL}/tickets`);
      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }
      const data: Ticket[] = await response.json();
      setTickets(data);
    } catch (e: any) {
      setError(e.message || "Failed to fetch tickets.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (!isAuthChecking) {
      fetchTickets();
      const interval = setInterval(fetchTickets, 10000); // Auto-refresh every 10 seconds
      return () => clearInterval(interval);
    }
  }, [fetchTickets, isAuthChecking]);

  const handleLogout = () => {
    sessionStorage.removeItem("agent_authenticated");
    router.push("/agent/login");
  };

  const getStatusColor = (status: Ticket['status']) => {
    switch (status) {
      case "escalated": return "text-red-400";
      case "in_progress": return "text-yellow-400";
      case "resolved": return "text-green-400";
      case "new": return "text-blue-400";
      default: return "text-gray-400";
    }
  };

  const getPriorityColor = (priority: Ticket['priority']) => {
    switch (priority) {
      case "critical": return "text-red-500";
      case "high": return "text-orange-400";
      case "medium": return "text-blue-400";
      default: return "text-gray-400";
    }
  };

  const filteredTickets = tickets.filter(ticket => {
    if (filter === "all") return true;
    if (filter === "escalated") {
        return ticket.status === "escalated" || (ticket.status === "new" && (ticket.priority === "high" || ticket.priority === "critical"));
    }
    return ticket.status === filter;
  });

  const escalatedCount = tickets.filter(t => 
    t.status === "escalated" || (t.status === "new" && (t.priority === "high" || t.priority === "critical"))
  ).length;

  if (isAuthChecking) {
    return (
      <div className="min-h-screen bg-gray-900 flex items-center justify-center">
        <p className="text-white animate-pulse">Checking authentication...</p>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-[#0f172a] text-gray-100 p-8 font-sans">
      <div className="max-w-7xl mx-auto">
        <div className="flex justify-between items-center mb-10 bg-[#1e3a5f] p-6 rounded-2xl border border-[#c9a84c]/20 shadow-2xl">
          <div className="flex items-center gap-4">
            <div className="bg-white p-2 rounded-lg border border-[#c9a84c]/50">
                <BuildingLogo />
            </div>
            <div>
                <h1 className="text-2xl font-black text-white uppercase tracking-tighter">PropEase</h1>
                <p className="text-[#c9a84c] text-[10px] font-black uppercase tracking-[0.3em]">Support Dashboard</p>
            </div>
          </div>
          <button
            onClick={handleLogout}
            className="px-6 py-2 bg-transparent border border-red-500/50 hover:bg-red-500/10 text-red-500 font-black uppercase tracking-widest text-xs rounded-xl transition-all active:scale-95"
          >
            Sign Out
          </button>
        </div>

        <div className="bg-[#1e3a5f]/30 p-6 rounded-2xl shadow-xl mb-8 flex items-center justify-between border border-[#c9a84c]/10">
          <div className="flex items-center gap-4">
            <div className={`p-3 rounded-xl bg-red-900/20 border border-red-500/30 ${escalatedCount > 0 ? 'animate-pulse' : ''}`}>
                <span className="text-2xl font-black text-red-500">{escalatedCount}</span>
            </div>
            <div>
                <p className="text-xs font-black text-gray-400 uppercase tracking-widest">Urgent Maintenance</p>
                <p className="text-sm font-bold text-white">Require immediate action</p>
            </div>
          </div>
          <button
            onClick={fetchTickets}
            className="px-6 py-3 bg-[#c9a84c] hover:bg-[#b3943d] rounded-xl text-white font-black uppercase tracking-widest text-xs transition-colors shadow-lg shadow-[#c9a84c]/10"
          >
            Refresh List
          </button>
        </div>

        <div className="mb-8 flex flex-wrap gap-3">
          {(["all", "escalated", "in_progress", "resolved"] as FilterStatus[]).map(s => (
            <button
              key={s}
              onClick={() => setFilter(s)}
              className={`px-6 py-3 rounded-xl font-black uppercase tracking-widest text-[10px] transition-all ${
                filter === s
                  ? "bg-[#c9a84c] text-white shadow-lg shadow-[#c9a84c]/20"
                  : "bg-[#1e3a5f] hover:bg-[#2d507d] text-gray-300 border border-[#c9a84c]/10"
              }`}
            >
              {s === "all" ? "All Requests" : s === "escalated" ? "Escalated/New" : s.replace('_', ' ')}
            </button>
          ))}
        </div>

        {loading && <p className="text-[#c9a84c] animate-pulse font-black uppercase tracking-widest text-xs text-center my-10">Updating Property Records...</p>}
        {error && <p className="text-red-500 bg-red-900/20 p-4 rounded-xl border border-red-900 text-center font-bold">Protocol Error: {error}</p>}

        {!loading && filteredTickets.length === 0 && (
          <div className="bg-[#1e3a5f]/20 p-16 rounded-3xl text-center border border-[#c9a84c]/5">
            <p className="text-gray-500 text-lg font-bold uppercase tracking-widest italic">No active requests in this queue.</p>
          </div>
        )}

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-8">
          {filteredTickets.map((ticket) => (
            <div key={ticket.id} className="bg-[#1e3a5f] rounded-2xl shadow-2xl p-6 border border-[#c9a84c]/10 hover:border-[#c9a84c]/40 transition-all flex flex-col group relative overflow-hidden">
              <div className="absolute top-0 right-0 w-24 h-24 bg-[#c9a84c]/5 rounded-bl-full -mr-12 -mt-12 group-hover:bg-[#c9a84c]/10 transition-colors" />
              
              <div className="flex justify-between items-start mb-6">
                <h2 className="text-lg font-black text-white group-hover:text-[#c9a84c] transition-colors line-clamp-2 uppercase tracking-tight leading-tight">{ticket.subject}</h2>
              </div>
              
              <div className="space-y-4 mb-8 flex-1">
                <div className="flex items-center justify-between text-[10px] font-black uppercase tracking-widest">
                  <span className="text-gray-500">Status</span>
                  <span className={`px-2 py-1 rounded-lg ${getStatusColor(ticket.status)} bg-opacity-10 border border-current`}>
                    {ticket.status.replace('_', ' ')}
                  </span>
                </div>

                <div className="flex items-center justify-between text-[10px] font-black uppercase tracking-widest">
                  <span className="text-gray-500">Priority</span>
                  <span className={`px-2 py-1 rounded-lg ${getPriorityColor(ticket.priority)} bg-opacity-10 border border-current`}>
                    {ticket.priority}
                  </span>
                </div>

                <div className="pt-4 border-t border-white/5 space-y-1">
                    <p className="text-[10px] text-gray-500 font-black uppercase tracking-widest">
                    Reference <span className="text-white ml-2 font-mono">{ticket.id.substring(0, 8).toUpperCase()}</span>
                    </p>
                    <p className="text-[10px] text-gray-500 font-black uppercase tracking-widest">
                    Logged <span className="text-white ml-2">{new Date(ticket.created_at).toLocaleDateString()}</span>
                    </p>
                </div>
              </div>

              <Link href={`/agent/${ticket.id}`} passHref>
                <button className="w-full px-6 py-4 bg-[#c9a84c] hover:bg-[#b3943d] rounded-xl text-white font-black uppercase tracking-[0.2em] text-xs transition-all transform active:scale-95 shadow-xl shadow-[#c9a84c]/10">
                  Manage Request
                </button>
              </Link>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
