"""
Turns a technical failure into something a non-programmer can act on.

The platform already works out *why* a run failed - out of credit, daily
cap reached, model retired, key rejected - and then shows it as the
string a provider happened to return. A real user saw:

    Unexpected OpenRouter response: 'choices'

which names a missing JSON key rather than the fact that their account
had run out of credit. The diagnosis was correct and the presentation
made it useless.

This maps the raw text to a cause, and each cause to a sentence saying
what happened and what to do about it. It never invents a diagnosis: an
unrecognised error keeps its original text, because a wrong plain-English
guess is worse than a technical truth - it sends someone to fix the
thing that was not broken.
"""

from __future__ import annotations

import re

# (cause key, patterns). Order matters: the most specific cause that
# matches wins, so "out of credit" is tested before "rate limited".
_CAUSES: list[tuple[str, tuple[str, ...]]] = [
    (
        "paid_only",
        (r"requires a paid plan", r"upgrade your plan", r"subscription required"),
    ),
    (
        "no_credit",
        (
            r"insufficient",
            r"not enough credit",
            r"add more credit",
            r"402",
            r"payment required",
            r"billing",
        ),
    ),
    (
        "daily_quota",
        (
            r"free quota is exhausted",
            r"per day",
            r"daily limit",
            r"free-models-per-day",
            r"quota exceeded",
        ),
    ),
    (
        "rate_limited",
        (r"rate limit", r"too many requests", r"429"),
    ),
    (
        "model_gone",
        (
            r"end of life",
            r"no longer available",
            r"model not found",
            r"rejected the model",
            r"decommission",
            r"410",
        ),
    ),
    (
        "bad_key",
        (
            r"rejected the api key",
            r"invalid api key",
            r"unauthorized",
            r"authentication",
            r"401",
            r"api key.*not set",
        ),
    ),
    (
        "all_providers_down",
        (r"every configured ai provider is unavailable",),
    ),
    (
        "no_provider_configured",
        (r"no ai provider", r"no providers configured", r"chain is empty"),
    ),
    (
        "bad_response",
        (
            r"unexpected .* response",
            r"'choices'",
            r"invalid json",
            r"returned an empty",
        ),
    ),
    (
        "timeout",
        (r"timed out", r"timeout", r"connection aborted", r"read timeout"),
    ),
    (
        "ollama_not_running",
        (
            r"local ollama is not reachable",
            r"failed to connect to ollama",
            r"ollama is downloaded, running",
        ),
    ),
    (
        "offline",
        (
            r"connection error",
            r"failed to establish",
            r"name or service not known",
            r"nodename nor servname",
            r"max retries exceeded",
        ),
    ),
]

# Each cause names what happened, then exactly what to try. The steps
# are ordered cheapest-first: a user should not be told to add money
# before being told to wait a day or switch provider.
GUIDANCE: dict[str, dict[str, list[str] | str]] = {
    "no_credit": {
        "en": "Your account with this AI provider has run out of credit.",
        "ar": "نفد رصيد حسابك لدى مزوّد الذكاء الاصطناعي هذا.",
        "steps_en": [
            "Switch to another provider in backend/.env (AI_PROVIDER_CHAIN).",
            "Or install Ollama to generate locally with no account at all.",
            "Or add credit to the provider's account.",
        ],
        "steps_ar": [
            "بدّل إلى مزوّد آخر في backend/.env عبر AI_PROVIDER_CHAIN.",
            "أو ثبّت Ollama لتوليد محلي بلا حساب إطلاقًا.",
            "أو أضف رصيدًا إلى حسابك لدى المزوّد.",
        ],
    },
    "paid_only": {
        "en": "This model now needs a paid plan on this provider.",
        "ar": "هذا النموذج صار يحتاج خطة مدفوعة لدى هذا المزوّد.",
        "steps_en": [
            "Pick a different model for this provider in backend/.env.",
            "Or move another provider first in AI_PROVIDER_CHAIN.",
        ],
        "steps_ar": [
            "اختر نموذجًا آخر لهذا المزوّد في backend/.env.",
            "أو قدّم مزوّدًا آخر في AI_PROVIDER_CHAIN.",
        ],
    },
    "daily_quota": {
        "en": "You have used up today's free allowance with this provider.",
        "ar": "استهلكت حصتك المجانية اليوم لدى هذا المزوّد.",
        "steps_en": [
            "Wait until tomorrow - free allowances reset every 24 hours.",
            "Or switch provider in backend/.env (AI_PROVIDER_CHAIN).",
            "Or install Ollama, which has no allowance to run out.",
        ],
        "steps_ar": [
            "انتظر حتى الغد — الحصص المجانية تتجدد كل 24 ساعة.",
            "أو بدّل المزوّد في backend/.env عبر AI_PROVIDER_CHAIN.",
            "أو ثبّت Ollama، فليس له حصة تنفد.",
        ],
    },
    "rate_limited": {
        "en": "The provider is asking you to slow down.",
        "ar": "المزوّد يطلب منك التمهّل.",
        "steps_en": [
            "Wait a few minutes and try again.",
            "If it keeps happening, add a second provider so work can spread across both.",
        ],
        "steps_ar": [
            "انتظر بضع دقائق ثم أعد المحاولة.",
            "وإن تكرر، أضف مزوّدًا ثانيًا لتوزيع العمل بينهما.",
        ],
    },
    "model_gone": {
        "en": "The AI model this was set to use has been retired by the provider.",
        "ar": "النموذج المُعدّ للاستخدام سحبه المزوّد.",
        "steps_en": [
            "Try again - the platform looks up a replacement automatically.",
            "If it keeps failing, set a current model name in backend/.env.",
        ],
        "steps_ar": [
            "أعد المحاولة — المنصة تبحث عن بديل تلقائيًا.",
            "وإن تكرر الفشل، ضع اسم نموذج حالي في backend/.env.",
        ],
    },
    "bad_key": {
        "en": "The provider did not accept the API key.",
        "ar": "لم يقبل المزوّد مفتاح الواجهة البرمجية.",
        "steps_en": [
            "Check the key in backend/.env for extra spaces or a missing character.",
            "Create a fresh key on the provider's site and paste it in.",
            "Restart the backend server after editing the file.",
        ],
        "steps_ar": [
            "راجع المفتاح في backend/.env بحثًا عن مسافة زائدة أو حرف ناقص.",
            "أنشئ مفتاحًا جديدًا من موقع المزوّد وألصقه.",
            "أعد تشغيل الخادم بعد تعديل الملف.",
        ],
    },
    "all_providers_down": {
        "en": "None of the configured AI providers could be reached.",
        "ar": "تعذّر الوصول إلى أي من المزوّدين المُعدّين.",
        "steps_en": [
            "Run the machine check below - it works with no keys at all and shows whether the problem is your setup.",
            "Check that at least one API key in backend/.env is filled in.",
            "Install Ollama for generation that never depends on an outside service.",
        ],
        "steps_ar": [
            "شغّل فحص الجهاز أدناه — يعمل بلا مفاتيح ويبيّن إن كانت المشكلة في إعدادك.",
            "تأكد أن مفتاحًا واحدًا على الأقل مملوء في backend/.env.",
            "ثبّت Ollama لتوليد لا يعتمد على أي خدمة خارجية.",
        ],
    },
    "no_provider_configured": {
        "en": "No AI provider has been set up yet.",
        "ar": "لم يُعدّ أي مزوّد ذكاء اصطناعي بعد.",
        "steps_en": [
            "Copy backend/.env.example to backend/.env.",
            "Add one API key - the file lists free options.",
            "Restart the backend server.",
        ],
        "steps_ar": [
            "انسخ backend/.env.example إلى backend/.env.",
            "أضف مفتاحًا واحدًا — الملف يسرد خيارات مجانية.",
            "أعد تشغيل الخادم.",
        ],
    },
    "bad_response": {
        "en": "The AI provider sent back something the platform could not read.",
        "ar": "أرسل المزوّد ردًّا لم تستطع المنصة قراءته.",
        "steps_en": [
            "Try again - this is often temporary.",
            "If it repeats, the provider may be out of credit or rate limited; check your account there.",
            "Or switch provider in backend/.env.",
        ],
        "steps_ar": [
            "أعد المحاولة — غالبًا ما يكون هذا مؤقتًا.",
            "وإن تكرر، قد يكون الرصيد نفد أو الحصة استُهلكت؛ راجع حسابك لدى المزوّد.",
            "أو بدّل المزوّد في backend/.env.",
        ],
    },
    "timeout": {
        "en": "The AI provider took too long to answer.",
        "ar": "استغرق المزوّد وقتًا أطول من اللازم للرد.",
        "steps_en": [
            "Try again - providers are often slower at busy times.",
            "A shorter, simpler idea also generates faster.",
        ],
        "steps_ar": [
            "أعد المحاولة — المزوّدون أبطأ في أوقات الذروة.",
            "وفكرة أقصر وأبسط تُولَّد أسرع أيضًا.",
        ],
    },
    "ollama_not_running": {
        "en": "Ollama is not running on this machine.",
        "ar": "برنامج Ollama لا يعمل على هذا الجهاز.",
        "steps_en": [
            "Install it from https://ollama.com if you have not already.",
            "Open a terminal and run: ollama pull qwen2.5-coder:7b",
            "Leave Ollama running, then try again. It needs no key and has no quota.",
        ],
        "steps_ar": [
            "ثبّته من https://ollama.com إن لم تكن فعلت.",
            "افتح طرفية ونفّذ: ollama pull qwen2.5-coder:7b",
            "أبقِ Ollama يعمل ثم أعد المحاولة. لا يحتاج مفتاحًا ولا حصة له.",
        ],
    },
    "offline": {
        "en": "The server could not reach the internet.",
        "ar": "تعذّر على الخادم الوصول إلى الإنترنت.",
        "steps_en": [
            "Check this machine's internet connection.",
            "If you are behind a company network or VPN, it may be blocking the provider.",
        ],
        "steps_ar": [
            "تحقق من اتصال هذا الجهاز بالإنترنت.",
            "وإن كنت خلف شبكة شركة أو VPN، فقد تكون تحجب المزوّد.",
        ],
    },
}


def classify(raw: str) -> str | None:
    """The cause key for a raw error, or None when nothing matches."""

    if not raw:
        return None

    text = str(raw).lower()

    for cause, patterns in _CAUSES:
        if any(re.search(pattern, text) for pattern in patterns):
            return cause

    return None


def explain(raw: str, lang: str = "en") -> dict:
    """
    A plain-language explanation, or the original text unchanged.

    An unrecognised error is returned as-is rather than guessed at. A
    confident wrong explanation sends someone to fix a thing that was
    never broken, which is worse than showing them a technical string
    they can search for.
    """

    cause = classify(raw)
    language = "ar" if lang == "ar" else "en"

    if cause is None:
        return {
            "cause": None,
            "title": str(raw or ""),
            "steps": [],
            "technical": str(raw or ""),
        }

    entry = GUIDANCE[cause]

    return {
        "cause": cause,
        "title": entry[language],
        "steps": entry[f"steps_{language}"],
        # Kept so the original is never lost - useful when reporting a
        # problem, and the only honest record of what actually happened.
        "technical": str(raw),
    }
