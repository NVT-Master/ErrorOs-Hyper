import unittest
from pathlib import Path


WORKFLOW = Path(__file__).resolve().parents[1] / ".github" / "workflows" / "build.yml"


class TelegramNotificationConfigTests(unittest.TestCase):
    def test_private_recipient_uses_existing_owner_secret_with_channel_fallback(self):
        workflow = WORKFLOW.read_text(encoding="utf-8")
        private_recipient = (
            "TELEGRAM_CHAT_ID: "
            "${{ secrets.TELEGRAM_OWNER_ID || secrets.TELEGRAM_CHANNEL_ID }}"
        )

        self.assertEqual(workflow.count(private_recipient), 2)


if __name__ == "__main__":
    unittest.main()
