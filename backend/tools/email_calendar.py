from langchain_core.tools import BaseTool
from pydantic import BaseModel, Field


class SendEmailInput(BaseModel):
    to: str = Field(description="Recipient email")
    subject: str = Field(description="Subject")
    body: str = Field(description="Body")


class EmailCalendarTool(BaseTool):
    name = "email_calendar"
    description = "Gmail and Google Calendar via OAuth2: send email, read inbox (last N), create event, list upcoming events."
    args_schema = SendEmailInput

    def _run(self, to: str = "", subject: str = "", body: str = "") -> str:
        # Stub: real implementation would use stored OAuth tokens per user/project
        return "Email/Calendar: configure OAuth2 and store tokens to enable."
