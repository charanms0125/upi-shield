import React, { useEffect, useRef, useState } from 'react';
import { AlertCircle, Bot, Globe, Send, ShieldCheck, User } from 'lucide-react';
import { assistantApi, getApiErrorMessage } from '../services/api';

interface ChatTurn {
  role: 'user' | 'assistant';
  content: string;
  mode?: string;
  provider_label?: string;
  timestamp: string;
}

const PROMPTS: Record<'en' | 'hi' | 'kn', string[]> = {
  en: [
    'How do fake QR refund scams work?',
    'I accidentally lost money — what should I do right now?',
    'How can I spot a fake KYC SMS?',
  ],
  hi: [
    'फर्जी QR रिफंड स्कैम कैसे काम करता है?',
    'मेरे पैसे कट गए हैं, अब तुरंत क्या करूं?',
    'फर्जी KYC SMS की पहचान कैसे करें?',
  ],
  kn: [
    'ನಕಲಿ QR ರೀಫಂಡ್ ವಂಚನೆ ಹೇಗೆ ನಡೆಯುತ್ತದೆ?',
    'ನಾನು ಹಣ ಕಳೆದುಕೊಂಡೆ, ತಕ್ಷಣ ಏನು ಮಾಡಬೇಕು?',
    'ನಕಲಿ KYC SMS ಅನ್ನು ಹೇಗೆ ಗುರುತಿಸುವುದು?',
  ],
};

export const AssistantPage: React.FC = () => {
  const [language, setLanguage] = useState<'en' | 'hi' | 'kn'>('en');
  const [statusInfo, setStatusInfo] = useState<{ llm_configured: boolean; provider: string; note: string } | null>(null);
  const [messages, setMessages] = useState<ChatTurn[]>([
    {
      role: 'assistant',
      content:
        'Hello! I am the UPI SHIELD Security Assistant. Ask me about UPI fraud tactics, payment safety, QR scams, or 1930 emergency steps in English, Hindi, or Kannada.\n\nI will NEVER ask for your UPI PIN, OTP, password, or bank details.',
      timestamp: new Date().toISOString(),
    },
  ]);
  const [input, setInput] = useState('');
  const [sending, setSending] = useState(false);
  const [error, setError] = useState('');
  const endRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    assistantApi.getStatus().then(setStatusInfo).catch(() => setStatusInfo(null));
  }, []);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const sendMessage = async (textToSend?: string) => {
    const text = (textToSend ?? input).trim();
    if (!text || sending) return;
    setError('');
    setInput('');
    const userTurn: ChatTurn = { role: 'user', content: text, timestamp: new Date().toISOString() };
    const nextHistory = [...messages, userTurn];
    setMessages(nextHistory);
    setSending(true);
    try {
      const res = await assistantApi.chat({
        message: text,
        language,
        history: nextHistory.slice(-6).map((m) => ({ role: m.role, content: m.content })),
      });
      setMessages((prev) => [
        ...prev,
        {
          role: 'assistant',
          content: res.reply,
          mode: res.mode,
          provider_label: res.provider_label,
          timestamp: res.timestamp,
        },
      ]);
    } catch (err) {
      setError(getApiErrorMessage(err));
    } finally {
      setSending(false);
    }
  };

  return (
    <div className="space-y-5 animate-fade-in max-w-5xl mx-auto">
      <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4">
        <div className="space-y-1.5">
          <div className="inline-flex items-center gap-1.5 text-xs font-mono uppercase text-sky-400 tracking-wider">
            <Bot className="w-3.5 h-3.5" />
            <span>AI Security Assistant</span>
          </div>
          <h1 className="text-2xl sm:text-3xl font-extrabold text-white tracking-tight">
            Multilingual UPI Safety Advisor
          </h1>
          <p className="text-xs sm:text-sm text-slate-400">
            Backend-secured LLM proxy supporting English, Kannada (ಕನ್ನಡ), and Hindi (हिंदी). API keys are never sent to the browser.
          </p>
        </div>

        <div className="flex items-center gap-2 shrink-0">
          <Globe className="w-4 h-4 text-sky-400" />
          <label htmlFor="assist-lang" className="sr-only">Response Language</label>
          <select
            id="assist-lang"
            value={language}
            onChange={(e) => setLanguage(e.target.value as 'en' | 'hi' | 'kn')}
            className="fintech-input py-2 w-auto text-xs"
          >
            <option value="en">English</option>
            <option value="hi">Hindi (हिंदी)</option>
            <option value="kn">Kannada (ಕನ್ನಡ)</option>
          </select>
        </div>
      </div>

      {/* Status + Guardrail Banners */}
      <div className="flex flex-col sm:flex-row gap-3 text-xs">
        <div className="flex-1 p-3 rounded-xl bg-emerald-950/25 border border-emerald-500/30 text-emerald-200 flex items-center gap-2">
          <ShieldCheck className="w-4 h-4 text-emerald-400 shrink-0" />
          <span>Never share your UPI PIN, OTP, CVV, or banking password here or with anyone else.</span>
        </div>
        {statusInfo && (
          <div className={`p-3 rounded-xl border text-[11px] font-mono ${
            statusInfo.llm_configured
              ? 'bg-blue-950/35 border-sky-500/30 text-sky-200'
              : 'bg-amber-950/25 border-amber-500/30 text-amber-200'
          }`}>
            Mode: {statusInfo.llm_configured ? `LIVE LLM (${statusInfo.provider.toUpperCase()})` : 'KNOWLEDGE_BASE_FALLBACK'}
          </div>
        )}
      </div>

      {/* Quick Prompts */}
      <div className="flex flex-wrap gap-2">
        {PROMPTS[language].map((q) => (
          <button
            key={q}
            type="button"
            onClick={() => sendMessage(q)}
            disabled={sending}
            className="px-3 py-1.5 rounded-full bg-[#0D1B34] hover:bg-[#112344] border border-[#1B3158] hover:border-sky-400/40 text-xs text-slate-200 transition-colors"
          >
            {q}
          </button>
        ))}
      </div>

      {/* Chat Container */}
      <div className="cyber-card flex flex-col h-[520px] overflow-hidden">
        <div className="flex-1 overflow-y-auto p-4 sm:p-6 space-y-4">
          {messages.map((m, i) => (
            <div key={i} className={`flex items-start gap-3 ${m.role === 'user' ? 'flex-row-reverse' : ''}`}>
              <div
                className={`w-8 h-8 rounded-xl flex items-center justify-center shrink-0 ${
                  m.role === 'user'
                    ? 'bg-blue-600 text-white'
                    : 'bg-[#112344] border border-sky-500/30 text-sky-300'
                }`}
              >
                {m.role === 'user' ? <User className="w-4 h-4" /> : <Bot className="w-4 h-4" />}
              </div>
              <div
                className={`max-w-[82%] rounded-2xl px-4 py-3 text-xs sm:text-sm leading-relaxed whitespace-pre-wrap ${
                  m.role === 'user'
                    ? 'bg-blue-600 text-white'
                    : 'bg-[#091326] border border-[#1B3158] text-slate-200'
                }`}
              >
                {m.content}
                {m.provider_label && (
                  <div className="mt-2 pt-2 border-t border-[#1B3158] text-[10px] font-mono text-slate-400">
                    {m.provider_label}
                  </div>
                )}
              </div>
            </div>
          ))}
          {sending && (
            <div className="flex items-center gap-2 text-xs text-slate-400 font-mono">
              <div className="w-2 h-2 rounded-full bg-sky-400 animate-pulse" />
              <span>Preparing safety guidance...</span>
            </div>
          )}
          <div ref={endRef} />
        </div>

        {error && (
          <div className="mx-4 mb-2 p-2.5 rounded-xl bg-red-950/40 border border-red-500/35 text-xs text-red-200 flex items-center gap-2">
            <AlertCircle className="w-4 h-4 text-red-400 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        <form
          onSubmit={(e) => {
            e.preventDefault();
            sendMessage();
          }}
          className="p-3 sm:p-4 border-t border-[#1B3158] bg-[#091326] flex gap-2.5"
        >
          <label htmlFor="chat-input" className="sr-only">Ask a UPI security question</label>
          <input
            id="chat-input"
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Ask about UPI scams, QR safety, phishing links, or emergency steps..."
            maxLength={2000}
            className="fintech-input flex-1"
          />
          <button type="submit" disabled={sending || !input.trim()} className="cyber-button-primary px-5 shrink-0">
            <Send className="w-4 h-4" />
            <span className="hidden sm:inline">Send</span>
          </button>
        </form>
      </div>
    </div>
  );
};
