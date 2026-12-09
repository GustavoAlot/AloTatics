import { afterEach, beforeEach, expect, test, vi } from "vitest";
import { waitForPortfolioApi } from "@/shared/readiness";

const fetchMock = vi.fn();
beforeEach(() => {
  vi.useFakeTimers();
  vi.stubGlobal("fetch", fetchMock);
  fetchMock.mockReset();
});
afterEach(() => {
  vi.useRealTimers();
  vi.unstubAllGlobals();
});
const ready = () =>
  new Response(JSON.stringify({ status: "ready", schema: "portfolio-v1" }), {
    headers: { "Content-Type": "application/json" },
  });

test("a sleeping host can return HTML and 503 before the snapshot becomes ready", async () => {
  fetchMock
    .mockResolvedValueOnce(new Response("Loading", { status: 503 }))
    .mockResolvedValueOnce(
      new Response("<html>Starting</html>", { headers: { "Content-Type": "text/html" } }),
    )
    .mockResolvedValueOnce(ready());
  const result = waitForPortfolioApi(new AbortController().signal);
  await vi.advanceTimersByTimeAsync(6000);
  await result;
  expect(fetchMock).toHaveBeenCalledTimes(3);
  for (const [url, options] of fetchMock.mock.calls) {
    expect(url).toMatch(/\/health\/ready$/);
    expect(options.method).toBeUndefined();
    expect(options.credentials).toBe("omit");
  }
});

test("cancellation stops polling without sending another request", async () => {
  fetchMock.mockResolvedValue(new Response("Starting", { status: 503 }));
  const controller = new AbortController();
  const result = waitForPortfolioApi(controller.signal);
  const rejected = expect(result).rejects.toMatchObject({ code: "cancelled" });
  await vi.advanceTimersByTimeAsync(100);
  controller.abort();
  await rejected;
  await vi.advanceTimersByTimeAsync(90000);
  expect(fetchMock).toHaveBeenCalledTimes(1);
});

test("wrong/private services fail before profile lookup, rather than being polled", async () => {
  fetchMock.mockResolvedValue(
    new Response(JSON.stringify({ status: "ready", schema: "0009" }), {
      headers: { "Content-Type": "application/json" },
    }),
  );
  await expect(waitForPortfolioApi(new AbortController().signal)).rejects.toMatchObject({
    code: "wrong_service",
  });
  expect(fetchMock).toHaveBeenCalledTimes(1);
});

test("unavailable readiness has a finite ninety-second budget and supports manual retry", async () => {
  fetchMock.mockImplementation(async () => new Response("Starting", { status: 503 }));
  const result = waitForPortfolioApi(new AbortController().signal);
  const rejected = expect(result).rejects.toMatchObject({ code: "service_warming_up" });
  await vi.advanceTimersByTimeAsync(90000);
  await rejected;
  expect(fetchMock.mock.calls.length).toBeLessThanOrEqual(31);
  fetchMock.mockResolvedValueOnce(ready());
  await waitForPortfolioApi(new AbortController().signal);
});
