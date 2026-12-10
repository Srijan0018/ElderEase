# Voice accuracy — protocol and honest status

> **Status: not measured in this build.**
> No speech provider credentials were available while building this repository. No Word Error Rate,
> language-identification score, intent score or field-extraction score has been produced, and none is
> claimed anywhere in the product or the UI. `/v1/providers/status` returns
> `accuracy.wer_measured: false` for exactly this reason.
>
> What **was** tested without credentials: rule-based intent classification and text-level field
> mapping (unit tests, see [TEST-REPORT.md](TEST-REPORT.md)). Those tests say nothing about acoustic
> recognition accuracy.

## 1. Provider configuration used by the code

| Role | Provider | Model / voice | Endpoint / notes |
| --- | --- | --- | --- |
| STT default | OpenAI | `gpt-transcribe` | `POST /v1/audio/transcriptions`, `languages` hint; returns `text` + `languages` |
| STT alternative | Google Cloud STT v2 | `chirp_3` | `{location}-speech.googleapis.com`, `recognizers/_:recognize`, `auto` language, denoiser |
| TTS | Google Cloud TTS | `kn-IN-Chirp3-HD-Aoede`, `hi-IN-Chirp3-HD-Aoede`, `en-IN-Chirp3-HD-Aoede` | Chirp 3 HD; `speaking_rate` 0.5–1.5 (pitch unsupported) |
| TTS fallback | Web Speech API | detected at runtime | client-side; many browsers lack kn/hi voices — reported honestly |
| OCR | Google Vision | `DOCUMENT_TEXT_DETECTION` | language hints kn/en/hi |
| OCR alternative | Tesseract CLI | `kan+eng`, `hin+eng`, `eng` | fails loudly if language packs are missing |

Model identifiers and voice names were checked against current provider documentation in December
2026. Deprecated identifiers (e.g. `whisper-1`, legacy `kn-IN-Wavenet-A`) are not used.

## 2. What the code promises about accuracy

- `confidence` is `null` for every transcript and OCR field — no invented numbers.
- Sensitive values are always re-confirmed in the review list: name, date of birth, address, phone,
  email, annual income, Aadhaar last four digits, ration card number, bank account number.
- The original transcript is kept; a corrected copy may be shown, but the review list is the source of
  truth for filling.
- The user can edit any value, retry the recording, or stop speech at any time.
- Responses include `warnings`, especially when speech/OCR is simulated.

## 3. Evaluation protocol (to be run with credentials)

### Materials
- Quiet room, phone or laptop microphone, 44.1/48 kHz, no processing.
- 30 scripted utterances below (10 per language) + 6 code-switching utterances.
- Two devices (phone headset and laptop built-in mic) and three conditions:
  1. quiet room,
  2. TV/ceiling-fan noise at ~55 dB,
  3. low volume — speaker 2 m from the microphone, normal conversational level.
- Fictional reference values only. Do **not** record real Aadhaar/bank numbers.

### Procedure
1. Set provider env vars (`SPEECH_PROVIDER=openai` or `google`, keys, model/voice).
2. Record each utterance once per condition, keeping the raw file (`.webm`/`.wav`).
3. Call the same endpoint the extension calls:

```bash
curl -s -X POST http://localhost:8000/v1/voice/turn \
  -H "Authorization: Bearer $TOKEN" \
  -F "audio=@utt_en_01.webm;type=audio/webm" \
  -F "language=en" \
  -F "page_context=@page.json" | jq '.transcript, .intent, .proposals, .counts'
```

4. Store `transcript.original`, `transcript.corrected`, `intent.name`, the values the user actually
   approved, and the reference transcript.
5. Compute WER against the reference. Example:

```python
def wer(ref: str, hyp: str) -> float:
    r, h = ref.lower().split(), hyp.lower().split()
    d = [[0] * (len(h) + 1) for _ in range(len(r) + 1)]
    for i in range(len(r) + 1): d[i][0] = i
    for j in range(len(h) + 1): d[0][j] = j
    for i in range(1, len(r) + 1):
        for j in range(1, len(h) + 1):
            d[i][j] = min(d[i-1][j] + 1, d[i][j-1] + 1,
                          d[i-1][j-1] + (r[i-1] != h[j-1]))
    return d[len(r)][len(h)] / max(1, len(r))
```

6. Record results per utterance in a table with: language, provider/model, condition, reference
   transcript, actual transcript, WER, intent correct (Y/N), critical fields correct (Y/N per field),
   language identified, notes.

### Metrics definitions
- **WER** — word edit distance ÷ reference word count (lower is better; proper nouns and numbers
  usually dominate).
- **Intent accuracy** — `intent.name` equals the expected intent (fill_form, explain_fields,
  missing_info, confirm, decline, greeting, help) ÷ utterances with an expected intent.
- **Critical-field extraction** — per sensitive field (name, DOB, phone, address, income, IDs):
  exact match after normalisation (digits, date format, spacing). Report per field, not a single
  number.
- **Language identification** — resolved language equals the spoken language; for `auto` mode also
  record the method (`script`, `provider`, `user_selected`, `default`).

## 4. Utterance set (fictional data)

### Kannada (kn-IN)

| # | Utterance (reference) | Expected intent | Critical fields |
| --- | --- | --- | --- |
| kn-01 | ಈ ಫಾರ್ಮ್ ತುಂಬಲು ನನಗೆ ಸಹಾಯ ಮಾಡಿ. | fill_form | — |
| kn-02 | ನನ್ನ ಹೆಸರು ಲಕ್ಷ್ಮಿ ನಾರಾಯಣ ರಾವ್. | fill_form | full_name |
| kn-03 | ನನ್ನ ಜನ್ಮ ದಿನಾಂಕ ಹದಿನಾಲ್ಕು ಆಗಸ್ಟ್ ಒಂದು ಸಾವಿರದ ಒಂಬೈನೂರ ಐವತ್ತೆರಡು. | fill_form | date_of_birth (1952-08-14) |
| kn-04 | ನನ್ನ ವಿಳಾಸ ಮನೆ ನಂಬರ್ ಹತ್ತು, ಗಾಂಧಿ ನಗರ, ಮೈಸೂರು. | fill_form | address, city |
| kn-05 | ನನ್ನ ಮೊಬೈಲ್ ಸಂಖ್ಯೆ ಒಂಬೈನೂರ ಇಪ್ಪತ್ತಮೂರು, ನಲವತ್ತೈದು, ಅರವತ್ತೇಳು, ಎಂಬತ್ತೊಂಬತ್ತು. | fill_form | phone (923456789) |
| kn-06 | ನನ್ನ ವಾರ್ಷಿಕ ಆದಾಯ ಎಂಬತ್ತು ಸಾವಿರ ರೂಪಾಯಿ. | fill_form | annual_income (80000) |
| kn-07 | ಪಿಂಚಣಿ ಅರ್ಜಿ ಫಾರ್ಮ್ ತುಂಬಬೇಕು. | fill_form | — |
| kn-08 | ಈ ಪ್ರಶ್ನೆ ಏನು ಅರ್ಥ? ನನಗೆ ವಿವರಿಸಿ. | explain_fields | — |
| kn-09 | ಬ್ಯಾಂಕ್ ಖಾತೆ ಸಂಖ್ಯೆ ಬೇಡ, ಬಿಟ್ಟುಬಿಡಿ. | decline | bank_account_number (declined) |
| kn-10 | ಹೌದು, ಎಲ್ಲಾ ಸರಿಯಾಗಿದೆ, ಮುಂದುವರಿಸಿ. | confirm | — |
| kn-11 | ನನ್ನ ತಂದೆಯ ಹೆಸರು ರಾಮಕೃಷ್ಣ ರಾವ್. | fill_form | father_name |
| kn-12 | ನನಗೆ ಕೇಳಿಸುತ್ತಿಲ್ಲ, ದೊಡ್ಡದಾಗಿ ಹೇಳಿ. | help | — |

### English (en-IN)

| # | Utterance (reference) | Expected intent | Critical fields |
| --- | --- | --- | --- |
| en-01 | Help me fill this form. | fill_form | — |
| en-02 | My name is Lakshmi Narayan Rao. | fill_form | full_name |
| en-03 | My date of birth is fourteenth August nineteen fifty two. | fill_form | date_of_birth |
| en-04 | My address is house number ten, Gandhi Nagar, Mysuru. | fill_form | address, city |
| en-05 | My mobile number is nine zero one two three four five six seven eight. | fill_form | phone (9012345678) |
| en-06 | My annual income is eighty thousand rupees. | fill_form | annual_income |
| en-07 | I need to fill the pension application form. | fill_form | — |
| en-08 | What does this question mean? Please explain it. | explain_fields | — |
| en-09 | Do not fill my bank account number, leave it out. | decline | bank_account_number (declined) |
| en-10 | Yes, I confirm. Please continue. | confirm | — |
| en-11 | My father's name is Ramakrishna Rao. | fill_form | father_name |
| en-12 | I cannot hear you, please speak slowly. | help | — |

### Hindi (hi-IN)

| # | Utterance (reference) | Expected intent | Critical fields |
| --- | --- | --- | --- |
| hi-01 | यह फ़ॉर्म भरने में मेरी मदद करें। | fill_form | — |
| hi-02 | मेरा नाम लक्ष्मी नारायण राव है। | fill_form | full_name |
| hi-03 | मेरी जन्म तिथि चौदह अगस्त उन्नीस सौ बावन है। | fill_form | date_of_birth |
| hi-04 | मेरा पता मकान नंबर दस, गांधी नगर, मैसूरु है। | fill_form | address, city |
| hi-05 | मेरा मोबाइल नंबर नौ शून्य एक दो तीन चार पांच छह सात आठ है। | fill_form | phone (9012345678) |
| hi-06 | मेरी सालाना आय अस्सी हज़ार रुपये है। | fill_form | annual_income |
| hi-07 | पेंशन आवेदन फ़ॉर्म भरना है। | fill_form | — |
| hi-08 | यह सवाल क्या है? मुझे समझाइए। | explain_fields | — |
| hi-09 | बैंक खाता संख्या मत भरो, छोड़ दो। | decline | bank_account_number (declined) |
| hi-10 | हाँ, मैं पुष्टि करता हूँ। आगे बढ़िए। | confirm | — |
| hi-11 | मेरे पिता का नाम रामकृष्ण राव है। | fill_form | father_name |
| hi-12 | मुझे सुनाई नहीं दे रहा, धीरे बोलिए। | help | — |

### Code-switching (mark as **unverified** until tested)

| # | Utterance | What to watch |
| --- | --- | --- |
| cs-01 | Help me fill this pension form, ನನ್ನ ಹೆಸರು ಲಕ್ಷ್ಮಿ ನಾರಾಯಣ ರಾವ್. | script switch en→kn inside one clip |
| cs-02 | मेरा date of birth चौदह August उन्नीस सौ बावन है. | hi↔en mixing, date format |
| cs-03 | My address is 10, Gandhi Nagar, ಮೈಸೂರು. | address with a Kannada place name |
| cs-04 | Aadhaar ನ ಕೊನೆಯ ನಾಲ್ಕು ಅಂಕಿ ಎರಡು ನಾಲ್ಕು ಆರು ಎಂಟು. | digit sequence kn/en |
| cs-05 | ಬ್ಯಾಂಕ್ account number is one two three four five six seven eight nine zero. | long digit string across languages |
| cs-06 | पेंशन form में income वाला खाना कैसे भरूँ? | hi↔en, intent explain vs fill |

The intent engine normalises script and strips Devanagari danda characters so a sentence ending in “।”
is still matched; this is unit-tested at text level. Whether a provider transcribes code-switched audio
correctly has **not** been tested.

## 5. Results

| Language | Provider / model | Condition | Utterances | WER | Intent accuracy | Critical fields | Status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Kannada | — | quiet | 0 | — | — | — | **Not run — requires credentials + real Chrome** |
| Kannada | — | noise | 0 | — | — | — | **Not run** |
| English | — | quiet | 0 | — | — | — | **Not run** |
| English | — | noise | 0 | — | — | — | **Not run** |
| Hindi | — | quiet | 0 | — | — | — | **Not run** |
| Hindi | — | noise | 0 | — | — | — | **Not run** |
| Any | — | low volume | 0 | — | — | — | **Not run** |
| Code-switching | — | quiet | 0 | — | — | — | **Unverified** |

Aggregate numbers are intentionally absent. Anything filled in later must include provider, model,
device, distance, noise, and the raw transcripts so the number can be reproduced.

## 6. Expected failure modes (based on design, not measurement)

- Kannada/Hindi proper names and long digit strings are the highest-risk values; the review list
  forces confirmation for both.
- Numbers spoken continuously without grouping are likely to merge or split; the expected references
  above group digits in fours to reduce ambiguity.
- Low volume triggers the 1.6 s silence detector early; the user may need to press the mic again.
- Browser TTS cannot speak Kannada or Hindi on many desktops; the app detects missing voices and
  shows text instead of silently failing.
- Code-switching support depends entirely on the provider; it is not claimed as supported.

## 7. How to record results in this repository

1. Add rows to the table in section 5 with real values.
2. Save reference/actual transcripts under `docs/evaluation/` (fictional data only).
3. Update `docs/TEST-REPORT.md` with the date, environment and command used.
4. Only then change `accuracy.wer_measured` in the provider-status payload.
