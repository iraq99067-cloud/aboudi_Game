import os
import re
import json
import glob
import shutil
import subprocess
import zipfile
import xml.etree.ElementTree as ET

ICONS_DIR = "icons"
TEMP_DIR = "apk_decoded"

os.makedirs(ICONS_DIR, exist_ok=True)
games = []

def get_info(apk):
    result = subprocess.run(
        ["aapt", "dump", "badging", apk],
        capture_output=True,
        text=True,
        check=True
    )

    output = result.stdout

    def find(pattern):
        match = re.search(pattern, output)
        return match.group(1) if match else ""

    icons = re.findall(
        r"application-icon-\d+:'([^']+)'", output
    )

    return {
        "name": find(r"application-label:'([^']*)'") or os.path.basename(apk),
        "package": find(r"package: name='([^']*)'"),
        "version": find(r"versionName='([^']*)'"),
        "icons": icons
    }


def valid_image(path):
    try:
        with open(path, "rb") as f:
            data = f.read(16)

        return (
            data.startswith(b"\x89PNG\r\n\x1a\n")
            or data.startswith(b"\xff\xd8\xff")
            or (data.startswith(b"RIFF") and data[8:12] == b"WEBP")
        )
    except Exception:
        return False


def convert_image(source, destination):
    try:
        from PIL import Image

        image = Image.open(source).convert("RGBA")
        image.save(destination, "PNG")
        return True
    except Exception as error:
        print("فشل تحويل الصورة:", error)
        return False


def extract_icon(apk, icon_paths):
    base = os.path.splitext(os.path.basename(apk))[0]
    output = os.path.join(ICONS_DIR, base + ".png")

    # محاولة استخراج الصور المباشرة
    try:
        with zipfile.ZipFile(apk) as archive:
            files = set(archive.namelist())

            candidates = [
                p for p in icon_paths if p in files
            ]

            candidates += [
                p for p in files
                if re.search(
                    r"(mipmap|drawable)",
                    p,
                    re.I
                )
                and re.search(
                    r"(launcher|ic_launcher)",
                    p,
                    re.I
                )
                and p.lower().endswith(
                    (".png", ".webp", ".jpg", ".jpeg")
                )
            ]

            seen = set()

            for path in candidates:
                if path in seen:
                    continue

                seen.add(path)
                data = archive.read(path)

                temp_file = os.path.join(
                    TEMP_DIR, "icon" + os.path.splitext(path)[1]
                )

                with open(temp_file, "wb") as f:
                    f.write(data)

                if valid_image(temp_file):
                    if convert_image(temp_file, output):
                        return output

    except Exception as error:
        print("الاستخراج المباشر فشل:", error)

    # فك موارد APK باستخدام apktool
    decoded = os.path.join(
        TEMP_DIR,
        re.sub(r"[^a-zA-Z0-9_-]", "_", base)
    )

    try:
        subprocess.run(
            ["apktool", "d", "-f", "-s", apk, "-o", decoded],
            capture_output=True,
            text=True,
            check=True,
            timeout=180
        )

        candidates = []

        for root, dirs, files in os.walk(
            os.path.join(decoded, "res")
        ):
            for filename in files:
                path = os.path.join(root, filename)

                if not filename.lower().endswith(
                    (".png", ".webp", ".jpg", ".jpeg")
                ):
                    continue

                if re.search(
                    r"(launcher|ic_launcher)",
                    filename,
                    re.I
                ):
                    candidates.append(path)

        candidates.sort(
            key=lambda p: os.path.getsize(p),
            reverse=True
        )

        for source in candidates:
            if convert_image(source, output):
                return output

    except Exception as error:
        print("تعذر فك APK:", error)

    return ""


shutil.rmtree(TEMP_DIR, ignore_errors=True)
os.makedirs(TEMP_DIR, exist_ok=True)

for apk in sorted(glob.glob("*.apk")):
    try:
        info = get_info(apk)
        icon = extract_icon(apk, info["icons"])

        games.append({
            "name": info["name"],
            "package": info["package"],
            "version": info["version"],
            "apk": apk,
            "icon": icon
        })

        print("تمت معالجة:", info["name"])
        print("الأيقونة:", icon or "لم يتم العثور عليها")

    except Exception as error:
        print("خطأ في", apk, error)

shutil.rmtree(TEMP_DIR, ignore_errors=True)

with open("games.json", "w", encoding="utf-8") as file:
    json.dump(games, file, ensure_ascii=False, indent=2)

print("اكتمل بناء المتجر.")
print("عدد الألعاب:", len(games))
