import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import {
  ApiError,
  apiRequest,
  clearStoredTokens,
  getCachedRequest,
  getStoredToken,
  invalidateCachePrefix,
  setStoredTokens,
} from "./client";

describe("API Client Resilience", () => {
  beforeEach(() => {
    localStorage.clear();
    invalidateCachePrefix("/");
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("refreshes expired access token on 401 and retries once", async () => {
    setStoredTokens("expired-access", "valid-refresh");

    const fetchMock = vi
      .fn()
      .mockResolvedValueOnce(new Response(JSON.stringify({ detail: "Token expired" }), { status: 401 }))
      .mockResolvedValueOnce(
        new Response(
          JSON.stringify({ access_token: "fresh-access", refresh_token: "fresh-refresh" }),
          { status: 200 }
        )
      )
      .mockResolvedValueOnce(new Response(JSON.stringify({ ok: true }), { status: 200 }));

    vi.stubGlobal("fetch", fetchMock);

    const data = await apiRequest<{ ok: boolean }>("/auth/me");
    expect(data.ok).toBe(true);
    expect(getStoredToken()).toBe("fresh-access");
    expect(fetchMock).toHaveBeenCalledTimes(3);
  });

  it("clears tokens and throws ApiError when refresh fails", async () => {
    setStoredTokens("expired-access", "bad-refresh");

    const fetchMock = vi
      .fn()
      .mockResolvedValueOnce(new Response(JSON.stringify({ detail: "Unauthorized" }), { status: 401 }))
      .mockResolvedValueOnce(new Response(JSON.stringify({ detail: "Invalid refresh" }), { status: 401 }));

    vi.stubGlobal("fetch", fetchMock);

    await expect(apiRequest("/auth/me")).rejects.toBeInstanceOf(ApiError);
    expect(getStoredToken()).toBeNull();
    clearStoredTokens();
  });

  it("caches GET responses and invalidates by prefix", async () => {
    const fetchMock = vi
      .fn()
      .mockImplementation(async () => new Response(JSON.stringify({ items: [1, 2] }), { status: 200 }));
    vi.stubGlobal("fetch", fetchMock);

    const first = await getCachedRequest<{ items: number[] }>("/challenges", 10_000);
    const second = await getCachedRequest<{ items: number[] }>("/challenges", 10_000);
    expect(first.items).toEqual([1, 2]);
    expect(second.items).toEqual([1, 2]);
    expect(fetchMock).toHaveBeenCalledTimes(1);

    invalidateCachePrefix("/challenges");
    await getCachedRequest<{ items: number[] }>("/challenges", 10_000);
    expect(fetchMock).toHaveBeenCalledTimes(2);
  });
});
