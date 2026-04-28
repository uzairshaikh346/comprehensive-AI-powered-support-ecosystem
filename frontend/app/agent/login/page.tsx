"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";

// Branding Colors
const COLORS = {
  navy: "#1e3a5f",
  gold: "#c9a84c",
};

const BuildingLogo = () => (
  <svg className="w-12 h-12" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
    <path d="M3 21H21" stroke={COLORS.gold} strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
    <path d="M5 21V7L13 3V21" stroke={COLORS.gold} strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
    <path d="M19 21V11L13 7" stroke={COLORS.gold} strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
    <path d="M9 9v2" stroke={COLORS.gold} strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
    <path d="M9 15v2" stroke={COLORS.gold} strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
  </svg>
);

export default function LoginPage() {
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const router = useRouter();

  const handleLogin = (e: React.FormEvent) => {
    e.preventDefault();
    
    const validUsername = process.env.NEXT_PUBLIC_AGENT_USERNAME;
    const validPassword = process.env.NEXT_PUBLIC_AGENT_PASSWORD;

    if (username === validUsername && password === validPassword) {
      sessionStorage.setItem("agent_authenticated", "true");
      router.push("/agent");
    } else {
      setError("Authentication failed. Invalid personnel credentials.");
    }
  };

  return (
    <div className="min-h-screen bg-[#0f172a] flex items-center justify-center p-4">
      <div className="max-w-md w-full">
        <div className="text-center mb-10">
            <div className="inline-flex items-center justify-center w-20 h-20 rounded-2xl bg-[#1e3a5f] shadow-2xl mb-6 border border-[#c9a84c]/30">
                <BuildingLogo />
            </div>
            <h1 className="text-3xl font-black text-white uppercase tracking-tighter">PropEase</h1>
            <p className="text-[#c9a84c] font-black uppercase tracking-[0.4em] text-[10px] mt-2">Agent Portal</p>
        </div>

        <div className="bg-[#1e3a5f] rounded-3xl shadow-2xl p-10 border border-[#c9a84c]/10 relative overflow-hidden">
          <div className="absolute top-0 left-0 w-full h-1 bg-gradient-to-r from-transparent via-[#c9a84c] to-transparent" />
          
          {error && (
            <div className="bg-red-900/20 border border-red-500/50 text-red-400 p-4 rounded-xl mb-8 text-[10px] font-black uppercase tracking-widest text-center">
              {error}
            </div>
          )}

          <form onSubmit={handleLogin} className="space-y-8">
            <div className="space-y-2">
              <label className="block text-[10px] font-black text-gray-400 uppercase tracking-[0.2em] ml-1">
                Personnel ID / Username
              </label>
              <input
                type="text"
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                className="w-full p-4 bg-[#0f172a] border border-[#c9a84c]/10 rounded-2xl text-white focus:ring-2 focus:ring-[#c9a84c] outline-none transition-all font-medium"
                placeholder="Agent ID"
                required
              />
            </div>
            <div className="space-y-2">
              <label className="block text-[10px] font-black text-gray-400 uppercase tracking-[0.2em] ml-1">
                Secure Password
              </label>
              <input
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="w-full p-4 bg-[#0f172a] border border-[#c9a84c]/10 rounded-2xl text-white focus:ring-2 focus:ring-[#c9a84c] outline-none transition-all font-medium"
                placeholder="••••••••"
                required
              />
            </div>
            <button
              type="submit"
              className="w-full py-5 bg-[#c9a84c] hover:bg-[#b3943d] text-white font-black uppercase tracking-[0.3em] rounded-2xl transition-all shadow-xl shadow-[#c9a84c]/10 active:scale-95 text-xs"
            >
              Authorize Access
            </button>
          </form>
        </div>
        
        <p className="text-center mt-10 text-[10px] font-bold text-gray-600 uppercase tracking-[0.2em]">
          Secure Terminal • PropEase Internal Network
        </p>
      </div>
    </div>
  );
}
