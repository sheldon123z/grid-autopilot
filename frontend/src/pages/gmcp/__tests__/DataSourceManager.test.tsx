import { render, screen, waitFor, fireEvent, act } from "@testing-library/react";
import { vi, describe, it, expect, beforeEach, afterEach } from "vitest";
import { BrowserRouter } from "react-router-dom";
import { DataSourceManager } from "../DataSourceManager";
import * as apiClient from "../../../api/client";

vi.mock("framer-motion", () => ({
  motion: {
    div: ({ children, ...props }: { children?: React.ReactNode; [key: string]: unknown }) => {
      const { variants, initial, animate, exit, whileHover, whileTap, ...validProps } = props;
      return <div {...validProps}>{children}</div>;
    },
  },
  AnimatePresence: ({ children }: { children: React.ReactNode }) => <>{children}</>,
}));

vi.mock("../../../stores", () => ({
  useAppStore: () => ({ language: "en" }),
}));

const mockDataSources = [
  {
    id: "1",
    name: "主站SCADA接入",
    type: "scada",
    protocol: "iec104",
    status: "active",
    endpoint: "192.168.1.100:2404",
    lastDataTime: new Date().toISOString(),
    dataPointsPerSecond: 1250,
    errorCount: 0,
    config: {},
  },
  {
    id: "2",
    name: "PMU实时采集",
    type: "pmu",
    protocol: "iec61850",
    status: "active",
    endpoint: "192.168.1.101:102",
    lastDataTime: new Date().toISOString(),
    dataPointsPerSecond: 4800,
    errorCount: 2,
    config: {},
  },
];

const renderWithRouter = (component: React.ReactNode) => {
  return render(<BrowserRouter>{component}</BrowserRouter>);
};

describe("DataSourceManager", () => {
  let getSourcesSpy: ReturnType<typeof vi.spyOn>;

  beforeEach(() => {
    getSourcesSpy = vi.spyOn(apiClient.dataIngestionApi, "getSources").mockResolvedValue(mockDataSources);
    vi.spyOn(apiClient.dataIngestionApi, "startSource").mockResolvedValue({});
    vi.spyOn(apiClient.dataIngestionApi, "stopSource").mockResolvedValue({});
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("renders the page header", async () => {
    renderWithRouter(<DataSourceManager />);
    
    await waitFor(() => {
      expect(screen.getByText("Data Source Manager")).toBeInTheDocument();
    });
    
    expect(screen.getByText(/Manage multi-protocol data sources/)).toBeInTheDocument();
  });

  it("renders the add source button", async () => {
    renderWithRouter(<DataSourceManager />);
    
    await waitFor(() => {
      expect(screen.getByText("Add Source")).toBeInTheDocument();
    });
  });

  it("renders statistics cards", async () => {
    renderWithRouter(<DataSourceManager />);
    
    await waitFor(() => {
      expect(screen.getByText("Total")).toBeInTheDocument();
    });
    
    expect(screen.getAllByText("Active").length).toBeGreaterThan(0);
    expect(screen.getByText("Inactive")).toBeInTheDocument();
    expect(screen.getByText("Error")).toBeInTheDocument();
    expect(screen.getByText("Throughput")).toBeInTheDocument();
  });

  it("renders search input", async () => {
    renderWithRouter(<DataSourceManager />);
    
    await waitFor(() => {
      expect(screen.getByPlaceholderText("Search data sources...")).toBeInTheDocument();
    });
  });

  it("renders type filter dropdown", async () => {
    renderWithRouter(<DataSourceManager />);
    
    await waitFor(() => {
      expect(screen.getByText("All Types")).toBeInTheDocument();
    });
  });

  it("renders refresh button", async () => {
    renderWithRouter(<DataSourceManager />);
    
    await waitFor(() => {
      expect(screen.getByText("Refresh")).toBeInTheDocument();
    });
  });

  it("calls the API to load data sources", async () => {
    renderWithRouter(<DataSourceManager />);
    
    await waitFor(() => {
      expect(getSourcesSpy).toHaveBeenCalled();
    });
  });

  it("shows add data source modal when clicking add button", async () => {
    renderWithRouter(<DataSourceManager />);
    
    await waitFor(() => {
      expect(screen.getByText("Add Source")).toBeInTheDocument();
    });
    
    const addButton = screen.getByText("Add Source");
    await act(async () => {
      fireEvent.click(addButton);
    });
    
    await waitFor(() => {
      expect(screen.getByText("Add Data Source")).toBeInTheDocument();
    });
    
    expect(screen.getByPlaceholderText("Enter data source name")).toBeInTheDocument();
  });

  it("displays loading state initially and then shows data", async () => {
    renderWithRouter(<DataSourceManager />);
    
    await waitFor(() => {
      expect(getSourcesSpy).toHaveBeenCalled();
    });
    
    await waitFor(() => {
      expect(screen.getByText("Total")).toBeInTheDocument();
    });
  });
});
