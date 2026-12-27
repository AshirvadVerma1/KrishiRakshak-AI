"""Preliminary plant health screening: local image quality gate, then a cloud vision model."""
import base64
import io

from PIL import Image, ImageFilter, ImageStat

from ..utils.text import L
from . import llm


def quality(data: bytes):
    img = Image.open(io.BytesIO(data))
    w, h = img.size
    if w * h > 40_000_000:
        raise ValueError("Image too large")
    img = img.convert("RGB")
    small = img.copy()
    small.thumbnail((512, 512))
    gray = small.convert("L")
    brightness = ImageStat.Stat(gray).mean[0]
    edges = gray.filter(ImageFilter.FIND_EDGES).crop((2, 2, gray.width - 2, gray.height - 2))
    sharpness = ImageStat.Stat(edges).var[0]
    problems = []
    if min(w, h) < 300:
        problems.append(L("Image is too small (need at least 300 px).", "फोटो बहुत छोटी है (कम से कम 300 px)।"))
    if brightness < 45:
        problems.append(L("Too dark. Take it in daylight.", "बहुत अँधेरा है। दिन की रोशनी में लें।"))
    if brightness > 225:
        problems.append(L("Too bright / washed out.", "बहुत ज़्यादा रोशनी है।"))
    if sharpness < 40:
        problems.append(L("Blurry. Hold steady and focus on the leaf.", "धुंधली है। हाथ स्थिर रखकर पत्ती पर focus करें।"))
    img.thumbnail((1024, 1024))
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=85)  # re-encoding also drops EXIF / GPS data
    info = {"width": w, "height": h, "brightness": round(brightness), "sharpness": round(sharpness), "problems": problems}
    return info, "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


PROMPT = ('You screen crop leaf photos; this is not a diagnosis. Reply with JSON only: {"is_plant":true/false,'
          '"conditions":[{"en":"name","hi":"नाम"}],"confidence":"low|medium|high","observations":{"en":"","hi":""},'
          '"next_steps":{"en":"","hi":""}}. If unclear, use low confidence and an empty conditions list. Never give pesticide doses.')


def screen(data: bytes, crop: str):
    info, url = quality(data)
    if info["problems"]:
        return info, "rejected", None
    res = llm.parse_json(llm.ask(PROMPT, f"Crop: {crop}", url))
    if not res:
        return info, "unavailable", None
    if res.get("is_plant") is not True or res.get("confidence") not in ("medium", "high") or not res.get("conditions"):
        return info, "uncertain", res
    return info, "screened", res
