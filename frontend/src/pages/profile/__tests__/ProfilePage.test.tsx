import { render, screen, act } from "@testing-library/react";
import { vi, beforeEach, afterEach, describe, it, expect } from "vitest";
import { BrowserRouter } from "react-router-dom";
import { ProfilePage } from "../ProfilePage";

vi.mock("../../../api/userApi", () => ({
  userApi: {
    updateProfile: vi.fn(),
  },
}));

vi.mock("../../../api/authApi", () => ({
  authApi: {
    changePassword: vi.fn(),
  },
}));

vi.mock("../../../utils/passwordStrength", () => ({
  validatePassword: (password: string) => ({
    isValid: password.length >= 8,
    score: password.length >= 8 ? 4 : 1,
    feedback: password.length < 8 ? ["Password must be at least 8 characters"] : [],
  }),
}));

vi.mock("../../../components/ui/FormInput", () => ({
  TextInput: ({ label, value, onChange, error, placeholder, helperText, icon }: {
    label: string;
    value: string;
    onChange: (e: React.ChangeEvent<HTMLInputElement>) => void;
    error?: string;
    placeholder?: string;
    helperText?: string;
    icon?: React.ReactNode;
  }) => (
    <div>
      <label>{label}</label>
      <input
        type="text"
        value={value}
        onChange={onChange}
        placeholder={placeholder}
        data-testid={`input-${label.toLowerCase().replace(/\s/g, "-")}`}
      />
      {error && <span className="error">{error}</span>}
      {helperText && <span className="helper">{helperText}</span>}
    </div>
  ),
  PasswordInput: ({ label, value, onChange, error }: {
    label: string;
    value: string;
    onChange: (e: React.ChangeEvent<HTMLInputElement>) => void;
    error?: string;
  }) => (
    <div>
      <label>{label}</label>
      <input
        type="password"
        value={value}
        onChange={onChange}
        data-testid={`input-${label.toLowerCase().replace(/\s/g, "-")}`}
      />
      {error && <span className="error">{error}</span>}
    </div>
  ),
}));

vi.mock("../../../components/auth/PasswordStrength", () => ({
  PasswordStrength: ({ password }: { password: string }) => (
    <div data-testid="password-strength">Password strength: {password.length >= 8 ? "Strong" : "Weak"}</div>
  ),
}));

const mockUser = {
  id: 1,
  username: "testuser",
  email: "test@example.com",
  full_name: "Test User",
  phone: "1234567890",
  avatar_url: "https://example.com/avatar.jpg",
  is_active: true,
  organization_id: 1,
  roles: ["admin", "operator"],
  permissions: ["read", "write"],
  current_organization: {
    id: 1,
    name: "Test Organization",
    slug: "test-org",
    description: "A test organization",
    logo_url: null,
    settings: {},
    is_active: true,
    created_at: "2024-01-01",
    updated_at: "2024-01-01",
  },
  organizations: [],
  last_login_at: "2024-01-15T10:00:00Z",
  created_at: "2024-01-01T00:00:00Z",
  updated_at: "2024-01-15T00:00:00Z",
};

vi.mock("../../../stores/authStore", () => ({
  useAuthStore: () => ({
    user: mockUser,
    updateUser: vi.fn(),
  }),
}));

const renderWithRouter = (component: React.ReactNode) => {
  return render(<BrowserRouter>{component}</BrowserRouter>);
};

describe("ProfilePage", () => {
  beforeEach(() => {
    vi.useFakeTimers();
  });

  afterEach(() => {
    vi.useRealTimers();
    vi.clearAllMocks();
  });

  it("renders the profile page with title", async () => {
    renderWithRouter(<ProfilePage />);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(100);
    });

    expect(screen.getByText("My Profile")).toBeInTheDocument();
  });

  it("renders user information section", async () => {
    renderWithRouter(<ProfilePage />);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(100);
    });

    expect(screen.getByText("Basic Information")).toBeInTheDocument();
  });

  it("renders change password section", async () => {
    renderWithRouter(<ProfilePage />);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(100);
    });

    // Use heading role to find the section title (not the button)
    expect(screen.getByRole("heading", { name: /change password/i })).toBeInTheDocument();
  });

  it("renders assigned roles section", async () => {
    renderWithRouter(<ProfilePage />);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(100);
    });

    expect(screen.getByText("Assigned Roles")).toBeInTheDocument();
    expect(screen.getByText("admin")).toBeInTheDocument();
    expect(screen.getByText("operator")).toBeInTheDocument();
  });

  it("renders organization section", async () => {
    renderWithRouter(<ProfilePage />);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(100);
    });

    expect(screen.getByText("Organization")).toBeInTheDocument();
    expect(screen.getByText("Test Organization")).toBeInTheDocument();
  });

  it("renders account information section", async () => {
    renderWithRouter(<ProfilePage />);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(100);
    });

    expect(screen.getByText("Account Information")).toBeInTheDocument();
    expect(screen.getByText("Username")).toBeInTheDocument();
    expect(screen.getByText("Account Status")).toBeInTheDocument();
  });

  it("renders save changes button", async () => {
    renderWithRouter(<ProfilePage />);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(100);
    });

    expect(screen.getByText("Save Changes")).toBeInTheDocument();
  });

  it("renders change password button", async () => {
    renderWithRouter(<ProfilePage />);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(100);
    });

    expect(screen.getByRole("button", { name: /change password/i })).toBeInTheDocument();
  });
});
