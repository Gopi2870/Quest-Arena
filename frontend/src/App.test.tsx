import { render, screen } from "@testing-library/react";
import { describe, it, expect } from "vitest";
import App from "./App";

describe("QuestArena App", () => {
  it("renders QuestArena brand and live arena CTA", () => {
    render(<App />);
    expect(screen.getByText("QuestArena")).toBeInTheDocument();
    expect(screen.getByText("Enter the QuestArena")).toBeInTheDocument();
  });
});
