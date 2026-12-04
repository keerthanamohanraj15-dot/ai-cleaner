
import streamlit as st

from gmail_tools import (
    connect_gmail,
    get_emails,
    get_dashboard_counts,
    get_trash_count,
    get_sender_statistics,
    delete_email,
    get_emails_by_query,
    restore_email,
    delete_multiple_emails
)

from agent import analyze_email
from database import create_table, save_analysis


# PAGE CONFIG
st.set_page_config(
    page_title="AI Email Cleaner",
    page_icon="📧",
    layout="wide"
)


# LOAD CSS
def load_css():
    try:
        with open("style.css", "r", encoding="utf-8") as file:
            css = file.read()

        st.markdown(
            f"<style>{css}</style>",
            unsafe_allow_html=True
        )

    except FileNotFoundError:
        st.warning("style.css file not found!")


load_css()
create_table()


# SESSION STATE
defaults = {
    "service": None,
    "emails": [],
    "dashboard_counts": {},
    "confirm_delete": None,
    "bulk_delete_ids": [],
    "selected_category": None,
    "selected_sender": None,
    "sender_filter": "All"
}

for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value


# SIDEBAR
st.sidebar.title("📧 AI Email Cleaner")
st.sidebar.caption("Smart Inbox Management")

page = st.sidebar.radio(
    "NAVIGATION",
    [
        "Dashboard",
        "Connect Gmail",
        "All Emails",
        "Trash",
        "AI Analysis"
    ]
)

st.sidebar.divider()
st.sidebar.markdown("🤖 **AI Model:** Llama 3.2")
st.sidebar.markdown("⚡ **Powered by Streamlit")


# MAIN HEADER
st.title("📧 AI Email Cleaner")
st.caption("Your Smart AI-Powered Inbox Assistant")
st.divider()


# EMAIL DISPLAY FUNCTION
def show_category_emails(query, title, is_trash=False):

    st.subheader(title)

    try:
        emails = get_emails_by_query(
            st.session_state.service,
            query,
            max_results=100
        )

        st.write(f"Emails loaded: {len(emails)}")

        if not emails:
            st.info("No emails found.")
            return

        for email in emails:

            with st.container(border=True):

                st.markdown(f"### 📧 {email['subject']}")

                st.write("**Sender:**", email["sender"])
                st.write("**Preview:**", email["snippet"])

                labels = email.get("labels", [])

                if "UNREAD" in labels:
                    st.caption("🔵 Unread")
                else:
                    st.caption("Read")

                if is_trash:

                    if st.button(
                        "↩️ Restore",
                        key="restore_" + email["id"]
                    ):

                        try:
                            restore_email(
                                st.session_state.service,
                                email["id"]
                            )

                            st.success("Email restored!")
                            st.rerun()

                        except Exception as e:
                            st.error(str(e))

                else:

                    if st.button(
                        "🗑️ Move to Trash",
                        key="category_delete_" + email["id"]
                    ):

                        st.session_state.confirm_delete = email["id"]
                        st.rerun()

    except Exception as e:
        st.error(f"Unable to load emails: {e}")


# CONNECT GMAIL
if page == "Connect Gmail":

    st.header("🔗 Connect Your Gmail")

    if st.session_state.service:

        st.success("Gmail is connected!")

        if st.button("Disconnect Gmail"):

            st.session_state.service = None
            st.session_state.emails = []
            st.session_state.dashboard_counts = {}
            st.session_state.selected_sender = None

            st.rerun()

    else:

        if st.button("📩 Connect Gmail"):

            try:
                with st.spinner("Connecting to Gmail..."):
                    st.session_state.service = connect_gmail()

                st.success("Gmail Connected Successfully!")
                st.rerun()

            except Exception as e:
                st.error(f"Connection Error: {e}")


# DASHBOARD
elif page == "Dashboard":

    st.header("📊 Dashboard")
    st.write("Your Gmail inbox statistics.")

    if st.session_state.service:

        try:

            with st.spinner("Loading Gmail statistics..."):

                counts = get_dashboard_counts(
                    st.session_state.service
                )

                counts["trash"] = get_trash_count(
                    st.session_state.service
                )

                sender_data = get_sender_statistics(
                    st.session_state.service
                )

            st.session_state.dashboard_counts = counts

            # EMAIL OVERVIEW
            st.subheader("📬 Email Overview")

            categories = [
                ("📨 Total Emails", "total"),
                ("🔔 Unread Emails", "unread"),
                ("⭐ Important Emails", "important"),
                ("🚫 Spam Emails", "spam"),
                ("🎁 Promotions", "promotions"),
                ("🗑️ Trash", "trash")
            ]

            for row in range(0, 6, 3):

                cols = st.columns(3)

                for index, col in enumerate(cols):

                    name, key = categories[row + index]

                    with col:

                        st.metric(
                            name,
                            counts.get(key, 0)
                        )

                        if st.button(
                            "View " + name,
                            key="view_" + key,
                            use_container_width=True
                        ):

                            st.session_state.selected_category = key
                            st.session_state.selected_sender = None
                            st.rerun()

            # CATEGORY EMAILS
            selected = st.session_state.selected_category

            if selected:

                category_queries = {
                    "total": ("in:inbox", "📨 Total Inbox Emails"),
                    "unread": ("in:inbox is:unread", "🔔 Unread Emails"),
                    "important": ("in:inbox is:important", "⭐ Important Emails"),
                    "spam": ("in:spam", "🚫 Spam Emails"),
                    "promotions": ("in:inbox category:promotions", "🎁 Promotions"),
                    "trash": ("in:trash", "🗑️ Trash Emails")
                }

                query, title = category_queries[selected]

                st.divider()

                show_category_emails(
                    query,
                    title,
                    is_trash=(selected == "trash")
                )

                if st.button("✖ Close Category"):
                    st.session_state.selected_category = None
                    st.rerun()

            # SENDER STATISTICS TABLE
            st.divider()

            st.subheader("📊 Sender-wise Email Statistics")

            if sender_data:

                sender_items = sorted(
                    sender_data.items(),
                    key=lambda item: item[1]["total"],
                    reverse=True
                )

                sender_rows = []

                for sender_key, data in sender_items:

                    sender_rows.append({
                        "Sender Name": data["name"],
                        "Email Address": data["email"],
                        "Total Emails": data["total"],
                        "Unread Emails": data["unread"]
                    })

                st.dataframe(
                    sender_rows,
                    use_container_width=True,
                    hide_index=True
                )

                # SELECT SENDER
                st.subheader("📨 View Sender Emails")

                sender_options = {
                    f"{data['name']} ({data['total']} emails)": sender_key
                    for sender_key, data in sender_items
                }

                selected_option = st.selectbox(
                    "Select Sender",
                    ["Select a sender"] + list(sender_options.keys())
                )

                if selected_option != "Select a sender":

                    selected_sender = sender_options[selected_option]

                    data = sender_data[selected_sender]

                    st.write("**Sender:**", data["name"])
                    st.write("**Email:**", data["email"])
                    st.write("**Total Emails:**", data["total"])
                    st.write("**Unread Emails:**", data["unread"])

                    sender_filter = st.selectbox(
                        "Filter Emails",
                        ["All", "Unread", "Read"],
                        key="sender_filter_select"
                    )

                    query = f"in:inbox from:{data['email']}"

                    if sender_filter == "Unread":
                        query += " is:unread"

                    elif sender_filter == "Read":
                        query += " is:read"

                    show_category_emails(
                        query,
                        data["name"] + " Emails"
                    )

            else:
                st.info("No sender information found.")

            # AI INFO
            st.divider()

            st.info(
                "Use AI Analysis to classify emails using Llama 3.2."
            )

        except Exception as e:
            st.error(f"Dashboard Error: {e}")

    else:
        st.warning("Please connect Gmail first.")


# ALL EMAILS
elif page == "All Emails":

    st.header("📬 All Emails")

    if st.session_state.service:

        if st.button("📥 Fetch Emails"):

            try:

                with st.spinner("Fetching emails..."):

                    st.session_state.emails = get_emails(
                        st.session_state.service,
                        max_results=100
                    )

                st.success("Emails fetched successfully!")

            except Exception as e:
                st.error(str(e))

        emails = st.session_state.emails

        if emails:

            search = st.text_input(
                "🔍 Search by subject or sender"
            )

            read_filter = st.selectbox(
                "Email Status",
                ["All", "Unread", "Read"]
            )

            filtered_emails = []

            for email in emails:

                matches_search = search.lower() in (
                    email["subject"] + email["sender"]
                ).lower()

                is_unread = "UNREAD" in email.get("labels", [])

                matches_status = (
                    read_filter == "All"
                    or (read_filter == "Unread" and is_unread)
                    or (read_filter == "Read" and not is_unread)
                )

                if matches_search and matches_status:
                    filtered_emails.append(email)

            st.write(f"Showing {len(filtered_emails)} emails")

            selected_ids = []

            if st.button("Select All Visible Emails"):

                st.session_state.bulk_delete_ids = [
                    email["id"] for email in filtered_emails
                ]

                st.rerun()

            for email in filtered_emails:

                with st.expander("📧 " + email["subject"]):

                    st.write("**Sender:**", email["sender"])
                    st.write("**Preview:**", email["snippet"])

                    is_unread = "UNREAD" in email.get("labels", [])

                    st.write(
                        "Status:",
                        "🔵 Unread" if is_unread else "Read"
                    )

                    selected = st.checkbox(
                        "Select email",
                        key="select_" + email["id"]
                    )

                    if selected:
                        selected_ids.append(email["id"])

                    if st.button(
                        "🗑️ Delete Email",
                        key="delete_" + email["id"]
                    ):

                        st.session_state.confirm_delete = email["id"]
                        st.rerun()

            st.divider()
            st.subheader("🗑️ Bulk Email Cleaner")

            st.write(f"Selected Emails: {len(selected_ids)}")

            if st.button("Move Selected to Trash"):

                if selected_ids:
                    st.session_state.bulk_delete_ids = selected_ids
                    st.rerun()
                else:
                    st.warning("Please select emails first.")

            if st.session_state.bulk_delete_ids:

                st.warning(
                    f"Confirm moving {len(st.session_state.bulk_delete_ids)} emails to Trash?"
                )

                col1, col2 = st.columns(2)

                with col1:

                    if st.button("Confirm Bulk Delete"):

                        try:

                            deleted = delete_multiple_emails(
                                st.session_state.service,
                                st.session_state.bulk_delete_ids
                            )

                            st.session_state.bulk_delete_ids = []
                            st.session_state.emails = []

                            st.success(
                                f"{deleted} emails moved to Trash!"
                            )

                            st.rerun()

                        except Exception as e:
                            st.error(str(e))

                with col2:

                    if st.button("Cancel Bulk Delete"):
                        st.session_state.bulk_delete_ids = []
                        st.rerun()

        else:
            st.info("Click Fetch Emails to load your inbox.")

    else:
        st.warning("Please connect Gmail first.")


# TRASH
elif page == "Trash":

    st.header("🗑️ Trash Emails")

    if st.session_state.service:

        try:

            trash_count = get_trash_count(
                st.session_state.service
            )

            st.metric("Total Emails in Trash", trash_count)

            show_category_emails(
                "in:trash",
                "Deleted Emails",
                is_trash=True
            )

        except Exception as e:
            st.error(f"Trash Error: {e}")

    else:
        st.warning("Please connect Gmail first.")


# AI ANALYSIS
elif page == "AI Analysis":

    st.header("🤖 AI Email Analysis")

    if not st.session_state.service:
        st.warning("Please connect Gmail first.")

    else:

        if st.button("📥 Fetch Emails for AI"):

            try:

                st.session_state.emails = get_emails(
                    st.session_state.service,
                    max_results=100
                )

            except Exception as e:
                st.error(str(e))

        if not st.session_state.emails:
            st.warning("Fetch emails first.")

        else:

            for email in st.session_state.emails:

                with st.expander("✨ " + email["subject"]):

                    st.write("**Sender:**", email["sender"])
                    st.write("**Message:**", email["snippet"])

                    if st.button(
                        "🧠 Analyze Email",
                        key="analyze_" + email["id"]
                    ):

                        try:

                            with st.spinner("AI is analyzing..."):

                                result = analyze_email(
                                    email["subject"],
                                    email["sender"],
                                    email["snippet"]
                                )

                                save_analysis(
                                    email["id"],
                                    email["subject"],
                                    email["sender"],
                                    "AI Classified",
                                    result
                                )

                            st.success("Analysis Completed!")
                            st.write(result)

                        except Exception as e:
                            st.error(f"AI Error: {e}")


# INDIVIDUAL DELETE CONFIRMATION
if (
    st.session_state.service
    and st.session_state.confirm_delete
):

    st.divider()

    st.warning(
        "Are you sure you want to move this email to Trash?"
    )

    col1, col2 = st.columns(2)

    with col1:

        if st.button("Confirm Delete"):

            try:

                delete_email(
                    st.session_state.service,
                    st.session_state.confirm_delete
                )

                st.session_state.confirm_delete = None

                st.success("Email moved to Trash!")

                st.rerun()

            except Exception as e:
                st.error(str(e))

    with col2:

        if st.button("Cancel Delete"):

            st.session_state.confirm_delete = None
            st.rerun()
@st.cache_data(ttl=300)
def cached_dashboard_counts(_service):
    counts = get_dashboard_counts(_service)
    counts["trash"] = get_trash_count(_service)
    return counts