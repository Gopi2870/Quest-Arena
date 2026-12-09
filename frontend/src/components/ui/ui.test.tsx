import { render, screen, fireEvent } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { describe, it, expect, vi } from "vitest";
import { Button } from "./Button";
import { Card } from "./Card";
import { Badge } from "./Badge";
import { Alert } from "./Alert";
import { EmptyState } from "./EmptyState";
import { DataTable } from "./DataTable";
import { Tabs } from "./Tabs";
import { StatCard } from "./StatCard";
import { ProgressBar } from "./ProgressBar";
import { ErrorBoundary } from "./ErrorBoundary";
import { LandingPage } from "../../pages/LandingPage";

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

  it("renders DataTable, Tabs, StatCard, and ProgressBar", () => {
    const onTab = vi.fn();
    render(
      <div>
        <StatCard label="XP" value={1250} hint="Level 3" />
        <ProgressBar value={50} max={100} label="Progress" />
        <Tabs
          tabs={[
            { id: "a", label: "Tab A" },
            { id: "b", label: "Tab B" },
          ]}
          active="a"
          onChange={onTab}
        />
        <DataTable
          columns={[{ key: "name", header: "Name", render: (r: { id: number; name: string }) => r.name }]}
          rows={[{ id: 1, name: "Alpha" }]}
          keyExtractor={(r) => r.id}
        />
      </div>
    );

    expect(screen.getByText("1250")).toBeInTheDocument();
    expect(screen.getByText("50%")).toBeInTheDocument();
    expect(screen.getByText("Alpha")).toBeInTheDocument();
    fireEvent.click(screen.getByText("Tab B"));
    expect(onTab).toHaveBeenCalledWith("b");
  });

  it("renders LandingPage sections and CTAs", () => {
    render(
      <MemoryRouter>
        <LandingPage />
      </MemoryRouter>
    );
    expect(screen.getByText("Train, Compete & Prove Mastery in Real Time")).toBeInTheDocument();
    expect(screen.getByText("Coding Sandbox")).toBeInTheDocument();
    expect(screen.getByText("Live Multiplayer Blitz")).toBeInTheDocument();
  });

  it("renders ErrorBoundary fallback when a child throws", () => {
    const spy = vi.spyOn(console, "error").mockImplementation(() => {});
    const Broken = () => {
      throw new Error("Boom");
    };
    render(
      <ErrorBoundary fallbackTitle="Widget crashed">
        <Broken />
      </ErrorBoundary>
    );
    expect(screen.getByRole("alert")).toBeInTheDocument();
    expect(screen.getByText("Widget crashed")).toBeInTheDocument();
    expect(screen.getByText("Boom")).toBeInTheDocument();
    spy.mockRestore();
  });
});
