import { z } from "zod";
import { request } from "@/shared/http";
import {
  conversationSchema,
  conversationDetailSchema,
  coachTurnSchema,
} from "@/features/coach/contracts";
import type { Filters } from "@/features/analytics/contracts";
import { analysisQuery } from "@/features/analytics/query";
function conversationsPath(playerId: string) {
  return `/api/players/${encodeURIComponent(playerId)}/conversations`;
}
export const fetchConversations = (playerId: string, signal?: AbortSignal) =>
  request(conversationsPath(playerId), z.array(conversationSchema), { signal });
export const fetchConversation = (playerId: string, id: string, signal?: AbortSignal) =>
  request(`${conversationsPath(playerId)}/${encodeURIComponent(id)}`, conversationDetailSchema, {
    signal,
  });
export const createConversation = (playerId: string, filters: Filters) =>
  request(conversationsPath(playerId), conversationSchema, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ filters: { ...analysisQuery(filters), refresh: false } }),
  });
export const sendCoachMessage = (
  playerId: string,
  conversationId: string,
  message: { request_id: string; message: string },
) =>
  request(
    `${conversationsPath(playerId)}/${encodeURIComponent(conversationId)}/messages`,
    coachTurnSchema,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(message),
    },
  );
