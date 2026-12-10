"""Simple, respectful Kannada/English/Hindi copy used by the assistant.

These are hand-written templates, not machine translations. They deliberately
avoid jargon: elderly users should hear short, plain sentences.
"""

from __future__ import annotations

from typing import Literal

Lang = Literal["kn", "en", "hi"]

FIELD_LABELS: dict[str, dict[Lang, str]] = {
    "full_name": {"en": "full name", "kn": "ಪೂರ್ಣ ಹೆಸರು", "hi": "पूरा नाम"},
    "date_of_birth": {"en": "date of birth", "kn": "ಜನ್ಮ ದಿನಾಂಕ", "hi": "जन्म तिथि"},
    "address": {"en": "address", "kn": "ವಿಳಾಸ", "hi": "पता"},
    "address_line1": {"en": "address", "kn": "ವಿಳಾಸ", "hi": "पता"},
    "address_line2": {"en": "address line 2", "kn": "ವಿಳಾಸದ ಎರಡನೇ ಸಾಲು", "hi": "पता पंक्ति 2"},
    "city": {"en": "city or district", "kn": "ನಗರ ಅಥವಾ ಜಿಲ್ಲೆ", "hi": "शहर या ज़िला"},
    "state": {"en": "state", "kn": "ರಾಜ್ಯ", "hi": "राज्य"},
    "postal_code": {"en": "PIN code", "kn": "ಪಿನ್ ಕೋಡ್", "hi": "पिन कोड"},
    "phone": {"en": "phone number", "kn": "ಮೊಬೈಲ್ ಸಂಖ್ಯೆ", "hi": "फ़ोन नंबर"},
    "email": {"en": "email address", "kn": "ಇಮೇಲ್ ವಿಳಾಸ", "hi": "ईमेल पता"},
    "annual_income": {"en": "annual income", "kn": "ವಾರ್ಷಿಕ ಆದಾಯ", "hi": "वार्षिक आय"},
    "occupation": {"en": "occupation", "kn": "ಉದ್ಯೋಗ", "hi": "व्यवसाय"},
    "gender": {"en": "gender", "kn": "ಲಿಂಗ", "hi": "लिंग"},
    "marital_status": {"en": "marital status", "kn": "ವೈವಾಹಿಕ ಸ್ಥಿತಿ", "hi": "वैवाहिक स्थिति"},
    "aadhaar_last4": {"en": "Aadhaar last four digits", "kn": "ಆಧಾರ್ ಕೊನೆಯ ನಾಲ್ಕು ಅಂಕಿಗಳು", "hi": "आधार के अंतिम चार अंक"},
    "aadhaar_number": {"en": "Aadhaar number", "kn": "ಆಧಾರ್ ಸಂಖ್ಯೆ", "hi": "आधार संख्या"},
    "ration_card_number": {"en": "ration card number", "kn": "ಪಡಿತರ ಚೀಟಿ ಸಂಖ್ಯೆ", "hi": "राशन कार्ड संख्या"},
    "bank_account_number": {"en": "bank account number", "kn": "ಬ್ಯಾಂಕ್ ಖಾತೆ ಸಂಖ್ಯೆ", "hi": "बैंक खाता संख्या"},
    "ifsc_code": {"en": "IFSC code", "kn": "IFSC ಕೋಡ್", "hi": "IFSC कोड"},
    "father_name": {"en": "father's name", "kn": "ತಂದೆಯ ಹೆಸರು", "hi": "पिता का नाम"},
    "spouse_name": {"en": "spouse's name", "kn": "ಸಂಗಾತಿಯ ಹೆಸರು", "hi": "जीवनसाथी का नाम"},
    "disability": {"en": "disability status", "kn": "ಅಂಗವೈಕಲ್ಯ ಸ್ಥಿತಿ", "hi": "विकलांगता स्थिति"},
    "signature": {"en": "signature", "kn": "ಸಹಿ", "hi": "हस्ताक्षर"},
}

FIELD_EXPLANATIONS: dict[str, dict[Lang, str]] = {
    "full_name": {
        "en": "This asks for your full name, written exactly as it appears on your Aadhaar or ration card.",
        "kn": "ಇಲ್ಲಿ ನಿಮ್ಮ ಪೂರ್ಣ ಹೆಸರು ಬೇಕು. ಆಧಾರ್ ಅಥವಾ ಪಡಿತರ ಚೀಟಿಯಲ್ಲಿ ಇರುವಂತೆಯೇ ಬರೆಯಿರಿ.",
        "hi": "यहाँ आपका पूरा नाम चाहिए। आधार या राशन कार्ड में जैसा लिखा है, वैसा ही लिखें।",
    },
    "date_of_birth": {
        "en": "This asks for your date of birth, usually as day, month and year.",
        "kn": "ಇಲ್ಲಿ ನಿಮ್ಮ ಜನ್ಮ ದಿನಾಂಕ ಬೇಕು — ದಿನ, ತಿಂಗಳು ಮತ್ತು ವರ್ಷ.",
        "hi": "यहाँ आपकी जन्म तिथि चाहिए — दिन, महीना और साल।",
    },
    "address": {
        "en": "This asks for your full postal address, including house number, street, town and PIN code.",
        "kn": "ಇಲ್ಲಿ ನಿಮ್ಮ ಪೂರ್ಣ ಅಂಚೆ ವಿಳಾಸ ಬೇಕು — ಮನೆ ಸಂಖ್ಯೆ, ರಸ್ತೆ, ಊರು ಮತ್ತು ಪಿನ್ ಕೋಡ್ ಸೇರಿಸಿ.",
        "hi": "यहाँ आपका पूरा डाक पता चाहिए — मकान नंबर, गली, शहर और पिन कोड सहित।",
    },
    "phone": {
        "en": "This asks for a mobile number where the office can reach you. Enter ten digits.",
        "kn": "ಕಚೇರಿಯವರು ಸಂಪರ್ಕಿಸಲು ನಿಮ್ಮ ಮೊಬೈಲ್ ಸಂಖ್ಯೆ ಬೇಕು. ಹತ್ತು ಅಂಕಿಗಳನ್ನು ಬರೆಯಿರಿ.",
        "hi": "दफ़्तर आपसे संपर्क कर सके, इसलिए आपका मोबाइल नंबर चाहिए। दस अंक लिखें।",
    },
    "email": {
        "en": "This asks for an email address. If you do not have one, leave it blank or ask a family member.",
        "kn": "ಇಲ್ಲಿ ಇಮೇಲ್ ವಿಳಾಸ ಬೇಕು. ಇಲ್ಲದಿದ್ದರೆ ಖಾಲಿ ಬಿಡಿ ಅಥವಾ ಮನೆಯವರನ್ನು ಕೇಳಿ.",
        "hi": "यहाँ ईमेल पता चाहिए। अगर ईमेल नहीं है, तो खाली छोड़ें या घरवालों से मदद लें।",
    },
    "annual_income": {
        "en": "This asks for your total income in one year, in rupees. Use the pension or salary amount you receive.",
        "kn": "ಇಲ್ಲಿ ಒಂದು ವರ್ಷದ ಒಟ್ಟು ಆದಾಯ ರೂಪಾಯಿಗಳಲ್ಲಿ ಬೇಕು. ಸಿಗುವ ಪೆನ್ಷನ್ ಅಥವಾ ಸಂಬಳದ ಮೊತ್ತ ಬರೆಯಿರಿ.",
        "hi": "यहाँ एक साल की कुल आय रुपयों में चाहिए। जो पेंशन या वेतन मिलता है, वह लिखें।",
    },
    "occupation": {
        "en": "This asks what work you do. If you are retired, write retired and your old profession.",
        "kn": "ಇಲ್ಲಿ ನೀವು ಮಾಡುವ ಕೆಲಸ ಬೇಕು. ನಿವೃತ್ತರಾಗಿದ್ದರೆ 'ನಿವೃತ್ತ' ಮತ್ತು ಹಿಂದಿನ ಉದ್ಯೋಗ ಬರೆಯಿರಿ.",
        "hi": "यहाँ आप क्या काम करते हैं, वह चाहिए। सेवानिवृत्त हैं तो 'सेवानिवृत्त' और पुराना काम लिखें।",
    },
    "gender": {
        "en": "Select your gender from the choices given.",
        "kn": "ನೀಡಿರುವ ಆಯ್ಕೆಗಳಲ್ಲಿ ನಿಮ್ಮ ಲಿಂಗವನ್ನು ಆರಿಸಿ.",
        "hi": "दिए गए विकल्पों में से अपना लिंग चुनें।",
    },
    "marital_status": {
        "en": "Select your marital status, such as married, unmarried, widowed or divorced.",
        "kn": "ನಿಮ್ಮ ವೈವಾಹಿಕ ಸ್ಥಿತಿ ಆರಿಸಿ — ವಿವಾಹಿತ, ಅವಿವಾಹಿತ, ವಿಧವೆ/ವಿಧುರ ಅಥವಾ ವಿಚ್ಛೇದಿತ.",
        "hi": "अपनी वैवाहिक स्थिति चुनें — विवाहित, अविवाहित, विधवा/विधुर या तलाकशुदा।",
    },
    "aadhaar_last4": {
        "en": "This asks for the last four digits of your Aadhaar number only.",
        "kn": "ಇಲ್ಲಿ ಆಧಾರ್ ಸಂಖ್ಯೆಯ ಕೊನೆಯ ನಾಲ್ಕು ಅಂಕಿಗಳಷ್ಟೇ ಬೇಕು.",
        "hi": "यहाँ आधार संख्या के सिर्फ़ अंतिम चार अंक चाहिए।",
    },
    "ration_card_number": {
        "en": "This asks for your ration card number, printed on the front of the card.",
        "kn": "ಇಲ್ಲಿ ಪಡಿತರ ಚೀಟಿ ಸಂಖ್ಯೆ ಬೇಕು. ಅದು ಚೀಟಿಯ ಮುಂಭಾಗದಲ್ಲಿ ಇರುತ್ತದೆ.",
        "hi": "यहाँ राशन कार्ड संख्या चाहिए, जो कार्ड के सामने लिखी होती है।",
    },
    "bank_account_number": {
        "en": "This asks for the bank account where the pension should be credited.",
        "kn": "ಪೆನ್ಷನ್ ಜಮೆಯಾಗಬೇಕಾದ ಬ್ಯಾಂಕ್ ಖಾತೆ ಸಂಖ್ಯೆ ಇಲ್ಲಿ ಬೇಕು.",
        "hi": "यहाँ वह बैंक खाता चाहिए जिसमें पेंशन आनी है।",
    },
    "ifsc_code": {
        "en": "This asks for the IFSC code of your bank branch. It has eleven characters.",
        "kn": "ನಿಮ್ಮ ಬ್ಯಾಂಕ್ ಶಾಖೆಯ IFSC ಕೋಡ್ ಇಲ್ಲಿ ಬೇಕು. ಅದರಲ್ಲಿ ಹನ್ನೊಂದು ಅಕ್ಷರ ಇರುತ್ತವೆ.",
        "hi": "यहाँ आपकी बैंक शाखा का IFSC कोड चाहिए। इसमें ग्यारह अक्षर होते हैं।",
    },
}

TYPE_EXPLANATIONS: dict[str, dict[Lang, str]] = {
    "date": {
        "en": "Please enter a date in day, month and year order.",
        "kn": "ದಿನ, ತಿಂಗಳು ಮತ್ತು ವರ್ಷದ ಕ್ರಮದಲ್ಲಿ ದಿನಾಂಕ ಬರೆಯಿರಿ.",
        "hi": "दिन, महीना और साल के क्रम में तारीख लिखें।",
    },
    "select": {
        "en": "Choose one option from the list that matches your situation.",
        "kn": "ನಿಮ್ಮ ಪರಿಸ್ಥಿತಿಗೆ ಹೊಂದುವ ಒಂದು ಆಯ್ಕೆಯನ್ನು ಪಟ್ಟಿಯಿಂದ ಆರಿಸಿ.",
        "hi": "सूची में से अपनी स्थिति से मेल खाता एक विकल्प चुनें।",
    },
    "radio": {
        "en": "Choose the single option that applies to you.",
        "kn": "ನಿಮಗೆ ಅನ್ವಯವಾಗುವ ಒಂದೇ ಆಯ್ಕೆಯನ್ನು ಆರಿಸಿ.",
        "hi": "अपने लिए सही एक विकल्प चुनें।",
    },
    "checkbox": {
        "en": "This is a tick box. Read it carefully before you tick it yourself.",
        "kn": "ಇದು ಟಿಕ್ ಮಾಡುವ ಚೌಕ. ನೀವೇ ಓದಿ, ನಂತರ ಟಿಕ್ ಮಾಡಿ.",
        "hi": "यह टिक करने वाला बॉक्स है। पहले ध्यान से पढ़ें, फिर खुद टिक करें।",
    },
    "unknown": {
        "en": "This is a fill-in box on the form.",
        "kn": "ಇದು ಅರ್ಜಿಯಲ್ಲಿ ಭರ್ತಿ ಮಾಡುವ ಜಾಗ.",
        "hi": "यह फ़ॉर्म में भरने की जगह है।",
    },
}

STRINGS: dict[str, dict[Lang, str]] = {
    "greeting": {
        "en": "Hello. I am ElderEase. Tell me what you would like help with.",
        "kn": "ನಮಸ್ಕಾರ. ನಾನು ಎಲ್ಡರ್ಈಸ್. ನಿಮಗೆ ಏನು ಸಹಾಯ ಬೇಕು ಹೇಳಿ.",
        "hi": "नमस्ते। मैं एल्डरईज़ हूँ। बताइए, आपको क्या मदद चाहिए।",
    },
    "form_not_found": {
        "en": "I could not find a form on this page. Please open the application page and ask me again.",
        "kn": "ಈ ಪುಟದಲ್ಲಿ ಅರ್ಜಿ ಫಾರ್ಮ್ ಕಾಣಲಿಲ್ಲ. ದಯವಿಟ್ಟು ಅರ್ಜಿ ಪುಟ ತೆರೆದು ಮತ್ತೆ ಕೇಳಿ.",
        "hi": "इस पेज पर कोई फ़ॉर्म नहीं मिला। कृपया आवेदन पेज खोलकर फिर से कहिए।",
    },
    "no_fields": {
        "en": "I could not read any fillable fields on this page. Some websites hide their forms from extensions.",
        "kn": "ಈ ಪುಟದಲ್ಲಿ ಭರ್ತಿ ಮಾಡುವ ಜಾಗಗಳನ್ನು ಓದಲು ಆಗಲಿಲ್ಲ. ಕೆಲವು ವೆಬ್ಸೈಟ್ಗಳು ತಮ್ಮ ಫಾರ್ಮ್ ಹುದ್ದಿಕೊಳ್ಳುತ್ತವೆ.",
        "hi": "इस पेज पर भरने वाली कोई जगह नहीं पढ़ सका। कुछ वेबसाइटें अपना फ़ॉर्म छिपा देती हैं।",
    },
    "proposals_ready": {
        "en": "I can fill {proposed} field(s). {missing} field(s) still need information from you. Please review the values before I fill them.",
        "kn": "ನಾನು {proposed} ಜಾಗ ಭರ್ತಿ ಮಾಡಬಲ್ಲೆ. ಇನ್ನೂ {missing} ಜಾಗಕ್ಕೆ ಮಾಹಿತಿ ಬೇಕು. ಭರ್ತಿ ಮಾಡುವ ಮೊದಲು ಮೌಲ್ಯಗಳನ್ನು ಪರಿಶೀಲಿಸಿ.",
        "hi": "मैं {proposed} जगह भर सकता हूँ। अभी {missing} जगह के लिए जानकारी चाहिए। भरने से पहले मान जाँच लें।",
    },
    "nothing_to_fill": {
        "en": "I have no new values to fill. The form may already be complete, or your saved information is not confirmed yet.",
        "kn": "ಭರ್ತಿ ಮಾಡಲು ಹೊಸ ಮಾಹಿತಿ ಇಲ್ಲ. ಫಾರ್ಮ್ ಈಗಾಗಲೇ ಪೂರ್ಣವಾಗಿರಬಹುದು ಅಥವಾ ನಿಮ್ಮ ಮಾಹಿತಿ ಇನ್ನೂ ದೃಢೀಕರಣಗೊಂಡಿಲ್ಲ.",
        "hi": "भरने के लिए नई जानकारी नहीं है। फ़ॉर्म पहले से भरा हो सकता है, या आपकी जानकारी अभी पुष्ट नहीं है।",
    },
    "missing_question": {
        "en": "What is your {field}?",
        "kn": "ನಿಮ್ಮ {field} ಏನು?",
        "hi": "आपका {field} क्या है?",
    },
    "unverified_fact": {
        "en": "You have a saved {field}, but it is not confirmed yet. Please confirm it in ElderEase before I use it.",
        "kn": "ನಿಮ್ಮ {field} ಉಳಿಸಲಾಗಿದೆ, ಆದರೆ ಇನ್ನೂ ದೃಢೀಕರಿಸಿಲ್ಲ. ಬಳಸುವ ಮೊದಲು ಎಲ್ಡರ್ಈಸ್ನಲ್ಲಿ ದೃಢೀಕರಿಸಿ.",
        "hi": "आपका {field} सहेजा है, पर अभी पुष्ट नहीं हुआ। उपयोग से पहले एल्डरईज़ में पुष्ट करें।",
    },
    "fill_complete": {
        "en": "Done. I filled {filled} field(s). Please check the form yourself. You can submit it when you are ready.",
        "kn": "ಮುಗಿಯಿತು. ನಾನು {filled} ಜಾಗ ಭರ್ತಿ ಮಾಡಿದ್ದೇನೆ. ದಯವಿಟ್ಟು ಫಾರ್ಮ್ ಪರಿಶೀಲಿಸಿ. ಸಿದ್ಧವಾದಾಗ ನೀವೇ ಸಲ್ಲಿಸಿ.",
        "hi": "हो गया। मैंने {filled} जगह भरी हैं। कृपया फ़ॉर्म खुद जाँच लें। तैयार हों तो आप खुद जमा करें।",
    },
    "fill_partial": {
        "en": "I filled {filled} field(s). {failed} could not be filled, so please check those fields yourself.",
        "kn": "ನಾನು {filled} ಜಾಗ ಭರ್ತಿ ಮಾಡಿದ್ದೇನೆ. {failed} ಜಾಗ ಭರ್ತಿ ಆಗಲಿಲ್ಲ, ಅವನ್ನು ನೀವೇ ಪರಿಶೀಲಿಸಿ.",
        "hi": "मैंने {filled} जगह भरीं। {failed} जगह नहीं भर सका, उन्हें आप खुद जाँच लें।",
    },
    "need_repeat": {
        "en": "I did not understand that. You can say, for example, help me fill this form.",
        "kn": "ನನಗೆ ಅರ್ಥವಾಗಲಿಲ್ಲ. ಉದಾಹರಣೆಗೆ, ಈ ಅರ್ಜಿ ತುಂಬಲು ಸಹಾಯ ಮಾಡಿ ಎಂದು ಹೇಳಿ.",
        "hi": "मैं समझ नहीं पाया। जैसे कहिए, यह फ़ॉर्म भरने में मदद करें।",
    },
    "repeat_requested": {
        "en": "Here is my last message again.",
        "kn": "ನನ್ನ ಕೊನೆಯ ಮಾತನ್ನು ಮತ್ತೆ ಹೇಳುತ್ತೇನೆ.",
        "hi": "मैं अपनी पिछली बात फिर कहता हूँ।",
    },
    "stopped": {
        "en": "Stopped. Tell me when you need help again.",
        "kn": "ನಿಲ್ಲಿಸಿದೆ. ಮತ್ತೆ ಸಹಾಯ ಬೇಕಾದಾಗ ಹೇಳಿ.",
        "hi": "रुक गया। फिर मदद चाहिए तो बताइए।",
    },
    "declaration_blocked": {
        "en": "The declaration and consent boxes must be read and ticked by you. I will never tick them for you.",
        "kn": "ಘೋಷಣೆ ಮತ್ತು ಒಪ್ಪಿಗೆ ಚೌಕಗಳನ್ನು ನೀವೇ ಓದಿ ಟಿಕ್ ಮಾಡಬೇಕು. ನಾನು ಅವನ್ನು ಎಂದಿಗೂ ಟಿಕ್ ಮಾಡುವುದಿಲ್ಲ.",
        "hi": "घोषणा और सहमति के बॉक्स आपको खुद पढ़कर टिक करने हैं। मैं उन्हें कभी टिक नहीं करूँगा।",
    },
    "language_switch": {
        "en": "Okay, I will speak in English.",
        "kn": "ಸರಿ, ನಾನು ಕನ್ನಡದಲ್ಲಿ ಮಾತನಾಡುತ್ತೇನೆ.",
        "hi": "ठीक है, मैं हिंदी में बोलूँगा।",
    },
    "saved_found": {
        "en": "I found your confirmed saved information and used it to prepare the form.",
        "kn": "ನಿಮ್ಮ ದೃಢೀಕೃತ ಮಾಹಿತಿ ಸಿಕ್ಕಿತು. ಅದನ್ನು ಬಳಸಿ ಅರ್ಜಿ ಸಿದ್ಧಪಡಿಸಿದ್ದೇನೆ.",
        "hi": "आपकी पुष्ट जानकारी मिल गई। उससे फ़ॉर्म तैयार किया है।",
    },
    "explain_prefix": {
        "en": "About {field}:",
        "kn": "{field} ಬಗ್ಗೆ:",
        "hi": "{field} के बारे में:",
    },
    "declined": {
        "en": "Okay, I will not fill anything. Nothing on the page has been changed.",
        "kn": "ಸರಿ, ನಾನು ಏನನ್ನೂ ಭರ್ತಿ ಮಾಡುವುದಿಲ್ಲ. ಪುಟದಲ್ಲಿ ಏನೂ ಬದಲಾಗಿಲ್ಲ.",
        "hi": "ठीक है, मैं कुछ नहीं भरूँगा। पेज पर कुछ नहीं बदला है।",
    },
    "filling": {
        "en": "Okay. I am filling {count} field(s) now. Please wait a moment.",
        "kn": "ಸರಿ. ಈಗ {count} ಜಾಗ ಭರ್ತಿ ಮಾಡುತ್ತಿದ್ದೇನೆ. ಸ್ವಲ್ಪ ಕಾಯಿರಿ.",
        "hi": "ठीक है। अब मैं {count} जगह भर रहा हूँ। एक पल रुकिए।",
    },
    "not_ready": {
        "en": "Please ask me to help fill the form first, then review the values.",
        "kn": "ಮೊದಲು ಅರ್ಜಿ ತುಂಬಲು ಸಹಾಯ ಕೇಳಿ, ನಂತರ ಮೌಲ್ಯಗಳನ್ನು ಪರಿಶೀಲಿಸಿ.",
        "hi": "पहले फ़ॉर्म भरने में मदद माँगिए, फिर मान जाँचें।",
    },
    "explanation_only": {
        "en": "I have explained the field. Tell me when you want to fill the form.",
        "kn": "ಜಾಗದ ಅರ್ಥ ಹೇಳಿದ್ದೇನೆ. ಭರ್ತಿ ಮಾಡಬೇಕಾದಾಗ ಹೇಳಿ.",
        "hi": "जगह का मतलब बता दिया। भरना हो तो बताइए।",
    },
    "confirmation_needed": {
        "en": "Please review each value. Tick the fields you want me to fill, then press Fill selected fields.",
        "kn": "ಪ್ರತಿ ಮೌಲ್ಯವನ್ನು ಪರಿಶೀಲಿಸಿ. ಭರ್ತಿ ಮಾಡಬೇಕಾದ ಜಾಗಗಳನ್ನು ಆರಿಸಿ, ನಂತರ 'ಆಯ್ದ ಜಾಗ ಭರ್ತಿ ಮಾಡಿ' ಒತ್ತಿ.",
        "hi": "हर मान जाँचें। जो जगह भरवानी हैं उन्हें चुनें, फिर 'चुनी जगह भरें' दबाएँ।",
    },
}


def t(key: str, language: str, **kwargs: object) -> str:
    language = language if language in {"kn", "en", "hi"} else "en"
    template = STRINGS.get(key, {}).get(language) or STRINGS.get(key, {}).get("en", key)
    try:
        return template.format(**kwargs)
    except (KeyError, IndexError):
        return template


def field_label(field_key: str, language: str) -> str:
    language = language if language in {"kn", "en", "hi"} else "en"
    labels = FIELD_LABELS.get(field_key)
    if labels:
        return labels.get(language, labels["en"])
    return field_key.replace("_", " ")


def explain_field(field_key: str | None, field_type: str, label: str, help_text: str, language: str) -> str:
    language = language if language in {"kn", "en", "hi"} else "en"
    base = ""
    if field_key and field_key in FIELD_EXPLANATIONS:
        base = FIELD_EXPLANATIONS[field_key].get(language, FIELD_EXPLANATIONS[field_key]["en"])
    elif field_type in TYPE_EXPLANATIONS:
        base = TYPE_EXPLANATIONS[field_type].get(language, TYPE_EXPLANATIONS[field_type]["en"])
    else:
        base = t("explain_prefix", language, field=label) + " " + TYPE_EXPLANATIONS["unknown"].get(
            language, TYPE_EXPLANATIONS["unknown"]["en"]
        )
    notes = []
    if label and field_key is None:
        notes.append(f"({label})")
    if help_text:
        notes.append(help_text.strip()[:200])
    return " ".join([base, *notes]).strip()
