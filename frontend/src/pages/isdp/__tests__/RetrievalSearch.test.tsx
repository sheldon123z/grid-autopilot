import { render, screen } from "@testing-library/react";
import { RetrievalSearch } from "../RetrievalSearch";

describe("RetrievalSearch", () => {
  it("renders the page with header and search input", () => {
    render(<RetrievalSearch />);

    expect(screen.getByText("Knowledge Retrieval Center")).toBeInTheDocument();
    expect(screen.getByPlaceholderText("Enter question or keywords...")).toBeInTheDocument();
    expect(screen.getAllByRole("button", { name: /Search/i }).length).toBeGreaterThan(0);
  });
});
