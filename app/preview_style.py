"""Only this fixed stylesheet is permitted inside the untrusted message preview."""
import base64
import hashlib

PREVIEW_STYLE = "html{color-scheme:dark}body{margin:0;padding:18px;background:#080f1a;color:#d3deee;font:13px/1.8 sans-serif;overflow-wrap:anywhere}#demo-status{margin:0 0 13px;padding-bottom:10px;border-bottom:1px solid #293a50;color:#9aacc3;font:11px monospace}#content{white-space:pre-wrap}"
PREVIEW_STYLE_HASH = base64.b64encode(hashlib.sha256(PREVIEW_STYLE.encode()).digest()).decode()
