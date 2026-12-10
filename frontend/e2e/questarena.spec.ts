import { test, expect } from "@playwright/test";

test.describe("QuestArena Full-Stack E2E Flows", () => {
  test("public landing, navigation, and live arena page load", async ({ page }) => {
    await page.goto("/welcome");
    await expect(page.getByText("Train, Compete & Prove Mastery in Real Time")).toBeVisible();

    await page.getByRole("link", { name: "Jump Into Live Arena" }).click();
    await expect(page.getByText("Live Multiplayer Arena")).toBeVisible();
  });

  test("register user, claim daily check-in, persist session, and explore core arenas", async ({ page }) => {
    const pageErrors: string[] = [];
    page.on("pageerror", (err) => pageErrors.push(err.message));

    const suffix = Date.now();
    await page.goto("/register");
    await expect(page.getByText("Join QuestArena")).toBeVisible();

    await page.getByLabel("Email").fill(`pw_${suffix}@questarena.dev`);
    await page.getByLabel("Username").fill(`pwuser_${suffix}`);
    await page.getByLabel("Full Name").fill("Playwright Competitor");
    await page.getByLabel("Password").fill("Password123!");
    await page.getByRole("button", { name: /Create Account/i }).click();

    await expect(page).toHaveURL(/\/$/);
    await expect(page.getByText(/Ready for Battle/i)).toBeVisible();

    // Session persistence across reload
    await page.reload();
    await expect(page).toHaveURL(/\/$/);
    await expect(page.getByText(/Ready for Battle/i)).toBeVisible();

    // Daily check-in on Dashboard
    await page.getByRole("button", { name: /Daily Check-In/i }).click();
    await expect(page.getByText(/daily check-in XP/i)).toBeVisible();

    // Challenge discovery
    await page.goto("/challenges");
    await expect(page.getByText("Challenge Arena")).toBeVisible();

    // Aptitude Workspace
    await page.goto("/aptitude");
    await expect(page.getByText(/Aptitude/i).first()).toBeVisible({ timeout: 10000 });

    // AI Mentor & Studio
    await page.goto("/ai");
    await expect(page.getByText(/AI/i).first()).toBeVisible({ timeout: 10000 });

    // Leaderboards & XP Reward Store
    await page.goto("/leaderboard");
    await expect(page.getByText("Global Leaderboard")).toBeVisible();
    await expect(page.getByText("XP Reward Store")).toBeVisible();

    // Tournaments, Organizations, Portfolio, Notifications, Billing
    await page.goto("/tournaments");
    await expect(page.getByRole("heading", { name: "Tournaments" })).toBeVisible();

    await page.goto("/organizations");
    await expect(page.getByText(/Organization Ecosystem/)).toBeVisible({ timeout: 10000 });

    await page.goto("/portfolio");
    await expect(page.getByText(/Portfolio/i).first()).toBeVisible({ timeout: 10000 });

    await page.goto("/notifications");
    await expect(page.getByText("Direct Messages")).toBeVisible({ timeout: 10000 });

    await page.goto("/billing");
    await expect(page.getByText("Hosted Paid Events & Tickets")).toBeVisible({ timeout: 10000 });

    expect(pageErrors).toEqual([]);
  });
});
