import { render, screen } from "@testing-library/react";
import { describe, it, expect } from "vitest";
import { Button } from "./Button";
import { Card } from "./Card";
import { Badge } from "./Badge";
import { Alert } from "./Alert";
import { EmptyState } from "./EmptyState";

describe("UI Component Library", () => {
  it("renders Button, Card, Badge, Alert, and EmptyState", () => {
    render(
      <div>
        <Card title="Test Card" subtitle="Sub">
          <Badge tone="emerald">Active</Badge>
          <Alert tone="success">Saved!</Alert>
          <Button>Click Me</Button>
          <EmptyState title="Nothing here" description="Try adding items." />
        </Card>
      </div>
    );

    expect(screen.getByText("Test Card")).toBeInTheDocument();
    expect(screen.getByText("Active")).toBeInTheDocument();
    expect(screen.getByText("Saved!")).toBeInTheDocument();
    expect(screen.getByText("Click Me")).toBeInTheDocument();
    expect(screen.getByText("Nothing here")).toBeInTheDocument();
  });
});
