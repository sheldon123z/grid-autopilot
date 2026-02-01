// ============================================
// Grid AutoPilot - Settings Modal (Redesigned)
// Industrial Tech Aesthetic
// ============================================

import { useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import {
  X,
  Sun,
  Moon,
  Globe,
  Layout,
  Palette,
  Server,
  RefreshCw,
  Monitor,
  Keyboard,
  Bell,
  BellOff,
  Volume2,
  VolumeX,
  Database,
  Cpu,
  Gauge,
  Zap,
  ChevronRight,
  Check,
  Sparkles,
  Brain,
} from "lucide-react";
import { useAppStore, useServiceStore } from "../../stores";
import { LLMProviderSettings } from "../settings/LLMProviderSettings";

// ============================================
// Settings Tab Configuration
// ============================================

type SettingsTab = "appearance" | "ai" | "system" | "shortcuts" | "about";

const settingsTabs: { id: SettingsTab; labelEn: string; labelZh: string; icon: React.ElementType }[] = [
  { id: "appearance", labelEn: "Appearance", labelZh: "外观", icon: Palette },
  { id: "ai", labelEn: "AI / LLM", labelZh: "AI模型", icon: Brain },
  { id: "system", labelEn: "System", labelZh: "系统", icon: Cpu },
  { id: "shortcuts", labelEn: "Shortcuts", labelZh: "快捷键", icon: Keyboard },
  { id: "about", labelEn: "About", labelZh: "关于", icon: Sparkles },
];

// ============================================
// Toggle Switch Component (Enhanced)
// ============================================

interface ToggleSwitchProps {
  enabled: boolean;
  onChange: (enabled: boolean) => void;
  size?: "sm" | "md";
}

function ToggleSwitch({ enabled, onChange, size = "md" }: ToggleSwitchProps) {
  const sizeClasses = size === "sm" ? "w-9 h-5" : "w-12 h-6";
  const thumbSize = size === "sm" ? "w-3.5 h-3.5" : "w-4.5 h-4.5";
  const thumbTravel = size === "sm" ? 14 : 22;

  return (
    <button
      onClick={() => onChange(!enabled)}
      className={`
        relative ${sizeClasses} rounded-full transition-all duration-300 ease-out
        ${enabled
          ? "bg-gradient-to-r from-grid-accent to-grid-accent-bright shadow-[0_0_20px_rgba(0,229,255,0.4)]"
          : "bg-grid-border hover:bg-grid-border-bright"
        }
      `}
      role="switch"
      aria-checked={enabled}
    >
      <motion.span
        initial={false}
        animate={{ x: enabled ? thumbTravel : 3 }}
        transition={{ type: "spring", stiffness: 500, damping: 30 }}
        className={`
          absolute top-1/2 -translate-y-1/2 ${thumbSize} rounded-full
          ${enabled ? "bg-grid-bg shadow-lg" : "bg-grid-muted"}
          transition-colors duration-200
        `}
      />
      {enabled && (
        <motion.div
          initial={{ opacity: 0, scale: 0 }}
          animate={{ opacity: 1, scale: 1 }}
          className="absolute inset-0 rounded-full"
          style={{
            background: "radial-gradient(circle at center, rgba(0,229,255,0.2) 0%, transparent 70%)",
          }}
        />
      )}
    </button>
  );
}

// ============================================
// Select Component (Enhanced)
// ============================================

interface SelectOption {
  value: string;
  label: string;
  icon?: React.ElementType;
}

interface SelectProps {
  value: string;
  options: SelectOption[];
  onChange: (value: string) => void;
}

function Select({ value, options, onChange }: SelectProps) {
  const selectedOption = options.find((opt) => opt.value === value);

  return (
    <div className="relative">
      <select
        value={value}
        onChange={(e) => onChange(e.target.value)}
        className="
          appearance-none w-full pl-4 pr-10 py-2.5
          bg-grid-bg/80 border border-grid-border rounded-xl
          text-sm text-grid-text font-medium
          focus:outline-none focus:ring-2 focus:ring-grid-accent/50 focus:border-grid-accent
          hover:border-grid-border-bright hover:bg-grid-bg
          transition-all duration-200 cursor-pointer
        "
      >
        {options.map((option) => (
          <option key={option.value} value={option.value} className="bg-grid-surface">
            {option.label}
          </option>
        ))}
      </select>
      <ChevronRight className="absolute right-3 top-1/2 -translate-y-1/2 w-4 h-4 text-grid-muted rotate-90 pointer-events-none" />
    </div>
  );
}

// ============================================
// Setting Item Component
// ============================================

interface SettingItemProps {
  icon: React.ElementType;
  label: string;
  description?: string;
  children: React.ReactNode;
  highlight?: boolean;
}

function SettingItem({ icon: Icon, label, description, children, highlight }: SettingItemProps) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      className={`
        relative flex items-center justify-between p-4 rounded-xl
        ${highlight
          ? "bg-gradient-to-r from-grid-accent/10 to-transparent border border-grid-accent/30"
          : "bg-grid-bg/50 border border-grid-border/50 hover:border-grid-border"
        }
        transition-all duration-200 group
      `}
    >
      {highlight && (
        <div className="absolute inset-0 rounded-xl bg-grid-accent/5 opacity-0 group-hover:opacity-100 transition-opacity" />
      )}
      <div className="flex items-center gap-4 relative z-10">
        <div className={`
          p-2.5 rounded-xl
          ${highlight
            ? "bg-grid-accent/20 text-grid-accent"
            : "bg-grid-panel text-grid-muted group-hover:text-grid-text"
          }
          transition-colors
        `}>
          <Icon className="w-5 h-5" />
        </div>
        <div>
          <p className={`text-sm font-semibold ${highlight ? "text-grid-accent" : "text-grid-text"}`}>
            {label}
          </p>
          {description && (
            <p className="text-xs text-grid-muted mt-0.5 max-w-[200px]">{description}</p>
          )}
        </div>
      </div>
      <div className="relative z-10">{children}</div>
    </motion.div>
  );
}

// ============================================
// Keyboard Shortcut Item
// ============================================

function ShortcutItem({ keys, action }: { keys: string[]; action: string }) {
  return (
    <div className="flex items-center justify-between py-3 border-b border-grid-border/30 last:border-0">
      <span className="text-sm text-grid-muted">{action}</span>
      <div className="flex items-center gap-1">
        {keys.map((key, i) => (
          <span key={i}>
            <kbd className="
              px-2 py-1 text-xs font-mono font-semibold
              bg-grid-bg border border-grid-border rounded-md
              text-grid-text shadow-[0_2px_0_0_rgba(255,255,255,0.1)]
            ">
              {key}
            </kbd>
            {i < keys.length - 1 && <span className="mx-1 text-grid-dim">+</span>}
          </span>
        ))}
      </div>
    </div>
  );
}

// ============================================
// Settings Modal Component
// ============================================

export function SettingsModal() {
  const {
    settingsOpen,
    setSettingsOpen,
    theme,
    setTheme,
    language,
    setLanguage,
    sidebarCollapsed,
    setSidebarCollapsed,
  } = useAppStore();

  const { fetchAllHealth } = useServiceStore();
  const [activeTab, setActiveTab] = useState<SettingsTab>("appearance");
  const [isRefreshing, setIsRefreshing] = useState(false);

  const handleRefresh = async () => {
    setIsRefreshing(true);
    await fetchAllHealth();
    setTimeout(() => setIsRefreshing(false), 1000);
  };

  if (!settingsOpen) return null;

  const t = (en: string, zh: string) => (language === "zh" ? zh : en);

  return (
    <AnimatePresence>
      {settingsOpen && (
        <>
          {/* Backdrop with blur - also serves as centering container */}
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            className="fixed inset-0 bg-black/70 backdrop-blur-md z-50 flex items-center justify-center"
            onClick={() => setSettingsOpen(false)}
          >
            {/* Modal */}
            <motion.div
              initial={{ opacity: 0, scale: 0.9 }}
              animate={{ opacity: 1, scale: 1 }}
              exit={{ opacity: 0, scale: 0.9 }}
              transition={{ type: "spring", stiffness: 300, damping: 30 }}
              onClick={(e) => e.stopPropagation()}
              className="
                w-full max-w-2xl max-h-[85vh]
                mx-4 sm:mx-auto
                bg-grid-surface border border-grid-border rounded-2xl
                shadow-[0_0_60px_rgba(0,229,255,0.15)]
                overflow-hidden
                max-sm:max-h-[95vh] max-sm:rounded-t-2xl max-sm:rounded-b-none
                max-sm:fixed max-sm:bottom-0 max-sm:left-0 max-sm:right-0 max-sm:mx-0
              "
          >
            {/* Header with gradient line */}
            <div className="relative">
              <div className="absolute top-0 left-0 right-0 h-px bg-gradient-to-r from-transparent via-grid-accent to-transparent" />
              <div className="flex items-center justify-between p-6">
                <div className="flex items-center gap-4">
                  <div className="relative">
                    <div className="absolute inset-0 bg-grid-accent/30 rounded-xl blur-xl" />
                    <div className="relative p-3 bg-gradient-to-br from-grid-accent/20 to-grid-accent/5 rounded-xl border border-grid-accent/30">
                      <Gauge className="w-6 h-6 text-grid-accent" />
                    </div>
                  </div>
                  <div>
                    <h2 className="text-xl font-display font-bold text-grid-text">
                      {t("Settings", "系统设置")}
                    </h2>
                    <p className="text-sm text-grid-muted">
                      {t("Customize your experience", "自定义您的体验")}
                    </p>
                  </div>
                </div>
                <button
                  onClick={() => setSettingsOpen(false)}
                  className="
                    p-2 rounded-xl text-grid-muted hover:text-grid-text
                    hover:bg-grid-panel border border-transparent hover:border-grid-border
                    transition-all duration-200
                  "
                >
                  <X className="w-5 h-5" />
                </button>
              </div>
            </div>

            {/* Tab Navigation */}
            <div className="px-4 sm:px-6 border-b border-grid-border overflow-x-auto">
              <div className="flex gap-1 min-w-max">
                {settingsTabs.map((tab) => {
                  const isActive = activeTab === tab.id;
                  const Icon = tab.icon;
                  return (
                    <button
                      key={tab.id}
                      onClick={() => setActiveTab(tab.id)}
                      className={`
                        relative flex items-center gap-2 px-4 py-3 text-sm font-medium
                        transition-all duration-200
                        ${isActive
                          ? "text-grid-accent"
                          : "text-grid-muted hover:text-grid-text"
                        }
                      `}
                    >
                      <Icon className="w-4 h-4" />
                      <span>{language === "zh" ? tab.labelZh : tab.labelEn}</span>
                      {isActive && (
                        <motion.div
                          layoutId="activeSettingsTab"
                          className="absolute bottom-0 left-0 right-0 h-0.5 bg-grid-accent"
                          style={{ boxShadow: "0 0 10px rgba(0,229,255,0.5)" }}
                        />
                      )}
                    </button>
                  );
                })}
              </div>
            </div>

            {/* Content */}
            <div className="p-4 sm:p-6 overflow-y-auto max-h-[calc(85vh-200px)] max-sm:max-h-[calc(95vh-180px)] custom-scrollbar">
              <AnimatePresence mode="wait">
                {/* Appearance Tab */}
                {activeTab === "appearance" && (
                  <motion.div
                    key="appearance"
                    initial={{ opacity: 0, x: -20 }}
                    animate={{ opacity: 1, x: 0 }}
                    exit={{ opacity: 0, x: 20 }}
                    className="space-y-4"
                  >
                    <SettingItem
                      icon={theme === "dark" ? Moon : Sun}
                      label={t("Theme", "主题")}
                      description={t("Choose your preferred color theme", "选择您喜欢的颜色主题")}
                      highlight
                    >
                      <div className="flex items-center gap-2 p-1 bg-grid-bg rounded-xl border border-grid-border">
                        {[
                          { value: "dark", icon: Moon, label: t("Dark", "深色") },
                          { value: "light", icon: Sun, label: t("Light", "浅色") },
                        ].map((option) => {
                          const isSelected = theme === option.value;
                          const Icon = option.icon;
                          return (
                            <button
                              key={option.value}
                              onClick={() => setTheme(option.value as "dark" | "light")}
                              className={`
                                flex items-center gap-2 px-3 py-2 rounded-lg text-sm font-medium
                                transition-all duration-200
                                ${isSelected
                                  ? "bg-grid-accent text-grid-bg shadow-lg"
                                  : "text-grid-muted hover:text-grid-text hover:bg-grid-panel"
                                }
                              `}
                            >
                              <Icon className="w-4 h-4" />
                              {option.label}
                            </button>
                          );
                        })}
                      </div>
                    </SettingItem>

                    <SettingItem
                      icon={Globe}
                      label={t("Language", "语言")}
                      description={t("Select interface language", "选择界面显示语言")}
                    >
                      <Select
                        value={language}
                        options={[
                          { value: "zh", label: "中文" },
                          { value: "en", label: "English" },
                        ]}
                        onChange={(value) => setLanguage(value as "en" | "zh")}
                      />
                    </SettingItem>

                    <SettingItem
                      icon={Layout}
                      label={t("Compact Sidebar", "紧凑侧边栏")}
                      description={t("Collapse sidebar by default", "默认折叠侧边栏以节省空间")}
                    >
                      <ToggleSwitch
                        enabled={sidebarCollapsed}
                        onChange={setSidebarCollapsed}
                      />
                    </SettingItem>

                    <SettingItem
                      icon={Monitor}
                      label={t("Animations", "动画效果")}
                      description={t("Enable UI animations", "启用界面动画效果")}
                    >
                      <ToggleSwitch enabled={true} onChange={() => {}} />
                    </SettingItem>
                  </motion.div>
                )}

                {/* AI / LLM Tab */}
                {activeTab === "ai" && (
                  <motion.div
                    key="ai"
                    initial={{ opacity: 0, x: -20 }}
                    animate={{ opacity: 1, x: 0 }}
                    exit={{ opacity: 0, x: 20 }}
                  >
                    <LLMProviderSettings />
                  </motion.div>
                )}

                {/* System Tab */}
                {activeTab === "system" && (
                  <motion.div
                    key="system"
                    initial={{ opacity: 0, x: -20 }}
                    animate={{ opacity: 1, x: 0 }}
                    exit={{ opacity: 0, x: 20 }}
                    className="space-y-4"
                  >
                    <SettingItem
                      icon={Server}
                      label={t("Service Status", "服务状态")}
                      description={t("Refresh health status of all services", "刷新所有服务的健康状态")}
                    >
                      <button
                        onClick={handleRefresh}
                        disabled={isRefreshing}
                        className="
                          flex items-center gap-2 px-4 py-2
                          bg-grid-accent/20 text-grid-accent rounded-xl
                          border border-grid-accent/30
                          hover:bg-grid-accent/30 disabled:opacity-50
                          transition-all duration-200 text-sm font-medium
                        "
                      >
                        <RefreshCw className={`w-4 h-4 ${isRefreshing ? "animate-spin" : ""}`} />
                        {isRefreshing ? t("Refreshing...", "刷新中...") : t("Refresh", "刷新")}
                      </button>
                    </SettingItem>

                    <SettingItem
                      icon={Bell}
                      label={t("Notifications", "通知")}
                      description={t("Enable system notifications", "启用系统通知")}
                    >
                      <ToggleSwitch enabled={true} onChange={() => {}} />
                    </SettingItem>

                    <SettingItem
                      icon={Volume2}
                      label={t("Sound Effects", "音效")}
                      description={t("Play sounds for alerts", "告警时播放声音")}
                    >
                      <ToggleSwitch enabled={false} onChange={() => {}} />
                    </SettingItem>

                    <SettingItem
                      icon={Database}
                      label={t("Data Refresh Interval", "数据刷新间隔")}
                      description={t("Auto-refresh interval for data", "数据自动刷新的时间间隔")}
                    >
                      <Select
                        value="30"
                        options={[
                          { value: "10", label: "10s" },
                          { value: "30", label: "30s" },
                          { value: "60", label: "1m" },
                          { value: "300", label: "5m" },
                        ]}
                        onChange={() => {}}
                      />
                    </SettingItem>
                  </motion.div>
                )}

                {/* Shortcuts Tab */}
                {activeTab === "shortcuts" && (
                  <motion.div
                    key="shortcuts"
                    initial={{ opacity: 0, x: -20 }}
                    animate={{ opacity: 1, x: 0 }}
                    exit={{ opacity: 0, x: 20 }}
                    className="space-y-4"
                  >
                    <div className="p-4 bg-grid-bg/50 rounded-xl border border-grid-border/50">
                      <h4 className="text-sm font-semibold text-grid-text mb-4 flex items-center gap-2">
                        <Keyboard className="w-4 h-4 text-grid-accent" />
                        {t("Global Shortcuts", "全局快捷键")}
                      </h4>
                      <div className="space-y-1">
                        <ShortcutItem
                          keys={["⌘", "K"]}
                          action={t("Open Command Palette", "打开命令面板")}
                        />
                        <ShortcutItem
                          keys={["⌘", "B"]}
                          action={t("Toggle Sidebar", "切换侧边栏")}
                        />
                        <ShortcutItem
                          keys={["⌘", "/"]}
                          action={t("Open Chat", "打开对话")}
                        />
                        <ShortcutItem
                          keys={["⌘", ","]}
                          action={t("Open Settings", "打开设置")}
                        />
                        <ShortcutItem
                          keys={["Esc"]}
                          action={t("Close Modal / Cancel", "关闭弹窗 / 取消")}
                        />
                      </div>
                    </div>

                    <div className="p-4 bg-grid-bg/50 rounded-xl border border-grid-border/50">
                      <h4 className="text-sm font-semibold text-grid-text mb-4 flex items-center gap-2">
                        <Zap className="w-4 h-4 text-grid-warning" />
                        {t("Quick Actions", "快捷操作")}
                      </h4>
                      <div className="space-y-1">
                        <ShortcutItem
                          keys={["⌘", "Shift", "A"]}
                          action={t("View All Alarms", "查看所有告警")}
                        />
                        <ShortcutItem
                          keys={["⌘", "Shift", "D"]}
                          action={t("Go to Dashboard", "前往控制台")}
                        />
                        <ShortcutItem
                          keys={["⌘", "Shift", "S"]}
                          action={t("Quick Search", "快速搜索")}
                        />
                      </div>
                    </div>
                  </motion.div>
                )}

                {/* About Tab */}
                {activeTab === "about" && (
                  <motion.div
                    key="about"
                    initial={{ opacity: 0, x: -20 }}
                    animate={{ opacity: 1, x: 0 }}
                    exit={{ opacity: 0, x: 20 }}
                    className="space-y-6"
                  >
                    {/* App Info Card */}
                    <div className="relative p-6 rounded-2xl overflow-hidden">
                      {/* Background effect */}
                      <div className="absolute inset-0 bg-gradient-to-br from-grid-accent/10 via-grid-panel to-grid-isdp/10" />
                      <div className="absolute inset-0 opacity-30">
                        <div className="absolute top-0 left-0 w-32 h-32 bg-grid-accent/20 rounded-full blur-3xl" />
                        <div className="absolute bottom-0 right-0 w-40 h-40 bg-grid-isdp/20 rounded-full blur-3xl" />
                      </div>

                      <div className="relative flex items-start gap-5">
                        <div className="relative">
                          <div className="absolute inset-0 bg-grid-accent/40 rounded-2xl blur-xl animate-pulse-slow" />
                          <div className="relative w-16 h-16 bg-gradient-to-br from-grid-accent/30 to-grid-accent/10 rounded-2xl border border-grid-accent/40 flex items-center justify-center">
                            <Zap className="w-8 h-8 text-grid-accent" />
                          </div>
                        </div>
                        <div className="flex-1">
                          <h3 className="text-xl font-display font-bold text-grid-text">
                            Grid AutoPilot
                          </h3>
                          <p className="text-sm text-grid-muted mt-1">
                            {t(
                              "AI-powered autonomous grid scheduling system",
                              "基于AI大模型的电网自主巡航系统"
                            )}
                          </p>
                          <div className="flex items-center gap-4 mt-4">
                            <span className="badge-accent">v1.0.0</span>
                            <span className="badge-success flex items-center gap-1">
                              <Check className="w-3 h-3" />
                              {t("Stable", "稳定版")}
                            </span>
                          </div>
                        </div>
                      </div>
                    </div>

                    {/* Tech Stack */}
                    <div className="p-4 bg-grid-bg/50 rounded-xl border border-grid-border/50">
                      <h4 className="text-sm font-semibold text-grid-text mb-3">
                        {t("Technology Stack", "技术栈")}
                      </h4>
                      <div className="grid grid-cols-2 gap-2">
                        {[
                          { label: "Frontend", value: "React + TypeScript" },
                          { label: "UI", value: "Tailwind + Framer Motion" },
                          { label: "Backend", value: "FastAPI + Spring Cloud" },
                          { label: "AI Models", value: "Qwen2.5 + vLLM" },
                          { label: "Database", value: "PostgreSQL + Neo4j" },
                          { label: "Message Queue", value: "Apache Kafka" },
                        ].map((item) => (
                          <div key={item.label} className="flex items-center justify-between p-2 rounded-lg bg-grid-panel/50">
                            <span className="text-xs text-grid-muted">{item.label}</span>
                            <span className="text-xs font-mono text-grid-text">{item.value}</span>
                          </div>
                        ))}
                      </div>
                    </div>

                    {/* Sub-systems */}
                    <div className="grid grid-cols-3 gap-3">
                      {[
                        { name: "GMCP", desc: t("Data Cognition", "数据认知"), color: "grid-gmcp" },
                        { name: "ISDP", desc: t("Smart Scheduling", "智能调度"), color: "grid-isdp" },
                        { name: "FCDS", desc: t("Fault Handling", "故障处置"), color: "grid-fcds" },
                      ].map((sys) => (
                        <div
                          key={sys.name}
                          className={`p-3 rounded-xl border border-${sys.color}/30 bg-${sys.color}/10`}
                        >
                          <p className={`text-sm font-bold text-${sys.color}`}>{sys.name}</p>
                          <p className="text-xs text-grid-muted mt-0.5">{sys.desc}</p>
                        </div>
                      ))}
                    </div>
                  </motion.div>
                )}
              </AnimatePresence>
            </div>

            {/* Footer */}
            <div className="flex items-center justify-between px-6 py-4 border-t border-grid-border bg-grid-panel/30">
              <p className="text-xs text-grid-dim">
                © 2024 Grid AutoPilot Team
              </p>
              <button
                onClick={() => setSettingsOpen(false)}
                className="
                  px-5 py-2 text-sm font-medium text-grid-text
                  bg-grid-panel border border-grid-border rounded-xl
                  hover:bg-grid-elevated hover:border-grid-border-bright
                  transition-all duration-200
                "
              >
                {t("Close", "关闭")}
              </button>
            </div>
            </motion.div>
          </motion.div>
        </>
      )}
    </AnimatePresence>
  );
}

export default SettingsModal;
