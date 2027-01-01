import json
import os
import glob
import shutil
import subprocess
import re

os.makedirs("icons", exist_ok=True)

games = []

def get_info(apk):
    result = subprocess.run(
        ["aapt", "dump", "badging", apk],
        capture_output=True,
        text=True
    )
    output = result.stdout

    name = re.search(r"application-label:'([^']*)'", output)
    package = re.search(r"package: name='([^']*)'", output)
    version = re.search(r"versionName='([^']*)'", output)
    icon = re.search(r"application-icon-\d+:'([^']*)'", output)

    return {
        "name": name.group(1) if name else os.path.basename(apk),
        "package": package.group(1) if package else "",
        "version": version.group(1) if version else "",
        "icon": icon.group(1) if icon else ""
    }

for apk in glob.glob("*.apk"):
    try:
        info = get_info(apk)
        icon_path = ""

        if info["icon"]:
            extracted = subprocess.run(
                ["aapt", "dump", "badging", apk],
                capture_output=True,
                text=True
            )

            temp = "temp_" + apk.replace(".apk", "")
            os.makedirs(temp, exist_ok=True)

            subprocess.run(
                ["unzip", "-o", apk, info["icon"], "-d", temp],
                capture_output=True
            )

            source = os.path.join(temp, info["icon"])

            if os.path.exists(source):
                icon_name = os.path.basename(apk) + ".png"
                destination = os.path.join("icons", icon_name)
                shutil.copy(source, destination)
                icon_path = destination

            shutil.rmtree(temp, ignore_errors=True)

        games.append({
            "name": info["name"],
            "package": info["package"],
            "version": info["version"],
            "apk": apk,
            "icon": icon_path
        })

        print("تمت إضافة:", info["name"])

    except Exception as e:
        print("خطأ في", apk, e)

with open("games.json", "w", encoding="utf-8") as f:
    json.dump(games, f, ensure_ascii=False, indent=2)

print("تم إنشاء قائمة الألعاب بنجاح.")
