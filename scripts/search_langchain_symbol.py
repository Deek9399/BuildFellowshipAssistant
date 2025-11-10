import pkgutil, importlib, inspect, sys
sym = 'ChatPromptTemplate'
import langchain
found = []
for finder, name, ispkg in pkgutil.walk_packages(langchain.__path__, prefix='langchain.'):
    try:
        m = importlib.import_module(name)
        if hasattr(m, sym):
            found.append((name, getattr(m, sym)))
    except Exception:
        pass
print('Searched', 'langchain.*')
if found:
    for name, obj in found:
        print('Found in', name)
else:
    print('Not found')

# Also search for classes named 'Document' and 'RecursiveCharacterTextSplitter'
for sym in ('Document','RecursiveCharacterTextSplitter','MessagesPlaceholder','StrOutputParser'):
    hits = []
    for finder, name, ispkg in pkgutil.walk_packages(langchain.__path__, prefix='langchain.'):
        try:
            m = importlib.import_module(name)
            if hasattr(m, sym):
                hits.append(name)
        except Exception:
            pass
    print('\nSymbol', sym, 'found in:', hits if hits else 'NONE')
