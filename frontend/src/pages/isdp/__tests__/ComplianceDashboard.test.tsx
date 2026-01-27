import { render, screen, waitFor, cleanup, act } from "@testing-library/react";
import { vi, describe, it, expect, beforeEach, afterEach } from "vitest";
import { BrowserRouter } from "react-router-dom";
import React from "react";

const mockFeedbackApi = {
  getSummary: vi.fn().mockResolvedValue({
    total: 150,
    ratingsAvg: 4.2,
    correctionRate: 0.15,
    rejectionRate: 0.05,
  }),
  getRecent: vi.fn().mockResolvedValue([]),
};

vi.mock("../../services/feedbackApi", () => ({
  feedbackApi: mockFeedbackApi,
}));

import { ComplianceDashboard } from "../ComplianceDashboard";

const renderWithRouter = (component: React.ReactNode) => {
  return render(<BrowserRouter>{component}</BrowserRouter>);
};

describe("ComplianceDashboard", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    mockFeedbackApi.getSummary.mockResolvedValue({
      total: 150,
      ratingsAvg: 4.2,
      correctionRate: 0.15,
      rejectionRate: 0.05,
    });
    mockFeedbackApi.getRecent.mockResolvedValue([]);
  });

  afterEach(() => {
    cleanup();
  });

  it("renders the page title", async () => {
    renderWithRouter(<ComplianceDashboard />);
    
    await waitFor(() => {
      expect(screen.getByText("合规反馈看板")).toBeInTheDocument();
    });
  });

  it("renders the subtitle", async () => {
    renderWithRouter(<ComplianceDashboard />);
    
    await waitFor(() => {
      expect(screen.getByText(/聚合用户反馈与合规指标/)).toBeInTheDocument();
    });
  });

  it("renders metric labels", async () => {
    renderWithRouter(<ComplianceDashboard />);
    
    await waitFor(() => {
      expect(screen.getByText("反馈总量")).toBeInTheDocument();
    });
    
    expect(screen.getByText("平均评分")).toBeInTheDocument();
    expect(screen.getByText("修正率")).toBeInTheDocument();
    expect(screen.getByText("拒绝率")).toBeInTheDocument();
  });

  it("renders recent feedback section", async () => {
    renderWithRouter(<ComplianceDashboard />);
    
    await waitFor(() => {
      expect(screen.getByText("最新反馈记录")).toBeInTheDocument();
    });
  });

  it("shows time period label", async () => {
    renderWithRouter(<ComplianceDashboard />);
    
    await waitFor(() => {
      expect(screen.getAllByText("最近30天汇总").length).toBeGreaterThan(0);
    });
  });

  it("renders feedback table headers", async () => {
    renderWithRouter(<ComplianceDashboard />);
    
    await waitFor(() => {
      expect(screen.getByText("时间")).toBeInTheDocument();
    });
    
    expect(screen.getByText("类型")).toBeInTheDocument();
    expect(screen.getByText("评分/原因")).toBeInTheDocument();
    expect(screen.getByText("会话")).toBeInTheDocument();
  });
});
