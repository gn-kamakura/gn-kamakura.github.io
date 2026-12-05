import base64, os, requests

def send(to, subject, text, attachment_path=None):
    body = {"from": os.environ["MAIL_FROM"], "to": [to], "subject": subject, "text": text}
    if attachment_path:
        with open(attachment_path, "rb") as f:
            body["attachments"] = [{"filename": os.path.basename(attachment_path), "content": base64.b64encode(f.read()).decode()}]
    r = requests.post("https://api.resend.com/emails", json=body, headers={"Authorization": f"Bearer {os.environ['RESEND_API_KEY']}"}, timeout=30)
    r.raise_for_status()

def alert_owner(subject, text):
    send(os.environ["OWNER_EMAIL"], f"[Beacon要対応] {subject}", text)
