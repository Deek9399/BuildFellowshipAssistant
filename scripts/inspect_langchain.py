import importlib, pkgutil, sys
try:
    import langchain
    print('langchain version:', getattr(langchain, '__version__', 'unknown'))
    print('\nTop-level attributes:')
    print([n for n in dir(langchain) if not n.startswith('_')][:200])
    print('\nSubpackages found under langchain package:')
    try:
        for m in pkgutil.iter_modules(langchain.__path__):
            print('-', m.name)
    except Exception as e:
        print('Could not iterate submodules:', e)
except Exception as e:
    print('Failed to import langchain:', type(e).__name__, e)

# Try importing the specific submodules
subs = ['langchain.prompts', 'langchain.schema', 'langchain.text_splitter', 'langchain.schema.output_parser']
for s in subs:
    try:
        importlib.import_module(s)
        print(f'OK import {s}')
    except Exception as e:
        print(f'ERR import {s}:', type(e).__name__, e)
