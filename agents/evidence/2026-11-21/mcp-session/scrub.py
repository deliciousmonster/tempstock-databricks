"""Copies the stream-json transcript, replacing bearer values, tokens, the host and $HOME."""
import os
import re
import sys

src, dst, host = sys.argv[1:4]
text = open(src, encoding="utf-8").read()
text = re.sub(r"(?i)bearer\s+[A-Za-z0-9._~+/=-]+", "Bearer <redacted>", text)
text = re.sub(r"dapi[0-9a-f]{20,}", "<redacted>", text)
text = re.sub(r"eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+", "<redacted-jwt>", text)
text = text.replace(host, "<host>").replace(os.path.expanduser("~"), "~")
open(dst, "w", encoding="utf-8").write(text)
print(f"scrubbed {src} -> {dst}")
