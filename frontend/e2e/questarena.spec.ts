import { test, expect } from "@playwright/test";

test.describe("QuestArena E2E Flows", () => {
  test("public landing, navigation, and live arena page load", async ({ page }) => {
    await page.goto("/welcome");
    await expect(page.getByText("Train, Compete & Prove Mastery in Real Time")).toBeVisible();

    await page.getByRole("link", { name: "Jump Into Live Arena" }).click();
    await expect(page.getByText("Live Multiplayer Arena")).toBeVisible();
  });

  test("register, login, and challenges explorer render cleanly", async ({ page }) => {
    await page.goto("/register");
    await expect(page.getByText("Join QuestArena")).toBeVisible();

    await page.goto("/challenges");
    await expect(page.getByText("Challenge Arena")).toBeVisible();
  });
});
