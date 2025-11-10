import importlib
modules = [
    "os",
    "glob",
    "pathlib",
    "streamlit",
    "dotenv",
    "langchain_core.prompts.chat",
    "langchain_core.messages",
    "langchain_core.output_parsers.string",
    "langchain_openai",
    "langchain_text_splitters.character",
    "langchain_community.vectorstores",
    "langchain_community.document_loaders",
    "faiss",
    "pypdf",
    "unstructured",
    "pptx",
    "tiktoken",
]

print("Running import checks:\n")
for m in modules:
    try:
        importlib.import_module(m)
        print(f"OK:   {m}")
    except Exception as e:
        print(f"ERR:  {m} -> {type(e).__name__}: {e}")

print("\nDone.")
