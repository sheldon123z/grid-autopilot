// ============================================
// Grid AutoPilot - Settings Modal
// ============================================

import { motion, AnimatePresence } from "framer-motion";
import {
  X,
  Sun,
  Moon,
  Globe,
  Bell,
  Volume2,
  VolumeX,
  Monitor,
  Layout,
  Palette,
  Server,
  RefreshCw,
} from "lucide-react";
import { useAppStore, useServiceStore } from "../../stores";

// ============================================
// Settings Section Component
// ============================================

interface SettingsSectionProps {
  title: string;
  children: React.ReactNode;
}

function SettingsSection({ title, children }: SettingsSectionProps) {
  return (
    <div className="space-y-4">
      <h3 className="text-sm font-semibold text-grid-text uppercase tracking-wider">
        {title}
      </h3>
      <div className="space-y-3">{children}</div>
    </div>
  );
}

// ============================================
// Settings Row Component
// ============================================

interface SettingsRowProps {
  icon: React.ReactNode;
  label: string;
  description?: string;
  children: React.ReactNode;
}

function SettingsRow({ icon, label, description, children }: SettingsRowProps) {
  return (
    <div className="flex items-center justify-between p-3 bg-grid-panel rounded-lg border border-grid-border">
      <div className="flex items-center gap-3">
        <span className="text-grid-muted">{icon}</span>
        <div>
          <p className="text-sm font-medium text-grid-text">{label}</p>
          {description && (
            <p className="text-xs text-grid-muted mt-0.5">{description}</p>
          )}
        </div>
      </div>
      {children}
    </div>
  );
}

// ============================================
// Toggle Switch Component
// ============================================

interface ToggleSwitchProps {
  enabled: boolean;
  onChange: (enabled: boolean) => void;
}

function ToggleSwitch({ enabled, onChange }: ToggleSwitchProps) {
  return (
    <button
      onClick={() => onChange(!enabled)}
      className={`
        relative w-11 h-6 rounded-full transition-colors duration-200
        ${enabled ? "bg-grid-accent" : "bg-grid-border"}
      `}
      role="switch"
      aria-checked={enabled}
    >
      <motion.span
        initial={false}
        animate={{ x: enabled ? 20 : 2 }}
        transition={{ duration: 0.2 }}
        className="absolute top-1 w-4 h-4 bg-white rounded-full shadow-md"
      />
    </button>
  );
}

// ============================================
// Select Component
// ============================================

interface SelectOption {
  value: string;
  label: string;
}

interface SelectProps {
  value: string;
  options: SelectOption[];
  onChange: (value: string) => void;
}

function Select({ value, options, onChange }: SelectProps) {
  return (
    <select
      value={value}
      onChange={(e) => onChange(e.target.value)}
      className="
        px-3 py-1.5 bg-grid-elevated border border-grid-border rounded-lg
        text-sm text-grid-text focus:outline-none focus:ring-2
        focus:ring-grid-accent focus:border-transparent
        cursor-pointer
      "
    >
      {options.map((option) => (
        <option key={option.value} value={option.value}>
          {option.label}
        </option>
      ))}
    </select>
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

  if (!settingsOpen) return null;

  return (
    <AnimatePresence>
      {settingsOpen && (
        <>
          {/* Backdrop */}
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            className="fixed inset-0 bg-black/60 backdrop-blur-sm z-50"
            onClick={() => setSettingsOpen(false)}
          />

          {/* Modal */}
          <motion.div
            initial={{ opacity: 0, scale: 0.95, y: 20 }}
            animate={{ opacity: 1, scale: 1, y: 0 }}
            exit={{ opacity: 0, scale: 0.95, y: 20 }}
            transition={{ duration: 0.2 }}
            className="
              fixed top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2
              w-full max-w-lg max-h-[85vh] overflow-hidden
              bg-grid-surface border border-grid-border rounded-2xl
              shadow-2xl z-50
            "
          >
            {/* Header */}
            <div className="flex items-center justify-between p-6 border-b border-grid-border">
              <div>
                <h2 className="text-lg font-display font-bold text-grid-text">
                  {language === "zh" ? "设置" : "Settings"}
                </h2>
                <p className="text-sm text-grid-muted mt-1">
                  {language === "zh"
                    ? "自定义您的应用体验"
                    : "Customize your app experience"}
                </p>
              </div>
              <button
                onClick={() => setSettingsOpen(false)}
                className="
                  p-2 rounded-lg text-grid-muted hover:text-grid-text
                  hover:bg-grid-panel transition-colors
                "
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            {/* Content */}
            <div className="p-6 space-y-6 overflow-y-auto max-h-[calc(85vh-140px)]">
              {/* Appearance */}
              <SettingsSection title={language === "zh" ? "外观" : "Appearance"}>
                <SettingsRow
                  icon={theme === "dark" ? <Moon className="w-4 h-4" /> : <Sun className="w-4 h-4" />}
                  label={language === "zh" ? "主题" : "Theme"}
                  description={language === "zh" ? "选择深色或浅色主题" : "Choose dark or light theme"}
                >
                  <Select
                    value={theme}
                    options={[
                      { value: "dark", label: language === "zh" ? "深色" : "Dark" },
                      { value: "light", label: language === "zh" ? "浅色" : "Light" },
                    ]}
                    onChange={(value) => setTheme(value as "dark" | "light")}
                  />
                </SettingsRow>

                <SettingsRow
                  icon={<Globe className="w-4 h-4" />}
                  label={language === "zh" ? "语言" : "Language"}
                  description={language === "zh" ? "选择界面语言" : "Select interface language"}
                >
                  <Select
                    value={language}
                    options={[
                      { value: "zh", label: "中文" },
                      { value: "en", label: "English" },
                    ]}
                    onChange={(value) => setLanguage(value as "en" | "zh")}
                  />
                </SettingsRow>

                <SettingsRow
                  icon={<Layout className="w-4 h-4" />}
                  label={language === "zh" ? "侧边栏折叠" : "Collapse Sidebar"}
                  description={language === "zh" ? "默认折叠侧边栏" : "Collapse sidebar by default"}
                >
                  <ToggleSwitch
                    enabled={sidebarCollapsed}
                    onChange={setSidebarCollapsed}
                  />
                </SettingsRow>
              </SettingsSection>

              {/* System */}
              <SettingsSection title={language === "zh" ? "系统" : "System"}>
                <SettingsRow
                  icon={<Server className="w-4 h-4" />}
                  label={language === "zh" ? "刷新服务状态" : "Refresh Services"}
                  description={language === "zh" ? "手动刷新所有服务健康状态" : "Manually refresh all service health"}
                >
                  <button
                    onClick={() => fetchAllHealth()}
                    className="
                      flex items-center gap-2 px-3 py-1.5
                      bg-grid-accent/20 text-grid-accent rounded-lg
                      hover:bg-grid-accent/30 transition-colors text-sm
                    "
                  >
                    <RefreshCw className="w-4 h-4" />
                    {language === "zh" ? "刷新" : "Refresh"}
                  </button>
                </SettingsRow>
              </SettingsSection>

              {/* About */}
              <SettingsSection title={language === "zh" ? "关于" : "About"}>
                <div className="p-4 bg-grid-panel rounded-lg border border-grid-border">
                  <div className="flex items-center gap-3 mb-3">
                    <div className="w-10 h-10 bg-grid-accent/20 rounded-lg flex items-center justify-center">
                      <Palette className="w-5 h-5 text-grid-accent" />
                    </div>
                    <div>
                      <p className="font-semibold text-grid-text">Grid AutoPilot</p>
                      <p className="text-xs text-grid-muted">v1.0.0</p>
                    </div>
                  </div>
                  <p className="text-xs text-grid-muted">
                    {language === "zh"
                      ? "基于AI大模型感知及主配一体协同全流程调度业务自主巡航技术研究"
                      : "AI-powered autonomous grid scheduling and fault handling system"}
                  </p>
                </div>
              </SettingsSection>
            </div>

            {/* Footer */}
            <div className="flex items-center justify-end gap-3 p-6 border-t border-grid-border">
              <button
                onClick={() => setSettingsOpen(false)}
                className="
                  px-4 py-2 text-sm font-medium text-grid-text
                  bg-grid-panel border border-grid-border rounded-lg
                  hover:bg-grid-elevated transition-colors
                "
              >
                {language === "zh" ? "关闭" : "Close"}
              </button>
            </div>
          </motion.div>
        </>
      )}
    </AnimatePresence>
  );
}

export default SettingsModal;
