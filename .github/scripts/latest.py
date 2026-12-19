from pathlib import Path
import hashlib
import re
import subprocess
import zipfile

def select_jar():
    # Walk first-parent history so a merged upload takes effect at the merge.
    jars = {p.as_posix(): p for p in Path("packages").glob("*.jar")}
    if not jars:
        raise SystemExit("No player JAR in packages/")
    log = subprocess.check_output(["git", "log", "--first-parent", "--format=format:COMMIT", "--name-only",
                                   "--no-renames", "--", "packages/*.jar"], text=True)
    for commit in log.split("COMMIT\n"):
        changed = set(commit.splitlines()).intersection(jars)
        if len(changed) > 1:
            raise SystemExit("Upload only one player JAR per commit")
        if changed:
            return jars[changed.pop()]
    raise SystemExit("Unable to identify newest JAR")

def generate(jar):
    if jar.is_symlink() or not re.fullmatch(r"[A-Za-z0-9]{8}\.jar", jar.name):
        raise SystemExit("Use an eight-character alphanumeric JAR name")
    with zipfile.ZipFile(jar) as archive:
        if "META-INF/mods.toml" not in archive.namelist() or "plugin.yml" in archive.namelist():
            raise SystemExit("Expected a Forge mod")
    digest = hashlib.sha256(jar.read_bytes()).hexdigest()
    check = jar.with_suffix(".jar.sha256")
    checksum = f"{digest}  {jar.name}\n"
    if check.is_symlink():
        raise SystemExit("Unexpected symlink")
    if check.exists() and check.read_text().split()[:1] != [digest] and subprocess.check_output(
            ["git", "log", "-1", "--format=%H", "--", str(jar), str(check)]) == subprocess.check_output(
            ["git", "log", "-1", "--format=%H", "--", str(check)]):
        raise SystemExit("Checksum mismatch; replace the checksum together with the JAR")
    check.write_bytes(checksum.encode())
    url = f"/packages/{jar.name}?v={digest[:16]}"
    out = Path("packages/latest")
    out.mkdir(exist_ok=True)
    (out / "index.html").write_text(f"""<!doctype html>
<html lang="zh-CN"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>下载神战模组</title>
<meta http-equiv="refresh" content="0;url={url}">
<p>如果下载没有自动开始，请点击下方链接。</p>
<a href="{url}" download>下载神战模组</a> · <a href="/packages/latest.sha256">SHA-256</a>
</html>
""", encoding="utf-8")
    Path("packages/latest.sha256").write_bytes(checksum.encode())
    print(url)

if __name__ == "__main__":
    generate(select_jar())
