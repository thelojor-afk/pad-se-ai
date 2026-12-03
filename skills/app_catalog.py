import subprocess

def get_app_catalog():
    try:
        result = subprocess.run(
            [
                "adb", "shell", "cmd", "package",
                "query-activities", "--brief",
                "-a", "android.intent.action.MAIN",
                "-c", "android.intent.category.LAUNCHER"
            ],
            capture_output=True,
            text=True,
            timeout=30
        )

        if result.returncode != 0:
            return {"error": result.stderr.strip()}

        apps = {}

        for line in result.stdout.splitlines():
            line = line.strip()

            if "/" not in line or line.startswith("No activities"):
                continue

            package, activity = line.split("/", 1)
            apps[package] = activity

        return {
            "total": len(apps),
            "apps": apps
        }

    except Exception as error:
        return {"error": str(error)}


if __name__ == "__main__":
    result = get_app_catalog()
    print("Jumlah aplikasi:", result.get("total", 0))
    print("Error:", result.get("error", "Tidak ada"))
