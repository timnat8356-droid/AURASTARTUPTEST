#!/usr/bin/env python3
"""Быстрая проверка vision-сервиса (HF Inference Providers, Qwen2.5-VL) с вашим
реальным токеном. Запускать на машине, где есть интернет и HF_TOKEN:

    export HF_TOKEN=hf_xxx...            # ваш токен с https://huggingface.co/settings/tokens
    python3 scripts/check_vlm.py          # синтетическое тестовое изображение
    python3 scripts/check_vlm.py me.jpg   # ваше реальное фото

Успех = напечатан dict с ключами цветотип/подтон_кожи/волосы/глаза/телосложение/стиль.
На синтетическом фото значения могут быть пустыми — это нормально, главное, что
запрос к HF прошёл и вернул JSON. На реальном фото вы увидите осмысленный анализ.
"""
import io
import os
import sys
import tempfile
from pathlib import Path

# Изолировать DATA_DIR, чтобы не плодить ./data рядом со скриптом.
os.environ.setdefault("DATA_DIR", tempfile.mkdtemp(prefix="aura_check_"))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "download"))

import app  # noqa: E402
from PIL import Image  # noqa: E402


def _sample_bytes():
    """Синтетическое изображение — только для проверки механики вызова."""
    im = Image.new("RGB", (480, 640), (170, 130, 100))
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=90)
    return buf.getvalue()


def main():
    if not app.HF_TOKEN:
        print("HF_TOKEN не задан. Создайте токен на "
              "https://huggingface.co/settings/tokens и:\n"
              "  export HF_TOKEN=hf_xxx...\n"
              "  python3 scripts/check_vlm.py [photo.jpg]", file=sys.stderr)
        return 2
    arg = sys.argv[1] if len(sys.argv) > 1 else None
    if arg:
        p = Path(arg)
        if not p.is_file():
            print(f"Файл не найден: {arg}", file=sys.stderr)
            return 2
        data = p.read_bytes()
        label = str(p)
    else:
        data = _sample_bytes()
        label = "<синтетическое тестовое изображение>"
    print(f"Модель : {app.VLM_MODEL}")
    print(f"Токен  : {app.HF_TOKEN[:6]}…{app.HF_TOKEN[-4:]}")
    print(f"Фото   : {label} ({len(data)} байт)")
    print("Запрос к HF Inference Providers… (до VLM_TIMEOUT=%ds)" % app.VLM_TIMEOUT)
    try:
        res = app.vlm_analyze_photo(data)
    except app.VisionError as e:
        print(f"\nОШИБКА vision: {e}", file=sys.stderr)
        print("Возможные причины: нет сети; модель не обслуживается serverless "
              "вашим токеном (смените VLM_MODEL); превышены лимиты Free-кредитов; "
              "токен недействителен.", file=sys.stderr)
        return 1
    print("\nРезультат (что увидит pipeline подбора):")
    for k in app.VLM_FIELDS:
        print(f"  {k:>14}: {res.get(k, '') or '<пусто>'}")
    if not any(res.values()):
        print("\nВсе поля пустые — фото не подошло для анализа. "
              "Попробуйте реальное фото (python3 scripts/check_vlm.py me.jpg).")
    print("\nOK — vision-сервис отвечает. Теперь запустите приложение с тем же HF_TOKEN.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
