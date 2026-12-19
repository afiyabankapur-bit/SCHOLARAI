import React, { useEffect, useRef, useState } from 'react';
import { Bot, Send, X, Sparkles, ShieldCheck, Trash2, MessageSquare } from 'lucide-react';
import { chatbotAPI } from '../services/api';

const SUGGESTED_QUESTIONS = [
  'Which scholarships am I eligible for?',
  'What documents are required?',
  'What is the last date for top schemes?',
  'Why am I not eligible for some schemes?',
  'What does my document verification result mean?',
  'How can I correct my application?',
];

export default function ScholarBotWidget({
  embedded = false,
  shareProfileConsent = true,
  onToggleConsent,
  externalPrompt = '',
  onClearExternalPrompt,
  isOpenExternal,
  onCloseExternal,
}) {
  const [open, setOpen] = useState(embedded);
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [typing, setTyping] = useState(false);
  const bottomRef = useRef(null);

  const isVisible = embedded ? true : isOpenExternal !== undefined ? isOpenExternal : open;

  useEffect(() => {
    if (!isVisible) return;
    chatbotAPI
      .history()
      .then((res) => {
        if (Array.isArray(res?.messages) && res.messages.length > 0) {
          setMessages(res.messages);
        } else {
          setMessages([
            {
              id: 'welcome',
              sender: 'bot',
              text: 'Namaste! I am ScholarBot, your AI scholarship assistant. Ask me about your eligibility, required documents, deadlines, or document verification status.',
              source: 'verified-catalog',
              created_at: new Date().toISOString(),
            },
          ]);
        }
      })
      .catch(() => {
        setMessages([
          {
            id: 'welcome',
            sender: 'bot',
            text: 'Namaste! I am ScholarBot. Ask me about Indian scholarships, eligibility criteria, or document requirements.',
            source: 'verified-catalog',
          },
        ]);
      });
  }, [isVisible]);

  useEffect(() => {
    if (externalPrompt) {
      setOpen(true);
      handleSend(externalPrompt);
      onClearExternalPrompt?.();
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [externalPrompt]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, typing]);

  const handleSend = async (customText) => {
    const query = (customText ?? input).trim();
    if (!query || typing) return;

    const userMsg = {
      id: `u-${Date.now()}`,
      sender: 'user',
      text: query,
      created_at: new Date().toISOString(),
    };

    setMessages((prev) => [...prev, userMsg]);
    if (!customText) setInput('');
    setTyping(true);

    try {
      const res = await chatbotAPI.ask({
        message: query,
        use_profile_context: shareProfileConsent,
      });
      setMessages((prev) => [
        ...prev,
        {
          id: `b-${Date.now()}`,
          sender: 'bot',
          text: res.reply,
          source: res.provider || 'grounded',
          created_at: new Date().toISOString(),
        },
      ]);
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        {
          id: `err-${Date.now()}`,
          sender: 'bot',
          text: `I could not reach the ScholarBot service right now (${err.message}). Please ensure the FastAPI backend is running.`,
          source: 'error',
        },
      ]);
    } finally {
      setTyping(false);
    }
  };

  const handleClear = async () => {
    try {
      await chatbotAPI.clearHistory();
      setMessages([
        {
          id: 'welcome-new',
          sender: 'bot',
          text: 'Chat history cleared. How can I help with your scholarship applications today?',
        },
      ]);
    } catch {
      // ignore
    }
  };

  const chatBody = (
    <div
      className={`flex flex-col bg-[#F6F4EC] border border-[#46533D]/25 shadow-2xl overflow-hidden ${
        embedded ? 'rounded-3xl h-[640px]' : 'rounded-3xl w-[360px] sm:w-[410px] h-[540px]'
      }`}
    >
      {/* Header */}
      <div className="bg-[#183D2F] text-[#E9E5D8] px-5 py-4 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-2xl bg-[#E9E5D8] text-[#183D2F] flex items-center justify-center">
            <Bot className="w-5 h-5" />
          </div>
          <div>
            <div className="flex items-center gap-1.5">
              <h3 className="font-bold text-sm">ScholarBot</h3>
              <span className="px-2 py-0.5 rounded-full text-[10px] font-bold bg-[#46533D] text-[#E9E5D8]">
                Gemini + Verified DB
              </span>
            </div>
            <p className="text-[11px] text-[#E9E5D8]/75">
              Profile context: {shareProfileConsent ? 'Authorized' : 'Catalog Only'}
            </p>
          </div>
        </div>
        <div className="flex items-center gap-1">
          <button
            type="button"
            onClick={handleClear}
            title="Clear Chat History"
            className="p-2 rounded-xl hover:bg-[#46533D] text-[#E9E5D8]/80"
          >
            <Trash2 className="w-4 h-4" />
          </button>
          {!embedded && (
            <button
              type="button"
              onClick={() => {
                setOpen(false);
                onCloseExternal?.();
              }}
              className="p-2 rounded-xl hover:bg-[#46533D] text-[#E9E5D8]"
              aria-label="Close ScholarBot"
            >
              <X className="w-4 h-4" />
            </button>
          )}
        </div>
      </div>

      {/* Consent Banner */}
      <div className="px-4 py-2 bg-[#E9E5D8]/85 border-b border-[#46533D]/15 flex items-center justify-between text-[11px]">
        <span className="inline-flex items-center gap-1.5 text-[#183D2F] font-medium">
          <ShieldCheck className="w-3.5 h-3.5 text-[#46533D]" />
          Allow ScholarBot to read my student profile
        </span>
        {onToggleConsent && (
          <button
            type="button"
            onClick={() => onToggleConsent(!shareProfileConsent)}
            className={`px-2.5 py-0.5 rounded-full font-bold transition-colors ${
              shareProfileConsent
                ? 'bg-[#183D2F] text-[#E9E5D8]'
                : 'bg-white text-[#46533D] border border-[#46533D]/30'
            }`}
          >
            {shareProfileConsent ? 'Allowed' : 'Off'}
          </button>
        )}
      </div>

      {/* Messages */}
      <div className="flex-1 overflow-y-auto p-4 space-y-3">
        {messages.map((m) => (
          <div
            key={m.id}
            className={`flex ${m.sender === 'user' ? 'justify-end' : 'justify-start'}`}
          >
            <div
              className={`max-w-[85%] rounded-2xl px-4 py-2.5 text-xs sm:text-[13px] leading-relaxed whitespace-pre-line ${
                m.sender === 'user'
                  ? 'bg-[#183D2F] text-[#E9E5D8] rounded-br-sm'
                  : 'bg-white text-[#183D2F] border border-[#46533D]/15 rounded-bl-sm shadow-xs'
              }`}
            >
              {m.text}
              {m.source && m.sender === 'bot' && (
                <p className="mt-1.5 text-[10px] font-semibold text-[#46533D]/70 flex items-center gap-1">
                  <Sparkles className="w-2.5 h-2.5" />
                  {m.source === 'gemini'
                    ? 'Google Gemini API · Grounded in verified data'
                    : 'Verified Scholarship Knowledge Engine'}
                </p>
              )}
            </div>
          </div>
        ))}

        {typing && (
          <div className="flex justify-start">
            <div className="bg-white border border-[#46533D]/15 rounded-2xl rounded-bl-sm px-4 py-2.5 text-xs text-[#46533D] flex items-center gap-1.5">
              <span className="w-1.5 h-1.5 rounded-full bg-[#183D2F] animate-bounce" />
              <span className="w-1.5 h-1.5 rounded-full bg-[#183D2F] animate-bounce [animation-delay:0.15s]" />
              <span className="w-1.5 h-1.5 rounded-full bg-[#183D2F] animate-bounce [animation-delay:0.3s]" />
              <span className="ml-1 font-medium">ScholarBot is thinking...</span>
            </div>
          </div>
        )}
        <div ref={bottomRef} />
      </div>

      {/* Suggested Questions */}
      <div className="px-4 py-2 bg-[#E9E5D8]/50 border-t border-[#46533D]/10 flex gap-1.5 overflow-x-auto">
        {SUGGESTED_QUESTIONS.map((q, idx) => (
          <button
            key={idx}
            type="button"
            onClick={() => handleSend(q)}
            className="shrink-0 px-2.5 py-1 rounded-full bg-white hover:bg-[#183D2F] hover:text-[#E9E5D8] text-[#183D2F] border border-[#46533D]/20 text-[11px] font-semibold transition-colors"
          >
            {q}
          </button>
        ))}
      </div>

      {/* Input */}
      <form
        onSubmit={(e) => {
          e.preventDefault();
          handleSend();
        }}
        className="p-3 bg-white border-t border-[#46533D]/15 flex items-center gap-2"
      >
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Ask about eligibility, documents, deadlines..."
          className="flex-1 px-3.5 py-2 rounded-xl bg-[#F6F4EC] border border-[#46533D]/20 text-xs sm:text-sm focus:outline-none focus:ring-2 focus:ring-[#183D2F]"
        />
        <button
          type="submit"
          disabled={!input.trim() || typing}
          className="p-2.5 rounded-xl bg-[#183D2F] text-[#E9E5D8] hover:bg-[#46533D] disabled:opacity-50 transition-colors"
          aria-label="Send message"
        >
          <Send className="w-4 h-4" />
        </button>
      </form>
    </div>
  );

  if (embedded) return chatBody;

  return (
    <div className="fixed bottom-5 right-5 z-50">
      {isVisible ? (
        chatBody
      ) : (
        <button
          type="button"
          onClick={() => setOpen(true)}
          className="group flex items-center gap-2.5 px-4 py-3 rounded-full bg-[#183D2F] text-[#E9E5D8] shadow-2xl hover:bg-[#46533D] transition-all border border-[#E9E5D8]/20"
        >
          <MessageSquare className="w-5 h-5" />
          <span className="text-sm font-bold">Ask ScholarBot</span>
        </button>
      )}
    </div>
  );
}
