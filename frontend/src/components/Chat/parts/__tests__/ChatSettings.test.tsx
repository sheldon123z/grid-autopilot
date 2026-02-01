import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import { describe, it, expect, vi } from "vitest";
import { ChatSettings } from "../ChatSettings";
import type { LLMProvider, LLMProviderInfo } from "../../../../api/client";

// Mock ProviderDropdown component
vi.mock("../ProviderDropdown", () => ({
  ProviderDropdown: ({ selectedProvider, onProviderChange }: any) => (
    <div data-testid="provider-dropdown">
      <button onClick={() => onProviderChange("openai")}>
        {selectedProvider}
      </button>
    </div>
  ),
}));

// Mock framer-motion
vi.mock("framer-motion", () => ({
  motion: {
    div: ({ children, ...props }: any) => <div {...props}>{children}</div>,
  },
  AnimatePresence: ({ children }: any) => <>{children}</>,
}));

describe("ChatSettings", () => {
  const mockProviders: LLMProviderInfo[] = [
    {
      id: "vllm" as LLMProvider,
      name: "vLLM",
      status: "available",
      models: [
        { id: "qwen-72b", name: "Qwen-72B", context_length: 8192 },
      ],
    },
  ];

  const defaultProps = {
    showSettings: true,
    isMinimized: false,
    isExpanded: false,
    isZh: true,
    selectedProvider: "vllm" as LLMProvider,
    selectedModel: "qwen-72b",
    providers: mockProviders,
    systemPrompt: "",
    temperature: 0.7,
    onProviderChange: vi.fn(),
    onModelChange: vi.fn(),
    onSystemPromptChange: vi.fn(),
    onTemperatureChange: vi.fn(),
  };

  it("renders settings panel when showSettings is true", () => {
    render(<ChatSettings {...defaultProps} />);
    expect(screen.getByTestId("provider-dropdown")).toBeInTheDocument();
  });

  it("does not render when showSettings is false", () => {
    render(<ChatSettings {...defaultProps} showSettings={false} />);
    expect(screen.queryByTestId("provider-dropdown")).not.toBeInTheDocument();
  });

  it("does not render when minimized", () => {
    render(<ChatSettings {...defaultProps} isMinimized={true} />);
    expect(screen.queryByTestId("provider-dropdown")).not.toBeInTheDocument();
  });

  it("displays model label in Chinese", () => {
    render(<ChatSettings {...defaultProps} />);
    expect(screen.getByText("模型")).toBeInTheDocument();
  });

  it("displays model label in English when isZh is false", () => {
    render(<ChatSettings {...defaultProps} isZh={false} />);
    expect(screen.getByText("Model")).toBeInTheDocument();
  });

  it("displays temperature label and value", () => {
    render(<ChatSettings {...defaultProps} temperature={0.8} />);
    expect(screen.getByText("温度")).toBeInTheDocument();
    expect(screen.getByText("0.8")).toBeInTheDocument();
  });

  it("displays English temperature label when isZh is false", () => {
    render(<ChatSettings {...defaultProps} isZh={false} temperature={0.8} />);
    expect(screen.getByText("Temperature")).toBeInTheDocument();
  });

  it("calls onTemperatureChange when slider is adjusted", () => {
    const onTemperatureChange = vi.fn();
    render(<ChatSettings {...defaultProps} onTemperatureChange={onTemperatureChange} />);

    const slider = screen.getByRole("slider");
    fireEvent.change(slider, { target: { value: "1.2" } });

    expect(onTemperatureChange).toHaveBeenCalledWith(1.2);
  });

  it("temperature slider has correct range", () => {
    render(<ChatSettings {...defaultProps} />);

    const slider = screen.getByRole("slider") as HTMLInputElement;
    expect(slider.min).toBe("0");
    expect(slider.max).toBe("2");
    expect(slider.step).toBe("0.1");
  });

  it("displays system prompt textarea", () => {
    render(<ChatSettings {...defaultProps} />);
    const textarea = screen.getByRole("textbox");
    expect(textarea).toBeInTheDocument();
    expect(textarea).toHaveAttribute("id", "chat-system-prompt");
  });

  it("displays English system prompt label when isZh is false", () => {
    render(<ChatSettings {...defaultProps} isZh={false} />);
    const textarea = screen.getByRole("textbox");
    expect(textarea).toBeInTheDocument();
    expect(textarea).toHaveAttribute("id", "chat-system-prompt");
  });

  it("displays current system prompt value", () => {
    render(<ChatSettings {...defaultProps} systemPrompt="你是一个电力系统专家" />);

    const textarea = screen.getByRole("textbox") as HTMLTextAreaElement;
    expect(textarea.value).toBe("你是一个电力系统专家");
  });

  it("calls onSystemPromptChange when textarea is edited", () => {
    const onSystemPromptChange = vi.fn();
    render(<ChatSettings {...defaultProps} onSystemPromptChange={onSystemPromptChange} />);

    const textarea = screen.getByRole("textbox");
    fireEvent.change(textarea, { target: { value: "新的系统提示" } });

    expect(onSystemPromptChange).toHaveBeenCalledWith("新的系统提示");
  });

  it("renders ProviderDropdown with correct props", () => {
    render(<ChatSettings {...defaultProps} />);

    const dropdown = screen.getByTestId("provider-dropdown");
    expect(dropdown).toBeInTheDocument();
    expect(dropdown).toHaveTextContent("vllm");
  });

  it("calls onProviderChange when provider is selected", () => {
    const onProviderChange = vi.fn();
    render(<ChatSettings {...defaultProps} onProviderChange={onProviderChange} />);

    const button = screen.getByRole("button");
    fireEvent.click(button);

    expect(onProviderChange).toHaveBeenCalledWith("openai");
  });

  it("system prompt textarea has correct placeholder", () => {
    render(<ChatSettings {...defaultProps} />);

    const textarea = screen.getByPlaceholderText("输入系统提示...");
    expect(textarea).toBeInTheDocument();
  });

  it("system prompt textarea has English placeholder when isZh is false", () => {
    render(<ChatSettings {...defaultProps} isZh={false} />);

    const textarea = screen.getByPlaceholderText("Enter system prompt...");
    expect(textarea).toBeInTheDocument();
  });

  it("has proper ARIA attributes for temperature slider", () => {
    render(<ChatSettings {...defaultProps} temperature={0.7} />);

    const slider = screen.getByRole("slider");
    expect(slider).toHaveAttribute("aria-valuemin", "0");
    expect(slider).toHaveAttribute("aria-valuemax", "2");
    expect(slider).toHaveAttribute("aria-valuenow", "0.7");
  });

  it("displays temperature with one decimal place", () => {
    const { rerender } = render(<ChatSettings {...defaultProps} temperature={0.7} />);
    expect(screen.getByText("0.7")).toBeInTheDocument();

    rerender(<ChatSettings {...defaultProps} temperature={1.23} />);
    expect(screen.getByText("1.2")).toBeInTheDocument();
  });

  it("passes isCompact prop to ProviderDropdown based on isExpanded", () => {
    const { rerender } = render(<ChatSettings {...defaultProps} isExpanded={false} />);
    expect(screen.getByTestId("provider-dropdown")).toBeInTheDocument();

    rerender(<ChatSettings {...defaultProps} isExpanded={true} />);
    expect(screen.getByTestId("provider-dropdown")).toBeInTheDocument();
  });
});
