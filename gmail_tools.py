
import os
import pickle
from email.utils import parseaddr

from google.auth.transport.requests import Request
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build


SCOPES = [
    "https://www.googleapis.com/auth/gmail.modify"
]


# CONNECT GMAIL
def connect_gmail():

    creds = None

    if os.path.exists("token.pickle"):
        with open("token.pickle", "rb") as token:
            creds = pickle.load(token)

    if not creds or not creds.valid:

        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())

        else:
            flow = InstalledAppFlow.from_client_secrets_file(
                "credentials.json",
                SCOPES
            )

            creds = flow.run_local_server(port=0)

        with open("token.pickle", "wb") as token:
            pickle.dump(creds, token)

    service = build(
        "gmail",
        "v1",
        credentials=creds,
        cache_discovery=False
    )

    return service


# GET ALL MESSAGE IDS USING PAGINATION
def get_all_message_ids(service, query, max_results=None):

    messages = []
    page_token = None

    while True:

        params = {
            "userId": "me",
            "q": query,
            "maxResults": 500
        }

        if page_token:
            params["pageToken"] = page_token

        result = service.users().messages().list(
            **params
        ).execute(num_retries=2)

        messages.extend(result.get("messages", []))

        page_token = result.get("nextPageToken")

        if not page_token:
            break

        if max_results and len(messages) >= max_results:
            break

    if max_results:
        return messages[:max_results]

    return messages


# GET ACTUAL EMAIL COUNT
def get_query_count(service, query):

    messages = get_all_message_ids(
        service,
        query
    )

    return len(messages)


# GET EMAILS BY CATEGORY
def get_emails_by_query(service, query, max_results=50):

    messages = get_all_message_ids(
        service,
        query,
        max_results
    )

    emails = []

    for message in messages:

        try:

            email = service.users().messages().get(
                userId="me",
                id=message["id"],
                format="full"
            ).execute(num_retries=2)

            headers = email.get(
                "payload", {}
            ).get("headers", [])

            subject = "No Subject"
            sender = "Unknown Sender"

            for header in headers:

                if header["name"].lower() == "subject":
                    subject = header["value"]

                elif header["name"].lower() == "from":
                    sender = header["value"]

            emails.append({
                "id": message["id"],
                "subject": subject,
                "sender": sender,
                "snippet": email.get("snippet", ""),
                "labels": email.get("labelIds", [])
            })

        except Exception as e:
            print(
                f"Skipping email {message['id']}: {e}"
            )

    return emails


# GET INBOX EMAILS
def get_emails(service, max_results=50):

    return get_emails_by_query(
        service,
        "in:inbox",
        max_results
    )


# GET EMAIL COUNT
def get_email_count(service):

    return get_query_count(
        service,
        "in:inbox"
    )


# DASHBOARD COUNTS
def get_dashboard_counts(service):

    queries = {
        "total": "in:inbox",
        "unread": "in:inbox is:unread",
        "important": "in:inbox is:important",
        "spam": "in:spam",
        "promotions": "in:inbox category:promotions"
    }

    counts = {}

    for name, query in queries.items():

        counts[name] = get_query_count(
            service,
            query
        )

    return counts


# GET TRASH COUNT
def get_trash_count(service):

    return get_query_count(
        service,
        "in:trash"
    )


# GET SENDER-WISE STATISTICS
def get_sender_statistics(service):

    inbox_messages = get_all_message_ids(
        service,
        "in:inbox"
    )

    sender_data = {}

    for message in inbox_messages:

        try:

            email = service.users().messages().get(
                userId="me",
                id=message["id"],
                format="metadata",
                metadataHeaders=["From"]
            ).execute(num_retries=2)

            headers = email.get(
                "payload", {}
            ).get("headers", [])

            raw_sender = "Unknown Sender"

            for header in headers:

                if header["name"].lower() == "from":
                    raw_sender = header["value"]
                    break

            sender_name, sender_email = parseaddr(
                raw_sender
            )

            sender_key = (
                sender_email.lower()
                or raw_sender.lower()
            )

            if sender_key not in sender_data:

                sender_data[sender_key] = {
                    "name": sender_name or sender_email or raw_sender,
                    "email": sender_email,
                    "total": 0,
                    "unread": 0
                }

            sender_data[sender_key]["total"] += 1

            if "UNREAD" in email.get("labelIds", []):
                sender_data[sender_key]["unread"] += 1

        except Exception as e:

            print(
                f"Sender statistics error: {e}"
            )

    return sender_data


# GET EMAILS FROM ONE SENDER
def get_sender_emails(
    service,
    sender_email,
    max_results=50
):

    query = f"in:inbox from:{sender_email}"

    return get_emails_by_query(
        service,
        query,
        max_results
    )


# MOVE EMAIL TO TRASH
def delete_email(service, email_id):

    service.users().messages().trash(
        userId="me",
        id=email_id
    ).execute(num_retries=2)

    return True


# BULK DELETE
def delete_multiple_emails(service, email_ids):

    deleted_count = 0

    for email_id in email_ids:

        try:

            delete_email(
                service,
                email_id
            )

            deleted_count += 1

        except Exception as e:

            print(
                f"Could not move email to Trash: {e}"
            )

    return deleted_count


# RESTORE EMAIL FROM TRASH
def restore_email(service, email_id):

    service.users().messages().untrash(
        userId="me",
        id=email_id
    ).execute(num_retries=2)

    return True


# REFRESH EMAILS
def refresh_emails(service, max_results=50):

    return get_emails(
        service,
        max_results
    )