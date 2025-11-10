import os
patterns=['ChatPromptTemplate','HumanMessage','AIMessage','RecursiveCharacterTextSplitter','MessagesPlaceholder','StrOutputParser']
root=r"C:\Users\G43119232\Documents\BuildFellowshipAssistant\venv\Lib\site-packages"
for dirpath,dirs,files in os.walk(root):
    for f in files:
        if f.endswith('.py'):
            p=os.path.join(dirpath,f)
            try:
                with open(p,'r',encoding='utf-8',errors='ignore') as fh:
                    s=fh.read()
            except Exception:
                continue
            for pat in patterns:
                if pat in s:
                    print(pat,'found in',p)
