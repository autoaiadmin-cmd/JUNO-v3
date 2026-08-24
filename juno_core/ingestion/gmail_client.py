import email
from email.header import decode_header
import imaplib
import logging
import os
from pathlib import Path
import time
from typing import Any, Dict, List, Optional
import uuid

from juno_core.config import settings, UPLOADS_DIR
from juno_core.models.execution import IngestedDocument, QueueItemStatus
from juno_core.database.db import save_document
from juno_core.extractor.document_engine import document_engine

logger = logging.getLogger("juno.gmail")


class GmailClient:
    """Monitors Gmail mailbox and downloads invoice attachments."""

    def __init__(self):
        self._connected = False

    def test_connection(self, user: Optional[str] = None, password: Optional[str] = None) -> bool:
        username = user or settings.gmail_user
        app_pwd = password or settings.gmail_app_password
        
        if not username or not app_pwd:
            return False
            
        try:
            mail = imaplib.IMAP4_SSL(settings.gmail_imap_server, settings.gmail_imap_port)
            mail.login(username, app_pwd)
            mail.logout()
            return True
        except Exception as e:
            logger.error(f"Gmail connection test failed: {e}")
            return False

    async def fetch_new_invoices(self) -> List[IngestedDocument]:
        """Fetch unread emails with attachments and process them."""
        username = settings.gmail_user
        app_pwd = settings.gmail_app_password
        
        if not username or not app_pwd:
            logger.info("Gmail credentials not configured. Skipping IMAP fetch.")
            return []

        ingested_docs = []
        
        try:
            mail = imaplib.IMAP4_SSL(settings.gmail_imap_server, settings.gmail_imap_port)
            mail.login(username, app_pwd)
            mail.select(settings.gmail_inbox_folder)
            
            # Search for unread emails
            status, messages = mail.search(None, 'UNSEEN')
            if status != 'OK':
                return []
                
            email_ids = messages[0].split()
            logger.info(f"Found {len(email_ids)} unread emails in Gmail inbox.")
            
            for msg_id in email_ids:
                status, msg_data = mail.fetch(msg_id, '(RFC822)')
                if status != 'OK':
                    continue
                    
                raw_email = msg_data[0][1]
                msg = email.message_from_bytes(raw_email)
                
                subject = self._clean_header(msg["Subject"])
                sender = self._clean_header(msg["From"])
                received_date = msg["Date"]
                
                # Check for attachments
                for part in msg.walk():
                    if part.get_content_maintype() == 'multipart':
                        continue
                    if part.get('Content-Disposition') is None:
                        continue
                        
                    filename = part.get_filename()
                    if filename:
                        clean_filename = self._clean_header(filename)
                        ext = Path(clean_filename).suffix.lower()
                        
                        if ext in [".pdf", ".png", ".jpg", ".jpeg", ".xlsx", ".xls", ".csv", ".docx", ".txt"]:
                            doc_id = f"doc_{uuid.uuid4().hex[:10]}"
                            stored_name = f"{doc_id}_{clean_filename}"
                            save_path = UPLOADS_DIR / stored_name
                            
                            with open(save_path, "wb") as f:
                                f.write(part.get_payload(decode=True))
                                
                            file_size = os.path.getsize(save_path)
                            
                            doc = IngestedDocument(
                                id=doc_id,
                                file_name=clean_filename,
                                file_path=str(save_path),
                                file_type=ext.replace(".", ""),
                                file_size_bytes=file_size,
                                source_email_id=msg_id.decode("utf-8", errors="ignore"),
                                source_sender=sender,
                                source_subject=subject,
                                source_received_at=received_date,
                                status=QueueItemStatus.PENDING_EXTRACTION
                            )
                            
                            await save_document(doc)
                            ingested_docs.append(doc)
                            logger.info(f"Ingested attachment: {clean_filename} from {sender}")
                            
            mail.logout()
        except Exception as e:
            logger.error(f"Error fetching emails from Gmail: {e}")
            
        return ingested_docs

    def _clean_header(self, header_val: Optional[str]) -> str:
        if not header_val:
            return ""
        decoded_list = decode_header(header_val)
        result = []
        for text, encoding in decoded_list:
            if isinstance(text, bytes):
                result.append(text.decode(encoding or "utf-8", errors="ignore"))
            else:
                result.append(str(text))
        return "".join(result)


gmail_client = GmailClient()
