#!/usr/bin/env python3
"""Builds CryptoMiner.rbxlx from the Luau sources in src/.

src/<Service>/<Name>.lua          -> ModuleScript
src/<Service>/<Name>.server.lua   -> Script
src/<Service>/<Name>.client.lua   -> LocalScript
StarterPlayerScripts goes inside StarterPlayer.
"""
import itertools
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).parent
SRC = ROOT / "src"
OUT = ROOT / "CryptoMiner.rbxlx"

ref = (f"RBX{i}" for i in itertools.count())


def cdata(text):
    return "<![CDATA[" + text.replace("]]>", "]]]]><![CDATA[>") + "]]>"


def item(cls, name, children="", source=None):
    props = f'<string name="Name">{escape(name)}</string>'
    if source is not None:
        props += f'<ProtectedString name="Source">{cdata(source)}</ProtectedString>'
    return f'<Item class="{cls}" referent="{next(ref)}"><Properties>{props}</Properties>{children}</Item>\n'


def scripts(folder):
    out = ""
    for f in sorted(folder.glob("*.lua")):
        name = f.name
        if name.endswith(".server.lua"):
            cls, name = "Script", name[: -len(".server.lua")]
        elif name.endswith(".client.lua"):
            cls, name = "LocalScript", name[: -len(".client.lua")]
        else:
            cls, name = "ModuleScript", name[: -len(".lua")]
        out += item(cls, name, source=f.read_text(encoding="utf-8"))
    return out


HEADER = (
    '<roblox xmlns:xmime="http://www.w3.org/2005/05/xmlmime" '
    'xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" '
    'xsi:noNamespaceSchemaLocation="http://www.roblox.com/roblox.xsd" version="4">\n'
    '<Meta name="ExplicitAutoJoints">true</Meta>\n'
    '<External>null</External>\n<External>nil</External>\n'
)

body = item("Workspace", "Workspace")
body += item("ReplicatedStorage", "ReplicatedStorage", scripts(SRC / "ReplicatedStorage"))
body += item("ServerScriptService", "ServerScriptService", scripts(SRC / "ServerScriptService"))
body += item("StarterPlayer", "StarterPlayer",
             item("StarterPlayerScripts", "StarterPlayerScripts", scripts(SRC / "StarterPlayerScripts")))

OUT.write_text(HEADER + body + '</roblox>', encoding="utf-8")
print(f"Built {OUT} ({OUT.stat().st_size} bytes)")
