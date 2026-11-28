"""Build "The Slayer.exe" (a small Windows launcher) plus its icon.

Uses the C# compiler that ships with Windows (.NET Framework 4), so nothing
needs installing. The exe must stay in this folder, next to index.html.

Run:  python build_app.py
"""
import base64
import io
import json
import os
import re
import subprocess
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
CSC = r"C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe"

# icon: the front-facing knight from the generated sprite sheet
text = open(os.path.join(HERE, "assets.js")).read()
knight_uri = json.loads(re.search(r"window\.ASSETS = (\{.*?\});", text, re.S).group(1))["knight"]
sheet = Image.open(io.BytesIO(base64.b64decode(knight_uri.split(",", 1)[1]))).convert("RGBA")
meta = json.loads(re.search(r"window\.META = (\{.*?\});", text, re.S).group(1))["knight"]
frame = sheet.crop((0, 0, meta["fw"], meta["fh"]))
frame = frame.crop(frame.getbbox())
side = max(frame.size) + 2
sq = Image.new("RGBA", (side, side), (0, 0, 0, 0))
sq.alpha_composite(frame, ((side - frame.width) // 2, (side - frame.height) // 2))
big = sq.resize((side * 7, side * 7), Image.NEAREST).resize((256, 256), Image.NEAREST)
ico = os.path.join(HERE, "launcher", "slayer.ico")
big.save(ico, sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
big.resize((64, 64), Image.NEAREST).save(os.path.join(HERE, "favicon.png"))

exe = os.path.join(HERE, "The Slayer.exe")
subprocess.run([CSC, "/nologo", "/target:winexe", "/optimize+", f"/win32icon:{ico}",
                "/reference:System.Windows.Forms.dll", f"/out:{exe}",
                os.path.join(HERE, "launcher", "SlayerLauncher.cs")], check=True)
print("built", exe)
