/**
 * ElderEase AI — shared API contracts (TypeScript).
 *
 * These types mirror the Pydantic models in services/backend/app/schemas and
 * are imported directly by the web app and the Chrome extension so that the
 * three components share one stable contract.
 *
 * Keep the JSON field names in sync with the backend (`snake_case`).
 */

export type Language = "kn" | "en" | "hi";
export type FontScale = "normal" | "large" | "xlarge";
export type LanguageRequest = Language | "auto";

export const LANGUAGES: ReadonlyArray<{
  code: Language;
  label: string;
  nativeLabel: string;
  bcp47: string;
}> = [
  { code: "kn", label: "Kannada", nativeLabel: "ಕನ್ನಡ", bcp47: "kn-IN" },
  { code: "en", label: "English", nativeLabel: "English", bcp47: "en-IN" },
  { code: "hi", label: "Hindi", nativeLabel: "हिन्दी", bcp47: "hi-IN" },
];

export const SPEAKING_RATE_MIN = 0.5;
export const SPEAKING_RATE_MAX = 1.5;

export type FactStatus =
  | "unverified"
  | "user_confirmed"
  | "document_extracted"
  | "document_confirmed"
  | "rejected";

export type FactSource = "user_input" | "user_speech" | "document_ocr" | "demo_seed";

export interface UserAccount {
  id: string;
  email: string;
  full_name: string;
  preferred_language: Language;
  auth_provider: string;
  created_at: string;
}

export interface Session {
  access_token: string;
  token_type: "bearer";
  expires_in: number;
  auth_mode: "local" | "supabase";
  demo_user: boolean;
  user: UserAccount;
}

export interface Preferences {
  language: Language;
  speech_rate: number;
  voice_name: string | null;
  tts_enabled: boolean;
  font_scale: FontScale;
  high_contrast: boolean;
  reduce_motion: boolean;
  updated_at: string;
}

export interface SavedFact {
  id: string;
  field_key: string;
  label: string;
  value: string;
  language: Language | null;
  status: FactStatus;
  source: FactSource;
  sensitive: boolean;
  last_confirmed_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface FactInput {
  field_key: string;
  label?: string;
  value: string;
  language?: Language | null;
  status?: FactStatus;
  source?: FactSource;
}

export interface ProfileResponse {
  user: UserAccount;
  preferences: Preferences;
  facts: SavedFact[];
}

export interface DocumentRecord {
  id: string;
  filename: string;
  mime_type: string;
  size_bytes: number;
  doc_type: string;
  ocr_status: "not_run" | "completed" | "failed";
  ocr_provider: string | null;
  created_at: string;
}

export interface DocumentListResponse {
  documents: DocumentRecord[];
  max_upload_mb: number;
}

export interface OcrField {
  field_key: string;
  label: string;
  value: string;
  confidence: number | null;
  needs_confirmation: true;
}

export interface OcrResponse {
  provider: string;
  simulated: boolean;
  language: string;
  text: string;
  fields: OcrField[];
  warnings: string[];
}

/* ------------------------------------------------------------------ */
/* Webpage + form contracts                                            */
/* ------------------------------------------------------------------ */

export type FieldType =
  | "text"
  | "number"
  | "date"
  | "email"
  | "tel"
  | "textarea"
  | "select"
  | "radio"
  | "checkbox"
  | "password"
  | "file"
  | "unknown";

export interface PageField {
  field_id: string;
  label: string;
  type: FieldType;
  name?: string;
  id?: string;
  placeholder?: string;
  aria_label?: string;
  required: boolean;
  options?: string[];
  help_text?: string;
  current_value?: string;
  autocomplete?: string;
  visible?: boolean;
}

export interface PageContext {
  url: string;
  title: string;
  headings?: string[];
  fields: PageField[];
}

export type ProposalStatus =
  | "proposed"
  | "missing"
  | "uncertain"
  | "unsupported"
  | "existing_value"
  | "blocked";

export type ProposalSource =
  | "confirmed_profile"
  | "document"
  | "user_speech"
  | "user_input"
  | "unknown";

export interface FieldProposal {
  field_id: string;
  label: string;
  field_type: FieldType;
  proposed_value: string | null;
  source: ProposalSource;
  status: ProposalStatus;
  requires_confirmation: boolean;
  explanation: string | null;
  matched_key: string | null;
  options?: string[];
}

export interface MappingCounts {
  proposed: number;
  missing: number;
  uncertain: number;
  unsupported: number;
  existing: number;
}

export interface MissingField {
  field_id: string;
  label: string;
  question: string;
}

export type TaskState =
  | "idle"
  | "listening"
  | "transcribing"
  | "understanding"
  | "inspecting_page"
  | "mapping"
  | "explained"
  | "needs_clarification"
  | "awaiting_confirmation"
  | "filling"
  | "completed"
  | "cancelled"
  | "error";

export interface TranscriptInfo {
  original: string;
  corrected: string;
  provider: string;
  model: string;
  simulated: boolean;
  language: Language;
  confidence: number | null;
}

export interface IntentInfo {
  name: string;
  matched_phrase: string | null;
  method: "rules" | "llm" | "none";
}

export interface PageSummary {
  url: string | null;
  title: string | null;
  field_count: number;
  form_found: boolean;
}

export interface VoiceTurnResponse {
  task_id: string;
  state: TaskState;
  language: Language;
  language_detection: {
    requested: LanguageRequest;
    resolved: Language;
    method: "user_selected" | "script" | "provider" | "default";
  };
  transcript: TranscriptInfo;
  intent: IntentInfo;
  assistant_message: { text: string; language: Language };
  tts_text: string;
  page: PageSummary;
  proposals: FieldProposal[];
  missing: MissingField[];
  needs_confirmation: boolean;
  clarification: string | null;
  counts: MappingCounts;
  simulated: boolean;
  warnings: string[];
}

export interface AnalyzeResponse {
  task_id: string;
  state: TaskState;
  language: Language;
  page: PageSummary;
  proposals: FieldProposal[];
  missing: MissingField[];
  counts: MappingCounts;
  assistant_message: { text: string; language: Language };
  tts_text: string;
  warnings: string[];
}

export interface ApproveRequest {
  approved: Array<{ field_id: string; value: string }>;
  declined: string[];
}

export interface FillPlanItem {
  field_id: string;
  label: string;
  field_type: FieldType;
  value: string;
  requires_confirmation: boolean;
}

export interface ApproveResponse {
  task_id: string;
  state: TaskState;
  fill_plan: FillPlanItem[];
  assistant_message: { text: string; language: Language };
  tts_text: string;
}

export interface FillResultItem {
  field_id: string;
  error: string;
}

export interface FillResultRequest {
  filled: string[];
  skipped: string[];
  failed: FillResultItem[];
}

export interface FillResultResponse {
  task_id: string;
  state: TaskState;
  assistant_message: { text: string; language: Language };
  tts_text: string;
  summary: { filled: number; skipped: number; failed: number };
}

export interface TaskRecord {
  task_id: string;
  state: TaskState;
  language: Language;
  proposals: FieldProposal[];
  missing: MissingField[];
  created_at: string;
  updated_at: string;
}

/* ------------------------------------------------------------------ */
/* Voice / provider status                                             */
/* ------------------------------------------------------------------ */

export interface TtsRequest {
  text: string;
  language: Language;
  speaking_rate?: number;
  voice_name?: string | null;
}

export interface TtsResponse {
  provider: "google" | "browser" | "none";
  audio_base64: string | null;
  mime_type: string | null;
  language: Language;
  voice_name: string | null;
  simulated: boolean;
  warning: string | null;
}

export interface ProviderState {
  provider: string;
  configured: boolean;
  simulated: boolean;
  model: string | null;
  notes: string;
}

export interface ProvidersStatus {
  demo_mode: boolean;
  environment: string;
  languages: Language[];
  speech: ProviderState;
  tts: ProviderState;
  ocr: ProviderState;
  llm: ProviderState;
  auth: { mode: string; configured: boolean; notes: string };
  data: { backend: string; notes: string };
  accuracy: { wer_measured: boolean; notes: string };
}

export interface HealthResponse {
  status: "ok";
  version: string;
  environment: string;
  demo_mode: boolean;
  time: string;
}

export interface ActivityRecord {
  id: string;
  kind: string;
  summary: string;
  created_at: string;
}

/* ------------------------------------------------------------------ */
/* Field key catalogue (shared by web + extension)                     */
/* ------------------------------------------------------------------ */

export const FACT_KEYS: ReadonlyArray<{
  key: string;
  label: string;
  labels: Record<Language, string>;
  sensitive: boolean;
}> = [
  {
    key: "full_name",
    label: "Full name",
    labels: { en: "Full name", kn: "ಪೂರ್ಣ ಹೆಸರು", hi: "पूरा नाम" },
    sensitive: true,
  },
  {
    key: "date_of_birth",
    label: "Date of birth",
    labels: { en: "Date of birth", kn: "ಜನ್ಮ ದಿನಾಂಕ", hi: "जन्म तिथि" },
    sensitive: true,
  },
  {
    key: "address",
    label: "Address",
    labels: { en: "Address", kn: "ವಿಳಾಸ", hi: "पता" },
    sensitive: true,
  },
  {
    key: "city",
    label: "City / District",
    labels: { en: "City / District", kn: "ನಗರ / ಜಿಲ್ಲೆ", hi: "शहर / जिला" },
    sensitive: false,
  },
  {
    key: "state",
    label: "State",
    labels: { en: "State", kn: "ರಾಜ್ಯ", hi: "राज्य" },
    sensitive: false,
  },
  {
    key: "postal_code",
    label: "PIN code",
    labels: { en: "PIN code", kn: "ಪಿನ್ ಕೋಡ್", hi: "पिन कोड" },
    sensitive: false,
  },
  {
    key: "phone",
    label: "Phone number",
    labels: { en: "Phone number", kn: "ಮೊಬೈಲ್ ಸಂಖ್ಯೆ", hi: "फ़ोन नंबर" },
    sensitive: true,
  },
  {
    key: "email",
    label: "Email",
    labels: { en: "Email", kn: "ಇಮೇಲ್", hi: "ईमेल" },
    sensitive: true,
  },
  {
    key: "annual_income",
    label: "Annual income",
    labels: { en: "Annual income", kn: "ವಾರ್ಷಿಕ ಆದಾಯ", hi: "वार्षिक आय" },
    sensitive: true,
  },
  {
    key: "occupation",
    label: "Occupation",
    labels: { en: "Occupation", kn: "ಉದ್ಯೋಗ", hi: "व्यवसाय" },
    sensitive: false,
  },
  {
    key: "gender",
    label: "Gender",
    labels: { en: "Gender", kn: "ಲಿಂಗ", hi: "लिंग" },
    sensitive: false,
  },
  {
    key: "marital_status",
    label: "Marital status",
    labels: { en: "Marital status", kn: "ವೈವಾಹಿಕ ಸ್ಥಿತಿ", hi: "वैवाहिक स्थिति" },
    sensitive: false,
  },
  {
    key: "aadhaar_last4",
    label: "Aadhaar (last 4 digits)",
    labels: { en: "Aadhaar (last 4 digits)", kn: "ಆಧಾರ್ (ಕೊನೆಯ 4 ಅಂಕಿ)", hi: "आधार (अंतिम 4 अंक)" },
    sensitive: true,
  },
  {
    key: "ration_card_number",
    label: "Ration card number",
    labels: { en: "Ration card number", kn: "ಪಡಿತರ ಚೀಟಿ ಸಂಖ್ಯೆ", hi: "राशन कार्ड संख्या" },
    sensitive: true,
  },
  {
    key: "bank_account_number",
    label: "Bank account number",
    labels: { en: "Bank account number", kn: "ಬ್ಯಾಂಕ್ ಖಾತೆ ಸಂಖ್ಯೆ", hi: "बैंक खाता संख्या" },
    sensitive: true,
  },
  {
    key: "ifsc_code",
    label: "IFSC code",
    labels: { en: "IFSC code", kn: "IFSC ಕೋಡ್", hi: "IFSC कोड" },
    sensitive: false,
  },
  {
    key: "father_name",
    label: "Father's name",
    labels: { en: "Father's name", kn: "ತಂದೆಯ ಹೆಸರು", hi: "पिता का नाम" },
    sensitive: false,
  },
  {
    key: "spouse_name",
    label: "Spouse's name",
    labels: { en: "Spouse's name", kn: "ಸಂಗಾತಿಯ ಹೆಸರು", hi: "जीवनसाथी का नाम" },
    sensitive: false,
  },
];
