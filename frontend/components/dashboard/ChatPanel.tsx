"use client";

import React, { useState } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import * as z from "zod";
import { motion, AnimatePresence } from "framer-motion";
import { ChatMessage, sendChatMessage } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { MessageSquareCode, Send, Terminal, Bot, User, ChevronRight, Loader2, X, Sparkles } from "lucide-react";
import { toast } from "sonner";

const chatSchema = z.object({
  question: z.string().min(2, "Question is too short").max(500, "Question max length is 500 characters"),
});

type ChatFormValues = z.infer<typeof chatSchema>;

interface ChatPanelProps {
  sheetId: string;
  initialHistory?: ChatMessage[];
  onClose?: () => void;
}

export function ChatPanel({ sheetId, initialHistory = [], onClose }: ChatPanelProps) {
  const [messages, setMessages] = useState<ChatMessage[]>(initialHistory);
  const [isLoading, setIsLoading] = useState(false);

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors },
  } = useForm<ChatFormValues>({
    resolver: zodResolver(chatSchema),
  });

  const onSubmit = async (values: ChatFormValues) => {
    const userMsg: ChatMessage = {
      role: "user",
      content: values.question,
    };

    setMessages((prev) => [...prev, userMsg]);
    setIsLoading(true);
    reset();

    try {
      const res = await sendChatMessage(sheetId, values.question);
      if (res.chat_history && res.chat_history.length > 0) {
        setMessages(res.chat_history);
      } else {
        const assistantMsg: ChatMessage = {
          role: "assistant",
          content: res.answer,
          generated_code: res.generated_code,
          result_data: res.result,
        };
        setMessages((prev) => [...prev, assistantMsg]);
      }
    } catch (err: any) {
      console.error(err);
      toast.error(err.message || "Failed to get answer from Q&A agent.");
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="flex flex-col h-full bg-white border border-slate-200/90 rounded-3xl shadow-2xl overflow-hidden backdrop-blur-md">
      {/* Header */}
      <div className="p-4 border-b border-slate-200 flex items-center justify-between bg-slate-50/80">
        <div className="flex items-center space-x-3">
          <div className="p-2 rounded-xl bg-indigo-600 text-white shadow-md shadow-indigo-600/20">
            <MessageSquareCode className="w-5 h-5" />
          </div>
          <div>
            <h3 className="font-bold text-slate-900 text-sm flex items-center space-x-1.5">
              <span>Q&A Assistant</span>
              <Sparkles className="w-3.5 h-3.5 text-amber-500" />
            </h3>
            <p className="text-xs text-slate-500 font-medium">Ask follow-up questions about this dataset</p>
          </div>
        </div>

        {onClose && (
          <Button
            size="icon"
            variant="ghost"
            onClick={onClose}
            className="h-8 w-8 text-slate-400 hover:text-slate-700 hover:bg-slate-200/60 rounded-lg"
          >
            <X className="w-4 h-4" />
          </Button>
        )}
      </div>

      {/* Messages Scroll Container */}
      <div className="flex-1 p-4 overflow-y-auto space-y-4 min-h-0 bg-slate-50/30">
        {messages.length === 0 ? (
          <div className="h-full flex flex-col items-center justify-center text-center p-6 text-slate-500 space-y-3">
            <div className="p-3 rounded-2xl bg-indigo-50 text-indigo-600 border border-indigo-100">
              <Bot className="w-8 h-8" />
            </div>
            <p className="text-sm font-semibold text-slate-700">How can I help analyze this data?</p>
            <div className="space-y-1.5 text-xs text-slate-500 max-w-xs">
              <p className="bg-white p-2 rounded-xl border border-slate-200/80 text-left font-medium text-slate-600">
                • "What is the average revenue?"
              </p>
              <p className="bg-white p-2 rounded-xl border border-slate-200/80 text-left font-medium text-slate-600">
                • "Show top 5 performers by sales"
              </p>
              <p className="bg-white p-2 rounded-xl border border-slate-200/80 text-left font-medium text-slate-600">
                • "Break down attendance by grade"
              </p>
            </div>
          </div>
        ) : (
          <AnimatePresence initial={false}>
            {messages.map((msg, idx) => (
              <motion.div
                key={idx}
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, y: -10 }}
                transition={{ duration: 0.25 }}
                className={`flex gap-2.5 ${msg.role === "user" ? "justify-end" : "justify-start"}`}
              >
                {msg.role === "assistant" && (
                  <div className="w-7 h-7 rounded-full bg-indigo-600 text-white flex items-center justify-center flex-shrink-0 mt-0.5 shadow-sm">
                    <Bot className="w-3.5 h-3.5" />
                  </div>
                )}

                <div
                  className={`max-w-[85%] rounded-2xl p-3.5 space-y-2.5 ${
                    msg.role === "user"
                      ? "bg-indigo-600 text-white rounded-br-none shadow-md shadow-indigo-600/15"
                      : "bg-white text-slate-800 border border-slate-200/90 rounded-bl-none shadow-sm"
                  }`}
                >
                  <p className="text-xs sm:text-sm leading-relaxed whitespace-pre-wrap font-sans font-normal">{msg.content}</p>

                  {/* Generated Code Collapsible Details (STRICTLY NO ANIMATION) */}
                  {msg.generated_code && (
                    <details className="group border border-slate-200 rounded-xl bg-slate-50 overflow-hidden text-xs">
                      <summary className="cursor-pointer p-2 font-mono text-slate-600 hover:text-slate-900 flex items-center justify-between select-none bg-slate-100/70 font-medium">
                        <span className="flex items-center space-x-1.5 text-[11px]">
                          <Terminal className="w-3.5 h-3.5 text-indigo-600" />
                          <span>Inspect Pandas Code</span>
                        </span>
                        <ChevronRight className="w-3.5 h-3.5 transition-transform group-open:rotate-90 text-slate-400" />
                      </summary>
                      <div className="p-2.5 bg-slate-950 border-t border-slate-200">
                        <pre className="font-mono text-[11px] text-indigo-300 overflow-x-auto whitespace-pre p-2 rounded bg-slate-900">
                          {msg.generated_code}
                        </pre>
                      </div>
                    </details>
                  )}
                </div>

                {msg.role === "user" && (
                  <div className="w-7 h-7 rounded-full bg-slate-200 text-slate-700 flex items-center justify-center flex-shrink-0 mt-0.5">
                    <User className="w-3.5 h-3.5" />
                  </div>
                )}
              </motion.div>
            ))}
          </AnimatePresence>
        )}

        {isLoading && (
          <div className="flex items-center space-x-2 text-indigo-700 text-xs font-mono p-3 rounded-xl bg-indigo-50 border border-indigo-100 w-fit">
            <Loader2 className="w-4 h-4 animate-spin text-indigo-600" />
            <span>Running sandboxed pandas execution...</span>
          </div>
        )}
      </div>

      {/* Input Form */}
      <div className="p-3 border-t border-slate-200 bg-white">
        <form onSubmit={handleSubmit(onSubmit)} className="space-y-1.5">
          <div className="relative flex items-center">
            <input
              {...register("question")}
              placeholder="Ask a question..."
              disabled={isLoading}
              className="w-full bg-slate-50 border border-slate-200 rounded-xl px-3.5 py-2.5 text-xs sm:text-sm text-slate-900 placeholder-slate-400 focus:outline-none focus:border-indigo-500 focus:ring-1 focus:ring-indigo-500 pr-10 disabled:opacity-50"
            />
            <Button
              type="submit"
              size="icon"
              disabled={isLoading}
              className="absolute right-1 h-7 w-7 rounded-lg bg-indigo-600 hover:bg-indigo-700 text-white shadow-sm"
            >
              <Send className="w-3.5 h-3.5" />
            </Button>
          </div>
          {errors.question && (
            <p className="text-[11px] text-rose-500 px-1">{errors.question.message}</p>
          )}
        </form>
      </div>
    </div>
  );
}
