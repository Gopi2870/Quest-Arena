import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { afterEach, describe, expect, it, vi } from "vitest";
import { NotificationsPage } from "./NotificationsPage";

describe("Batch #7 Frontend Integration Tests", () => {
  afterEach(() => {
    localStorage.clear();
    vi.restoreAllMocks();
  });

  it("renders NotificationsPage Clear Read button and clears read notifications", async () => {
    let cleared = false;
    vi.stubGlobal(
      "fetch",
      vi.fn().mockImplementation(async (input: RequestInfo | URL, init?: RequestInit) => {
        const url = String(input);
        if (url.includes("/notifications/clear-read") && init?.method === "DELETE") {
          cleared = true;
          return new Response(JSON.stringify({ status: "cleared", deleted: 1 }), { status: 200 });
        }
        if (url.includes("/notifications/preferences")) {
          return new Response(
            JSON.stringify({
              email_enabled: true,
              xp_alerts: true,
              tournament_alerts: true,
              review_alerts: true,
              marketing_emails: false,
            }),
            { status: 200 }
          );
        }
        if (url.includes("/notifications")) {
          return new Response(
            JSON.stringify({
              unread_count: 1,
              items: cleared
                ? [
                    {
                      id: 1,
                      category: "system",
                      title: "Unread Alert",
                      message: "Still unread",
                      link: "",
                      is_read: false,
                      created_at: "2026-01-01T00:00:00Z",
                    },
                  ]
                : [
                    {
                      id: 1,
                      category: "system",
                      title: "Unread Alert",
                      message: "Still unread",
                      link: "",
                      is_read: false,
                      created_at: "2026-01-01T00:00:00Z",
                    },
                    {
                      id: 2,
                      category: "xp_earned",
                      title: "Old XP",
                      message: "+50 XP",
                      link: "",
                      is_read: true,
                      created_at: "2026-01-01T00:00:00Z",
                    },
                  ],
            }),
            { status: 200 }
          );
        }
        return new Response(JSON.stringify([]), { status: 200 });
      })
    );

    render(
      <MemoryRouter>
        <NotificationsPage />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText("Old XP")).toBeInTheDocument();
    });
    fireEvent.click(screen.getByRole("button", { name: /Clear Read/i }));

    await waitFor(() => {
      expect(screen.getByText("Cleared 1 read notification(s).")).toBeInTheDocument();
    });
    expect(screen.queryByText("Old XP")).not.toBeInTheDocument();
    expect(screen.getByText("Unread Alert")).toBeInTheDocument();
  });

  it("toggles notification preference on NotificationsPage", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockImplementation(async (input: RequestInfo | URL, init?: RequestInit) => {
        const url = String(input);
        if (url.includes("/notifications/preferences") && init?.method === "PUT") {
          return new Response(
            JSON.stringify({
              email_enabled: false,
              xp_alerts: true,
              tournament_alerts: true,
              review_alerts: true,
              marketing_emails: false,
            }),
            { status: 200 }
          );
        }
        if (url.includes("/notifications/preferences")) {
          return new Response(
            JSON.stringify({
              email_enabled: true,
              xp_alerts: true,
              tournament_alerts: true,
              review_alerts: true,
              marketing_emails: false,
            }),
            { status: 200 }
          );
        }
        if (url.includes("/notifications")) {
          return new Response(JSON.stringify({ unread_count: 0, items: [] }), { status: 200 });
        }
        return new Response(JSON.stringify([]), { status: 200 });
      })
    );

    render(
      <MemoryRouter>
        <NotificationsPage />
      </MemoryRouter>
    );

    const checkboxes = await screen.findAllByRole("checkbox");
    expect(checkboxes.length).toBeGreaterThan(0);
    fireEvent.click(checkboxes[0]);

    await waitFor(() => {
      expect(screen.getByText("Notification preferences saved.")).toBeInTheDocument();
    });
  });
});
