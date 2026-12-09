
import streamlit as st
import requests

# =========================================================
# CONFIGURATION
# =========================================================

API_URL = "http://127.0.0.1:8000"
MAX_FILE_SIZE = 10 * 1024 * 1024

st.set_page_config(
    page_title="DocuMind | Personal AI Workspace",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="expanded"
)


# =========================================================
# SESSION STATE
# =========================================================

defaults = {
    "document_id": None,
    "document_name": None,
    "conversation_id": None,
    "chat_history": [],
    "active_view": "home",
    "summary": None,
    "extracted_info": None,
    "saved_conversations": [],
    "theme": "Light",
}

for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value


# =========================================================
# THEME COLORS
# =========================================================

dark = st.session_state.theme == "Dark"

if dark:
    BG = "#111218"
    PANEL = "#1b1d27"
    CARD = "#20232e"
    TEXT = "#f1f1f7"
    MUTED = "#a4a6b5"
    BORDER = "#303341"
    INPUT = "#252836"
    ACCENT = "#8064ff"
    SOFT = "#29243f"
else:
    BG = "#f7f7fb"
    PANEL = "#ffffff"
    CARD = "#ffffff"
    TEXT = "#20202c"
    MUTED = "#77788b"
    BORDER = "#e8e7ef"
    INPUT = "#ffffff"
    ACCENT = "#6748ed"
    SOFT = "#f0edff"


# =========================================================
# CUSTOM CSS
# =========================================================

st.markdown(f"""
<style>

:root {{
    --dm-bg: {BG};
    --dm-panel: {PANEL};
    --dm-card: {CARD};
    --dm-text: {TEXT};
    --dm-muted: {MUTED};
    --dm-border: {BORDER};
    --dm-input: {INPUT};
    --dm-accent: {ACCENT};
    --dm-soft: {SOFT};
}}

.stApp {{
    background: var(--dm-bg);
    color: var(--dm-text);
}}

.block-container {{
    max-width: 1250px;
    padding-top: 2rem;
    padding-bottom: 3rem;
}}

#MainMenu,
footer {{
    visibility: hidden;
}}

[data-testid="stHeader"] {{
    background: transparent;
}}

/* =========================================
   SIDEBAR
========================================= */

[data-testid="stSidebar"] {{
    background: #17171e;
    border-right: 1px solid #292932;
}}

[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p {{
    color: #eeeeF5;
}}

[data-testid="stSidebar"] .stButton > button {{
    background: #24242f;
    color: #ffffff !important;
    border: 1px solid #343442;
    text-align: left;
    border-radius: 9px;
}}

[data-testid="stSidebar"] .stButton > button:hover {{
    background: #34304e;
    border-color: #8064ff;
    color: #ffffff !important;
}}

.brand {{
    font-size: 25px;
    font-weight: 800;
    letter-spacing: -0.8px;
    color: #ffffff;
}}

.brand-icon {{
    background: linear-gradient(135deg, #8064ff, #e34bb5);
    width: 35px;
    height: 35px;
    border-radius: 11px;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 20px;
}}

.sidebar-caption {{
    color: #9999aa;
    font-size: 11px;
    letter-spacing: 1.2px;
    font-weight: 700;
    margin-top: 24px;
    margin-bottom: 10px;
}}

/* =========================================
   THEME SELECTOR FIX
   White selector with dark readable text
   in both Light and Dark modes.
========================================= */

[data-testid="stSidebar"] [data-testid="stSelectbox"] label {{
    color: #eeeeF5 !important;
}}

[data-testid="stSidebar"] [data-testid="stSelectbox"] div[data-baseweb="select"] {{
    background-color: #ffffff !important;
    border-radius: 9px !important;
}}

[data-testid="stSidebar"] [data-testid="stSelectbox"] div[data-baseweb="select"] * {{
    color: #222222 !important;
}}

[data-testid="stSidebar"] [data-testid="stSelectbox"] svg {{
    fill: #555555 !important;
    color: #555555 !important;
}}

/* Dropdown options */
[data-baseweb="popover"] li {{
    color: #222222 !important;
    background: #ffffff !important;
}}

[data-baseweb="popover"] li:hover {{
    background: #eeeeff !important;
}}

/* =========================================
   MAIN WORKSPACE
========================================= */

.workspace-title {{
    font-size: 31px;
    font-weight: 750;
    letter-spacing: -1px;
    color: var(--dm-text);
    margin-bottom: 4px;
}}

.workspace-subtitle {{
    font-size: 14px;
    color: var(--dm-muted);
    margin-bottom: 25px;
}}

.section-label {{
    font-size: 12px;
    font-weight: 800;
    letter-spacing: 0.8px;
    color: var(--dm-text);
    margin-top: 22px;
    margin-bottom: 12px;
}}

/* =========================================
   UPLOAD PANEL
========================================= */

.upload-panel {{
    background: var(--dm-soft);
    border: 1px dashed #9583ef;
    border-radius: 17px;
    padding: 27px 18px 18px 18px;
    text-align: center;
}}

.upload-symbol {{
    font-size: 38px;
    margin-bottom: 8px;
}}

.upload-title {{
    color: var(--dm-text);
    font-size: 19px;
    font-weight: 750;
}}

.upload-caption {{
    color: var(--dm-muted);
    font-size: 13px;
    margin-top: 6px;
}}

/* File uploader area */
[data-testid="stFileUploader"] {{
    background: transparent;
}}

[data-testid="stFileUploader"] section {{
    background: var(--dm-card) !important;
    border: 1px solid var(--dm-border) !important;
    border-radius: 12px;
}}

/* Upload button visibility fix */
[data-testid="stFileUploader"] button {{
    background: var(--dm-card) !important;
    color: var(--dm-text) !important;
    border: 1px solid var(--dm-border) !important;
    border-radius: 9px !important;
}}

[data-testid="stFileUploader"] button * {{
    color: var(--dm-text) !important;
    fill: var(--dm-text) !important;
}}

/* =========================================
   FEATURE CARDS
========================================= */

.feature-card {{
    background: var(--dm-card);
    border: 1px solid var(--dm-border);
    border-radius: 15px;
    padding: 17px;
    min-height: 125px;
}}

.feature-icon {{
    font-size: 24px;
    margin-bottom: 8px;
}}

.feature-title {{
    font-size: 16px;
    font-weight: 750;
    color: var(--dm-text);
}}

.feature-description {{
    font-size: 12px;
    color: var(--dm-muted);
    margin-top: 5px;
}}

/* =========================================
   DOCUMENT AND METRIC CARDS
========================================= */

.document-panel,
.metric-card {{
    background: var(--dm-card);
    border: 1px solid var(--dm-border);
    border-radius: 13px;
    padding: 16px;
}}

.metric-label {{
    font-size: 12px;
    color: var(--dm-muted);
}}

.metric-value {{
    font-size: 24px;
    font-weight: 800;
    color: var(--dm-text);
    margin-top: 4px;
}}

/* =========================================
   BUTTONS
========================================= */

.stButton > button {{
    border-radius: 9px;
    min-height: 40px;
    font-weight: 650;
    border: 1px solid var(--dm-border);
    color: var(--dm-text) !important;
    background: var(--dm-card);
}}

.stButton > button:hover {{
    border-color: var(--dm-accent);
    color: var(--dm-accent) !important;
}}

/* Primary buttons */
.stButton > button[kind="primary"] {{
    background: var(--dm-accent) !important;
    border-color: var(--dm-accent) !important;
    color: #ffffff !important;
}}

.stButton > button[kind="primary"]:hover {{
    background: #5537d5 !important;
    border-color: #5537d5 !important;
    color: #ffffff !important;
}}

/* =========================================
   CHAT AND INPUTS
========================================= */

[data-testid="stChatMessage"] {{
    border-radius: 13px;
}}

.stTextArea textarea,
.stTextInput input {{
    background: var(--dm-input);
    color: var(--dm-text);
    border-radius: 10px;
}}

[data-testid="stVerticalBlockBorderWrapper"] {{
    background: var(--dm-card);
    border-color: var(--dm-border);
    border-radius: 14px;
}}

[data-testid="stCaptionContainer"] {{
    color: var(--dm-muted);
}}

hr {{
    border-color: var(--dm-border);
}}

/* =========================================
   RESPONSIVE DESIGN
========================================= */

@media (max-width: 700px) {{

    .workspace-title {{
        font-size: 24px;
    }}

    .block-container {{
        padding-left: 1rem;
        padding-right: 1rem;
    }}

    .upload-panel {{
        padding: 20px 12px;
    }}
}}

</style>
""", unsafe_allow_html=True)


# =========================================================
# HELPER FUNCTIONS
# =========================================================

def api_error(response):
    try:
        return response.json().get("detail", response.text)
    except Exception:
        return response.text


def reset_document():
    st.session_state.document_id = None
    st.session_state.document_name = None
    st.session_state.conversation_id = None
    st.session_state.chat_history = []
    st.session_state.summary = None
    st.session_state.extracted_info = None
    st.session_state.active_view = "home"


def load_conversations():

    response = requests.get(
        f"{API_URL}/conversations",
        timeout=30
    )

    if response.status_code == 200:

        result = response.json()

        st.session_state.saved_conversations = result.get(
            "conversations", []
        )

        return True

    return False


def open_conversation(conversation_id):

    response = requests.get(
        f"{API_URL}/conversations/{conversation_id}",
        timeout=30
    )

    if response.status_code != 200:
        st.error(f"Unable to open conversation: {api_error(response)}")
        return

    result = response.json()
    document_id = result.get("document_id")

    if not document_id:
        st.warning(
            "This older conversation is not linked to a document. "
            "It cannot be continued automatically."
        )
        return

    st.session_state.conversation_id = conversation_id
    st.session_state.document_id = document_id
    st.session_state.document_name = "Previously uploaded document"

    messages = []

    for item in result.get("messages", []):

        messages.append({
            "role": "user",
            "content": item["question"]
        })

        messages.append({
            "role": "assistant",
            "content": item["answer"]
        })

    st.session_state.chat_history = messages
    st.session_state.active_view = "ask"

    st.rerun()


def navigate(view):
    st.session_state.active_view = view
    st.rerun()


# =========================================================
# SIDEBAR
# =========================================================

with st.sidebar:

    st.markdown("""
    <div style="display:flex; align-items:center; gap:10px;
                padding:10px 0 18px 0;">
        <div class="brand-icon">🧠</div>
        <div class="brand">DocuMind</div>
    </div>
    """, unsafe_allow_html=True)

    if st.button("＋  New Chat", use_container_width=True):

        st.session_state.conversation_id = None
        st.session_state.chat_history = []
        st.session_state.summary = None
        st.session_state.extracted_info = None

        navigate("ask")

    st.markdown(
        '<div class="sidebar-caption">WORKSPACE</div>',
        unsafe_allow_html=True
    )

    if st.button("📄  Chat with Document", use_container_width=True):
        navigate("ask")

    if st.button("📁  My Documents", use_container_width=True):
        navigate("documents")

    st.markdown(
        '<div class="sidebar-caption">AI TOOLS</div>',
        unsafe_allow_html=True
    )

    if st.button("✨  Summarize Document", use_container_width=True):
        navigate("summary")

    if st.button("🔍  Extract Information", use_container_width=True):
        navigate("extract")

    st.markdown(
        '<div class="sidebar-caption">PERSONAL</div>',
        unsafe_allow_html=True
    )

    if st.button("🕘  Chat History", use_container_width=True):
        navigate("history")

    st.divider()

    st.markdown("**Appearance**")

    selected_theme = st.selectbox(
        "Theme",
        ["Light", "Dark"],
        index=0 if st.session_state.theme == "Light" else 1,
        label_visibility="collapsed",
        key="theme_selector"
    )

    if selected_theme != st.session_state.theme:
        st.session_state.theme = selected_theme
        st.rerun()

    st.markdown("""
    <div style="background:#292442; padding:15px;
                border-radius:13px; margin-top:25px;">
        <div style="font-weight:750; font-size:14px; color:#ffffff;">
            Your Personal AI Workspace
        </div>
        <div style="font-size:12px; color:#c6bddf;
                    margin-top:5px;">
            Understand your documents with AI.
        </div>
    </div>
    """, unsafe_allow_html=True)


# =========================================================
# MAIN HEADER
# =========================================================

view = st.session_state.active_view

page_titles = {
    "home": "Your Personal AI Workspace",
    "ask": "Chat with Document",
    "documents": "My Documents",
    "summary": "Document Summary",
    "extract": "Information Extraction",
    "history": "Chat History"
}

st.markdown(
    f'<div class="workspace-title">'
    f'{page_titles.get(view, "DocuMind")}</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="workspace-subtitle">'
    'Your documents, understood. Ask questions, discover insights '
    'and extract information.'
    '</div>',
    unsafe_allow_html=True
)


# =========================================================
# HOME DASHBOARD
# =========================================================

if view == "home":

    st.markdown(
        '<div class="section-label">CHAT WITH DOCUMENT</div>',
        unsafe_allow_html=True
    )

    with st.container(border=True):

        st.markdown("""
        <div class="upload-panel">
            <div class="upload-symbol">📂</div>
            <div class="upload-title">
                Upload your PDF or DOCX
            </div>
            <div class="upload-caption">
                Click below to choose a file or drag and drop it here.
            </div>
            <div class="upload-caption">
                Supported formats: PDF and DOCX · Maximum 10 MB per file
            </div>
        </div>
        """, unsafe_allow_html=True)

        uploaded_file = st.file_uploader(
            "Choose your document",
            type=["pdf", "docx"],
            label_visibility="collapsed",
            max_upload_size=10,
            key="home_document_uploader"
        )

        if uploaded_file is not None:

            if st.button(
                "⬆ Upload Document",
                type="primary",
                use_container_width=True
            ):

                file_bytes = uploaded_file.getvalue()

                if len(file_bytes) > MAX_FILE_SIZE:

                    st.error("File size exceeds the 10 MB limit.")

                else:

                    try:

                        files = {
                            "file": (
                                uploaded_file.name,
                                file_bytes,
                                uploaded_file.type
                            )
                        }

                        with st.spinner(
                            "Uploading and indexing your document..."
                        ):

                            response = requests.post(
                                f"{API_URL}/upload",
                                files=files,
                                timeout=180
                            )

                        if response.status_code == 200:

                            result = response.json()

                            st.session_state.document_id = result.get(
                                "document_id"
                            )

                            st.session_state.document_name = uploaded_file.name
                            st.session_state.conversation_id = None
                            st.session_state.chat_history = []
                            st.session_state.summary = None
                            st.session_state.extracted_info = None

                            st.success(
                                "Document uploaded and indexed successfully!"
                            )

                            st.rerun()

                        else:

                            st.error(
                                f"Upload failed: {api_error(response)}"
                            )

                    except requests.exceptions.RequestException as error:

                        st.error(f"API connection error: {error}")

    # Current document

    st.markdown(
        '<div class="section-label">CURRENT DOCUMENT</div>',
        unsafe_allow_html=True
    )

    if st.session_state.document_id:

        with st.container(border=True):

            col1, col2 = st.columns([4, 1])

            with col1:

                safe_name = st.session_state.document_name or (
                    "Previously uploaded document"
                )

                st.markdown(f"📕 **{safe_name}**")
                st.caption("Document successfully indexed and ready for AI.")

            with col2:
                st.success("✓ Indexed")

            if st.button("Remove current document"):
                reset_document()
                st.rerun()

    else:

        st.info(
            "No document selected. Upload a PDF or DOCX to get started."
        )

    # AI tools

    st.markdown(
        '<div class="section-label">YOUR AI TOOLS</div>',
        unsafe_allow_html=True
    )

    tool_columns = st.columns(2)

    tools = [
        {
            "icon": "💬",
            "title": "Ask your document",
            "description": "Chat with your document and ask questions.",
            "button": "Start chatting",
            "view": "ask"
        },
        {
            "icon": "📄",
            "title": "AI Summary",
            "description": "Generate a structured document summary.",
            "button": "Generate summary",
            "view": "summary"
        },
        {
            "icon": "🔍",
            "title": "Extract Information",
            "description": "Find specific details from your document.",
            "button": "Extract details",
            "view": "extract"
        },
        {
            "icon": "🕘",
            "title": "Chat History",
            "description": "Continue your previous conversations.",
            "button": "View history",
            "view": "history"
        }
    ]

    for index, tool in enumerate(tools):

        with tool_columns[index % 2]:

            with st.container(border=True):

                st.markdown(
                    f"""
                    <div class="feature-icon">{tool["icon"]}</div>
                    <div class="feature-title">{tool["title"]}</div>
                    <div class="feature-description">
                        {tool["description"]}
                    </div>
                    """,
                    unsafe_allow_html=True
                )

                if st.button(
                    tool["button"] + " →",
                    key=f"tool_{tool['view']}",
                    use_container_width=True
                ):

                    navigate(tool["view"])


# =========================================================
# MY DOCUMENTS
# =========================================================

elif view == "documents":

    st.subheader("Your active document")

    if st.session_state.document_id:

        with st.container(border=True):

            safe_name = st.session_state.document_name or (
                "Previously uploaded document"
            )

            st.markdown(f"📕 **{safe_name}**")
            st.caption("Indexed and available for AI operations.")

            if st.button("Chat with this document"):
                navigate("ask")

            if st.button("Remove document"):
                reset_document()
                st.rerun()

    else:

        st.info(
            "You don't have an active document. "
            "Return to the workspace to upload one."
        )

        if st.button("Go to workspace"):
            navigate("home")


# =========================================================
# ASK QUESTIONS
# =========================================================

elif view == "ask":

    st.subheader("💬 Document Assistant")

    if not st.session_state.document_id:

        st.warning(
            "Please upload a document or open a saved conversation first."
        )

        if st.button("Go to document upload"):
            navigate("home")

    else:

        st.caption(
            "Ask questions and get answers grounded in your uploaded document."
        )

        for message in st.session_state.chat_history:

            with st.chat_message(message["role"]):
                st.markdown(message["content"])

        question = st.chat_input(
            "Ask anything about your document..."
        )

        if question:

            st.session_state.chat_history.append({
                "role": "user",
                "content": question
            })

            with st.chat_message("user"):
                st.markdown(question)

            with st.chat_message("assistant"):

                try:

                    params = {
                        "document_id": st.session_state.document_id,
                        "question": question
                    }

                    if st.session_state.conversation_id:

                        params["conversation_id"] = (
                            st.session_state.conversation_id
                        )

                    with st.spinner("DocuMind is thinking..."):

                        response = requests.post(
                            f"{API_URL}/ask",
                            params=params,
                            timeout=180
                        )

                    if response.status_code == 200:

                        result = response.json()

                        answer = result.get(
                            "answer",
                            "No answer returned by the API."
                        )

                        st.markdown(answer)

                        st.session_state.chat_history.append({
                            "role": "assistant",
                            "content": answer
                        })

                        st.session_state.conversation_id = (
                            result.get("conversation_id")
                        )

                    else:

                        st.error(
                            f"Question failed: {api_error(response)}"
                        )

                        st.session_state.chat_history.pop()

                except requests.exceptions.RequestException as error:

                    st.error(f"API connection error: {error}")
                    st.session_state.chat_history.pop()


# =========================================================
# SUMMARY
# =========================================================

elif view == "summary":

    st.subheader("📄 AI Document Summary")

    if not st.session_state.document_id:

        st.warning("Please upload a document first.")

    else:

        st.caption(
            "Generate a structured summary of your uploaded document."
        )

        if st.button("✨ Generate Summary", type="primary"):

            try:

                with st.spinner("Generating your summary..."):

                    response = requests.post(
                        f"{API_URL}/summarize",
                        params={
                            "document_id": st.session_state.document_id
                        },
                        timeout=180
                    )

                if response.status_code == 200:

                    result = response.json()

                    st.session_state.summary = result.get(
                        "summary",
                        str(result)
                    )

                else:

                    st.error(
                        f"Summary failed: {api_error(response)}"
                    )

            except requests.exceptions.RequestException as error:

                st.error(f"API connection error: {error}")

        if st.session_state.summary:

            st.markdown("### Summary")
            st.markdown(st.session_state.summary)


# =========================================================
# EXTRACT INFORMATION
# =========================================================

elif view == "extract":

    st.subheader("🔍 Extract Information")

    if not st.session_state.document_id:

        st.warning("Please upload a document first.")

    else:

        st.caption(
            "Tell DocuMind exactly what information you want to find."
        )

        extraction_type = st.text_area(
            "Information to extract",
            placeholder=(
                "Example: Extract all educational qualifications, "
                "institutions, dates and grades."
            ),
            height=120
        )

        if st.button("✨ Extract Information", type="primary"):

            if not extraction_type.strip():

                st.warning("Please enter the information you need.")

            else:

                try:

                    with st.spinner("Extracting document information..."):

                        response = requests.post(
                            f"{API_URL}/extract",
                            params={
                                "document_id": st.session_state.document_id,
                                "extraction_type": extraction_type
                            },
                            timeout=180
                        )

                    if response.status_code == 200:

                        result = response.json()

                        st.session_state.extracted_info = result.get(
                            "extracted_information",
                            str(result)
                        )

                    else:

                        st.error(
                            f"Extraction failed: {api_error(response)}"
                        )

                except requests.exceptions.RequestException as error:

                    st.error(f"API connection error: {error}")

        if st.session_state.extracted_info:

            st.markdown("### Extracted Information")
            st.markdown(st.session_state.extracted_info)


# =========================================================
# CHAT HISTORY
# =========================================================

elif view == "history":

    st.subheader("🕘 Your Conversations")

    col1, col2 = st.columns([3, 1])

    with col2:

        refresh = st.button(
            "🔄 Refresh",
            use_container_width=True
        )

    try:

        if refresh or not st.session_state.saved_conversations:

            if not load_conversations():
                st.error("Unable to retrieve conversations.")

        conversations = st.session_state.saved_conversations

        if not conversations:

            st.info("No saved conversations found.")

        else:

            st.caption(
                f"{len(conversations)} saved conversation(s)"
            )

            for index, conversation in enumerate(conversations):

                conversation_id = conversation["conversation_id"]

                first_question = (
                    conversation.get("first_question")
                    or "New conversation"
                )

                total_messages = conversation.get(
                    "total_messages", 0
                )

                created_at = conversation.get(
                    "created_at", "Date unavailable"
                )

                document_id = conversation.get("document_id")

                with st.container(border=True):

                    st.markdown(
                        "💬 **" + first_question[:150] + "**"
                    )

                    st.caption(
                        f"Messages: {total_messages} · "
                        f"Created: {created_at}"
                    )

                    if not document_id:

                        st.warning(
                            "This older conversation has no associated "
                            "document and cannot be continued automatically."
                        )

                    else:

                        if st.button(
                            "Open conversation →",
                            key=f"open_conversation_{index}",
                            use_container_width=True
                        ):

                            open_conversation(conversation_id)

                    if st.button(
                        "Clear conversation",
                        key=f"clear_conversation_{index}",
                        use_container_width=True
                    ):

                        try:

                            delete_response = requests.delete(
                                f"{API_URL}/conversations/{conversation_id}",
                                timeout=30
                            )

                            if delete_response.status_code == 200:

                                if (
                                    st.session_state.conversation_id
                                    == conversation_id
                                ):

                                    st.session_state.conversation_id = None
                                    st.session_state.chat_history = []

                                load_conversations()

                                st.success(
                                    "Conversation messages cleared."
                                )

                                st.rerun()

                            else:

                                st.error(api_error(delete_response))

                        except requests.exceptions.RequestException as error:

                            st.error(f"API connection error: {error}")

    except requests.exceptions.RequestException as error:

        st.error(f"API connection error: {error}")


# =========================================================
# FOOTER
# =========================================================

st.divider()

st.markdown(
    f"""
    <div style="text-align:center; color:{MUTED};
                font-size:12px; padding:8px;">
        🧠 DocuMind · Your Personal AI Workspace
    </div>
    """,
    unsafe_allow_html=True
)
