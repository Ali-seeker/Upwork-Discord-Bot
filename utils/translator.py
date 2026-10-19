"""
utils/translator.py — High-speed, resilient multi-engine translation utility.
Translates non-English posts into English using Google Translate Mobile App client (status 200, no captcha),
with MyMemory and Google Translate GTX fallbacks.
If text is already English, it returns immediately without alteration.
"""

import re
import requests
from curl_cffi import requests as cffi_requests
from logger import get_logger

logger = get_logger(__name__)

GOOGLE_MOBILE_ENDPOINT = "https://translate.google.com/translate_a/single"
GOOGLE_MOBILE_HEADERS = {
    "User-Agent": "GoogleTranslate/6.29.0.04.434419266 (Linux; U; Android 12; Pixel 6)",
}

MYMEMORY_ENDPOINT = "https://api.mymemory.translated.net/get"
GOOGLE_GTX_ENDPOINT = "https://translate.googleapis.com/translate_a/single"

LANGUAGE_NAMES = {
    "pt": "Portuguese",
    "pt-pt": "Portuguese",
    "pt-br": "Portuguese",
    "ja": "Japanese",
    "es": "Spanish",
    "fr": "French",
    "de": "German",
    "it": "Italian",
    "ur": "Urdu",
    "hi": "Hindi",
    "ar": "Arabic",
    "zh": "Chinese",
    "zh-cn": "Chinese (Simplified)",
    "zh-tw": "Chinese (Traditional)",
    "ko": "Korean",
    "ru": "Russian",
    "id": "Indonesian",
    "vi": "Vietnamese",
    "tr": "Turkish",
    "nl": "Dutch",
    "pl": "Polish",
    "uk": "Ukrainian",
    "bn": "Bengali",
    "fa": "Persian",
    "prs": "Persian",
    "th": "Thai",
    "el": "Greek",
    "cs": "Czech",
    "sv": "Swedish",
    "ro": "Romanian",
    "hu": "Hungarian",
}


class TextTranslator:
    """Session-managed multi-engine translator for job and post text."""

    def __init__(self):
        self.session = requests.Session()
        self.cffi_session = cffi_requests.Session(impersonate="chrome124")
        self._cache = {}

    def translate_to_english(self, text: str) -> tuple[str, str, bool]:
        """
        Translates text to English if it is in another language.
        Returns:
            (translated_text, detected_lang_code, was_translated)
        """
        if not text or not str(text).strip():
            return str(text or ""), "en", False

        clean_text = str(text).strip()
        if clean_text in self._cache:
            return self._cache[clean_text]

        # Handle long texts by chunking at sentence or paragraph boundaries (< 450 chars per chunk)
        if len(clean_text) > 450:
            sentences = re.split(r'(\n+|[\.\?\!]\s+)', clean_text)
            chunks = []
            curr = ""
            for s in sentences:
                if len(curr) + len(s) < 450:
                    curr += s
                else:
                    if curr:
                        chunks.append(curr)
                    curr = s
            if curr:
                chunks.append(curr)

            translated_parts = []
            detected_lang = "en"
            any_translated = False

            for ch in chunks:
                if not ch.strip():
                    translated_parts.append(ch)
                    continue
                t_sub, d_lang, was_tr = self.translate_to_english(ch.strip())
                translated_parts.append(t_sub)
                if was_tr:
                    any_translated = True
                    detected_lang = d_lang

            res = ("".join(translated_parts), detected_lang, any_translated)
            self._cache[clean_text] = res
            return res

        # Strategy 1: Google Translate Mobile App client (Primary - fast, no 429, no captcha)
        try:
            resp = self.session.get(
                GOOGLE_MOBILE_ENDPOINT,
                params={"client": "it", "sl": "auto", "tl": "en", "dt": "t", "q": clean_text},
                headers=GOOGLE_MOBILE_HEADERS,
                timeout=6,
            )
            if resp.status_code == 200:
                data = resp.json()
                detected_lang = str(data[2]).lower() if len(data) > 2 and data[2] else "en"

                if detected_lang in ("en", "en-us", "en-gb"):
                    res = (clean_text, "en", False)
                    self._cache[clean_text] = res
                    return res

                segments = []
                if data and isinstance(data[0], list):
                    for seg in data[0]:
                        if seg and isinstance(seg, list) and seg[0]:
                            segments.append(seg[0])
                translated_text = "".join(segments).strip()
                if translated_text:
                    res = (translated_text, detected_lang, True)
                    self._cache[clean_text] = res
                    return res
        except Exception as e:
            logger.debug(f"[TRANSLATE] Google Mobile Client attempt: {e}")

        # Strategy 2: MyMemory API (Secondary fallback, verifying quota)
        try:
            resp = self.session.get(
                MYMEMORY_ENDPOINT,
                params={"q": clean_text, "langpair": "autodetect|en"},
                timeout=6,
            )
            if resp.status_code == 200:
                json_data = resp.json()
                data = json_data.get("responseData", {})
                t_text = str(data.get("translatedText") or "").strip()
                d_lang = str(data.get("detectedLanguage") or "en").lower()

                # Guard against quota warnings and error messages
                if "MYMEMORY WARNING" not in t_text and "SELECT TWO DISTINCT" not in t_text:
                    if d_lang in ("en", "en-us", "en-gb"):
                        res = (clean_text, "en", False)
                        self._cache[clean_text] = res
                        return res
                    if t_text:
                        res = (t_text, d_lang, True)
                        self._cache[clean_text] = res
                        return res
        except Exception as e:
            logger.debug(f"[TRANSLATE] MyMemory API attempt: {e}")

        # Strategy 3: Google Translate GTX fallback via Chrome TLS
        try:
            resp = self.cffi_session.post(
                GOOGLE_GTX_ENDPOINT,
                data={
                    "client": "gtx",
                    "sl": "auto",
                    "tl": "en",
                    "dt": "t",
                    "q": clean_text,
                },
                timeout=6,
            )
            if resp.status_code == 200:
                data = resp.json()
                detected_lang = str(data[2]).lower() if len(data) > 2 and data[2] else "en"

                if detected_lang in ("en", "en-us", "en-gb"):
                    res = (clean_text, "en", False)
                    self._cache[clean_text] = res
                    return res

                translated_segments = []
                if data and isinstance(data[0], list):
                    for segment in data[0]:
                        if segment and isinstance(segment, list) and segment[0]:
                            translated_segments.append(segment[0])

                translated_text = "".join(translated_segments).strip()
                if translated_text:
                    res = (translated_text, detected_lang, True)
                    self._cache[clean_text] = res
                    return res
        except Exception as e:
            logger.debug(f"[TRANSLATE] Google GTX attempt: {e}")

        # If unable to translate or already English, return clean text
        res = (clean_text, "en", False)
        self._cache[clean_text] = res
        return res

    def translate_job(self, job: dict) -> dict:
        """
        Takes a job dictionary, translates title and description to English if needed,
        and adds translation metadata. Checks BOTH title and description for foreign content.
        """
        job_copy = dict(job)
        orig_title = str(job_copy.get("title", ""))
        orig_desc = str(job_copy.get("description", ""))

        trans_title, title_lang, title_tr = self.translate_to_english(orig_title)
        trans_desc, desc_lang, desc_tr = self.translate_to_english(orig_desc)

        is_foreign = (
            title_tr
            or desc_tr
            or (title_lang not in ("en", "en-us", "en-gb", "unknown") and bool(title_lang))
            or (desc_lang not in ("en", "en-us", "en-gb", "unknown") and bool(desc_lang))
        )

        if not is_foreign:
            return job_copy

        detected_lang = desc_lang if desc_tr else (title_lang if title_tr else "foreign")
        lang_name = LANGUAGE_NAMES.get(detected_lang, detected_lang.upper())
        logger.info(f"[TRANSLATE] 🌐 Translating post from {lang_name} ({detected_lang}) to English...")

        job_copy["title"] = trans_title
        job_copy["description"] = trans_desc
        job_copy["original_language"] = lang_name
        job_copy["original_title"] = orig_title
        job_copy["original_description"] = orig_desc
        job_copy["is_translated"] = True

        return job_copy


# Global singleton instance
default_translator = TextTranslator()


def translate_text(text: str) -> tuple[str, str, bool]:
    """Convenience helper to translate a string to English."""
    return default_translator.translate_to_english(text)


def translate_job_to_english(job: dict) -> dict:
    """Convenience helper to translate a job dictionary to English."""
    return default_translator.translate_job(job)
