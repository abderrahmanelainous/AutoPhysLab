import importlib, importlib.util, importlib.metadata as md, os, platform, sys
print(platform.platform(), sys.executable, sys.version, "CPU threads", os.cpu_count())
for name in "fastapi uvicorn pydantic sqlalchemy numpy scipy pandas sklearn torch gpytorch botorch langgraph groq summit olympus pytest".split():
    try:
        assert importlib.util.find_spec(name)
        importlib.import_module(name)
        print(name, md.version("scikit-learn" if name == "sklearn" else name))
    except Exception as error:
        print(name, "unavailable", type(error).__name__)
print("Groq environment configured:", bool(os.getenv("GROQ_API_KEY")))
