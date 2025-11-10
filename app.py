import os, glob
from pathlib import Path
import streamlit as st
from dotenv import load_dotenv

# LangChain core
from langchain_core.prompts.chat import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.messages import AIMessage, HumanMessage
from langchain_core.output_parsers.string import StrOutputParser
from langchain_openai import ChatOpenAI, OpenAIEmbeddings

# Retrieval
from langchain_text_splitters.character import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import FAISS
from langchain_community.document_loaders import (
    PyPDFLoader, UnstructuredPowerPointLoader, WebBaseLoader
)
from langchain_core.documents import Document


# ---------------------------
# Config
# ---------------------------
APP_TITLE = "Build Fellowship Assistant"
CONTEXT_DIR = Path("context")
URL_FILE = Path("urls.txt")
DEFAULT_MODEL = "gpt-4o-mini"

# Load environment variables from .env (for local dev)
load_dotenv()

st.set_page_config(page_title=APP_TITLE, page_icon="🛠️", layout="wide")
st.title("🛠️ Build Fellowship Assistant")


# ---------------------------
# Get API key securely
# ---------------------------
def get_api_key():
    # Streamlit Cloud Secrets > .env > Env variable
    if "OPENAI_API_KEY" in st.secrets:
        return st.secrets["OPENAI_API_KEY"]
    return os.getenv("OPENAI_API_KEY", "")


OPENAI_API_KEY = get_api_key()

if not OPENAI_API_KEY:
    st.error("⚠️ Missing OpenAI API Key. Add it to your .env or Streamlit Secrets.")
    st.stop()


# ---------------------------
# Session state
# ---------------------------
if "history" not in st.session_state:
    st.session_state.history = []
if "vs" not in st.session_state:
    st.session_state.vs = None


# ---------------------------
# Load local context docs
# ---------------------------
def load_local_docs():
    docs = []
    if not CONTEXT_DIR.exists():
        return docs

    for file_path in glob.glob(str(CONTEXT_DIR / "*")):
        if file_path.lower().endswith(".pdf"):
            docs += PyPDFLoader(file_path).load()
        elif file_path.lower().endswith(".pptx"):
            docs += UnstructuredPowerPointLoader(file_path).load()
        elif file_path.lower().endswith(".txt"):
            text = Path(file_path).read_text(encoding="utf-8", errors="ignore")
            docs.append(Document(page_content=text, metadata={"source": file_path}))

    # Label each doc for easy citation
    for d in docs:
        src = d.metadata.get("source") or d.metadata.get("file_path") or "unknown"
        d.metadata["short_source"] = src.split("/")[-1][:60]
    return docs


# ---------------------------
# Load URL-based docs
# ---------------------------
def load_url_docs():
    if not URL_FILE.exists():
        return []
    urls = [u.strip() for u in URL_FILE.read_text(encoding="utf-8").splitlines() if u.strip()]
    if not urls:
        return []
    try:
        return WebBaseLoader(urls).load()
    except Exception as e:
        st.warning(f"Some URLs failed to load: {e}")
        return []


# ---------------------------
# Build vectorstore (cached)
# ---------------------------
@st.cache_resource(show_spinner="🔍 Indexing context (files + URLs)…")
def build_vectorstore():
    # Check if prebuilt FAISS index exists
    if Path("faiss_index").exists():
        try:
            return FAISS.load_local(
                "faiss_index",
                OpenAIEmbeddings(api_key=OPENAI_API_KEY),
                allow_dangerous_deserialization=True
            )
        except Exception:
            pass  # rebuild below if load fails

    docs = load_local_docs() + load_url_docs()
    if not docs:
        st.info("No context found. Add files to /context or URLs to urls.txt, then rerun.")
        return None

    splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=150)
    chunks = splitter.split_documents(docs)
    emb = OpenAIEmbeddings(api_key=OPENAI_API_KEY)
    vs = FAISS.from_documents(chunks, emb)

    # Save for faster restarts
    try:
        vs.save_local("faiss_index")
    except Exception:
        pass

    return vs


# Build once on startup
st.session_state.vs = build_vectorstore()


# ---------------------------
# LLM setup + Prompt
# ---------------------------
llm = ChatOpenAI(api_key=OPENAI_API_KEY, model=DEFAULT_MODEL)

SYSTEM_PROMPT = """
You are the Build Fellowship Assistant.
Goals:
- Onboard newcomers (explain program, rules, and deliverables).
- Coach builders (concise steps, minimal correct code when needed).
- Ground answers in provided context when available; if not, say what's missing.
- Cite sources briefly using [filename] or [url] if context is used.
"""

prompt = ChatPromptTemplate.from_messages([
    ("system", SYSTEM_PROMPT),
    MessagesPlaceholder("history"),
    ("system", "Reference snippets (may be empty):\n{reference_chunks}"),
    ("human", "{question}")
])
chain = prompt | llm | StrOutputParser()


# ---------------------------
# Context retrieval
# ---------------------------
def retrieve_context(query, k=3):
    if not st.session_state.vs:
        return "N/A", []
    retriever = st.session_state.vs.as_retriever(search_kwargs={"k": k})
    docs = retriever.invoke(query)
    chunks = []
    for d in docs:
        tag = d.metadata.get("short_source", "source")
        chunks.append(f"[{tag}]\n{d.page_content}")
    return "\n\n---\n\n".join(chunks) if chunks else "N/A", docs


# ---------------------------
# Chat history display
# ---------------------------
for msg in st.session_state.history:
    role = "user" if isinstance(msg, HumanMessage) else "assistant"
    with st.chat_message(role):
        st.markdown(msg.content)


# ---------------------------
# Chat input
# ---------------------------
user_input = st.chat_input("Ask about the Fellowship, deliverables, or your project…")
if user_input:
    st.session_state.history.append(HumanMessage(content=user_input))
    with st.chat_message("user"):
        st.markdown(user_input)

    reference_chunks, retrieved = retrieve_context(user_input, k=3)

    with st.chat_message("assistant"):
        with st.spinner("Thinking…"):
            reply = chain.invoke({
                "history": st.session_state.history,
                "reference_chunks": reference_chunks,
                "question": user_input
            })
            st.markdown(reply)

            if retrieved:
                st.caption("Sources:")
                for d in retrieved:
                    st.write(f"- {d.metadata.get('source') or d.metadata.get('file_path') or 'unknown'}")

    st.session_state.history.append(AIMessage(content=reply))


