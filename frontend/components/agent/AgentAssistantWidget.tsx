"use client";

import { usePathname } from "next/navigation";
import {
  useEffect,
  useRef,
  useState,
  type FormEvent,
} from "react";

import { CloseIcon, SparkleGridIcon } from "@/components/ui/Icons";
import {
  agentService,
  type AgentStatusResponse,
} from "@/services";
import type { SourceEvidence } from "@/types";

interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  agentUsed?: string;
  citations?: SourceEvidence[];
  suggestedActions?: string[];
  isError?: boolean;
}

const QUICK_PROMPTS = [
  "Recommend scholarships for my profile",
  "Check my eligibility",
  "What documents am I missing?",
  "Show my application tasks and deadlines",
];

interface AgentAssistantWidgetProps {
  status: AgentStatusResponse | null;
  statusChecked: boolean;
  onRefreshStatus?: () => void;
}

export function AgentAssistantWidget({
  status,
  statusChecked,
  onRefreshStatus,
}: AgentAssistantWidgetProps) {
  const pathname = usePathname();
  const [open, setOpen] = useState(false);
  const [input, setInput] = useState("");
  const [sending, setSending] = useState(false);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const scrollRef = useRef<HTMLDivElement | null>(null);

  const isOnline = Boolean(status?.online);

  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [messages, sending, open]);

  useEffect(() => {
    if (!open) return;
    function handleKeyDown(event: KeyboardEvent) {
      if (event.key === "Escape") {
        setOpen(false);
      }
    }
    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [open]);

  function extractScholarshipIdFromPath(path: string): string | null {
    const match = /^\/scholarships\/([^/]+)$/.exec(path);
    if (!match) return null;
    const candidate = match[1];
    return candidate === "details" ? null : candidate;
  }

  async function sendMessage(text: string): Promise<void> {
    const trimmed = text.trim();
    if (!trimmed || sending) return;

    const userMsg: ChatMessage = {
      id: `user-${Date.now()}`,
      role: "user",
      content: trimmed,
    };
    setMessages((prev) => [...prev, userMsg]);
    setInput("");
    setSending(true);

    try {
      const response = await agentService.chat({
        message: trimmed,
        scholarship_id: extractScholarshipIdFromPath(pathname),
        current_route: pathname,
      });

      const assistantMsg: ChatMessage = {
        id: `agent-${Date.now()}`,
        role: "assistant",
        content: response.reply,
        agentUsed: response.agent_used,
        citations: response.citations,
        suggestedActions: response.suggested_actions,
      };
      setMessages((prev) => [...prev, assistantMsg]);
      if (!isOnline && onRefreshStatus) {
        onRefreshStatus();
      }
    } catch (err) {
      const errorMessage =
        err instanceof Error
          ? err.message
          : "Unable to reach the ScholarshipPilot AI backend.";
      setMessages((prev) => [
        ...prev,
        {
          id: `err-${Date.now()}`,
          role: "assistant",
          content: `Connection error: ${errorMessage}. Please verify the FastAPI backend is running.`,
          isError: true,
        },
      ]);
    } finally {
      setSending(false);
    }
  }

  function handleSubmit(event: FormEvent<HTMLFormElement>): void {
    event.preventDefault();
    void sendMessage(input);
  }

  return (
    <div className="fixed bottom-20 right-4 z-40 lg:bottom-6 lg:right-6">
      {/* Chat Panel */}
      {open ? (
        <section
          aria-label="ScholarshipPilot AI Assistant"
          className="mb-3 flex h-[min(540px,calc(100vh-9rem))] w-[min(400px,calc(100vw-2rem))] flex-col overflow-hidden rounded-2xl border border-ivory-200 bg-white shadow-obsidian"
        >
          {/* Header */}
          <div className="flex items-center justify-between gap-3 border-b border-obsidian-800 bg-obsidian-950 px-4 py-3.5 text-ivory-50">
            <div className="flex min-w-0 items-center gap-2.5">
              <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-violet-600 text-white shadow-subtle">
                <SparkleGridIcon className="h-4 w-4" />
              </span>
              <div className="min-w-0">
                <div className="truncate font-display text-sm font-semibold tracking-[-0.01em]">
                  {status?.agent_name ?? "ScholarshipPilot AI"}
                </div>
                <div className="flex items-center gap-1.5 text-[11px] text-ivory-200/70">
                  <span
                    className={`h-1.5 w-1.5 rounded-full ${
                      !statusChecked
                        ? "bg-champagne-300"
                        : isOnline
                          ? "bg-jade-400"
                          : "bg-red-400"
                    }`}
                    aria-hidden="true"
                  />
                  <span className="truncate">
                    {!statusChecked
                      ? "Checking connection..."
                      : isOnline
                        ? `Online · ${status?.scholarship_count ?? 0} scholarships`
                        : "Backend Offline"}
                  </span>
                </div>
              </div>
            </div>

            <button
              type="button"
              onClick={() => setOpen(false)}
              aria-label="Close AI assistant"
              className="flex h-8 w-8 items-center justify-center rounded-lg border border-white/10 text-ivory-200 transition-colors hover:bg-white/10"
            >
              <CloseIcon className="h-4 w-4" />
            </button>
          </div>

          {/* Messages Area */}
          <div
            ref={scrollRef}
            className="flex-1 space-y-3 overflow-y-auto bg-ivory-50/70 p-4"
          >
            {messages.length === 0 ? (
              <div className="space-y-3 rounded-xl border border-ivory-200/90 bg-white p-4 shadow-subtle">
                <p className="text-xs font-medium text-ink-950">
                  Ask ScholarshipPilot AI
                </p>
                <p className="text-xs leading-relaxed text-ink-500">
                  Connected to ProfileAgent, ScholarshipResearchAgent,
                  DocumentAgent, and ApplicationPlannerAgent using your saved
                  profile and source-grounded scholarship records.
                </p>
                <div className="flex flex-wrap gap-1.5 pt-1">
                  {QUICK_PROMPTS.map((prompt) => (
                    <button
                      key={prompt}
                      type="button"
                      onClick={() => void sendMessage(prompt)}
                      disabled={sending}
                      className="rounded-lg border border-violet-200 bg-violet-50/70 px-2.5 py-1.5 text-left text-[11px] font-medium text-violet-800 transition-colors hover:bg-violet-100 disabled:opacity-50"
                    >
                      {prompt}
                    </button>
                  ))}
                </div>
              </div>
            ) : (
              messages.map((msg) => (
                <div
                  key={msg.id}
                  className={`flex flex-col ${
                    msg.role === "user" ? "items-end" : "items-start"
                  }`}
                >
                  <div
                    className={`max-w-[88%] rounded-2xl px-3.5 py-2.5 text-xs leading-relaxed whitespace-pre-line ${
                      msg.role === "user"
                        ? "bg-obsidian-950 text-ivory-50"
                        : msg.isError
                          ? "border border-red-200 bg-red-50 text-red-800"
                          : "border border-ivory-200 bg-white text-ink-950 shadow-subtle"
                    }`}
                  >
                    {msg.agentUsed ? (
                      <div className="mb-1 flex items-center gap-1.5">
                        <span className="inline-block rounded bg-violet-100 px-1.5 py-0.5 font-mono text-[10px] font-medium text-violet-700">
                          {msg.agentUsed}
                        </span>
                      </div>
                    ) : null}

                    <div>{msg.content}</div>

                    {msg.citations && msg.citations.length > 0 ? (
                      <div className="mt-2.5 border-t border-ivory-200/80 pt-2">
                        <div className="mb-1 text-[10px] font-semibold uppercase tracking-wider text-ink-400">
                          Official Sources
                        </div>
                        <ul className="space-y-1">
                          {msg.citations.map((src) => (
                            <li key={src.source_url}>
                              <a
                                href={src.source_url}
                                target="_blank"
                                rel="noreferrer"
                                className="inline-flex items-center gap-1 text-[11px] font-medium text-jade-700 underline decoration-jade-300 underline-offset-2 hover:text-jade-900"
                              >
                                {src.source_title || src.source_url}
                              </a>
                            </li>
                          ))}
                        </ul>
                      </div>
                    ) : null}
                  </div>
                </div>
              ))
            )}

            {sending ? (
              <div className="flex items-start">
                <div className="rounded-2xl border border-ivory-200 bg-white px-3.5 py-2 text-xs text-ink-500 shadow-subtle">
                  Querying backend agents...
                </div>
              </div>
            ) : null}
          </div>

          {/* Input Bar */}
          <form
            onSubmit={handleSubmit}
            className="flex items-center gap-2 border-t border-ivory-200 bg-white p-3"
          >
            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Ask about scholarships, eligibility, tasks..."
              aria-label="Message ScholarshipPilot AI"
              disabled={sending}
              className="min-w-0 flex-1 rounded-xl border border-ivory-200 bg-ivory-50/60 px-3 py-2 text-xs text-ink-950 placeholder:text-ink-400 focus:border-violet-400 focus:outline-none focus:ring-2 focus:ring-violet-200"
            />
            <button
              type="submit"
              disabled={sending || input.trim().length === 0}
              className="shrink-0 rounded-xl bg-violet-600 px-3.5 py-2 text-xs font-medium text-white transition-colors hover:bg-violet-700 disabled:cursor-not-allowed disabled:opacity-50"
            >
              Send
            </button>
          </form>
        </section>
      ) : null}

      {/* Floating Purple AI Button */}
      <div className="flex justify-end">
        <button
          type="button"
          onClick={() => setOpen((prev) => !prev)}
          aria-expanded={open}
          aria-label="Toggle ScholarshipPilot AI Assistant"
          className="group relative flex h-13 items-center gap-2.5 rounded-full bg-violet-600 px-4 py-3 text-white shadow-obsidian transition-all duration-200 hover:bg-violet-700 focus:outline-none focus-visible:ring-2 focus-visible:ring-violet-400"
        >
          <SparkleGridIcon className="h-5 w-5 shrink-0" />
          <span className="hidden text-xs font-semibold tracking-wide sm:inline">
            AI Assistant
          </span>
          <span
            className={`h-2 w-2 rounded-full ${
              !statusChecked
                ? "bg-champagne-300"
                : isOnline
                  ? "bg-jade-400"
                  : "bg-red-300"
            }`}
            aria-hidden="true"
          />
        </button>
      </div>
    </div>
  );
}
