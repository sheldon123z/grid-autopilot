import { render, screen, waitFor, fireEvent } from "@testing-library/react";
import { vi, describe, it, expect, beforeEach } from "vitest";
import { BrowserRouter } from "react-router-dom";

vi.mock("framer-motion", () => ({
  motion: {
    div: ({ children, ...props }: { children?: React.ReactNode; [key: string]: unknown }) => {
      const { variants, initial, animate, exit, whileHover, whileTap, layout, ...validProps } = props;
      return <div {...validProps}>{children}</div>;
    },
    span: ({ children, ...props }: { children?: React.ReactNode; [key: string]: unknown }) => {
      const { variants, initial, animate, exit, ...validProps } = props;
      return <span {...validProps}>{children}</span>;
    },
  },
  AnimatePresence: ({ children }: { children: React.ReactNode }) => <>{children}</>,
}));

global.fetch = vi.fn().mockImplementation((url: string) => {
  if (url.includes("/graphs")) {
    return Promise.resolve({
      ok: true,
      json: () =>
        Promise.resolve({
          graphs: [
            {
              id: "graph-001",
              name: "测试任务图谱",
              status: "running",
              task_count: 5,
              completion_percentage: 60,
              created_at: new Date().toISOString(),
              updated_at: new Date().toISOString(),
            },
          ],
          total: 1,
        }),
    });
  }
  if (url.includes("/templates")) {
    return Promise.resolve({
      ok: true,
      json: () => Promise.resolve({ templates: {} }),
    });
  }
  return Promise.resolve({ ok: true, json: () => Promise.resolve({}) });
});

import { TaskGraph } from "../TaskGraph";

const renderWithRouter = (component: React.ReactNode) => {
  return render(<BrowserRouter>{component}</BrowserRouter>);
};

describe("TaskGraph", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("renders the page title", async () => {
    renderWithRouter(<TaskGraph />);
    
    await waitFor(() => {
      expect(screen.getByText("任务图谱")).toBeInTheDocument();
    });
  });

  it("renders the subtitle", async () => {
    renderWithRouter(<TaskGraph />);
    
    await waitFor(() => {
      expect(screen.getByText(/DAG任务建模与调度管理/)).toBeInTheDocument();
    });
  });

  it("renders create graph button", async () => {
    renderWithRouter(<TaskGraph />);
    
    await waitFor(() => {
      expect(screen.getByText("创建图谱")).toBeInTheDocument();
    });
  });

  it("renders task graph list section", async () => {
    renderWithRouter(<TaskGraph />);
    
    await waitFor(() => {
      expect(screen.getByText("任务图谱列表")).toBeInTheDocument();
    });
  });

  it("calls fetch to load graphs", async () => {
    renderWithRouter(<TaskGraph />);
    
    await waitFor(() => {
      expect(global.fetch).toHaveBeenCalled();
    });
  });

  it("opens create modal when clicking create button", async () => {
    renderWithRouter(<TaskGraph />);
    
    await waitFor(() => {
      expect(screen.getByText("创建图谱")).toBeInTheDocument();
    });
    
    fireEvent.click(screen.getByText("创建图谱"));
    
    await waitFor(() => {
      expect(screen.getByText("创建任务图谱")).toBeInTheDocument();
    });
  });

  it("shows select prompt when no graph selected", async () => {
    renderWithRouter(<TaskGraph />);
    
    await waitFor(() => {
      expect(screen.getByText(/选择一个任务图谱查看详情/)).toBeInTheDocument();
    });
  });
});
