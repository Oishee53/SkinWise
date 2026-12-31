// The only place that calls the API. schema.d.ts is generated: run `make types`.
import type { components } from "./schema";

export type Health = components["schemas"]["HealthResponse"];
export type User = components["schemas"]["UserResponse"];
export type AgeBand = components["schemas"]["AgeBand"];
export type AdultAgeBand = Exclude<AgeBand, "under-18">;
export type Answer = components["schemas"]["Answer"];
export type Condition = components["schemas"]["Condition"];
export type HealthAnswers = components["schemas"]["HealthBody"];
export type LatestAnswers = components["schemas"]["LatestAnswersResponse"];
export type AssessmentResult = components["schemas"]["AssessmentResponse"];
export type Outcome = AssessmentResult["outcome"];
export type ProfileResponse = components["schemas"]["ProfileResponse"];
export type ProfileInput = components["schemas"]["ProfileInput"];
export type SkinType = components["schemas"]["SkinType"];
export type Tri = components["schemas"]["Tri"];
export type Concern = components["schemas"]["Concern"];
export type Weather = components["schemas"]["Weather"];
type ErrorBody = components["schemas"]["ErrorBody"];

const TIMEOUT_MS = 10_000;
/** Calls that may wait for the AI. The API falls back to code by itself after at most 90 s
 * (30 s for the shortlists, 2 x 30 s to compose), so the browser must not give up earlier. */
const AI_TIMEOUT_MS = 100_000;
const UNAVAILABLE = "SkinWise is not available right now. Wait a minute and try again.";

/** An error answer from the API: code, message and next_action. */
export class ApiError extends Error {
  constructor(
    readonly status: number,
    readonly body: ErrorBody,
  ) {
    super(body.code);
  }
}

/** The text to show for any failure: the API's own words, or a plain "not available". */
export function describeError(error: unknown): string {
  if (error instanceof ApiError) return `${error.body.message} ${error.body.next_action}`;
  return UNAVAILABLE;
}

function isErrorBody(value: unknown): value is ErrorBody {
  if (typeof value !== "object" || value === null) return false;
  const body = value as Record<string, unknown>;
  return (
    typeof body.code === "string" &&
    typeof body.message === "string" &&
    typeof body.next_action === "string"
  );
}

async function toApiError(response: Response): Promise<ApiError> {
  try {
    const body: unknown = await response.json();
    if (isErrorBody(body)) return new ApiError(response.status, body);
  } catch {
    // Not JSON: a proxy error page, for example.
  }
  const body = { code: "unavailable", message: UNAVAILABLE, next_action: "" };
  return new ApiError(response.status, body);
}

/** State-changing calls always send JSON: the API refuses anything else. */
async function send(
  method: string,
  path: string,
  body: object = {},
  timeoutMs = TIMEOUT_MS,
): Promise<Response> {
  const response = await fetch(path, {
    method,
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
    signal: AbortSignal.timeout(timeoutMs),
  });
  if (!response.ok) throw await toApiError(response);
  return response;
}

export async function getHealth(): Promise<Health> {
  const response = await fetch("/api/health", { signal: AbortSignal.timeout(TIMEOUT_MS) });
  if (!response.ok) throw new Error(`health check failed with status ${response.status}`);
  return (await response.json()) as Health;
}

/** The logged-in user, or null when nobody is logged in. */
export async function getMe(): Promise<User | null> {
  const response = await fetch("/api/me", { signal: AbortSignal.timeout(TIMEOUT_MS) });
  if (response.status === 401) return null;
  if (!response.ok) throw await toApiError(response);
  return (await response.json()) as User;
}

export async function register(
  email: string,
  password: string,
  ageBand: AdultAgeBand,
): Promise<User> {
  const response = await send("POST", "/api/auth/register", {
    email,
    password,
    age_band: ageBand,
  });
  return (await response.json()) as User;
}

export async function login(email: string, password: string): Promise<User> {
  const response = await send("POST", "/api/auth/login", { email, password });
  return (await response.json()) as User;
}

export async function logout(): Promise<void> {
  await send("POST", "/api/auth/logout");
}

export async function deleteAccount(): Promise<void> {
  await send("DELETE", "/api/me");
}

/** The saved profile, or `profile: null` before the first save. */
export async function getProfile(): Promise<ProfileResponse> {
  const response = await fetch("/api/profile", { signal: AbortSignal.timeout(TIMEOUT_MS) });
  if (!response.ok) throw await toApiError(response);
  return (await response.json()) as ProfileResponse;
}

export async function saveProfile(input: ProfileInput): Promise<ProfileResponse> {
  const response = await send("PUT", "/api/profile", input);
  return (await response.json()) as ProfileResponse;
}

/** The health answers of the last check, to pre-fill the form. Never the warning signs. */
export async function getLatestAnswers(): Promise<LatestAnswers> {
  const response = await fetch("/api/safety/answers/latest", {
    signal: AbortSignal.timeout(TIMEOUT_MS),
  });
  if (!response.ok) throw await toApiError(response);
  return (await response.json()) as LatestAnswers;
}

/** Sends the answers to the rules. Any failure here must be shown as "cannot check safety".
 * `health` may be missing only with a warning sign: the server refuses it otherwise.
 * `productReaction` is the R-DERM-07 answer, sent only when the form asked it. */
export async function assess(
  warningSigns: Record<string, Answer>,
  health: HealthAnswers | null,
  productReaction: Answer | null = null,
): Promise<AssessmentResult> {
  const body: Record<string, unknown> = { warning_signs: warningSigns, health };
  if (productReaction) body.product_reaction = productReaction;
  const response = await send("POST", "/api/safety/assessments", body);
  return (await response.json()) as AssessmentResult;
}

// Features B to D --------------------------------------------------------------------------

type Schemas = components["schemas"];
export type Category = Schemas["Category"];
export type TimeOfDay = Schemas["TimeOfDay"];
export type Item = Schemas["ItemOut"];
export type Product = Schemas["ProductOut"];
export type Routine = Schemas["RoutineOut"];
export type AddResult = Schemas["AddOut"];
export type Ingredients = Schemas["IngredientsOut"];
export type Search = Schemas["SearchOut"];
export type Recommendation = Schemas["RecommendationOut"];
export type ReactionForm = Schemas["ReactionFormOut"];
export type ReactionResult = Schemas["ReactionResultOut"];
export type Report = Schemas["ReportOut"];
export type Sign = Schemas["SignOut"];
export type Stop = Schemas["StopOut"];
export type Symptom = Schemas["Symptom"];
export type Onset = Schemas["Onset"];
export type DueCheckin = Schemas["CheckinOut"];
export type CheckinAnswer = Schemas["CheckinAnswer"];
export type CheckinResult = Schemas["CheckinResultOut"];
export type History = Schemas["HistoryOut"];
export type SafetyForm = Schemas["SafetyFormResponse"];

async function get<T>(path: string): Promise<T> {
  const response = await fetch(path, { signal: AbortSignal.timeout(TIMEOUT_MS) });
  if (!response.ok) throw await toApiError(response);
  return (await response.json()) as T;
}

async function sendJson<T>(
  method: string,
  path: string,
  body: object = {},
  timeoutMs = TIMEOUT_MS,
): Promise<T> {
  return (await (await send(method, path, body, timeoutMs)).json()) as T;
}

/** Which extra questions the safety form shows (R-DERM-07 after a reaction stop). */
export const getSafetyForm = () => get<SafetyForm>("/api/safety/form");

export const getRoutine = () => get<Routine>("/api/routine");

export type OwnProductInput = {
  category: Category;
  time_of_day: TimeOfDay;
  product_id?: string | null;
  name?: string | null;
  ingredient_text?: string | null;
};

export const addOwnProduct = (input: OwnProductInput) =>
  sendJson<AddResult>("POST", "/api/routine/own-products", input);

export async function removeOwnProduct(itemId: string): Promise<void> {
  await send("DELETE", `/api/routine/own-products/${encodeURIComponent(itemId)}`);
}

export const findProducts = (name: string) =>
  get<Product[]>(`/api/products?name=${encodeURIComponent(name)}`);

export const productIngredients = (productId: string) =>
  get<Ingredients>(`/api/products/${encodeURIComponent(productId)}/ingredients`);

export const itemIngredients = (itemId: string) =>
  get<Ingredients>(`/api/routine/items/${encodeURIComponent(itemId)}/ingredients`);

export const replaceSearch = (category: Category, replacesItemId: string | null) =>
  sendJson<Search>(
    "POST",
    "/api/searches",
    { mode: "REPLACE", category, replaces_item_id: replacesItemId },
    AI_TIMEOUT_MS,
  );

export const scratchSearch = () =>
  sendJson<Search>("POST", "/api/searches", { mode: "SCRATCH" }, AI_TIMEOUT_MS);

export type AgentReply = Schemas["AskOut"];
export type Chat = Schemas["ChatOut"];
export type OpenChat = Schemas["OpenChatOut"];

/** One question to the agent, in a saved chat or (null) in a new one. */
export const askAgent = (message: string, chatId: string | null) =>
  sendJson<AgentReply>("POST", "/api/agent/ask", { message, chat_id: chatId }, AI_TIMEOUT_MS);

export const listChats = () => get<Chat[]>("/api/agent/chats");

export const openChat = (chatId: string) =>
  get<OpenChat>(`/api/agent/chats/${encodeURIComponent(chatId)}`);

export async function deleteChat(chatId: string): Promise<void> {
  await send("DELETE", `/api/agent/chats/${encodeURIComponent(chatId)}`);
}

export const chooseProduct = (recommendationId: string) =>
  sendJson<Item>("POST", "/api/routine-items/choose", { recommendation_id: recommendationId });

export const startPlan = (searchId: string) =>
  sendJson<Item[]>("POST", "/api/routine-items/plan", { search_id: searchId });

export async function excludeProduct(productId: string): Promise<void> {
  await send("POST", "/api/exclusions", { product_id: productId });
}

export const startUsing = (itemId: string) =>
  sendJson<Item>("POST", `/api/routine-items/${encodeURIComponent(itemId)}/start-using`);

export const stopItem = (itemId: string, didNotSuit: boolean) =>
  sendJson<Item>("POST", `/api/routine-items/${encodeURIComponent(itemId)}/stop`, {
    did_not_suit: didNotSuit,
  });

export const startNext = (planId: string) =>
  sendJson<Item>("POST", `/api/plans/${encodeURIComponent(planId)}/start-next`);

export const getReactionForm = () => get<ReactionForm>("/api/reactions/form");

export type ReactionInput = {
  warning_sign?: string;
  message?: string;
  item_id?: string | null;
  symptoms?: Symptom[];
  onset?: Onset | null;
  strength?: number | null;
  eased_after_washing?: boolean | null;
};

/** Only a typed message is read by the AI; a tapped warning sign must fail fast. */
export const reportReaction = (input: ReactionInput) =>
  sendJson<ReactionResult>(
    "POST",
    "/api/reactions",
    input,
    input.message ? AI_TIMEOUT_MS : TIMEOUT_MS,
  );

/** A "no" lets the AI read the message; a "yes" is a warning sign and must fail fast. */
export const answerReactionQuestion = (reportId: string, hasSign: boolean) =>
  sendJson<ReactionResult>(
    "POST",
    `/api/reactions/${encodeURIComponent(reportId)}/answer`,
    { has_sign: hasSign },
    hasSign ? TIMEOUT_MS : AI_TIMEOUT_MS,
  );

export const getReactions = () => get<Report[]>("/api/reactions");

export const correctReaction = (reportId: string, input: ReactionInput) =>
  sendJson<ReactionResult>("PATCH", `/api/reactions/${encodeURIComponent(reportId)}`, input);

export async function deleteReaction(reportId: string): Promise<void> {
  await send("DELETE", `/api/reactions/${encodeURIComponent(reportId)}`);
}

export const dueCheckins = () => get<DueCheckin[]>("/api/checkins/due");

export const answerCheckin = (
  checkinId: string,
  input: { warning_sign?: string; answer?: CheckinAnswer; note?: string },
) => sendJson<CheckinResult>("POST", `/api/checkins/${encodeURIComponent(checkinId)}`, input);

export async function deleteCheckinDetails(checkinId: string): Promise<void> {
  await send("DELETE", `/api/checkins/${encodeURIComponent(checkinId)}/details`);
}

export const getHistory = () => get<History>("/api/history");
