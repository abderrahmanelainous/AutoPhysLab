"""Apply import-order compatibility fix to the isolated pinned Olympus worker."""
from importlib.metadata import distribution,version
from pathlib import Path
if not version("olympus").endswith("g440b6b5"):
    raise RuntimeError("Expected Olympus revision 440b6b5")
path=Path(distribution("olympus").locate_file("olympus/campaigns/__init__.py"))
source=path.read_text()
if "def __getattr__" not in source:
    original="from olympus.campaigns.campaign import Campaign"
    if original not in source: raise RuntimeError("Unexpected campaigns initializer")
    replacement='def __getattr__(name):\n    if name == "Campaign":\n        '+original+'\n        return Campaign\n    raise AttributeError(name)'
    temp=path.with_suffix(".new")
    temp.write_text(source.replace(original,replacement))
    temp.replace(path)
