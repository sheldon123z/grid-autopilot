import { useState, useRef, useEffect } from "react";
import { useAppStore } from "../../../stores/appStore";
import { type LLMProvider, type LLMProviderInfo } from "../../../api/client";
import { Server, Cloud, ChevronDown, Sparkles, Check } from "lucide-react";

const providerDisplayInfo: Record<LLMProvider, { name: string; nameZh: string; icon: typeof Server; color: string }> = {
  legacy: { name: "Local vLLM", nameZh: "本地vLLM", icon: Server, color: "text-grid-gmcp" },
  vllm: { name: "vLLM", nameZh: "vLLM服务", icon: Server, color: "text-grid-gmcp" },
  openai: { name: "OpenAI", nameZh: "OpenAI", icon: Cloud, color: "text-green-500" },
  anthropic: { name: "Anthropic", nameZh: "Anthropic", icon: Cloud, color: "text-orange-500" },
  azure_openai: { name: "Azure OpenAI", nameZh: "Azure OpenAI", icon: Cloud, color: "text-blue-500" },
  openai_compatible: { name: "Compatible API", nameZh: "兼容接口", icon: Cloud, color: "text-purple-500" },
  openrouter: { name: "OpenRouter", nameZh: "OpenRouter", icon: Cloud, color: "text-pink-500" },
  ollama: { name: "Ollama", nameZh: "Ollama", icon: Server, color: "text-grid-isdp" },
  deepseek: { name: "DeepSeek", nameZh: "深度求索", icon: Cloud, color: "text-blue-400" },
  kimi: { name: "Kimi", nameZh: "月之暗面", icon: Cloud, color: "text-violet-500" },
  minimax: { name: "MiniMax", nameZh: "MiniMax", icon: Cloud, color: "text-amber-500" },
};

interface ProviderDropdownProps {
  selectedProvider: LLMProvider;
  selectedModel: string;
  providers: LLMProviderInfo[];
  onProviderChange: (provider: LLMProvider) => void;
  onModelChange: (model: string) => void;
  isCompact?: boolean;
}

export function ProviderDropdown({
  selectedProvider,
  selectedModel,
  providers,
  onProviderChange,
  onModelChange,
  isCompact,
}: ProviderDropdownProps) {
  const { locale } = useAppStore();
  const isZh = locale.startsWith("zh");
  const [isOpen, setIsOpen] = useState(false);
  const dropdownRef = useRef<HTMLDivElement>(null);
  const buttonRef = useRef<HTMLButtonElement>(null);

  useEffect(() => {
    const handleClickOutside = (e: MouseEvent) => {
      if (dropdownRef.current && !dropdownRef.current.contains(e.target as Node)) {
        setIsOpen(false);
      }
    };
    if (isOpen) document.addEventListener("mousedown", handleClickOutside);
    return () => document.removeEventListener("mousedown", handleClickOutside);
  }, [isOpen]);

  // Keyboard navigation
  const handleKeyDown = (e: React.KeyboardEvent) => {
    switch (e.key) {
      case "Escape":
        setIsOpen(false);
        buttonRef.current?.focus();
        break;
      case "ArrowDown":
        if (!isOpen) {
          e.preventDefault();
          setIsOpen(true);
        }
        break;
      case "ArrowUp":
        if (!isOpen) {
          e.preventDefault();
          setIsOpen(true);
        }
        break;
    }
  };

  const currentInfo = providerDisplayInfo[selectedProvider];
  const Icon = currentInfo?.icon || Server;

  return (
    <div className="relative" ref={dropdownRef} onKeyDown={handleKeyDown}>
      <button
        ref={buttonRef}
        onClick={() => setIsOpen(!isOpen)}
        className={`
          flex items-center gap-1.5 px-2 py-1 rounded-lg text-xs transition-colors
          ${isOpen ? "bg-grid-panel border-grid-accent" : "bg-grid-bg border-grid-border"}
          border hover:border-grid-border-bright focus:outline-none focus:ring-2 focus:ring-grid-accent/50
        `}
        aria-label={isZh ? "选择模型" : "Select model"}
        aria-expanded={isOpen}
        aria-haspopup="listbox"
        aria-controls="provider-dropdown-list"
        type="button"
      >
        <Icon className={`w-3 h-3 ${currentInfo?.color}`} aria-hidden="true" />
        {!isCompact && <span className="text-grid-text">{isZh ? currentInfo?.nameZh : currentInfo?.name}</span>}
        <ChevronDown className={`w-3 h-3 text-grid-muted transition-transform ${isOpen ? "rotate-180" : ""}`} aria-hidden="true" />
      </button>

      {isOpen && (
        <div
          id="provider-dropdown-list"
          className="absolute top-full left-0 mt-1 w-56 bg-grid-panel border border-grid-border rounded-lg shadow-lg z-50 overflow-hidden"
          role="listbox"
          aria-label={isZh ? "模型列表" : "Model list"}
        >
          <div className="max-h-48 overflow-y-auto">
            {providers.map((provider) => {
              const info = providerDisplayInfo[provider.id];
              const ProviderIcon = info?.icon || Server;
              const isSelected = provider.id === selectedProvider;

              return (
                <div key={provider.id} className="border-b border-grid-border last:border-b-0">
                  <button
                    onClick={() => {
                      onProviderChange(provider.id);
                      if (provider.models.length > 0) {
                        onModelChange(provider.models[0].id);
                      }
                    }}
                    className={`
                      w-full flex items-center gap-2 px-3 py-2 text-left transition-colors
                      ${isSelected ? "bg-grid-accent/10" : "hover:bg-grid-bg"}
                      focus:outline-none focus:ring-2 focus:ring-inset focus:ring-grid-accent/50
                    `}
                    role="option"
                    aria-selected={isSelected}
                    tabIndex={0}
                    type="button"
                  >
                    <ProviderIcon className={`w-3.5 h-3.5 ${info?.color}`} aria-hidden="true" />
                    <span className={`text-xs ${isSelected ? "text-grid-accent font-medium" : "text-grid-text"}`}>
                      {isZh ? info?.nameZh : info?.name}
                    </span>
                    {isSelected && <Check className="w-3 h-3 text-grid-accent ml-auto" aria-label={isZh ? "已选择" : "Selected"} />}
                  </button>

                  {isSelected && provider.models.length > 0 && (
                    <div
                      className="bg-grid-bg/50 px-3 py-1.5 space-y-0.5"
                      role="group"
                      aria-label={isZh ? "模型变体" : "Model variants"}
                    >
                      {provider.models.slice(0, 5).map((model) => (
                        <button
                          key={model.id}
                          onClick={() => {
                            onModelChange(model.id);
                            setIsOpen(false);
                            buttonRef.current?.focus();
                          }}
                          onKeyDown={(e) => {
                            if (e.key === "Enter" || e.key === " ") {
                              e.preventDefault();
                              onModelChange(model.id);
                              setIsOpen(false);
                              buttonRef.current?.focus();
                            }
                          }}
                          className={`
                            w-full flex items-center gap-1.5 px-2 py-1 rounded text-left text-2xs transition-colors
                            ${selectedModel === model.id ? "bg-grid-accent/15 text-grid-accent" : "text-grid-muted hover:text-grid-text hover:bg-grid-panel"}
                            focus:outline-none focus:ring-2 focus:ring-inset focus:ring-grid-accent/50
                          `}
                          role="option"
                          aria-selected={selectedModel === model.id}
                          tabIndex={0}
                          type="button"
                        >
                          <Sparkles className="w-2.5 h-2.5" aria-hidden="true" />
                          <span className="flex-1 truncate">{model.name || model.id}</span>
                        </button>
                      ))}
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        </div>
      )}
    </div>
  );
}