"use client";

import { useState, useRef, useEffect } from "react";

interface Message {
  role: "customer" | "agent" | string;
  content: string;
  sender?: string;
  direction?: "inbound" | "outbound";
  created_at: string;
}

interface ConversationResponse {
  conversation_id: string;
  status: string;
  messages: Message[];
}

type FormStatus = "idle" | "submitting" | "success" | "error";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

// Branding Colors
const COLORS = {
  navy: "#1e3a5f",
  gold: "#c9a84c",
  goldHover: "#b3943d",
};

const BuildingLogo = () => (
  <svg className="w-10 h-10" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
    <path d="M3 21H21" stroke={COLORS.gold} strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
    <path d="M5 21V7L13 3V21" stroke={COLORS.gold} strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
    <path d="M19 21V11L13 7" stroke={COLORS.gold} strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
    <path d="M9 9v2" stroke={COLORS.gold} strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
    <path d="M9 15v2" stroke={COLORS.gold} strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
  </svg>
);

export default function Home() {
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [subject, setSubject] = useState("");
  const [message, setMessage] = useState("");
  const [formStatus, setFormStatus] = useState<FormStatus>("idle");
  const [errorMessage, setErrorMessage] = useState("");
  const [conversationId, setConversationId] = useState<string | null>(null);
  const [messages, setMessages] = useState<Message[]>([]);
  const [hasResponse, setHasResponse] = useState(false);
  const [followUpMessage, setFollowUpMessage] = useState("");
  const [isFollowUpSubmitting, setIsFollowUpSubmitting] = useState(false);
  const [isReturningUser, setIsReturningUser] = useState(false);
  
  const pollRef = useRef<ReturnType<typeof setInterval> | null>(null);
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const processedMessageCount = useRef(0);

  // Load user details and active conversation from localStorage on mount
  useEffect(() => {
    const savedName = localStorage.getItem("user_name");
    const savedEmail = localStorage.getItem("user_email");
    const savedConvId = localStorage.getItem("conversation_id");

    if (savedName && savedEmail) {
      setName(savedName);
      setEmail(savedEmail);
      setIsReturningUser(true);

      if (savedConvId) {
        setConversationId(savedConvId);
        setFormStatus("success");
        resumeConversation(savedConvId);
      }
    }
  }, []);

  // Auto-scroll to bottom when messages change
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  // Cleanup poll on unmount
  useEffect(() => {
    return () => {
      if (pollRef.current) clearInterval(pollRef.current);
    };
  }, []);

  const resumeConversation = async (convId: string) => {
    try {
      const res = await fetch(`${API_URL}/conversation/${convId}`);
      if (!res.ok) throw new Error("Conversation not found");
      const data: ConversationResponse = await res.json();
      
      setMessages(data.messages);
      processedMessageCount.current = data.messages.length;
      
      const hasAgentMsg = data.messages.some(m => m.direction === "outbound" || m.role === "agent");
      if (hasAgentMsg) setHasResponse(true);
      
      startPolling(convId);
    } catch (err) {
      console.error("Failed to resume conversation:", err);
      localStorage.removeItem("conversation_id");
      setFormStatus("idle");
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setFormStatus("submitting");
    setErrorMessage("");
    setHasResponse(false);

    try {
      const res = await fetch(`${API_URL}/channel/web/message`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ name, email, message, subject: subject || null }),
      });

      if (!res.ok) {
        throw new Error(`Server error: ${res.status}`);
      }

      const data = await res.json();
      
      // Save details to localStorage
      localStorage.setItem("user_name", name);
      localStorage.setItem("user_email", email);
      localStorage.setItem("conversation_id", data.conversation_id);
      
      setConversationId(data.conversation_id);
      
      const initialMessage: Message = {
        role: "customer",
        direction: "inbound",
        content: message,
        created_at: new Date().toISOString(),
      };
      
      setMessages([initialMessage]);
      processedMessageCount.current = 1;
      setFormStatus("success");

      // Start continuous polling
      startPolling(data.conversation_id);
    } catch (err) {
      setFormStatus("error");
      setErrorMessage(err instanceof Error ? err.message : "Something went wrong");
    }
  };

  const handleFollowUpSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!followUpMessage.trim() || isFollowUpSubmitting || !conversationId) return;

    setIsFollowUpSubmitting(true);

    try {
      const res = await fetch(`${API_URL}/channel/web/message`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ 
          name, 
          email, 
          message: followUpMessage, 
          conversation_id: conversationId 
        }),
      });

      if (!res.ok) {
        throw new Error(`Server error: ${res.status}`);
      }

      // Fetch current messages
      const convRes = await fetch(`${API_URL}/conversation/${conversationId}`);
      const convData: ConversationResponse = await convRes.json();
      
      setMessages(convData.messages);
      processedMessageCount.current = convData.messages.length;
      setFollowUpMessage("");
      setIsFollowUpSubmitting(false);
    } catch (err) {
      setIsFollowUpSubmitting(false);
      setErrorMessage(err instanceof Error ? err.message : "Something went wrong");
    }
  };

  const startPolling = (convId: string) => {
    if (pollRef.current) clearInterval(pollRef.current);
    
    pollRef.current = setInterval(async () => {
      try {
        const res = await fetch(`${API_URL}/conversation/${convId}`);
        if (!res.ok) return;

        const data: ConversationResponse = await res.json();

        if (data.messages.length > processedMessageCount.current) {
          setMessages(data.messages);
          processedMessageCount.current = data.messages.length;
          
          // Enable follow-up if at least one agent message exists
          const hasAgentMsg = data.messages.some(m => m.direction === "outbound" || m.role === "agent");
          if (hasAgentMsg) {
            setHasResponse(true);
          }
        }
      } catch {
        // Silently ignore poll errors
      }
    }, 3000);
  };

  const handleReset = () => {
    // Clear only conversation but keep user details for "Welcome back" next time
    localStorage.removeItem("conversation_id");
    
    setSubject("");
    setMessage("");
    setFollowUpMessage("");
    setFormStatus("idle");
    setConversationId(null);
    setMessages([]);
    setHasResponse(false);
    processedMessageCount.current = 0;
    if (pollRef.current) {
      clearInterval(pollRef.current);
      pollRef.current = null;
    }
  };

  const handleClearIdentity = () => {
    localStorage.clear();
    setName("");
    setEmail("");
    setIsReturningUser(false);
    handleReset();
  };

  if (formStatus === "success") {
    return (
      <main className="min-h-screen bg-[#f4f7f9] flex items-center justify-center p-4">
        <div className="w-full max-w-2xl">
          <div className="text-center mb-8">
            <div className="inline-flex items-center justify-center w-16 h-16 rounded-full bg-white shadow-sm mb-4 border border-[#c9a84c]/20">
              <BuildingLogo />
            </div>
            <h1 className="text-2xl font-black text-[#1e3a5f] uppercase tracking-tight">PropEase Concierge</h1>
            <p className="text-gray-500 mt-1">
              Ref: <span className="font-mono font-bold text-[#c9a84c]">{conversationId?.substring(0,8).toUpperCase()}</span>
            </p>
          </div>

          <div className="bg-white rounded-2xl shadow-2xl border border-gray-100 overflow-hidden flex flex-col h-[600px]">
            <div className="bg-[#1e3a5f] p-4 flex items-center justify-between">
                <div className="flex items-center gap-3">
                    <div className="w-2 h-2 bg-green-500 rounded-full animate-pulse" />
                    <span className="text-white text-xs font-bold uppercase tracking-widest">Active Consultation</span>
                </div>
                <div className="flex flex-col items-end">
                  <span className="text-[#c9a84c] text-[10px] font-black uppercase tracking-widest">Member: {name}</span>
                  <button onClick={handleReset} className="text-[8px] text-gray-400 hover:text-white uppercase tracking-tighter">New Consultation</button>
                </div>
            </div>

            <div className="flex-1 p-6 space-y-4 overflow-y-auto bg-gray-50/50">
              {messages.map((msg, i) => {
                const isCustomer = msg.direction === "inbound" || msg.role === "customer";
                const isAI = msg.sender === "ai";
                
                return (
                  <div key={i} className={`flex ${isCustomer ? "justify-start" : "justify-end"}`}>
                    <div className={`max-w-[85%] rounded-2xl px-4 py-3 shadow-sm ${
                      isCustomer 
                        ? "bg-white border border-gray-200 text-gray-800 rounded-bl-none" 
                        : isAI 
                          ? "bg-[#1e3a5f] text-white rounded-br-none border border-[#c9a84c]/30"
                          : "bg-[#c9a84c] text-white rounded-br-none"
                    }`}>
                      {!isCustomer && (
                        <div className="flex items-center gap-2 mb-1.5 border-b border-white/20 pb-1">
                          <span className="text-[10px] font-black uppercase tracking-wider">
                            {isAI ? "Smart Assistant" : "Property Manager"}
                          </span>
                        </div>
                      )}
                      <p className="text-sm whitespace-pre-wrap leading-relaxed font-medium">{msg.content}</p>
                      <div className={`text-[10px] mt-1 opacity-70 ${isCustomer ? "text-gray-500" : "text-white text-right font-mono"}`}>
                        {new Date(msg.created_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                      </div>
                    </div>
                  </div>
                );
              })}

              {!hasResponse && (
                <div className="flex justify-end">
                  <div className="bg-[#1e3a5f]/5 border border-[#1e3a5f]/10 rounded-2xl rounded-br-none px-4 py-3">
                    <div className="flex items-center gap-3">
                      <div className="flex space-x-1">
                        <div className="w-1.5 h-1.5 bg-[#c9a84c] rounded-full animate-bounce" style={{ animationDelay: "0ms" }} />
                        <div className="w-1.5 h-1.5 bg-[#c9a84c] rounded-full animate-bounce" style={{ animationDelay: "150ms" }} />
                        <div className="w-1.5 h-1.5 bg-[#c9a84c] rounded-full animate-bounce" style={{ animationDelay: "300ms" }} />
                      </div>
                      <span className="text-xs font-bold text-[#1e3a5f] uppercase tracking-tight">Reviewing details...</span>
                    </div>
                  </div>
                </div>
              )}
              <div ref={messagesEndRef} />
            </div>

            <div className="p-4 border-t border-gray-100 bg-white">
              <form onSubmit={handleFollowUpSubmit} className="flex gap-2">
                <input
                  type="text"
                  value={followUpMessage}
                  onChange={(e) => setFollowUpMessage(e.target.value)}
                  placeholder="Type your property query here..."
                  disabled={isFollowUpSubmitting}
                  className="flex-1 px-4 py-3 rounded-xl border border-gray-200 focus:ring-2 focus:ring-[#c9a84c] focus:border-transparent outline-none disabled:bg-gray-50 font-medium"
                />
                <button
                  type="submit"
                  disabled={isFollowUpSubmitting || !followUpMessage.trim()}
                  style={{ backgroundColor: COLORS.navy }}
                  className="hover:opacity-90 disabled:opacity-50 text-white px-8 rounded-xl font-black uppercase tracking-widest transition-all flex items-center justify-center min-w-[120px] text-xs"
                >
                  {isFollowUpSubmitting ? "Sending..." : "Send"}
                </button>
              </form>
            </div>
          </div>

          <div className="text-center mt-6">
            <button onClick={handleReset} className="text-xs font-bold text-gray-500 hover:text-[#1e3a5f] uppercase tracking-widest transition-colors">
              ← End Consultation
            </button>
          </div>
        </div>
      </main>
    );
  }

  return (
    <main className="min-h-screen bg-[#f4f7f9] flex items-center justify-center p-4">
      <div className="w-full max-w-xl">
        <div className="text-center mb-8">
          <div className="inline-flex items-center justify-center w-20 h-20 rounded-2xl bg-white shadow-xl mb-6 border border-[#c9a84c]/20 rotate-3">
            <BuildingLogo />
          </div>
          <h1 className="text-4xl font-black text-[#1e3a5f] uppercase tracking-tighter mb-2">PropEase</h1>
          <p className="text-[#c9a84c] font-bold uppercase tracking-[0.2em] text-xs">Smart support for tenants, landlords & buyers</p>
          
          {isReturningUser && (
            <div className="mt-6 flex flex-col items-center">
              <p className="text-gray-900 font-bold">Welcome back, {name}!</p>
              <button 
                onClick={handleClearIdentity}
                className="text-[10px] text-gray-500 hover:text-red-500 uppercase tracking-widest font-black mt-1 underline underline-offset-4"
              >
                Not you? Click here to sign out
              </button>
            </div>
          )}
        </div>

        <div className="bg-white rounded-3xl shadow-2xl border border-gray-100 p-10 relative overflow-hidden">
          <div className="absolute top-0 left-0 w-full h-1.5 bg-gradient-to-r from-[#1e3a5f] via-[#c9a84c] to-[#1e3a5f]" />
          
          {formStatus === "error" && (
            <div className="mb-6 bg-red-50 border border-red-100 text-red-700 rounded-xl px-4 py-3 text-xs font-bold uppercase tracking-tight">
              {errorMessage}
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-6">
            {!isReturningUser && (
              <div className="grid grid-cols-2 gap-4 animate-in fade-in duration-500">
                  <div>
                      <label htmlFor="name" className="block text-[10px] font-black text-gray-400 uppercase tracking-widest mb-2">Full Name</label>
                      <input id="name" type="text" required value={name} onChange={(e) => setName(e.target.value)} placeholder="John Doe" className="w-full px-4 py-3 rounded-xl border border-gray-200 focus:ring-2 focus:ring-[#c9a84c] outline-none font-medium transition-all" />
                  </div>
                  <div>
                      <label htmlFor="email" className="block text-[10px] font-black text-gray-400 uppercase tracking-widest mb-2">Email Address</label>
                      <input id="email" type="email" required value={email} onChange={(e) => setEmail(e.target.value)} placeholder="john@propease.com" className="w-full px-4 py-3 rounded-xl border border-gray-200 focus:ring-2 focus:ring-[#c9a84c] outline-none font-medium transition-all" />
                  </div>
              </div>
            )}
            
            <div>
              <label htmlFor="subject" className="block text-[10px] font-black text-gray-400 uppercase tracking-widest mb-2">Request Type</label>
              <select id="subject" value={subject} onChange={(e) => setSubject(e.target.value)} className="w-full px-4 py-3 rounded-xl border border-gray-200 focus:ring-2 focus:ring-[#c9a84c] outline-none font-medium transition-all appearance-none bg-white">
                <option value="">General Inquiry</option>
                <option value="Rent Payment Issue">Rent Payment Issue</option>
                <option value="Maintenance Request">Maintenance Request</option>
                <option value="Lease/Contract Query">Lease/Contract Query</option>
                <option value="Property Purchase">Property Purchase</option>
                <option value="Tenant Screening">Tenant Screening</option>
              </select>
            </div>
            <div>
              <label htmlFor="message" className="block text-[10px] font-black text-gray-400 uppercase tracking-widest mb-2">Description</label>
              <textarea id="message" required rows={4} value={message} onChange={(e) => setMessage(e.target.value)} placeholder="Describe your property issue..." className="w-full px-4 py-3 rounded-xl border border-gray-200 focus:ring-2 focus:ring-[#c9a84c] outline-none resize-none font-medium transition-all" />
            </div>

            <button type="submit" disabled={formStatus === "submitting"} style={{ backgroundColor: COLORS.navy }} className="w-full hover:opacity-90 disabled:opacity-50 text-white font-black uppercase tracking-[0.3em] py-4 rounded-xl transition-all flex items-center justify-center gap-3 text-sm shadow-xl shadow-[#1e3a5f]/20">
              {formStatus === "submitting" ? "Processing..." : "Start Consultation"}
            </button>
          </form>
        </div>
        
        <p className="text-center mt-8 text-[10px] font-bold text-gray-400 uppercase tracking-[0.2em]">
          © 2026 PropEase Management • Professional Property Solutions
        </p>
      </div>
    </main>
  );
}
