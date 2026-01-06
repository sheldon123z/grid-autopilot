// ============================================
// Grid AutoPilot - ISDP LLM Assistant
// ============================================

import { useState, useRef, useEffect, useCallback } from "react";
import { motion, AnimatePresence } from "framer-motion";
import {
  Bot,
  User,
  Send,
  Loader2,
  Sparkles,
  Copy,
  Check,
  RefreshCw,
  Trash2,
  Settings,
  FileText,
  Zap,
  Calendar,
  Search,
  AlertTriangle,
  ChevronDown,
  Plus,
  MessageSquare,
  History,
} from "lucide-react";
import { llmApi } from "../../api/client";
import { useAppStore } from "../../stores";
import type { ChatMessage, LLMTemplate } from "../../types";

// ============================================
// Template Categories
// ============================================

const templateCategories = {
  diagnosis: {
    label: "Diagnosis",
    labelZh: "故障诊断",
    icon: AlertTriangle,
    color: "text-grid-fcds",
    bgColor: "bg-grid-fcds/10",
  },
  scheduling: {
    label: "Scheduling",
    labelZh: "调度计划",
    icon: Calendar,
    color: "text-grid-isdp",
    bgColor: "bg-grid-isdp/10",
  },
  ticket: {
    label: "Ticket",
    labelZh: "票据生成",
    icon: FileText,
    color: "text-grid-gmcp",
    bgColor: "bg-grid-gmcp/10",
  },
  general: {
    label: "General",
    labelZh: "通用问答",
    icon: MessageSquare,
    color: "text-grid-accent",
    bgColor: "bg-grid-accent/10",
  },
};

// Mock templates
const mockTemplates: LLMTemplate[] = [
  {
    name: "fault_diagnosis",
    description: "故障诊断分析模板",
    template: "根据以下告警信息，分析可能的故障原因和处置建议：\n{alarm_info}",
    variables: ["alarm_info"],
    category: "diagnosis",
  },
  {
    name: "scheduling_plan",
    description: "调度计划生成模板",
    template: "生成以下设备的检修调度计划：\n设备：{equipment}\n时间范围：{time_range}\n约束条件：{constraints}",
    variables: ["equipment", "time_range", "constraints"],
    category: "scheduling",
  },
  {
    name: "work_ticket",
    description: "工作票据生成模板",
    template: "生成{ticket_type}工作票，作业内容：{work_content}，涉及设备：{equipment}",
    variables: ["ticket_type", "work_content", "equipment"],
    category: "ticket",
  },
  {
    name: "knowledge_qa",
    description: "知识库问答模板",
    template: "请回答关于电网运行的以下问题：{question}",
    variables: ["question"],
    category: "general",
  },
];

// ============================================
// Animation Variants
// ============================================

const messageVariants = {
  hidden: { opacity: 0, y: 10 },
  visible: { opacity: 1, y: 0 },
};

// ============================================
// Message Component
// ============================================

interface MessageProps {
  message: ChatMessage;
  onCopy: (content: string) => void;
  onRetry?: () => void;
}

function Message({ message, onCopy, onRetry }: MessageProps) {
  const [copied, setCopied] = useState(false);
  const { language } = useAppStore();

  const handleCopy = () => {
    onCopy(message.content);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  const isUser = message.role === "user";
  const isSystem = message.role === "system";

  if (isSystem) return null;

  return (
    <motion.div
      variants={messageVariants}
      initial="hidden"
      animate="visible"
      className={`flex gap-4 ${isUser ? "flex-row-reverse" : ""}`}
    >
      {/* Avatar */}
      <div
        className={`
          flex-shrink-0 w-9 h-9 rounded-xl flex items-center justify-center
          ${isUser ? "bg-grid-accent/20 text-grid-accent" : "bg-grid-isdp/20 text-grid-isdp"}
        `}
      >
        {isUser ? <User className="w-5 h-5" /> : <Bot className="w-5 h-5" />}
      </div>

      {/* Content */}
      <div className={`flex-1 max-w-[75%] ${isUser ? "text-right" : ""}`}>
        <div
          className={`
            inline-block px-4 py-3 rounded-2xl text-sm
            ${isUser ? "bg-grid-accent/15 text-grid-text rounded-tr-md" : "bg-grid-panel text-grid-text rounded-tl-md"}
          `}
        >
          <p className="whitespace-pre-wrap break-words">{message.content}</p>
        </div>

        {/* Actions */}
        {!isUser && (
          <div className="flex items-center gap-2 mt-2">
            <button
              onClick={handleCopy}
              className="p-1.5 rounded-lg text-grid-muted hover:text-grid-text hover:bg-grid-panel transition-colors"
              title={language === "zh" ? "复制" : "Copy"}
            >
              {copied ? <Check className="w-3.5 h-3.5 text-grid-success" /> : <Copy className="w-3.5 h-3.5" />}
            </button>
            {onRetry && (
              <button
                onClick={onRetry}
                className="p-1.5 rounded-lg text-grid-muted hover:text-grid-text hover:bg-grid-panel transition-colors"
                title={language === "zh" ? "重试" : "Retry"}
              >
                <RefreshCw className="w-3.5 h-3.5" />
              </button>
            )}
          </div>
        )}

        {/* Timestamp */}
        {message.timestamp && (
          <p className={`text-2xs text-grid-dim mt-1 ${isUser ? "text-right" : ""}`}>
            {new Date(message.timestamp).toLocaleTimeString()}
          </p>
        )}
      </div>
    </motion.div>
  );
}

// ============================================
// Template Selector
// ============================================

interface TemplateSelectorProps {
  templates: LLMTemplate[];
  onSelect: (template: LLMTemplate) => void;
}

function TemplateSelector({ templates, onSelect }: TemplateSelectorProps) {
  const { language } = useAppStore();
  const [selectedCategory, setSelectedCategory] = useState<string | null>(null);

  const filteredTemplates = selectedCategory
    ? templates.filter((t) => t.category === selectedCategory)
    : templates;

  return (
    <div className="space-y-4">
      {/* Category Tabs */}
      <div className="flex items-center gap-2 flex-wrap">
        <button
          onClick={() => setSelectedCategory(null)}
          className={`
            px-3 py-1.5 text-sm rounded-lg transition-colors
            ${!selectedCategory ? "bg-grid-accent/15 text-grid-accent" : "text-grid-muted hover:text-grid-text hover:bg-grid-panel"}
          `}
        >
          {language === "zh" ? "全部" : "All"}
        </button>
        {Object.entries(templateCategories).map(([key, config]) => {
          const Icon = config.icon;
          return (
            <button
              key={key}
              onClick={() => setSelectedCategory(key)}
              className={`
                flex items-center gap-1.5 px-3 py-1.5 text-sm rounded-lg transition-colors
                ${selectedCategory === key ? `${config.bgColor} ${config.color}` : "text-grid-muted hover:text-grid-text hover:bg-grid-panel"}
              `}
            >
              <Icon className="w-3.5 h-3.5" />
              {language === "zh" ? config.labelZh : config.label}
            </button>
          );
        })}
      </div>

      {/* Template Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
        {filteredTemplates.map((template) => {
          const category = templateCategories[template.category as keyof typeof templateCategories];
          const Icon = category?.icon || MessageSquare;

          return (
            <button
              key={template.name}
              onClick={() => onSelect(template)}
              className="
                text-left p-4 rounded-xl bg-grid-panel border border-grid-border
                hover:border-grid-border-bright hover:bg-grid-elevated
                transition-all group
              "
            >
              <div className="flex items-start gap-3">
                <div className={`p-2 rounded-lg ${category?.bgColor || "bg-grid-panel"}`}>
                  <Icon className={`w-4 h-4 ${category?.color || "text-grid-muted"}`} />
                </div>
                <div className="flex-1 min-w-0">
                  <h4 className="text-sm font-medium text-grid-text group-hover:text-grid-accent transition-colors">
                    {template.name.replace(/_/g, " ")}
                  </h4>
                  <p className="text-xs text-grid-muted mt-1 truncate">{template.description}</p>
                  <div className="flex items-center gap-1 mt-2">
                    {template.variables.slice(0, 3).map((v) => (
                      <span key={v} className="px-1.5 py-0.5 text-2xs bg-grid-bg rounded text-grid-dim">
                        {v}
                      </span>
                    ))}
                  </div>
                </div>
              </div>
            </button>
          );
        })}
      </div>
    </div>
  );
}

// ============================================
// LLM Assistant Page
// ============================================

export function LLMAssistant() {
  const { language } = useAppStore();

  // State
  const [messages, setMessages] = useState<ChatMessage[]>([
    {
      role: "assistant",
      content: language === "zh"
        ? "您好！我是 Grid AutoPilot AI 助手，基于 Qwen2.5-72B 大模型。我可以帮助您进行故障诊断、调度计划编排、票据生成等工作。请问有什么可以帮助您的？"
        : "Hello! I'm the Grid AutoPilot AI assistant, powered by Qwen2.5-72B. I can help you with fault diagnosis, scheduling plans, ticket generation, and more. How can I assist you today?",
      timestamp: new Date().toISOString(),
    },
  ]);
  const [input, setInput] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [showTemplates, setShowTemplates] = useState(false);
  const [templates, setTemplates] = useState<LLMTemplate[]>(mockTemplates);

  // Refs
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLTextAreaElement>(null);

  // Auto scroll to bottom
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  // Fetch templates on mount
  useEffect(() => {
    const fetchTemplates = async () => {
      try {
        const templates = await llmApi.listTemplates();
        setTemplates(templates);
      } catch (error) {
        // Use mock templates
      }
    };
    fetchTemplates();
  }, []);

  // Send message
  const handleSend = useCallback(async () => {
    if (!input.trim() || isLoading) return;

    const userMessage: ChatMessage = {
      role: "user",
      content: input.trim(),
      timestamp: new Date().toISOString(),
    };

    setMessages((prev) => [...prev, userMessage]);
    setInput("");
    setIsLoading(true);

    try {
      // Simulate streaming response
      const response = await llmApi.chat({
        messages: [...messages, userMessage],
        stream: false,
      });

      const assistantMessage: ChatMessage = {
        role: "assistant",
        content: response.choices[0].message.content,
        timestamp: new Date().toISOString(),
      };

      setMessages((prev) => [...prev, assistantMessage]);
    } catch (error) {
      // Add error message
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          content: language === "zh"
            ? "抱歉，处理您的请求时出现错误。请稍后再试。"
            : "Sorry, an error occurred while processing your request. Please try again later.",
          timestamp: new Date().toISOString(),
        },
      ]);
    } finally {
      setIsLoading(false);
    }
  }, [input, isLoading, messages, language]);

  // Handle template selection
  const handleTemplateSelect = useCallback((template: LLMTemplate) => {
    setInput(template.template);
    setShowTemplates(false);
    inputRef.current?.focus();
  }, []);

  // Copy to clipboard
  const handleCopy = useCallback((content: string) => {
    navigator.clipboard.writeText(content);
  }, []);

  // Clear chat
  const handleClear = useCallback(() => {
    setMessages([
      {
        role: "assistant",
        content: language === "zh"
          ? "聊天已清空。有什么可以帮助您的？"
          : "Chat cleared. How can I help you?",
        timestamp: new Date().toISOString(),
      },
    ]);
  }, [language]);

  // Handle key press
  const handleKeyPress = (e: React.KeyboardEvent) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  return (
    <div className="flex h-[calc(100vh-180px)] gap-6">
      {/* Main Chat Area */}
      <div className="flex-1 flex flex-col panel overflow-hidden">
        {/* Chat Header */}
        <div className="flex items-center justify-between p-4 border-b border-grid-border">
          <div className="flex items-center gap-3">
            <div className="p-2 rounded-xl bg-grid-isdp/20">
              <Bot className="w-5 h-5 text-grid-isdp" />
            </div>
            <div>
              <h2 className="font-medium text-grid-text">
                {language === "zh" ? "AI 调度助手" : "AI Scheduling Assistant"}
              </h2>
              <p className="text-xs text-grid-muted">Powered by Qwen2.5-72B</p>
            </div>
          </div>

          <div className="flex items-center gap-2">
            <button
              onClick={() => setShowTemplates(!showTemplates)}
              className={`
                flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-sm transition-colors
                ${showTemplates ? "bg-grid-accent/15 text-grid-accent" : "text-grid-muted hover:text-grid-text hover:bg-grid-panel"}
              `}
            >
              <FileText className="w-4 h-4" />
              {language === "zh" ? "模板" : "Templates"}
            </button>
            <button
              onClick={handleClear}
              className="p-2 rounded-lg text-grid-muted hover:text-grid-text hover:bg-grid-panel transition-colors"
              title={language === "zh" ? "清空聊天" : "Clear chat"}
            >
              <Trash2 className="w-4 h-4" />
            </button>
          </div>
        </div>

        {/* Messages */}
        <div className="flex-1 overflow-y-auto p-4 space-y-4">
          <AnimatePresence>
            {messages.filter((m) => m.role !== "system").map((message, index) => (
              <Message
                key={index}
                message={message}
                onCopy={handleCopy}
                onRetry={message.role === "assistant" ? () => {} : undefined}
              />
            ))}
          </AnimatePresence>

          {/* Loading indicator */}
          {isLoading && (
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              className="flex items-center gap-3"
            >
              <div className="w-9 h-9 rounded-xl bg-grid-isdp/20 flex items-center justify-center">
                <Bot className="w-5 h-5 text-grid-isdp" />
              </div>
              <div className="flex items-center gap-2 px-4 py-3 rounded-2xl rounded-tl-md bg-grid-panel">
                <Loader2 className="w-4 h-4 text-grid-isdp animate-spin" />
                <span className="text-sm text-grid-muted">
                  {language === "zh" ? "思考中..." : "Thinking..."}
                </span>
              </div>
            </motion.div>
          )}

          <div ref={messagesEndRef} />
        </div>

        {/* Input Area */}
        <div className="p-4 border-t border-grid-border">
          <div className="flex items-end gap-3">
            <div className="flex-1 relative">
              <textarea
                ref={inputRef}
                value={input}
                onChange={(e) => setInput(e.target.value)}
                onKeyDown={handleKeyPress}
                placeholder={language === "zh" ? "输入您的问题..." : "Type your message..."}
                className="
                  w-full px-4 py-3 pr-12 bg-grid-panel border border-grid-border rounded-xl
                  text-grid-text placeholder-grid-muted resize-none
                  focus:outline-none focus:border-grid-accent focus:ring-1 focus:ring-grid-accent/50
                  transition-colors
                "
                rows={2}
              />
              <button
                onClick={handleSend}
                disabled={!input.trim() || isLoading}
                className={`
                  absolute right-3 bottom-3 p-2 rounded-lg transition-colors
                  ${input.trim() && !isLoading
                    ? "bg-grid-accent text-grid-bg hover:bg-grid-accent-bright"
                    : "bg-grid-panel text-grid-muted cursor-not-allowed"}
                `}
              >
                <Send className="w-4 h-4" />
              </button>
            </div>
          </div>
          <p className="text-2xs text-grid-dim mt-2 text-center">
            {language === "zh"
              ? "AI 响应仅供参考，关键决策请进行人工验证"
              : "AI responses are for reference only. Please verify critical decisions manually."}
          </p>
        </div>
      </div>

      {/* Template Panel */}
      <AnimatePresence>
        {showTemplates && (
          <motion.div
            initial={{ opacity: 0, x: 20 }}
            animate={{ opacity: 1, x: 0 }}
            exit={{ opacity: 0, x: 20 }}
            className="w-96 panel p-4 overflow-y-auto"
          >
            <div className="flex items-center justify-between mb-4">
              <h3 className="font-medium text-grid-text">
                {language === "zh" ? "提示词模板" : "Prompt Templates"}
              </h3>
              <button
                onClick={() => setShowTemplates(false)}
                className="p-1 rounded text-grid-muted hover:text-grid-text"
              >
                <ChevronDown className="w-4 h-4 rotate-90" />
              </button>
            </div>
            <TemplateSelector templates={templates} onSelect={handleTemplateSelect} />
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}

export default LLMAssistant;
