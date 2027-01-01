import os
import re
import json
import glob
import shutil
import subprocess
import zipfile

ICONS_DIR = "icons"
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

    name = find(r"application-label:'([^']*)'")
    package = find(r"package: name='([^']*)'")
    version = find(r"versionName='([^']*)'")

    icons = re.findall(
        r"application-icon-(\d+):'([^']*)'",
        output
    )

    icons.sort(key=lambda x: int(x[0]), reverse=True)

    return {
        "name": name or os.path.basename(apk),
        "package": package,
        "version": version,
        "icons": [item[1] for item in icons]
    }


def image_extension(data):
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return ".png"

    if data.startswith(b"\xff\xd8\xff"):
        return ".jpg"

    if data.startswith(b"RIFF") and data[8:12] == b"WEBP":
        return ".webp"

    return None


def extract_icon(apk, paths):
    candidates = []

    try:
        with zipfile.ZipFile(apk, "r") as archive:
            files = set(archive.namelist())

            for path in paths:
                if path in files:
                    candidates.append(path)

            if not candidates:
                candidates = [
                    path for path in files
                    if re.search(
                        r"(?:mipmap|drawable)[^/]*/(?:ic_launcher|launcher)",
                        path,
                        re.IGNORECASE
                    )
                    and path.lower().endswith(
                        (".png", ".jpg", ".jpeg", ".webp")
                    )
                ]

            for path in candidates:
                try:
                    data = archive.read(path)
                    ext = image_extension(data)

                    if not ext:
                        continue

                    filename = os.path.splitext(
                        os.path.basename(apk)
                    )[0] + ext

                    destination = os.path.join(
                        ICONS_DIR, filename
                    )

                    with open(destination, "wb") as image:
                        image.write(data)

                    return destination

                except Exception:
                    continue

    except Exception as error:
        print("تعذر استخراج الأيقونة:", error)

    return ""


for apk in sorted(glob.glob("*.apk")):
    try:
        info = get_info(apk)
        icon_path = extract_icon(apk, info["icons"])

        game = {
            "name": info["name"],
            "package": info["package"],
            "version": info["version"],
            "apk": apk,
            "icon": icon_path
        }

        games.append(game)

        print("تمت إضافة:", info["name"])

    except Exception as error:
        print("خطأ في", apk, error)


with open("games.json", "w", encoding="utf-8") as file:
    json.dump(games, file, ensure_ascii=False, indent=2)

print("اكتمل إنشاء قائمة الألعاب.")
print("عدد الألعاب:", len(games))
