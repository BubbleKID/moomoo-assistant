import json
from typing import Optional, List

import requests


def _split_for_discord(content: str, limit: int = 2000) -> List[str]:
	if len(content) <= limit:
		return [content]
	lines = content.splitlines()
	chunks: List[str] = []
	buf = ""
	for line in lines:
		# If a single line is too long, hard-split it into segments
		while len(line) > limit:
			part = line[: limit - 3] + "..."
			if buf:
				chunks.append(buf)
				buf = ""
			chunks.append(part)
			line = line[limit - 3 :]
		# Now line fits
		if len(buf) + len(line) + (1 if buf else 0) > limit:
			chunks.append(buf)
			buf = line
		else:
			buf = f"{buf}\n{line}" if buf else line
	if buf:
		chunks.append(buf)
	return chunks


def send_discord_message(webhook_url: str, content: str, username: Optional[str] = None) -> None:
	messages = _split_for_discord(content)
	for msg in messages:
		payload = {"content": msg}
		if username:
			payload["username"] = username
		resp = requests.post(
			webhook_url,
			data=json.dumps(payload),
			headers={"Content-Type": "application/json"},
			timeout=10,
		)
		if resp.status_code >= 300:
			raise RuntimeError(f"Discord webhook failed: {resp.status_code} {resp.text}")
