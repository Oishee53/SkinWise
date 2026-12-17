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
async function send(method: string, path: string, body: object = {}): Promise<Response> {
  const response = await fetch(path, {
    method,
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
    signal: AbortSignal.timeout(TIMEOUT_MS),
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

/** Sends the answers to the rules. Any failure here must be shown as "cannot check safety". */
export async function assess(
  warningSigns: Record<string, Answer>,
  health: HealthAnswers,
): Promise<AssessmentResult> {
  const response = await send("POST", "/api/safety/assessments", {
    warning_signs: warningSigns,
    health,
  });
  return (await response.json()) as AssessmentResult;
}
