from pathlib import Path
import json, re, subprocess, hashlib, zipfile, tempfile

repo = "CreaVerseTech/creaversetech.github.io"
release = json.loads(subprocess.check_output(["gh","api",f"repos/{repo}/releases/latest"]))
tag = release["tag_name"]
if not re.fullmatch(r"client-[A-Za-z0-9._-]+", tag):
    raise SystemExit("Expected a client release")
asset, = [a for a in release["assets"] if a["name"].endswith(".zip")]
name = asset["name"]
if not re.fullmatch(r"[A-Za-z0-9]{8}\.zip", name):
    raise SystemExit("Invalid client ZIP name")
url = f"https://github.com/{repo}/releases/download/{tag}/{name}"
with tempfile.TemporaryDirectory() as tmp:
    subprocess.run(["gh","release","download",tag,"-R",repo,"-p",name,"-D",tmp],check=True)
    file = Path(tmp)/name
    with file.open("rb") as f:
        digest = hashlib.file_digest(f,"sha256").hexdigest()
    if asset["digest"] != "sha256:"+digest:
        raise SystemExit("ZIP digest mismatch")
    with zipfile.ZipFile(file) as z:
        files = set(z.namelist())
        if not {"launch.bat","classpath.txt","runtime/bin/javaw.exe","mods/m6h3j1y8.jar"} <= files:
            raise SystemExit("Incomplete client")
        for folder in ("assets/", "versions/", "libraries/", "natives/"):
            if not any(n.startswith(folder) for n in files):
                raise SystemExit("Missing " + folder)
        if z.testzip() is not None:
            raise SystemExit("Damaged ZIP")
out = Path("packages/latest")
out.mkdir(parents=True,exist_ok=True)
(out/"index.html").write_text(f"""<!doctype html>
<html lang="zh-CN"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>神战完整客户端</title>
<meta http-equiv="refresh" content="0;url={url}">
<p>如果下载没有自动开始，请点击下方链接。</p>
<a href="{url}">下载 Windows 完整客户端 ZIP</a> · <a href="/packages/latest.sha256">SHA-256</a>
</html>
""",encoding="utf8")
Path("packages/latest.sha256").write_bytes(f"{digest}  {name}\n".encode())
