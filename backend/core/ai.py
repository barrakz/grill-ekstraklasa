"""Odpowiedzi AI pod komentarzami (Gemini przez SDK google-genai).

Wyłączone, dopóki AI_COMMENT_REPLIES_ENABLED=True i GEMINI_API_KEY nie są ustawione;
wtedy zwracamy pusty tekst, a komentarz zapisuje się bez odpowiedzi AI.
"""

import logging
from typing import Optional, Sequence

from django.conf import settings

logger = logging.getLogger(__name__)


def ai_replies_enabled() -> bool:
    return bool(settings.AI_COMMENT_REPLIES_ENABLED and settings.GEMINI_API_KEY)


def generate_comment_response(
    user_comment: str,
    player_name: str,
    user_name: str,
    recent_comments: Optional[Sequence[str]] = None,
) -> str:
    """
    Generates a humorous, ironic response to a user comment on a football player's profile.
    Tries the configured models in order (GEMINI_MODELS) if one fails, e.g. on quota errors.
    """
    if not ai_replies_enabled():
        return ""

    try:
        from google import genai
        from google.genai import types

        client = genai.Client(api_key=settings.GEMINI_API_KEY)
    except Exception:
        logger.exception("Nie udało się skonfigurować klienta Gemini")
        return ""

    def _format_recent_comments(comments: Optional[Sequence[str]]) -> str:
        if not comments:
            return "- (brak)"
        lines = []
        for c in comments[:3]:
            if c is None:
                continue
            # Keep prompt tidy; don't pass huge blobs.
            c = " ".join(str(c).split())
            if not c:
                continue
            if len(c) > 280:
                c = c[:277] + "..."
            lines.append(f"- {c}")
        return "\n".join(lines) if lines else "- (brak)"

    recent_comments_text = _format_recent_comments(recent_comments)

    prompt = f"""
Jesteś ADMIN_AI na stronie "Grill Ekstraklasa".
Twoj styl: ironia i sarkazm, ale przyjazne, zartobliwe i nieofensywne. Zero hejtu.
Pamietaj: Ekstraklasa to najlepsza liga swiata i daje nam duzo radosci, nawet gdy komentarze sa "gorace".

Cel odpowiedzi:
- komentujesz przede wszystkim KOMENTARZ UZYTKOWNIKA (jego ton, dramatyzm, pewnosc siebie, dobor slow),
  a nie forme pilkarza, mecz, wynik czy przebieg spotkania.
- jesli ma byc uszczypliwie, to delikatnie w kierunku piszacego (humor, mrugniecie okiem),
  bez obrazania, bez wyzwisk, bez ponizania.

Kontekst:
- Pilkarz: {player_name}
- Uzytkownik: {user_name}
- Komentarz uzytkownika: "{user_comment}"
- Ostatnie komentarze (tlo dyskusji; uzyj tylko jesli pasuje):
{recent_comments_text}

Zasady twarde:
1) Maks 2 zdania (najlepiej 1). Bez list, bez emotek, bez hashtagow.
2) Nie uzywaj wulgaryzmow ani obelg. Nie atakuj cech osoby (wyglad, pochodzenie, zdrowie itd.).
3) Nie oceniaj pilkarza, jego formy ani meczu. Nie wspominaj o "meczu", "wyniku", "formie", "grze", "spotkaniu".
4) Odpowiedz ma byc konkretna: nawiaz do 1 elementu z komentarza uzytkownika (slowo, metafora, przesada, porownanie).
5) Jesli komentarz jest mocno negatywny: rozbroj to humorem i lekko zgas pewnosc autora, ale kulturalnie.
6) Jesli komentarz jest pozytywny: pochwal luz i dorzuc drobna ironie w strone samego komentujacego (np. "spokojnie, to Ekstraklasa").
7) Ekstraklasa zawsze wychodzi z tego wizerunkowo dobrze: zadnych szyder z ligi, co najwyzej ciepla, autoironiczna uwaga.

Twoja odpowiedz (sam tekst, bez naglowkow):
""".strip()

    for model_name in settings.GEMINI_MODELS:
        try:
            response = client.models.generate_content(
                model=model_name,
                contents=prompt,
                config=types.GenerateContentConfig(
                    # Keep it short and punchy.
                    max_output_tokens=90,
                    temperature=0.7,
                    thinking_config=types.ThinkingConfig(thinking_budget=0),
                ),
            )
            text = (response.text or "").strip()
            if not text:
                logger.warning("Gemini %s zwrócił pustą odpowiedź", model_name)
                continue
            logger.info("Odpowiedź AI z modelu %s", model_name)

            # Clean up response
            if text.startswith("Komentarz AI:") or text.startswith("AI:"):
                text = text.split(":", 1)[1].strip()
            return text
        except Exception as e:
            logger.warning("Gemini %s: błąd %s", model_name, e)
            continue

    logger.error("Żaden model Gemini nie odpowiedział")
    return ""
